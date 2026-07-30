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
    / "case30_pst3_13tap_bridge_screen_preregistration.json"
)
RUNNER = (
    ROOT
    / "experiments"
    / "run_case30_pst3_13tap_bridge_screen.py"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _registration() -> dict[str, object]:
    return json.loads(REGISTRATION.read_text(encoding="utf-8"))


def test_candidate_is_the_preselected_full_rank_three_pst_placement():
    registration = _registration()
    candidate = registration["candidate_placement"]
    branches = tuple(candidate["pst_branch_indices"])
    network = build_preregistered_physical_bundle().study.network
    rank, minimum_singular_value = _cycle_projection_rank(branches, network)
    assert branches == (0, 5, 17)
    assert len(set(branches)) == 3
    assert set(branches) <= set(cycle_branch_indices(network))
    assert rank == candidate["cycle_projection_rank"] == 3
    assert abs(
        minimum_singular_value
        - candidate["cycle_projection_minimum_singular_value"]
    ) <= 1e-12


def test_factorized_domain_is_three_pst_by_thirteen_positions():
    registration = _registration()
    pst = registration["pst"]
    assert pst["count"] == 3
    assert pst["positions_per_pst"] == 13
    assert pst["tap_values"] == list(range(-6, 7))
    assert pst["step_degrees"] == 2.5
    assert pst["range_degrees"] == [-15.0, 15.0]
    assert pst["direct_tap_cost"] == 0.0
    assert pst["selector_binary_count"] == 39
    assert pst["cartesian_size_metadata_only"] == 2197
    assert not pst["cartesian_domain_may_be_expanded"]
    assert registration["original_ac_stage"]["maximum_calls"] == 22


def test_gate_uses_the_unchanged_order_one_clarabel_root():
    registration = _registration()
    root = registration["root_order_stage"]
    decision = registration["decision_gate"]
    assert root["solver"] == "CLARABEL"
    assert root["path"] == "production_initial_master_cuts"
    assert root["anchor_interaction_order"] == 1
    assert root["expected_anchor_count"] == 40
    assert root["expected_cut_count"] == 40
    assert root["expected_selector_width"] == 39
    assert root["expected_selector_block_sizes"] == [13, 13, 13]
    assert root["ranked_tap_count"] == 20
    assert not root["ranking_reads_ac_truth"]
    assert decision["minimum_physical_ranked_taps"] == 6
    assert decision["minimum_physical_multi_far_taps"] == 2
    assert decision["minimum_active_devices"] == 2
    assert decision["maximum_root_relative_gap"] == 0.5


def test_zero_infeasibility_is_allowed_but_unresolved_is_not_relabelled():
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


def test_formal_scenario_was_reserved_before_the_training_screen():
    registration = _registration()
    reserved = registration["formal_scenario_reservation"]
    firewall = registration["information_firewall"]
    source = json.loads(
        (ROOT / reserved["source_path"]).read_text(encoding="utf-8")
    )
    selected = source[reserved["source_field"]]
    assert reserved["generated_before_this_screen"]
    assert selected["scenario_name"] == reserved["name"]
    assert selected["factor_sha256"] == reserved["factor_sha256"]
    assert (
        selected["scenario_set_fingerprint"]
        == reserved["scenario_set_fingerprint"]
    )
    assert not reserved["three_pst_truth_known_before_screen"]
    assert firewall["formal_scenario_generated_before_this_screen"]
    assert not firewall["training_truth_may_enter_formal_master"]
    assert not firewall["formal_ac_truth_opened"]
    assert not firewall["master_called"]
    assert not firewall["b2_called"]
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
