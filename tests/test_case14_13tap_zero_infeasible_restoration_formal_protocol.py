import hashlib
import json
from pathlib import Path

from pst_decomp.case14_congestion_protocol import (
    ROOT,
    Case14PressureProfile,
    case14_cycle_branches,
)


SCENARIO = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_restoration_formal_scenario_v1.json"
)
REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_restoration_formal_gate_preregistration.json"
)
RUNNER = (
    ROOT
    / "experiments"
    / "run_case14_13tap_zero_infeasible_restoration_formal_gate.py"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def test_formal_factor_is_frozen_before_truth_or_master():
    scenario = _load(SCENARIO)
    assert scenario["status"] == "FROZEN_FACTOR_ONLY_BEFORE_FORMAL_AC"
    assert scenario["role"] == "INTEGRATION"
    firewall = scenario["information_firewall"]
    assert firewall["created_before_any_formal_original_ac"]
    assert firewall["created_before_any_formal_root"]
    assert firewall["created_before_any_formal_master"]
    assert not firewall["contains_tap_truth"]
    assert not firewall["contains_objective_bound_state_cut_or_dual_truth"]
    profile = Case14PressureProfile(
        name=scenario["scenario_name"],
        load_scale=scenario["load_scale"],
        bus_load_multipliers=tuple(scenario["bus_load_multipliers"]),
        source="protocol_hash_check",
    )
    assert profile.factor_sha256 == scenario["factor_sha256"]


def test_zero_infeasible_mode_is_feasibility_restoration_not_fake_benefit():
    registration = _load(REGISTRATION)
    correction = registration["scope_correction"]
    assert not correction["zero_tap_feasibility_required"]
    assert correction["exact_zero_infeasibility_is_admissible"]
    assert "no percentage objective improvement" in correction[
        "zero_infeasible_claim"
    ]
    assert correction["predecessor_no_go_not_reinterpreted"]
    gate = registration["decision_gate"]
    assert "exact INFEASIBLE" in gate["zero_infeasible_mode"]
    assert gate["minimum_far_over_zero_advantage"] == 0.05
    assert gate["all_nonphysical_original_ac_rows_must_be_exact_infeasible"]


def test_formal_gate_keeps_four_cycle_psts_and_factorized_domain():
    registration = _load(REGISTRATION)
    pst = registration["pst"]
    assert pst["count"] == 4
    assert pst["positions_per_pst"] == 13
    assert pst["step_degrees"] == 2.5
    assert pst["range_degrees"] == [-15.0, 15.0]
    assert pst["direct_tap_cost"] == 0.0
    assert pst["selector_binary_count"] == 52
    assert pst["cartesian_size_metadata_only"] == 28561
    assert not pst["cartesian_domain_may_be_expanded"]
    assert set(pst["branch_indices"]) <= set(case14_cycle_branches())


def test_gate_is_bounded_order_one_root_plus_original_ac_only():
    registration = _load(REGISTRATION)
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
    assert ac["maximum_calls"] == 25
    assert ac["relative_gap_tolerance"] == 0.02


def test_master_firewall_passes_factors_not_screen_truth():
    registration = _load(REGISTRATION)
    boundary = registration["m_authorization_boundary"]
    assert boundary["m_not_yet_called"]
    assert boundary["b2_not_yet_called"]
    assert boundary["finalizer_not_yet_called"]
    forbidden = " ".join(boundary["forbidden_master_inputs"])
    assert "formal gate tap vectors" in forbidden
    assert "formal gate objectives or bounds" in forbidden
    assert "formal gate cuts or dual rows" in forbidden
    assert "training tap truth" in forbidden


def test_all_source_hashes_and_runner_hash_match():
    registration = _load(REGISTRATION)
    frozen = {
        row["path"]: row["sha256"]
        for row in registration["source_freeze"]
    }
    assert frozen[str(SCENARIO.relative_to(ROOT))] == _sha256(SCENARIO)
    assert frozen[str(RUNNER.relative_to(ROOT))] == _sha256(RUNNER)
    for relative, expected in frozen.items():
        assert _sha256(ROOT / relative) == expected


def test_runner_does_not_call_m_b2_or_cartesian_product():
    text = RUNNER.read_text(encoding="utf-8")
    assert "run_pglib_publication_benchmark" not in text
    assert "run_case14_13tap_final" not in text
    assert "itertools.product" not in text
    assert "build_held_out_pressure_scenario_set" not in text
    assert "_production_rank_root_master_taps" in text
    assert "parallel_ac_diagnostics" in text
