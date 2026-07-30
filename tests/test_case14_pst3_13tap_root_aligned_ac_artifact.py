import hashlib
import json

from pst_decomp.pst_13tap_physical import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_root_aligned_ac_preregistration.json"
)
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_pst3_13tap_root_aligned_ac_training_v1.json"
)
RESULT_SHA256 = (
    "dd3376c9cef69817ee78fc4f7785a89251c383b04cc9cf9950cbfbc4352efa46"
)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _result():
    return json.loads(RESULT.read_text(encoding="utf-8"))


def test_root_aligned_artifact_is_frozen_partial_no_go():
    result = _result()
    assert _sha256(RESULT) == RESULT_SHA256
    assert result["status"] == "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
    assert result["screen_result"] == "NO_GO"
    assert result["claim_status"] == "PARTIAL_NOT_COMPLETE"
    assert result["preregistration_sha256"] == _sha256(PREREGISTRATION)
    assert result["selected_training_candidate"] is None
    assert not result["formal_scenario_generated"]
    assert not result["master_called"]
    assert not result["b2_called"]
    assert not result["cartesian_domain_materialized"]


def test_every_root_is_strict_but_every_ranked_ac_point_is_infeasible():
    result = _result()
    rows = result["candidate_records"]
    assert len(rows) == 5
    assert result["strict_root_count"] == 5
    assert result["original_ac_call_count"] == 65
    assert result["worker_failure_count"] == 0
    assert all(row["root"]["status"] == "PASS" for row in rows)
    assert max(
        row["root"]["max_dual_objective_gap"] for row in rows
    ) <= 1e-4
    assert all(row["zero_physical"] for row in rows)
    assert all(not row["zero_exact_infeasible"] for row in rows)
    assert all(len(row["root_ranked_taps"]) == 12 for row in rows)
    assert all(not row["physical_root_ranked_taps"] for row in rows)
    assert all(
        ac["solver_status"] == "INFEASIBLE"
        for row in rows
        for ac in row["original_ac_rows"][1:]
    )


def test_high_contrast_root_direction_is_stable_and_ac_disjoint():
    rows = _result()["candidate_records"]
    for row in rows[:4]:
        assert all(
            tap[1:] == [-6, -5] for tap in row["root_ranked_taps"]
        )
    assert all(
        row["checks"]["strict_root"]
        and row["checks"]["zero_resolved"]
        and row["checks"]["all_ac_outcomes_resolved"]
        and not row["checks"]["early_physical_anchor"]
        and not row["checks"]["physical_root_ranked_breadth"]
        and not row["checks"]["economic_or_restoration_signal"]
        for row in rows
    )
