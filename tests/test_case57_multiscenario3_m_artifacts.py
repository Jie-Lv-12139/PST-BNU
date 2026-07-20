import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "experiments"
FIRST_STEM = (
    "pglib_case57_pst4_comparators_"
    "case57-multiscenario3-rho0p1-eps1pct-full-cert3600s-core4-v1"
)
FIRST_SHA256 = (
    "27a517bc4816f17edf9b96c506f52d3435a87bc2e8ad5b532f7c8c1a8bc9f37d"
)


def _load(stem):
    path = RESULTS / f"{stem}.json"
    return json.loads(path.read_text(encoding="utf-8")), path


def test_case57_multiscenario_first_m_run_is_honestly_partial():
    result, path = _load(FIRST_STEM)
    row, = result["rows"]

    assert hashlib.sha256(path.read_bytes()).hexdigest() == FIRST_SHA256
    assert result["status"] == "PARTIAL"
    assert result["case"] == "pglib_opf_case57_ieee"
    assert result["pst_on_cycle"]
    assert result["direct_tap_cost"] == 0.0
    assert row["method"] == "M"
    assert row["status"] == "PARTIAL"
    assert row["termination_reason"] == "wall_time_limit"
    assert row["tap_vector"] == []
    assert row["upper_bound"] is None
    assert row["objective"] is None
    assert row["lower_bound"] == 37506.44559778434
    assert row["strict_luo_status"] == "PASS"
    assert row["integrated_kocuk_luo_status"] == "PARTIAL"
    assert row["certificate_spatial_nodes"] == 0
    assert row["ac_balance_residual"] is None
    assert row["max_limit_violation"] is None


def test_case57_multiscenario_first_m_run_is_factorized_and_solver_backed():
    result, _ = _load(FIRST_STEM)
    row, = result["rows"]
    configuration = result["run_configuration"]

    assert configuration["scenario_count_active"] == 3
    assert configuration["scenario_load_multipliers_json"] == (
        "[0.98,1.0,1.02]"
    )
    assert configuration["nominal_probabilities_json"] == "[0.25,0.5,0.25]"
    assert configuration["total_variation_radius"] == 0.1
    assert configuration["luo_initial_tap_policy"] == "master_selected_only"
    assert configuration["oracle_ac_time_limit_seconds"] == 60.0
    assert configuration["obbt_solver_name"] == "GUROBI_NATIVE"
    assert configuration["scenario_parallel_workers"] == 3
    assert row["selector_encoding"] == "factorized_per_pst_one_hot"
    assert row["selector_binary_count"] == 12
    assert row["cartesian_tap_vector_count"] == 81
    assert not row["active_path_materialized_tap_vectors"]
    assert not row["active_path_uses_exhaustive_truth"]
    assert row["unique_tap_vectors_evaluated"] == 7
    assert row["full_oracle_and_reference_distinct_taps"] == 8
    assert row["full_oracle_and_reference_tap_fraction"] < 0.1
    assert row["branching_oracles"] == 6
    assert row["main_loop_spatial_nodes"] == 55
    assert row["strict_luo_status"] == "PASS"
    assert row["missing_dual_leaves"] == 0
    assert row["scenario_parallel_worker_failure_count"] == 0
    assert row["cuts_by_family"]["cglp"] == 198
    assert row["cuts_by_family"]["parametric_obbt"] == 3216
    assert row["cuts_by_family"]["leaf_parametric_dual_rows"] == 25967


def test_case57_multiscenario_first_m_run_does_not_support_closure_claims():
    result, _ = _load(FIRST_STEM)
    row, = result["rows"]

    assert row["upper_bound"] is None
    assert row["gap_percent"] is None
    assert row["certificate_spatial_nodes"] == 0
    assert row["cuts_by_family"]["certificate_cglp"] == 0
    assert row["cuts_by_family"]["leaf_parametric_time_limit"] == 3
