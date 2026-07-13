import unittest
from pathlib import Path

from pst_decomp.spatial_tree import (
    SpatialTreeLeaf,
    build_case54_spatial_tree_coverage_probe,
    certify_box_partition,
    render_spatial_tree_coverage_report,
    split_leaf_box,
)


class SpatialTreeCoverageTests(unittest.TestCase):
    def test_tiny_root_cannot_pass_with_an_empty_leaf_set(self):
        root = {"x": (0.0, 1e-9), "y": (0.0, 1e-9)}

        cert = certify_box_partition(root, ())

        self.assertEqual(cert.status, "FAIL")
        self.assertEqual(cert.normalized_leaf_volume, 0.0)
        self.assertEqual(cert.relative_volume_gap, 1.0)

    def test_tiny_root_split_uses_normalized_coverage(self):
        root = {"x": (0.0, 1e-9), "y": (0.0, 1e-9)}
        left = SpatialTreeLeaf(
            1,
            1,
            {"x": (0.0, 0.5e-9), "y": (0.0, 1e-9)},
        )
        right = SpatialTreeLeaf(
            2,
            1,
            {"x": (0.5e-9, 1e-9), "y": (0.0, 1e-9)},
        )

        cert = certify_box_partition(root, (left, right))

        self.assertEqual(cert.status, "PASS")
        self.assertAlmostEqual(cert.normalized_leaf_volume, 1.0)
        self.assertAlmostEqual(cert.relative_volume_gap, 0.0)

    def test_split_leaf_box_preserves_volume_and_parent_bounds(self):
        root = SpatialTreeLeaf(
            0,
            0,
            {"cij_1": (0.0, 1.0), "sij_1": (-1.0, 1.0)},
        )
        left, right = split_leaf_box(root, "cij_1", 0.25, 1, 2)
        cert = certify_box_partition(root.bounds, (left, right))

        self.assertEqual(root.bounds["cij_1"], (0.0, 1.0))
        self.assertEqual(cert.status, "PASS")
        self.assertAlmostEqual(cert.volume_gap, 0.0)
        self.assertFalse(cert.has_overlap)

    def test_partition_certificate_detects_missing_child_gap(self):
        root = SpatialTreeLeaf(0, 0, {"x": (0.0, 1.0)})
        child = SpatialTreeLeaf(1, 1, {"x": (0.0, 0.4)})
        cert = certify_box_partition(root.bounds, (child,))

        self.assertEqual(cert.status, "FAIL")
        self.assertGreater(cert.volume_gap, 0.0)

    def test_partition_certificate_detects_positive_overlap(self):
        root = SpatialTreeLeaf(0, 0, {"x": (0.0, 1.0)})
        left = SpatialTreeLeaf(1, 1, {"x": (0.0, 0.7)})
        right = SpatialTreeLeaf(2, 1, {"x": (0.5, 1.0)})
        cert = certify_box_partition(root.bounds, (left, right))

        self.assertEqual(cert.status, "FAIL")
        self.assertTrue(cert.has_overlap)

    def test_case54_coverage_report_is_partial_not_solver_proof(self):
        probe = build_case54_spatial_tree_coverage_probe(Path("data/54_nodes"))
        report = render_spatial_tree_coverage_report(probe)

        self.assertEqual(probe.certificate.status, "PASS")
        self.assertEqual(probe.certificate.leaf_count, 2)
        self.assertIn("not a SOCP node-relaxation proof", report)


if __name__ == "__main__":
    unittest.main()
