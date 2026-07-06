import unittest
from pathlib import Path

from pst_decomp.edge_soc_socp_node import (
    render_edge_soc_socp_node_report,
    run_case54_edge_soc_socp_node_audit,
)


class EdgeSOCSOCPNodeTests(unittest.TestCase):
    def test_case54_clarabel_solves_local_socp_boxes(self):
        result = run_case54_edge_soc_socp_node_audit(Path("data/54_nodes"))

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.box_count, 10)
        self.assertEqual(result.solved_box_count, result.box_count)
        self.assertLessEqual(result.max_solver_gap, 1e-6)
        self.assertLessEqual(abs(result.best_soc_residual), 1e-6)

    def test_socp_node_report_names_scope_and_limitation(self):
        result = run_case54_edge_soc_socp_node_audit(Path("data/54_nodes"))
        text = render_edge_soc_socp_node_report(result)

        self.assertIn("edge_soc_socp_node_solver", text)
        self.assertIn("not a full network SOCP solve", text)


if __name__ == "__main__":
    unittest.main()
