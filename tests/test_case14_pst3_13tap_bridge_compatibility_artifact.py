import hashlib
import json

from pst_decomp.pst_13tap_physical import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_bridge_compatibility_preregistration.json"
)
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_pst3_13tap_bridge_compatibility_training_v1.json"
)
RESULT_SHA256 = (
    "51a7d9fe383237f6ae711c2d2e947529667592a85db1ce1124de7176a164f4e3"
)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _result():
    return json.loads(RESULT.read_text(encoding="utf-8"))


def test_case14_bridge_v1_artifact_is_frozen_partial_no_go():
    result = _result()
    assert _sha256(RESULT) == RESULT_SHA256
    assert result["status"] == "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
    assert result["claim_status"] == "PARTIAL_NOT_COMPLETE"
    assert result["gate_result"] == "NO_GO"
    assert result["preregistration_sha256"] == _sha256(PREREGISTRATION)


def test_case14_bridge_v1_root_passes_but_has_no_ac_overlap():
    result = _result()
    root = result["root"]
    assert root["status"] == "PASS"
    assert root["anchor_count"] == 40
    assert root["cut_count"] == 40
    assert root["selector_width"] == 39
    assert root["selector_block_sizes"] == [13, 13, 13]
    assert root["max_dual_objective_gap"] <= 1e-4
    assert len(result["root_ranked_taps"]) == 20
    assert result["physical_root_ranked_taps"] == []
    assert result["physical_nontrivial_root_ranked_taps"] == []
    assert result["unresolved_taps"] == []


def test_case14_bridge_v1_resolves_zero_and_sentinel_without_m():
    result = _result()
    assert result["zero_tap_outcome"] == "EXACT_INFEASIBLE"
    assert result["zero_tap_exact_infeasible"]
    assert not result["zero_tap_physical"]
    assert result["registered_sentinel_objective"] is not None
    sentinel_rows = [
        row
        for row in result["original_ac_rows"]
        if row["tap_vector"] == [2, -1, 1]
    ]
    assert len(sentinel_rows) == 1
    assert sentinel_rows[0]["physical_status"] == "PASS"
    assert result["worker_failure_count"] == 0
    assert not result["information_firewall"]["master_called"]
    assert not result["information_firewall"]["b2_called"]


def test_case14_bridge_v1_failure_is_the_registered_overlap_gate():
    result = _result()
    checks = result["checks"]
    assert checks["strict_root"]
    assert checks["zero_outcome_resolved"]
    assert checks["registered_canonical_sentinel_physical"]
    assert checks["all_ac_outcomes_resolved"]
    assert checks["worker_failures_zero"]
    assert not checks["first_physical_rank_within_limit"]
    assert not checks["physical_ranked_breadth"]
    assert not checks["best_nontrivial_near_sentinel"]
