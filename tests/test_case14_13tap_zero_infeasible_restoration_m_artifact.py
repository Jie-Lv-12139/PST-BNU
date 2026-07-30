import json
import math

from pst_decomp.case14_congestion_protocol import ROOT


ARTIFACT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_restoration_deterministic_m_v1.json"
)


def _artifact() -> dict[str, object]:
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def test_m_result_is_partial_only_because_global_gap_does_not_close():
    artifact = _artifact()
    assert artifact["status"] == "PARTIAL_CASE14_RESTORATION_M_NO_GO"
    assert not artifact["zero_tap_percentage_benefit_claimed"]
    failed = {
        name
        for name, passed in artifact["scientific_checks"].items()
        if not passed
    }
    assert failed == {"benchmark_method_status", "certified_gap"}


def test_far_tap_and_complete_kocuk_luo_ac_chain_pass():
    artifact = _artifact()
    row = artifact["benchmark"]["rows"][0]
    checks = artifact["scientific_checks"]
    assert row["tap_vector"] == [2, -6, 5, 1]
    assert max(abs(value) for value in row["tap_vector"]) >= 4
    assert row["strict_luo_status"] == "PASS"
    assert row["integrated_kocuk_luo_status"] == "PASS"
    assert row["branching_certificate_status"] == "PASS"
    assert checks["complete_cglp_created"]
    assert checks["complete_dual_frontier"]
    assert checks["selected_tap_original_ac"]
    assert checks["factorized_nonenumeration"]
    assert checks["persistent_master"]


def test_certified_interval_remains_far_above_two_percent():
    artifact = _artifact()
    row = artifact["benchmark"]["rows"][0]
    assert math.isclose(row["lower_bound"], 2375.6181045988556)
    assert math.isclose(row["upper_bound"], 3259.3033071546342)
    assert math.isclose(row["gap_percent"], 27.11270229487277)
    assert row["termination_reason"] == "wall_time_limit"
    assert row["master_iterations"] == 651
    assert row["scenario_oracle_calls"] == 652


def test_access_is_nonenumerative_but_point_exclusion_dominated():
    artifact = _artifact()
    row = artifact["benchmark"]["rows"][0]
    cuts = row["cuts_by_family"]
    assert row["full_oracle_and_reference_distinct_taps"] == 657
    assert math.isclose(
        row["full_oracle_and_reference_tap_fraction"],
        657 / 28561,
    )
    assert cuts["feasibility_no_good"] == 613
    assert cuts["cglp"] == 98
    assert cuts["parametric_obbt"] == 4240
    assert cuts["partition_fractional_reanchor_master"] == 53
    assert cuts["partition_pareto_master"] == 0
    assert row["dual_backed_leaves"] == 47
    assert row["certified_infeasible_leaves"] == 705
    assert row["missing_dual_leaves"] == 0
