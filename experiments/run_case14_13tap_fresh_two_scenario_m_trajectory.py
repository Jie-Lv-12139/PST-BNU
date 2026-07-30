#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from pst_decomp.case14_congestion_protocol import (
    ROOT,
    build_case14_study,
    case14_cycle_branches,
    non_load_case_fingerprint,
)
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)
from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_fresh_two_scenario_m_trajectory_preregistration.json"
)
FULL_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_fresh_two_scenario_m_trajectory_benchmark_v1.json"
)
REPORT_OUTPUT = FULL_OUTPUT.with_suffix(".md")
GATE_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_fresh_two_scenario_m_trajectory_gate_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _load_inputs():
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_M_TRAJECTORY":
        raise ValueError("case14 fresh M trajectory registration is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(
                f"case14 fresh M trajectory source drifted: {source['path']}"
            )

    inputs = registration["input_firewall"]
    go_path = ROOT / inputs["go_gate_path"]
    if _sha256(go_path) != inputs["go_gate_sha256"]:
        raise ValueError("case14 fresh bridge GO gate drifted")
    gate = json.loads(go_path.read_text(encoding="utf-8"))
    expected_gate_keys = {
        "schema_version",
        "authorization",
        "preregistration_sha256",
        "scenario_set_artifact_sha256",
        "scenario_factor_sha256",
        "bridge_result_sha256",
        "information_release",
    }
    if set(gate) != expected_gate_keys:
        raise ValueError("case14 fresh bridge GO gate leaks unexpected fields")
    if (
        gate["authorization"] != "GO_M_PREREGISTRATION"
        or gate["information_release"] != "BOOLEAN_GO_AND_HASHES_ONLY"
    ):
        raise ValueError("case14 fresh M trajectory is not authorized")

    scenario_path = ROOT / inputs["scenario_artifact_path"]
    if _sha256(scenario_path) != inputs["scenario_artifact_sha256"]:
        raise ValueError("case14 fresh factor-only scenario artifact drifted")
    if (
        gate["scenario_set_artifact_sha256"]
        != inputs["scenario_artifact_sha256"]
    ):
        raise ValueError("case14 fresh gate/scenario hash mismatch")
    artifact = json.loads(scenario_path.read_text(encoding="utf-8"))
    firewall = artifact["information_firewall"]
    if firewall != {
        "contains_ac_state": False,
        "contains_master_bound": False,
        "contains_only_case_identity_and_load_factors": True,
        "contains_screened_objective": False,
        "contains_screened_tap_truth": False,
        "future_master_may_read": True,
    }:
        raise ValueError("case14 fresh scenario firewall drifted")
    scenario_registration = registration["scenario"]
    if (
        artifact["scenario_names"] != scenario_registration["names"]
        or artifact["scenario_factor_sha256"]
        != scenario_registration["factor_sha256"]
        or artifact["nominal_probabilities"]
        != scenario_registration["nominal_probabilities"]
        or not math.isclose(
            float(artifact["total_variation_radius"]),
            float(scenario_registration["total_variation_radius"]),
            abs_tol=1e-15,
        )
    ):
        raise ValueError("case14 fresh registered scenario identity drifted")

    branches = tuple(int(value) for value in artifact["pst_branch_indices"])
    study = build_case14_study(branches)
    network = registration["network"]
    if (
        study.network.source_sha256 != network["sha256"]
        or non_load_case_fingerprint(study.network)
        != network["non_load_fingerprint"]
    ):
        raise ValueError("case14 fresh M network identity drifted")
    if (
        study.selector_layout.block_sizes != (13, 13, 13, 13)
        or study.tap_vector_count != 28561
        or study.tap_cost((0, 0, 0, 0)) != 0.0
        or any(
            device.branch_index not in frozenset(case14_cycle_branches())
            for device in study.pst_devices
        )
    ):
        raise ValueError("case14 fresh M PST identity drifted")

    scenarios = build_load_scenario_set_from_bus_factors(
        study,
        role=artifact["role"],
        scenario_names=artifact["scenario_names"],
        bus_load_multiplier_rows=artifact["bus_load_multiplier_rows"],
        nominal_probabilities=artifact["nominal_probabilities"],
        generator_name=artifact["source_generator_name"],
        generator_configuration=artifact[
            "source_generator_configuration"
        ],
    )
    if (
        tuple(row.factor_sha256 for row in scenarios.scenarios)
        != tuple(artifact["scenario_factor_sha256"])
        or scenarios.fingerprint
        != artifact["source_scenario_set_fingerprint"]
    ):
        raise ValueError("case14 fresh M scenario reconstruction drifted")
    return registration, study, scenarios, gate


def _run(registration, study, scenarios, gate):
    algorithm = registration["algorithm"]
    return run_pglib_publication_benchmark(
        study,
        methods=("M",),
        load_scenario_set=scenarios,
        total_variation_radius=float(
            registration["scenario"]["total_variation_radius"]
        ),
        require_branching_certificate=False,
        max_spatial_nodes=int(algorithm["max_spatial_nodes"]),
        comparison_core_budget=int(algorithm["comparison_core_budget"]),
        luo_max_wall_seconds=float(algorithm["luo_wall_seconds"]),
        luo_relative_gap_tolerance=float(
            algorithm["relative_gap_tolerance"]
        ),
        oracle_ac_time_limit_seconds=float(
            algorithm["oracle_ac_time_limit_seconds"]
        ),
        obbt_solver_name=str(algorithm["ordinary_obbt_solver"]),
        obbt_solver_threads=int(algorithm["ordinary_obbt_threads"]),
        perspective_obbt_wall_fraction=float(
            algorithm["perspective_obbt_wall_fraction"]
        ),
        perspective_anchor_interaction_order=int(
            algorithm["perspective_anchor_interaction_order"]
        ),
        fractional_reanchor_interaction_order=int(
            algorithm["fractional_reanchor_interaction_order"]
        ),
        spatial_continuation_wall_fraction=float(
            algorithm["spatial_continuation_wall_fraction"]
        ),
        partition_reference_max_rounds=int(
            algorithm["partition_reference_max_rounds"]
        ),
        partition_transfer_mode=str(
            algorithm["partition_transfer_mode"]
        ),
        use_leaf_parametric_cuts=bool(
            algorithm["use_leaf_parametric_cuts"]
        ),
        leaf_parametric_wall_fraction=float(
            algorithm["leaf_parametric_wall_fraction"]
        ),
        leaf_artificial_penalty=float(
            algorithm["leaf_artificial_penalty"]
        ),
        leaf_local_parametric_obbt_max_targets=0,
        leaf_local_parametric_obbt_wall_fraction=0.4,
        luo_initial_tap_policy=str(algorithm["initial_tap_policy"]),
        require_nonzero_truth=False,
        run_configuration={
            "case14_fresh_m_trajectory_preregistration_sha256": (
                _sha256(PREREGISTRATION)
            ),
            "case14_fresh_bridge_go_gate_sha256": (
                registration["input_firewall"]["go_gate_sha256"]
            ),
            "scenario_artifact_sha256": (
                registration["input_firewall"][
                    "scenario_artifact_sha256"
                ]
            ),
            "m_input_scope": (
                "factor_only_scenario_and_boolean_hash_gate_only"
            ),
            "bridge_ac_or_root_result_opened_by_m": "false",
            "training_artifact_opened_by_m": "false",
            "screened_tap_opened_by_m": "false",
            "cartesian_truth_opened_by_m": "false",
            "go_gate_bridge_result_sha256": gate[
                "bridge_result_sha256"
            ],
            "claim_scope": "TRAINING_TRAJECTORY_NOT_CLOSURE",
        },
    )


def main() -> int:
    if FULL_OUTPUT.exists() or REPORT_OUTPUT.exists() or GATE_OUTPUT.exists():
        raise FileExistsError(
            "refusing to overwrite case14 fresh M trajectory artifacts"
        )
    registration, study, scenarios, gate = _load_inputs()
    result = _run(registration, study, scenarios, gate)
    FULL_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    FULL_OUTPUT.write_text(result.to_json(), encoding="utf-8")
    REPORT_OUTPUT.write_text(
        render_pglib_publication_benchmark_report(result),
        encoding="utf-8",
    )

    if len(result.rows) != 1 or result.rows[0].method != "M":
        raise ValueError("case14 fresh trajectory requires exactly one M row")
    row = result.rows[0]
    cuts = row.cuts_by_family_dict
    thresholds = registration["decision_thresholds"]
    finite_interval = (
        math.isfinite(row.lower_bound)
        and math.isfinite(row.upper_bound)
        and row.lower_bound <= row.upper_bound
    )
    checks = {
        "case_and_domain_identity": (
            result.case == "pglib_opf_case14_ieee"
            and result.pst_count == 4
            and all(
                domain == tuple(range(-6, 7))
                for domain in result.tap_domains
            )
            and result.pst_on_cycle
        ),
        "zero_direct_tap_cost": result.direct_tap_cost == 0.0,
        "factorized_selector": (
            row.selector_encoding == "factorized_per_pst_one_hot"
            and row.selector_binary_count == 52
            and row.cartesian_tap_vector_count == 28561
            and not row.active_path_materialized_tap_vectors
            and not row.active_path_uses_exhaustive_truth
        ),
        "finite_ordered_interval": finite_interval,
        "trajectory_gap": (
            finite_interval
            and row.gap_percent
            <= float(thresholds["maximum_gap_percent"])
        ),
        "far_selected_tap": (
            max(abs(value) for value in row.tap_vector)
            >= int(thresholds["minimum_absolute_tap_index"])
        ),
        "strict_luo": row.strict_luo_status == "PASS",
        "integrated_kocuk_luo": (
            row.integrated_kocuk_luo_status == "PASS"
        ),
        "complete_cglp_created": cuts.get("cglp", 0) >= 1,
        "complete_dual_frontier": (
            row.dual_backed_leaves + row.certified_infeasible_leaves > 0
            and row.missing_dual_leaves == 0
        ),
        "original_ac_physical": (
            row.ac_balance_residual <= 1e-6
            and row.max_limit_violation <= 1e-6
        ),
        "no_worker_failure": (
            row.scenario_parallel_worker_failure_count == 0
        ),
        "nonenumerative_access": (
            row.full_oracle_and_reference_tap_fraction
            <= float(thresholds["maximum_combined_access_fraction"])
        ),
        "persistent_master": row.master_model_build_count <= 1,
    }
    passed = all(checks.values())
    gate_record = {
        "schema_version": (
            "case14_13tap_fresh_two_scenario_m_trajectory_gate_v1"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_FORMAL_M_PREREGISTRATION" if passed else "NO_GO"
        ),
        "checks": checks,
        "trajectory_summary": {
            "row_status": row.status,
            "tap_vector": list(row.tap_vector),
            "lower_bound": row.lower_bound,
            "upper_bound": row.upper_bound,
            "gap_percent": row.gap_percent,
            "strict_luo_status": row.strict_luo_status,
            "integrated_kocuk_luo_status": (
                row.integrated_kocuk_luo_status
            ),
            "termination_reason": row.termination_reason,
            "wall_seconds": row.wall_seconds,
            "master_iterations": row.master_iterations,
            "scenario_oracle_calls": row.scenario_oracle_calls,
            "unique_tap_vectors_evaluated": (
                row.unique_tap_vectors_evaluated
            ),
            "combined_tap_access": (
                row.full_oracle_and_reference_distinct_taps
            ),
            "combined_tap_access_fraction": (
                row.full_oracle_and_reference_tap_fraction
            ),
            "dual_backed_leaves": row.dual_backed_leaves,
            "certified_infeasible_leaves": (
                row.certified_infeasible_leaves
            ),
            "missing_dual_leaves": row.missing_dual_leaves,
            "cuts_by_family": cuts,
            "ac_balance_residual": row.ac_balance_residual,
            "max_limit_violation": row.max_limit_violation,
            "master_model_build_count": row.master_model_build_count,
            "master_logical_solve_count": row.master_logical_solve_count,
            "master_reoptimization_count": (
                row.master_reoptimization_count
            ),
        },
        "full_benchmark_path": str(FULL_OUTPUT.relative_to(ROOT)),
        "full_benchmark_sha256": _sha256(FULL_OUTPUT),
        "report_path": str(REPORT_OUTPUT.relative_to(ROOT)),
        "report_sha256": _sha256(REPORT_OUTPUT),
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "input_firewall": registration["input_firewall"],
        "claim_status": "PARTIAL_NOT_COMPLETE",
    }
    _write_json(GATE_OUTPUT, gate_record)
    print(
        json.dumps(
            {
                "gate_output": str(GATE_OUTPUT.relative_to(ROOT)),
                "screen_result": gate_record["screen_result"],
                "checks": checks,
                "trajectory_summary": gate_record["trajectory_summary"],
            },
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
    )
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
