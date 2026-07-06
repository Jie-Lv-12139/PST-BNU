import unittest
from pathlib import Path

from pst_decomp.bim_socp_tap_sweep import (
    render_bim_socp_tap_sweep_report,
    run_case54_bim_socp_tap_sweep,
)


class BIMSOCPTapSweepTests(unittest.TestCase):
    def test_case54_master_tap_sweep_aligns_with_near_ac_best_tap(self):
        result = run_case54_bim_socp_tap_sweep(Path("data/54_nodes"))

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.tap_count, 5)
        self.assertEqual(result.solved_tap_count, result.tap_count)
        self.assertEqual(result.best_tap, 0)
        self.assertEqual(result.near_ac_best_tap, result.best_tap)
        self.assertLessEqual(result.max_power_balance_residual, 1e-8)
        self.assertLessEqual(result.max_soc_violation, 1e-8)

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_tap_sweep(Path("data/54_nodes"))
        text = render_bim_socp_tap_sweep_report(result)

        self.assertIn("case54_bim_socp_master_tap_sweep", text)
        self.assertIn("not a complete mixed-integer OPF proof", text)


if __name__ == "__main__":
    unittest.main()
