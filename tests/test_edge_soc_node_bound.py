import unittest
from pathlib import Path

from pst_decomp.edge_soc_node_bound import (
    render_edge_soc_node_bound_report,
    run_case54_edge_soc_node_bound_audit,
)


class EdgeSOCNodeBoundTests(unittest.TestCase):
    def test_case54_batch_cuts_improve_lp_node_bound(self):
        result = run_case54_edge_soc_node_bound_audit(
            Path("data/54_nodes"),
            max_batch_iterations=4,
        )

        self.assertEqual(result.status, "PASS")
        self.assertGreater(result.bound_improvement, 0.0)
        self.assertGreaterEqual(
            result.strengthened.minimum_value,
            result.initial.minimum_value,
        )

    def test_node_bound_report_names_scope_and_limitation(self):
        result = run_case54_edge_soc_node_bound_audit(
            Path("data/54_nodes"),
            max_batch_iterations=2,
        )
        text = render_edge_soc_node_bound_report(result)

        self.assertIn("finite_lp_edge_soc_node_bound", text)
        self.assertIn("not a full SOCP node lower-bound proof", text)


if __name__ == "__main__":
    unittest.main()
