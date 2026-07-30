#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from pst_decomp.case14_congestion_protocol import (
    ROOT,
    build_case14_study,
    build_held_out_pressure_scenario_set,
)
from pst_decomp.luo_mehrotra_decomposition import (
    solve_worst_case_distribution,
)
from pst_decomp.matpower_kocuk import build_matpower_root_bounds
from pst_decomp.matpower_perspective import (
    build_matpower_perspective_root_floor,
)
from pst_decomp.matpower_perspective_solver import PerspectiveSolverFailure
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers
from run_case14_13tap_congestion_training import _parallel_ac
from run_case14_13tap_zero_infeasible_early_master_width_screen import (
    _early_master_taps,
)
from run_case14_13tap_zero_infeasible_pressure_continuation import (
    ZERO,
    _zero_infeasibility_certificate,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_strict_bridge_preregistration.json"
)
SCENARIO_OUTPUT = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_strict_bridge_scenario_set_v1.json"
)
RESULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_strict_bridge_gate_v1.json"
)
GO_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_strict_bridge_go_gate_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _complete(row: dict[str, object], gap_tolerance: float) -> bool:
    return (
        row["solver_status"]
        in {"OPTIMAL", "TIME_LIMIT_WITH_SOLUTION", "SUBOPTIMAL_WITH_SOLUTION"}
        and row["physical_status"] == "PASS"
        and row["objective"] is not None
        and row["lower_bound"] is not None
        and row["relative_gap"] is not None
        and float(row["relative_gap"]) <= gap_tolerance * 1.01 + 1e-12
        and row["worker_error"] is None
    )


def _maximum_loading(study, row: dict[str, object]) -> float | None:
    branch_from = row["branch_from_mva"]
    branch_to = row["branch_to_mva"]
    if not branch_from or not branch_to:
        return None
    return max(
        max(abs(float(branch_from[index])), abs(float(branch_to[index])))
        / branch.rate_a_mva
        for index, branch in enumerate(study.network.branches)
        if branch.status > 0 and branch.rate_a_mva > 0.0
    )


def _robust_bound(rows, field: str, nominal, radius: float) -> float:
    values = tuple(float(row[field]) for row in rows)
    probabilities = solve_worst_case_distribution(
        values,
        nominal=nominal,
        total_variation_radius=radius,
    )
    return sum(
        probability * value
        for probability, value in zip(probabilities, values)
    )


def _floor_task(task) -> dict[str, object]:
    (
        scenario_name,
        factors,
        branches,
        core_weight,
        interaction_order,
    ) = task
    study = apply_bus_load_multipliers(
        build_case14_study(tuple(branches)),
        tuple(factors),
    )
    started = time.perf_counter()
    try:
        floor = build_matpower_perspective_root_floor(
            study,
            bounds=build_matpower_root_bounds(study),
            core_weight=float(core_weight),
            anchor_interaction_order=int(interaction_order),
        )
    except PerspectiveSolverFailure as exc:
        cause = exc.__cause__
        return {
            "scenario_name": scenario_name,
            "status": "SOLVER_FAILURE",
            "wall_seconds": time.perf_counter() - started,
            "failure_type": type(exc).__name__,
            "failure_message": str(exc),
            "cause_type": (
                type(cause).__name__ if cause is not None else None
            ),
            "cause_message": str(cause) if cause is not None else None,
        }
    return {
        "scenario_name": scenario_name,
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


def _build_scenario_artifact(
    registration: dict[str, object],
    anchor_factors: tuple[float, ...],
) -> tuple[dict[str, object], object]:
    branches = tuple(int(value) for value in registration["pst"]["branch_indices"])
    study = build_case14_study(branches)
    generator = registration["formal_scenario_generator"]
    scenario_set = build_held_out_pressure_scenario_set(
        study,
        role="INTEGRATION",
        anchor_factors=anchor_factors,
        seed=int(generator["seed"]),
        scenario_count=int(generator["scenario_count"]),
        jitter_weight=float(generator["jitter_weight"]),
        minimum_spatial_factor=float(generator["minimum_spatial_factor"]),
        maximum_spatial_factor=float(generator["maximum_spatial_factor"]),
    )
    artifact = {
        "schema_version": (
            "case14_13tap_zero_infeasible_strict_bridge_scenario_set_v1"
        ),
        "status": "FROZEN_FROM_PREREGISTERED_GENERATOR_BEFORE_AC",
        "role": scenario_set.role,
        "generator_name": scenario_set.generator_name,
        "generator_configuration": dict(
            scenario_set.generator_configuration
        ),
        "scenario_names": list(scenario_set.scenario_names),
        "bus_load_multiplier_rows": [
            list(scenario.bus_load_multipliers)
            for scenario in scenario_set.scenarios
        ],
        "scenario_factor_sha256": [
            scenario.factor_sha256 for scenario in scenario_set.scenarios
        ],
        "nominal_probabilities": list(
            scenario_set.nominal_probabilities
        ),
        "total_variation_radius": float(
            registration["formal_scenario_generator"][
                "total_variation_radius"
            ]
        ),
        "pst_branch_indices": list(branches),
        "scenario_set_fingerprint": scenario_set.fingerprint,
        "anchor_factor_sha256": registration["training_anchor"][
            "factor_sha256"
        ],
        "information_firewall": {
            "contains_only_case_identity_and_load_factors": True,
            "contains_screened_tap_truth": False,
            "contains_screened_objective": False,
            "contains_ac_state": False,
            "contains_master_bound": False,
            "future_master_may_read": True,
        },
    }
    return artifact, scenario_set


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Case14 zero-infeasible AC and strict order-two compatibility gate."
        )
    )
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    for path in (SCENARIO_OUTPUT, RESULT_OUTPUT, GO_OUTPUT):
        if path.exists():
            raise FileExistsError(f"refusing to overwrite frozen artifact: {path}")

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_STRICT_BRIDGE_GATE":
        raise ValueError("case14 strict-bridge registration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    anchor_source = registration["training_anchor"]
    anchor_payload = json.loads(
        (ROOT / anchor_source["path"]).read_text(encoding="utf-8")
    )
    selected = next(
        row
        for row in anchor_payload["profile_records"]
        if math.isclose(
            float(row["alpha"]),
            float(anchor_source["alpha"]),
            abs_tol=1e-12,
        )
    )
    if (
        selected["name"] != anchor_source["profile_name"]
        or selected["factor_sha256"] != anchor_source["factor_sha256"]
        or selected["zero_ac"]["solver_status"] != "INFEASIBLE"
        or selected["far_ac"]["physical_status"] != "PASS"
    ):
        raise ValueError("case14 strict-bridge training anchor drifted")
    anchor_factors = tuple(
        float(value) for value in selected["bus_load_multipliers"]
    )
    scenario_artifact, scenario_set = _build_scenario_artifact(
        registration,
        anchor_factors,
    )
    _write(SCENARIO_OUTPUT, scenario_artifact)

    branches = tuple(int(value) for value in registration["pst"]["branch_indices"])
    far = tuple(int(value) for value in registration["pst"]["far_tap_vector"])
    early = tuple(_early_master_taps(17)[1:])
    taps = tuple(dict.fromkeys((ZERO, *early, far)))
    ac_protocol = registration["ac_gate"]
    ac_tasks = tuple(
        (
            scenario.name,
            tuple(scenario.bus_load_multipliers),
            branches,
            tap,
            float(ac_protocol["time_limit_seconds_per_tap_scenario"]),
            float(ac_protocol["relative_gap_tolerance"]),
        )
        for scenario in scenario_set.scenarios
        for tap in taps
    )
    started = time.perf_counter()
    ac_rows = _parallel_ac(ac_tasks, min(int(args.workers), 4))
    names = tuple(scenario_set.scenario_names)
    by_scenario_tap = {
        (str(row["profile_name"]), tuple(row["tap_vector"])): row
        for row in ac_rows
    }

    def tap_rows(tap):
        return tuple(by_scenario_tap[(name, tap)] for name in names)

    tolerance = float(ac_protocol["relative_gap_tolerance"])

    def robust_pass(tap):
        return all(_complete(row, tolerance) for row in tap_rows(tap))

    robust_early = tuple(tap for tap in early if robust_pass(tap))
    nominal = tuple(float(value) for value in scenario_set.nominal_probabilities)
    radius = float(
        registration["formal_scenario_generator"]["total_variation_radius"]
    )
    far_rows = tap_rows(far)
    far_upper = (
        _robust_bound(far_rows, "objective", nominal, radius)
        if robust_pass(far)
        else math.inf
    )
    early_bounds = []
    for tap in robust_early:
        rows = tap_rows(tap)
        early_bounds.append({
            "tap_vector": list(tap),
            "robust_lower_bound": _robust_bound(
                rows, "lower_bound", nominal, radius
            ),
            "robust_upper_bound": _robust_bound(
                rows, "objective", nominal, radius
            ),
        })
    best_early_upper = min(
        (row["robust_upper_bound"] for row in early_bounds),
        default=math.inf,
    )
    best_early_lower = min(
        (row["robust_lower_bound"] for row in early_bounds),
        default=math.inf,
    )
    observed_advantage = (
        (best_early_upper - far_upper) / best_early_upper
        if math.isfinite(best_early_upper) and math.isfinite(far_upper)
        else None
    )
    conservative_margin = (
        best_early_lower - far_upper
        if math.isfinite(best_early_lower) and math.isfinite(far_upper)
        else None
    )
    study = build_case14_study(branches)
    far_loadings = tuple(
        _maximum_loading(study, row) for row in far_rows
    )
    worker_failures = sum(
        row["worker_error"] is not None for row in ac_rows
    )
    ac_checks = {
        "zero_infeasible_all_formal_scenarios": all(
            _zero_infeasibility_certificate(row) for row in tap_rows(ZERO)
        ),
        "far_physical_all_formal_scenarios": robust_pass(far),
        "far_at_least_10_degrees": max(abs(value) for value in far) >= 4,
        "far_loading_at_least_75_percent_all_scenarios": (
            len(far_loadings) == len(names)
            and all(
                value is not None
                and value >= float(ac_protocol["minimum_far_loading_ratio"])
                for value in far_loadings
            )
        ),
        "at_least_four_robust_first8": sum(
            tap in robust_early for tap in early[:8]
        )
        >= int(ac_protocol["minimum_robust_first8"]),
        "at_least_five_robust_first16": len(robust_early)
        >= int(ac_protocol["minimum_robust_first16"]),
        "observed_far_advantage_at_least_registered_margin": (
            observed_advantage is not None
            and observed_advantage
            >= float(ac_protocol["minimum_observed_far_advantage"])
        ),
        "conservative_far_dominance_positive": (
            conservative_margin is not None and conservative_margin > 0.0
        ),
        "worker_failures_zero": worker_failures == 0,
        "zero_direct_tap_cost": study.tap_cost(ZERO) == 0.0,
    }
    ac_pass = all(ac_checks.values())
    result = {
        "schema_version": (
            "case14_13tap_zero_infeasible_strict_bridge_gate_v1"
        ),
        "status": "PARTIAL_RUNNING_STRICT_BRIDGE_GATE",
        "authorization": "PENDING",
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "scenario_set_artifact": str(SCENARIO_OUTPUT.relative_to(ROOT)),
        "scenario_set_artifact_sha256": _sha256(SCENARIO_OUTPUT),
        "scenario_set_fingerprint": scenario_set.fingerprint,
        "pst": registration["pst"],
        "ac_gate": {
            "pass": ac_pass,
            "checks": ac_checks,
            "robust_early_taps": [list(tap) for tap in robust_early],
            "far_robust_upper_bound": (
                far_upper if math.isfinite(far_upper) else None
            ),
            "early_robust_bounds": early_bounds,
            "best_early_robust_upper_bound": (
                best_early_upper if math.isfinite(best_early_upper) else None
            ),
            "best_early_robust_lower_bound": (
                best_early_lower if math.isfinite(best_early_lower) else None
            ),
            "observed_far_advantage": observed_advantage,
            "conservative_far_dominance_margin": conservative_margin,
            "far_maximum_loading_ratios": list(far_loadings),
            "worker_failure_count": worker_failures,
            "rows": ac_rows,
        },
        "root_gate": {
            "pass": False,
            "executed": False,
            "records": [],
        },
        "wall_seconds": time.perf_counter() - started,
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "information_firewall": registration["information_firewall"],
    }
    _write(RESULT_OUTPUT, result)

    if ac_pass:
        root_protocol = registration["root_gate"]
        root_tasks = tuple(
            (
                scenario.name,
                tuple(scenario.bus_load_multipliers),
                branches,
                float(root_protocol["core_weight"]),
                int(root_protocol["anchor_interaction_order"]),
            )
            for scenario in scenario_set.scenarios
        )
        with ProcessPoolExecutor(
            max_workers=min(int(args.workers), len(root_tasks)),
            mp_context=multiprocessing.get_context("spawn"),
        ) as pool:
            root_records = tuple(pool.map(_floor_task, root_tasks))
        expected = root_protocol["structural_expectation"]
        root_pass = all(
            row["status"] == "PASS"
            and math.isfinite(float(row["floor_value"]))
            and int(row["anchor_count"]) == int(expected["anchor_count"])
            and int(row["cut_count"]) == int(expected["cut_count"])
            and int(row["selector_width"]) == int(expected["selector_width"])
            and row["selector_block_sizes"]
            == expected["selector_block_sizes"]
            and int(row["anchor_count"])
            < int(registration["pst"]["cartesian_size_metadata_only"])
            and float(row["max_dual_objective_gap"])
            <= float(root_protocol["maximum_dual_objective_gap"])
            for row in root_records
        )
        result["root_gate"] = {
            "pass": root_pass,
            "executed": True,
            "records": root_records,
            "noncartesian": all(
                row.get("anchor_count", math.inf)
                < registration["pst"]["cartesian_size_metadata_only"]
                for row in root_records
            ),
        }
    else:
        root_pass = False

    passed = ac_pass and root_pass
    result["status"] = (
        "PASS_CASE14_ZERO_INFEASIBLE_STRICT_BRIDGE_GATE"
        if passed
        else "NO_GO_PARTIAL_CASE14_ZERO_INFEASIBLE_STRICT_BRIDGE"
    )
    result["authorization"] = "GO_M_PREREGISTRATION" if passed else "NO_GO"
    result["wall_seconds"] = time.perf_counter() - started
    _write(RESULT_OUTPUT, result)
    gate = {
        "schema_version": (
            "case14_13tap_zero_infeasible_strict_bridge_go_gate_v1"
        ),
        "authorization": result["authorization"],
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "scenario_set_artifact_sha256": _sha256(SCENARIO_OUTPUT),
        "scenario_set_fingerprint": scenario_set.fingerprint,
        "strict_bridge_result_sha256": _sha256(RESULT_OUTPUT),
        "information_release": "BOOLEAN_GO_AND_HASHES_ONLY",
    }
    _write(GO_OUTPUT, gate)
    print(json.dumps({
        "output": str(RESULT_OUTPUT.relative_to(ROOT)),
        "go_gate": str(GO_OUTPUT.relative_to(ROOT)),
        "authorization": result["authorization"],
        "ac_pass": ac_pass,
        "root_pass": root_pass,
        "robust_early_tap_count": len(robust_early),
        "observed_far_advantage": observed_advantage,
        "conservative_far_dominance_margin": conservative_margin,
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
