from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments"
    / "case30_13tap_robust_v4_provenance_replication_preregistration.json"
)


def _load():
    return json.loads(REGISTRATION.read_text(encoding="utf-8"))


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_robust_replication_freezes_realistic_physics_and_four_scenarios():
    record = _load()
    physical = record["physical_scope"]
    assert physical["case"] == "pglib_opf_case30_ieee"
    assert physical["pst_branch_indices"] == [0, 17]
    assert physical["tap_indices"] == list(range(-6, 7))
    assert physical["step_degrees"] == 2.5
    assert physical["angle_range_degrees"] == [-15.0, 15.0]
    assert physical["direct_tap_cost"] == 0.0
    assert physical["pst_on_cycle"] is True
    assert physical["scenario_count"] == 4
    assert physical["total_variation_l1_radius"] == 0.1
    assert physical["analytical_cartesian_count"] == 169


def test_robust_replication_retains_pure_v4_solver_architecture():
    algorithm = _load()["algorithm"]
    assert algorithm["architecture"] == "pure_factorized_kocuk_luo_v4"
    assert algorithm["ordinary_obbt_solver"] == "GUROBI_NATIVE"
    assert algorithm["kocuk_leaf_dual_cglp_solver"] == "CLARABEL"
    assert algorithm["partition_transfer_mode"] == "full"
    assert algorithm["perspective_anchor_interaction_order"] == 1
    assert algorithm["fractional_reanchor_interaction_order"] == 1
    assert algorithm["initial_tap_policy"] == "zero_tap_then_master"
    assert algorithm["no_new_selector_fallback_or_hybrid"] is True


def test_robust_replication_hard_gates_are_strict_and_nonenumerative():
    gates = _load()["hard_gates"]
    assert gates["M_relative_gap_at_most"] == 0.01
    assert gates["strict_luo_status"] == "PASS"
    assert gates["integrated_kocuk_luo_status"] == "PASS"
    assert gates["branching_certificate_status"] == "PASS"
    assert gates["minimum_branching_certificate_solved_nodes"] == 3
    assert gates["missing_dual_leaves"] == 0
    assert gates["minimum_far_tap_absolute_index"] == 4
    assert gates["maximum_combined_tap_access_fraction"] == 0.5
    assert gates["direct_tap_cost"] == 0.0


def test_robust_replication_sources_and_information_firewall_are_frozen():
    record = _load()
    for source in record["source_freeze"]:
        assert _sha256(ROOT / source["path"]) == source["sha256"]
    firewall = record["information_firewall"]
    assert firewall["historical_M_artifact_opened_by_runner"] is False
    assert firewall["historical_B2_artifact_opened_by_runner"] is False
    assert firewall["exhaustive_truth_opened"] is False
    assert firewall["screened_tap_injected"] is False
    assert firewall["cartesian_tap_vectors_materialized"] is False
    assert record["single_execution_rule"]["authorized_runs"] == 1
    assert record["single_execution_rule"]["no_retry"] is True
