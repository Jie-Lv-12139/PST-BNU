import unittest
from pathlib import Path

from pst_decomp.edge_soc_lp_batch import (
    render_edge_soc_lp_batch_report,
    run_case54_edge_soc_lp_batch_strengthening,
)


class EdgeSOCLPBatchStrengtheningTests(unittest.TestCase):
    def test_case54_batch_strengthening_adds_multiple_box_cuts(self):
        result = run_case54_edge_soc_lp_batch_strengthening(
            Path("data/54_nodes"),
            max_iterations=2,
        )

        self.assertIn(result.status, {"IMPROVED", "PASS"})
        self.assertGreaterEqual(result.added_cut_count, 10)
        self.assertLess(result.final_max_residual, result.initial_max_residual)

    def test_batch_report_names_scope_and_limitation(self):
        result = run_case54_edge_soc_lp_batch_strengthening(
            Path("data/54_nodes"),
            max_iterations=1,
        )
        text = render_edge_soc_lp_batch_report(result)

        self.assertIn("finite_lp_vertex_edge_soc_batch_strengthening", text)
        self.assertIn("not a complete SOCP branch-and-cut proof", text)


if __name__ == "__main__":
    unittest.main()
