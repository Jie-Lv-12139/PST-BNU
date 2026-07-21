#!/usr/bin/env python3
from __future__ import annotations

import json
import math

from pst_decomp.case14_13tap_final import ROOT, build_case14_final_bundle
from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)
from pst_decomp.pglib_robust_ac_audit import run_pglib_robust_ac_audit


OUTPUT = ROOT / "results" / "experiments" / "case14_13tap_final_m_v4.json"


def _selected_ac_audit(bundle, tap, config):
    return run_pglib_robust_ac_audit(
        bundle.scenarios.studies,
        tap_vectors=(tap,),
        scenario_names=bundle.scenarios.scenario_names,
        scenario_load_multipliers=bundle.scenarios.aggregate_load_multipliers,
        nominal_probabilities=bundle.scenarios.nominal_probabilities,
        total_variation_radius=float(bundle.registration["scenarios"]["total_variation_radius"]),
        audit_kind="BASELINE",
        ac_time_limit_seconds=float(config["ac_audit_time_limit_seconds_per_scenario"]),
        budget_policy="PER_TAP_SCENARIO",
        global_gap_tolerance=float(config["ac_audit_relative_gap_tolerance"]),
        physical_tolerance=1e-6,
        parallel_workers=int(config["scenario_parallel_workers"]),
        parallel_backend="spawn_process",
        solver_threads_per_worker=int(config["ac_solver_threads_per_worker"]),
    )


def _complete_ac_pass(audit, tolerance):
    row, = audit.tap_rows
    return (
        row.solver_status == "COMPLETE"
        and row.physical_status == "PASS"
        and math.isfinite(row.lower_bound)
        and math.isfinite(row.upper_bound)
        and row.gap_percent <= 100.0 * float(tolerance) * 1.01 + 1e-9
        and all(scenario.physical_status == "PASS" for scenario in row.scenario_rows)
    )


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case14 final M V4")
    bundle = build_case14_final_bundle(require_go=True)
    config = bundle.registration["final_m"]
    result = run_pglib_publication_benchmark(
        bundle.study,
        methods=("M",),
        load_scenario_set=bundle.scenarios,
        total_variation_radius=float(bundle.registration["scenarios"]["total_variation_radius"]),
        require_branching_certificate=bool(config["require_branching_certificate"]),
        max_spatial_nodes=int(config["max_spatial_nodes"]),
        comparison_core_budget=int(config["comparison_core_budget"]),
        luo_max_wall_seconds=float(config["luo_wall_seconds"]),
        luo_relative_gap_tolerance=float(config["relative_gap_tolerance"]),
        oracle_ac_time_limit_seconds=float(config["oracle_ac_time_limit_seconds"]),
        obbt_solver_name=str(config["ordinary_obbt_solver"]),
        obbt_solver_threads=int(config["ordinary_obbt_threads"]),
        perspective_obbt_wall_fraction=float(config["perspective_obbt_wall_fraction"]),
        perspective_anchor_interaction_order=int(config["perspective_anchor_interaction_order"]),
        fractional_reanchor_interaction_order=int(config["fractional_reanchor_interaction_order"]),
        spatial_continuation_wall_fraction=float(config["spatial_continuation_wall_fraction"]),
        branching_certificate_wall_fraction=float(config["branching_certificate_wall_fraction"]),
        partition_reference_max_rounds=int(config["partition_reference_max_rounds"]),
        partition_transfer_mode=str(config["partition_transfer_mode"]),
        use_leaf_parametric_cuts=bool(config["use_leaf_parametric_cuts"]),
        leaf_parametric_wall_fraction=float(config["leaf_parametric_wall_fraction"]),
        luo_initial_tap_policy=str(config["initial_tap_policy"]),
        require_nonzero_truth=False,
        run_configuration={
            "case14_final_preregistration_sha256": bundle.registration_sha256,
            "case14_formal_go_gate_sha256": bundle.go_gate_sha256,
            "m_input_scope": "frozen_preregistration_public_case_and_boolean_go_only",
            "formal_ac_artifact_opened_by_m": "false",
            "training_artifact_opened_by_m": "false",
            "b2_artifact_opened_by_m": "false",
            "exhaustive_truth_opened_by_m": "false",
            "claim_scope": "CASE14_4PST_13TAP_FORMAL_EVIDENCE",
        },
    )
    row, = result.rows
    selected_audit = _selected_ac_audit(bundle, row.tap_vector, config)
    tolerance = float(config["ac_audit_relative_gap_tolerance"])
    family = row.cuts_by_family_dict
    scientific_checks = {
        "far_tap_selection": max(abs(value) for value in row.tap_vector) >= 4,
        "original_ac": _complete_ac_pass(selected_audit, tolerance),
        "strict_luo": row.strict_luo_status == "PASS",
        "integrated_kocuk_luo": row.integrated_kocuk_luo_status == "PASS",
        "m_gap_at_most_2_percent": row.gap_percent <= 2.0 + 1e-9,
        "factorized_nonenumeration": (
            row.selector_encoding == "factorized_per_pst_one_hot"
            and row.selector_binary_count == 52
            and row.cartesian_tap_vector_count == 28561
            and not row.active_path_materialized_tap_vectors
            and not row.active_path_uses_exhaustive_truth
        ),
    }
    integrity_checks = {
        "finite_certified_interval": (
            math.isfinite(row.lower_bound)
            and math.isfinite(row.upper_bound)
            and row.lower_bound <= row.upper_bound + 1e-6
        ),
        "scenario_worker_failures_zero": row.scenario_parallel_worker_failure_count == 0,
        "zero_direct_tap_cost": row.tap_cost == 0.0,
    }
    passed = all(scientific_checks.values()) and all(integrity_checks.values())
    diagnostics = {
        "benchmark_row_status": row.status,
        "termination_reason": row.termination_reason,
        "relative_gap_percent": row.gap_percent,
        "certificate_width": row.upper_bound - row.lower_bound,
        "combined_distinct_taps": row.full_oracle_and_reference_distinct_taps,
        "combined_access_fraction": row.full_oracle_and_reference_tap_fraction,
        "fractional_rows": family.get("partition_fractional_reanchor_master", 0),
        "baseline_rows": family.get("partition_baseline_master", 0),
        "pareto_rows": family.get("partition_pareto_master", 0),
        "branching_certificate_status": row.branching_certificate_status,
        "branching_certificate_solved_nodes": row.branching_certificate_solved_nodes,
    }
    record = {
        "schema_version": "case14_13tap_final_m_v4",
        "status": "PASS_CASE14_FINAL_M_V4__PENDING_B2_FINALIZER" if passed else "PARTIAL_CASE14_FINAL_M_V4",
        "claim_scope": "CASE14_4PST_13TAP_FORMAL_EVIDENCE",
        "preregistration_sha256": bundle.registration_sha256,
        "go_gate_sha256": bundle.go_gate_sha256,
        "m_input_firewall": {
            "formal_ac_artifact_opened": False,
            "training_artifact_opened": False,
            "b2_artifact_opened": False,
            "exhaustive_truth_opened": False,
            "cartesian_tap_vectors_materialized": False,
        },
        "benchmark": result.to_record(),
        "selected_tap_original_ac_audit": selected_audit.to_record(),
        "scientific_checks": scientific_checks,
        "integrity_checks": integrity_checks,
        "diagnostics": diagnostics,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    OUTPUT.with_suffix(".md").write_text(
        "# Case14 4-PST 13-Position Final M V4\n\n"
        f"Status: `{record['status']}`\n\n"
        + render_pglib_publication_benchmark_report(result),
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": record["status"],
        "tap_vector": list(row.tap_vector),
        "lower_bound": row.lower_bound,
        "upper_bound": row.upper_bound,
        "gap_percent": row.gap_percent,
        "strict_luo_status": row.strict_luo_status,
        "integrated_kocuk_luo_status": row.integrated_kocuk_luo_status,
        "combined_distinct_taps": row.full_oracle_and_reference_distinct_taps,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
