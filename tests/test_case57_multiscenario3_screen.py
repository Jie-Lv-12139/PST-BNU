import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT
    / "results"
    / "experiments"
    / "pglib_case57_pst4_multiscenario3_two_candidate_ac_screen_v1.json"
)


def _load():
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def test_case57_multiscenario_screen_authorizes_only_new_compute():
    result = _load()

    assert result["status"] == "PASS_PHYSICAL_PRESCREEN"
    assert result["claim_scope"] == (
        "CASE57_MULTISCENARIO3_PHYSICAL_AUTHORIZATION_ONLY"
    )
    assert result["heavy_m_run_authorized"]
    assert result["case"] == "pglib_opf_case57_ieee"
    assert result["pst_on_cycle"]
    assert result["tap_cost"] == 0.0
    assert result["tap_domains"] == [[-1, 0, 1]] * 4
    assert result["scenario_load_multipliers"] == [0.98, 1.0, 1.02]
    assert result["nominal_probabilities"] == [0.25, 0.5, 0.25]
    assert result["total_variation_radius"] == 0.1


def test_case57_multiscenario_screen_has_a_positive_nonzero_ac_candidate():
    result = _load()
    candidates = {
        tuple(row["tap_vector"]): row for row in result["candidate_taps"]
    }
    zero = result["zero_tap"]
    direct = candidates[(-1, 0, 0, 0)]
    deterministic_m = candidates[(0, 1, 1, 1)]

    assert zero["physical_status"] == "PASS"
    assert zero["ac_balance_residual"] <= 1e-6
    assert zero["max_limit_violation"] <= 1e-6
    assert direct["physical_status"] == "PASS"
    assert direct["robust_objective_improvement"] > 0.0
    assert direct["all_scenarios_improve"]
    assert all(
        improvement > 0.0
        for improvement in direct["scenario_objective_improvements"]
    )
    assert direct["ac_balance_residual"] <= 1e-6
    assert direct["max_limit_violation"] <= 1e-6
    assert deterministic_m["physical_status"] == "INCOMPLETE"
    assert not deterministic_m["physical_pass"]
    assert not deterministic_m["all_scenarios_improve"]


def test_case57_multiscenario_screen_preserves_algorithm_firewall_and_hashes():
    result = _load()

    firewall = result["firewall"]
    assert "No screened tap, objective, bound, or AC point" in firewall
    assert "supplied to the M master or its oracles" in firewall
    assert result["forbidden_claims"] == [
        "global robust optimality over all 81 tap vectors",
        "case57 multiscenario Kocuk-Luo closure",
        "tap uniqueness",
    ]
    for name, reference in result["provenance"].items():
        path = ROOT / reference["path"]
        assert path.is_file(), name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == reference["sha256"]
