import unittest
from pathlib import Path

from pst_decomp.leaf_envelopes import (
    build_case54_leaf_envelope_probe,
    certify_leaf_envelope_inputs,
    render_leaf_envelope_report,
)
from pst_decomp.spatial_tree import SpatialTreeLeaf


class LeafEnvelopeTests(unittest.TestCase):
    def test_valid_constant_leaf_bounds_pass_envelope_gate(self):
        leaf = SpatialTreeLeaf(
            1,
            1,
            {"cij_1": (0.2, 0.8), "sij_1": (-0.3, 0.3)},
        )
        cert = certify_leaf_envelope_inputs((leaf,))

        self.assertEqual(cert.status, "PASS")
        self.assertEqual(cert.valid_leaf_count, 1)
        self.assertEqual(cert.valid_branch_box_count, 1)

    def test_nonpositive_c_lower_bound_fails_envelope_gate(self):
        leaf = SpatialTreeLeaf(
            1,
            1,
            {"cij_1": (-0.1, 0.8), "sij_1": (-0.3, 0.3)},
        )
        cert = certify_leaf_envelope_inputs((leaf,))

        self.assertEqual(cert.status, "FAIL")
        self.assertGreater(cert.invalid_leaf_count, 0)

    def test_missing_matching_s_bound_fails_envelope_gate(self):
        leaf = SpatialTreeLeaf(1, 1, {"cij_1": (0.2, 0.8)})
        cert = certify_leaf_envelope_inputs((leaf,))

        self.assertEqual(cert.status, "FAIL")
        self.assertIn("missing sij_1", cert.issues[0].message)

    def test_case54_leaf_report_is_partial_not_socp_proof(self):
        probe = build_case54_leaf_envelope_probe(Path("data/54_nodes"))
        report = render_leaf_envelope_report(probe)

        self.assertEqual(probe.envelope_certificate.status, "PASS")
        self.assertEqual(probe.coverage_certificate.status, "PASS")
        self.assertIn("not an AT/EC cut implementation", report)


if __name__ == "__main__":
    unittest.main()
