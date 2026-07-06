import unittest
from pathlib import Path

from pst_decomp.at_envelope_analytic import (
    build_case54_at_envelope_analytic_probe,
    render_at_envelope_analytic_report,
)


class ATEnvelopeAnalyticTests(unittest.TestCase):
    def test_case54_analytic_candidates_certify_at_planes(self):
        probe = build_case54_at_envelope_analytic_probe(Path("data/54_nodes"))

        self.assertEqual(probe.status, "PASS")
        self.assertEqual(probe.branch_box_count, 10)
        self.assertEqual(probe.plane_count, 40)
        self.assertGreaterEqual(probe.candidate_count, 40 * 4)
        self.assertLessEqual(probe.max_upper_violation, 1e-9)
        self.assertLessEqual(probe.max_lower_violation, 1e-9)

    def test_analytic_report_names_scope_and_limitation(self):
        probe = build_case54_at_envelope_analytic_probe(Path("data/54_nodes"))
        text = render_at_envelope_analytic_report(probe)

        self.assertIn("analytic_arctangent_envelope_candidates", text)
        self.assertIn("not a solver-backed AT/EC node cut", text)


if __name__ == "__main__":
    unittest.main()
