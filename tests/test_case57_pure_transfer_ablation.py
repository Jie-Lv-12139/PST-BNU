import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AGGREGATE = (
    ROOT
    / "results"
    / "experiments"
    / "pglib_case57_pst4_pure_transfer_ablation_v1.json"
)


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_case57_matched_transfer_ablation_closes_declared_gate():
    result = _load(AGGREGATE)

    assert result["status"] == "PASS"
    assert result["publication_scale_status"] == (
        "PASS_CASE57_PST4_MATCHED_PURE_TRANSFER_ABLATION"
    )
    assert result["hybrid_status"] == "NOT_RUN_THEORY_PURITY"
    assert result["pst_on_cycle"]
    assert result["tap_cost"] == 0.0
    assert result["baseline_full_oracle_count"] == 3
    assert result["pareto_full_oracle_count"] == 2
    assert result["fractional_full_oracle_count"] == 3
    assert result["full_method_full_oracle_count"] == 2
    assert result["pareto_full_oracle_reduction_fraction"] >= 1.0 / 3.0
    assert result["full_method_full_oracle_reduction_fraction"] >= 1.0 / 3.0
    assert result["combined_distinct_tap_count_all_modes"] == 3
    assert result["combined_touch_reduction_status"] == (
        "NO_REDUCTION_ALL_MODES_TOUCH_3"
    )
    assert result["case57_credited_family"] == "NATIVE_CURRENT_CORE_PARETO"
    assert result["cross_network_family_complementarity_status"] == "PASS"
    assert "broad runtime or large-network superiority" in result[
        "forbidden_claims"
    ]


def test_case57_ablation_references_matched_solver_backed_rows():
    result = _load(AGGREGATE)
    references = result["artifact_references"]
    for name, reference in references.items():
        path = ROOT / reference["path"]
        assert path.is_file(), name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == reference["sha256"]

    rows = {row["mode"]: row for row in result["rows"]}
    assert all(row["algorithm_status"] == "PASS" for row in rows.values())
    assert all(row["strict_luo_status"] == "PASS" for row in rows.values())
    assert all(
        row["integrated_kocuk_luo_status"] == "PASS"
        for row in rows.values()
    )
    assert all(row["certificate_spatial_nodes"] >= 3 for row in rows.values())
    assert all(row["ac_balance_residual"] <= 1e-6 for row in rows.values())
    assert all(row["max_limit_violation"] <= 1e-6 for row in rows.values())
    assert rows["baseline"]["partition_baseline_cut_count"] == 0
    assert rows["baseline"]["partition_pareto_cut_count"] == 0
    assert rows["baseline"]["partition_fractional_cut_count"] == 0
    assert rows["pareto"]["partition_baseline_cut_count"] > 0
    assert rows["pareto"]["partition_pareto_cut_count"] > 0
    assert rows["pareto"]["partition_fractional_cut_count"] == 0
    assert rows["fractional"]["partition_baseline_cut_count"] > 0
    assert rows["fractional"]["partition_pareto_cut_count"] == 0
    assert rows["fractional"]["partition_fractional_cut_count"] > 0
    assert rows["full"]["partition_baseline_cut_count"] > 0
    assert rows["full"]["partition_pareto_cut_count"] > 0
    assert rows["full"]["partition_fractional_cut_count"] > 0


def test_case57_ablation_keeps_comparator_boundary_explicit():
    result = _load(AGGREGATE)

    assert result["independent_comparator_pass"]
    assert result["all_certificate_chains_pass"]
    assert result["cut_family_isolation_pass"]
    assert result["matched_configuration_pass"]
    assert "exact tap identity or uniqueness on case57" in result[
        "forbidden_claims"
    ]
