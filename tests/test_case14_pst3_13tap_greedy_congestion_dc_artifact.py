import hashlib
import json

from pst_decomp.pst_13tap_physical import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_greedy_congestion_dc_preregistration.json"
)
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_pst3_13tap_greedy_congestion_dc_training_v1.json"
)
RESULT_SHA256 = (
    "838a98e76181e305e1dea25d8fc1e3f35cb108a6419c93faef3f938ab8a65e82"
)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _result():
    return json.loads(RESULT.read_text(encoding="utf-8"))


def test_greedy_congestion_dc_artifact_is_frozen_partial_no_go():
    result = _result()
    assert _sha256(RESULT) == RESULT_SHA256
    assert result["status"] == "NO_GO_PARTIAL_NOT_CLOSURE"
    assert result["claim_status"] == "PARTIAL_NOT_COMPLETE"
    assert result["preregistration_sha256"] == _sha256(PREREGISTRATION)
    assert result["retained_candidates"] == []
    assert result["strict_root_call_count"] == 0
    assert result["original_ac_call_count"] == 0
    assert result["master_call_count"] == 0
    assert result["b2_call_count"] == 0
    assert not result["cartesian_domain_materialized"]


def test_all_cycle_continuous_control_has_no_active_power_value():
    result = _result()
    rows = result["profile_diagnostics"]
    assert len(rows) == 120
    assert result["counters"] == {
        "dc_solve_count": 240,
        "profile_count": 120,
    }
    assert all(row["zero_dc_status"] == "OPTIMAL" for row in rows)
    assert all(row["all_cycle_dc_status"] == "OPTIMAL" for row in rows)
    assert all(
        row["preliminary_mode"] == "NO_PRELIMINARY_SIGNAL" for row in rows
    )
    assert all(not row["greedy_evaluated"] for row in rows)
    assert all(not row["candidate_pass"] for row in rows)
    assert max(
        abs(row["all_cycle_relative_improvement"]) for row in rows
    ) <= 1e-12
    assert max(
        abs(row["all_cycle_cheap_generation_gain_mw"]) for row in rows
    ) <= 1e-9


def test_no_downstream_certificate_stage_was_opened():
    result = _result()
    assert not result["information_firewall"]["formal_scenario_generated"]
    assert not result["information_firewall"]["strict_root_called"]
    assert not result["information_firewall"]["original_ac_called"]
    assert not result["information_firewall"]["master_called"]
    assert not result["information_firewall"]["b2_called"]
    assert result["next_action"].startswith("Freeze PARTIAL")
