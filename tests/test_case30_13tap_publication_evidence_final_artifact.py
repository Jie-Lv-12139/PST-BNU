from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT
    / "results"
    / "experiments"
    / "case30_13tap_publication_evidence_final_v1.json"
)
EXPECTED_SHA256 = (
    "a90462e1f370f85f5cdc9e582861b865078581a517149917d657d52617ffc393"
)


def _load():
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def test_publication_evidence_final_is_hash_sealed_and_closed():
    assert hashlib.sha256(ARTIFACT.read_bytes()).hexdigest() == EXPECTED_SHA256
    record = _load()
    assert record["status"] == (
        "PASS_CASE30_DETERMINISTIC_VALUE_AND_ROBUST_CORE__B2_PARTIAL"
    )
    assert record["combined_evidence_closed"] is True
    assert all(record["hard_gate_checks"].values())
    assert record["project_complete"] is False


def test_publication_evidence_combines_value_and_robust_closure_same_physics():
    evidence = _load()["evidence_summary"]
    assert evidence["case"] == "pglib_opf_case30_ieee"
    assert evidence["pst_branch_indices"] == [0, 17]
    assert evidence["tap_domain_size_per_PST"] == 13
    assert evidence["step_degrees"] == 2.5
    assert evidence["selected_tap"] == [4, 0]
    assert evidence["maximum_phase_shift_degrees"] == 10.0
    assert evidence["deterministic_relative_benefit"] >= 0.05
    assert evidence["deterministic_benefit_to_width_ratio"] > 900.0
    assert evidence["robust_scenario_count"] == 4
    assert evidence["robust_total_variation_radius"] == 0.1


def test_publication_evidence_robust_certificates_and_nonenumeration_pass():
    evidence = _load()["evidence_summary"]
    assert evidence["robust_strict_luo_status"] == "PASS"
    assert evidence["robust_integrated_kocuk_luo_status"] == "PASS"
    assert evidence["robust_branching_certificate_status"] == "PASS"
    assert evidence["robust_lower_bound"] <= evidence["robust_upper_bound"]
    assert evidence["robust_gap_percent"] <= 1.0
    assert evidence["robust_combined_tap_access"] == 38
    assert evidence["robust_combined_tap_access_fraction"] < 0.5


def test_publication_evidence_preserves_all_negative_boundaries():
    record = _load()
    boundaries = record["diagnostic_boundaries"]
    assert boundaries["generic_robust_benchmark_row_status"] == "PARTIAL"
    assert boundaries["optional_partition_reference_failures"] > 0
    assert boundaries["fresh_robust_zero_tap_benefit"] == "NOT_CLAIMED"
    assert boundaries["independent_B2"] == "PARTIAL_NUMERIC_ERROR"
    assert "large-network Kocuk-Luo closure" in record[
        "publication_boundary"
    ]["may_not_claim"]
