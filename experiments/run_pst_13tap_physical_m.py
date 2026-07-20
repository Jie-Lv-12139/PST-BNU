#!/usr/bin/env python3
from __future__ import annotations

import json

from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)
from pst_decomp.pglib_robust_ac_audit import run_pglib_robust_ac_audit
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
    load_physical_go_gate,
)


OUTPUT = ROOT / "results" / "experiments" / "pst_13tap_physical_m_v1.json"


def _selected_ac_audit(bundle, tap, config):
    return run_pglib_robust_ac_audit(
        bundle.scenarios.studies,
        tap_vectors=(tap,),
        scenario_names=bundle.scenarios.scenario_names,
        scenario_load_multipliers=bundle.scenarios.aggregate_load_multipliers,
        nominal_probabilities=bundle.scenarios.nominal_probabilities,
        total_variation_radius=float(
            bundle.registration["scenarios"]["ambiguity_set"]["radius"]
        ),
        audit_kind="BASELINE",
        ac_time_limit_seconds=float(config["oracle_ac_time_limit_seconds"]),
        budget_policy="PER_TAP_SCENARIO",
        global_gap_tolerance=float(config["relative_gap_tolerance"]),
        physical_tolerance=1e-6,
        parallel_workers=int(config["scenario_parallel_workers"]),
        parallel_backend="spawn_process",
        solver_threads_per_worker=int(config["ac_solver_threads_per_worker"]),
    )


def _render(record, benchmark_report):
    row = record["benchmark"]["rows"][0]
    lines = [
        "# PST 13-Position Physical M Evidence",
        "",
        f"Status: `{record['status']}`",
        f"Tap: `{tuple(row['tap_vector'])}`",
        f"Interval: `[{row['lower_bound']}, {row['upper_bound']}]`",
        f"Gap: `{row['gap_percent']}%`",
        f"Far tap: `{record['checks']['selected_tap_far']}`",
        f"Strict Luo: `{row['strict_luo_status']}`",
        f"Integrated Kocuk-Luo: `{row['integrated_kocuk_luo_status']}`",
        f"Branching certificate: `{row['branching_certificate_status']}`",
        f"Selected-tap original AC: `{record['checks']['selected_all_scenarios_original_ac_pass']}`",
        f"Combined distinct tap access: `{row['full_oracle_and_reference_distinct_taps']}/169`",
        "",
        "The final physical closure label remains pending the zero-benefit",
        "comparison and independent firewalled selector comparator.",
        "",
        benchmark_report,
    ]
    return "\n".join(lines)


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite physical M evidence")
    bundle = build_preregistered_physical_bundle()
    gate, gate_path, gate_sha256 = load_physical_go_gate(bundle)
    config = bundle.registration["main_method"]
    radius = float(
        bundle.registration["scenarios"]["ambiguity_set"]["radius"]
    )
    result = run_pglib_publication_benchmark(
        bundle.study,
        methods=("M",),
        load_scenario_set=bundle.scenarios,
        total_variation_radius=radius,
        require_branching_certificate=bool(
            config["require_branching_certificate"]
        ),
        max_spatial_nodes=int(config["max_spatial_nodes"]),
        comparison_core_budget=int(config["comparison_core_budget"]),
        luo_max_wall_seconds=float(config["luo_wall_seconds"]),
        luo_relative_gap_tolerance=float(config["relative_gap_tolerance"]),
        oracle_ac_time_limit_seconds=float(config["oracle_ac_time_limit_seconds"]),
        scenario_parallel_workers=int(config["scenario_parallel_workers"]),
        scenario_parallel_backend="spawn_process",
        ac_solver_threads_per_worker=int(config["ac_solver_threads_per_worker"]),
        obbt_solver_name=str(config["ordinary_obbt_solver"]),
        obbt_solver_threads=int(config["ordinary_obbt_threads"]),
        perspective_obbt_wall_fraction=0.5,
        spatial_continuation_wall_fraction=0.25,
        branching_certificate_wall_fraction=float(
            config["branching_certificate_wall_fraction"]
        ),
        partition_transfer_mode=str(config["partition_transfer_mode"]),
        use_leaf_parametric_cuts=bool(config["use_leaf_parametric_cuts"]),
        leaf_parametric_wall_fraction=float(
            config["leaf_parametric_wall_fraction"]
        ),
        luo_initial_tap_policy=str(config["initial_tap_policy"]),
        require_nonzero_truth=False,
        run_configuration={
            "physical_preregistration_sha256": bundle.registration_sha256,
            "physical_go_gate_path": str(gate_path.relative_to(ROOT)),
            "physical_go_gate_sha256": gate_sha256,
            "physical_go_authorization": gate["authorization"],
            "prescreen_information_read_by_m": "boolean_and_hashes_only",
            "prescreen_artifact_opened_by_m": "false",
            "claim_scope": "THIRTEEN_POSITION_PHYSICAL_EVIDENCE_ONLY",
        },
    )
    row, = result.rows
    selected_audit = _selected_ac_audit(bundle, row.tap_vector, config)
    audit_row, = selected_audit.tap_rows
    access_limit = int(
        bundle.registration["access_accounting"][
            "hard_near_enumeration_distinct_taps"
        ]
    )
    far_threshold = int(
        bundle.registration["far_tap_criterion"]["minimum_max_abs_index"]
    )
    checks = {
        "selected_tap_far": max(abs(value) for value in row.tap_vector)
        >= far_threshold,
        "main_row_pass": row.status == "PASS",
        "strict_luo_pass": row.strict_luo_status == "PASS",
        "integrated_kocuk_luo_pass": (
            row.integrated_kocuk_luo_status == "PASS"
        ),
        "branching_coverage_certificate_pass": (
            row.branching_certificate_status == "PASS"
            and row.branching_certificate_solved_nodes >= 3
            and row.certificate_spatial_nodes > 0
            and row.branching_oracles > 0
        ),
        "missing_dual_leaves_zero": row.missing_dual_leaves == 0,
        "leaf_parametric_failures_zero": not row.leaf_parametric_failures,
        "scenario_worker_failures_zero": (
            row.scenario_parallel_worker_failure_count == 0
        ),
        "selected_all_scenarios_original_ac_pass": (
            audit_row.physical_status == "PASS"
            and all(
                scenario.physical_status == "PASS"
                for scenario in audit_row.scenario_rows
            )
        ),
        "no_cartesian_materialization": (
            not row.active_path_materialized_tap_vectors
        ),
        "no_exhaustive_truth_read": not row.active_path_uses_exhaustive_truth,
        "combined_access_below_near_enumeration_gate": (
            row.full_oracle_and_reference_distinct_taps < access_limit
        ),
    }
    main_pass = all(checks.values())
    record = {
        "schema_version": "pst_13tap_physical_m_v1",
        "status": (
            "PASS_M_STRICT_PHYSICAL__PENDING_ZERO_BENEFIT_AND_COMPARATOR"
            if main_pass else "PARTIAL_M_PHYSICAL"
        ),
        "claim_scope": "THIRTEEN_POSITION_PHYSICAL_EVIDENCE_ONLY",
        "preregistration_path": str(bundle.registration_path.relative_to(ROOT)),
        "preregistration_sha256": bundle.registration_sha256,
        "go_gate_path": str(gate_path.relative_to(ROOT)),
        "go_gate_sha256": gate_sha256,
        "m_input_firewall": {
            "prescreen_artifact_opened": False,
            "prescreen_information": "boolean_go_and_hashes_only",
            "comparator_artifact_opened": False,
            "exhaustive_truth_opened": False,
        },
        "benchmark": result.to_record(),
        "selected_tap_original_ac_audit": selected_audit.to_record(),
        "checks": checks,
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
        "selected_ac_status": audit_row.physical_status,
        "combined_distinct_taps": row.full_oracle_and_reference_distinct_taps,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if main_pass else 2


if __name__ == "__main__":
    raise SystemExit(main())
