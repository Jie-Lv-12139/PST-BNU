import unittest

from pst_decomp.ac_pf import (
    TwoBusCase,
    enumerate_ac_taps,
    optimize_ac_taps,
    solve_fixed_tap_ac,
)


class ACPFTapTests(unittest.TestCase):
    def test_fixed_tap_ac_power_flow_converges(self):
        case = TwoBusCase.sample()

        result = solve_fixed_tap_ac(case, tap=0)

        self.assertEqual(result.status, "converged")
        self.assertLess(result.max_residual, 1e-7)
        self.assertGreater(result.vm_pq, 0.9)
        self.assertLess(result.vm_pq, 1.1)

    def test_tap_optimization_matches_exhaustive_enumeration(self):
        case = TwoBusCase.sample()

        expected = min(
            (item for item in enumerate_ac_taps(case) if item.status == "converged"),
            key=lambda item: (item.objective, item.tap),
        )
        result = optimize_ac_taps(case)

        self.assertEqual(result.status, "optimal")
        self.assertEqual(result.best_tap, expected.tap)
        self.assertAlmostEqual(result.objective, expected.objective)

    def test_sample_selects_nonzero_tap_and_reduces_angle_metric(self):
        case = TwoBusCase.sample()

        base = solve_fixed_tap_ac(case, tap=0)
        optimized = optimize_ac_taps(case)

        self.assertNotEqual(optimized.best_tap, 0)
        self.assertLess(abs(optimized.theta_pq), abs(base.theta_pq))

    def test_hard_case_reports_non_convergence(self):
        case = TwoBusCase.sample(p_load=3.0, q_load=1.5)

        result = solve_fixed_tap_ac(case, tap=0, max_iterations=8)

        self.assertNotEqual(result.status, "converged")
        self.assertGreater(result.max_residual, 1e-5)


if __name__ == "__main__":
    unittest.main()
