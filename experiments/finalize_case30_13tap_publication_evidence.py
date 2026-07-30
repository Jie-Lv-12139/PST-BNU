#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments"
    / "case30_13tap_publication_evidence_finalizer_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case30_13tap_publication_evidence_final_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _load_registration():
    raw = REGISTRATION.read_bytes()
    record = json.loads(raw.decode("utf-8"))
    if record.get("schema_version") != (
        "case30_13tap_publication_evidence_finalizer_"
        "preregistration_v1"
    ):
        raise ValueError("case30 publication finalizer schema drift")
    if record.get("status") != "PREREGISTERED_BEFORE_NO_SOLVER_FINALIZER":
        raise ValueError("case30 publication finalizer registration inactive")
    runner = record["runner"]
    if _sha256(ROOT / runner["path"]) != runner["sha256"]:
        raise ValueError("case30 publication finalizer runner drift")
    sources = {}
    for source in record["source_artifacts"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(
                f"case30 publication source drift: {source['path']}"
            )
        sources[source["role"]] = _load_json(path)
    return record, hashlib.sha256(raw).hexdigest(), sources


def _single_row(record):
    row, = record["benchmark"]["rows"]
    return row


def _profile_a_factor_hash(deterministic_m):
    scenario, = deterministic_m["single_scenario_set"]["scenarios"]
    return scenario["factor_sha256"]


def _robust_factor_hashes(robust):
    encoded = robust["benchmark"]["run_configuration"][
        "scenario_factor_hashes_json"
    ]
    return tuple(json.loads(encoded))


def _render(record):
    evidence = record["evidence_summary"]
    lines = [
        "# Case30 13-Position Publication Evidence",
        "",
        f"Status: `{record['status']}`",
        f"Selected tap: `{tuple(evidence['selected_tap'])}`",
        f"Deterministic benefit: `>{100.0 * evidence['deterministic_relative_benefit']}%`",
        f"Robust interval: "
        f"`[{evidence['robust_lower_bound']}, {evidence['robust_upper_bound']}]`",
        f"Robust gap: `{evidence['robust_gap_percent']}%`",
        f"Robust strict/integrated: "
        f"`{evidence['robust_strict_luo_status']}` / "
        f"`{evidence['robust_integrated_kocuk_luo_status']}`",
        f"Robust access: `{evidence['robust_combined_tap_access']}/169`",
        "",
        "The deterministic row supplies the physical-value claim. The",
        "four-scenario row supplies the robust strict Kocuk-Luo closure.",
        "Independent B2 and a fresh robust zero-tap benefit remain unclaimed.",
    ]
    return "\n".join(lines)


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError(
            "refusing to overwrite case30 publication evidence final"
        )
    registration, registration_sha256, sources = _load_registration()
    robust = sources["robust_core"]
    deterministic = sources["deterministic_final"]
    deterministic_m = sources["deterministic_m"]
    robust_row = _single_row(robust)
    deterministic_summary = deterministic["evidence_summary"]
    robust_checks = robust["hard_gate_checks"]
    gates = registration["hard_gates"]
    expected_domain = gates["same_tap_domain"]
    profile_hash = _profile_a_factor_hash(deterministic_m)
    checks = {
        "same_case": (
            robust["benchmark"]["case"] == gates["same_case"]
            and deterministic_m["benchmark"]["case"] == gates["same_case"]
        ),
        "same_PST_placement": (
            robust["benchmark"]["pst_branch_indices"]
            == gates["same_pst_branch_indices"]
            and deterministic_m["benchmark"]["pst_branch_indices"]
            == gates["same_pst_branch_indices"]
        ),
        "same_tap_domain": (
            robust["benchmark"]["tap_domains"]
            == [expected_domain, expected_domain]
            and deterministic_m["benchmark"]["tap_domains"]
            == [expected_domain, expected_domain]
        ),
        "same_step": (
            robust["benchmark"]["tap_steps_deg"]
            == [gates["same_step_degrees"], gates["same_step_degrees"]]
            and deterministic_m["benchmark"]["tap_steps_deg"]
            == [gates["same_step_degrees"], gates["same_step_degrees"]]
        ),
        "same_selected_tap": (
            robust_row["tap_vector"] == gates["same_selected_tap"]
            and deterministic_summary["selected_tap"]
            == gates["same_selected_tap"]
        ),
        "zero_direct_tap_cost": (
            robust["benchmark"]["direct_tap_cost"]
            == gates["direct_tap_cost"]
            and robust_row["tap_cost"] == gates["direct_tap_cost"]
        ),
        "profile_a_in_robust_set": (
            profile_hash in _robust_factor_hashes(robust)
        ),
        "deterministic_core": (
            deterministic["core_case_closed"]
            is gates["deterministic_core_closed"]
            and all(deterministic["core_scientific_checks"].values())
            and deterministic_summary["relative_benefit_lower_bound"]
            >= gates["deterministic_relative_benefit_strictly_above"]
        ),
        "robust_core": (
            robust["status"] == gates["robust_core_status"]
            and all(robust_checks.values())
        ),
        "robust_scenario_protocol": (
            robust["benchmark"]["run_configuration"][
                "scenario_count_active"
            ]
            == gates["robust_scenario_count"]
            and robust["benchmark"]["run_configuration"][
                "total_variation_radius"
            ]
            == gates["robust_total_variation_radius"]
        ),
        "robust_strict_luo": (
            robust_row["strict_luo_status"]
            == gates["robust_strict_luo_status"]
        ),
        "robust_integrated_kocuk_luo": (
            robust_row["integrated_kocuk_luo_status"]
            == gates["robust_integrated_kocuk_luo_status"]
        ),
        "robust_branching_certificate": (
            robust_row["branching_certificate_status"]
            == gates["robust_branching_certificate_status"]
        ),
        "robust_original_AC": (
            robust_checks["selected_tap_original_ac"]
            is gates["robust_selected_tap_original_ac"]
        ),
        "robust_nonenumeration": (
            robust_checks["factorized_nonenumeration"]
            is gates["robust_factorized_nonenumeration"]
        ),
        "B2_boundary_retained": (
            deterministic["independent_b2_comparator"]
            == "PARTIAL_NUMERIC_ERROR"
        ),
    }
    passed = all(checks.values())
    record = {
        "schema_version": "case30_13tap_publication_evidence_final_v1",
        "status": (
            "PASS_CASE30_DETERMINISTIC_VALUE_AND_ROBUST_CORE__B2_PARTIAL"
            if passed
            else "PARTIAL_CASE30_PUBLICATION_EVIDENCE_NOT_COMPLETE"
        ),
        "combined_evidence_closed": passed,
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha256,
        "source_artifacts": {
            source["role"]: {
                "path": source["path"],
                "sha256": source["sha256"],
            }
            for source in registration["source_artifacts"]
        },
        "hard_gate_checks": checks,
        "evidence_summary": {
            "case": robust["benchmark"]["case"],
            "pst_branch_indices": robust["benchmark"]["pst_branch_indices"],
            "tap_domain_size_per_PST": 13,
            "step_degrees": gates["same_step_degrees"],
            "selected_tap": robust_row["tap_vector"],
            "maximum_phase_shift_degrees": (
                max(abs(value) for value in robust_row["tap_vector"])
                * gates["same_step_degrees"]
            ),
            "deterministic_relative_benefit": (
                deterministic_summary["relative_benefit_lower_bound"]
            ),
            "deterministic_benefit_to_width_ratio": (
                deterministic_summary["benefit_to_m_width_ratio"]
            ),
            "robust_scenario_count": gates["robust_scenario_count"],
            "robust_total_variation_radius": (
                gates["robust_total_variation_radius"]
            ),
            "robust_lower_bound": robust_row["lower_bound"],
            "robust_upper_bound": robust_row["upper_bound"],
            "robust_gap_percent": robust_row["gap_percent"],
            "robust_strict_luo_status": robust_row["strict_luo_status"],
            "robust_integrated_kocuk_luo_status": (
                robust_row["integrated_kocuk_luo_status"]
            ),
            "robust_branching_certificate_status": (
                robust_row["branching_certificate_status"]
            ),
            "robust_combined_tap_access": (
                robust_row["full_oracle_and_reference_distinct_taps"]
            ),
            "robust_combined_tap_access_fraction": (
                robust_row["full_oracle_and_reference_tap_fraction"]
            ),
            "profile_a_factor_sha256": profile_hash,
        },
        "diagnostic_boundaries": {
            "generic_robust_benchmark_row_status": robust_row["status"],
            "optional_partition_reference_failures": robust[
                "diagnostic_only"
            ]["partition_reference_failures"],
            "fresh_robust_zero_tap_benefit": "NOT_CLAIMED",
            "independent_B2": "PARTIAL_NUMERIC_ERROR",
        },
        "publication_boundary": registration["claim_boundary"],
        "project_complete": False,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(_render(record), encoding="utf-8")
    print(
        json.dumps(
            {
                "output": str(OUTPUT.relative_to(ROOT)),
                "status": record["status"],
                "combined_evidence_closed": record[
                    "combined_evidence_closed"
                ],
            },
            sort_keys=True,
        )
    )
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
