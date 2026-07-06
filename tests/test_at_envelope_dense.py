import unittest
from pathlib import Path

from pst_decomp.at_envelope_dense import (
    build_case54_at_envelope_dense_probe,
    render_at_envelope_dense_report,
)


class ATEnvelopeDenseTests(unittest.TestCase):
    def test_case54_dense_sweep_passes_with_more_samples(self):
        probe = build_case54_at_envelope_dense_probe(
            Path("data/54_nodes"),
            samples=41,
        )

        self.assertEqual(probe.status, "PASS")
        self.assertEqual(probe.branch_box_count, 10)
        self.assertEqual(probe.sample_count, 10 * 41 * 41)
        self.assertLessEqual(probe.max_upper_violation, 1e-9)
        self.assertLessEqual(probe.max_lower_violation, 1e-9)

    def test_dense_report_names_scope_and_limitation(self):
        probe = build_case54_at_envelope_dense_probe(
            Path("data/54_nodes"),
            samples=21,
        )
        text = render_at_envelope_dense_report(probe)

        self.assertIn("dense_arctangent_envelope_sweep", text)
        self.assertIn("not an analytic global AT/EC proof", text)


if __name__ == "__main__":
    unittest.main()
