import unittest

from pst_decomp.ring_ac_pst import (
    RingACCase,
    optimize_ring_pst_tap,
    render_ring_ac_pst_report,
)


class RingACPSTTests(unittest.TestCase):
    def test_ring_case_selects_nonzero_tap(self):
        case = RingACCase.sample()
        result = optimize_ring_pst_tap(case)

        zero = next(item for item in result.candidates if item.tap == 0)

        self.assertEqual(result.status, "optimal")
        self.assertEqual(case.branch_count, 3)
        self.assertEqual(case.bus_count, 3)
        self.assertEqual(result.best_tap, -1)
        self.assertNotEqual(result.best_tap, 0)
        self.assertLess(result.objective, zero.objective)
        self.assertLessEqual(result.max_residual, 1e-8)
        self.assertTrue(all(item.status == "converged" for item in result.candidates))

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
