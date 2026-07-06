import unittest
from pathlib import Path

from pst_decomp.bim_socp_siting_sizing_stress import (
    render_bim_socp_siting_sizing_stress_report,
    run_case54_bim_socp_siting_sizing_stress,
)


class BIMSOCPSitingSizingStressTests(unittest.TestCase):
    def test_stress_sweep_aligns_solver_bridge_across_load_scales(self):
        result = run_case54_bim_socp_siting_sizing_stress(
            Path("data/54_nodes"),
            site_limit=2,
            load_scales=(0.04, 0.05, 0.06),
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.scenario_count, 3)
        self.assertEqual(result.pass_count, result.scenario_count)
        self.assertTrue(
            all(row.best_site == row.near_ac_best_site for row in result.rows)
        )
        self.assertTrue(
            all(
                row.best_size_name == row.near_ac_best_size_name
                for row in result.rows
            )
        )
        self.assertTrue(
            all(row.best_tap == row.near_ac_best_tap for row in result.rows)
        )
        self.assertLessEqual(result.max_power_balance_residual, 1e-8)
        self.assertLessEqual(result.max_soc_violation, 1e-8)

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_siting_sizing_stress(
            Path("data/54_nodes"),
            site_limit=2,
            load_scales=(0.05,),
        )
        text = render_bim_socp_siting_sizing_stress_report(result)

        self.assertIn("case54_bim_socp_siting_sizing_load_stress", text)
        self.assertIn("not a broad external-case MISOCP benchmark", text)


if __name__ == "__main__":
    unittest.main()
