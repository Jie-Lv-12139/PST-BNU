import unittest
from pathlib import Path

from pst_decomp.bim_socp_finite_master_loop_domain_scaling import (
    render_bim_socp_finite_master_loop_domain_scaling_report,
    run_case54_bim_socp_finite_master_loop_domain_scaling,
)


class BIMSOCFiniteMasterLoopDomainScalingTests(unittest.TestCase):
    def test_lower_bound_master_loop_closes_as_site_domain_expands(self):
        result = run_case54_bim_socp_finite_master_loop_domain_scaling(
            Path("data/54_nodes"),
            site_limits=(2, 3, 6),
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.site_limit_count, 3)
        self.assertEqual(result.pass_count, result.site_limit_count)
        self.assertEqual(result.max_optimality_gap, 0.0)
        self.assertEqual(result.rows[-1].site_limit, 6)
        self.assertEqual(result.rows[-1].candidate_count, 48)
        self.assertEqual(result.rows[-1].best_site, (51, 1))
        self.assertEqual(result.rows[-1].best_size_name, "small-angle")
        self.assertEqual(result.rows[-1].best_tap, 0)
        self.assertGreater(result.total_evaluated_count, 0)
        self.assertEqual(result.total_pruned_count, 0)

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_finite_master_loop_domain_scaling(
            Path("data/54_nodes"),
            site_limits=(2, 3),
        )
        text = render_bim_socp_finite_master_loop_domain_scaling_report(result)

        self.assertIn("case54_bim_socp_lower_bound_master_loop_domain_scaling", text)
        self.assertIn("expanded finite-domain closure evidence", text)
        self.assertIn("weak lower-bound pruning", text)


if __name__ == "__main__":
    unittest.main()
