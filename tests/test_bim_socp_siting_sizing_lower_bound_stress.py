import unittest
from pathlib import Path

from pst_decomp.bim_socp_siting_sizing_lower_bound_stress import (
    render_bim_socp_siting_sizing_lower_bound_stress_report,
    run_case54_bim_socp_siting_sizing_lower_bound_stress,
)


class BIMSOCPSitingSizingLowerBoundStressTests(unittest.TestCase):
    def test_lower_bound_relation_survives_load_stress(self):
        result = run_case54_bim_socp_siting_sizing_lower_bound_stress(
            Path("data/54_nodes"),
            site_limit=2,
            load_scales=(0.04, 0.05, 0.06),
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.scenario_count, 3)
        self.assertEqual(result.pass_count, result.scenario_count)
        self.assertGreaterEqual(result.min_candidate_gap, -1e-7)
        self.assertTrue(
            all(
                row.best_socp_master_objective
                <= row.best_ac_master_objective + 1e-7
                for row in result.rows
            )
        )
        self.assertLessEqual(result.max_power_balance_residual, 1e-8)
        self.assertLessEqual(result.max_soc_violation, 1e-8)

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_siting_sizing_lower_bound_stress(
            Path("data/54_nodes"),
            site_limit=2,
            load_scales=(0.05,),
        )
        text = render_bim_socp_siting_sizing_lower_bound_stress_report(result)

        self.assertIn("case54_bim_socp_siting_sizing_lower_bound_stress", text)
        self.assertIn("not a broad external-case siting/sizing MISOCP proof", text)


if __name__ == "__main__":
    unittest.main()
