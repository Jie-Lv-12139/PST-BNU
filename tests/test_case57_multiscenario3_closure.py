import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT
    / "results"
    / "experiments"
    / "pglib_case57_pst4_multiscenario3_requested_epsilon_closure_v1.json"
)


def _load():
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def test_case57_multiscenario_m_chain_closes_at_requested_epsilon():
    result = _load()
    m = result["m"]

    assert result["status"] == (
        "PASS_M_CLOSURE_AND_REQUESTED_EPSILON_COMPARATOR_INTERVAL__"
        "PARTIAL_STRICT_B2_AC_STATUS"
    )
    assert result["claim_scope"] == "ONE_DEGREE_TAP_THEORY_CLOSURE_ONLY"
    assert result["physical_publication_status"] == (
        "NOT_FAR_TAP_PHYSICAL_EVIDENCE"
    )
    assert result["checks"]["m_algorithm_closure_pass"]
    assert m["status"] == "PASS"
    assert any(m["tap_vector"])
    assert m["gap_percent"] <= 1.0
    assert m["strict_luo_status"] == "PASS"
    assert m["integrated_kocuk_luo_status"] == "PASS"
    assert m["certificate_spatial_nodes"] >= 9
    assert m["branching_oracles"] >= 3
    assert m["missing_dual_leaves"] == 0
    assert m["leaf_parametric_failures"] == []
    assert m["ac_balance_residual"] <= 1e-6
    assert m["max_limit_violation"] <= 1e-6
    assert m["full_oracle_and_reference_distinct_taps"] == 1


def test_case57_multiscenario_b2_is_useful_but_not_overclaimed():
    result = _load()
    b2 = result["b2"]
    comparison = result["comparison"]

    assert result["checks"]["b2_requested_epsilon_physical_interval_pass"]
    assert b2["status"] == "PARTIAL"
    assert b2["termination_reason"] == "optimal"
    assert any(b2["tap_vector"])
    assert b2["gap_percent"] <= 1.0
    assert b2["ac_balance_residual"] <= 1e-6
    assert b2["max_limit_violation"] <= 1e-6
    assert comparison["certified_intervals_overlap"]
    assert comparison["objective_difference_below_0p1_percent"]
    assert not comparison["tap_vectors_match"]
    assert not result["checks"]["strict_b2_row_pass"]
    assert not result["checks"]["b1_truth_available"]
    assert "strict B2 AC-recovery PASS" in result["forbidden_claims"]


def test_case57_multiscenario_closure_is_factorized_and_hash_backed():
    result = _load()

    assert result["pst_on_cycle"]
    assert result["tap_cost"] == 0.0
    assert result["checks"]["no_cartesian_materialization"]
    assert result["checks"]["no_exhaustive_truth_use"]
    assert "13 positions" in result["next_stage_boundary"]
    assert "2.5 degrees per step" in result["next_stage_boundary"]
    for name, reference in result["provenance"].items():
        path = ROOT / reference["path"]
        assert path.is_file(), name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == reference["sha256"]
