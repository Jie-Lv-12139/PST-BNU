#!/usr/bin/env python3
from __future__ import annotations

import json
import math
import time
from pathlib import Path

from pst_decomp.case14_congestion_protocol import (
    ROOT,
    build_case14_study,
    build_held_out_pressure_scenario_set,
)
from run_case14_13tap_congestion_training import _parallel_ac
from run_case14_13tap_zero_infeasible_early_master_width_screen import (
    _early_master_taps,
)
from run_case14_13tap_zero_infeasible_pressure_continuation import (
    ZERO,
    _zero_infeasibility_certificate,
)
from run_case14_13tap_zero_infeasible_strict_bridge_gate import (
    _complete,
    _floor_task,
    _maximum_loading,
    _robust_bound,
    _sha256,
    _write,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_fresh_two_scenario_bridge_preregistration.json"
)
SCENARIO_OUTPUT = (
    ROOT
    / "experiments"
    / "case14_13tap_fresh_two_scenario_set_v1.json"
)
RESULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_fresh_two_scenario_bridge_gate_v1.json"
)
GO_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_fresh_two_scenario_bridge_go_gate_v1.json"
)


def _build_scenario_set(
    registration: dict[str, object],
    anchor_factors: tuple[float, ...],
):
    branches = tuple(int(value) for value in registration["pst"]["branch_indices"])
    study = build_case14_study(branches)
    generator = registration["formal_scenario_generator"]
    generated = build_held_out_pressure_scenario_set(
        study,
        role="INTEGRATION",
        anchor_factors=anchor_factors,
        seed=int(generator["seed"]),
        scenario_count=int(generator["generated_row_count"]),
        jitter_weight=float(generator["jitter_weight"]),
        minimum_spatial_factor=float(generator["minimum_spatial_factor"]),
        maximum_spatial_factor=float(generator["maximum_spatial_factor"]),
    )
    selected_index = int(generator["selected_held_out_row_index"])
    if selected_index <= 0 or selected_index >= len(generated.scenarios):
        raise ValueError("the formal row must be a generated held-out draw")
    scenarios = (generated.scenarios[0], generated.scenarios[selected_index])
    names = tuple(scenario.name for scenario in scenarios)
    if names != (
        "formal_anchor",
        f"formal_seed{int(generator['seed'])}_draw{selected_index:02d}",
    ):
        raise ValueError("unexpected case14 held-out scenario ordering")
    artifact = {
        "schema_version": "case14_13tap_fresh_two_scenario_set_v1",
        "status": "FROZEN_FROM_PREREGISTERED_GENERATOR_BEFORE_AC",
        "role": "INTEGRATION",
        "scenario_names": list(names),
        "bus_load_multiplier_rows": [
            list(scenario.bus_load_multipliers) for scenario in scenarios
        ],
        "scenario_factor_sha256": [
            scenario.factor_sha256 for scenario in scenarios
        ],
        "nominal_probabilities": [0.5, 0.5],
        "total_variation_radius": float(generator["total_variation_radius"]),
        "pst_branch_indices": list(branches),
        "source_generator_name": generated.generator_name,
        "source_generator_configuration": dict(
            generated.generator_configuration
        ),
        "source_scenario_set_fingerprint": generated.fingerprint,
        "selected_held_out_row_index": selected_index,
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
    return artifact, scenarios


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Fresh two-scenario case14 AC and unchanged order-two root gate."
        )
    )
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    for path in (SCENARIO_OUTPUT, RESULT_OUTPUT, GO_OUTPUT):
        if path.exists():
            raise FileExistsError(f"refusing to overwrite frozen artifact: {path}")

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_FRESH_TWO_SCENARIO_BRIDGE":
        raise ValueError("case14 fresh two-scenario registration is inactive")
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
        raise ValueError("case14 fresh-bridge training anchor drifted")
    anchor_factors = tuple(
        float(value) for value in selected["bus_load_multipliers"]
    )
    scenario_artifact, scenarios = _build_scenario_set(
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
        for scenario in scenarios
        for tap in taps
    )
    started = time.perf_counter()
    ac_rows = _parallel_ac(ac_tasks, min(max(int(args.workers), 1), 4))
    by_scenario_tap = {
        (str(row["profile_name"]), tuple(row["tap_vector"])): row
        for row in ac_rows
    }
    names = tuple(scenario.name for scenario in scenarios)

    def tap_rows(tap):
        return tuple(by_scenario_tap[(name, tap)] for name in names)

    tolerance = float(ac_protocol["relative_gap_tolerance"])

    def robust_pass(tap):
        return all(_complete(row, tolerance) for row in tap_rows(tap))

    zero_rows = tap_rows(ZERO)
    zero_exact_infeasible = any(
        _zero_infeasibility_certificate(row) for row in zero_rows
    )
    zero_robust_physical = robust_pass(ZERO)
    zero_resolved = all(
        _complete(row, tolerance)
        or _zero_infeasibility_certificate(row)
        for row in zero_rows
    )
    robust_early = tuple(tap for tap in early if robust_pass(tap))
    far_rows = tap_rows(far)
    nominal = (0.5, 0.5)
    radius = float(
        registration["formal_scenario_generator"]["total_variation_radius"]
    )
    far_upper = (
        _robust_bound(far_rows, "objective", nominal, radius)
        if robust_pass(far)
        else math.inf
    )
    early_bounds = [
        {
            "tap_vector": list(tap),
            "robust_lower_bound": _robust_bound(
                tap_rows(tap), "lower_bound", nominal, radius
            ),
            "robust_upper_bound": _robust_bound(
                tap_rows(tap), "objective", nominal, radius
            ),
        }
        for tap in robust_early
    ]
    best_early_upper = min(
        (row["robust_upper_bound"] for row in early_bounds),
        default=math.inf,
    )
    best_early_lower = min(
        (row["robust_lower_bound"] for row in early_bounds),
        default=math.inf,
    )
    near_observed_advantage = (
        (best_early_upper - far_upper) / best_early_upper
        if math.isfinite(best_early_upper) and math.isfinite(far_upper)
        else None
    )
    near_conservative_margin = (
        best_early_lower - far_upper
        if math.isfinite(best_early_lower) and math.isfinite(far_upper)
        else None
    )
    zero_conservative_advantage = None
    if zero_robust_physical and math.isfinite(far_upper):
        zero_lower = _robust_bound(
            zero_rows, "lower_bound", nominal, radius
        )
        zero_conservative_advantage = (zero_lower - far_upper) / zero_lower

    study = build_case14_study(branches)
    far_loadings = tuple(
        _maximum_loading(study, row) for row in far_rows
    )
    worker_failures = sum(
        row["worker_error"] is not None for row in ac_rows
    )
    ac_checks = {
        "zero_resolved_physical_or_exact_infeasible_all_scenarios": zero_resolved,
        "zero_excluded_by_at_least_one_exact_infeasible_scenario": (
            zero_exact_infeasible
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
        "near_observed_advantage_at_least_registered_margin": (
            near_observed_advantage is not None
            and near_observed_advantage
            >= float(ac_protocol["minimum_near_observed_advantage"])
        ),
        "near_conservative_dominance_positive": (
            near_conservative_margin is not None
            and near_conservative_margin > 0.0
        ),
        "physical_zero_has_five_percent_conservative_advantage_or_is_excluded": (
            zero_exact_infeasible
            or (
                zero_conservative_advantage is not None
                and zero_conservative_advantage
                >= float(
                    ac_protocol[
                        "minimum_conservative_far_advantage_over_physical_zero"
                    ]
                )
            )
        ),
        "worker_failures_zero": worker_failures == 0,
        "zero_direct_tap_cost": study.tap_cost(ZERO) == 0.0,
    }
    ac_pass = all(ac_checks.values())
    result = {
        "schema_version": "case14_13tap_fresh_two_scenario_bridge_gate_v1",
        "status": "PARTIAL_RUNNING_FRESH_TWO_SCENARIO_GATE",
        "authorization": "PENDING",
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "scenario_set_artifact": str(SCENARIO_OUTPUT.relative_to(ROOT)),
        "scenario_set_artifact_sha256": _sha256(SCENARIO_OUTPUT),
        "scenario_factor_sha256": scenario_artifact[
            "scenario_factor_sha256"
        ],
        "pst": registration["pst"],
        "ac_gate": {
            "pass": ac_pass,
            "checks": ac_checks,
            "zero_disposition": (
                "EXCLUDED_BY_EXACT_INFEASIBLE_SCENARIO"
                if zero_exact_infeasible
                else "ROBUSTLY_PHYSICAL"
                if zero_robust_physical
                else "UNRESOLVED"
            ),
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
            "near_observed_advantage": near_observed_advantage,
            "near_conservative_margin": near_conservative_margin,
            "zero_conservative_advantage": zero_conservative_advantage,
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
        root_records = tuple(
            _floor_task(
                (
                    scenario.name,
                    tuple(scenario.bus_load_multipliers),
                    branches,
                    float(root_protocol["core_weight"]),
                    int(root_protocol["anchor_interaction_order"]),
                )
            )
            for scenario in scenarios
        )
        expected = root_protocol["structural_expectation"]
        root_pass = all(
            row["status"] == "PASS"
            and math.isfinite(float(row["floor_value"]))
            and int(row["anchor_count"]) == int(expected["anchor_count"])
            and int(row["cut_count"]) == int(expected["cut_count"])
            and int(row["selector_width"]) == int(expected["selector_width"])
            and row["selector_block_sizes"] == expected["selector_block_sizes"]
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
        "PASS_CASE14_FRESH_TWO_SCENARIO_BRIDGE_GATE"
        if passed
        else "NO_GO_PARTIAL_CASE14_FRESH_TWO_SCENARIO_BRIDGE"
    )
    result["authorization"] = "GO_M_PREREGISTRATION" if passed else "NO_GO"
    result["wall_seconds"] = time.perf_counter() - started
    _write(RESULT_OUTPUT, result)
    gate = {
        "schema_version": (
            "case14_13tap_fresh_two_scenario_bridge_go_gate_v1"
        ),
        "authorization": result["authorization"],
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "scenario_set_artifact_sha256": _sha256(SCENARIO_OUTPUT),
        "scenario_factor_sha256": scenario_artifact[
            "scenario_factor_sha256"
        ],
        "bridge_result_sha256": _sha256(RESULT_OUTPUT),
        "information_release": "BOOLEAN_GO_AND_HASHES_ONLY",
    }
    _write(GO_OUTPUT, gate)
    print(
        json.dumps(
            {
                "output": str(RESULT_OUTPUT.relative_to(ROOT)),
                "go_gate": str(GO_OUTPUT.relative_to(ROOT)),
                "authorization": result["authorization"],
                "ac_pass": ac_pass,
                "root_pass": root_pass,
                "zero_disposition": result["ac_gate"]["zero_disposition"],
                "robust_early_tap_count": len(robust_early),
                "near_observed_advantage": near_observed_advantage,
                "near_conservative_margin": near_conservative_margin,
                "zero_conservative_advantage": zero_conservative_advantage,
                "wall_seconds": result["wall_seconds"],
            },
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
    )
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
