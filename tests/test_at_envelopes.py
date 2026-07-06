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

    def test_case54_report_is_sampling_evidence_not_socp_proof(self):
        probe = build_case54_at_envelope_probe(Path("data/54_nodes"))
        report = render_at_envelope_report(probe)

        self.assertEqual(probe.status, "PASS")
        self.assertGreater(probe.plane_count, 0)
        self.assertIn("not a SOCP node-relaxation proof", report)


if __name__ == "__main__":
    unittest.main()
