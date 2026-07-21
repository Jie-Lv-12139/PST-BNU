#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from pst_decomp.case14_13tap_final import ROOT, build_case14_final_bundle
from pst_decomp.pglib_robust_ac_audit import run_pglib_robust_ac_audit


M_OUTPUT = ROOT / "results" / "experiments" / "case14_13tap_final_m_v4.json"
B2_OUTPUT = ROOT / "results" / "experiments" / "case14_13tap_final_b2_v4.json"
FORMAL_AC_OUTPUT = ROOT / "results" / "experiments" / "case14_13tap_formal_ac_gate_v1.json"
OUTPUT = ROOT / "results" / "experiments" / "case14_13tap_final_v4.json"
TOLERANCE = 1e-6


def _load(path: Path, schema: str):
    raw = path.read_bytes()
    record = json.loads(raw.decode("utf-8"))
    if record.get("schema_version") != schema:
        raise ValueError(f"unexpected case14 evidence schema: {path.name}")
    return record, hashlib.sha256(raw).hexdigest()


def _single_row(record, label):
    rows = record.get("benchmark", {}).get("rows")
    if not isinstance(rows, list) or len(rows) != 1:
        raise ValueError(f"{label} must contain one benchmark row")
    return rows[0]


def _fresh_ac(bundle, taps, config):
    return run_pglib_robust_ac_audit(
        bundle.scenarios.studies,
        tap_vectors=taps,
        scenario_names=bundle.scenarios.scenario_names,
        scenario_load_multipliers=bundle.scenarios.aggregate_load_multipliers,
        nominal_probabilities=bundle.scenarios.nominal_probabilities,
        total_variation_radius=float(bundle.registration["scenarios"]["total_variation_radius"]),
        audit_kind="BASELINE",
        ac_time_limit_seconds=float(config["ac_time_limit_seconds_per_scenario"]),
        budget_policy="PER_TAP_SCENARIO",
        global_gap_tolerance=float(config["relative_gap_tolerance"]),
        physical_tolerance=TOLERANCE,
        parallel_workers=int(config["threads"]),
        parallel_backend="spawn_process",
        solver_threads_per_worker=1,
    )


def _audit_row(audit, tap):
    return next(row for row in audit.tap_rows if row.tap_vector == tuple(tap))


def _complete(audit, tap, tolerance):
    row = _audit_row(audit, tap)
    return (
        row.solver_status == "COMPLETE"
        and row.physical_status == "PASS"
        and math.isfinite(row.lower_bound)
        and math.isfinite(row.upper_bound)
        and row.gap_percent <= 100.0 * tolerance * 1.01 + 1e-9
        and all(scenario.physical_status == "PASS" for scenario in row.scenario_rows)
    )


def _finite(value):
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if math.isfinite(result) else None


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case14 final evidence")
    bundle = build_case14_final_bundle(require_go=True)
    m_record, m_sha = _load(M_OUTPUT, "case14_13tap_final_m_v4")
    b2_record, b2_sha = _load(B2_OUTPUT, "case14_13tap_final_b2_v4")
    formal_record, formal_sha = _load(FORMAL_AC_OUTPUT, "case14_13tap_formal_ac_gate_v1")
    m_row = _single_row(m_record, "M")
    b2_row = _single_row(b2_record, "B2")
    m_tap = tuple(m_row["tap_vector"])
    b2_tap = tuple(b2_row["tap_vector"])
    bundle.study.validate_tap_vector(m_tap)
    bundle.study.validate_tap_vector(b2_tap)
    zero = (0, 0, 0, 0)
    taps = tuple(dict.fromkeys((zero, m_tap, b2_tap)))
    config = bundle.registration["finalizer"]
    audit = _fresh_ac(bundle, taps, config)
    zero_ac = _audit_row(audit, zero)
    m_ac = _audit_row(audit, m_tap)
    m_lower = _finite(m_row.get("lower_bound"))
    m_upper = _finite(m_row.get("upper_bound"))
    b2_lower = _finite(b2_row.get("lower_bound"))
    b2_upper = _finite(b2_row.get("upper_bound"))
    benefit = (
        zero_ac.lower_bound - m_ac.upper_bound
        if math.isfinite(zero_ac.lower_bound) and math.isfinite(m_ac.upper_bound)
        else None
    )
    width = (
        max(0.0, m_upper - m_lower)
        if m_lower is not None and m_upper is not None else None
    )
    ratio = benefit / width if benefit is not None and width is not None and width > 0.0 else None
    ac_tolerance = float(config["relative_gap_tolerance"])
    scientific_checks = {
        "far_tap_selection": max(abs(value) for value in m_tap) >= 4,
        "original_ac": all(_complete(audit, tap, ac_tolerance) for tap in taps),
        "strict_luo": m_row.get("strict_luo_status") == "PASS",
        "integrated_kocuk_luo": m_row.get("integrated_kocuk_luo_status") == "PASS",
        "m_gap_at_most_2_percent": _finite(m_row.get("gap_percent")) is not None and float(m_row["gap_percent"]) <= 2.0 + TOLERANCE,
        "factorized_nonenumeration": (
            m_row.get("selector_encoding") == "factorized_per_pst_one_hot"
            and b2_row.get("selector_encoding") == "factorized_per_pst_one_hot"
            and m_row.get("selector_binary_count") == 52
            and b2_row.get("selector_binary_count") == 52
            and m_row.get("cartesian_tap_vector_count") == 28561
            and b2_row.get("cartesian_tap_vector_count") == 28561
            and m_row.get("active_path_materialized_tap_vectors") is False
            and m_row.get("active_path_uses_exhaustive_truth") is False
            and b2_row.get("active_path_materialized_tap_vectors") is False
            and b2_row.get("active_path_uses_exhaustive_truth") is False
        ),
        "benefit_exceeds_certified_gap": benefit is not None and width is not None and benefit > width + TOLERANCE,
    }
    integrity_checks = {
        "formal_ac_gate_pass": formal_record.get("status") == "PASS_FORMAL_AC_GO",
        "formal_ac_gate_hash_matches_go": formal_sha == json.loads(bundle.go_gate_path.read_text(encoding="utf-8"))["formal_ac_gate_sha256"],
        "m_artifact_complete": m_record.get("status") == "PASS_CASE14_FINAL_M_V4__PENDING_B2_FINALIZER",
        "b2_artifact_complete": b2_record.get("status") == "PASS_CASE14_FINAL_B2_V4__PENDING_FINALIZER",
        "shared_preregistration_hash": (
            m_record.get("preregistration_sha256") == bundle.registration_sha256
            and b2_record.get("preregistration_sha256") == bundle.registration_sha256
        ),
        "finite_m_interval": m_lower is not None and m_upper is not None and m_lower <= m_upper + TOLERANCE,
        "finite_b2_interval": b2_lower is not None and b2_upper is not None and b2_lower <= b2_upper + TOLERANCE,
        "m_firewall": all(m_record.get("m_input_firewall", {}).get(key) is False for key in (
            "formal_ac_artifact_opened", "training_artifact_opened", "b2_artifact_opened", "exhaustive_truth_opened", "cartesian_tap_vectors_materialized",
        )),
        "b2_firewall": all(b2_record.get("comparator_input_firewall", {}).get(key) is False for key in (
            "formal_ac_artifact_opened", "training_artifact_opened", "m_artifact_opened", "m_tap_injected", "exhaustive_truth_opened", "cartesian_tap_vectors_materialized",
        )),
    }
    family = m_row.get("cuts_by_family", {})
    diagnostics = {
        "m_relative_gap_percent": _finite(m_row.get("gap_percent")),
        "b2_relative_gap_percent": _finite(b2_row.get("gap_percent")),
        "m_b2_tap_agreement": m_tap == b2_tap,
        "m_combined_distinct_taps": m_row.get("full_oracle_and_reference_distinct_taps"),
        "m_combined_access_fraction": m_row.get("full_oracle_and_reference_tap_fraction"),
        "m_fractional_rows": family.get("partition_fractional_reanchor_master", 0),
        "m_baseline_rows": family.get("partition_baseline_master", 0),
        "m_pareto_rows": family.get("partition_pareto_master", 0),
    }
    passed = all(scientific_checks.values()) and all(integrity_checks.values())
    record = {
        "schema_version": "case14_13tap_final_v4",
        "status": "PASS_CASE14_4PST_13TAP_FINAL_V4_EVIDENCE" if passed else "PARTIAL_CASE14_4PST_13TAP_FINAL_V4_EVIDENCE",
        "claim_scope": "CASE14_4PST_13TAP_FORMAL_EVIDENCE",
        "preregistration_sha256": bundle.registration_sha256,
        "formal_ac_evidence_sha256": formal_sha,
        "m_evidence_sha256": m_sha,
        "b2_evidence_sha256": b2_sha,
        "m_tap_vector": list(m_tap),
        "b2_tap_vector": list(b2_tap),
        "fresh_original_ac_audit": audit.to_record(),
        "certified_benefit": {
            "zero_original_ac_lower_bound": zero_ac.lower_bound,
            "selected_m_original_ac_upper_bound": m_ac.upper_bound,
            "absolute": benefit,
            "m_certificate_width": width,
            "benefit_to_gap_ratio": ratio,
        },
        "scientific_checks": scientific_checks,
        "integrity_checks": integrity_checks,
        "diagnostics": diagnostics,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    OUTPUT.with_suffix(".md").write_text(
        "# Case14 4-PST 13-Position Final V4 Evidence\n\n"
        f"Status: `{record['status']}`\n\n"
        + "\n".join(f"- `{key}`: `{value}`" for key, value in scientific_checks.items())
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": record["status"],
        "m_tap_vector": list(m_tap),
        "b2_tap_vector": list(b2_tap),
        "conservative_benefit": benefit,
        "m_certificate_width": width,
        "benefit_to_gap_ratio": ratio,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
