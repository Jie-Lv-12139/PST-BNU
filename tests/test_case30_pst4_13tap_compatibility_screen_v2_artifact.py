import json

from pst_decomp.pst_13tap_physical import ROOT


ARTIFACT = (
    ROOT
    / "results"
    / "experiments"
    / "case30_pst4_13tap_compatibility_screen_training_v2.json"
)


def _artifact() -> dict[str, object]:
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def test_v2_result_is_the_final_partial_no_go():
    artifact = _artifact()
    assert artifact["status"] == "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
    assert artifact["screen_result"] == "NO_GO_FINAL_PLACEMENT_SCREEN"
    assert artifact["selected_candidate"] is None
    assert artifact["claim_status"] == "PARTIAL_NOT_COMPLETE"


def test_root_passes_but_every_ranked_tap_is_exact_ac_infeasible():
    row = _artifact()["candidate_record"]
    assert row["pst_branch_indices"] == [0, 2, 4, 17]
    assert row["cycle_projection_rank"] == 4
    assert row["root"]["status"] == "PASS"
    assert row["root"]["anchor_count"] == 53
    assert row["root"]["cut_count"] == 53
    assert row["root"]["max_dual_objective_gap"] <= 1e-4
    assert len(row["root_ranked_taps"]) == 24
    assert row["physical_root_ranked_taps"] == []
    assert len(row["exact_infeasible_root_ranked_taps"]) == 24
    assert row["unresolved_root_ranked_taps"] == []
    assert row["worker_failure_count"] == 0


def test_zero_and_registered_far_sentinel_are_physically_feasible():
    row = _artifact()["candidate_record"]
    assert row["zero_status"] == "PHYSICAL"
    by_tap = {
        tuple(item["tap_vector"]): item for item in row["ac_rows"]
    }
    zero = by_tap[(0, 0, 0, 0)]
    sentinel = by_tap[(4, 0, 0, 0)]
    assert zero["physical_status"] == "PASS"
    assert sentinel["physical_status"] == "PASS"
    assert sentinel["objective"] < zero["objective"]
    assert sentinel["max_power_balance_residual_mva"] <= 1e-6
    assert sentinel["max_limit_violation"] <= 1e-6


def test_failure_is_root_physics_alignment_not_execution_noise():
    row = _artifact()["candidate_record"]
    failed = {
        name for name, passed in row["checks"].items() if not passed
    }
    assert "strict_root" not in failed
    assert "worker_failures_zero" not in failed
    assert "registered_sentinel_physical" not in failed
    assert "zero_resolved_as_physical_or_exact_infeasible" not in failed
    assert "physical_ranked_breadth" in failed
    assert "physical_multi_far_breadth" in failed
    assert "root_floor_compatible_with_candidate" in failed
