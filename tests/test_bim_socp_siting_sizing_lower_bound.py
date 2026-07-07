import unittest
from pathlib import Path

from pst_decomp.bim_socp_siting_sizing_lower_bound import (
    render_bim_socp_siting_sizing_lower_bound_report,
    run_case54_bim_socp_siting_sizing_lower_bound,
)


class BIMSOCPSitingSizingLowerBoundTests(unittest.TestCase):
    def test_siting_sizing_socp_bounds_near_ac_candidate_domain(self):
        result = run_case54_bim_socp_siting_sizing_lower_bound(
            Path("data/54_nodes"),
            site_limit=2,
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.candidate_count, 16)
        self.assertEqual(result.pass_count, result.candidate_count)
        self.assertGreaterEqual(result.min_candidate_gap, -1e-7)
        self.assertLessEqual(
            result.best_socp_master_objective,
            result.best_ac_master_objective + 1e-7,
        )
        self.assertLessEqual(result.max_power_balance_residual, 1e-8)
        self.assertLessEqual(result.max_soc_violation, 1e-8)

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_siting_sizing_lower_bound(
            Path("data/54_nodes"),
            site_limit=2,
        )
        text = render_bim_socp_siting_sizing_lower_bound_report(result)

        self.assertIn("case54_bim_socp_siting_sizing_lower_bound", text)
        self.assertIn("not a full siting/sizing MISOCP proof", text)


if __name__ == "__main__":
    unittest.main()
