import unittest
from pathlib import Path

from pst_decomp.benchmarks import (
    BenchmarkResult,
    run_case54_benchmark_suite,
)
from pst_decomp.case54 import load_case54
from pst_decomp.pst_siting import PSTSizeOption


DATA_DIR = Path("data/54_nodes")


class Case54BenchmarkTests(unittest.TestCase):
    def test_suite_includes_baseline_ablation_and_scaling_rows(self):
        case = load_case54(DATA_DIR)
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0),)

        rows = run_case54_benchmark_suite(case, site_limits=(1, 2), sizes=sizes)
        scenarios = {row.scenario for row in rows}

        self.assertIn("no_pst_baseline", scenarios)
        self.assertIn("fixed_site_tap", scenarios)
        self.assertIn("site_ablation", scenarios)
        self.assertIn("siting_sizing", scenarios)
        self.assertIn("scale_sites_1", scenarios)
        self.assertIn("scale_sites_2", scenarios)
        self.assertTrue(all(isinstance(row, BenchmarkResult) for row in rows))

    def test_no_pst_baseline_has_one_candidate_and_no_site(self):
        case = load_case54(DATA_DIR)
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0),)

        rows = run_case54_benchmark_suite(case, site_limits=(1,), sizes=sizes)
        baseline = next(row for row in rows if row.scenario == "no_pst_baseline")

        self.assertEqual(baseline.candidate_count, 1)
        self.assertEqual(baseline.converged_count, 1)
        self.assertIsNone(baseline.best_site)
        self.assertEqual(baseline.best_tap, 0)

    def test_scale_candidate_counts_grow_with_site_limit(self):
        case = load_case54(DATA_DIR)
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0),)

        rows = run_case54_benchmark_suite(case, site_limits=(1, 3), sizes=sizes)
        scale_counts = [
            row.candidate_count
            for row in rows
            if row.scenario.startswith("scale_sites_")
        ]

        self.assertEqual(scale_counts, [1, 3])


if __name__ == "__main__":
    unittest.main()
