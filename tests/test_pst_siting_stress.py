import unittest
from pathlib import Path

from pst_decomp.case54 import load_case54
from pst_decomp.pst_siting import PSTSizeOption, optimize_siting_sizing
from pst_decomp.pst_siting_stress import (
    render_siting_sizing_stress_report,
    run_siting_sizing_stress_sweep,
)


DATA_DIR = Path("data/54_nodes")


class PSTSitingSizingStressTests(unittest.TestCase):
    def test_optimizer_accepts_load_scale_for_same_master_domain(self):
        case = load_case54(DATA_DIR)
        sites = ((51, 1),)
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0, 1.0),)

        low = optimize_siting_sizing(case, sites, sizes, load_scale=0.03)
        high = optimize_siting_sizing(case, sites, sizes, load_scale=0.07)

        self.assertEqual(low.status, "optimal")
        self.assertEqual(high.status, "optimal")
        self.assertNotEqual(low.objective, high.objective)

    def test_sweep_reruns_site_size_tap_optimizer_per_load_scale(self):
        case = load_case54(DATA_DIR)
        sites = ((51, 1), (52, 11))
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0, 1.0),)

        report = run_siting_sizing_stress_sweep(
            case,
            sites=sites,
            sizes=sizes,
            load_scales=(0.03, 0.05),
        )

        self.assertEqual(report.status, "PASS")
        self.assertEqual(report.scale_count, 2)
        self.assertEqual(report.optimal_count, 2)
        self.assertTrue(all(row.best_site is not None for row in report.rows))
        self.assertTrue(all(row.candidate_count == 2 for row in report.rows))

    def test_report_names_closed_loop_scope_and_limitation(self):
        case = load_case54(DATA_DIR)
        sites = ((51, 1),)
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0, 1.0),)
        report = run_siting_sizing_stress_sweep(
            case,
            sites=sites,
            sizes=sizes,
            load_scales=(0.03,),
        )
        text = render_siting_sizing_stress_report(report)

        self.assertIn("siting_sizing_load_stress", text)
        self.assertIn("not a proof of global AC optimality", text)


if __name__ == "__main__":
    unittest.main()
