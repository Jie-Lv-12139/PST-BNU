import json

from pst_decomp.case14_congestion_protocol import ROOT


ARTIFACT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_root_placement_training_v1.json"
)


def _artifact() -> dict[str, object]:
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def test_result_remains_partial_no_go():
    artifact = _artifact()
    assert artifact["status"] == "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
    assert artifact["screen_result"] == "NO_GO"
    assert artifact["selected_candidate"] is None
    assert artifact["claim_status"] == "PARTIAL_NOT_COMPLETE"


def test_first_placement_breaks_the_root_physics_basin_mismatch():
    row = _artifact()["placement_records"][0]
    assert row["pst_branch_indices"] == [0, 2, 5, 9]
    assert row["strict_root_pass"]
    assert row["root"]["anchor_count"] == 53
    assert row["root"]["cut_count"] == 53
    assert row["root"]["max_dual_objective_gap"] <= 1e-4
    assert row["zero_status"] == "EXACT_INFEASIBLE"
    assert row["first_physical_rank"] == 4
    assert row["first_physical_far_rank"] == 4
    assert len(row["physical_root_ranked_taps"]) == 6
    assert len(row["physical_root_ranked_far_taps"]) == 6
    assert row["registered_far_tap_physical"]
    assert row["best_far_tap"] == [2, -6, 6, 1]
    assert row["best_far_maximum_loading_ratio"] >= 0.95
    assert row["worker_failure_count"] == 0


def test_frozen_no_go_is_only_the_missing_near_comparator_claim():
    row = _artifact()["placement_records"][0]
    failed = {
        name for name, passed in row["checks"].items() if not passed
    }
    assert failed == {
        "admissible_physical_claim_mode",
        "physical_ranked_near_comparator_exists",
    }
    assert row["claim_mode"] == "NONE"
    assert row["conservative_near_lower_minus_far_upper"] is None
    assert not row["placement_pass"]


def test_second_placement_remains_root_physics_misaligned():
    row = _artifact()["placement_records"][1]
    assert row["pst_branch_indices"] == [0, 7, 11, 14]
    assert row["strict_root_pass"]
    assert row["registered_far_tap_physical"]
    assert row["physical_root_ranked_taps"] == []
    assert row["first_physical_rank"] is None
    assert not row["placement_pass"]
