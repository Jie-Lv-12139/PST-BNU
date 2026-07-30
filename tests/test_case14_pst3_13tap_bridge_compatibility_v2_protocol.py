import hashlib
import json

import numpy as np

from experiments.run_case14_pst3_13tap_bridge_compatibility_gate import (
    build_bridge_study,
)
from experiments.run_case14_pst3_13tap_bridge_compatibility_gate_v2 import (
    _validate_basis_release,
)
from experiments.run_pst_cycle_identifiability_audit import (
    _cycle_projection,
)
from pst_decomp.pst_13tap_physical import ROOT


REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_bridge_compatibility_v2_preregistration.json"
)
RUNNER = (
    ROOT
    / "experiments"
    / "run_case14_pst3_13tap_bridge_compatibility_gate_v2.py"
)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _registration():
    return json.loads(REGISTRATION.read_text(encoding="utf-8"))


def test_v2_is_the_only_remaining_full_rank_parent_basis():
    registration = _registration()
    release = registration["basis_release"]
    validation = _validate_basis_release(registration)
    assert release["target_pst_branch_indices"] == [0, 5, 9]
    assert [
        row["cycle_projection_rank"]
        for row in validation["observed_three_branch_subsets"]
    ] == [2, 3, 3, 2]
    assert release["three_branch_subsets"][1]["role"] == (
        "V2_FINAL_UNTESTED_FULL_RANK_BASIS"
    )
    assert release["three_branch_subsets"][2]["role"] == "V1_FROZEN_NO_GO"
    assert not release["additional_basis_after_v2_allowed"]


def test_v2_complete_tap_coordinates_are_physically_equivalent_to_v1():
    registration = _registration()
    network = build_bridge_study((0, 5, 9)).network
    projection_v1 = _cycle_projection(network, (0, 2, 9))
    projection_v2 = _cycle_projection(network, (0, 5, 9))
    assert np.max(np.abs(projection_v1 - projection_v2)) <= 1e-9
    assert registration["training_sentinel"]["tap_vector"] == [2, -1, 1]


def test_v2_keeps_optional_resolved_zero_and_unchanged_solvers():
    registration = _registration()
    physical = registration["physical_scope"]
    root = registration["root_order_stage"]
    ac = registration["original_ac_stage"]
    assert not physical["zero_tap_feasibility_required"]
    assert not physical["zero_tap_infeasibility_required"]
    assert physical["exact_zero_tap_infeasibility_allowed"]
    assert registration["decision_gate"]["require_zero_outcome_resolved"]
    assert root["solver"] == "CLARABEL"
    assert root["anchor_interaction_order"] == 1
    assert root["expected_anchor_count"] == 40
    assert root["ranked_tap_count"] == 20
    assert ac["solver"] == "GUROBI"
    assert ac["maximum_calls"] == 22


def test_v2_domain_is_factorized_and_zero_cost():
    registration = _registration()
    pst = registration["pst"]
    study = build_bridge_study(tuple(pst["branch_indices"]))
    assert pst["branch_indices"] == [0, 5, 9]
    assert pst["cycle_projection_rank"] == 3
    assert pst["selector_binary_count"] == 39
    assert pst["cartesian_size_metadata_only"] == 2197
    assert not pst["cartesian_domain_may_be_expanded"]
    assert study.tap_vector_count == 2197
    assert study.tap_cost((0, 0, 0)) == 0.0


def test_v2_sources_and_runner_are_hash_frozen():
    registration = _registration()
    frozen = {
        row["path"]: row["sha256"]
        for row in registration["source_freeze"]
    }
    runner_relative = str(RUNNER.relative_to(ROOT))
    assert frozen[runner_relative] == _sha256(RUNNER)
    for relative, expected in frozen.items():
        assert _sha256(ROOT / relative) == expected


def test_v2_firewall_and_no_cartesian_or_m_entry_point():
    registration = _registration()
    firewall = registration["information_firewall"]
    assert firewall["training_truth_may_select_final_full_rank_basis"]
    assert not firewall["training_truth_may_enter_preflight_master"]
    assert not firewall["master_called"]
    assert not firewall["b2_called"]
    text = RUNNER.read_text(encoding="utf-8")
    assert "run_pglib_publication_benchmark" not in text
    assert "itertools.product" not in text
    assert "_rank_root_taps" in text
    assert "_parallel" in text
