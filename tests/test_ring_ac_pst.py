import unittest
from dataclasses import replace

from pst_decomp.ring_ac_pst import (
    RingACCase,
    RingBranch,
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

    def test_meshed_fixed_tap_result_keeps_every_bus_state_and_objective_term(self):
        case = RingACCase(
            branches=(
                RingBranch(0, 1, 0.01, 0.10, True),
                RingBranch(1, 2, 0.015, 0.12),
                RingBranch(2, 3, 0.02, 0.18),
                RingBranch(3, 0, 0.012, 0.11),
                RingBranch(0, 2, 0.018, 0.16),
            ),
            pq_loads=((0.0, 0.0), (0.02, 0.005), (0.015, 0.005), (0.01, 0.0025)),
            tap_values=(-1, 0, 1),
            step_deg=0.2,
            tap_weight=0.0,
            loss_weight=1.0,
            angle_weight=0.1,
            voltage_weight=0.1,
            initial_values=(-0.01, -0.01, -0.01, 0.999, 0.999, 0.999),
        )

        result = solve_ring_fixed_tap(case, -1)

        self.assertEqual(result.status, "converged")
        self.assertEqual(len(result.theta_values), case.bus_count)
        self.assertEqual(len(result.vm_values), case.bus_count)
        expected = (
            case.loss_weight * max(0.0, result.real_loss)
            + case.angle_weight
            * sum(abs(value) for value in result.theta_values[1:])
            / (case.bus_count - 1)
            + case.voltage_weight
            * 0.5
            * max(abs(value * value - 1.0) for value in result.vm_values[1:])
            + 1000.0 * result.max_residual
        )
        self.assertAlmostEqual(result.objective, expected, places=10)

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
