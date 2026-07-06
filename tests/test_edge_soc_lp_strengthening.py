import unittest
from pathlib import Path

from pst_decomp.edge_soc_lp_strengthening import (
    render_edge_soc_lp_strengthening_report,
    run_case54_edge_soc_lp_strengthening,
)


class EdgeSOCLPStrengtheningTests(unittest.TestCase):
    def test_case54_strengthening_reduces_lp_vertex_residual(self):
        result = run_case54_edge_soc_lp_strengthening(
            Path("data/54_nodes"),
            max_iterations=4,
        )

        self.assertEqual(result.status, "IMPROVED")
        self.assertGreater(result.added_cut_count, 0)
        self.assertLess(result.final_max_residual, result.initial_max_residual)

    def test_strengthening_report_names_scope_and_limitation(self):
        result = run_case54_edge_soc_lp_strengthening(
            Path("data/54_nodes"),
            max_iterations=2,
        )
        text = render_edge_soc_lp_strengthening_report(result)

        self.assertIn("finite_lp_vertex_edge_soc_strengthening", text)
        self.assertIn("not a complete SOCP branch-and-cut proof", text)


if __name__ == "__main__":
    unittest.main()
