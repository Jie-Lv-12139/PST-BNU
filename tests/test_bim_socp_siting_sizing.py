import unittest
from pathlib import Path

from pst_decomp.bim_socp_siting_sizing import (
    render_bim_socp_siting_sizing_report,
    run_case54_bim_socp_siting_sizing,
)


class BIMSOCPSitingSizingTests(unittest.TestCase):
    def test_case54_bridge_aligns_with_near_ac_siting_sizing(self):
        result = run_case54_bim_socp_siting_sizing(Path("data/54_nodes"), site_limit=2)

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.site_count, 2)
        self.assertEqual(result.solved_candidate_count, result.candidate_count)
        self.assertEqual(result.best_site, result.near_ac_best_site)
        self.assertEqual(result.best_size_name, result.near_ac_best_size_name)
        self.assertEqual(result.best_tap, result.near_ac_best_tap)
        self.assertLessEqual(result.max_power_balance_residual, 1e-8)
        self.assertLessEqual(result.max_soc_violation, 1e-8)

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_siting_sizing(Path("data/54_nodes"), site_limit=2)
        text = render_bim_socp_siting_sizing_report(result)

        self.assertIn("case54_bim_socp_siting_sizing_bridge", text)
        self.assertIn("not a complete siting/sizing MISOCP proof", text)


if __name__ == "__main__":
    unittest.main()
