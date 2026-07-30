import hashlib
import json

from pst_decomp.pst_13tap_physical import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_base_root_placement_preregistration.json"
)
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_pst3_13tap_base_root_placement_training_v1.json"
)
RESULT_SHA256 = (
    "b824d9d32b5bcfea2d3f835ef15548ecd9dca0eb1509b7f362a0919515026670"
)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _result():
    return json.loads(RESULT.read_text(encoding="utf-8"))


def test_base_placement_artifact_is_frozen_partial_no_go():
    result = _result()
    assert _sha256(RESULT) == RESULT_SHA256
    assert result["status"] == "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
    assert result["claim_status"] == "PARTIAL_NOT_COMPLETE"
    assert result["screen_result"] == "NO_GO"
    assert result["selected_placement"] is None
    assert result["preregistration_sha256"] == _sha256(PREREGISTRATION)
    assert not result["master_called"]
    assert not result["b2_called"]
    assert not result["cartesian_domain_materialized"]


def test_all_four_roots_are_strict_and_all_ac_calls_resolve():
    result = _result()
    assert result["strict_root_count"] == 4
    assert result["original_ac_call_count"] == 36
    assert result["worker_failure_count"] == 0
    for row in result["placement_records"]:
        assert row["root"]["status"] == "PASS"
        assert row["root"]["anchor_count"] == 40
        assert row["root"]["cut_count"] == 40
        assert row["root"]["selector_width"] == 39
        assert row["root"]["max_dual_objective_gap"] <= 1e-4
        assert row["checks"]["all_ac_outcomes_resolved"]


def test_direct_source_variant_breaks_physical_basin_mismatch_only():
    result = _result()
    direct = next(
        row
        for row in result["placement_records"]
        if row["candidate_id"] == "direct_source_variant"
    )
    assert direct["pst_branch_indices"] == [0, 8, 12]
    assert len(direct["physical_root_ranked_taps"]) == 8
    assert len(direct["physical_multi_active_far_taps"]) == 8
    assert direct["checks"]["physical_ranked_breadth"]
    assert direct["checks"]["physical_multi_active_far_breadth"]
    assert direct["checks"]["physical_zero"]
    assert direct["best_ranked_vs_zero_degradation"] > 0.01
    assert direct["root_relative_gap"] > 0.35
    assert not direct["checks"][
        "best_ranked_not_materially_worse_than_zero"
    ]
    assert not direct["checks"]["root_floor_not_catastrophic"]
    assert not direct["placement_pass"]


def test_other_three_placements_have_no_physical_root_rank():
    result = _result()
    rows = [
        row
        for row in result["placement_records"]
        if row["candidate_id"] != "direct_source_variant"
    ]
    assert len(rows) == 3
    assert all(row["physical_root_ranked_taps"] == [] for row in rows)
    assert all(not row["placement_pass"] for row in rows)
