import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STEM = ROOT / "results/experiments/tpwrs_reproducibility_manifest_v1"
RAW = STEM.with_suffix(".json")
REPORT = STEM.with_suffix(".md")
EXPECTED_SHA256 = {
    RAW: "319605bb487684abcb6f13152057341048bd8039f4e7389098ab82fe1ff708df",
    REPORT: "cd353979926ea1daaed25e916a0594a1ebaef5fce381a6e048d382fa26607457",
}


def _load():
    return json.loads(RAW.read_text(encoding="utf-8"))


def test_manifest_is_hash_sealed_and_passes_the_technical_gate():
    for path, expected in EXPECTED_SHA256.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected
    record = _load()
    assert record["status"] == (
        "PASS_TECHNICAL_REPRODUCIBILITY_PACKAGE__"
        "PARTIAL_PUBLIC_RELEASE_METADATA"
    )
    assert record["all_file_hashes_verified"]
    assert all(record["semantic_checks"].values())
    assert all(record["environment_checks"].values())
    assert record["software"]["all_dependency_pins_match"]


def test_manifest_rechecks_every_frozen_source_hash():
    record = _load()
    rows = record["evidence_files"] + record["support_files"]
    assert len(record["evidence_files"]) == 28
    assert len(record["support_files"]) == 10
    for row in rows:
        path = ROOT / row["path"]
        assert path.is_file(), row["evidence_id"]
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == row["sha256"] == row["expected_sha256"]
        assert row["hash_verified"]


def test_manifest_preserves_claim_tiers_and_solver_boundary():
    record = _load()
    tiers = {
        row["evidence_id"]: row["claim_tier"]
        for row in record["evidence_files"]
    }
    assert tiers["E1"] == "CORE_EPSILON_GLOBAL_PASS"
    assert tiers["E9"] == "PARTIAL_BOUNDARY_EVIDENCE"
    assert tiers["E10"] == "BENCHMARK_PASS_PARTIAL_EPSILON_GLOBAL"
    assert tiers["E11"] == "PARTIAL_BROADER_CASE_CLOSURE"
    assert tiers["E11b"] == "ADDITIONAL_NETWORK_EPSILON_GLOBAL_PASS"
    assert tiers["E11c"] == "ADDITIONAL_NETWORK_COMPARATOR_PASS"
    assert tiers["E11d"] == "ADDITIONAL_NETWORK_TRANSFER_ABLATION_PASS"
    assert tiers["E11e"] == "SUPPORTING_MATCHED_ABLATION_ROW"
    assert tiers["E11f"] == "SUPPORTING_MATCHED_ABLATION_ROW"
    assert tiers["E11g"] == "SUPPORTING_MATCHED_ABLATION_ROW"
    assert tiers["E11h"] == (
        "ROBUST_THEORY_CLOSURE_PASS_PARTIAL_STRICT_COMPARATOR"
    )
    assert tiers["E11i"] == "ROBUST_M_EPSILON_GLOBAL_PASS"
    assert tiers["E11j"] == "ROBUST_B2_INTERVAL_PASS_STRICT_STATUS_PARTIAL"
    assert tiers["E11k"] == "SUPPORTING_PHYSICAL_PRESCREEN"
    assert tiers["E11l"] == "SUPPORTING_PARTIAL_SOLVER_BUDGET_BOUNDARY"
    assert tiers["E14a"] == "REALISTIC_RANGE_M_PARTIAL_STRICT_CLOSURE"
    assert tiers["E14b"] == (
        "REALISTIC_RANGE_B2_PARTIAL_INFEASIBLE_POLICY"
    )
    assert tiers["E14c"] == "REALISTIC_RANGE_FINAL_PARTIAL"
    assert tiers["E14d"] == "REALISTIC_RANGE_PHYSICAL_BENEFIT_PASS"
    assert record["solver_architecture"]["kocuk_spatial_nodes"] == (
        "CVXPY_CLARABEL"
    )
    assert record["solver_architecture"]["ordinary_obbt"] == (
        "GUROBI_NATIVE_REUSED_CONVEX_QCP"
    )
    assert record["numerical_protocol"][
        "five_pst_extension_benchmark_gap_threshold"
    ] == 0.01
    assert record["numerical_protocol"][
        "case57_outer_and_spatial_relative_gap_tolerance"
    ] == 0.01
    assert record["paper_metrics"]["case57"]["certified_intervals_overlap"]
    assert not record["paper_metrics"]["case57"]["exact_tap_agreement"]
    case57_ablation = record["paper_metrics"]["case57_transfer_ablation"]
    assert case57_ablation["baseline_full_oracles"] == 3
    assert case57_ablation["pareto_full_oracles"] == 2
    assert case57_ablation["fractional_full_oracles"] == 3
    assert case57_ablation["full_method_full_oracles"] == 2
    assert case57_ablation["combined_taps_all_modes"] == 3
    assert case57_ablation["credited_family"] == "NATIVE_CURRENT_CORE_PARETO"
    case57_robust = record["paper_metrics"]["case57_robust_three_scenario"]
    assert case57_robust["claim_scope"] == (
        "ONE_DEGREE_TAP_THEORY_CLOSURE_ONLY"
    )
    assert case57_robust["m_method"]["strict_luo_status"] == "PASS"
    assert case57_robust["m_method"]["integrated_kocuk_luo_status"] == "PASS"
    assert case57_robust["m_method"][
        "full_oracle_and_reference_distinct_taps"
    ] == 1
    assert case57_robust["comparison"]["certified_intervals_overlap"]
    assert not case57_robust["strict_b2_row_pass"]
    assert not case57_robust["b1_truth_available"]
    physical13 = record["paper_metrics"]["realistic_13_position"]
    assert physical13["status"] == (
        "PARTIAL_13TAP_FINAL_PHYSICAL_V4_EVIDENCE"
    )
    assert physical13["m_tap"] == [4, 0]
    assert physical13["b2_tap"] == [4, -5]
    assert physical13["m_combined_taps"] == 38
    assert physical13["strict_luo_status"] == "PARTIAL"
    assert physical13["integrated_kocuk_luo_status"] == "PARTIAL"
    assert physical13["benefit_certificate_status"] == (
        "PASS_CASE30_13TAP_ORIGINAL_AC_BENEFIT_CERTIFICATE"
    )
    assert physical13["benefit_lower_bound"] == 100.0
    assert physical13["benefit_to_m_width_ratio"] > 500000.0


def test_manifest_records_reproducible_seeds_without_claiming_public_release():
    record = _load()
    assert record["random_seeds"]["direct_miqcp"] == 0
    assert record["random_seeds"]["stress_training"] == 2026071911
    assert record["random_seeds"]["stress_calibration"] == 2026072111
    assert record["random_seeds"]["stress_held_out_test"] == 2026073111
    assert record["claim_boundary"]["technical_evidence_package"] == "PASS"
    assert record["claim_boundary"]["public_repository_url"] is None
    assert record["claim_boundary"]["realistic_far_tap_physical_evidence"] == (
        "PASS_PHYSICAL_BENEFIT_AND_NONENUMERATION__"
        "PARTIAL_STRICT_METHOD_CLOSURE"
    )
    assert not record["claim_boundary"]["submission_ready"]
    assert not record["paper_metrics"]["held_out_policy"][
        "global_cost_certification_complete"
    ]
    assert record["generated_at_utc"] == "2026-07-21T10:16:22+00:00"
