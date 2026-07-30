import hashlib
import json
from pathlib import Path

from experiments.run_case14_13tap_zero_infeasible_restoration_deterministic_m import (
    _load_inputs,
)
from pst_decomp.case14_congestion_protocol import ROOT, case14_cycle_branches


REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_restoration_deterministic_m_preregistration.json"
)
GO_TOKEN = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_restoration_m_go_token_v1.json"
)
RUNNER = (
    ROOT
    / "experiments"
    / "run_case14_13tap_zero_infeasible_restoration_deterministic_m.py"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def test_m_receives_boolean_go_and_factor_only():
    registration = _load(REGISTRATION)
    token = _load(GO_TOKEN)
    assert token["status"] == "GO_DETERMINISTIC_M_PREREGISTRATION"
    assert token["information_release"] == "BOOLEAN_GO_AND_HASHES_ONLY"
    assert registration["go_token"]["sha256"] == _sha256(GO_TOKEN)
    firewall = registration["information_firewall"]
    assert firewall["runner_must_not_parse_formal_gate_result"]
    forbidden = " ".join(firewall["forbidden_m_inputs"])
    assert "formal gate tap vectors" in forbidden
    assert "formal gate objectives or bounds" in forbidden
    assert "formal gate cuts or dual rows" in forbidden
    assert "training tap truth" in forbidden
    assert "28561 tap vectors" in forbidden


def test_four_cycle_psts_and_realistic_range_are_frozen():
    registration = _load(REGISTRATION)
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
    assert set(pst["branch_indices"]) <= set(case14_cycle_branches())


def test_solver_architecture_and_two_percent_target_are_unchanged():
    registration = _load(REGISTRATION)
    config = registration["m_configuration"]
    acceptance = registration["scientific_acceptance"]
    assert config["method"] == "M"
    assert config["relative_gap_tolerance"] == 0.02
    assert config["ordinary_obbt_solver"] == "GUROBI_NATIVE"
    assert config["kocuk_leaf_dual_cglp_solver"] == "CLARABEL"
    assert config["perspective_anchor_interaction_order"] == 1
    assert config["fractional_reanchor_interaction_order"] == 1
    assert config["partition_transfer_mode"] == "full"
    assert config["use_leaf_parametric_cuts"]
    assert config["initial_tap_policy"] == "zero_tap_then_master"
    assert acceptance["maximum_gap_percent"] == 2.0
    assert acceptance["maximum_combined_access_fraction"] == 0.5
    assert not acceptance["zero_tap_percentage_benefit_required"]


def test_m_reconstructs_the_registered_factor_only_scenario():
    registration, study, scenario_set, token = _load_inputs()
    assert study.tap_vector_count == 28561
    assert study.tap_cost((0, 0, 0, 0)) == 0.0
    assert scenario_set.fingerprint == registration["formal_scenario"][
        "scenario_set_fingerprint"
    ]
    assert scenario_set.scenarios[0].factor_sha256 == registration[
        "formal_scenario"
    ]["scenario_factor_sha256"]
    assert token["information_release"] == "BOOLEAN_GO_AND_HASHES_ONLY"


def test_all_source_hashes_and_runner_hash_match():
    registration = _load(REGISTRATION)
    frozen = {
        row["path"]: row["sha256"]
        for row in registration["source_freeze"]
    }
    assert frozen[str(RUNNER.relative_to(ROOT))] == _sha256(RUNNER)
    for relative, expected in frozen.items():
        assert _sha256(ROOT / relative) == expected


def test_runner_uses_m_only_and_no_cartesian_truth():
    text = RUNNER.read_text(encoding="utf-8")
    assert 'methods=("M",)' in text
    assert "require_branching_certificate=True" in text
    assert "perspective_anchor_interaction_order=1" in text
    assert "fractional_reanchor_interaction_order=1" in text
    assert "run_pglib_publication_benchmark" in text
    assert "itertools.product" not in text
    assert "formal_gate_path" not in text
    assert "run_case14_13tap_final" not in text
