import hashlib
import json
import unittest
from pathlib import Path

from pglib_artifact_test_support import benchmark_result_from_record
from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
)


RESULTS = Path("results/experiments")
STRICT_M_STEM = (
    "pglib_case57_pst4_comparators_"
    "scale-pst4-tap13-m-strict-inherit-local-budget25-rho25-300s"
)
FAIR_STEMS = {
    "B4": (
        "pglib_case57_pst4_comparators_"
        "scale-pst4-tap13-b4-strict-budget25-300s"
    ),
    "B5": (
        "pglib_case57_pst4_comparators_"
        "scale-pst4-tap13-b5-strict-budget25-rho25-300s"
    ),
}
FAIR_SHA256 = {
    "B4": "6bc9c8d5a08e6b9399d313978db36072ad00fd2a5c0405d11b972e0bc44af2d0",
    "B5": "4eae2dcdc103161695fba23b9f5d1ec9043629e15c4ed09672fb22b49aa0dd8e",
}
B5_RHO15_STEM = (
    "pglib_case57_pst4_comparators_"
    "scale-pst4-tap13-b5-strict-budget15-rho15-300s"
)
B5_RHO15_SHA256 = (
    "54709ec8e383fedf6f62195b82a20ce4d590833122e095a4e3ff820b23944207"
)
B2_OVERSHOOT_STEM = (
    "pglib_case57_pst4_comparators_"
    "scale-pst4-tap13-b2-pobbt75-solve225-ac225-accounted422s"
)
B2_OVERSHOOT_SHA256 = (
    "4c9610f13620347b349e41f385c216efaa290613a41c18f5e140eaac95bcf949"
)
B2_BUDGET_STEM = (
    "pglib_case57_pst4_comparators_"
    "scale-pst4-tap13-b2-pobbt75-misocp165-ac60-budget300s"
)
B2_BUDGET_SHA256 = (
    "122546a9ed1b7c87c94fd08de148c13b0c99ee480928a7e5e1244d93814e0b64"
)
EPSILON_M_STEM = (
    "pglib_case57_pst4_comparators_"
    "case57-pst4-tap3-eps1pct-complete-cert1200s-core4"
)
EPSILON_M_SHA256 = (
    "87a68a69c131f1bb550f90531b6c7302967f5be97971e86f7b939db02b80d2e2"
)
EPSILON_DIRECT_STEM = (
    "pglib_case57_pst4_direct_discrete_acopf_comparator_"
    "b3start_gap0p5_v1"
)
EPSILON_DIRECT_SHA256 = (
    "b243d3a547fbd369f40db771de4b8f6a0538bfde95b5bb5081c3b0f923b8bc1e"
)


def _load(stem):
    raw_path = RESULTS / f"{stem}.json"
    report_path = RESULTS / f"{stem}.md"
    return json.loads(raw_path.read_text()), report_path.read_text()


def _assert_rendered_report(test, stem, raw, report, expected_sha256):
    test.assertEqual(
        hashlib.sha256((RESULTS / f"{stem}.json").read_bytes()).hexdigest(),
        expected_sha256,
    )
    test.assertEqual(
        report,
        render_pglib_publication_benchmark_report(
            benchmark_result_from_record(raw)
        ),
    )


class PGLibCase57ComparatorArtifactTests(unittest.TestCase):
    def test_three_level_m_closes_at_declared_epsilon_without_tap_enumeration(self):
        raw, report = _load(EPSILON_M_STEM)
        row, = raw["rows"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(raw["case"], "pglib_opf_case57_ieee")
        self.assertEqual(raw["pst_branch_indices"], [7, 6, 10, 8])
        self.assertTrue(raw["pst_on_cycle"])
        self.assertEqual(raw["direct_tap_cost"], 0.0)
        self.assertEqual(
            raw["run_configuration"]["luo_relative_gap_tolerance"],
            0.01,
        )
        self.assertEqual(
            raw["run_configuration"]["obbt_solver_name"],
            "GUROBI_NATIVE",
        )
        self.assertEqual(row["method"], "M")
        self.assertEqual(row["status"], "PASS")
        self.assertEqual(row["tap_vector"], [0, 1, 1, 1])
        self.assertTrue(any(tap != 0 for tap in row["tap_vector"]))
        self.assertEqual(row["tap_cost"], 0.0)
        self.assertEqual(row["termination_reason"], "gap_tolerance")
        self.assertLessEqual(row["gap_percent"], 1.0)
        self.assertEqual(row["strict_luo_status"], "PASS")
        self.assertEqual(row["integrated_kocuk_luo_status"], "PASS")
        self.assertEqual(row["certificate_spatial_nodes"], 3)
        self.assertGreaterEqual(row["branching_oracles"], 1)
        self.assertEqual(row["missing_dual_leaves"], 0)
        self.assertEqual(row["leaf_parametric_failures"], [])
        self.assertLessEqual(row["ac_balance_residual"], 1e-6)
        self.assertEqual(row["max_limit_violation"], 0.0)
        self.assertEqual(row["selector_binary_count"], 12)
        self.assertEqual(row["cartesian_tap_vector_count"], 81)
        self.assertFalse(row["active_path_materialized_tap_vectors"])
        self.assertEqual(row["unique_tap_vectors_evaluated"], 2)
        self.assertEqual(row["full_oracle_and_reference_distinct_taps"], 3)
        self.assertAlmostEqual(
            row["full_oracle_and_reference_tap_fraction"],
            3 / 81,
        )
        _assert_rendered_report(
            self,
            EPSILON_M_STEM,
            raw,
            report,
            EPSILON_M_SHA256,
        )

    def test_three_level_direct_comparator_is_independent_and_consistent_at_epsilon(self):
        m_raw, _ = _load(EPSILON_M_STEM)
        m_row, = m_raw["rows"]
        direct_path = RESULTS / f"{EPSILON_DIRECT_STEM}.json"
        direct = json.loads(direct_path.read_text())
        result = direct["direct_comparator_result"]

        self.assertEqual(
            hashlib.sha256(direct_path.read_bytes()).hexdigest(),
            EPSILON_DIRECT_SHA256,
        )
        self.assertEqual(
            direct["claim_status"],
            "PASS_GLOBAL_DISCRETE_AC_COMPARATOR",
        )
        self.assertTrue(all(direct["checks"].values()))
        self.assertEqual(direct["network"]["name"], "pglib_opf_case57_ieee")
        self.assertTrue(direct["network"]["pst_branches_on_cycles"])
        self.assertEqual(result["tap_vector"], [-1, 0, 0, 0])
        self.assertNotEqual(result["tap_vector"], m_row["tap_vector"])
        self.assertLessEqual(result["relative_gap"], 0.005)
        self.assertFalse(result["cartesian_vectors_materialized"])
        self.assertEqual(result["binary_variable_count"], 12)
        self.assertLessEqual(result["max_power_balance_residual_mva"], 1e-6)
        self.assertEqual(result["max_limit_violation"], 0.0)
        self.assertLessEqual(
            max(m_row["lower_bound"], result["lower_bound"]),
            min(m_row["upper_bound"], result["objective"]),
        )
        self.assertLess(
            abs(m_row["objective"] - result["objective"])
            / abs(result["objective"]),
            0.001,
        )

    def test_fair_300s_ablation_is_negative_spatial_benefit(self):
        rows = {}
        for method, stem in FAIR_STEMS.items():
            with self.subTest(method=method):
                raw, report = _load(stem)
                row, = raw["rows"]
                rows[method] = row

                self.assertEqual(raw["status"], "PARTIAL")
                self.assertEqual(raw["case"], "pglib_opf_case57_ieee")
                self.assertEqual(raw["direct_tap_cost"], 0.0)
                self.assertEqual(
                    raw["run_configuration"]["luo_max_wall_seconds"],
                    300.0,
                )
                self.assertEqual(
                    raw["run_configuration"]["max_spatial_nodes_requested"],
                    31,
                )
                self.assertEqual(
                    raw["run_configuration"]["oracle_ac_time_limit_seconds"],
                    60.0,
                )
                self.assertEqual(row["method"], method)
                self.assertEqual(row["tap_cost"], 0.0)
                self.assertEqual(row["selector_binary_count"], 52)
                self.assertEqual(row["cartesian_tap_vector_count"], 28_561)
                self.assertFalse(row["active_path_materialized_tap_vectors"])
                self.assertEqual(row["status"], "PARTIAL")
                self.assertEqual(row["termination_reason"], "wall_time_limit")
                self.assertEqual(row["strict_luo_status"], "PASS")
                self.assertEqual(row["integrated_kocuk_luo_status"], "PASS")
                self.assertLessEqual(row["ac_balance_residual"], 1e-6)
                self.assertEqual(row["max_limit_violation"], 0.0)
                _assert_rendered_report(
                    self,
                    stem,
                    raw,
                    report,
                    FAIR_SHA256[method],
                )

        b4 = rows["B4"]
        b5 = rows["B5"]
        strict_m, _ = _load(STRICT_M_STEM)
        m, = strict_m["rows"]

        self.assertEqual(b4["tap_vector"], [0, 0, 0, 0])
        self.assertEqual(b4["lower_bound"], 0.0)
        self.assertEqual(b4["branching_oracles"], 1)
        self.assertEqual(b4["main_loop_spatial_nodes"], 7)
        self.assertEqual(b4["cuts_by_family"]["parametric_obbt"], 0)
        self.assertEqual(b5["tap_vector"], [5, 6, -6, 6])
        self.assertEqual(b5["branching_oracles"], 0)
        self.assertEqual(b5["root_only_oracles"], 2)
        self.assertGreater(b5["cuts_by_family"]["parametric_obbt"], 0)
        self.assertGreater(b5["lower_bound"], m["lower_bound"])
        self.assertLess(b5["upper_bound"], m["upper_bound"])
        self.assertLess(b5["gap_percent"], m["gap_percent"])

    def test_rho15_stops_budget_tuning_without_throughput_gain(self):
        raw, report = _load(B5_RHO15_STEM)
        row, = raw["rows"]
        rho25_raw, _ = _load(FAIR_STEMS["B5"])
        rho25, = rho25_raw["rows"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(
            raw["run_configuration"]["perspective_obbt_wall_fraction"],
            0.15,
        )
        self.assertEqual(row["method"], "B5")
        self.assertEqual(row["tap_vector"], [5, 6, -6, 6])
        self.assertEqual(row["master_iterations"], 2)
        self.assertEqual(row["unique_tap_vectors_evaluated"], 2)
        self.assertEqual(row["lower_bound"], rho25["lower_bound"])
        self.assertEqual(row["upper_bound"], rho25["upper_bound"])
        self.assertEqual(row["gap_percent"], rho25["gap_percent"])
        self.assertLess(
            row["cuts_by_family"]["parametric_obbt"],
            rho25["cuts_by_family"]["parametric_obbt"],
        )
        self.assertEqual(row["strict_luo_status"], "PASS")
        self.assertEqual(row["integrated_kocuk_luo_status"], "PASS")
        self.assertLessEqual(row["ac_balance_residual"], 1e-6)
        self.assertEqual(row["max_limit_violation"], 0.0)
        _assert_rendered_report(
            self,
            B5_RHO15_STEM,
            raw,
            report,
            B5_RHO15_SHA256,
        )

    def test_b2_has_explicit_total_budget_and_beats_decomposition_rows(self):
        raw, report = _load(B2_BUDGET_STEM)
        row, = raw["rows"]
        b5_raw, _ = _load(FAIR_STEMS["B5"])
        b5, = b5_raw["rows"]
        m_raw, _ = _load(STRICT_M_STEM)
        m, = m_raw["rows"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(raw["direct_tap_cost"], 0.0)
        self.assertEqual(
            raw["run_configuration"]["direct_pobbt_time_limit_seconds"],
            75.0,
        )
        self.assertEqual(
            raw["run_configuration"]["direct_time_limit_seconds"],
            165.0,
        )
        self.assertEqual(
            raw["run_configuration"]["direct_ac_time_limit_seconds"],
            60.0,
        )
        self.assertEqual(
            raw["run_configuration"]["fixed_budget_eligibility"],
            "ELIGIBLE_CONTROLLED_BUDGET",
        )
        self.assertEqual(row["method"], "B2")
        self.assertEqual(row["status"], "PARTIAL")
        self.assertEqual(row["tap_vector"], [6, 6, -3, -6])
        self.assertTrue(any(tap != 0 for tap in row["tap_vector"]))
        self.assertEqual(row["tap_cost"], 0.0)
        self.assertEqual(row["selector_binary_count"], 52)
        self.assertEqual(row["cartesian_tap_vector_count"], 28_561)
        self.assertFalse(row["active_path_materialized_tap_vectors"])
        self.assertEqual(row["termination_reason"], "optimal")
        self.assertLess(row["wall_seconds"], 300.0)
        self.assertLess(row["gap_percent"], b5["gap_percent"])
        self.assertLess(row["gap_percent"], m["gap_percent"])
        self.assertGreater(row["lower_bound"], b5["lower_bound"])
        self.assertGreater(row["lower_bound"], m["lower_bound"])
        self.assertLess(row["upper_bound"], b5["upper_bound"])
        self.assertLess(row["upper_bound"], m["upper_bound"])
        self.assertLessEqual(row["ac_balance_residual"], 1e-6)
        self.assertEqual(row["max_limit_violation"], 0.0)
        _assert_rendered_report(
            self,
            B2_BUDGET_STEM,
            raw,
            report,
            B2_BUDGET_SHA256,
        )

    def test_b2_overshoot_pilot_is_retained_but_not_a_300s_row(self):
        raw, report = _load(B2_OVERSHOOT_STEM)
        row, = raw["rows"]

        self.assertEqual(row["method"], "B2")
        self.assertGreater(row["wall_seconds"], 400.0)
        self.assertNotIn(
            "direct_ac_time_limit_seconds",
            raw["run_configuration"],
        )
        self.assertEqual(
            raw["run_configuration"]["fixed_budget_eligibility"],
            "INELIGIBLE_OVERSHOOT_DIAGNOSTIC",
        )
        _assert_rendered_report(
            self,
            B2_OVERSHOOT_STEM,
            raw,
            report,
            B2_OVERSHOOT_SHA256,
        )
