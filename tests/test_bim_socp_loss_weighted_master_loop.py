import unittest
from pathlib import Path

from pst_decomp.bim_socp_loss_weighted_master_loop import (
    render_bim_socp_loss_weighted_master_loop_report,
    run_case54_bim_socp_loss_weighted_master_loop,
)


class BIMSOCPLossWeightedMasterLoopTests(unittest.TestCase):
    def test_loss_weighted_lower_bound_prunes_without_changing_best_candidate(self):
        result = run_case54_bim_socp_loss_weighted_master_loop(
            Path("data/54_nodes"),
            site_limit=6,
            loss_scale=0.1,
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.candidate_count, 48)
        self.assertEqual(result.evaluated_count + result.pruned_count, 48)
        self.assertGreaterEqual(result.pruned_count, 20)
        self.assertEqual(result.best_site, (51, 1))
        self.assertEqual(result.best_size_name, "small-angle")
        self.assertEqual(result.best_tap, 0)
        self.assertLessEqual(result.optimality_gap, 1e-7)
        self.assertEqual(result.lower_bound_violation_count, 0)
        self.assertGreater(result.min_candidate_gap, 0.0)
        self.assertLessEqual(result.max_power_balance_residual, 1e-8)
        self.assertLessEqual(result.max_soc_violation, 1e-8)

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_loss_weighted_master_loop(
            Path("data/54_nodes"),
            site_limit=2,
            loss_scale=0.1,
        )
        text = render_bim_socp_loss_weighted_master_loop_report(result)

        self.assertIn("case54_bim_socp_loss_weighted_master_loop", text)
        self.assertIn("loss-weighted lifted surrogate", text)
        self.assertIn("not a full AC or MISOCP proof", text)


if __name__ == "__main__":
    unittest.main()
