import hashlib
import json
from pathlib import Path

from experiments.run_case30_13tap_alternative_placement_funnel import (
    _cycle_projection_rank,
)
from pst_decomp.matpower_network import cycle_branch_indices
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT
    / "experiments"
    / "case30_pst4_13tap_compatibility_screen_preregistration.json"
)
RUNNER = (
    ROOT
    / "experiments"
    / "run_case30_pst4_13tap_compatibility_screen.py"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _registration() -> dict[str, object]:
    return json.loads(REGISTRATION.read_text(encoding="utf-8"))


def test_candidate_is_a_full_rank_four_pst_cycle_placement():
    registration = _registration()
    candidate = registration["candidate_placement"]
    branches = tuple(candidate["pst_branch_indices"])
    network = build_preregistered_physical_bundle().study.network
    rank, minimum_singular_value = _cycle_projection_rank(branches, network)
    assert branches == (0, 4, 5, 17)
    assert len(set(branches)) == 4
    assert set(branches) <= set(cycle_branch_indices(network))
    assert rank == candidate["cycle_projection_rank"] == 4
    assert abs(
        minimum_singular_value
        - candidate["cycle_projection_minimum_singular_value"]
    ) <= 1e-12


def test_factorized_13_position_domain_is_not_enumerated():
    registration = _registration()
    pst = registration["pst"]
    assert pst["count"] == 4
    assert pst["positions_per_pst"] == 13
    assert pst["tap_values"] == list(range(-6, 7))
    assert pst["step_degrees"] == 2.5
    assert pst["range_degrees"] == [-15.0, 15.0]
    assert pst["direct_tap_cost"] == 0.0
    assert pst["selector_binary_count"] == 52
    assert pst["cartesian_size_metadata_only"] == 28561
    assert not pst["cartesian_domain_may_be_expanded"]
    assert registration["original_ac_stage"]["maximum_calls"] == 26


def test_gate_targets_case14_failure_mode_before_heavy_m():
    registration = _registration()
    root = registration["root_order_stage"]
    decision = registration["decision_gate"]
    assert root["solver"] == "CLARABEL"
    assert root["path"] == "production_initial_master_cuts"
    assert root["anchor_interaction_order"] == 1
    assert root["expected_anchor_count"] == 53
    assert root["expected_cut_count"] == 53
    assert root["ranked_tap_count"] == 24
    assert not root["ranking_reads_ac_truth"]
    assert decision["minimum_physical_ranked_taps"] == 10
    assert decision["minimum_physical_multi_far_taps"] == 4
    assert decision["minimum_active_devices"] == 2
    assert decision["maximum_root_relative_gap"] == 0.25
    assert decision["minimum_conservative_improvement"] == 0.05


def test_zero_may_be_exactly_infeasible_but_not_unresolved():
    scope = _registration()["physical_scope"]
    assert not scope["zero_tap_feasibility_required"]
    assert scope["exact_zero_tap_infeasibility_allowed"]
    assert not scope[
        "timeout_missing_incumbent_or_worker_failure_counts_as_infeasible"
    ]
    assert not scope["line_parameters_changed"]
    assert not scope["generator_costs_changed"]
    assert not scope["network_topology_changed"]
    assert scope["pst_direct_cost"] == 0.0


def test_training_firewall_forbids_truth_transfer_to_formal_master():
    firewall = _registration()["information_firewall"]
    assert firewall["training_truth_may_select_case_and_placement"]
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


def test_runner_has_no_heavy_or_cartesian_entry_point():
    text = RUNNER.read_text(encoding="utf-8")
    assert "run_pglib_publication_benchmark" not in text
    assert "itertools.product" not in text
    assert "run_case14_13tap_final" not in text
    assert "_production_rank_root_master_taps" in text
    assert "solve_fixed_tap_acopf" in text
