import hashlib
import json
from types import SimpleNamespace

import experiments.run_case30_pst3_13tap_bridge_screen_v2 as v2
from pst_decomp.pst_13tap_physical import ROOT


AMENDMENT = (
    ROOT
    / "experiments"
    / "case30_pst3_13tap_bridge_screen_execution_amendment.json"
)
INCIDENT = (
    ROOT
    / "results"
    / "experiments"
    / "case30_pst3_13tap_bridge_screen_attempt1_incident.json"
)


def _sha256(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_attempt_one_is_only_an_execution_incident():
    incident = json.loads(INCIDENT.read_text(encoding="utf-8"))
    assert incident["status"] == "EXECUTION_INCIDENT_NO_SCIENTIFIC_RESULT"
    assert incident["diagnosis"]["root_solve_completed"]
    assert not incident["diagnosis"]["root_rank_returned"]
    assert incident["diagnosis"]["original_ac_call_count"] == 0
    assert incident["diagnosis"]["master_call_count"] == 0
    assert not incident["result_artifact_created"]
    assert not incident["scientific_gates_evaluated"]
    assert incident["scientific_result"] is None


def test_amendment_changes_only_the_zero_exclusion_width():
    amendment = json.loads(AMENDMENT.read_text(encoding="utf-8"))
    assert amendment["status"] == "FROZEN_BEFORE_CORRECTED_EXECUTION"
    correction = amendment["correction_scope"]
    assert not correction["scientific_threshold_changed"]
    assert not correction["solver_architecture_changed"]
    assert not correction["new_information_entered"]
    assert "width three" in correction["changed"]
    assert "all decision gates and stopping rules" in correction["unchanged"]


def test_amendment_frozen_sources_match():
    amendment = json.loads(AMENDMENT.read_text(encoding="utf-8"))
    for source in amendment["source_freeze"]:
        assert _sha256(ROOT / source["path"]) == source["sha256"]


def test_corrected_ranker_starts_with_three_dimensional_zero(
    monkeypatch,
):
    exclusions = []
    solutions = iter(((1, 0, 0), (0, 1, 0)))

    monkeypatch.setattr(
        v2,
        "_initial_master_cuts",
        lambda study, contexts, weights, radius: (0.0, ()),
    )
    monkeypatch.setattr(
        v2,
        "FactorizedMasterWorkspace",
        lambda study, floor: object(),
    )

    def solve(study, cuts, floor, excluded_tap_vectors, workspace):
        exclusions.append(excluded_tap_vectors)
        return SimpleNamespace(
            status="optimal",
            selected_tap_vector=next(solutions),
        )

    monkeypatch.setattr(v2, "solve_factorized_master", solve)
    floor = SimpleNamespace(floor_value=0.0)
    ranked = v2._rank_root_master_taps(object(), floor, 2)
    assert ranked == ((1, 0, 0), (0, 1, 0))
    assert exclusions[0] == ((0, 0, 0),)
    assert exclusions[1] == ((0, 0, 0), (1, 0, 0))
    assert all(
        len(tap) == 3
        for exclusion_set in exclusions
        for tap in exclusion_set
    )
