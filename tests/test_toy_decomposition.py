import unittest

from pst_decomp.toy import (
    ToyProblem,
    aggregate_cut,
    all_binary_vectors,
    decompose,
    exhaustive_solve,
    parametric_obbt_lower_cut,
    scenario_cut_at,
    validate_cut,
)


class ToyDecompositionTests(unittest.TestCase):
    def test_parametric_obbt_lower_cut_uses_negative_b_coefficients(self):
        cut = parametric_obbt_lower_cut(b=3.0, b_y=(2.0, -1.0))

        self.assertEqual(cut.coefficients, (-2.0, 1.0))
        self.assertEqual(cut.constant, 3.0)

    def test_scenario_cut_is_valid_for_all_binary_y(self):
        problem = ToyProblem.sample()
        incumbent = (1, 0)

        cut = scenario_cut_at(problem.scenarios[0], incumbent)

        for y in all_binary_vectors(problem.num_first_stage):
            self.assertTrue(validate_cut(cut, y, problem.scenario_value(0, y)))

    def test_aggregate_cut_is_valid_for_all_binary_y(self):
        problem = ToyProblem.sample()
        incumbent = (1, 1)
        cuts = tuple(
            scenario_cut_at(scenario, incumbent)
            for scenario in problem.scenarios
        )

        agg = aggregate_cut(cuts, problem.worst_probability_vertex(incumbent))

        for y in all_binary_vectors(problem.num_first_stage):
            self.assertTrue(validate_cut(agg, y, problem.risk_value(y)))

    def test_decomposition_matches_exhaustive_truth(self):
        problem = ToyProblem.sample()
        expected = exhaustive_solve(problem)

        result = decompose(problem)

        self.assertEqual(result.best_y, expected.best_y)
        self.assertAlmostEqual(result.objective, expected.objective)
        self.assertTrue(result.all_cuts_valid)


if __name__ == "__main__":
    unittest.main()
