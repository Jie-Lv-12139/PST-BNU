import unittest
from pathlib import Path

from pst_decomp.bim_socp_loss_weighted_load_stress import (
    render_bim_socp_loss_weighted_load_stress_report,
    run_case54_bim_socp_loss_weighted_load_stress,
)


class BIMSOCPLossWeightedLoadStressTests(unittest.TestCase):
    def test_loss_weighted_pruning_survives_load_stress(self):
        result = run_case54_bim_socp_loss_weighted_load_stress(
            Path("data/54_nodes"),
            load_scales=(0.04, 0.05, 0.06),
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.scenario_count, 3)
        self.assertEqual(result.pass_count, result.scenario_count)
        self.assertEqual(result.total_candidate_count, 144)
        self.assertEqual(result.total_evaluated_count, 72)
        self.assertEqual(result.total_pruned_count, 72)
        self.assertEqual(result.max_optimality_gap, 0.0)
        self.assertEqual(result.total_lower_bound_violation_count, 0)
        self.assertLessEqual(result.max_power_balance_residual, 2e-6)
        self.assertEqual(result.max_soc_violation, 0.0)
        self.assertTrue(all(row.pruned_count >= 20 for row in result.rows))

    def test_report_names_scope_and_numerical_tolerance(self):
        result = run_case54_bim_socp_loss_weighted_load_stress(
            Path("data/54_nodes"),
            load_scales=(0.05,),
        )
        text = render_bim_socp_loss_weighted_load_stress_report(result)

        self.assertIn("case54_bim_socp_loss_weighted_load_stress", text)
        self.assertIn("loss-weighted pruning survives load stress", text)
        self.assertIn("numerical stress tolerance", text)


if __name__ == "__main__":
    unittest.main()
