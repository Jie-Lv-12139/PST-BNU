import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "experiments"
AGGREGATE = RESULTS / "pglib_case14_pst4_pure_transfer_ablation.json"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_case14_pure_transfer_ablation_closes_declared_scale_gate():
    result = _load(AGGREGATE)

    assert result["status"] == "PASS"
    assert result["publication_scale_status"] == (
        "PASS_CASE14_PST4_PURE_TRANSFER_GATE"
    )
    assert result["hybrid_status"] == "NOT_RUN_THEORY_PURITY"
    assert result["truth_best_tap_vector"] == [-1, -1, 1, 1]
    assert result["tap_cost"] == 0.0
    assert result["baseline_minimum_oracle_calls_to_close"] == 25
    assert result["formal_full_oracle_calls"] == 19
    assert result["oracle_reduction_lower_bound_fraction"] >= 0.24
    assert result["baseline_oracle_reduction_status"] == "PASS"
    assert result["pareto_positive_unvisited_count"] > 0
    assert result["pareto_standalone_lift_status"] == "PASS"
    assert result["fractional_positive_unvisited_count"] == 57
    assert result["fractional_unvisited_lift_status"] == "PASS"
    assert result["pareto_conditional_marginal_status"] == (
        "NO_MEASURABLE_LIFT_OVER_FRACTIONAL"
    )
    assert result["bounded_order_hierarchy_status"] == "PASS"


def test_case14_pure_transfer_ablation_references_immutable_valid_rows():
    aggregate = _load(AGGREGATE)
    references = aggregate["artifact_references"]
    for name, reference in references.items():
        path = ROOT / reference["path"]
        assert path.is_file(), name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == reference["sha256"]

    for mode in ("baseline", "pareto", "fractional"):
        row = _load(ROOT / references[mode]["path"])
        assert row["status"] == "PASS"
        assert row["mode_cut_isolation_status"] == "PASS"
        assert row["strict_luo_status"] == "PASS"
        assert row["integrated_kocuk_luo_status"] == "PASS"
        assert row["perspective_anchor_count"] == 67
        assert row["parametric_obbt_cut_count"] == 1072
        assert row["perspective_obbt_solver_failure_count"] == 0
        assert row["perspective_obbt_time_limit_count"] == 0
        assert not row["active_path_materialized_tap_vectors"]
        assert not row["active_path_uses_exhaustive_truth"]

    full = _load(ROOT / references["full"]["path"])
    assert full["status"] == "PASS"
    assert full["branching_certificate_status"] == "PASS"
    assert full["branching_certificate_solved_nodes"] >= 3
    assert full["selected_tap_ac_status"] == "PASS"
    assert full["selected_tap_ac_balance_residual"] <= 1e-6
    assert full["selected_tap_ac_limit_violation"] <= 1e-6
    assert full["full_oracle_and_reference_tap_fraction"] <= 0.30
