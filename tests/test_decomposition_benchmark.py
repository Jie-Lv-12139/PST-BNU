import unittest
from pathlib import Path

from pst_decomp.case54 import load_case54
from pst_decomp.decomposition_benchmark import (
    DecompositionBenchmarkResult,
    render_decomposition_report,
    run_finite_decomposition_benchmark,
)
from pst_decomp.pst_siting import PSTSizeOption, optimize_siting_sizing


DATA_DIR = Path("data/54_nodes")


class FiniteDecompositionBenchmarkTests(unittest.TestCase):
    def test_decomposition_matches_exhaustive_singleton_oracle(self):
        case = load_case54(DATA_DIR)
        sites = ((51, 1), (52, 11))
        sizes = (PSTSizeOption("small", (-1, 0, 1), 1.25, 0.0),)

        result = run_finite_decomposition_benchmark(case, sites, sizes)
        exhaustive = optimize_siting_sizing(case, sites, sizes)

        self.assertIsInstance(result, DecompositionBenchmarkResult)
        self.assertEqual(result.status, "optimal")
        self.assertEqual(result.best_site, exhaustive.best_site)
        self.assertEqual(result.best_size_name, exhaustive.best_size_name)
        self.assertEqual(result.best_tap, exhaustive.best_tap)
        self.assertAlmostEqual(result.best_objective, exhaustive.objective)
        self.assertAlmostEqual(result.exhaustive_objective, exhaustive.objective)
        self.assertLessEqual(result.optimality_gap, 1e-9)

    def test_trace_has_one_cut_per_candidate(self):
        case = load_case54(DATA_DIR)
        sites = ((51, 1), (52, 11))
        sizes = (PSTSizeOption("small", (-1, 0, 1), 1.25, 0.0),)

        result = run_finite_decomposition_benchmark(case, sites, sizes)

        self.assertEqual(result.candidate_count, 6)
        self.assertEqual(result.iterations, 6)
        self.assertEqual(len(result.trace), 6)
        self.assertTrue(
            all(row.cut_type in {"no_good", "incumbent"} for row in result.trace)
        )

    def test_report_keeps_finite_oracle_separate_from_luo_mehrotra_cuts(self):
        case = load_case54(DATA_DIR)
        sites = ((51, 1), (52, 11))
        sizes = (PSTSizeOption("small", (-1, 0, 1), 1.25, 0.0),)

        result = run_finite_decomposition_benchmark(case, sites, sizes)
        report = render_decomposition_report(result)

        self.assertIn("finite-domain numerical oracle", report)
        self.assertIn("luo_mehrotra_decomposition.md", report)
        self.assertIn("not a Luo-Mehrotra/Kocuk cut-generation proof", report)


if __name__ == "__main__":
    unittest.main()
