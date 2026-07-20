#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from pst_decomp.pglib_robust_ac_audit import run_pglib_robust_ac_audit
from pst_decomp.pst_13tap_physical import ROOT, build_preregistered_physical_bundle


M_OUTPUT = ROOT / "results" / "experiments" / "pst_13tap_physical_m_v1.json"
B2_OUTPUT = ROOT / "results" / "experiments" / "pst_13tap_physical_b2_v1.json"
OUTPUT = ROOT / "results" / "experiments" / "pst_13tap_physical_final_v1.json"
_TOLERANCE = 1e-6


def _load_record(path: Path, expected_schema: str):
    raw = path.read_bytes()
    record = json.loads(raw.decode("utf-8"))
    if record.get("schema_version") != expected_schema:
        raise ValueError(f"unexpected evidence schema: {path.name}")
    return record, hashlib.sha256(raw).hexdigest()


def _single_benchmark_row(record, label):
    benchmark = record.get("benchmark")
    rows = benchmark.get("rows") if isinstance(benchmark, dict) else None
    if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        raise ValueError(f"{label} evidence must contain exactly one benchmark row")
    return rows[0]


def _tap_vector(row, label):
    values = row.get("tap_vector")
    if (
        not isinstance(values, list)
        or not values
        or any(isinstance(value, bool) or not isinstance(value, int) for value in values)
    ):
        raise ValueError(f"{label} tap vector is invalid")
    return tuple(values)


def _finite(value):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _intervals_overlap(left_lower, left_upper, right_lower, right_upper):
    values = tuple(
        _finite(value)
        for value in (left_lower, left_upper, right_lower, right_upper)
    )
    if any(value is None for value in values):
        return False
    left_lower, left_upper, right_lower, right_upper = values
    return (
        left_lower <= left_upper + _TOLERANCE
        and right_lower <= right_upper + _TOLERANCE
        and max(left_lower, right_lower) <= min(left_upper, right_upper) + _TOLERANCE
    )


def _fresh_original_ac_audit(bundle, taps, config):
    return run_pglib_robust_ac_audit(
        bundle.scenarios.studies,
        tap_vectors=taps,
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
        physical_tolerance=_TOLERANCE,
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


def _all_true(mapping, keys):
    return isinstance(mapping, dict) and all(mapping.get(key) is True for key in keys)


def _matching_physics(bundle, record):
    benchmark = record.get("benchmark")
    if not isinstance(benchmark, dict):
        return False
    expected_branches = [device.branch_index for device in bundle.study.pst_devices]
    expected_domains = [list(device.tap_values) for device in bundle.study.pst_devices]
    expected_steps = [device.step_deg for device in bundle.study.pst_devices]
    return (
        benchmark.get("pst_branch_indices") == expected_branches
        and benchmark.get("tap_domains") == expected_domains
        and benchmark.get("tap_steps_deg") == expected_steps
        and benchmark.get("pst_on_cycle") is True
        and benchmark.get("direct_tap_cost") == 0.0
    )


def _render(record):
    checks = record["checks"]
    benefit = record["certified_benefit"]
    lines = [
        "# PST 13-Position Physical Evidence Finalization",
        "",
        f"Status: `{record['status']}`",
        f"M tap: `{tuple(record['m_tap_vector'])}`",
        f"B2 tap: `{tuple(record['b2_tap_vector'])}`",
        f"Conservative zero-to-M benefit: `{benefit['absolute']}`",
        f"Conservative relative benefit: `{benefit['relative']}`",
        f"M UB-LB width: `{benefit['m_certificate_width']}`",
        f"M/B2 interval overlap: `{checks['comparator_interval_overlap']}`",
        f"Final original-AC audit: `{checks['final_original_ac_audit_pass']}`",
        f"Non-enumeration certificate: `{checks['non_enumeration_certificate_pass']}`",
        "",
        "A PASS is limited to the preregistered 13-position physical evidence",
        "scope. It does not reinterpret the frozen one-degree evidence.",
        "",
        "## Gate Results",
        "",
    ]
    lines.extend(f"- `{name}`: `{value}`" for name, value in checks.items())
    return "\n".join(lines) + "\n"


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite final physical evidence")
    bundle = build_preregistered_physical_bundle()
    m_record, m_sha256 = _load_record(
        M_OUTPUT, "pst_13tap_physical_m_v1"
    )
    b2_record, b2_sha256 = _load_record(
        B2_OUTPUT, "pst_13tap_physical_b2_v1"
    )
    if (
        m_record.get("preregistration_sha256") != bundle.registration_sha256
        or b2_record.get("preregistration_sha256") != bundle.registration_sha256
    ):
        raise ValueError("evidence preregistration hash mismatch")
    m_row = _single_benchmark_row(m_record, "M")
    b2_row = _single_benchmark_row(b2_record, "B2")
    zero = tuple(0 for _ in bundle.study.pst_devices)
    m_tap = _tap_vector(m_row, "M")
    b2_tap = _tap_vector(b2_row, "B2")
    bundle.study.validate_tap_vector(m_tap)
    bundle.study.validate_tap_vector(b2_tap)
    unique_taps = tuple(dict.fromkeys((zero, m_tap, b2_tap)))
    config = bundle.registration["independent_comparator"]
    final_audit = _fresh_original_ac_audit(bundle, unique_taps, config)
    zero_row = _audit_row(final_audit, zero)
    m_ac_row = _audit_row(final_audit, m_tap)
    b2_ac_row = _audit_row(final_audit, b2_tap)
    m_lower = _finite(m_row.get("lower_bound"))
    m_upper = _finite(m_row.get("upper_bound"))
    b2_lower = _finite(b2_row.get("lower_bound"))
    b2_upper = _finite(b2_row.get("upper_bound"))
    zero_lower = _finite(zero_row.lower_bound)
    selected_upper = _finite(m_ac_row.upper_bound)
    benefit = (
        zero_lower - selected_upper
        if zero_lower is not None and selected_upper is not None
        else None
    )
    m_certificate_width = (
        max(0.0, m_upper - m_lower)
        if m_lower is not None and m_upper is not None
        else None
    )
    relative_benefit = (
        benefit / max(abs(zero_lower), 1.0)
        if benefit is not None and zero_lower is not None
        else None
    )
    m_required_checks = (
        "selected_tap_far",
        "main_row_pass",
        "strict_luo_pass",
        "integrated_kocuk_luo_pass",
        "branching_coverage_certificate_pass",
        "missing_dual_leaves_zero",
        "leaf_parametric_failures_zero",
        "scenario_worker_failures_zero",
        "selected_all_scenarios_original_ac_pass",
        "no_cartesian_materialization",
        "no_exhaustive_truth_read",
        "combined_access_below_near_enumeration_gate",
    )
    b2_required_checks = (
        "zero_tap_original_ac_pass",
        "direct_factorized_selector_pass",
        "selected_tap_original_ac_pass",
        "scenario_worker_failures_zero",
        "factorized_non_enumeration_pass",
    )
    far_threshold = int(
        bundle.registration["far_tap_criterion"]["minimum_max_abs_index"]
    )
    tolerance = float(config["relative_gap_tolerance"])
    checks = {
        "m_artifact_status_pass": m_record.get("status") == (
            "PASS_M_STRICT_PHYSICAL__PENDING_ZERO_BENEFIT_AND_COMPARATOR"
        ),
        "b2_artifact_status_pass": b2_record.get("status") == (
            "PASS_B2_INDEPENDENT_PHYSICAL__PENDING_FINAL_COMPARISON"
        ),
        "m_internal_certificates_pass": _all_true(
            m_record.get("checks"), m_required_checks
        ),
        "b2_internal_certificates_pass": _all_true(
            b2_record.get("checks"), b2_required_checks
        ),
        "m_firewall_pass": (
            m_record.get("m_input_firewall", {}).get(
                "prescreen_artifact_opened"
            ) is False
            and m_record.get("m_input_firewall", {}).get(
                "exhaustive_truth_opened"
            ) is False
        ),
        "b2_firewall_pass": (
            b2_record.get("comparator_input_firewall", {}).get(
                "main_method_artifacts_opened"
            ) is False
            and b2_record.get("comparator_input_firewall", {}).get(
                "exhaustive_truth_opened"
            ) is False
        ),
        "physical_model_matches_preregistration": (
            _matching_physics(bundle, m_record)
            and _matching_physics(bundle, b2_record)
        ),
        "m_selected_tap_far": max(abs(value) for value in m_tap) >= far_threshold,
        "m_gap_within_one_percent": (
            m_row.get("status") == "PASS"
            and _finite(m_row.get("gap_percent")) is not None
            and _finite(m_row.get("gap_percent")) <= 100.0 * tolerance * 1.01 + 1e-9
        ),
        "b2_gap_within_one_percent": (
            b2_row.get("status") == "PASS"
            and _finite(b2_row.get("gap_percent")) is not None
            and _finite(b2_row.get("gap_percent")) <= 100.0 * tolerance * 1.01 + 1e-9
        ),
        "final_original_ac_audit_pass": (
            _complete_original_ac_pass(final_audit, zero, tolerance)
            and _complete_original_ac_pass(final_audit, m_tap, tolerance)
            and _complete_original_ac_pass(final_audit, b2_tap, tolerance)
        ),
        "one_percent_conservative_benefit_pass": (
            relative_benefit is not None and relative_benefit >= 0.01
        ),
        "benefit_strictly_exceeds_m_certificate_gap": (
            benefit is not None
            and m_certificate_width is not None
            and benefit > m_certificate_width + _TOLERANCE
        ),
        "comparator_interval_overlap": _intervals_overlap(
            m_lower, m_upper, b2_lower, b2_upper
        ),
        "non_enumeration_certificate_pass": (
            m_row.get("active_path_materialized_tap_vectors") is False
            and m_row.get("active_path_uses_exhaustive_truth") is False
            and b2_row.get("active_path_materialized_tap_vectors") is False
            and b2_row.get("active_path_uses_exhaustive_truth") is False
            and int(m_row.get("full_oracle_and_reference_distinct_taps", 10**9))
            < int(
                bundle.registration["access_accounting"]
                ["hard_near_enumeration_distinct_taps"]
            )
        ),
    }
    final_pass = all(checks.values())
    record = {
        "schema_version": "pst_13tap_physical_final_v1",
        "status": (
            "PASS_13TAP_PHYSICAL_EVIDENCE"
            if final_pass else "PARTIAL_13TAP_PHYSICAL_EVIDENCE"
        ),
        "claim_scope": "THIRTEEN_POSITION_PHYSICAL_EVIDENCE_ONLY",
        "one_degree_evidence_policy": bundle.registration[
            "one_degree_evidence_policy"
        ],
        "preregistration_path": str(bundle.registration_path.relative_to(ROOT)),
        "preregistration_sha256": bundle.registration_sha256,
        "m_evidence_path": str(M_OUTPUT.relative_to(ROOT)),
        "m_evidence_sha256": m_sha256,
        "b2_evidence_path": str(B2_OUTPUT.relative_to(ROOT)),
        "b2_evidence_sha256": b2_sha256,
        "m_tap_vector": list(m_tap),
        "b2_tap_vector": list(b2_tap),
        "tap_agreement": m_tap == b2_tap,
        "final_original_ac_audit": final_audit.to_record(),
        "certified_benefit": {
            "zero_lower_bound": zero_lower,
            "selected_m_upper_bound": selected_upper,
            "absolute": benefit,
            "relative": relative_benefit,
            "m_certificate_width": m_certificate_width,
            "definition": "zero_original_ac_lower_bound_minus_selected_m_original_ac_upper_bound",
        },
        "checks": checks,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(_render(record), encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": record["status"],
        "m_tap_vector": list(m_tap),
        "b2_tap_vector": list(b2_tap),
        "conservative_absolute_benefit": benefit,
        "m_certificate_width": m_certificate_width,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if final_pass else 2


if __name__ == "__main__":
    raise SystemExit(main())
