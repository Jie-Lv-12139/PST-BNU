#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from pst_decomp.pst_13tap_physical import ROOT


REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_profile_a_finalizer_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results/experiments/case30_13tap_profile_a_final_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_json(path: Path, expected_sha: str) -> dict:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_sha:
        raise ValueError(f"case30 profile-A finalizer input drifted: {path}")
    return json.loads(raw.decode("utf-8"))


def _load_registration() -> tuple[dict, str]:
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_FINALIZATION":
        raise ValueError("case30 profile-A finalizer is not frozen")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case30 profile-A finalizer runner drifted")
    for item in registration["source_artifacts"].values():
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(
                f"case30 profile-A finalizer source drifted: {item['path']}"
            )
    return registration, hashlib.sha256(raw).hexdigest()


def _single_row(record: dict) -> dict:
    rows = record.get("benchmark", {}).get("rows")
    if not isinstance(rows, list) or len(rows) != 1:
        raise ValueError("profile-A M artifact must contain one row")
    return rows[0]


def _all_true(record: dict) -> bool:
    return bool(record) and all(value is True for value in record.values())


def _render(record: dict) -> str:
    evidence = record["evidence_summary"]
    return "\n".join((
        "# Case30 Profile-A 13-Position Final Evidence",
        "",
        f"Status: `{record['status']}`",
        f"Core case closure: `{record['core_case_closed']}`",
        f"Independent B2 comparator: `{record['independent_b2_comparator']}`",
        f"Tap: `{tuple(evidence['selected_tap'])}`",
        f"M gap: `{evidence['m_gap_percent']}%`",
        f"Certified relative benefit: `>{evidence['relative_benefit_lower_bound']:.2%}`",
        f"Benefit/M-width ratio: `{evidence['benefit_to_m_width_ratio']}`",
        f"Combined access: `{evidence['combined_tap_access']}/169`",
        "",
        "The Kocuk-Luo, AC-value, and nonenumeration core is complete under",
        "the frozen diagnostic-only Pareto/reference policy. The independent",
        "same-factor B2 comparator remains explicitly PARTIAL after a numeric",
        "termination with no incumbent.",
        "",
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError(
            "refusing to overwrite case30 profile-A final evidence"
        )
    registration, registration_sha = _load_registration()
    sources = registration["source_artifacts"]
    m_record = _load_json(
        ROOT / sources["profile_a_m"]["path"],
        sources["profile_a_m"]["sha256"],
    )
    benefit_record = _load_json(
        ROOT / sources["benefit_certificate"]["path"],
        sources["benefit_certificate"]["sha256"],
    )
    b2_record = _load_json(
        ROOT / sources["independent_b2"]["path"],
        sources["independent_b2"]["sha256"],
    )
    profile_protocol = _load_json(
        ROOT / sources["profile_a_protocol"]["path"],
        sources["profile_a_protocol"]["sha256"],
    )
    row = _single_row(m_record)
    selected_audit = m_record["selected_tap_original_ac_audit"]
    benefit = benefit_record["certified_benefit"]
    failed_m_checks = sorted(
        name
        for name, value in m_record["scientific_checks"].items()
        if value is not True
    )
    policy = registration["adjudication_policy"]
    core_checks = {
        "physical_identity": (
            m_record["benchmark"]["pst_branch_indices"] == [0, 17]
            and m_record["benchmark"]["tap_domains"]
            == [list(range(-6, 7)), list(range(-6, 7))]
            and m_record["benchmark"]["tap_steps_deg"] == [2.5, 2.5]
            and m_record["benchmark"]["pst_on_cycle"] is True
        ),
        "far_tap": (
            row["tap_vector"] == [4, 0]
            and max(abs(value) for value in row["tap_vector"]) >= 4
        ),
        "finite_certified_interval": (
            math.isfinite(float(row["lower_bound"]))
            and math.isfinite(float(row["upper_bound"]))
            and float(row["lower_bound"]) <= float(row["upper_bound"]) + 1e-6
            and float(row["gap_percent"])
            <= float(policy["maximum_m_gap_percent"])
        ),
        "strict_luo": row["strict_luo_status"] == "PASS",
        "integrated_kocuk_luo": (
            row["integrated_kocuk_luo_status"] == "PASS"
        ),
        "final_spatial_certificate": (
            row["branching_certificate_status"] == "PASS"
            and row["branching_certificate_solved_nodes"] >= 3
        ),
        "dual_completeness": (
            row["missing_dual_leaves"] == 0
            and not row["leaf_parametric_failures"]
            and m_record["diagnostics"]["leaf_parametric_time_limits"] == 0
        ),
        "selected_tap_original_ac": (
            selected_audit["status"] == "PASS"
            and selected_audit["coverage_status"] == "COMPLETE"
            and selected_audit["gap_percent"]
            <= float(policy["maximum_ac_gap_percent"])
            and selected_audit["tap_rows"][0]["physical_status"] == "PASS"
        ),
        "factorized_nonenumeration": (
            row["selector_encoding"] == "factorized_per_pst_one_hot"
            and row["selector_binary_count"] == 26
            and not row["active_path_materialized_tap_vectors"]
            and not row["active_path_uses_exhaustive_truth"]
            and row["full_oracle_and_reference_tap_fraction"]
            <= float(policy["maximum_access_fraction"])
        ),
        "zero_direct_tap_cost": row["tap_cost"] == 0.0,
        "worker_failures_zero": (
            row["scenario_parallel_worker_failure_count"] == 0
        ),
        "benefit_certificate": (
            benefit_record["status"]
            == "PASS_CASE30_PROFILE_A_BENEFIT_CERTIFICATE"
            and _all_true(benefit_record["scientific_checks"])
            and benefit["strict_inequality"] is True
            and float(benefit["relative_lower_bound"])
            >= float(policy["minimum_relative_benefit"])
            and float(benefit["absolute_lower_bound"])
            > float(benefit["m_certificate_width"])
        ),
        "diagnostic_only_reference_policy": (
            profile_protocol["scientific_acceptance"][
                "pareto_row_count_policy"
            ]
            == "diagnostic_only"
            and failed_m_checks == ["benchmark_method_status"]
            and m_record["diagnostics"]["benchmark_row_status"] == "PARTIAL"
            and m_record["diagnostics"]["partition_reference_failures"] == 2
        ),
    }
    b2_checks = {
        "frozen_partial_status": (
            b2_record["status"]
            == "PARTIAL_CASE30_PROFILE_A_INDEPENDENT_B2_NUMERIC_ERROR"
        ),
        "no_incumbent_or_ac_recovery": (
            b2_record["solver_audit"]["solution_count"] == 0
            and b2_record["solver_audit"]["incumbent"] is None
            and not b2_record["solver_audit"]["original_ac_recovery_run"]
        ),
        "factorized_firewall": (
            b2_record["solver_audit"]["binary_variables"] == 26
            and not b2_record["information_firewall"]["m_artifact_opened"]
            and not b2_record["information_firewall"][
                "cartesian_tap_vectors_materialized"
            ]
        ),
        "no_retry": (
            not b2_record["adjudication"]["retry_or_retuning_authorized"]
        ),
    }
    core_pass = _all_true(core_checks)
    b2_partial_audited = _all_true(b2_checks)
    status = (
        "PASS_CASE30_PROFILE_A_CORE_CLOSURE__B2_COMPARATOR_PARTIAL"
        if core_pass and b2_partial_audited
        else "PARTIAL_CASE30_PROFILE_A_FINAL_EVIDENCE"
    )
    record = {
        "schema_version": "case30_13tap_profile_a_final_v1",
        "status": status,
        "claim_scope": (
            "COMPLETE_DETERMINISTIC_2PST_13POSITION_KOCUK_LUO_AC_"
            "NONENUMERATION_CORE_WITH_PARTIAL_INDEPENDENT_B2_COMPARATOR"
        ),
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "source_artifacts": sources,
        "core_case_closed": core_pass,
        "independent_b2_comparator": (
            "PARTIAL_NUMERIC_ERROR" if b2_partial_audited else "UNVERIFIED"
        ),
        "project_complete": False,
        "core_scientific_checks": core_checks,
        "b2_boundary_checks": b2_checks,
        "evidence_summary": {
            "selected_tap": row["tap_vector"],
            "maximum_phase_shift_degrees": 10.0,
            "m_lower_bound": row["lower_bound"],
            "m_upper_bound": row["upper_bound"],
            "m_gap_percent": row["gap_percent"],
            "relative_benefit_lower_bound": benefit[
                "relative_lower_bound"
            ],
            "absolute_benefit_lower_bound": benefit[
                "absolute_lower_bound"
            ],
            "m_certificate_width": benefit["m_certificate_width"],
            "benefit_to_m_width_ratio": benefit[
                "benefit_to_m_width_ratio"
            ],
            "combined_tap_access": row[
                "full_oracle_and_reference_distinct_taps"
            ],
            "combined_access_fraction": row[
                "full_oracle_and_reference_tap_fraction"
            ],
            "analytical_cartesian_count": row[
                "cartesian_tap_vector_count"
            ],
            "strict_luo_status": row["strict_luo_status"],
            "integrated_kocuk_luo_status": row[
                "integrated_kocuk_luo_status"
            ],
            "final_spatial_certificate_status": row[
                "branching_certificate_status"
            ],
        },
        "publication_boundary": registration["publication_boundary"],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(_render(record), encoding="utf-8")
    print(json.dumps({
        "status": status,
        "core_case_closed": core_pass,
        "independent_b2_comparator": record["independent_b2_comparator"],
        "selected_tap": row["tap_vector"],
        "m_gap_percent": row["gap_percent"],
        "relative_benefit_lower_bound": benefit["relative_lower_bound"],
        "combined_tap_access": row[
            "full_oracle_and_reference_distinct_taps"
        ],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if core_pass and b2_partial_audited else 2


if __name__ == "__main__":
    raise SystemExit(main())
