import unittest
from pathlib import Path

from pst_decomp.edge_soc_cut_validity import (
    build_case54_edge_soc_cut_validity_probe,
    render_edge_soc_cut_validity_report,
)


class EdgeSOCCutValidityTests(unittest.TestCase):
    def test_case54_cut_loop_cuts_are_valid_on_rank_one_samples(self):
        probe = build_case54_edge_soc_cut_validity_probe(Path("data/54_nodes"))
        report = render_edge_soc_cut_validity_report(probe)

        self.assertEqual(probe.status, "PASS")
        self.assertGreater(probe.cut_count, 0)
        self.assertGreater(probe.feasible_sample_count, 0)
        self.assertEqual(probe.invalid_cut_count, 0)
        self.assertEqual(probe.unseparated_source_count, 0)
        self.assertLessEqual(probe.max_feasible_lhs, 1e-10)
        self.assertGreater(probe.min_source_violation, 0.0)
        self.assertIn("not a solver-backed SOCP proof", report)


if __name__ == "__main__":
    unittest.main()

