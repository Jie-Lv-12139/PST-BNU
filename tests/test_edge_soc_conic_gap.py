import unittest
from pathlib import Path

from pst_decomp.edge_soc_conic_gap import (
    render_edge_soc_conic_gap_report,
    run_case54_edge_soc_conic_gap_audit,
)


class EdgeSOCConicGapTests(unittest.TestCase):
    def test_case54_strengthened_lp_is_near_conic_support_bound(self):
        result = run_case54_edge_soc_conic_gap_audit(
            Path("data/54_nodes"),
            max_batch_iterations=4,
        )

        self.assertEqual(result.status, "PASS")
        self.assertGreater(result.gap_reduction, 0.0)
        self.assertLessEqual(result.strengthened_gap, 1e-6)
        self.assertLessEqual(abs(result.support_objective), 1e-8)
        self.assertLessEqual(abs(result.support_residual), 1e-8)

    def test_conic_gap_report_names_scope_and_limitation(self):
        result = run_case54_edge_soc_conic_gap_audit(
            Path("data/54_nodes"),
            max_batch_iterations=2,
        )
        text = render_edge_soc_conic_gap_report(result)

        self.assertIn("edge_soc_conic_support_gap", text)
        self.assertIn("not a full network SOCP solve", text)


if __name__ == "__main__":
    unittest.main()
