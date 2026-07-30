from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT
    / "results"
    / "experiments"
    / "case30_13tap_robust_v4_provenance_replication_m_v1.json"
)
EXPECTED_SHA256 = (
    "ebe72e5808ea480fb6308eea510e3ba5126003adfa3924809d6c570b3e5c4b1f"
)


def _load():
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def test_robust_replication_artifact_is_hash_sealed_and_passes_every_gate():
    assert hashlib.sha256(ARTIFACT.read_bytes()).hexdigest() == EXPECTED_SHA256
    record = _load()
    assert record["status"] == "PASS_CASE30_ROBUST_V4_CORE"
    assert all(record["hard_gate_checks"].values())
    assert record["project_complete"] is False


def test_robust_replication_closes_strict_integrated_and_spatial_certificates():
    record = _load()
    benchmark = record["benchmark"]
    row, = benchmark["rows"]
    assert benchmark["case"] == "pglib_opf_case30_ieee"
    assert benchmark["pst_branch_indices"] == [0, 17]
    assert benchmark["tap_steps_deg"] == [2.5, 2.5]
    assert benchmark["direct_tap_cost"] == 0.0
    assert row["tap_vector"] == [4, 0]
    assert row["strict_luo_status"] == "PASS"
    assert row["integrated_kocuk_luo_status"] == "PASS"
    assert row["branching_certificate_status"] == "PASS"
    assert row["branching_certificate_solved_nodes"] >= 3
    assert row["missing_dual_leaves"] == 0
    assert row["gap_percent"] <= 1.0
    assert row["lower_bound"] <= row["upper_bound"]


def test_robust_replication_is_factorized_and_nonenumerative():
    row, = _load()["benchmark"]["rows"]
    assert row["selector_encoding"] == "factorized_per_pst_one_hot"
    assert row["selector_binary_count"] == 26
    assert row["cartesian_tap_vector_count"] == 169
    assert row["active_path_materialized_tap_vectors"] is False
    assert row["active_path_uses_exhaustive_truth"] is False
    assert row["full_oracle_and_reference_distinct_taps"] == 38
    assert row["full_oracle_and_reference_tap_fraction"] < 0.5
    run = _load()["benchmark"]["run_configuration"]
    assert run["historical_m_artifact_opened"] == "false"
    assert run["historical_b2_artifact_opened"] == "false"
    assert run["exhaustive_truth_opened"] == "false"


def test_robust_replication_selected_tap_is_original_ac_physical():
    audit = _load()["selected_tap_original_ac_audit"]
    assert audit["status"] == "PASS"
    assert audit["coverage_status"] == "COMPLETE"
    tap_row, = audit["tap_rows"]
    assert tap_row["tap_vector"] == [4, 0]
    assert tap_row["physical_status"] == "PASS"
    assert tap_row["max_limit_violation"] <= 1e-6
    assert tap_row["ac_balance_residual"] <= 1e-6
    assert len(tap_row["scenario_rows"]) == 4
    assert all(
        row["physical_status"] == "PASS"
        and row["max_limit_violation"] <= 1e-6
        and row["ac_balance_residual"] <= 1e-6
        for row in tap_row["scenario_rows"]
    )


def test_robust_replication_keeps_optional_failures_and_claim_limits_explicit():
    record = _load()
    diagnostics = record["diagnostic_only"]
    assert diagnostics["benchmark_row_status"] == "PARTIAL"
    assert diagnostics["partition_reference_failures"] > 0
    assert diagnostics["independent_B2"] == "NOT_RUN_IN_THIS_REPLICATION"
    assert diagnostics["fresh_robust_zero_tap_benefit"] == "NOT_CLAIMED"
    assert "large-network closure" in record["claim_boundary"]["not_claimed"]
