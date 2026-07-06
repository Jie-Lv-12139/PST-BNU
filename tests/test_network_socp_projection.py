import unittest
from pathlib import Path

from pst_decomp.network_socp_projection import (
    build_case54_network_socp_projection,
    render_network_socp_projection_report,
)


class NetworkSOCPProjectionTests(unittest.TestCase):
    def test_case54_network_projection_solves_shared_edge_soc_cones(self):
        result = build_case54_network_socp_projection(Path("data/54_nodes"))

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.solver_status, "optimal")
        self.assertEqual(result.node_count, 54)
        self.assertEqual(result.branch_count, 61)
        self.assertLessEqual(result.objective_value, 1e-8)
        self.assertLessEqual(result.max_reference_deviation, 1e-5)
        self.assertLessEqual(result.max_soc_violation, 1e-8)

    def test_projection_report_names_scope_and_limitation(self):
        result = build_case54_network_socp_projection(Path("data/54_nodes"))
        text = render_network_socp_projection_report(result)

        self.assertIn("case54_network_lifted_edge_soc_projection", text)
        self.assertIn("not a full OPF/SOCP lower-bound proof", text)


if __name__ == "__main__":
    unittest.main()
