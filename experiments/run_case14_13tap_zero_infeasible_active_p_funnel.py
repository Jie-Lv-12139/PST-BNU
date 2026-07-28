#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from case14_dc_congestion_support import (
    solve_dc_opf,
    total_preserving_transfer,
)
from case14_independent_pq_ac_support import parallel_independent_pq_ac
from pst_decomp.case14_congestion_protocol import ROOT, load_case14_network


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_active_p_funnel_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_active_p_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _ratio(case, factors) -> float:
    positive = [
        float(factors[index])
        for index, bus in enumerate(case.buses)
        if bus.pd_mw > 0.0
    ]
    return max(positive) / min(positive)


def _tap_from_shifts(shifts) -> tuple[int, ...]:
    return tuple(
        max(-6, min(6, int(round(float(shift) / 2.5))))
        for _branch, shift in shifts
    )


def _inward(tap: tuple[int, ...], fraction: float) -> tuple[int, ...]:
    return tuple(int(round(fraction * value)) for value in tap)


def _reactive_factors(active_factors, elasticity: float) -> tuple[float, ...]:
    return tuple(
        1.0 + float(elasticity) * (float(value) - 1.0)
        for value in active_factors
    )


def _physical(record: dict) -> bool:
    return record["physical_status"] == "PASS" and record["objective"] is not None


def _zero_infeasible(record: dict) -> bool:
    return (
        record["solver_status"] == "INFEASIBLE"
        and record["objective"] is None
        and record["worker_error"] is None
    )


def _maximum_loading(case, record: dict) -> float | None:
    if not record["branch_from_mva"] or not record["branch_to_mva"]:
        return None
    return max(
        (
            max(
                abs(float(record["branch_from_mva"][index])),
                abs(float(record["branch_to_mva"][index])),
            )
            / branch.rate_a_mva
            for index, branch in enumerate(case.branches)
            if branch.status > 0 and branch.rate_a_mva > 0.0
        ),
        default=0.0,
    )


def _candidate_key(row: dict) -> tuple:
    return (
        row["positive_active_multiplier_ratio"],
        row["fixed_dc_maximum_loading_ratio"],
        row["load_scale"],
        row["transfer_share"],
        tuple(row["recipient_buses"]),
        tuple(row["far_tap_vector"]),
    )


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case14 zero-infeasible active-P restoration funnel."
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite active-P funnel: {output}")

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_DC_AC_FUNNEL":
        raise ValueError("case14 active-P registration is inactive")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    case = load_case14_network()
    grid = registration["dc_grid"]
    placements = tuple(
        tuple(int(value) for value in row)
        for row in registration["placements"]
    )
    started = time.perf_counter()
    raw_candidates = []
    profile_count = 0
    placement_solve_count = 0
    for recipient_buses in grid["recipient_bus_sets"]:
        for transfer_share in grid["transfer_shares"]:
            base = total_preserving_transfer(
                case,
                recipient_buses=recipient_buses,
                transfer_share=float(transfer_share),
            )
            for load_scale in grid["load_scales"]:
                profile_count += 1
                active = tuple(float(load_scale) * value for value in base)
                ratio = _ratio(case, active)
                if ratio > float(grid["maximum_active_multiplier_ratio"]):
                    continue
                zero = solve_dc_opf(case, active)
                if zero.status != "INFEASIBLE":
                    continue
                for branches in placements:
                    placement_solve_count += 1
                    continuous = solve_dc_opf(
                        case,
                        active,
                        phase_bounds_deg={
                            index: (-15.0, 15.0) for index in branches
                        },
                    )
                    if continuous.status != "OPTIMAL":
                        continue
                    tap = _tap_from_shifts(continuous.pst_shift_deg)
                    if max(map(abs, tap)) < int(grid["minimum_far_tap_steps"]):
                        continue
                    fixed = solve_dc_opf(
                        case,
                        active,
                        phase_bounds_deg={
                            index: (2.5 * value, 2.5 * value)
                            for index, value in zip(branches, tap)
                        },
                    )
                    if fixed.status != "OPTIMAL":
                        continue
                    raw_candidates.append({
                        "recipient_buses": list(recipient_buses),
                        "transfer_share": float(transfer_share),
                        "load_scale": float(load_scale),
                        "active_load_multipliers": list(active),
                        "positive_active_multiplier_ratio": ratio,
                        "pst_branch_indices": list(branches),
                        "far_tap_vector": list(tap),
                        "fixed_dc_maximum_loading_ratio": (
                            fixed.maximum_loading_ratio
                        ),
                    })

    retained = []
    limit = int(grid["retained_candidates_per_placement"])
    for branches in placements:
        eligible = [
            row
            for row in raw_candidates
            if tuple(row["pst_branch_indices"]) == branches
        ]
        retained.extend(sorted(eligible, key=_candidate_key)[:limit])

    gate = registration["ac_gate"]
    tasks = []
    task_keys = []
    for candidate_index, candidate in enumerate(retained):
        far = tuple(int(value) for value in candidate["far_tap_vector"])
        taps = {
            "zero": (0, 0, 0, 0),
            "inward_50": _inward(far, 0.5),
            "inward_75": _inward(far, 0.75),
            "far": far,
        }
        active = tuple(candidate["active_load_multipliers"])
        for elasticity in gate["reactive_elasticities"]:
            reactive = _reactive_factors(active, float(elasticity))
            if min(reactive) <= 0.0:
                raise ValueError("registered reactive elasticity is nonpositive")
            for role, tap in taps.items():
                task_keys.append((candidate_index, float(elasticity), role))
                tasks.append((
                    f"active_p_{candidate_index}_e{float(elasticity):.2f}_{role}",
                    active,
                    reactive,
                    tuple(candidate["pst_branch_indices"]),
                    tap,
                    float(gate["time_limit_seconds"]),
                    float(gate["relative_gap_tolerance"]),
                ))
    ac_results = parallel_independent_pq_ac(tasks, workers=int(args.workers))
    if len(ac_results) != len(task_keys):
        raise ValueError("active-P AC result count drifted")

    grouped: dict[tuple[int, float], dict[str, dict]] = {}
    for key, result in zip(task_keys, ac_results):
        candidate_index, elasticity, role = key
        grouped.setdefault((candidate_index, elasticity), {})[role] = result

    records = []
    for (candidate_index, elasticity), ac_by_role in grouped.items():
        candidate = retained[candidate_index]
        inward = [
            ac_by_role[role]
            for role in ("inward_50", "inward_75")
            if _physical(ac_by_role[role])
        ]
        best_inward = min(
            (float(row["objective"]) for row in inward),
            default=None,
        )
        far_objective = ac_by_role["far"]["objective"]
        advantage = (
            (best_inward - float(far_objective)) / best_inward
            if best_inward is not None and _physical(ac_by_role["far"])
            else None
        )
        far_loading = _maximum_loading(case, ac_by_role["far"])
        passed = (
            _zero_infeasible(ac_by_role["zero"])
            and _physical(ac_by_role["far"])
            and len(inward) >= int(gate["minimum_inward_feasible"])
            and far_loading is not None
            and far_loading >= float(gate["minimum_far_loading_ratio"])
            and advantage is not None
            and advantage >= float(gate["minimum_far_over_inward_advantage"])
        )
        records.append({
            **candidate,
            "reactive_elasticity": elasticity,
            "reactive_load_multipliers": list(_reactive_factors(
                candidate["active_load_multipliers"],
                elasticity,
            )),
            "ac_by_role": ac_by_role,
            "inward_feasible_count": len(inward),
            "best_inward_objective": best_inward,
            "far_over_best_inward_advantage": advantage,
            "far_maximum_loading_ratio": far_loading,
            "passed": passed,
        })

    passing = [row for row in records if row["passed"]]
    selected = min(
        passing,
        key=lambda row: (
            -row["reactive_elasticity"],
            row["positive_active_multiplier_ratio"],
            -row["far_over_best_inward_advantage"],
            tuple(row["pst_branch_indices"]),
        ),
        default=None,
    )
    worker_failures = sum(
        result["worker_error"] is not None for result in ac_results
    )
    status = (
        "GO_STRICT_ORDER2_ROOT"
        if selected is not None and worker_failures == 0
        else "NO_GO"
    )
    artifact = {
        "schema_version": "case14_13tap_zero_infeasible_active_p_training_v1",
        "status": status,
        "scientific_scope": (
            "TRAINING_ONLY_ACTIVE_P_REDISPATCH_WITH_REACTIVE_ELASTICITY"
        ),
        "zero_tap_feasibility_required": False,
        "tap_domain": {
            "pst_count": 4,
            "positions_per_pst": 13,
            "step_degrees": 2.5,
            "range_degrees": [-15.0, 15.0],
            "direct_tap_cost": 0.0,
            "cartesian_size_metadata_only": 28561,
            "cartesian_domain_expanded": False,
        },
        "profile_count": profile_count,
        "placement_solve_count": placement_solve_count,
        "raw_dc_candidate_count": len(raw_candidates),
        "retained_candidate_count": len(retained),
        "ac_call_count": len(ac_results),
        "worker_failure_count": worker_failures,
        "candidate_records": records,
        "selected_candidate": selected,
        "runtime_seconds": time.perf_counter() - started,
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(artifact, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": status,
        "output": str(output),
        "raw_dc_candidate_count": len(raw_candidates),
        "retained_candidate_count": len(retained),
        "ac_call_count": len(ac_results),
        "worker_failure_count": worker_failures,
        "selected_candidate": selected,
    }, indent=2, default=str))
    return 0 if worker_failures == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
