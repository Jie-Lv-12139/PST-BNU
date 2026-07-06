import unittest
from pathlib import Path

from pst_decomp.edge_soc_conic_sweep import (
    render_edge_soc_conic_sweep_report,
    run_case54_edge_soc_conic_sweep,
)


class EdgeSOCConicSweepTests(unittest.TestCase):
    def test_case54_all_boxes_close_local_conic_support_gaps(self):
        result = run_case54_edge_soc_conic_sweep(
            Path("data/54_nodes"),
            max_batch_iterations=4,
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.box_count, 10)
        self.assertEqual(result.closed_box_count, result.box_count)
        self.assertLessEqual(result.max_strengthened_gap, 1e-6)
        self.assertGreater(result.min_gap_reduction, 0.0)

    def test_sweep_report_names_scope_and_limitation(self):
        result = run_case54_edge_soc_conic_sweep(
            Path("data/54_nodes"),
            max_batch_iterations=2,
        )
        text = render_edge_soc_conic_sweep_report(result)

        self.assertIn("edge_soc_conic_support_sweep", text)
        self.assertIn("not a full network SOCP solve", text)


if __name__ == "__main__":
    unittest.main()
