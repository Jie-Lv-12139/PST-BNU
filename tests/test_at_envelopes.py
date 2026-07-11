import unittest
from pathlib import Path

from pst_decomp.at_envelopes import (
    build_case54_at_envelope_probe,
    compute_at_planes,
    render_at_envelope_report,
    validate_at_planes,
)


class ATEnvelopeTests(unittest.TestCase):
    def test_at_planes_bound_atan2_on_sampled_box(self):
        planes = compute_at_planes((0.2, 0.8), (-0.3, 0.3))
        cert = validate_at_planes(planes, (0.2, 0.8), (-0.3, 0.3), samples=9)

        self.assertEqual(len(planes), 4)
        self.assertEqual(cert.status, "PASS")
        self.assertLessEqual(cert.max_upper_violation, 1e-9)
        self.assertLessEqual(cert.max_lower_violation, 1e-9)

    def test_nonpositive_c_lower_bound_is_rejected(self):
        with self.assertRaises(ValueError):
            compute_at_planes((0.0, 0.8), (-0.3, 0.3))

    def test_obbt_collapsed_s_interval_has_valid_line_envelopes(self):
        c_bounds = (0.8797796589307502, 1.1115086463476258)
        s_bounds = (5.551592737178535e-18, 5.551592737178535e-18)

        planes = compute_at_planes(c_bounds, s_bounds)
        cert = validate_at_planes(planes, c_bounds, s_bounds, samples=21)

        self.assertEqual(len(planes), 2)
        self.assertEqual(cert.status, "PASS")
        self.assertEqual(sum(plane.is_upper for plane in planes), 1)
        self.assertEqual(sum(not plane.is_upper for plane in planes), 1)

    def test_obbt_collapsed_c_interval_has_valid_line_envelopes(self):
        c_bounds = (0.9, 0.9)
        s_bounds = (-0.1, 0.2)

        planes = compute_at_planes(c_bounds, s_bounds)
        cert = validate_at_planes(planes, c_bounds, s_bounds, samples=21)

        self.assertEqual(len(planes), 2)
        self.assertEqual(cert.status, "PASS")

    def test_case54_report_is_sampling_evidence_not_socp_proof(self):
        probe = build_case54_at_envelope_probe(Path("data/54_nodes"))
        report = render_at_envelope_report(probe)

        self.assertEqual(probe.status, "PASS")
        self.assertGreater(probe.plane_count, 0)
        self.assertIn("not a SOCP node-relaxation proof", report)


if __name__ == "__main__":
    unittest.main()
