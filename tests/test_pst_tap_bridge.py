import unittest

from pst_decomp.pst_toy import (
    PSTTapProblem,
    enumerate_taps,
    optimize_taps,
    solve_fixed_tap,
)


class PSTTapBridgeTests(unittest.TestCase):
    def test_fixed_tap_subproblem_hits_target_transfer(self):
        problem = PSTTapProblem.sample()

        result = solve_fixed_tap(problem, tap=-6)

        self.assertEqual(result.status, "feasible")
        self.assertAlmostEqual(result.power_flow, problem.p_target)
        self.assertAlmostEqual(result.residual, 0.0)

    def test_master_optimization_matches_exhaustive_enumeration(self):
        problem = PSTTapProblem.sample()

        expected = min(
            (item for item in enumerate_taps(problem) if item.status == "feasible"),
            key=lambda item: (item.objective, item.tap),
        )
        result = optimize_taps(problem)

        self.assertEqual(result.status, "optimal")
        self.assertEqual(result.best_tap, expected.tap)
        self.assertAlmostEqual(result.objective, expected.objective)

    def test_sample_selects_nonzero_relieving_tap(self):
        result = optimize_taps(PSTTapProblem.sample())

        self.assertEqual(result.best_tap, -6)
        self.assertLess(abs(result.angle_delta), 0.12)

    def test_infeasible_transfer_target_is_reported(self):
        problem = PSTTapProblem.sample(p_target=1.5)

        result = solve_fixed_tap(problem, tap=0)

        self.assertEqual(result.status, "infeasible")
        self.assertGreater(result.residual, 0.0)


if __name__ == "__main__":
    unittest.main()
