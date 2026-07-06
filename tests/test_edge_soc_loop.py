import unittest
from pathlib import Path

from pst_decomp.edge_soc_loop import (
    build_case54_edge_soc_cut_loop_probe,
    render_edge_soc_cut_loop_report,
    run_sampled_edge_soc_cut_loop,
)


class EdgeSOCCutLoopTests(unittest.TestCase):
    def test_loop_cuts_all_sampled_violating_points(self):
        points = (
            (1.0, 1.0, 1.0, 0.2),
            (1.0, 1.0, 1.0, -0.2),
            (1.0, 1.0, 0.8, 0.6),
        )

        result = run_sampled_edge_soc_cut_loop(points)

        self.assertEqual(result.status, "PASS")
        self.assertGreaterEqual(result.cut_count, 1)
        self.assertEqual(result.final_uncut_violating_count, 0)

    def test_case54_loop_report_records_finite_sample_closure(self):
        probe = build_case54_edge_soc_cut_loop_probe(Path("data/54_nodes"), samples=2)
        report = render_edge_soc_cut_loop_report(probe)

        self.assertEqual(probe.status, "PASS")
        self.assertGreater(probe.sample_count, 0)
        self.assertGreater(probe.initial_violating_count, 0)
        self.assertEqual(probe.final_uncut_violating_count, 0)
        self.assertIn("not a solver-backed SOCP proof", report)


if __name__ == "__main__":
    unittest.main()

