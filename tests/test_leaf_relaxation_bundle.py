import unittest
from pathlib import Path

from pst_decomp.leaf_relaxation_bundle import (
    build_case54_leaf_relaxation_bundle,
    render_leaf_relaxation_bundle_report,
)


class LeafRelaxationBundleTests(unittest.TestCase):
    def test_case54_bundle_passes_all_local_relaxation_gates(self):
        bundle = build_case54_leaf_relaxation_bundle(Path("data/54_nodes"))

        self.assertEqual(bundle.status, "PASS")
        self.assertEqual(bundle.coverage_status, "PASS")
        self.assertEqual(bundle.at_status, "PASS")
        self.assertEqual(bundle.edge_soc_status, "PASS")
        self.assertEqual(bundle.branch_box_count, 10)

    def test_bundle_report_names_scope_and_limitation(self):
        bundle = build_case54_leaf_relaxation_bundle(Path("data/54_nodes"))
        text = render_leaf_relaxation_bundle_report(bundle)

        self.assertIn("leaf_relaxation_evidence_bundle", text)
        self.assertIn("not a full solver-backed network SOCP relaxation", text)


if __name__ == "__main__":
    unittest.main()
