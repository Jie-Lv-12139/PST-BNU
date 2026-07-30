import hashlib
import json
from pathlib import Path

from experiments.run_case14_pst3_13tap_bridge_compatibility_gate import (
    build_bridge_study,
)
from pst_decomp.pst_13tap_physical import ROOT


REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_bridge_compatibility_preregistration.json"
)
RUNNER = (
    ROOT
    / "experiments"
    / "run_case14_pst3_13tap_bridge_compatibility_gate.py"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _registration() -> dict[str, object]:
    return json.loads(REGISTRATION.read_text(encoding="utf-8"))


def test_bridge_is_full_rank_three_pst_thirteen_position_domain():
    registration = _registration()
    pst = registration["pst"]
    study = build_bridge_study(tuple(pst["branch_indices"]))
    assert pst["branch_indices"] == [0, 2, 9]
    assert pst["selector_device_count"] == 3
    assert pst["cycle_projection_rank"] == 3
    assert pst["positions_per_pst"] == 13
    assert pst["step_degrees"] == 2.5
    assert pst["selector_binary_count"] == 39
    assert pst["cartesian_size_metadata_only"] == 2197
    assert not pst["cartesian_domain_may_be_expanded"]
    assert study.tap_vector_count == 2197
    assert study.tap_cost((0, 0, 0)) == 0.0


def test_bridge_release_is_exactly_hash_bound_to_identifiability_audit():
    registration = _registration()
    release = registration["identifiability_release"]
    audit_path = ROOT / release["path"]
    assert _sha256(audit_path) == release["sha256"]
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    assert audit["findings"][
        "case14_restoration_full_rank_bridge_candidates"
    ] == [release["candidate"]]
    assert release["candidate"]["tap_vector"] == [2, -1, 1]
    assert release["candidate"]["full_rank"]


def test_gate_uses_unchanged_order_one_root_and_bounded_ac():
    registration = _registration()
    root = registration["root_order_stage"]
    ac = registration["original_ac_stage"]
    assert root["solver"] == "CLARABEL"
    assert root["path"] == "production_initial_master_cuts"
    assert root["anchor_interaction_order"] == 1
    assert root["expected_anchor_count"] == 40
    assert root["expected_cut_count"] == 40
    assert root["expected_selector_width"] == 39
    assert root["ranked_tap_count"] == 20
    assert not root["ranking_reads_ac_truth"]
    assert ac["solver"] == "GUROBI"
    assert ac["relative_gap_tolerance"] == 0.02
    assert ac["maximum_calls"] == 22


def test_gate_targets_nonzero_restoration_not_gauge_far_claim():
    registration = _registration()
    sentinel = registration["training_sentinel"]
    physical = registration["physical_scope"]
    decision = registration["decision_gate"]
    assert sentinel["tap_vector"] == [2, -1, 1]
    assert sentinel["maximum_absolute_degrees"] == 5.0
    assert sentinel["active_device_count"] == 3
    assert decision["minimum_nonzero_degrees"] == 5.0
    assert not physical["zero_tap_feasibility_required"]
    assert not physical["zero_tap_infeasibility_required"]
    assert physical["physical_zero_tap_allowed"]
    assert physical["exact_zero_tap_infeasibility_allowed"]
    assert decision["require_zero_outcome_resolved"]
    assert (
        decision["zero_tap_role"]
        == "DIAGNOSTIC_ONLY_EITHER_PHYSICAL_OR_EXACTLY_INFEASIBLE"
    )
    assert "far" not in decision["go"].lower()


def test_firewall_forbids_screen_truth_from_preflight_master():
    firewall = _registration()["information_firewall"]
    assert firewall["training_truth_may_select_full_rank_placement"]
    assert not firewall["training_truth_may_enter_preflight_master"]
    assert not firewall["formal_bridge_factor_generated"]
    assert not firewall["master_called"]
    assert not firewall["b2_called"]
    assert not firewall["cartesian_tap_domain_materialized"]
    forbidden = " ".join(firewall["forbidden_preflight_payload"])
    assert "tap vectors" in forbidden
    assert "AC objectives or bounds" in forbidden
    assert "training cuts or dual rows" in forbidden


def test_all_sources_and_runner_are_frozen():
    registration = _registration()
    frozen = {
        row["path"]: row["sha256"]
        for row in registration["source_freeze"]
    }
    runner_relative = str(RUNNER.relative_to(ROOT))
    assert frozen[runner_relative] == _sha256(RUNNER)
    for relative, expected in frozen.items():
        assert _sha256(ROOT / relative) == expected


def test_runner_has_no_m_b2_or_cartesian_entry_point():
    text = RUNNER.read_text(encoding="utf-8")
    assert "run_pglib_publication_benchmark" not in text
    assert "itertools.product" not in text
    assert "solve_fixed_tap_acopf" in text
    assert "_initial_master_cuts" in text
