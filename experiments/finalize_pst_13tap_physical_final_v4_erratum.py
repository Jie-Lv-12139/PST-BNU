#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from pst_decomp.pglib_robust_ac_audit import run_pglib_robust_ac_audit
from pst_decomp.pst_13tap_physical import ROOT
from pst_decomp.pst_13tap_physical_final_v4 import (
    build_physical_final_v4_bundle,
)


M_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "pst_13tap_physical_final_m_v4.json"
)
B2_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "pst_13tap_physical_final_b2_v4.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "pst_13tap_physical_final_v4_erratum.json"
)
TOLERANCE = 1e-6


def _load_record(path: Path, schema: str):
    raw = path.read_bytes()
    record = json.loads(raw.decode("utf-8"))
    if record.get("schema_version") != schema:
        raise ValueError(f"unexpected final V4 evidence schema: {path.name}")
    return record, hashlib.sha256(raw).hexdigest()


def _single_row(record, label):
    benchmark = record.get("benchmark")
    rows = benchmark.get("rows") if isinstance(benchmark, dict) else None
    if not isinstance(rows, list) or len(rows) != 1:
        raise ValueError(f"{label} must contain exactly one benchmark row")
    return rows[0]


def _tap(row, label):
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


def _fresh_ac_audit(physical, taps, config):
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
        audit_kind="TRUTH",
        ac_time_limit_seconds=float(
            config["ac_time_limit_seconds_per_scenario"]
        ),
        budget_policy="PER_TAP_SCENARIO",
        global_gap_tolerance=float(config["relative_gap_tolerance"]),
        physical_tolerance=TOLERANCE,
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


def _intervals_overlap(left_lower, left_upper, right_lower, right_upper):
    values = tuple(
        _finite(value)
        for value in (left_lower, left_upper, right_lower, right_upper)
    )
    if any(value is None for value in values):
        return False
    left_lower, left_upper, right_lower, right_upper = values
    return (
        left_lower <= left_upper + TOLERANCE
        and right_lower <= right_upper + TOLERANCE
        and max(left_lower, right_lower)
        <= min(left_upper, right_upper) + TOLERANCE
    )


def _matching_physics(physical, record):
    benchmark = record.get("benchmark")
    if not isinstance(benchmark, dict):
        return False
    return (
        benchmark.get("pst_branch_indices")
        == [device.branch_index for device in physical.study.pst_devices]
        and benchmark.get("tap_domains")
        == [list(device.tap_values) for device in physical.study.pst_devices]
        and benchmark.get("tap_steps_deg")
        == [device.step_deg for device in physical.study.pst_devices]
        and benchmark.get("pst_on_cycle") is True
        and benchmark.get("direct_tap_cost") == 0.0
    )


def _render(record):
    benefit = record["certified_benefit"]
    diagnostics = record["diagnostics"]
    lines = [
        "# PST 13-Position Final V4 Evidence",
        "",
        f"Status: `{record['status']}`",
        f"M tap: `{tuple(record['m_tap_vector'])}`",
        f"B2 tap: `{tuple(record['b2_tap_vector'])}`",
        f"Conservative zero-to-M benefit: `{benefit['absolute']}`",
        f"M certified width: `{benefit['m_certificate_width']}`",
        f"Benefit/width ratio: `{benefit['benefit_to_gap_ratio']}`",
        f"M/B2 tap agreement: `{diagnostics['m_b2_tap_agreement']}`",
        f"M/B2 interval overlap: `{diagnostics['m_b2_interval_overlap']}`",
        f"M combined access: `{diagnostics['m_combined_distinct_taps']}/169`",
        f"M Pareto rows: `{diagnostics['m_pareto_rows']}`",
        "",
        "## Scientific Gates",
        "",
    ]
    lines.extend(
        f"- `{name}`: `{value}`"
        for name, value in record["scientific_checks"].items()
    )
    lines.extend((
        "",
        "Pareto row count, tap agreement, interval overlap, relative gap, and",
        "tap-access fraction are reported diagnostics. They are not additional",
        "post-hoc scientific gates.",
    ))
    return "\n".join(lines) + "\n"


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite final physical V4 evidence")
    bundle = build_physical_final_v4_bundle()
    physical = bundle.physical
    m_record, m_sha256 = _load_record(
        M_OUTPUT,
        "pst_13tap_physical_final_m_v4",
    )
    b2_record, b2_sha256 = _load_record(
        B2_OUTPUT,
        "pst_13tap_physical_final_b2_v4",
    )
    m_row = _single_row(m_record, "M")
    b2_row = _single_row(b2_record, "B2")
    m_tap = _tap(m_row, "M")
    b2_tap = _tap(b2_row, "B2")
    physical.study.validate_tap_vector(m_tap)
    physical.study.validate_tap_vector(b2_tap)
    zero = tuple(0 for _ in physical.study.pst_devices)
    unique_taps = tuple(dict.fromkeys((zero, m_tap, b2_tap)))
    config = bundle.registration["finalizer"]
    ac_audit = _fresh_ac_audit(physical, unique_taps, config)
    zero_ac = _audit_row(ac_audit, zero)
    m_ac = _audit_row(ac_audit, m_tap)
    m_lower = _finite(m_row.get("lower_bound"))
    m_upper = _finite(m_row.get("upper_bound"))
    b2_lower = _finite(b2_row.get("lower_bound"))
    b2_upper = _finite(b2_row.get("upper_bound"))
    benefit = (
        zero_ac.lower_bound - m_ac.upper_bound
        if math.isfinite(zero_ac.lower_bound)
        and math.isfinite(m_ac.upper_bound)
        else None
    )
    certificate_width = (
        max(0.0, m_upper - m_lower)
        if m_lower is not None and m_upper is not None
        else None
    )
    benefit_to_gap_ratio = (
        benefit / certificate_width
        if benefit is not None
        and certificate_width is not None
        and certificate_width > 0.0
        else None
    )
    tolerance = float(config["relative_gap_tolerance"])
    far_threshold = int(
        bundle.registration["scientific_acceptance"][
            "far_tap_minimum_max_abs_index"
        ]
    )
    scientific_checks = {
        "far_tap_selection": (
            max(abs(value) for value in m_tap) >= far_threshold
        ),
        "original_ac": (
            _complete_ac_pass(ac_audit, zero, tolerance)
            and _complete_ac_pass(ac_audit, m_tap, tolerance)
            and _complete_ac_pass(ac_audit, b2_tap, tolerance)
        ),
        "strict_luo": m_row.get("strict_luo_status") == "PASS",
        "integrated_kocuk_luo": (
            m_row.get("integrated_kocuk_luo_status") == "PASS"
        ),
        "factorized_nonenumeration": (
            m_row.get("selector_encoding") == "factorized_per_pst_one_hot"
            and b2_row.get("selector_encoding")
            == "factorized_per_pst_one_hot"
            and m_row.get("active_path_materialized_tap_vectors") is False
            and m_row.get("active_path_uses_exhaustive_truth") is False
            and b2_row.get("active_path_materialized_tap_vectors") is False
            and b2_row.get("active_path_uses_exhaustive_truth") is False
        ),
        "benefit_exceeds_certified_gap": (
            benefit is not None
            and certificate_width is not None
            and benefit > certificate_width + TOLERANCE
        ),
    }
    integrity_checks = {
        "m_artifact_complete": m_record.get("status") == (
            "PASS_FINAL_M_V4__PENDING_INDEPENDENT_B2_AND_BENEFIT"
        ),
        "b2_artifact_complete": b2_record.get("status") == (
            "PASS_FINAL_B2_V4__PENDING_FINALIZER"
        ),
        "shared_preregistration_hash": (
            m_record.get("preregistration_sha256")
            == bundle.registration_sha256
            and b2_record.get("preregistration_sha256")
            == bundle.registration_sha256
        ),
        "physical_model_matches": (
            _matching_physics(physical, m_record)
            and _matching_physics(physical, b2_record)
        ),
        "finite_m_interval": (
            m_lower is not None
            and m_upper is not None
            and m_lower <= m_upper + TOLERANCE
        ),
        "finite_b2_interval": (
            b2_lower is not None
            and b2_upper is not None
            and b2_lower <= b2_upper + TOLERANCE
        ),
        "m_firewall": (
            m_record.get("m_input_firewall", {}).get("b2_artifact_opened")
            is False
            and m_record.get("m_input_firewall", {}).get(
                "exhaustive_truth_opened"
            ) is False
        ),
        "b2_firewall": (
            b2_record.get("comparator_input_firewall", {}).get(
                "m_artifact_opened"
            ) is False
            and b2_record.get("comparator_input_firewall", {}).get(
                "m_tap_injected"
            ) is False
            and b2_record.get("comparator_input_firewall", {}).get(
                "exhaustive_truth_opened"
            ) is False
        ),
    }
    m_family = m_row.get("cuts_by_family", {})
    diagnostics = {
        "m_relative_gap_percent": _finite(m_row.get("gap_percent")),
        "b2_relative_gap_percent": _finite(b2_row.get("gap_percent")),
        "m_b2_tap_agreement": m_tap == b2_tap,
        "m_b2_interval_overlap": _intervals_overlap(
            m_lower,
            m_upper,
            b2_lower,
            b2_upper,
        ),
        "m_combined_distinct_taps": m_row.get(
            "full_oracle_and_reference_distinct_taps"
        ),
        "m_combined_access_fraction": m_row.get(
            "full_oracle_and_reference_tap_fraction"
        ),
        "m_fractional_rows": m_family.get(
            "partition_fractional_reanchor_master", 0
        ),
        "m_baseline_rows": m_family.get("partition_baseline_master", 0),
        "m_pareto_rows": m_family.get("partition_pareto_master", 0),
        "m_partition_reference_failures": m_family.get(
            "partition_reference_failure", 0
        ),
    }
    final_pass = all(scientific_checks.values()) and all(
        integrity_checks.values()
    )
    record = {
        "schema_version": "pst_13tap_physical_final_v4",
        "status": (
            "PASS_13TAP_FINAL_PHYSICAL_V4_EVIDENCE"
            if final_pass else "PARTIAL_13TAP_FINAL_PHYSICAL_V4_EVIDENCE"
        ),
        "claim_scope": "THIRTEEN_POSITION_FINAL_PHYSICAL_EVIDENCE",
        "preregistration_path": str(
            bundle.registration_path.relative_to(ROOT)
        ),
        "preregistration_sha256": bundle.registration_sha256,
        "m_evidence_path": str(M_OUTPUT.relative_to(ROOT)),
        "m_evidence_sha256": m_sha256,
        "b2_evidence_path": str(B2_OUTPUT.relative_to(ROOT)),
        "b2_evidence_sha256": b2_sha256,
        "m_tap_vector": list(m_tap),
        "b2_tap_vector": list(b2_tap),
        "fresh_original_ac_audit": ac_audit.to_record(),
        "certified_benefit": {
            "zero_original_ac_lower_bound": zero_ac.lower_bound,
            "selected_m_original_ac_upper_bound": m_ac.upper_bound,
            "absolute": benefit,
            "m_certificate_width": certificate_width,
            "benefit_to_gap_ratio": benefit_to_gap_ratio,
            "definition": (
                "zero_original_ac_lower_minus_selected_m_original_ac_upper"
            ),
        },
        "scientific_checks": scientific_checks,
        "integrity_checks": integrity_checks,
        "diagnostics": diagnostics,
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
        "conservative_benefit": benefit,
        "m_certificate_width": certificate_width,
        "benefit_to_gap_ratio": benefit_to_gap_ratio,
        "diagnostic_pareto_rows": diagnostics["m_pareto_rows"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if final_pass else 2


if __name__ == "__main__":
    raise SystemExit(main())
