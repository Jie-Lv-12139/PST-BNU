#!/usr/bin/env python3
from __future__ import annotations

import json
import math

from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)
from pst_decomp.pglib_robust_ac_audit import run_pglib_robust_ac_audit
from pst_decomp.pst_13tap_physical import ROOT
from pst_decomp.pst_13tap_physical_final_v4 import (
    build_physical_final_v4_bundle,
)


OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "pst_13tap_physical_final_m_v4.json"
)


def _selected_ac_audit(physical, tap, config):
    return run_pglib_robust_ac_audit(
        physical.scenarios.studies,
        tap_vectors=(tap,),
        scenario_names=physical.scenarios.scenario_names,
        scenario_load_multipliers=(
            physical.scenarios.aggregate_load_multipliers
        ),
        nominal_probabilities=physical.scenarios.nominal_probabilities,
        total_variation_radius=float(
            physical.registration["scenarios"]["ambiguity_set"]["radius"]
        ),
        audit_kind="BASELINE",
        ac_time_limit_seconds=float(
            config["ac_audit_time_limit_seconds_per_scenario"]
        ),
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
        and all(
            scenario.physical_status == "PASS"
            for scenario in row.scenario_rows
        )
    )


def _render(record, benchmark_report):
    row = record["benchmark"]["rows"][0]
    diagnostics = record["diagnostics"]
    lines = [
        "# PST 13-Position Final M V4",
        "",
        f"Status: `{record['status']}`",
        f"Tap: `{tuple(row['tap_vector'])}`",
        f"Interval: `[{row['lower_bound']}, {row['upper_bound']}]`",
        f"Gap: `{row['gap_percent']}%`",
        f"Strict Luo: `{row['strict_luo_status']}`",
        f"Integrated Kocuk-Luo: `{row['integrated_kocuk_luo_status']}`",
        f"Original AC: `{record['scientific_checks']['original_ac']}`",
        f"Combined access: `{diagnostics['combined_distinct_taps']}/169`",
        f"Fractional/baseline/Pareto rows: "
        f"`{diagnostics['fractional_rows']}` / "
        f"`{diagnostics['baseline_rows']}` / "
        f"`{diagnostics['pareto_rows']}`",
        "",
        "Pareto row count and tap-access fraction are diagnostics, not hard",
        "acceptance thresholds. The final benefit test is deferred to the",
        "firewalled B2/finalizer stage.",
        "",
        benchmark_report,
    ]
    return "\n".join(lines)


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite final physical M V4")
    bundle = build_physical_final_v4_bundle()
    physical = bundle.physical
    config = bundle.registration["final_m"]
    radius = float(
        physical.registration["scenarios"]["ambiguity_set"]["radius"]
    )
    result = run_pglib_publication_benchmark(
        physical.study,
        methods=("M",),
        load_scenario_set=physical.scenarios,
        total_variation_radius=radius,
        require_branching_certificate=bool(
            config["require_branching_certificate"]
        ),
        max_spatial_nodes=int(config["max_spatial_nodes"]),
        comparison_core_budget=int(config["comparison_core_budget"]),
        luo_max_wall_seconds=float(config["luo_wall_seconds"]),
        luo_relative_gap_tolerance=float(config["relative_gap_tolerance"]),
        oracle_ac_time_limit_seconds=float(
            config["oracle_ac_time_limit_seconds"]
        ),
        obbt_solver_name=str(config["ordinary_obbt_solver"]),
        obbt_solver_threads=int(config["ordinary_obbt_threads"]),
        perspective_obbt_wall_fraction=float(
            config["perspective_obbt_wall_fraction"]
        ),
        perspective_anchor_interaction_order=int(
            config["perspective_anchor_interaction_order"]
        ),
        fractional_reanchor_interaction_order=int(
            config["fractional_reanchor_interaction_order"]
        ),
        spatial_continuation_wall_fraction=float(
            config["spatial_continuation_wall_fraction"]
        ),
        branching_certificate_wall_fraction=float(
            config["branching_certificate_wall_fraction"]
        ),
        partition_reference_max_rounds=int(
            config["partition_reference_max_rounds"]
        ),
        partition_transfer_mode=str(config["partition_transfer_mode"]),
        use_leaf_parametric_cuts=bool(config["use_leaf_parametric_cuts"]),
        leaf_parametric_wall_fraction=float(
            config["leaf_parametric_wall_fraction"]
        ),
        luo_initial_tap_policy=str(config["initial_tap_policy"]),
        require_nonzero_truth=False,
        run_configuration={
            "final_v4_preregistration_sha256": bundle.registration_sha256,
            "base_physical_preregistration_sha256": (
                physical.registration_sha256
            ),
            "m_input_scope": "frozen_final_preregistration_and_public_case_only",
            "b2_artifact_opened_by_m": "false",
            "exhaustive_truth_opened_by_m": "false",
            "claim_scope": "THIRTEEN_POSITION_FINAL_PHYSICAL_EVIDENCE",
        },
    )
    row, = result.rows
    selected_audit = _selected_ac_audit(physical, row.tap_vector, config)
    family = row.cuts_by_family_dict
    far_threshold = int(
        bundle.registration["scientific_acceptance"][
            "far_tap_minimum_max_abs_index"
        ]
    )
    ac_tolerance = float(config["ac_audit_relative_gap_tolerance"])
    scientific_checks = {
        "far_tap_selection": (
            bool(row.tap_vector)
            and max(abs(value) for value in row.tap_vector) >= far_threshold
        ),
        "original_ac": _complete_ac_pass(selected_audit, ac_tolerance),
        "strict_luo": row.strict_luo_status == "PASS",
        "integrated_kocuk_luo": (
            row.integrated_kocuk_luo_status == "PASS"
        ),
        "factorized_nonenumeration": (
            row.selector_encoding == "factorized_per_pst_one_hot"
            and row.selector_binary_count == 26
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
        "scenario_worker_failures_zero": (
            row.scenario_parallel_worker_failure_count == 0
        ),
        "zero_direct_tap_cost": row.tap_cost == 0.0,
    }
    m_pass = all(scientific_checks.values()) and all(integrity_checks.values())
    diagnostics = {
        "benchmark_row_status": row.status,
        "termination_reason": row.termination_reason,
        "relative_gap_percent": row.gap_percent,
        "certificate_width": row.upper_bound - row.lower_bound,
        "combined_distinct_taps": row.full_oracle_and_reference_distinct_taps,
        "combined_access_fraction": row.full_oracle_and_reference_tap_fraction,
        "fractional_rows": family.get(
            "partition_fractional_reanchor_master", 0
        ),
        "baseline_rows": family.get("partition_baseline_master", 0),
        "pareto_rows": family.get("partition_pareto_master", 0),
        "partition_reference_failures": family.get(
            "partition_reference_failure", 0
        ),
        "partition_selection_failures": family.get(
            "partition_reference_selection_failure", 0
        ),
        "partition_selection_fallbacks": family.get(
            "partition_reference_selection_fallback", 0
        ),
        "feasibility_no_goods": family.get("feasibility_no_good", 0),
        "branching_certificate_status": row.branching_certificate_status,
        "branching_certificate_solved_nodes": (
            row.branching_certificate_solved_nodes
        ),
    }
    record = {
        "schema_version": "pst_13tap_physical_final_m_v4",
        "status": (
            "PASS_FINAL_M_V4__PENDING_INDEPENDENT_B2_AND_BENEFIT"
            if m_pass else "PARTIAL_FINAL_M_V4"
        ),
        "claim_scope": "THIRTEEN_POSITION_FINAL_PHYSICAL_EVIDENCE",
        "preregistration_path": str(
            bundle.registration_path.relative_to(ROOT)
        ),
        "preregistration_sha256": bundle.registration_sha256,
        "base_physical_preregistration_sha256": physical.registration_sha256,
        "m_input_firewall": {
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
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(
        _render(record, render_pglib_publication_benchmark_report(result)),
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
        "diagnostic_pareto_rows": diagnostics["pareto_rows"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if m_pass else 2


if __name__ == "__main__":
    raise SystemExit(main())
