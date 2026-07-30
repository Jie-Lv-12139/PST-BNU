import hashlib
import json

from pst_decomp.pst_13tap_physical import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_bridge_compatibility_v2_preregistration.json"
)
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_pst3_13tap_bridge_compatibility_training_v2.json"
)
RESULT_SHA256 = (
    "2c9006e21df614d5c7bc0e1c96cf88f0e2a9942b3f7cf9a4b84c31c82977ae6e"
)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _result():
    return json.loads(RESULT.read_text(encoding="utf-8"))


def test_case14_bridge_v2_is_frozen_final_basis_no_go():
    result = _result()
    assert _sha256(RESULT) == RESULT_SHA256
    assert result["status"] == "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
    assert result["claim_status"] == "PARTIAL_NOT_COMPLETE"
    assert result["gate_result"] == "NO_GO_FINAL_EQUIVALENT_BASIS"
    assert result["preregistration_sha256"] == _sha256(PREREGISTRATION)
    assert result["basis_release_validation"][
        "target_is_final_untested_full_rank_basis"
    ]


def test_case14_bridge_v2_root_is_strict_but_all_ranks_are_infeasible():
    result = _result()
    root = result["root"]
    assert root["status"] == "PASS"
    assert root["anchor_count"] == 40
    assert root["cut_count"] == 40
    assert root["selector_width"] == 39
    assert root["max_dual_objective_gap"] <= 1e-4
    assert len(result["root_ranked_taps"]) == 20
    assert all(tap[1] == -6 for tap in result["root_ranked_taps"])
    assert result["physical_root_ranked_taps"] == []
    assert result["physical_nontrivial_root_ranked_taps"] == []
    assert result["unresolved_taps"] == []


def test_case14_bridge_v2_resolves_zero_and_sentinel_without_downstream_run():
    result = _result()
    assert result["zero_tap_outcome"] == "EXACT_INFEASIBLE"
    assert result["zero_tap_exact_infeasible"]
    assert not result["zero_tap_physical"]
    assert result["registered_sentinel_objective"] is not None
    sentinel = [
        row
        for row in result["original_ac_rows"]
        if row["tap_vector"] == [2, -1, 1]
    ]
    assert len(sentinel) == 1
    assert sentinel[0]["physical_status"] == "PASS"
    assert result["worker_failure_count"] == 0
    assert not result["information_firewall"]["master_called"]
    assert not result["information_firewall"]["b2_called"]


def test_case14_bridge_v2_closes_only_the_parent_basis_route():
    result = _result()
    checks = result["checks"]
    assert checks["strict_root"]
    assert checks["final_equivalent_basis_audited"]
    assert checks["zero_outcome_resolved"]
    assert checks["registered_canonical_sentinel_physical"]
    assert checks["all_ac_outcomes_resolved"]
    assert not checks["first_physical_rank_within_limit"]
    assert not checks["physical_ranked_breadth"]
    assert "closes further basis checks" in result["authorization"]
