import json

from pst_decomp.pst_13tap_physical import ROOT


ARTIFACT = ROOT / "results/validation/pst_cycle_identifiability_audit.json"


def _artifact() -> dict[str, object]:
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def _records() -> dict[str, dict[str, object]]:
    return {
        row["label"]: row for row in _artifact()["records"]
    }


def test_primary_full_rank_evidence_is_unchanged():
    records = _records()
    for label, expected_rank in (
        ("case57_three_level_deterministic", 4),
        ("case57_three_level_robust", 4),
        ("case30_thirteen_position_deterministic", 2),
        ("case30_thirteen_position_robust", 2),
        ("case118_thirteen_position_boundary", 4),
    ):
        row = records[label]
        assert row["cycle_projection_rank"] == expected_rank
        assert row["selector_device_count"] == expected_rank
        assert row["independent_pst_effects"]
        assert row["equivalent_discrete_tap_count"] == 1


def test_case30_ten_degree_tap_is_gauge_invariant():
    row = _records()["case30_thirteen_position_deterministic"]
    assert row["selected_raw_tap"] == [4, 0]
    assert row["canonical_tap"] == [4, 0]
    assert row["selected_raw_maximum_absolute_degrees"] == 10.0
    assert row["canonical_maximum_absolute_degrees"] == 10.0
    assert row["canonical_far_in_cycle_space"]
    assert not row["coordinate_far_is_gauge_artifact"]


def test_case14_core_and_five_selector_rows_disclose_rank_deficiency():
    records = _records()
    core = records["case14_three_level_core"]
    wider = records["case14_five_selector_breadth"]
    assert core["selector_device_count"] == 4
    assert core["cycle_projection_rank"] == 3
    assert core["equivalent_discrete_tap_count"] == 1
    assert wider["selector_device_count"] == 5
    assert wider["cycle_projection_rank"] == 3
    assert wider["equivalent_discrete_tap_count"] == 1


def test_case14_raw_far_claims_are_gauge_artifacts():
    records = _records()
    expected = {
        "case14_causal_pair_far_sentinel": ([0, -1, -1, -1], 2.5),
        "case14_restoration_gate_best_far": ([2, 0, 0, 1], 5.0),
        "case14_restoration_m": ([2, -1, 0, 1], 5.0),
    }
    for label, (canonical, degrees) in expected.items():
        row = records[label]
        assert row["raw_far_by_coordinate"]
        assert row["coordinate_far_is_gauge_artifact"]
        assert not row["canonical_far_in_cycle_space"]
        assert row["canonical_tap"] == canonical
        assert row["canonical_maximum_absolute_degrees"] == degrees
        assert row["maximum_equivalence_residual_degrees"] <= 1e-9


def test_full_rank_three_selector_bridge_is_released():
    candidates = _artifact()["findings"][
        "case14_restoration_full_rank_bridge_candidates"
    ]
    assert candidates == [
        {
            "cycle_projection_rank": 3,
            "full_rank": True,
            "pst_branch_indices": [0, 2, 9],
            "removed_branch_index": 5,
            "removed_device_index": 2,
            "selector_device_count": 3,
            "tap_vector": [2, -1, 1],
        }
    ]


def test_audit_did_not_call_the_algorithm_or_formal_domain():
    artifact = _artifact()
    assert artifact["status"] == "PASS_IDENTIFIABILITY_AUDIT"
    assert not artifact["findings"]["master_or_oracle_called"]
    assert not artifact["findings"]["formal_domain_materialized"]
