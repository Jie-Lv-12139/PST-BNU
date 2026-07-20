#!/usr/bin/env python3
from __future__ import annotations

import json
import math

from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)
from pst_decomp.pglib_robust_ac_audit import run_pglib_robust_ac_audit
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


OUTPUT = ROOT / "results" / "experiments" / "pst_13tap_physical_b2_v1.json"
_FORBIDDEN_MAIN_ARTIFACTS = frozenset({
    "pst_13tap_physical_m_v1.json",
    "pst_13tap_physical_m_v1.md",
})


def _comparator_inputs():
    """Load only preregistered public inputs; never any M-result artifact."""
    bundle = build_preregistered_physical_bundle()
    config = bundle.registration["independent_comparator"]
    zero = tuple(0 for _ in bundle.study.pst_devices)
    return bundle, config, zero


def _original_ac_audit(bundle, tap, config):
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


def _complete_original_ac_pass(audit, tap, relative_gap_tolerance):
    row = _audit_row(audit, tap)
    return (
        row.solver_status == "COMPLETE"
        and row.physical_status == "PASS"
        and math.isfinite(row.lower_bound)
        and math.isfinite(row.upper_bound)
        and row.gap_percent
        <= 100.0 * float(relative_gap_tolerance) * 1.01 + 1e-9
        and all(scenario.physical_status == "PASS" for scenario in row.scenario_rows)
    )


def _render(record, benchmark_report):
    row = record["benchmark"]["rows"][0]
    return "\n".join((
        "# PST 13-Position Independent B2 Evidence",
        "",
        f"Status: `{record['status']}`",
        f"B2 tap: `{tuple(row['tap_vector'])}`",
        f"B2 interval: `[{row['lower_bound']}, {row['upper_bound']}]`",
        f"B2 gap: `{row['gap_percent']}%`",
        f"Independent zero-tap AC: `{record['checks']['zero_tap_original_ac_pass']}`",
        f"Selected-tap original AC: `{record['checks']['selected_tap_original_ac_pass']}`",
        f"Factorized selector: `{record['checks']['factorized_non_enumeration_pass']}`",
        "",
        "This comparator reads preregistered inputs and its own zero-tap AC",
        "baseline only. It never opens an M-result artifact or exhaustive truth.",
        "",
        benchmark_report,
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite independent B2 evidence")
    bundle, config, zero = _comparator_inputs()
    tolerance = float(config["relative_gap_tolerance"])
    zero_audit = _original_ac_audit(bundle, zero, config)
    result = run_pglib_publication_benchmark(
        bundle.study,
        methods=("B2",),
        load_scenario_set=bundle.scenarios,
        total_variation_radius=float(
            bundle.registration["scenarios"]["ambiguity_set"]["radius"]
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
            "physical_preregistration_sha256": bundle.registration_sha256,
            "comparator_input_scope": "preregistered_inputs_and_own_zero_tap_ac_only",
            "main_method_artifacts_opened": "false",
            "exhaustive_truth_opened": "false",
            "claim_scope": "THIRTEEN_POSITION_PHYSICAL_EVIDENCE_ONLY",
        },
    )
    row, = result.rows
    selected_audit = _original_ac_audit(bundle, row.tap_vector, config)
    checks = {
        "zero_tap_original_ac_pass": _complete_original_ac_pass(
            zero_audit, zero, tolerance
        ),
        "direct_factorized_selector_pass": (
            row.status == "PASS"
            and row.gap_percent <= 100.0 * tolerance * 1.01 + 1e-9
            and row.selector_encoding == "factorized_per_pst_one_hot"
            and row.selector_binary_count
            == int(config["selector_binary_count"])
        ),
        "selected_tap_original_ac_pass": _complete_original_ac_pass(
            selected_audit, row.tap_vector, tolerance
        ),
        "scenario_worker_failures_zero": (
            row.scenario_parallel_worker_failure_count == 0
        ),
        "factorized_non_enumeration_pass": (
            not row.active_path_materialized_tap_vectors
            and not row.active_path_uses_exhaustive_truth
            and row.cartesian_tap_vector_count
            == int(bundle.registration["main_method"]["analytical_cartesian_count"])
        ),
    }
    comparator_pass = all(checks.values())
    record = {
        "schema_version": "pst_13tap_physical_b2_v1",
        "status": (
            "PASS_B2_INDEPENDENT_PHYSICAL__PENDING_FINAL_COMPARISON"
            if comparator_pass else "PARTIAL_B2_INDEPENDENT_PHYSICAL"
        ),
        "claim_scope": "THIRTEEN_POSITION_PHYSICAL_EVIDENCE_ONLY",
        "preregistration_path": str(bundle.registration_path.relative_to(ROOT)),
        "preregistration_sha256": bundle.registration_sha256,
        "comparator_input_firewall": {
            "main_method_artifacts_opened": False,
            "main_method_information": "none",
            "exhaustive_truth_opened": False,
            "zero_tap_ac_source": "independently_solved_before_b2",
            "direct_misocp_warm_start_injected": False,
            "initialization_interpretation": (
                "zero_tap_original_ac_baseline_only; the factorized direct "
                "MISOCP has no warm-start-vector interface"
            ),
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
    return 0 if comparator_pass else 2


if __name__ == "__main__":
    raise SystemExit(main())
