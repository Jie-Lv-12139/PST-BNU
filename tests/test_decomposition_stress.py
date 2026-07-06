import unittest
from pathlib import Path

from pst_decomp.case54 import load_case54
from pst_decomp.decomposition_benchmark import run_finite_decomposition_benchmark
from pst_decomp.decomposition_stress import (
    render_decomposition_stress_report,
    run_decomposition_load_stress_sweep,
)
from pst_decomp.pst_siting import PSTSizeOption


DATA_DIR = Path("data/54_nodes")


class DecompositionLoadStressTests(unittest.TestCase):
    def test_decomposition_accepts_load_scale(self):
        case = load_case54(DATA_DIR)
        sites = ((51, 1), (52, 11))
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0, 1.0),)

        low = run_finite_decomposition_benchmark(
            case,
            sites,
            sizes,
            load_scale=0.03,
        )
        high = run_finite_decomposition_benchmark(
            case,
            sites,
            sizes,
            load_scale=0.07,
        )

        self.assertEqual(low.status, "optimal")
        self.assertEqual(high.status, "optimal")
        self.assertNotEqual(low.best_objective, high.best_objective)

    def test_stress_sweep_matches_exhaustive_each_scale(self):
        case = load_case54(DATA_DIR)
        sites = ((51, 1), (52, 11))
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0, 1.0),)

        report = run_decomposition_load_stress_sweep(
            case,
            sites=sites,
            sizes=sizes,
            load_scales=(0.03, 0.05),
        )

        self.assertEqual(report.status, "PASS")
        self.assertEqual(report.scale_count, 2)
        self.assertEqual(report.optimal_count, 2)
        self.assertTrue(all(row.optimality_gap <= 1e-9 for row in report.rows))
        self.assertTrue(
            all(row.iterations == row.candidate_count for row in report.rows)
        )

    def test_report_names_decomposition_stress_scope(self):
        case = load_case54(DATA_DIR)
        sites = ((51, 1),)
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0, 1.0),)
        report = run_decomposition_load_stress_sweep(
            case,
            sites=sites,
            sizes=sizes,
            load_scales=(0.03,),
        )
        text = render_decomposition_stress_report(report)

        self.assertIn("decomposition_load_stress", text)
        self.assertIn("not a solver-backed conic lower-bound proof", text)


if __name__ == "__main__":
    unittest.main()
