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


OUTPUT = ROOT / "results" / "experiments" / "case14_13tap_final_b2_v4.json"


def _ac_audit(bundle, taps, config):
    return run_pglib_robust_ac_audit(
        bundle.scenarios.studies,
        tap_vectors=taps,
        scenario_names=bundle.scenarios.scenario_names,
        scenario_load_multipliers=bundle.scenarios.aggregate_load_multipliers,
        nominal_probabilities=bundle.scenarios.nominal_probabilities,
        total_variation_radius=float(bundle.registration["scenarios"]["total_variation_radius"]),
        audit_kind="BASELINE",
        ac_time_limit_seconds=float(config["ac_recovery_time_limit_seconds_per_scenario"]),
        budget_policy="PER_TAP_SCENARIO",
        global_gap_tolerance=float(config["relative_gap_tolerance"]),
        physical_tolerance=1e-6,
        parallel_workers=int(config["threads"]),
        parallel_backend="spawn_process",
        solver_threads_per_worker=1,
    )


def _complete(audit, tap, tolerance):
    row = next(value for value in audit.tap_rows if value.tap_vector == tuple(tap))
    return (
        row.solver_status == "COMPLETE"
        and row.physical_status == "PASS"
        and math.isfinite(row.lower_bound)
        and math.isfinite(row.upper_bound)
        and row.gap_percent <= 100.0 * tolerance * 1.01 + 1e-9
        and all(scenario.physical_status == "PASS" for scenario in row.scenario_rows)
    )


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case14 final B2 V4")
    bundle = build_case14_final_bundle(require_go=True)
    config = bundle.registration["independent_b2"]
    tolerance = float(config["relative_gap_tolerance"])
    zero = (0, 0, 0, 0)
    zero_audit = _ac_audit(bundle, (zero,), config)
    result = run_pglib_publication_benchmark(
        bundle.study,
        methods=("B2",),
        load_scenario_set=bundle.scenarios,
        total_variation_radius=float(bundle.registration["scenarios"]["total_variation_radius"]),
        direct_use_pobbt=True,
        direct_pobbt_time_limit_seconds=float(config["pobbt_time_limit_seconds"]),
        direct_time_limit_seconds=float(config["misocp_time_limit_seconds"]),
        direct_ac_time_limit_seconds=float(config["ac_recovery_time_limit_seconds_per_scenario"]),
        direct_relative_gap_tolerance=tolerance,
        comparison_core_budget=int(config["threads"]),
        require_nonzero_truth=False,
        run_configuration={
            "case14_final_preregistration_sha256": bundle.registration_sha256,
            "case14_formal_go_gate_sha256": bundle.go_gate_sha256,
            "comparator_input_scope": "frozen_preregistration_public_case_and_boolean_go_only",
            "formal_ac_artifact_opened": "false",
            "training_artifact_opened": "false",
            "m_artifact_opened": "false",
            "m_tap_injected": "false",
            "exhaustive_truth_opened": "false",
            "claim_scope": "CASE14_4PST_13TAP_FORMAL_EVIDENCE",
        },
    )
    row, = result.rows
    selected_audit = _ac_audit(bundle, (row.tap_vector,), config)
    checks = {
        "direct_factorized_selector_complete": (
            row.status == "PASS"
            and math.isfinite(row.lower_bound)
            and math.isfinite(row.upper_bound)
            and row.lower_bound <= row.upper_bound + 1e-6
            and row.gap_percent <= 2.0 + 1e-9
            and row.selector_encoding == "factorized_per_pst_one_hot"
            and row.selector_binary_count == 52
        ),
        "zero_tap_original_ac": _complete(zero_audit, zero, tolerance),
        "selected_tap_original_ac": _complete(selected_audit, row.tap_vector, tolerance),
        "factorized_nonenumeration": (
            not row.active_path_materialized_tap_vectors
            and not row.active_path_uses_exhaustive_truth
            and row.cartesian_tap_vector_count == 28561
        ),
        "scenario_worker_failures_zero": row.scenario_parallel_worker_failure_count == 0,
        "zero_direct_tap_cost": row.tap_cost == 0.0,
    }
    passed = all(checks.values())
    record = {
        "schema_version": "case14_13tap_final_b2_v4",
        "status": "PASS_CASE14_FINAL_B2_V4__PENDING_FINALIZER" if passed else "PARTIAL_CASE14_FINAL_B2_V4",
        "claim_scope": "CASE14_4PST_13TAP_FORMAL_EVIDENCE",
        "preregistration_sha256": bundle.registration_sha256,
        "go_gate_sha256": bundle.go_gate_sha256,
        "comparator_input_firewall": {
            "formal_ac_artifact_opened": False,
            "training_artifact_opened": False,
            "m_artifact_opened": False,
            "m_tap_injected": False,
            "exhaustive_truth_opened": False,
            "cartesian_tap_vectors_materialized": False,
        },
        "zero_tap_original_ac_audit": zero_audit.to_record(),
        "benchmark": result.to_record(),
        "selected_tap_original_ac_audit": selected_audit.to_record(),
        "checks": checks,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    OUTPUT.with_suffix(".md").write_text(
        "# Case14 4-PST 13-Position Independent B2 V4\n\n"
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
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
