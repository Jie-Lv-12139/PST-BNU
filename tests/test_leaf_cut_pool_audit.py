import unittest
from pathlib import Path

from pst_decomp.leaf_cut_pool_audit import (
    build_case54_leaf_cut_pool_audit,
    render_leaf_cut_pool_audit_report,
)


class LeafCutPoolAuditTests(unittest.TestCase):
    def test_case54_descriptors_do_not_cut_feasible_points(self):
        audit = build_case54_leaf_cut_pool_audit(Path("data/54_nodes"))

        self.assertEqual(audit.status, "PASS")
        self.assertEqual(audit.at_cut_count, 40)
        self.assertGreaterEqual(audit.edge_soc_cut_count, 40)
        self.assertGreaterEqual(audit.checked_at_point_count, 160)
        self.assertGreaterEqual(audit.checked_edge_soc_point_count, 27)
        self.assertLessEqual(audit.max_at_lhs_minus_rhs, 1e-8)
        self.assertLessEqual(audit.max_edge_soc_lhs_minus_rhs, 1e-8)

    def test_audit_report_names_scope_and_limit(self):
        audit = build_case54_leaf_cut_pool_audit(Path("data/54_nodes"))
        text = render_leaf_cut_pool_audit_report(audit)

        self.assertIn("leaf_cut_pool_descriptor_audit", text)
        self.assertIn("not a solver callback test", text)


if __name__ == "__main__":
    unittest.main()
