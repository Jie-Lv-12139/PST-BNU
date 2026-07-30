import json

from pst_decomp.pst_13tap_physical import ROOT


ARTIFACT = (
    ROOT
    / "results"
    / "experiments"
    / "case30_pst4_13tap_compatibility_screen_training_v1.json"
)


def _artifact() -> dict[str, object]:
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def test_result_is_frozen_partial_no_go():
    artifact = _artifact()
    assert artifact["status"] == "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
    assert artifact["screen_result"] == "NO_GO"
    assert artifact["selected_candidate"] is None
    assert artifact["claim_status"] == "PARTIAL_NOT_COMPLETE"


def test_strict_root_gate_stops_before_any_ac_call():
    row = _artifact()["candidate_record"]
    assert row["pst_branch_indices"] == [0, 4, 5, 17]
    assert row["cycle_projection_rank"] == 4
    assert row["root"]["anchor_count"] == 53
    assert row["root"]["cut_count"] == 53
    assert row["root"]["selector_width"] == 52
    assert row["root"]["status"] == "SOLVER_WARNING"
    assert row["root"]["max_dual_objective_gap"] > 1e-4
    assert row["root"]["max_dual_objective_gap"] < 2e-4
    assert row["root_ranked_taps"] == []
    assert row["ac_rows"] == []
    assert row["checks"] == {"strict_root": False}
    assert not row["candidate_pass"]
