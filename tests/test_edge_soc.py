import unittest
from pathlib import Path

from pst_decomp.edge_soc import (
    build_case54_edge_soc_probe,
    edge_soc_residual,
    render_edge_soc_report,
    sample_edge_soc_box,
)


class EdgeSOCTests(unittest.TestCase):
    def test_rank_one_point_has_no_edge_soc_violation(self):
        self.assertEqual(edge_soc_residual(1.0, 1.0, 0.8, 0.6), 0.0)

    def test_relaxed_point_can_violate_edge_soc(self):
        self.assertGreater(edge_soc_residual(1.0, 1.0, 1.0, 0.2), 0.0)

    def test_sampled_leaf_box_reports_violation_when_bounds_allow_it(self):
        cert = sample_edge_soc_box(
            (1.0, 1.0),
            (1.0, 1.0),
            (0.8, 1.2),
            (-0.2, 0.2),
            samples=5,
        )

        self.assertEqual(cert.status, "VIOLATED")
        self.assertGreater(cert.max_violation, 0.0)

    def test_case54_report_is_sampling_evidence_not_socp_proof(self):
        probe = build_case54_edge_soc_probe(Path("data/54_nodes"))
        report = render_edge_soc_report(probe)

        self.assertEqual(probe.status, "ANALYZED")
        self.assertGreater(probe.branch_box_count, 0)
        self.assertIn("not an Edge-Cut implementation", report)


if __name__ == "__main__":
    unittest.main()
