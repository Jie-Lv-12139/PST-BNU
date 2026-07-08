import unittest
from dataclasses import replace

from pst_decomp.ring_ac_pst import (
    RingACCase,
    optimize_ring_pst_tap,
    render_ring_ac_pst_report,
    solve_ring_fixed_tap,
)


class RingACPSTTests(unittest.TestCase):
    def test_ring_case_selects_nonzero_tap(self):
        case = RingACCase.sample()
        result = optimize_ring_pst_tap(case)

        zero = next(item for item in result.candidates if item.tap == 0)

        self.assertEqual(result.status, "optimal")
        self.assertEqual(case.tap_weight, 0.0)
        self.assertEqual(case.branch_count, 3)
        self.assertEqual(case.bus_count, 3)
        self.assertEqual(result.best_tap, -1)
        self.assertNotEqual(result.best_tap, 0)
        self.assertLess(result.objective, zero.objective)
        self.assertLessEqual(result.max_residual, 1e-8)
        self.assertTrue(all(item.status == "converged" for item in result.candidates))

    def test_ring_fixed_tap_objective_has_no_tap_cost(self):
        case = RingACCase.sample()
        weighted_case = replace(case, tap_weight=99.0)

        no_cost = solve_ring_fixed_tap(case, -1)
        weighted = solve_ring_fixed_tap(weighted_case, -1)

        self.assertAlmostEqual(no_cost.objective, weighted.objective, places=10)

    def test_report_names_ring_and_nonzero_scope(self):
        result = optimize_ring_pst_tap(RingACCase.sample())
        text = render_ring_ac_pst_report(result)

        self.assertIn("small_ring_ac_pst_nonzero_tap", text)
        self.assertIn("Status: PASS", text)
        self.assertIn("ring network", text)
        self.assertIn("best_tap: `-1`", text)
        self.assertIn("zero_tap_objective", text)


if __name__ == "__main__":
    unittest.main()
