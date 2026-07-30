import json

from pst_decomp.pst_13tap_physical import ROOT


ARTIFACT = (
    ROOT
    / "results"
    / "experiments"
    / "case30_pst3_13tap_bridge_screen_training_v1.json"
)


def _artifact() -> dict[str, object]:
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def test_result_is_training_only_partial_no_go():
    artifact = _artifact()
    assert artifact["status"] == "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
    assert artifact["screen_result"] == "NO_GO"
    assert artifact["selected_candidate"] is None
    assert artifact["claim_status"] == "PARTIAL_NOT_COMPLETE"
    assert artifact["execution_amendment"][
        "scientific_gates_unchanged"
    ]


def test_strict_root_and_ac_overlap_pass():
    row = _artifact()["candidate_record"]
    root = row["root"]
    assert row["pst_branch_indices"] == [0, 5, 17]
    assert row["cycle_projection_rank"] == 3
    assert row["cycle_projection_minimum_singular_value"] == 0.5
    assert root["status"] == "PASS"
    assert root["anchor_count"] == 40
    assert root["cut_count"] == 40
    assert root["selector_width"] == 39
    assert root["max_dual_objective_gap"] < 1e-4
    assert len(row["root_ranked_taps"]) == 20
    assert len(row["ac_rows"]) == 22
    assert len(row["physical_root_ranked_taps"]) == 10
    assert len(row["physical_root_ranked_far_taps"]) == 10
    assert len(row["physical_root_ranked_multi_far_taps"]) == 10
    assert row["first_physical_rank"] == 1
    assert row["first_multi_far_rank"] == 1
    assert row["worker_failure_count"] == 0


def test_value_gate_fails_without_relaxation():
    row = _artifact()["candidate_record"]
    assert row["zero_status"] == "PHYSICAL"
    assert row["best_multi_far_tap"] == [6, -6, 0]
    assert 0.03 < row["conservative_improvement"] < 0.05
    assert row["candidate_vs_sentinel_degradation"] > 0.05
    assert row["root_relative_gap"] < 0.5
    failed = {
        name for name, passed in row["checks"].items() if not passed
    }
    assert failed == {
        "candidate_value_or_restoration",
        "multi_active_candidate_near_sentinel",
    }
    assert not row["candidate_pass"]


def test_no_heavy_or_cartesian_stage_was_opened():
    artifact = _artifact()
    firewall = artifact["information_firewall"]
    assert not firewall["master_called"]
    assert not firewall["b2_called"]
    assert not firewall["cartesian_tap_domain_materialized"]
    assert artifact["pst"]["cartesian_size_metadata_only"] == 2197
    assert not artifact["pst"]["cartesian_domain_may_be_expanded"]
