import unittest
from pathlib import Path

from pst_decomp.bim_socp_feasibility import (
    render_bim_socp_feasibility_report,
    solve_case54_fixed_tap_bim_socp,
)


class BIMSOCPFeasibilityTests(unittest.TestCase):
    def test_case54_fixed_tap_solves_power_balance_and_edge_soc(self):
        result = solve_case54_fixed_tap_bim_socp(Path("data/54_nodes"), tap=0)

        self.assertEqual(result.status, "PASS")
        self.assertIn(result.solver_status, {"optimal", "optimal_inaccurate"})
        self.assertEqual(result.node_count, 54)
        self.assertEqual(result.branch_count, 61)
        self.assertLessEqual(result.max_power_balance_residual, 1e-8)
        self.assertLessEqual(result.max_soc_violation, 1e-8)
        self.assertGreaterEqual(result.v_sq_min, 0.81)
        self.assertLessEqual(result.v_sq_max, 1.21)

    def test_report_names_scope_and_limitation(self):
        result = solve_case54_fixed_tap_bim_socp(Path("data/54_nodes"), tap=0)
        text = render_bim_socp_feasibility_report(result)

        self.assertIn("case54_fixed_tap_bim_socp_feasibility", text)
        self.assertIn("not a complete OPF lower-bound proof", text)


if __name__ == "__main__":
    unittest.main()
