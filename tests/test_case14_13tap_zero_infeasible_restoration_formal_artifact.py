import json

from pst_decomp.case14_congestion_protocol import ROOT


ARTIFACT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_restoration_formal_gate_v1.json"
)


def _artifact() -> dict[str, object]:
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def test_formal_restoration_gate_passes_without_claiming_closure():
    artifact = _artifact()
    assert artifact["status"] == "PASS_FORMAL_RESTORATION_GATE"
    assert artifact["decision"] == "GO_PREREGISTER_DETERMINISTIC_M"
    assert artifact["claim_status"] == "PARTIAL_NOT_COMPLETE"
    assert artifact["claim_mode"] == "ZERO_INFEASIBLE_FEASIBILITY_RESTORATION"
    assert artifact["zero_status"] == "EXACT_INFEASIBLE"
    assert all(artifact["checks"].values())


def test_fresh_row_preserves_strict_root_and_far_physical_breadth():
    artifact = _artifact()
    root = artifact["root"]
    assert root["status"] == "PASS"
    assert root["anchor_count"] == 53
    assert root["cut_count"] == 53
    assert root["max_dual_objective_gap"] <= 1e-4
    assert artifact["first_physical_rank"] == 4
    assert artifact["first_physical_far_rank"] == 4
    assert len(artifact["physical_root_ranked_taps"]) == 6
    assert len(artifact["physical_far_taps"]) == 6
    assert artifact["best_far_tap"] == [2, -6, 6, 1]
    assert artifact["best_far_maximum_loading_ratio"] >= 0.94


def test_all_formal_ac_rows_are_resolved_and_firewalled():
    artifact = _artifact()
    assert artifact["unresolved_original_ac_count"] == 0
    assert artifact["worker_failure_count"] == 0
    assert len(artifact["original_ac_rows"]) == 25
    firewall = artifact["information_firewall"]
    assert firewall["formal_factor_fixed_before_gate"]
    assert not firewall["formal_factor_contains_tap_truth"]
    assert not firewall["root_ranking_reads_ac_truth"]
    assert not firewall["cartesian_tap_domain_materialized"]
    assert not firewall["training_result_may_enter_master"]
