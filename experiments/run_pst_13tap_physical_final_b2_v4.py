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
    / "pst_13tap_physical_final_b2_v4.json"
)


def _original_ac_audit(physical, taps, config):
    return run_pglib_robust_ac_audit(
        physical.scenarios.studies,
        tap_vectors=taps,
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
            config["ac_recovery_time_limit_seconds_per_scenario"]
        ),
        budget_policy="PER_TAP_SCENARIO",
        global_gap_tolerance=float(config["relative_gap_tolerance"]),
        physical_tolerance=1e-6,
        parallel_workers=int(config["threads"]),
        parallel_backend="spawn_process",
        solver_threads_per_worker=1,
    )


def _audit_row(audit, tap):
    return next(row for row in audit.tap_rows if row.tap_vector == tuple(tap))


def _complete_ac_pass(audit, tap, tolerance):
    row = _audit_row(audit, tap)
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
    return "\n".join((
        "# PST 13-Position Final Independent B2 V4",
        "",
        f"Status: `{record['status']}`",
        f"B2 tap: `{tuple(row['tap_vector'])}`",
        f"B2 interval: `[{row['lower_bound']}, {row['upper_bound']}]`",
        f"B2 gap: `{row['gap_percent']}%`",
        f"Zero-tap original AC: "
        f"`{record['checks']['zero_tap_original_ac']}`",
        f"Selected-tap original AC: "
        f"`{record['checks']['selected_tap_original_ac']}`",
        f"Factorized nonenumeration: "
        f"`{record['checks']['factorized_nonenumeration']}`",
        "",
        "B2 reads the frozen preregistration and public case only. It does not",
        "open M output, inject an M tap, or read exhaustive truth.",
        "",
        benchmark_report,
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite final physical B2 V4")
    bundle = build_physical_final_v4_bundle()
    physical = bundle.physical
    config = bundle.registration["independent_b2"]
    zero = tuple(0 for _ in physical.study.pst_devices)
    zero_audit = _original_ac_audit(physical, (zero,), config)
    tolerance = float(config["relative_gap_tolerance"])
    result = run_pglib_publication_benchmark(
        physical.study,
        methods=("B2",),
        load_scenario_set=physical.scenarios,
        total_variation_radius=float(
            physical.registration["scenarios"]["ambiguity_set"]["radius"]
        ),
        direct_use_pobbt=True,
        direct_pobbt_time_limit_seconds=float(
            config["pobbt_time_limit_seconds"]
        ),
        direct_time_limit_seconds=float(config["misocp_time_limit_seconds"]),
        direct_ac_time_limit_seconds=float(
            config["ac_recovery_time_limit_seconds_per_scenario"]
        ),
        direct_relative_gap_tolerance=tolerance,
        comparison_core_budget=int(config["threads"]),
        require_nonzero_truth=False,
        run_configuration={
            "final_v4_preregistration_sha256": bundle.registration_sha256,
            "base_physical_preregistration_sha256": (
                physical.registration_sha256
            ),
            "comparator_input_scope": (
                "frozen_preregistration_public_case_and_own_zero_ac_only"
            ),
            "m_artifact_opened": "false",
            "m_tap_injected": "false",
            "exhaustive_truth_opened": "false",
            "claim_scope": "THIRTEEN_POSITION_FINAL_PHYSICAL_EVIDENCE",
        },
    )
    row, = result.rows
    selected_audit = _original_ac_audit(
        physical,
        (row.tap_vector,),
        config,
    )
    checks = {
        "direct_factorized_selector_complete": (
            row.status == "PASS"
            and math.isfinite(row.lower_bound)
            and math.isfinite(row.upper_bound)
            and row.lower_bound <= row.upper_bound + 1e-6
            and row.gap_percent <= 100.0 * tolerance * 1.01 + 1e-9
            and row.selector_encoding == "factorized_per_pst_one_hot"
            and row.selector_binary_count == 26
        ),
        "zero_tap_original_ac": _complete_ac_pass(
            zero_audit,
            zero,
            tolerance,
        ),
        "selected_tap_original_ac": _complete_ac_pass(
            selected_audit,
            row.tap_vector,
            tolerance,
        ),
        "factorized_nonenumeration": (
            not row.active_path_materialized_tap_vectors
            and not row.active_path_uses_exhaustive_truth
            and row.cartesian_tap_vector_count == 169
        ),
        "scenario_worker_failures_zero": (
            row.scenario_parallel_worker_failure_count == 0
        ),
        "zero_direct_tap_cost": row.tap_cost == 0.0,
    }
    b2_pass = all(checks.values())
    record = {
        "schema_version": "pst_13tap_physical_final_b2_v4",
        "status": (
            "PASS_FINAL_B2_V4__PENDING_FINALIZER"
            if b2_pass else "PARTIAL_FINAL_B2_V4"
        ),
        "claim_scope": "THIRTEEN_POSITION_FINAL_PHYSICAL_EVIDENCE",
        "preregistration_path": str(
            bundle.registration_path.relative_to(ROOT)
        ),
        "preregistration_sha256": bundle.registration_sha256,
        "base_physical_preregistration_sha256": physical.registration_sha256,
        "comparator_input_firewall": {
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
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if b2_pass else 2


if __name__ == "__main__":
    raise SystemExit(main())
