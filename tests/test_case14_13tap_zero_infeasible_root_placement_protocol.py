import hashlib
import json
from pathlib import Path

from pst_decomp.case14_congestion_protocol import (
    ROOT,
    case14_cycle_branches,
)


REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_root_placement_preregistration.json"
)
RUNNER = (
    ROOT
    / "experiments"
    / "run_case14_13tap_zero_infeasible_root_placement_screen.py"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _registration() -> dict[str, object]:
    return json.loads(REGISTRATION.read_text(encoding="utf-8"))


def test_physical_scope_allows_exact_zero_infeasibility_only():
    registration = _registration()
    scope = registration["physical_scope"]
    assert not scope["zero_tap_feasibility_required"]
    assert scope["exact_zero_tap_infeasibility_allowed"]
    assert not scope[
        "timeout_missing_incumbent_or_worker_failure_counts_as_infeasible"
    ]
    assert not scope["line_parameters_changed"]
    assert not scope["generator_costs_changed"]
    assert not scope["network_topology_changed"]
    assert scope["pst_direct_cost"] == 0.0


def test_four_factorized_13_position_psts_are_on_cycle_branches():
    registration = _registration()
    pst = registration["pst"]
    cycle_branches = set(case14_cycle_branches())
    assert pst["count"] == 4
    assert pst["positions_per_pst"] == 13
    assert pst["tap_values"] == list(range(-6, 7))
    assert pst["step_degrees"] == 2.5
    assert pst["range_degrees"] == [-15.0, 15.0]
    assert pst["direct_tap_cost"] == 0.0
    assert pst["selector_binary_count"] == 52
    assert pst["cartesian_size_metadata_only"] == 28561
    assert not pst["cartesian_domain_may_be_expanded"]
    for candidate in registration["placement_candidates"]:
        branches = candidate["pst_branch_indices"]
        assert len(branches) == 4
        assert len(set(branches)) == 4
        assert set(branches) <= cycle_branches
        assert max(abs(value) for value in candidate["far_tap_vector"]) >= 4


def test_screen_uses_production_order_one_root_before_bounded_ac():
    registration = _registration()
    root = registration["root_order_stage"]
    ac = registration["original_ac_stage"]
    assert root["solver"] == "CLARABEL"
    assert root["path"] == "production_initial_master_cuts"
    assert root["anchor_interaction_order"] == 1
    assert root["expected_anchor_count"] == 53
    assert root["expected_cut_count"] == 53
    assert root["ranked_tap_count"] == 24
    assert not root["ranking_reads_ac_truth"]
    assert ac["solver"] == "GUROBI"
    assert ac["relative_gap_tolerance"] == 0.02
    assert ac["maximum_total_calls"] == 52


def test_zero_feasible_and_zero_infeasible_claim_modes_are_distinct():
    decision = _registration()["decision_gate"]
    assert decision["minimum_far_over_zero_advantage"] == 0.05
    assert decision["minimum_far_over_near_advantage"] == 0.02
    assert "exact INFEASIBLE" in decision["zero_infeasible_mode"]
    assert "near comparator lower bound" in decision["zero_infeasible_mode"]
    assert "zero lower bound" in decision["zero_feasible_mode"]


def test_information_firewall_forbids_training_truth_in_formal_master():
    firewall = _registration()["information_firewall"]
    assert firewall["training_truth_may_select_placement"]
    assert not firewall["training_truth_may_enter_formal_master"]
    assert not firewall["formal_scenario_generated_before_this_screen"]
    assert not firewall["formal_ac_truth_opened"]
    assert not firewall["master_called"]
    assert not firewall["b2_called"]
    assert not firewall["cartesian_tap_domain_materialized"]
    forbidden = " ".join(firewall["forbidden_downstream_payload"])
    assert "training tap vectors" in forbidden
    assert "training objectives or bounds" in forbidden
    assert "training cuts or dual rows" in forbidden


def test_all_frozen_sources_and_runner_hashes_match():
    registration = _registration()
    frozen = {
        row["path"]: row["sha256"]
        for row in registration["source_freeze"]
    }
    runner_relative = str(RUNNER.relative_to(ROOT))
    assert frozen[runner_relative] == _sha256(RUNNER)
    for relative, expected in frozen.items():
        assert _sha256(ROOT / relative) == expected


def test_runner_has_no_formal_or_heavy_solver_entry_point():
    text = RUNNER.read_text(encoding="utf-8")
    assert "run_pglib_publication_benchmark" not in text
    assert "run_case14_13tap_final" not in text
    assert "itertools.product" not in text
    assert "build_held_out_pressure_scenario_set" not in text
    assert "parallel_ac_diagnostics" in text
    assert "_production_rank_root_master_taps" in text
