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
RECOVERY_STEM = (
    "pglib_case57_pst4_comparators_"
    "case57-multiscenario3-rho0p1-eps1pct-full-ac300-"
    "cert7200s-core4-recovery-v1"
)
RECOVERY_SHA256 = (
    "8008cd6dfa055d627f7f2dd63eded841ec47ebb9a6d65ac3f3dd2403378e98f9"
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


def test_case57_multiscenario_recovery_closes_the_m_algorithm_row():
    result, path = _load(RECOVERY_STEM)
    row, = result["rows"]

    assert hashlib.sha256(path.read_bytes()).hexdigest() == RECOVERY_SHA256
    assert result["status"] == "PARTIAL"
    assert row["method"] == "M"
    assert row["status"] == "PASS"
    assert row["termination_reason"] == "gap_tolerance"
    assert row["tap_vector"] == [0, 1, 1, -1]
    assert any(tap != 0 for tap in row["tap_vector"])
    assert row["tap_cost"] == 0.0
    assert row["lower_bound"] == 37460.15449813568
    assert row["upper_bound"] == 37682.229531377976
    assert row["gap_percent"] <= 1.0
    assert row["strict_luo_status"] == "PASS"
    assert row["integrated_kocuk_luo_status"] == "PASS"
    assert row["certificate_spatial_nodes"] == 9
    assert row["branching_oracles"] == 3
    assert row["missing_dual_leaves"] == 0
    assert row["leaf_parametric_failures"] == []
    assert row["ac_balance_residual"] <= 1e-6
    assert row["max_limit_violation"] <= 1e-6


def test_case57_multiscenario_recovery_remains_factorized_and_firewalled():
    result, _ = _load(RECOVERY_STEM)
    row, = result["rows"]
    configuration = result["run_configuration"]

    assert configuration["luo_initial_tap_policy"] == "master_selected_only"
    assert configuration["oracle_ac_time_limit_seconds"] == 300.0
    assert configuration["luo_max_wall_seconds"] == 7200.0
    assert configuration["luo_relative_gap_tolerance"] == 0.01
    assert configuration["scenario_parallel_workers"] == 3
    assert configuration["obbt_solver_name"] == "GUROBI_NATIVE"
    assert row["selector_encoding"] == "factorized_per_pst_one_hot"
    assert row["selector_binary_count"] == 12
    assert row["cartesian_tap_vector_count"] == 81
    assert not row["active_path_materialized_tap_vectors"]
    assert not row["active_path_uses_exhaustive_truth"]
    assert row["unique_tap_vectors_evaluated"] == 1
    assert row["full_oracle_and_reference_distinct_taps"] == 1
    assert row["full_oracle_and_reference_tap_fraction"] == 1.0 / 81.0
    assert row["scenario_parallel_worker_failure_count"] == 0
    assert row["cuts_by_family"]["certificate_cglp"] == 1
    assert row["cuts_by_family"]["cglp"] == 177
    assert row["cuts_by_family"]["parametric_obbt"] == 3216
    assert row["cuts_by_family"]["partition_fractional_reanchor_master"] == 175
    assert row["cuts_by_family"]["partition_reference_distinct_tap"] == 0


def test_case57_multiscenario_recovery_top_level_partial_is_only_missing_b1_row():
    result, _ = _load(RECOVERY_STEM)
    row, = result["rows"]

    assert result["truth_tap_vector"] is None
    assert result["truth_objective"] is None
    assert [item["method"] for item in result["rows"]] == ["M"]
    assert row["status"] == "PASS"
