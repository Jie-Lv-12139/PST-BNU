import unittest
from pathlib import Path

from pst_decomp.bim_socp_lower_bound import (
    render_bim_socp_lower_bound_report,
    run_case54_bim_socp_lower_bound_audit,
)


class BIMSOCPLowerBoundTests(unittest.TestCase):
    def test_case54_socp_voltage_objective_bounds_ac_lifted_objective(self):
        result = run_case54_bim_socp_lower_bound_audit(Path("data/54_nodes"))

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.tap_count, 5)
        self.assertEqual(result.pass_count, result.tap_count)
        self.assertGreaterEqual(result.min_fixed_tap_gap, -1e-7)
        self.assertLessEqual(
            result.best_socp_master_objective,
            result.best_ac_master_objective + 1e-7,
        )
        self.assertTrue(all(row.socp_status == "PASS" for row in result.rows))
        self.assertTrue(all(row.ac_status == "converged" for row in result.rows))

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_lower_bound_audit(Path("data/54_nodes"))
        text = render_bim_socp_lower_bound_report(result)

        self.assertIn("case54_bim_socp_voltage_lower_bound", text)
        self.assertIn("not a full OPF lower-bound or MISOCP proof", text)


if __name__ == "__main__":
    unittest.main()
