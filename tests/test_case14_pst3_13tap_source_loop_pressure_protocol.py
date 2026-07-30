import hashlib
import json

from experiments.run_case14_pst3_13tap_bridge_compatibility_gate import (
    build_bridge_study,
)
from experiments.run_case14_pst3_13tap_source_loop_pressure_screen import (
    _profiles,
)
from pst_decomp.pst_13tap_physical import ROOT


REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_source_loop_pressure_preregistration.json"
)
RUNNER = (
    ROOT
    / "experiments"
    / "run_case14_pst3_13tap_source_loop_pressure_screen.py"
)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _registration():
    return json.loads(REGISTRATION.read_text(encoding="utf-8"))


def test_source_loop_placement_is_full_rank_and_factorized():
    registration = _registration()
    physical = registration["physical_scope"]
    study = build_bridge_study(tuple(physical["pst_branch_indices"]))
    assert physical["pst_branch_indices"] == [1, 8, 12]
    assert physical["cycle_projection_rank"] == 3
    assert physical["cycle_projection_minimum_singular_value"] > 0.6
    assert study.tap_vector_count == 2197
    assert study.selector_layout.width == 39
    assert study.tap_cost((0, 0, 0)) == 0.0
    assert not registration["pst"]["cartesian_domain_may_be_expanded"]


def test_pressure_grid_is_fixed_and_physically_signed():
    registration = _registration()
    families = registration["pressure_families"]
    assert [row["family_id"] for row in families] == [
        "lower_import",
        "upper_return",
    ]
    assert families[0]["target_bus_ids"] == [9, 13, 14]
    assert families[0]["downstream_fixed_taps"] == [-6, -6]
    assert families[0]["profile_count"] == 30
    assert families[1]["target_bus_ids"] == [3, 4]
    assert families[1]["downstream_fixed_taps"] == [6, 6]
    assert families[1]["profile_count"] == 25
    study = build_bridge_study((1, 8, 12))
    profiles = _profiles(registration, study.network)
    assert len(profiles) == registration["dc_stage"]["profile_count"] == 55
    assert len({row["factor_sha256"] for row in profiles}) == 55


def test_dc_root_and_ac_budgets_are_noncartesian():
    registration = _registration()
    dc = registration["dc_stage"]
    root = registration["root_order_stage"]
    ac = registration["original_ac_stage"]
    assert dc["source_coordinate_values_per_profile"] == 13
    assert dc["maximum_dc_solve_count"] == 770
    assert dc["retained_candidate_limit"] == 3
    assert not dc["cartesian_tap_domain_may_be_expanded"]
    assert root["solver"] == "CLARABEL"
    assert root["expected_anchor_count"] == 40
    assert root["ranked_tap_count"] == 8
    assert root["maximum_root_count"] == 3
    assert root["maximum_root_anchor_solves"] == 120
    assert ac["solver"] == "GUROBI"
    assert ac["maximum_total_calls"] == 30


def test_zero_policy_and_value_or_restoration_gate_are_strict():
    registration = _registration()
    physical = registration["physical_scope"]
    decision = registration["decision_gate"]
    assert not physical["zero_tap_feasibility_required"]
    assert physical["exact_zero_tap_infeasibility_allowed"]
    assert decision["zero_feasible_certified_improvement"] == 0.05
    assert "exact INFEASIBLE" in decision["zero_infeasible_mode"]
    assert "lower bound" in decision["zero_feasible_mode"]
    assert decision["maximum_root_relative_gap"] == 0.4


def test_firewall_blocks_all_screen_truth_from_future_master():
    firewall = _registration()["information_firewall"]
    assert firewall["dc_truth_may_select_training_factors"]
    assert not firewall["root_or_ac_truth_may_enter_future_master"]
    assert not firewall["formal_scenario_generated"]
    assert not firewall["master_called"]
    assert not firewall["b2_called"]
    assert not firewall["cartesian_tap_domain_materialized"]
    forbidden = " ".join(firewall["forbidden_future_master_payload"])
    assert "root-ranked tap vectors" in forbidden
    assert "DC or AC objectives and bounds" in forbidden
    assert "training cuts or dual rows" in forbidden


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


def test_runner_has_no_master_b2_or_cartesian_entry_point():
    text = RUNNER.read_text(encoding="utf-8")
    assert "run_pglib_publication_benchmark" not in text
    assert "itertools.product" not in text
    assert "solve_dc_opf" in text
    assert "_root_record" in text
    assert "_parallel" in text
