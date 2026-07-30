import hashlib
import json

from experiments.run_case14_pst3_13tap_bridge_compatibility_gate import (
    build_bridge_study,
)
from experiments.run_case14_pst3_13tap_greedy_congestion_dc_screen import (
    _profiles,
)
from pst_decomp.pst_13tap_physical import ROOT


REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_greedy_congestion_dc_preregistration.json"
)
RUNNER = (
    ROOT
    / "experiments"
    / "run_case14_pst3_13tap_greedy_congestion_dc_screen.py"
)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _registration():
    return json.loads(REGISTRATION.read_text(encoding="utf-8"))


def test_profile_family_is_deterministic_bounded_and_unique():
    registration = _registration()
    study = build_bridge_study((4, 8, 12))
    profiles = _profiles(registration, study.network)
    design = registration["profile_design"]
    assert len(design["target_bus_sets"]) == 4
    assert len(design["load_scales"]) == 6
    assert len(design["redistribution_amplitudes"]) == 5
    assert len(profiles) == design["profile_count"] == 120
    assert len({row["factor_sha256"] for row in profiles}) == 120
    assert not design["seeded_or_random_profiles"]


def test_greedy_rule_requires_three_independent_zero_cost_psts():
    registration = _registration()
    physical = registration["physical_scope"]
    pst = registration["pst"]
    dc = registration["dc_stage"]
    assert physical["eligible_cycle_branch_count"] == 19
    assert physical["required_cycle_projection_rank"] == 3
    assert dc["greedy_pst_count"] == 3
    assert dc["minimum_cycle_projection_singular_value"] == 0.2
    assert dc["coordinate_descent_sweeps"] == 2
    assert pst["direct_tap_cost"] == 0.0
    assert pst["cartesian_size_metadata_only"] == 2197
    assert not pst["cartesian_domain_may_be_expanded"]


def test_dc_value_gate_targets_replaceable_expensive_generation():
    dc = _registration()["dc_stage"]
    assert dc["minimum_preliminary_all_cycle_relative_improvement"] == 0.03
    assert dc["minimum_preliminary_expensive_generation_mw"] == 5.0
    assert dc["minimum_preliminary_cheap_generation_headroom_mw"] == 5.0
    assert dc["minimum_preliminary_cheap_generation_gain_mw"] == 5.0
    assert dc["minimum_fixed_relative_improvement"] == 0.05
    assert dc["minimum_fixed_cheap_generation_gain_mw"] == 5.0
    assert dc["minimum_fixed_loading_ratio"] == 0.8
    assert dc["far_tap_minimum_index"] == 4
    assert dc["minimum_active_devices"] == 2
    assert dc["maximum_dc_solve_count"] == 16200


def test_known_failed_exact_placements_are_not_admissible():
    forbidden = {
        tuple(row)
        for row in _registration()["dc_stage"]["forbidden_exact_placements"]
    }
    assert forbidden == {(0, 2, 9), (0, 5, 9), (1, 8, 12)}


def test_screen_is_dc_only_and_master_firewalled():
    registration = _registration()
    firewall = registration["information_firewall"]
    assert firewall[
        "dc_truth_may_select_placement_and_factors_for_separate_ac_root_gate"
    ]
    assert not firewall["dc_truth_may_enter_future_master"]
    assert not firewall["strict_root_called"]
    assert not firewall["original_ac_called"]
    assert not firewall["formal_scenario_generated"]
    assert not firewall["master_called"]
    assert not firewall["b2_called"]
    assert not firewall["cartesian_tap_domain_materialized"]
    assert not registration["decision_gate"][
        "thresholds_may_be_relaxed_after_execution"
    ]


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


def test_runner_has_no_root_ac_master_or_cartesian_entry_point():
    text = RUNNER.read_text(encoding="utf-8")
    assert "_greedy_placement" in text
    assert "_coordinate_descent" in text
    assert "_root_record" not in text
    assert "solve_fixed_tap_acopf" not in text
    assert "run_pglib_publication_benchmark" not in text
    assert "itertools.product" not in text
