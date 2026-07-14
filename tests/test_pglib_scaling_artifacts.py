import hashlib
import json
import unittest
from pathlib import Path

from pglib_artifact_test_support import benchmark_result_from_record
from pst_decomp.pglib_publication_benchmark import render_pglib_publication_benchmark_report


RESULTS = Path("results/experiments")
PILOT_STEM = "pglib_case30_pst4_comparators_scale-pst4-pilot-300s"
PILOT_SHA256 = "e76c7be4e0a9328a7a71fa3ec0cee6a5f7ac6c1013075de2843d81a3a70c59d8"
PST6_PILOT_STEM = "pglib_case30_pst6_comparators_scale-pst6-pilot-300s"
PST6_PILOT_SHA256 = "906b4777a83f09c8852e0e797368ab4b374feff761186a987ccae94c4ade20ce"
TAP13_PILOT_STEM = "pglib_case30_pst4_comparators_scale-pst4-tap13-pilot-300s"
TAP13_PILOT_SHA256 = "2fe836bf29307ad7809a42c11e33d51977f1836cfda8e97a98606b046412fc45"
TAP13_FOLLOWUP_SHA256 = {
    "B3": "6a71dffbae8e6e6842f626ca573a9bba3b3cb92142a17661d0b446e2ee74b16e",
    "B5": "6b52dfe1132fbb4138a2c13c98046f308de42f908a2405c542d520637450ad60",
    "M": "db83244a1863da947f5049a0f617ec863386852e89dbf0f11c693cc2fb200c6f",
}
TAP13_PRE_FEASCUT_SHA256 = (
    "a076375596c0c62108ffab8791b15bbb2be93721600e6401713aaa5a2e6279be"
)
CASE57_PLACEMENT_STEM = (
    "pglib_case57_pst4_comparators_scale-pst4-tap13-placement60s"
)
CASE57_PLACEMENT_SHA256 = (
    "8e65a1ceea6d1ed8c3fc4a999d672ee6a0d08524a06eb3c63eae0cef39f7d660"
)
CASE57_B3_STEM = "pglib_case57_pst4_comparators_scale-pst4-tap13-b3-300s"
CASE57_B3_SHA256 = (
    "c079bf39958de9cf9f3e3adba3e0b7ad874cedb67be570f8feea7f99bad8330a"
)
CASE57_B5_M_STEMS = {
    "B5": "pglib_case57_pst4_comparators_scale-pst4-tap13-b5-rho25-300s",
    "M": "pglib_case57_pst4_comparators_scale-pst4-tap13-m-rho25-300s",
}
CASE57_B5_M_SHA256 = {
    "B5": "a3157f1d21b9d6863eaac0b20a3349b86ebabda4a13f52549a8b704bbe0c0796",
    "M": "6e24db10140a9cabd45f83da513015eee5c334ef625f2a8485905753d2559a90",
}
CASE57_STRICT_M_STEM = (
    "pglib_case57_pst4_comparators_"
    "scale-pst4-tap13-m-strict-inherit-local-budget25-rho25-300s"
)
CASE57_STRICT_M_SHA256 = (
    "0ff30acbb423247f088c565e1f5068a9a17f2b981bc78e46b1a13301d1c5d348"
)


def _load(stem):
    raw_path = RESULTS / f"{stem}.json"
    report_path = RESULTS / f"{stem}.md"
    return json.loads(raw_path.read_text()), report_path.read_text()


class PGLibScalingArtifactTests(unittest.TestCase):
    def test_case57_strict_m_enters_spatial_tree_and_returns_luo_cglp(self):
        raw, report = _load(CASE57_STRICT_M_STEM)
        row, = raw["rows"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(
            raw["run_configuration"]["placement_reference_sha256"],
            CASE57_PLACEMENT_SHA256,
        )
        self.assertEqual(row["method"], "M")
        self.assertEqual(row["status"], "PARTIAL")
        self.assertEqual(row["tap_vector"], [6, 6, -6, 6])
        self.assertTrue(any(tap != 0 for tap in row["tap_vector"]))
        self.assertEqual(row["tap_cost"], 0.0)
        self.assertEqual(row["branching_oracles"], 1)
        self.assertEqual(row["main_loop_spatial_nodes"], 6)
        self.assertEqual(row["leaves"], 2)
        self.assertEqual(row["cuts_by_family"]["main_loop_cglp"], 1)
        self.assertEqual(row["scenario_oracle_calls"], 2)
        self.assertEqual(row["root_only_oracles"], 1)
        self.assertEqual(row["strict_luo_status"], "PARTIAL")
        self.assertEqual(row["integrated_kocuk_luo_status"], "PARTIAL")
        self.assertEqual(row["termination_reason"], "wall_time_limit")
        self.assertLessEqual(row["ac_balance_residual"], 1e-6)
        self.assertEqual(row["max_limit_violation"], 0.0)
        self.assertEqual(
            hashlib.sha256(
                (RESULTS / f"{CASE57_STRICT_M_STEM}.json").read_bytes()
            ).hexdigest(),
            CASE57_STRICT_M_SHA256,
        )
        self.assertEqual(
            report,
            render_pglib_publication_benchmark_report(
                benchmark_result_from_record(raw)
            ),
        )

    def test_case57_b5_m_record_bound_gain_without_spatial_branching(self):
        rows = {}
        for method, stem in CASE57_B5_M_STEMS.items():
            with self.subTest(method=method):
                raw, report = _load(stem)
                row, = raw["rows"]
                rows[method] = row

                self.assertEqual(raw["status"], "PARTIAL")
                self.assertEqual(raw["case"], "pglib_opf_case57_ieee")
                self.assertEqual(
                    raw["run_configuration"]["placement_reference_sha256"],
                    CASE57_PLACEMENT_SHA256,
                )
                self.assertEqual(row["method"], method)
                self.assertEqual(row["tap_vector"], [6, 6, -6, 6])
                self.assertEqual(row["selector_binary_count"], 52)
                self.assertEqual(row["cartesian_tap_vector_count"], 28_561)
                self.assertFalse(row["active_path_materialized_tap_vectors"])
                self.assertEqual(row["lower_bound"], 36_394.42865112216)
                self.assertEqual(row["upper_bound"], 37_809.84772860147)
                self.assertAlmostEqual(row["gap_percent"], 3.743519645038422)
                self.assertEqual(row["root_only_oracles"], 1)
                self.assertEqual(row["branching_oracles"], 0)
                self.assertEqual(row["cuts_by_family"]["cycle"], 45)
                self.assertEqual(row["termination_reason"], "wall_time_limit")
                self.assertLessEqual(row["ac_balance_residual"], 1e-6)
                self.assertEqual(row["max_limit_violation"], 0.0)
                self.assertEqual(
                    hashlib.sha256((RESULTS / f"{stem}.json").read_bytes()).hexdigest(),
                    CASE57_B5_M_SHA256[method],
                )
                self.assertEqual(
                    report,
                    render_pglib_publication_benchmark_report(
                        benchmark_result_from_record(raw)
                    ),
                )

        self.assertEqual(rows["B5"]["main_loop_spatial_nodes"], 1)
        self.assertEqual(rows["M"]["main_loop_spatial_nodes"], 1)
        self.assertEqual(rows["B5"]["branching_oracles"], rows["M"]["branching_oracles"])

    def test_case57_b3_is_nonzero_physical_but_has_no_bound_closure(self):
        raw, report = _load(CASE57_B3_STEM)
        row, = raw["rows"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(
            raw["run_configuration"]["placement_reference_sha256"],
            CASE57_PLACEMENT_SHA256,
        )
        self.assertEqual(row["method"], "B3")
        self.assertEqual(row["status"], "PARTIAL")
        self.assertEqual(row["tap_vector"], [-1, 0, 0, 0])
        self.assertTrue(any(tap != 0 for tap in row["tap_vector"]))
        self.assertEqual(row["selector_binary_count"], 52)
        self.assertEqual(row["cartesian_tap_vector_count"], 28_561)
        self.assertFalse(row["active_path_materialized_tap_vectors"])
        self.assertEqual(row["master_iterations"], 5)
        self.assertEqual(row["cuts_by_family"]["main_loop_cglp"], 5)
        self.assertEqual(row["lower_bound"], 0.0)
        self.assertEqual(row["gap_percent"], 100.0)
        self.assertLessEqual(row["ac_balance_residual"], 1e-6)
        self.assertEqual(row["max_limit_violation"], 0.0)
        self.assertEqual(row["termination_reason"], "wall_time_limit")
        self.assertEqual(
            hashlib.sha256(
                (RESULTS / f"{CASE57_B3_STEM}.json").read_bytes()
            ).hexdigest(),
            CASE57_B3_SHA256,
        )
        self.assertEqual(
            report,
            render_pglib_publication_benchmark_report(
                benchmark_result_from_record(raw)
            ),
        )

    def test_case57_thirteen_tap_placement_gate_is_immutable_partial_input(self):
        raw, report = _load(CASE57_PLACEMENT_STEM)
        row, = raw["rows"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(raw["case"], "pglib_opf_case57_ieee")
        self.assertEqual(
            raw["source_sha256"],
            "aa3b48f7cbaade2afd69cb3790ef72be981db8494dcef9277bee460f754bdb22",
        )
        self.assertEqual(raw["pst_branch_indices"], [7, 6, 10, 8])
        self.assertTrue(raw["pst_on_cycle"])
        self.assertEqual(raw["direct_tap_cost"], 0.0)
        self.assertTrue(all(len(domain) == 13 for domain in raw["tap_domains"]))
        self.assertIn("baseline_status=TIME_LIMIT_WITH_SOLUTION", raw[
            "placement_information_scope"
        ])
        self.assertEqual(row["method"], "B0")
        self.assertEqual(row["status"], "PASS")
        self.assertEqual(row["tap_vector"], [0, 0, 0, 0])
        self.assertLessEqual(row["ac_balance_residual"], 1e-6)
        self.assertEqual(row["max_limit_violation"], 0.0)
        self.assertEqual(
            hashlib.sha256(
                (RESULTS / f"{CASE57_PLACEMENT_STEM}.json").read_bytes()
            ).hexdigest(),
            CASE57_PLACEMENT_SHA256,
        )
        self.assertEqual(
            report,
            render_pglib_publication_benchmark_report(
                benchmark_result_from_record(raw)
            ),
        )

    def test_case30_four_pst_thirteen_tap_pilot_is_strict_partial_json(self):
        raw, report = _load(TAP13_PILOT_STEM)
        rows = {row["method"]: row for row in raw["rows"]}

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(raw["pst_count"], 4)
        self.assertEqual(raw["pst_branch_indices"], [0, 17, 26, 4])
        self.assertTrue(raw["pst_on_cycle"])
        self.assertEqual(raw["direct_tap_cost"], 0.0)
        self.assertEqual(len(raw["tap_domains"][0]), 13)
        self.assertEqual(
            hashlib.sha256(
                (RESULTS / f"{TAP13_PILOT_STEM}.json").read_bytes()
            ).hexdigest(),
            TAP13_PILOT_SHA256,
        )

        b0 = rows["B0"]
        b2 = rows["B2"]
        self.assertEqual(b0["tap_vector"], [0, 0, 0, 0])
        self.assertEqual(b0["status"], "PASS")
        self.assertEqual(b2["status"], "PARTIAL")
        self.assertEqual(b2["tap_vector"], [-2, -6, -4, 2])
        self.assertEqual(b2["selector_binary_count"], 52)
        self.assertEqual(b2["cartesian_tap_vector_count"], 28_561)
        self.assertEqual(b2["perspective_local_copy_count"], 208)
        self.assertEqual(b2["perspective_anchor_count"], 53)
        self.assertEqual(b2["cuts_by_family"]["parametric_obbt"], 247)
        self.assertEqual(
            b2["cuts_by_family"]["perspective_obbt_solver_failure"],
            1,
        )
        self.assertEqual(
            b2["cuts_by_family"]["perspective_obbt_time_limit"],
            1,
        )
        self.assertEqual(b2["lower_bound"], 6662.08816625038)
        self.assertIsNone(b2["upper_bound"])
        self.assertIsNone(b2["gap_percent"])
        self.assertIsNone(b2["ac_balance_residual"])
        self.assertIn("| B2 | PARTIAL | (-2, -6, -4, 2) | NA |", report)
        self.assertIn("pOBBT limited", report)
        self.assertEqual(
            report,
            render_pglib_publication_benchmark_report(
                benchmark_result_from_record(raw)
            ),
        )

    def test_thirteen_tap_feasibility_cut_followup_is_honestly_partial(self):
        stems = {
            "B3": "pglib_case30_pst4_comparators_scale-pst4-tap13-b3-feascut-300s",
            "B5": "pglib_case30_pst4_comparators_scale-pst4-tap13-b5-feascut-rho25-300s",
            "M": "pglib_case30_pst4_comparators_scale-pst4-tap13-m-feascut-rho25-300s",
        }
        rows = {}
        for method, stem in stems.items():
            with self.subTest(method=method):
                raw, report = _load(stem)
                row, = raw["rows"]
                rows[method] = row

                self.assertEqual(raw["status"], "PARTIAL")
                self.assertEqual(raw["pst_branch_indices"], [0, 17, 26, 4])
                self.assertEqual(
                    hashlib.sha256(
                        (RESULTS / f"{stem}.json").read_bytes()
                    ).hexdigest(),
                    TAP13_FOLLOWUP_SHA256[method],
                )
                self.assertEqual(
                    raw["run_configuration"]["placement_reference_sha256"],
                    TAP13_PILOT_SHA256,
                )
                self.assertEqual(row["selector_binary_count"], 52)
                self.assertEqual(row["cartesian_tap_vector_count"], 28_561)
                self.assertFalse(row["active_path_materialized_tap_vectors"])
                self.assertEqual(row["termination_reason"], "wall_time_limit")
                self.assertGreaterEqual(row["wall_seconds"], 299.0)
                self.assertLessEqual(row["wall_seconds"], 302.0)
                self.assertEqual(
                    report,
                    render_pglib_publication_benchmark_report(
                        benchmark_result_from_record(raw)
                    ),
                )

        b3 = rows["B3"]
        self.assertEqual(b3["tap_vector"], [0, -1, 0, 0])
        self.assertEqual(b3["upper_bound"], 8207.185354092158)
        self.assertEqual(b3["lower_bound"], 0.0)
        self.assertEqual(b3["master_iterations"], 5)
        self.assertEqual(b3["cuts_by_family"]["main_loop_cglp"], 5)
        self.assertNotIn("feasibility_no_good", b3["cuts_by_family"])
        self.assertLessEqual(b3["ac_balance_residual"], 1e-6)

        for method in ("B5", "M"):
            row = rows[method]
            self.assertEqual(row["tap_vector"], [])
            self.assertIsNone(row["upper_bound"])
            self.assertIsNone(row["gap_percent"])
            self.assertEqual(row["cuts_by_family"]["feasibility_no_good"], 2)
            self.assertEqual(row["cuts_by_family"]["perspective_obbt_time_limit"], 1)
            self.assertEqual(row["strict_luo_status"], "PARTIAL")
            self.assertEqual(row["integrated_kocuk_luo_status"], "PARTIAL")

        self.assertEqual(rows["B5"]["scenario_oracle_calls"], 2)
        self.assertEqual(rows["M"]["scenario_oracle_calls"], 3)
        self.assertEqual(rows["B5"]["branching_oracles"], 0)
        self.assertEqual(rows["M"]["branching_oracles"], 0)
        self.assertEqual(rows["B5"]["lower_bound"], 4173.9636545056765)
        self.assertEqual(rows["M"]["lower_bound"], 4173.9636545056765)

    def test_pre_feasibility_cut_b5_diagnostic_is_preserved(self):
        stem = (
            "pglib_case30_pst4_comparators_"
            "scale-pst4-tap13-b5-pre-feascut-300s"
        )
        raw, report = _load(stem)
        row, = raw["rows"]

        self.assertEqual(row["status"], "PARTIAL")
        self.assertEqual(row["master_iterations"], 0)
        self.assertEqual(row["scenario_oracle_calls"], 1)
        self.assertEqual(row["termination_reason"], "oracle_incomplete")
        self.assertEqual(
            hashlib.sha256((RESULTS / f"{stem}.json").read_bytes()).hexdigest(),
            TAP13_PRE_FEASCUT_SHA256,
        )
        self.assertNotIn("feasibility_no_good", row["cuts_by_family"])
        self.assertIsNone(row["upper_bound"])
        self.assertEqual(
            report,
            render_pglib_publication_benchmark_report(
                benchmark_result_from_record(raw)
            ),
        )

    def test_case30_four_pst_pilot_is_factorized_nonzero_partial_evidence(self):
        raw, report = _load(PILOT_STEM)
        rows = {row["method"]: row for row in raw["rows"]}

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(raw["pst_count"], 4)
        self.assertEqual(raw["pst_branch_indices"], [0, 17, 26, 4])
        self.assertEqual(
            raw["pst_endpoints"],
            [[1, 2], [12, 15], [10, 21], [2, 5]],
        )
        self.assertTrue(raw["pst_on_cycle"])
        self.assertEqual(raw["direct_tap_cost"], 0.0)
        self.assertIsNone(raw["truth_tap_vector"])
        self.assertIsNone(raw["truth_objective"])
        self.assertIsNone(raw.get("truth_tap_audit"))
        self.assertEqual(tuple(rows), ("B0", "B2"))
        self.assertEqual(
            hashlib.sha256((RESULTS / f"{PILOT_STEM}.json").read_bytes()).hexdigest(),
            PILOT_SHA256,
        )

        b0 = rows["B0"]
        b2 = rows["B2"]
        self.assertEqual(b0["tap_vector"], [0, 0, 0, 0])
        self.assertEqual(b0["status"], "PASS")
        self.assertFalse(b0["active_path_uses_exhaustive_truth"])
        self.assertLessEqual(b0["ac_balance_residual"], 1e-6)
        self.assertEqual(b2["status"], "PARTIAL")
        self.assertEqual(b2["tap_vector"], [0, 0, 1, 1])
        self.assertTrue(any(tap != 0 for tap in b2["tap_vector"]))
        self.assertEqual(b2["selector_encoding"], "factorized_per_pst_one_hot")
        self.assertEqual(b2["selector_binary_count"], 12)
        self.assertEqual(b2["cartesian_tap_vector_count"], 81)
        self.assertFalse(b2["active_path_uses_exhaustive_truth"])
        self.assertFalse(b2["active_path_materialized_tap_vectors"])
        self.assertEqual(b2["perspective_local_copy_count"], 48)
        self.assertEqual(b2["perspective_anchor_count"], 13)
        self.assertEqual(b2["cuts_by_family"]["parametric_obbt"], 208)
        self.assertEqual(b2["lower_bound"], 6662.157817942285)
        self.assertEqual(b2["upper_bound"], 8185.821276104507)
        self.assertEqual(b2["gap_percent"], 18.613446430964682)
        self.assertLess(b2["upper_bound"], b0["upper_bound"])
        self.assertLessEqual(b2["ac_balance_residual"], 1e-6)
        self.assertLessEqual(b2["max_limit_violation"], 1e-6)
        self.assertIn("Status: PARTIAL", report)
        self.assertIn("| B2 | PARTIAL | (0, 0, 1, 1) |", report)
        self.assertIn("Trans readiness: PARTIAL", report)
        self.assertEqual(
            report,
            render_pglib_publication_benchmark_report(
                benchmark_result_from_record(raw)
            ),
        )

    def test_case30_four_pst_b5_m_ablation_records_negative_branching_value(self):
        stems = {
            "B5": "pglib_case30_pst4_comparators_scale-pst4-b5-300s",
            "M": "pglib_case30_pst4_comparators_scale-pst4-m-300s",
        }
        rows = {}
        for method, stem in stems.items():
            with self.subTest(method=method):
                raw, report = _load(stem)
                row, = raw["rows"]
                rows[method] = row
                configuration = raw["run_configuration"]

                self.assertEqual(raw["status"], "PARTIAL")
                self.assertEqual(raw["pst_count"], 4)
                self.assertEqual(raw["pst_branch_indices"], [0, 17, 26, 4])
                self.assertTrue(raw["pst_on_cycle"])
                self.assertEqual(raw["direct_tap_cost"], 0.0)
                self.assertIsNone(raw["truth_tap_vector"])
                self.assertIsNone(raw["truth_objective"])
                self.assertIsNone(raw.get("truth_tap_audit"))
                self.assertEqual(configuration["luo_max_wall_seconds"], 300.0)
                self.assertEqual(configuration["oracle_ac_time_limit_seconds"], 60.0)
                self.assertEqual(
                    configuration["placement_reference_sha256"],
                    PILOT_SHA256,
                )
                self.assertEqual(
                    json.loads(
                        configuration[
                            "effective_main_loop_max_spatial_nodes_by_method"
                        ]
                    ),
                    {method: 1 if method == "B5" else 7},
                )
                self.assertEqual(row["method"], method)
                self.assertEqual(row["status"], "PARTIAL")
                self.assertEqual(row["termination_reason"], "wall_time_limit")
                self.assertEqual(row["tap_vector"], [-1, -1, -1, -1])
                self.assertEqual(row["tap_cost"], 0.0)
                self.assertFalse(row["active_path_uses_exhaustive_truth"])
                self.assertEqual(row["strict_luo_status"], "PASS")
                self.assertEqual(row["integrated_kocuk_luo_status"], "PASS")
                self.assertGreaterEqual(row["wall_seconds"], 299.0)
                self.assertLessEqual(row["wall_seconds"], 302.0)
                self.assertEqual(row["selector_binary_count"], 12)
                self.assertEqual(row["cartesian_tap_vector_count"], 81)
                self.assertFalse(row["active_path_materialized_tap_vectors"])
                self.assertEqual(row["perspective_local_copy_count"], 48)
                self.assertEqual(row["perspective_anchor_count"], 13)
                self.assertEqual(row["cuts_by_family"]["parametric_obbt"], 208)
                self.assertLessEqual(row["ac_balance_residual"], 1e-6)
                self.assertLessEqual(row["max_limit_violation"], 1e-6)
                self.assertIn("Status: PARTIAL", report)
                self.assertIn(f"| {method} | PARTIAL | (-1, -1, -1, -1) |", report)
                self.assertEqual(
                    report,
                    render_pglib_publication_benchmark_report(
                        benchmark_result_from_record(raw)
                    ),
                )

        b5 = rows["B5"]
        full = rows["M"]
        self.assertEqual(b5["master_iterations"], 2)
        self.assertEqual(b5["root_only_oracles"], 2)
        self.assertEqual(b5["branching_oracles"], 0)
        self.assertEqual(b5["spatial_nodes"], 2)
        self.assertEqual(full["master_iterations"], 1)
        self.assertEqual(full["root_only_oracles"], 0)
        self.assertEqual(full["branching_oracles"], 1)
        self.assertEqual(full["spatial_nodes"], 3)
        self.assertEqual(b5["lower_bound"], 5644.676129719071)
        self.assertEqual(full["lower_bound"], 5625.416540377076)
        self.assertEqual(b5["upper_bound"], 8433.759602875281)
        self.assertEqual(full["upper_bound"], 8433.759602875281)
        self.assertEqual(b5["gap_percent"], 33.07046447239665)
        self.assertEqual(full["gap_percent"], 33.298827506783226)
        self.assertGreater(full["gap_percent"], b5["gap_percent"])

    def test_case30_four_pst_accounted_b2_includes_pobbt_preprocessing(self):
        stem = "pglib_case30_pst4_comparators_scale-pst4-b2-accounted-300s"
        raw, report = _load(stem)
        row, = raw["rows"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(
            raw["run_configuration"]["placement_reference_sha256"],
            PILOT_SHA256,
        )
        self.assertEqual(raw["run_configuration"]["direct_time_limit_seconds"], 300.0)
        self.assertEqual(row["method"], "B2")
        self.assertEqual(row["status"], "PARTIAL")
        self.assertEqual(row["tap_vector"], [0, 0, 1, 1])
        self.assertEqual(row["lower_bound"], 6662.157817942285)
        self.assertEqual(row["upper_bound"], 8185.821276104507)
        self.assertEqual(row["gap_percent"], 18.613446430964682)
        self.assertEqual(row["cuts_by_family"]["parametric_obbt"], 208)
        self.assertNotIn("perspective_obbt_solver_failure", row["cuts_by_family"])
        self.assertGreater(row["wall_seconds"], 400.0)
        self.assertLess(row["wall_seconds"], 420.0)
        self.assertEqual(
            report,
            render_pglib_publication_benchmark_report(
                benchmark_result_from_record(raw)
            ),
        )

    def test_case30_six_pst_pilot_records_partial_pobbt_failure(self):
        raw, report = _load(PST6_PILOT_STEM)
        rows = {row["method"]: row for row in raw["rows"]}

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(raw["pst_count"], 6)
        self.assertEqual(raw["pst_branch_indices"], [0, 17, 26, 4, 3, 1])
        self.assertEqual(
            raw["pst_endpoints"],
            [[1, 2], [12, 15], [10, 21], [2, 5], [3, 4], [1, 3]],
        )
        self.assertTrue(raw["pst_on_cycle"])
        self.assertEqual(raw["direct_tap_cost"], 0.0)
        self.assertIsNone(raw["truth_tap_vector"])
        self.assertIsNone(raw["truth_objective"])
        self.assertIsNone(raw.get("truth_tap_audit"))
        self.assertEqual(tuple(rows), ("B0", "B2"))
        self.assertEqual(
            hashlib.sha256(
                (RESULTS / f"{PST6_PILOT_STEM}.json").read_bytes()
            ).hexdigest(),
            PST6_PILOT_SHA256,
        )

        b2 = rows["B2"]
        self.assertEqual(b2["status"], "PARTIAL")
        self.assertEqual(b2["tap_vector"], [-1, -1, -1, 1, 1, 0])
        self.assertEqual(b2["selector_binary_count"], 18)
        self.assertEqual(b2["cartesian_tap_vector_count"], 729)
        self.assertEqual(b2["perspective_local_copy_count"], 72)
        self.assertEqual(b2["perspective_anchor_count"], 19)
        self.assertEqual(b2["cuts_by_family"]["parametric_obbt"], 455)
        self.assertEqual(
            b2["cuts_by_family"]["perspective_obbt_solver_failure"],
            1,
        )
        self.assertEqual(
            b2["cuts_by_family"]["parametric_obbt"]
            + b2["cuts_by_family"]["perspective_obbt_solver_failure"],
            456,
        )
        self.assertEqual(b2["lower_bound"], 6662.139846331974)
        self.assertEqual(b2["upper_bound"], 8579.329185464228)
        self.assertEqual(b2["gap_percent"], 22.346611229005024)
        self.assertFalse(b2["active_path_uses_exhaustive_truth"])
        self.assertFalse(b2["active_path_materialized_tap_vectors"])
        self.assertLessEqual(b2["ac_balance_residual"], 1e-6)
        self.assertEqual(
            report,
            render_pglib_publication_benchmark_report(
                benchmark_result_from_record(raw)
            ),
        )

    def test_case30_six_pst_accounted_b2_includes_pobbt_preprocessing(self):
        stem = "pglib_case30_pst6_comparators_scale-pst6-b2-accounted-300s"
        raw, report = _load(stem)
        row, = raw["rows"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertIsNone(raw["truth_tap_vector"])
        self.assertIsNone(raw["truth_objective"])
        self.assertIsNone(raw.get("truth_tap_audit"))
        self.assertEqual(
            raw["run_configuration"]["placement_reference_sha256"],
            PST6_PILOT_SHA256,
        )
        self.assertEqual(
            raw["run_configuration"]["direct_time_limit_seconds"],
            300.0,
        )
        self.assertEqual(row["method"], "B2")
        self.assertEqual(row["status"], "PARTIAL")
        self.assertFalse(row["active_path_uses_exhaustive_truth"])
        self.assertFalse(row["active_path_materialized_tap_vectors"])
        self.assertEqual(row["tap_vector"], [-1, -1, -1, 1, 1, 0])
        self.assertEqual(row["lower_bound"], 6662.139846331974)
        self.assertEqual(row["upper_bound"], 8579.329185464228)
        self.assertEqual(row["gap_percent"], 22.346611229005024)
        self.assertEqual(row["cuts_by_family"]["parametric_obbt"], 455)
        self.assertEqual(
            row["cuts_by_family"]["perspective_obbt_solver_failure"],
            1,
        )
        self.assertGreater(row["wall_seconds"], 500.0)
        self.assertLess(row["wall_seconds"], 600.0)
        self.assertEqual(
            report,
            render_pglib_publication_benchmark_report(
                benchmark_result_from_record(raw)
            ),
        )

    def test_case30_six_pst_b5_m_are_preprocessing_limited(self):
        stems = {
            "B5": "pglib_case30_pst6_comparators_scale-pst6-b5-300s",
            "M": "pglib_case30_pst6_comparators_scale-pst6-m-300s",
        }
        rows = {}
        for method, stem in stems.items():
            with self.subTest(method=method):
                raw, report = _load(stem)
                row, = raw["rows"]
                rows[method] = row

                self.assertEqual(raw["status"], "PARTIAL")
                self.assertEqual(raw["pst_count"], 6)
                self.assertIsNone(raw["truth_tap_vector"])
                self.assertIsNone(raw["truth_objective"])
                self.assertIsNone(raw.get("truth_tap_audit"))
                self.assertEqual(
                    raw["run_configuration"]["placement_reference_sha256"],
                    PST6_PILOT_SHA256,
                )
                self.assertEqual(
                    raw["run_configuration"]["luo_max_wall_seconds"],
                    300.0,
                )
                self.assertEqual(
                    raw["run_configuration"]["oracle_ac_time_limit_seconds"],
                    60.0,
                )
                self.assertEqual(
                    json.loads(
                        raw["run_configuration"][
                            "effective_main_loop_max_spatial_nodes_by_method"
                        ]
                    ),
                    {method: 1 if method == "B5" else 7},
                )
                self.assertEqual(row["status"], "PARTIAL")
                self.assertEqual(row["termination_reason"], "wall_time_limit")
                self.assertEqual(row["tap_vector"], [-1, -1, -1, -1, -1, 1])
                self.assertEqual(row["selector_binary_count"], 18)
                self.assertEqual(row["cartesian_tap_vector_count"], 729)
                self.assertEqual(row["perspective_local_copy_count"], 72)
                self.assertEqual(row["perspective_anchor_count"], 19)
                self.assertFalse(row["active_path_uses_exhaustive_truth"])
                self.assertFalse(row["active_path_materialized_tap_vectors"])
                self.assertEqual(row["cuts_by_family"]["parametric_obbt"], 455)
                self.assertEqual(
                    row["cuts_by_family"]["perspective_obbt_solver_failure"],
                    1,
                )
                self.assertEqual(row["master_iterations"], 1)
                self.assertEqual(row["cuts_by_family"]["main_loop_cglp"], 1)
                self.assertEqual(row["root_only_oracles"], 1)
                self.assertEqual(row["branching_oracles"], 0)
                self.assertEqual(row["spatial_nodes"], 1)
                self.assertEqual(row["lower_bound"], 5139.527254955661)
                self.assertEqual(row["upper_bound"], 8433.759602875298)
                self.assertEqual(row["gap_percent"], 39.06006932894487)
                self.assertEqual(row["strict_luo_status"], "PASS")
                self.assertEqual(row["integrated_kocuk_luo_status"], "PARTIAL")
                self.assertGreaterEqual(row["wall_seconds"], 299.0)
                self.assertLessEqual(row["wall_seconds"], 302.0)
                self.assertLessEqual(row["ac_balance_residual"], 1e-6)
                self.assertEqual(
                    report,
                    render_pglib_publication_benchmark_report(
                        benchmark_result_from_record(raw)
                    ),
                )

        self.assertEqual(rows["B5"]["lower_bound"], rows["M"]["lower_bound"])
        self.assertEqual(rows["B5"]["upper_bound"], rows["M"]["upper_bound"])
        self.assertEqual(rows["B5"]["gap_percent"], rows["M"]["gap_percent"])


if __name__ == "__main__":
    unittest.main()
