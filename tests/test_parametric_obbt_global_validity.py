import unittest

from pst_decomp.parametric_obbt_global_audit import (
    build_parametric_obbt_global_validity_audit,
    render_parametric_obbt_global_validity_section,
)


class ParametricOBBTGlobalValidityTests(unittest.TestCase):
    def test_affine_pobbt_cuts_valid_and_fixed_incumbent_constants_rejected(self):
        audit = build_parametric_obbt_global_validity_audit()

        self.assertEqual(audit.status, "PASS")
        self.assertTrue(audit.parametric_lower_valid_all_y)
        self.assertTrue(audit.parametric_upper_valid_all_y)
        self.assertTrue(audit.parametric_lower_matches_obbt_all_y)
        self.assertTrue(audit.parametric_upper_matches_obbt_all_y)

        self.assertTrue(audit.fixed_incumbent_lower_constant_rejected_global)
        self.assertTrue(audit.fixed_incumbent_upper_constant_rejected_global)
        self.assertEqual(audit.fixed_lower_violation.y, (1, 0))
        self.assertEqual(audit.fixed_lower_violation.x, (-1.0,))
        self.assertEqual(audit.fixed_upper_violation.y, (1, 0))
        self.assertEqual(audit.fixed_upper_violation.x, (6.0,))

    def test_report_records_fixed_y_constants_are_not_global_cuts(self):
        audit = build_parametric_obbt_global_validity_audit()
        report = render_parametric_obbt_global_validity_section(audit)

        self.assertIn("fixed_incumbent_lower_constant_rejected_global", report)
        self.assertIn("fixed_incumbent_upper_constant_rejected_global", report)
        self.assertIn("parametric_lower_matches_obbt_all_y", report)
        self.assertIn("parametric_upper_matches_obbt_all_y", report)


if __name__ == "__main__":
    unittest.main()
