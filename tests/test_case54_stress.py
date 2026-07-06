import unittest
from pathlib import Path

from pst_decomp.case54 import load_case54
from pst_decomp.case54_stress import (
    render_case54_load_stress_report,
    run_case54_load_stress_sweep,
)


class Case54LoadStressTests(unittest.TestCase):
    def test_load_stress_sweep_optimizes_each_scale(self):
        case = load_case54(Path("data/54_nodes"))

        report = run_case54_load_stress_sweep(case, load_scales=(0.03, 0.05))

        self.assertEqual(report.status, "PASS")
        self.assertEqual(report.scale_count, 2)
        self.assertEqual(report.optimal_count, 2)
        self.assertTrue(all(row.best_tap is not None for row in report.rows))
        self.assertTrue(all(row.converged_count > 0 for row in report.rows))

    def test_load_stress_report_names_near_ac_scope(self):
        case = load_case54(Path("data/54_nodes"))
        report = run_case54_load_stress_sweep(case, load_scales=(0.03, 0.05))
        text = render_case54_load_stress_report(report)

        self.assertIn("near_ac_load_stress", text)
        self.assertIn("not an external-case benchmark", text)


if __name__ == "__main__":
    unittest.main()

