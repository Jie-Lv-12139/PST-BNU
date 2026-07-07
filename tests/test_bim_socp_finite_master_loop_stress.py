import unittest
from pathlib import Path

from pst_decomp.bim_socp_finite_master_loop_stress import (
    render_bim_socp_finite_master_loop_stress_report,
    run_case54_bim_socp_finite_master_loop_stress,
)


class BIMSOCFiniteMasterLoopStressTests(unittest.TestCase):
    def test_lower_bound_master_loop_closes_across_load_scales(self):
        result = run_case54_bim_socp_finite_master_loop_stress(
            Path("data/54_nodes"),
            site_limit=2,
            load_scales=(0.04, 0.05, 0.06),
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.scenario_count, 3)
        self.assertEqual(result.pass_count, result.scenario_count)
        self.assertEqual(result.max_optimality_gap, 0.0)
        self.assertTrue(
            all(
                row.evaluated_count + row.pruned_count == 16
                for row in result.rows
            )
        )
        self.assertGreater(result.min_initial_master_gap, 0.0)

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_finite_master_loop_stress(
            Path("data/54_nodes"),
            site_limit=2,
            load_scales=(0.05,),
        )
        text = render_bim_socp_finite_master_loop_stress_report(result)

        self.assertIn("case54_bim_socp_lower_bound_master_loop_stress", text)
        self.assertIn("weak lower-bound pruning evidence", text)


if __name__ == "__main__":
    unittest.main()
