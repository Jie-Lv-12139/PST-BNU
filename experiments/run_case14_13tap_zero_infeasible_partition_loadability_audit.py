#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import itertools
import json
import math
import time
from collections import Counter
from pathlib import Path

import gurobipy as gp
import numpy as np

from case14_dc_congestion_support import (
    DCSolution,
    solve_dc_opf,
    total_preserving_transfer,
)
from pst_decomp.case14_congestion_protocol import (
    ROOT,
    case14_cycle_branches,
    load_case14_network,
)
from run_case14_13tap_zero_infeasible_partition_dc_audit import (
    MAXIMUM_POSITIVE_LOAD_MULTIPLIER_RATIO,
    MINIMUM_FAR_TAP_STEPS,
    TRANSFER_SHARES,
    _fixed_phase_bounds,
    _inward,
    _positive_load_ratio,
)


DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_partition_loadability_audit_v2.json"
)
MINIMUM_CONTINUOUS_LOADABILITY_GAIN = 0.01
BISECTION_ITERATIONS = 12
LOWER_LOAD_SCALE = 0.5
INITIAL_UPPER_LOAD_SCALE = 1.5
MAXIMUM_UPPER_LOAD_SCALE = 2.25
RETAINED_CANDIDATE_LIMIT = 128
SPARSE_PROJECTION_TIME_LIMIT_SECONDS = 2.0


def _scaled(
    factors: tuple[float, ...],
    scale: float,
) -> tuple[float, ...]:
    return tuple(float(scale) * value for value in factors)


def _loadability_threshold(
    case,
    factors: tuple[float, ...],
    *,
    phase_bounds_deg: dict[int, tuple[float, float]] | None,
) -> tuple[float | None, DCSolution | None, int, int]:
    solve_count = 0
    solver_failure_count = 0
    lower_solution = solve_dc_opf(
        case,
        _scaled(factors, LOWER_LOAD_SCALE),
        phase_bounds_deg=phase_bounds_deg,
    )
    solve_count += 1
    if lower_solution.status != "OPTIMAL":
        if lower_solution.status != "INFEASIBLE":
            solver_failure_count += 1
        return None, None, solve_count, solver_failure_count

    lower = LOWER_LOAD_SCALE
    upper = INITIAL_UPPER_LOAD_SCALE
    upper_solution = solve_dc_opf(
        case,
        _scaled(factors, upper),
        phase_bounds_deg=phase_bounds_deg,
    )
    solve_count += 1
    while (
        upper_solution.status == "OPTIMAL"
        and upper < MAXIMUM_UPPER_LOAD_SCALE
    ):
        lower = upper
        lower_solution = upper_solution
        upper = min(MAXIMUM_UPPER_LOAD_SCALE, 1.25 * upper)
        upper_solution = solve_dc_opf(
            case,
            _scaled(factors, upper),
            phase_bounds_deg=phase_bounds_deg,
        )
        solve_count += 1
    if upper_solution.status not in {"OPTIMAL", "INFEASIBLE"}:
        solver_failure_count += 1
        return None, None, solve_count, solver_failure_count
    if upper_solution.status == "OPTIMAL":
        return upper, upper_solution, solve_count, solver_failure_count

    for _iteration in range(BISECTION_ITERATIONS):
        midpoint = 0.5 * (lower + upper)
        midpoint_solution = solve_dc_opf(
            case,
            _scaled(factors, midpoint),
            phase_bounds_deg=phase_bounds_deg,
        )
        solve_count += 1
        if midpoint_solution.status == "OPTIMAL":
            lower = midpoint
            lower_solution = midpoint_solution
        elif midpoint_solution.status == "INFEASIBLE":
            upper = midpoint
        else:
            solver_failure_count += 1
            return None, None, solve_count, solver_failure_count
    return lower, lower_solution, solve_count, solver_failure_count


def _profile_hash(
    recipients: tuple[int, ...],
    transfer_share: float,
    factors: tuple[float, ...],
) -> str:
    payload = {
        "recipient_buses": recipients,
        "transfer_share": transfer_share,
        "spatial_active_load_multipliers": factors,
    }
    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _cycle_projection(case) -> np.ndarray:
    positions = {
        bus.bus_id: index for index, bus in enumerate(case.buses)
    }
    incidence = np.zeros(
        (len(case.buses) - 1, len(case.branches)),
        dtype=float,
    )
    for index, branch in enumerate(case.branches):
        left = positions[branch.from_bus]
        right = positions[branch.to_bus]
        if left > 0:
            incidence[left - 1, index] = 1.0
        if right > 0:
            incidence[right - 1, index] = -1.0
    gram = incidence @ incidence.T
    return (
        np.eye(len(case.branches))
        - incidence.T @ np.linalg.pinv(gram) @ incidence
    )


def _sparse_cycle_equivalent_placement(
    case,
    cycle_branches: tuple[int, ...],
    projection: np.ndarray,
    continuous_shifts: tuple[tuple[int, float], ...],
) -> tuple[
    tuple[int, ...] | None,
    tuple[int, ...] | None,
    float | None,
    str,
]:
    shift_by_branch = {
        int(branch): float(value) / 2.5
        for branch, value in continuous_shifts
    }
    target = np.zeros(len(case.branches), dtype=float)
    for branch, value in shift_by_branch.items():
        target[branch] = value
    target_projection = projection @ target

    model = gp.Model("case14_sparse_cycle_projection")
    model.Params.OutputFlag = 0
    model.Params.Threads = 1
    model.Params.TimeLimit = SPARSE_PROJECTION_TIME_LIMIT_SECONDS
    model.Params.MIPGap = 0.0
    taps = {
        branch: model.addVar(
            lb=-6.0,
            ub=6.0,
            vtype=gp.GRB.INTEGER,
            name=f"k_{branch}",
        )
        for branch in cycle_branches
    }
    selected = {
        branch: model.addVar(
            vtype=gp.GRB.BINARY,
            name=f"z_{branch}",
        )
        for branch in cycle_branches
    }
    magnitudes = {
        branch: model.addVar(
            lb=0.0,
            ub=6.0,
            name=f"u_{branch}",
        )
        for branch in cycle_branches
    }
    far_positive = {
        branch: model.addVar(
            vtype=gp.GRB.BINARY,
            name=f"far_pos_{branch}",
        )
        for branch in cycle_branches
    }
    far_negative = {
        branch: model.addVar(
            vtype=gp.GRB.BINARY,
            name=f"far_neg_{branch}",
        )
        for branch in cycle_branches
    }
    maximum_residual = model.addVar(lb=0.0, name="projection_linf")
    for branch in cycle_branches:
        model.addConstr(taps[branch] <= 6.0 * selected[branch])
        model.addConstr(taps[branch] >= -6.0 * selected[branch])
        model.addConstr(magnitudes[branch] >= taps[branch])
        model.addConstr(magnitudes[branch] >= -taps[branch])
        model.addConstr(far_positive[branch] <= selected[branch])
        model.addConstr(far_negative[branch] <= selected[branch])
        model.addConstr(
            far_positive[branch] + far_negative[branch] <= 1.0
        )
        model.addGenConstrIndicator(
            far_positive[branch],
            True,
            taps[branch] >= MINIMUM_FAR_TAP_STEPS,
        )
        model.addGenConstrIndicator(
            far_negative[branch],
            True,
            taps[branch] <= -MINIMUM_FAR_TAP_STEPS,
        )
    model.addConstr(gp.quicksum(selected.values()) <= 4.0)
    model.addConstr(
        gp.quicksum(far_positive.values())
        + gp.quicksum(far_negative.values())
        >= 1.0
    )
    for row in range(projection.shape[0]):
        residual = (
            gp.quicksum(
                float(projection[row, branch]) * taps[branch]
                for branch in cycle_branches
            )
            - float(target_projection[row])
        )
        model.addConstr(residual <= maximum_residual)
        model.addConstr(-residual <= maximum_residual)
    model.setObjective(
        maximum_residual
        + 1e-5 * gp.quicksum(magnitudes.values()),
        gp.GRB.MINIMIZE,
    )
    model.optimize()
    if model.Status != gp.GRB.OPTIMAL:
        return None, None, None, f"GUROBI_STATUS_{model.Status}"

    nonzero = tuple(
        branch
        for branch in cycle_branches
        if abs(int(round(taps[branch].X))) > 0
    )
    fill_order = tuple(
        branch
        for branch in sorted(
            cycle_branches,
            key=lambda value: (
                -abs(shift_by_branch.get(value, 0.0)),
                value,
            ),
        )
        if branch not in nonzero
    )
    placement = tuple(sorted((*nonzero, *fill_order[: 4 - len(nonzero)])))
    tap_by_branch = {
        branch: int(round(taps[branch].X))
        for branch in cycle_branches
    }
    placement_taps = tuple(tap_by_branch[branch] for branch in placement)
    if len(placement) != 4 or max(map(abs, placement_taps)) < 4:
        return None, None, None, "INVALID_SPARSE_SOLUTION"
    return (
        placement,
        placement_taps,
        float(maximum_residual.X),
        "OPTIMAL",
    )


def _candidate_key(row: dict[str, object]) -> tuple[object, ...]:
    interval = (
        float(row["fixed_far_dc_loadability"])
        - float(row["zero_dc_loadability"])
    )
    return (
        float(row["positive_load_multiplier_ratio"]),
        -interval,
        -float(row["fixed_far_dc_maximum_loading_ratio"]),
        tuple(row["recipient_buses"]),
        float(row["transfer_share"]),
        tuple(row["pst_branch_indices"]),
        tuple(row["far_tap_vector"]),
    )


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Compare zero and PST-enabled DC loadability over every "
            "case14 two-level active-load partition."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite loadability audit: {output}"
        )

    case = load_case14_network()
    positive_bus_ids = tuple(
        bus.bus_id for bus in case.buses if bus.pd_mw > 0.0
    )
    base_active_demand = sum(bus.pd_mw for bus in case.buses)
    cycle_branches = tuple(case14_cycle_branches())
    projection = _cycle_projection(case)
    all_cycle_bounds = {
        branch: (-15.0, 15.0) for branch in cycle_branches
    }

    started = time.perf_counter()
    profile_count = 0
    ratio_filtered_count = 0
    loadability_compared_count = 0
    continuous_gain_count = 0
    sparse_four_pst_restoration_count = 0
    sparse_projection_solve_count = 0
    sparse_projection_failure_count = 0
    dc_solve_count = 0
    dc_solver_failure_count = 0
    candidates: list[dict[str, object]] = []

    for recipient_count in range(1, len(positive_bus_ids)):
        for recipients in itertools.combinations(
            positive_bus_ids,
            recipient_count,
        ):
            for transfer_share in TRANSFER_SHARES:
                profile_count += 1
                factors = tuple(
                    float(value)
                    for value in total_preserving_transfer(
                        case,
                        recipient_buses=recipients,
                        transfer_share=transfer_share,
                    )
                )
                ratio = _positive_load_ratio(case, factors)
                if ratio > MAXIMUM_POSITIVE_LOAD_MULTIPLIER_RATIO:
                    ratio_filtered_count += 1
                    continue

                zero_threshold, _zero_solution, solves, failures = (
                    _loadability_threshold(
                        case,
                        factors,
                        phase_bounds_deg=None,
                    )
                )
                dc_solve_count += solves
                dc_solver_failure_count += failures
                if zero_threshold is None:
                    continue

                continuous_threshold, _continuous_limit, solves, failures = (
                    _loadability_threshold(
                        case,
                        factors,
                        phase_bounds_deg=all_cycle_bounds,
                    )
                )
                dc_solve_count += solves
                dc_solver_failure_count += failures
                if continuous_threshold is None:
                    continue
                loadability_compared_count += 1
                if (
                    continuous_threshold
                    <= (1.0 + MINIMUM_CONTINUOUS_LOADABILITY_GAIN)
                    * zero_threshold
                ):
                    continue
                continuous_gain_count += 1

                stress_scale = 0.5 * (
                    zero_threshold + continuous_threshold
                )
                active = _scaled(factors, stress_scale)
                zero_stress = solve_dc_opf(case, active)
                continuous_stress = solve_dc_opf(
                    case,
                    active,
                    phase_bounds_deg=all_cycle_bounds,
                )
                dc_solve_count += 2
                if (
                    zero_stress.status != "INFEASIBLE"
                    or continuous_stress.status != "OPTIMAL"
                ):
                    continue
                (
                    branches,
                    far_taps,
                    sparse_projection_residual,
                    sparse_projection_status,
                ) = _sparse_cycle_equivalent_placement(
                    case,
                    cycle_branches,
                    projection,
                    continuous_stress.pst_shift_deg,
                )
                sparse_projection_solve_count += 1
                if branches is None or far_taps is None:
                    sparse_projection_failure_count += 1
                    continue
                fixed_bounds = _fixed_phase_bounds(branches, far_taps)
                fixed_stress = solve_dc_opf(
                    case,
                    active,
                    phase_bounds_deg=fixed_bounds,
                )
                dc_solve_count += 1
                if fixed_stress.status != "OPTIMAL":
                    continue

                fixed_threshold, _fixed_limit, solves, failures = (
                    _loadability_threshold(
                        case,
                        factors,
                        phase_bounds_deg=fixed_bounds,
                    )
                )
                dc_solve_count += solves
                dc_solver_failure_count += failures
                if (
                    fixed_threshold is None
                    or fixed_threshold <= zero_threshold
                ):
                    continue
                sparse_four_pst_restoration_count += 1

                inward_statuses: dict[str, str] = {}
                inward_objectives: dict[str, float | None] = {}
                for label, fraction in (("half", 0.5), ("three_quarters", 0.75)):
                    inward_taps = _inward(far_taps, fraction)
                    inward = solve_dc_opf(
                        case,
                        active,
                        phase_bounds_deg=_fixed_phase_bounds(
                            branches,
                            inward_taps,
                        ),
                    )
                    dc_solve_count += 1
                    inward_statuses[label] = inward.status
                    inward_objectives[label] = inward.objective

                candidates.append({
                    "profile_sha256": _profile_hash(
                        recipients,
                        transfer_share,
                        factors,
                    ),
                    "recipient_buses": list(recipients),
                    "transfer_share": transfer_share,
                    "spatial_active_load_multipliers": list(factors),
                    "positive_load_multiplier_ratio": ratio,
                    "stress_active_load_scale": stress_scale,
                    "stress_active_load_multipliers": list(active),
                    "stress_total_active_demand_mw": (
                        stress_scale * base_active_demand
                    ),
                    "zero_dc_loadability": zero_threshold,
                    "continuous_all_cycle_dc_loadability": (
                        continuous_threshold
                    ),
                    "fixed_far_dc_loadability": fixed_threshold,
                    "fixed_far_over_zero_loadability_gain": (
                        (fixed_threshold - zero_threshold) / zero_threshold
                    ),
                    "pst_branch_indices": list(branches),
                    "far_tap_vector": list(far_taps),
                    "continuous_stress_cycle_shift_degrees": [
                        [int(branch), float(value)]
                        for branch, value in continuous_stress.pst_shift_deg
                    ],
                    "sparse_projection_status": sparse_projection_status,
                    "sparse_projection_linf_residual": (
                        sparse_projection_residual
                    ),
                    "fixed_far_dc_objective": fixed_stress.objective,
                    "fixed_far_dc_maximum_loading_ratio": (
                        fixed_stress.maximum_loading_ratio
                    ),
                    "inward_dc_statuses": inward_statuses,
                    "inward_dc_objectives": inward_objectives,
                })

    retained = sorted(candidates, key=_candidate_key)[
        :RETAINED_CANDIDATE_LIMIT
    ]
    placement_counts = Counter(
        tuple(row["pst_branch_indices"]) for row in candidates
    )
    result = {
        "schema_version": (
            "case14_13tap_zero_infeasible_partition_loadability_audit_v2"
        ),
        "status": "TRAINING_DC_LOADABILITY_ONLY_NOT_AC_NOT_CLOSURE",
        "scientific_question": (
            "Across every moderate two-level case14 active-load partition, "
            "does a rounded four-PST setting have a strictly higher DC "
            "loadability boundary than zero tap?"
        ),
        "network": {
            "name": case.name,
            "source_path": case.source_path,
            "source_sha256": case.source_sha256,
            "base_active_demand_mw": base_active_demand,
        },
        "design": {
            "positive_load_bus_ids": list(positive_bus_ids),
            "recipient_subsets": "all nonempty proper subsets",
            "transfer_shares": list(TRANSFER_SHARES),
            "maximum_positive_load_multiplier_ratio": (
                MAXIMUM_POSITIVE_LOAD_MULTIPLIER_RATIO
            ),
            "minimum_continuous_loadability_gain": (
                MINIMUM_CONTINUOUS_LOADABILITY_GAIN
            ),
            "loadability_bisection_iterations": BISECTION_ITERATIONS,
            "loadability_search_range": [
                LOWER_LOAD_SCALE,
                MAXIMUM_UPPER_LOAD_SCALE,
            ],
            "stress_scale_rule": (
                "midpoint between the zero-tap and all-cycle continuous-PST "
                "DC loadability lower bounds"
            ),
            "placement_rule": (
                "at the frozen midpoint stress, solve a direct Gurobi MILP "
                "for a far, at-most-four-branch 2.5-degree tap vector that "
                "minimizes the Linf residual to the continuous all-cycle "
                "cycle-space projection; independently verify fixed four-PST "
                "DC feasibility and loadability"
            ),
            "sparse_projection_solver": "GUROBI_NATIVE",
            "sparse_projection_time_limit_seconds": (
                SPARSE_PROJECTION_TIME_LIMIT_SECONDS
            ),
            "reactive_load_used": False,
            "tap_positions_per_pst": 13,
            "tap_step_degrees": 2.5,
            "tap_range_degrees": [-15.0, 15.0],
            "direct_tap_cost": 0.0,
            "cartesian_size_metadata_only": 28561,
            "cartesian_domain_expanded": False,
        },
        "counts": {
            "profile_count": profile_count,
            "ratio_filtered_count": ratio_filtered_count,
            "loadability_compared_count": loadability_compared_count,
            "continuous_gain_count": continuous_gain_count,
            "sparse_four_pst_restoration_count": (
                sparse_four_pst_restoration_count
            ),
            "unique_rounded_placement_count": len(placement_counts),
            "retained_candidate_count": len(retained),
            "sparse_projection_solve_count": sparse_projection_solve_count,
            "sparse_projection_failure_count": (
                sparse_projection_failure_count
            ),
            "dc_solve_count": dc_solve_count,
            "dc_solver_failure_count": dc_solver_failure_count,
        },
        "placement_counts": [
            {
                "pst_branch_indices": list(placement),
                "candidate_count": count,
            }
            for placement, count in placement_counts.most_common()
        ],
        "retained_candidates": retained,
        "next_gate": (
            "If a rounded fixed-PST loadability interval exists, freeze a "
            "small original-AC funnel over zero, the far direction, inward "
            "points, and deterministic early-master taps. No DC solution "
            "value or state may enter the formal master."
        ),
        "information_firewall": {
            "training_only": True,
            "original_ac_called": False,
            "formal_scenario_created": False,
            "master_may_run": False,
            "cartesian_tap_domain_expanded": False,
        },
        "wall_seconds": time.perf_counter() - started,
    }
    if not math.isfinite(float(result["wall_seconds"])):
        raise ValueError("invalid loadability audit wall time")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "counts": result["counts"],
        "top_candidate": retained[0] if retained else None,
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if retained else 2


if __name__ == "__main__":
    raise SystemExit(main())
