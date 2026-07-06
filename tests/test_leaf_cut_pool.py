import unittest
from pathlib import Path

from pst_decomp.leaf_cut_pool import (
    build_case54_leaf_cut_pool,
    render_leaf_cut_pool_report,
)


class LeafCutPoolTests(unittest.TestCase):
    def test_case54_cut_pool_exports_at_and_edge_soc_cuts(self):
        pool = build_case54_leaf_cut_pool(Path("data/54_nodes"))

        self.assertEqual(pool.status, "PASS")
        self.assertEqual(pool.branch_box_count, 10)
        self.assertEqual(pool.at_cut_count, 40)
        self.assertGreaterEqual(pool.edge_soc_cut_count, 40)
        self.assertEqual(pool.total_cut_count, len(pool.cuts))
        self.assertTrue(all(cut.sense == "<=" for cut in pool.cuts))
        self.assertTrue(all(cut.coefficients for cut in pool.cuts))

    def test_cut_pool_report_names_scope_and_limitation(self):
        pool = build_case54_leaf_cut_pool(Path("data/54_nodes"))
        text = render_leaf_cut_pool_report(pool)

        self.assertIn("leaf_relaxation_cut_pool", text)
        self.assertIn("not attached to an optimization solver", text)


if __name__ == "__main__":
    unittest.main()
