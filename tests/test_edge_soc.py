import math
import unittest
from pathlib import Path

from pst_decomp.edge_soc import (
    build_case54_edge_soc_cut_sanity_probe,
    build_case54_edge_soc_probe,
    edge_soc_residual,
    render_edge_soc_cut_sanity_report,
    render_edge_soc_report,
    separate_edge_soc_point,
    sample_edge_soc_box,
)


class EdgeSOCTests(unittest.TestCase):
    def test_rank_one_point_has_no_edge_soc_violation(self):
        self.assertEqual(edge_soc_residual(1.0, 1.0, 0.8, 0.6), 0.0)

    def test_relaxed_point_can_violate_edge_soc(self):
        self.assertGreater(edge_soc_residual(1.0, 1.0, 1.0, 0.2), 0.0)

    def test_separator_returns_none_for_soc_feasible_point(self):
        self.assertIsNone(separate_edge_soc_point(1.0, 1.0, 0.8, 0.6))

    def test_separator_cuts_relaxed_violating_point(self):
        cut = separate_edge_soc_point(1.0, 1.0, 1.0, 0.2)

        self.assertIsNotNone(cut)
        assert cut is not None
        self.assertGreater(cut.evaluate(1.0, 1.0, 1.0, 0.2), 0.0)

    def test_separator_is_valid_on_sampled_rank_one_points(self):
        cut = separate_edge_soc_point(1.0, 1.0, 1.0, 0.2)
        assert cut is not None

        for vi in (0.9, 1.0, 1.1):
            for vj in (0.9, 1.0, 1.1):
                for theta in (-0.4, 0.0, 0.4):
                    cii = vi * vi
                    cjj = vj * vj
                    cij = vi * vj * math.cos(theta)
                    sij = vi * vj * math.sin(theta)
                    self.assertLessEqual(cut.evaluate(cii, cjj, cij, sij), 1e-10)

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

    def test_case54_cut_sanity_report_validates_separator_scope(self):
        probe = build_case54_edge_soc_cut_sanity_probe(Path("data/54_nodes"))
        report = render_edge_soc_cut_sanity_report(probe)

        self.assertEqual(probe.status, "PASS")
        self.assertGreater(probe.feasible_sample_count, 0)
        self.assertLessEqual(probe.max_feasible_lhs, 1e-10)
        self.assertGreater(probe.violation_at_source, 0.0)
        self.assertIn("not yet added to a solver loop", report)


if __name__ == "__main__":
    unittest.main()
