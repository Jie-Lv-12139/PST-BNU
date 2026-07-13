import hashlib
import json
import unittest
from pathlib import Path

from pglib_artifact_test_support import benchmark_result_from_record
from pst_decomp.pglib_publication_benchmark import render_pglib_publication_benchmark_report


RESULTS = Path("results/experiments")
PILOT_STEM = "pglib_case30_pst4_comparators_scale-pst4-pilot-300s"
PILOT_SHA256 = "e76c7be4e0a9328a7a71fa3ec0cee6a5f7ac6c1013075de2843d81a3a70c59d8"


def _load(stem):
    raw_path = RESULTS / f"{stem}.json"
    report_path = RESULTS / f"{stem}.md"
    return json.loads(raw_path.read_text()), report_path.read_text()


class PGLibScalingArtifactTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
