import json
import unittest

from pst_decomp.pglib_case5_benchmark import (
    render_pglib_case5_benchmark_report,
    run_pglib_case5_benchmark,
)


class PGLibCase5BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = run_pglib_case5_benchmark(
            tap_values=(-2, 0, 2),
            parametric_obbt_variable_names=("cij_5", "sij_5"),
            max_spatial_nodes=7,
        )

    def test_required_comparator_rows_share_zero_cost_nonzero_truth(self):
        rows = {row.method: row for row in self.result.rows}

        self.assertEqual(tuple(rows), ("B0", "B1", "B3", "B4", "M"))
        self.assertEqual(self.result.status, "PASS")
        self.assertEqual(rows["B0"].tap_vector, (0,))
        for method in ("B1", "B3", "B4", "M"):
            self.assertEqual(rows[method].tap_vector, (-2,))
            self.assertEqual(rows[method].tap_cost, 0.0)
            self.assertEqual(rows[method].status, "PASS")
            self.assertLessEqual(rows[method].lower_bound, rows[method].upper_bound + 1e-8)
            self.assertAlmostEqual(
                rows[method].objective,
                rows["B1"].objective,
                delta=1e-4,
            )
        self.assertEqual(rows["B4"].strict_luo_status, "PASS")
        self.assertEqual(rows["M"].integrated_kocuk_luo_status, "PASS")

    def test_raw_record_and_report_do_not_overclaim_publication_readiness(self):
        record = json.loads(self.result.to_json())
        report = render_pglib_case5_benchmark_report(self.result)

        self.assertEqual(record["case"], "pglib_opf_case5_pjm")
        self.assertEqual(record["dataset_version"], "v23.07")
        self.assertEqual(record["pst_branch_index"], 5)
        self.assertTrue(record["pst_on_cycle"])
        self.assertEqual(len(record["rows"]), 5)
        self.assertIn("Trans readiness: PARTIAL", report)
        self.assertIn("B0", report)
        self.assertIn("B1", report)
        self.assertIn("B3", report)
        self.assertIn("B4", report)
        self.assertIn("M", report)
        self.assertIn("Unique taps", report)
        self.assertIn("Spatial nodes", report)
        self.assertIn("Leaves", report)


if __name__ == "__main__":
    unittest.main()
