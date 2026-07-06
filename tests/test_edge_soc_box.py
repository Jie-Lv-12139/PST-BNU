import unittest
from pathlib import Path

from pst_decomp.edge_soc import edge_soc_residual
from pst_decomp.edge_soc_box import (
    build_case54_edge_soc_box_cut_probe,
    edge_soc_box_worst_point,
    render_edge_soc_box_cut_report,
)


class EdgeSOCBoxTests(unittest.TestCase):
    def test_box_worst_point_uses_low_voltage_and_largest_magnitudes(self):
        point = edge_soc_box_worst_point(
            (1.0, 2.0),
            (1.0, 3.0),
            (-4.0, 2.0),
            (-1.0, 5.0),
        )

        self.assertEqual(point, (1.0, 1.0, -4.0, 5.0))
        self.assertGreater(edge_soc_residual(*point), 0.0)

    def test_case54_box_cut_probe_closes_all_worst_points(self):
        probe = build_case54_edge_soc_box_cut_probe(Path("data/54_nodes"))
        report = render_edge_soc_box_cut_report(probe)

        self.assertEqual(probe.status, "PASS")
        self.assertGreater(probe.box_count, 0)
        self.assertGreater(probe.initial_violating_count, 0)
        self.assertEqual(probe.final_uncut_worst_count, 0)
        self.assertGreater(probe.cut_count, 0)
        self.assertIn("not a solver-backed SOCP proof", report)


if __name__ == "__main__":
    unittest.main()

