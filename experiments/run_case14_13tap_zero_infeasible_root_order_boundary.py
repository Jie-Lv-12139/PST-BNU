#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from experiments.case14_ac_sensitivity_support import parallel_ac_diagnostics
from pst_decomp.case14_congestion_protocol import ROOT, build_case14_study
from pst_decomp.matpower_kocuk import build_matpower_root_bounds
from pst_decomp.matpower_luo_master import (
    FactorizedMasterWorkspace,
    MatpowerMasterCut,
    solve_factorized_master,
)
from pst_decomp.matpower_perspective import (
    build_matpower_perspective_root_floor,
)
from pst_decomp.matpower_perspective_solver import PerspectiveSolverFailure
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_root_order_boundary_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_root_order_boundary_training_v1.json"
)
ZERO = (0, 0, 0, 0)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            payload,
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
    )


def _interpolate(
    fresh: tuple[float, ...],
    anchor: tuple[float, ...],
    weight: float,
) -> tuple[float, ...]:
    if len(fresh) != len(anchor):
        raise ValueError("case14 interpolation endpoint widths differ")
    if not 0.0 <= weight <= 1.0:
        raise ValueError("case14 interpolation weight must lie in [0,1]")
    return tuple(
        (1.0 - weight) * left + weight * right
        for left, right in zip(fresh, anchor)
    )


def _physical(row: dict[str, object], gap_tolerance: float) -> bool:
    gap = row["relative_gap"]
    return (
        row["physical_status"] == "PASS"
        and row["objective"] is not None
        and gap is not None
        and float(gap) <= gap_tolerance + 1e-12
        and row["worker_error"] is None
    )


def _exact_infeasible(row: dict[str, object]) -> bool:
    return (
        row["solver_status"] == "INFEASIBLE"
        and row["objective"] is None
        and row["worker_error"] is None
    )


def _maximum_loading(network, row: dict[str, object]) -> float | None:
    branch_from = row["branch_from_mva"]
    branch_to = row["branch_to_mva"]
    if not branch_from or not branch_to:
        return None
    return max(
        max(
            abs(float(branch_from[index])),
            abs(float(branch_to[index])),
        )
        / branch.rate_a_mva
        for index, branch in enumerate(network.branches)
        if branch.status > 0 and branch.rate_a_mva > 0.0
    )


def _root_master_cuts(floor) -> tuple[MatpowerMasterCut, ...]:
    return tuple(
        MatpowerMasterCut(
            coefficients=tuple(float(value) for value in cut.coefficients),
            constant=float(cut.constant),
            source="training_order1_perspective_root",
            selected_tap_vector=None,
            scenario_names=("training_boundary",),
            probabilities=(1.0,),
            cglp_certificate_count=0,
            max_cglp_certificate_residual=0.0,
            raw_dual_row_count=0,
            missing_dual_row_count=0,
        )
        for cut in floor.cuts
    )


def _rank_root_master_taps(
    study,
    floor,
    count: int,
) -> tuple[tuple[int, ...], ...]:
    cuts = _root_master_cuts(floor)
    excluded = [ZERO]
    ranked: list[tuple[int, ...]] = []
    workspace = FactorizedMasterWorkspace(study, float(floor.floor_value))
    for _ in range(count):
        solution = solve_factorized_master(
            study,
            cuts,
            float(floor.floor_value),
            excluded_tap_vectors=tuple(excluded),
            workspace=workspace,
        )
        if solution.status != "optimal":
            raise ValueError("root-order master became infeasible")
        tap = tuple(int(value) for value in solution.selected_tap_vector)
        if tap in excluded:
            raise ValueError("root-order master repeated an excluded tap")
        ranked.append(tap)
        excluded.append(tap)
    return tuple(ranked)


def _root_record(study, registration):
    algorithm = registration["root_order_stage"]
    started = time.perf_counter()
    try:
        floor = build_matpower_perspective_root_floor(
            study,
            bounds=build_matpower_root_bounds(study),
            core_weight=float(algorithm["core_weight"]),
            anchor_interaction_order=int(
                algorithm["anchor_interaction_order"]
            ),
        )
    except PerspectiveSolverFailure as exc:
        cause = exc.__cause__
        return None, {
            "status": "SOLVER_FAILURE",
            "wall_seconds": time.perf_counter() - started,
            "failure_type": type(exc).__name__,
            "failure_message": str(exc),
            "cause_type": type(cause).__name__ if cause is not None else None,
            "cause_message": str(cause) if cause is not None else None,
        }
    return floor, {
        "status": floor.status,
        "wall_seconds": time.perf_counter() - started,
        "floor_value": float(floor.floor_value),
        "anchor_count": int(floor.anchor_count),
        "cut_count": int(floor.cut_count),
        "selector_width": int(floor.selector_width),
        "selector_block_sizes": list(floor.selector_block_sizes),
        "max_dual_objective_gap": float(floor.max_dual_objective_gap),
        "numerical_profiles": sorted({
            str(cut.numerical_profile) for cut in floor.cuts
        }),
    }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Case14 zero-infeasible boundary screen aligned with the "
            "unchanged order-one perspective-root master ordering."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite root-order boundary result: {output}"
        )

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_TRAINING_SCREEN":
        raise ValueError("case14 root-order registration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    source_spec = registration["source_pair"]
    source_path = ROOT / source_spec["path"]
    source = json.loads(source_path.read_text(encoding="utf-8"))
    if (
        source["status"]
        != "FROZEN_FROM_PREREGISTERED_GENERATOR_BEFORE_AC"
        or source["pst_branch_indices"]
        != registration["pst"]["branch_indices"]
        or source["scenario_factor_sha256"]
        != source_spec["scenario_factor_sha256"]
    ):
        raise ValueError("case14 source-pair identity drifted")

    fresh_index = int(source_spec["fresh_row_index"])
    anchor_index = int(source_spec["anchor_row_index"])
    fresh = tuple(
        float(value)
        for value in source["bus_load_multiplier_rows"][fresh_index]
    )
    anchor = tuple(
        float(value)
        for value in source["bus_load_multiplier_rows"][anchor_index]
    )
    branches = tuple(int(value) for value in registration["pst"]["branch_indices"])
    sentinel = tuple(
        int(value) for value in registration["pst"]["restoration_sentinel"]
    )
    stage1 = registration["boundary_stage"]
    solver = registration["solver"]
    gap_tolerance = float(solver["relative_gap_tolerance"])
    time_limit = float(solver["time_limit_seconds"])
    weights = tuple(float(value) for value in stage1["weights"])
    profiles = tuple(
        (
            f"root_order_boundary_w{index:02d}",
            weight,
            _interpolate(fresh, anchor, weight),
        )
        for index, weight in enumerate(weights)
    )
    stage1_tasks = tuple(
        (
            name,
            factors,
            branches,
            tap,
            time_limit,
            gap_tolerance,
        )
        for name, _weight, factors in profiles
        for tap in (ZERO, sentinel)
    )
    started = time.perf_counter()
    stage1_rows = parallel_ac_diagnostics(
        stage1_tasks,
        min(int(args.workers), int(solver["workers"])),
    )
    by_profile_tap = {
        (str(row["profile_name"]), tuple(int(x) for x in row["tap_vector"])): row
        for row in stage1_rows
    }
    network = build_case14_study(branches).network
    boundary_records = []
    selected_profile = None
    earlier_physical_zero = False
    for name, weight, factors in profiles:
        zero_row = by_profile_tap[(name, ZERO)]
        sentinel_row = by_profile_tap[(name, sentinel)]
        zero_physical = _physical(zero_row, gap_tolerance)
        earlier_physical_zero = earlier_physical_zero or zero_physical
        sentinel_physical = _physical(sentinel_row, gap_tolerance)
        loading = (
            _maximum_loading(network, sentinel_row)
            if sentinel_physical
            else None
        )
        retained = (
            selected_profile is None
            and earlier_physical_zero
            and _exact_infeasible(zero_row)
            and sentinel_physical
            and loading is not None
            and loading
            >= float(stage1["minimum_restoration_loading_ratio"])
        )
        boundary_records.append({
            "profile_name": name,
            "interpolation_weight": weight,
            "bus_load_multipliers": list(factors),
            "zero_status": zero_row["solver_status"],
            "zero_physical": zero_physical,
            "zero_exact_infeasible": _exact_infeasible(zero_row),
            "sentinel_status": sentinel_row["solver_status"],
            "sentinel_physical": sentinel_physical,
            "sentinel_objective": sentinel_row["objective"],
            "sentinel_lower_bound": sentinel_row["lower_bound"],
            "sentinel_relative_gap": sentinel_row["relative_gap"],
            "sentinel_maximum_loading_ratio": loading,
            "retained": retained,
        })
        if retained:
            selected_profile = (name, weight, factors)

    root_floor = None
    root = {"status": "NOT_RUN_NO_BOUNDARY_PROFILE"}
    ranked_taps: tuple[tuple[int, ...], ...] = ()
    ranked_rows: tuple[dict[str, object], ...] = ()
    if selected_profile is not None:
        name, _weight, factors = selected_profile
        selected_study = apply_bus_load_multipliers(
            build_case14_study(branches),
            factors,
        )
        root_floor, root = _root_record(selected_study, registration)
        root_gate = registration["root_order_stage"]
        root_pass = (
            root_floor is not None
            and root["status"] == "PASS"
            and root["anchor_count"] == root_gate["expected_anchor_count"]
            and root["cut_count"] == root_gate["expected_cut_count"]
            and root["selector_width"] == root_gate["expected_selector_width"]
            and root["selector_block_sizes"]
            == root_gate["expected_selector_block_sizes"]
            and float(root["max_dual_objective_gap"])
            <= float(root_gate["maximum_dual_objective_gap"])
        )
        root["strict_pass"] = root_pass
        if root_pass:
            ranked_taps = _rank_root_master_taps(
                selected_study,
                root_floor,
                int(root_gate["ranked_tap_count"]),
            )
            ranked_tasks = tuple(
                (
                    name,
                    factors,
                    branches,
                    tap,
                    time_limit,
                    gap_tolerance,
                )
                for tap in tuple(dict.fromkeys((*ranked_taps, sentinel)))
            )
            ranked_rows = parallel_ac_diagnostics(
                ranked_tasks,
                min(int(args.workers), int(solver["workers"])),
            )

    ranked_by_tap = {
        tuple(int(x) for x in row["tap_vector"]): row
        for row in ranked_rows
    }
    physical_ranked = tuple(
        tap
        for tap in ranked_taps
        if _physical(ranked_by_tap[tap], gap_tolerance)
    )
    first_physical_rank = next(
        (
            index + 1
            for index, tap in enumerate(ranked_taps)
            if tap in physical_ranked
        ),
        None,
    )
    physical_near = tuple(
        tap for tap in physical_ranked if max(abs(value) for value in tap) < 4
    )
    physical_far = tuple(
        tap for tap in physical_ranked if max(abs(value) for value in tap) >= 4
    )
    best_near = (
        min(physical_near, key=lambda tap: ranked_by_tap[tap]["objective"])
        if physical_near
        else None
    )
    best_far = (
        min(physical_far, key=lambda tap: ranked_by_tap[tap]["objective"])
        if physical_far
        else None
    )
    observed_advantage = None
    conservative_margin = None
    best_far_loading = None
    if best_near is not None and best_far is not None:
        near_objective = float(ranked_by_tap[best_near]["objective"])
        far_objective = float(ranked_by_tap[best_far]["objective"])
        observed_advantage = (near_objective - far_objective) / near_objective
        near_lower_bounds = tuple(
            float(ranked_by_tap[tap]["lower_bound"])
            for tap in physical_near
            if ranked_by_tap[tap]["lower_bound"] is not None
        )
        if len(near_lower_bounds) == len(physical_near):
            conservative_margin = min(near_lower_bounds) - far_objective
        best_far_loading = _maximum_loading(network, ranked_by_tap[best_far])

    gate = registration["decision_gate"]
    worker_failures = sum(
        row["worker_error"] is not None
        for row in (*stage1_rows, *ranked_rows)
    )
    checks = {
        "boundary_profile_found": selected_profile is not None,
        "order1_root_strict": bool(root.get("strict_pass", False)),
        "root_rank_count_exact": len(ranked_taps)
        == int(registration["root_order_stage"]["ranked_tap_count"]),
        "first_physical_rank_within_limit": (
            first_physical_rank is not None
            and first_physical_rank <= int(gate["maximum_first_physical_rank"])
        ),
        "physical_ranked_breadth": len(physical_ranked)
        >= int(gate["minimum_physical_ranked_taps"]),
        "multiple_physical_far_taps": len(physical_far)
        >= int(gate["minimum_physical_far_taps"]),
        "physical_near_comparator_exists": best_near is not None,
        "far_over_near_observed": (
            observed_advantage is not None
            and observed_advantage
            >= float(gate["minimum_far_over_near_advantage"])
        ),
        "far_over_near_solver_backed": (
            conservative_margin is not None and conservative_margin > 0.0
        ),
        "far_loading_material": (
            best_far_loading is not None
            and best_far_loading >= float(gate["minimum_far_loading_ratio"])
        ),
        "zero_direct_tap_cost": registration["pst"]["direct_tap_cost"] == 0.0,
        "worker_failures_zero": worker_failures == 0,
        "cartesian_domain_not_materialized": True,
    }
    passed = all(checks.values())
    result = {
        "schema_version": (
            "case14_13tap_zero_infeasible_root_order_boundary_training_v1"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_INDEPENDENT_FORMAL_SCENARIO_PREREGISTRATION"
            if passed
            else "NO_GO"
        ),
        "research_question": registration["research_question"],
        "physical_scope": registration["physical_scope"],
        "pst": registration["pst"],
        "source_pair": source_spec,
        "boundary_records": boundary_records,
        "selected_profile": (
            None
            if selected_profile is None
            else {
                "profile_name": selected_profile[0],
                "interpolation_weight": selected_profile[1],
                "bus_load_multipliers": list(selected_profile[2]),
            }
        ),
        "order1_root": root,
        "root_ranked_taps": [list(tap) for tap in ranked_taps],
        "root_ranked_ac_rows": list(ranked_rows),
        "physical_root_ranked_taps": [list(tap) for tap in physical_ranked],
        "physical_near_taps": [list(tap) for tap in physical_near],
        "physical_far_taps": [list(tap) for tap in physical_far],
        "first_physical_rank": first_physical_rank,
        "best_near_tap": None if best_near is None else list(best_near),
        "best_far_tap": None if best_far is None else list(best_far),
        "observed_far_over_near_advantage": observed_advantage,
        "conservative_near_lower_minus_far_upper": conservative_margin,
        "best_far_maximum_loading_ratio": best_far_loading,
        "worker_failure_count": worker_failures,
        "checks": checks,
        "information_firewall": registration["information_firewall"],
        "authorization": (
            "A PASS authorizes only a separately preregistered held-out "
            "factor-only formal scenario and its original-AC/order-two gate. "
            "No screened tap, objective, bound, AC state, or cut may enter M."
        ),
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "wall_seconds": time.perf_counter() - started,
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
    }
    _write(output, result)
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": result["screen_result"],
        "selected_weight": (
            None if selected_profile is None else selected_profile[1]
        ),
        "first_physical_rank": first_physical_rank,
        "physical_ranked_count": len(physical_ranked),
        "physical_far_count": len(physical_far),
        "observed_far_over_near_advantage": observed_advantage,
        "checks": checks,
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
