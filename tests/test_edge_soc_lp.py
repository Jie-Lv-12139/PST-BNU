import unittest
from pathlib import Path

from pst_decomp.edge_soc_lp import (
    build_case54_edge_soc_lp_audit,
    enumerate_lp_vertices,
    render_edge_soc_lp_audit_report,
)


class EdgeSOCLPVertexAuditTests(unittest.TestCase):
    def test_enumerates_box_vertices_without_cuts(self):
        vertices = enumerate_lp_vertices(
            ((0.0, 1.0), (0.0, 1.0), (-1.0, 1.0), (-1.0, 1.0)),
            (),
        )

        self.assertEqual(len(vertices), 16)
        self.assertIn((0.0, 0.0, -1.0, -1.0), vertices)
        self.assertIn((1.0, 1.0, 1.0, 1.0), vertices)

    def test_case54_audit_quantifies_remaining_lp_vertex_gap(self):
        probe = build_case54_edge_soc_lp_audit(Path("data/54_nodes"))
        report = render_edge_soc_lp_audit_report(probe)

        self.assertEqual(probe.status, "LIMIT")
        self.assertGreater(probe.lp_vertex_count, 0)
        self.assertGreater(probe.violating_lp_vertex_count, 0)
        self.assertGreater(probe.max_lp_vertex_residual, 0.0)
        self.assertIn("finite_lp_vertex_edge_soc_gap", report)


if __name__ == "__main__":
    unittest.main()
