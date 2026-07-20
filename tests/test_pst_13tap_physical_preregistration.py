import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = ROOT / "experiments" / "pst_13tap_physical_preregistration_v1.json"


def _payload():
    return json.loads(REGISTRATION.read_text(encoding="utf-8"))


def test_physical_domain_and_zero_cost_are_frozen():
    payload = _payload()
    pst = payload["pst"]
    assert pst["tap_indices"] == list(range(-6, 7))
    assert pst["step_degrees"] == 2.5
    assert pst["angle_range_degrees"] == [-15.0, 15.0]
    assert pst["direct_tap_cost"] == 0.0
    assert pst["stage"] == "first_stage_discrete"


def test_network_and_pressure_inputs_match_sealed_hashes():
    payload = _payload()
    checks = (
        (payload["network"]["path"], payload["network"]["sha256"]),
        (
            payload["pst"]["placement_reference"]["path"],
            payload["pst"]["placement_reference"]["sha256"],
        ),
        (
            payload["pressure"]["source_module"],
            payload["pressure"]["source_module_sha256"],
        ),
    )
    for relative, expected in checks:
        assert hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() == expected


def test_far_tap_benefit_and_strict_gates_are_blocking():
    payload = _payload()
    far = payload["far_tap_criterion"]
    gates = payload["acceptance_gates"]
    assert far["minimum_max_abs_index"] == 4
    assert far["minimum_absolute_angle_degrees"] == 10.0
    assert gates["selected_vs_zero_relative_benefit_minimum"] == 0.01
    assert gates["selected_vs_zero_absolute_benefit_strictly_exceeds_final_ub_lb_gap"]
    assert gates["strict_luo_status"] == "PASS"
    assert gates["integrated_kocuk_luo_status"] == "PASS"
    assert gates["branching_coverage_certificate_status"] == "PASS"
    assert gates["missing_dual_leaves"] == 0
    assert gates["leaf_parametric_failures"] == 0
    assert gates["failure_label"] == "PARTIAL"


def test_factorized_non_enumeration_and_firewall_are_frozen():
    payload = _payload()
    method = payload["main_method"]
    access = payload["access_accounting"]
    firewall = payload["firewall"]
    assert method["architecture"] == "pure_factorized_kocuk_luo"
    assert method["selector_binary_count"] == 26
    assert method["analytical_cartesian_count"] == 169
    assert not method["materialize_cartesian_product"]
    assert not method["read_exhaustive_truth"]
    assert method["branching_certificate_wall_fraction"] == 0.25
    assert access["warning_fraction"] == 0.3
    assert access["hard_near_enumeration_distinct_taps"] == 84
    assert firewall["main_method_may_read"][-1] == "boolean_prescreen_go_no_go"
    assert "prescreen_selected_or_best_tap" in firewall["main_method_must_not_read"]
    assert "main_method_tap" in firewall["comparator_must_not_read"]


def test_solver_ownership_keeps_clarabel_on_theory_path():
    payload = _payload()
    ownership = payload["solver_ownership"]
    assert ownership["clarabel"] == [
        "kocuk_spatial_nodes",
        "leaf_parametric_socp_duals",
        "cglp_luo",
    ]
    assert ownership["gurobi"] == [
        "ordinary_obbt",
        "independent_factorized_selector_comparator",
        "original_ac_recovery",
    ]
