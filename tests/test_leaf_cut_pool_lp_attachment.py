import unittest
from pathlib import Path

from pst_decomp.leaf_cut_pool import LinearCutDescriptor
from pst_decomp.leaf_cut_pool_lp_attachment import (
    enumerate_descriptor_lp_vertices,
    render_leaf_cut_pool_lp_attachment_report,
    run_case54_leaf_cut_pool_lp_attachment,
)


class LeafCutPoolLPAttachmentTests(unittest.TestCase):
    def test_generic_descriptor_lp_vertices_apply_affine_cuts(self):
        cut = LinearCutDescriptor("TEST", "toy", (("x", 1.0), ("y", 1.0)), "<=", 1.0)
        vertices = enumerate_descriptor_lp_vertices(
            ("x", "y"),
            ((0.0, 1.0), (0.0, 1.0)),
            (cut,),
        )

        self.assertEqual(len(vertices), 3)
        self.assertTrue(all(point[0] + point[1] <= 1.0 + 1e-8 for point in vertices))

    def test_case54_descriptor_attachment_closes_diagnostic_bound(self):
        result = run_case54_leaf_cut_pool_lp_attachment(Path("data/54_nodes"))

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.edge_descriptor_count, 43)
        self.assertGreater(result.unattached_gap, 0.5)
        self.assertLessEqual(result.attached_gap, 1e-6)
        self.assertGreater(result.bound_improvement, 0.5)
        self.assertGreater(result.max_attached_soc_residual, 1e-3)
        self.assertGreater(result.attached_violating_vertex_count, 0)

    def test_attachment_report_names_scope_and_limitation(self):
        result = run_case54_leaf_cut_pool_lp_attachment(Path("data/54_nodes"))
        text = render_leaf_cut_pool_lp_attachment_report(result)

        self.assertIn("leaf_cut_pool_lp_attachment", text)
        self.assertIn("not a full residual closure", text)


if __name__ == "__main__":
    unittest.main()
