import hashlib
import itertools
import json

import numpy as np

from experiments.run_case14_pst3_13tap_bridge_compatibility_gate import (
    build_bridge_study,
)
from experiments.run_case14_pst3_13tap_base_root_placement_screen import (
    _topology_record,
)
from experiments.run_pst_cycle_identifiability_audit import (
    _cycle_projection,
)
from pst_decomp.case14_congestion_protocol import case14_cycle_branches
from pst_decomp.pst_13tap_physical import ROOT


REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_base_root_placement_preregistration.json"
)
RUNNER = (
    ROOT
    / "experiments"
    / "run_case14_pst3_13tap_base_root_placement_screen.py"
)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _registration():
    return json.loads(REGISTRATION.read_text(encoding="utf-8"))


def test_topology_prefilter_counts_and_global_conditioning_optimum():
    registration = _registration()
    topology = registration["topology_prefilter"]
    eligible = tuple(case14_cycle_branches())
    study = build_bridge_study((4, 8, 12))
    rank_three = []
    for branches in itertools.combinations(eligible, 3):
        projection = _cycle_projection(study.network, branches)
        if int(np.linalg.matrix_rank(projection, tol=1e-9)) != 3:
            continue
        singular = np.linalg.svd(projection, compute_uv=False)
        rank_three.append((
            min(float(value) for value in singular if value > 1e-9),
            branches,
        ))
    assert len(eligible) == topology["eligible_branch_count"] == 19
    assert len(tuple(itertools.combinations(eligible, 3))) == 969
    assert len(rank_three) == topology["rank_three_combination_count"] == 823
    assert max(rank_three) == (
        0.6198001459644153,
        (4, 8, 12),
    )


def test_all_registered_placements_are_new_full_rank_domains():
    registration = _registration()
    expected = [
        (4, 8, 12),
        (0, 8, 12),
        (1, 3, 18),
        (1, 7, 19),
    ]
    assert [
        tuple(row["pst_branch_indices"])
        for row in registration["candidate_placements"]
    ] == expected
    for row in registration["candidate_placements"]:
        branches = tuple(row["pst_branch_indices"])
        rank, sigma = _topology_record(branches)
        study = build_bridge_study(branches)
        assert rank == row["cycle_projection_rank"] == 3
        assert abs(
            sigma - row["cycle_projection_minimum_singular_value"]
        ) <= 1e-12
        assert study.tap_vector_count == 2197
        assert study.selector_layout.width == 39
        assert study.tap_cost((0, 0, 0)) == 0.0
        assert branches not in {(0, 2, 9), (0, 5, 9)}


def test_screen_is_bounded_before_any_pressure_or_master():
    registration = _registration()
    root = registration["root_order_stage"]
    ac = registration["original_ac_stage"]
    assert root["solver"] == "CLARABEL"
    assert root["anchor_interaction_order"] == 1
    assert root["expected_anchor_count_per_placement"] == 40
    assert root["ranked_tap_count_per_strict_placement"] == 8
    assert root["maximum_root_count"] == 4
    assert root["maximum_root_anchor_solves"] == 160
    assert ac["solver"] == "GUROBI"
    assert ac["workers"] == 4
    assert ac["maximum_total_calls"] == 36
    assert not registration["pst"]["cartesian_domain_may_be_expanded"]


def test_future_stressed_case_keeps_user_authorized_optional_zero():
    physical = _registration()["physical_scope"]
    assert physical["base_admission_requires_physical_zero"]
    assert not physical["future_stressed_case_zero_tap_feasibility_required"]
    assert physical["future_exact_zero_tap_infeasibility_allowed"]


def test_information_firewall_allows_design_but_not_master_leakage():
    firewall = _registration()["information_firewall"]
    assert firewall["base_training_truth_may_select_placement"]
    assert firewall[
        "base_training_flow_sensitivity_may_design_training_pressure"
    ]
    assert not firewall["base_training_truth_may_enter_future_master"]
    assert not firewall["formal_scenario_generated"]
    assert not firewall["master_called"]
    assert not firewall["b2_called"]
    assert not firewall["cartesian_tap_domain_materialized"]


def test_sources_and_runner_are_hash_frozen():
    registration = _registration()
    frozen = {
        row["path"]: row["sha256"]
        for row in registration["source_freeze"]
    }
    runner_relative = str(RUNNER.relative_to(ROOT))
    assert frozen[runner_relative] == _sha256(RUNNER)
    for relative, expected in frozen.items():
        assert _sha256(ROOT / relative) == expected


def test_runner_has_no_pressure_search_m_or_cartesian_entry_point():
    text = RUNNER.read_text(encoding="utf-8")
    assert "build_structured_pressure_profiles" not in text
    assert "run_pglib_publication_benchmark" not in text
    assert "itertools.product" not in text
    assert "_root_record" in text
    assert "_rank_root_taps" in text
    assert "_parallel" in text
