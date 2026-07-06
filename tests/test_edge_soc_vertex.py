import unittest
from pathlib import Path

from pst_decomp.edge_soc_vertex import (
    build_case54_edge_soc_vertex_coverage_probe,
    edge_soc_box_vertices,
    render_edge_soc_vertex_coverage_report,
)


class EdgeSOCVertexCoverageTests(unittest.TestCase):
    def test_box_vertices_enumerates_all_lifted_endpoints(self):
        vertices = edge_soc_box_vertices(
            (1.0, 2.0),
            (3.0, 4.0),
            (-1.0, 5.0),
            (-2.0, 6.0),
        )

        self.assertEqual(len(vertices), 16)
        self.assertIn((1.0, 3.0, -1.0, -2.0), vertices)
        self.assertIn((2.0, 4.0, 5.0, 6.0), vertices)

    def test_case54_vertex_coverage_closes_violating_vertices(self):
        probe = build_case54_edge_soc_vertex_coverage_probe(Path("data/54_nodes"))
        report = render_edge_soc_vertex_coverage_report(probe)

        self.assertEqual(probe.status, "PASS")
        self.assertGreater(probe.vertex_count, 0)
        self.assertGreater(probe.initial_violating_count, 0)
        self.assertEqual(probe.final_uncut_vertex_count, 0)
        self.assertIn("not a solver-backed SOCP proof", report)


if __name__ == "__main__":
    unittest.main()

