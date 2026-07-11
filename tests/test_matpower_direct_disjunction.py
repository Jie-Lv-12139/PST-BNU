import unittest

from pst_decomp.matpower_bounds import build_matpower_root_bounds
from pst_decomp.matpower_direct_disjunction import solve_matpower_direct_disjunction
from pst_decomp.matpower_kocuk import solve_matpower_kocuk_node
from pst_decomp.pglib_case5_benchmark import build_case5_publication_study


class MatpowerDirectDisjunctionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = build_case5_publication_study(tap_values=(-2, 0, 2))
        cls.direct = solve_matpower_direct_disjunction(cls.study)
        bounds = build_matpower_root_bounds(cls.study)
        cls.fixed = tuple(
            solve_matpower_kocuk_node(cls.study, tap_vector, bounds)
            for tap_vector in cls.study.tap_vectors()
        )

    def test_one_misocp_matches_fixed_tap_root_truth(self):
        fixed_best = min(self.fixed, key=lambda row: row.lower_bound)

        self.assertEqual(self.direct.status, "PASS")
        self.assertEqual(self.direct.solver_name, "GUROBI")
        self.assertEqual(self.direct.model_solve_count, 1)
        self.assertEqual(self.direct.ac_oracle_calls, 1)
        self.assertFalse(self.direct.active_path_uses_exhaustive_truth)
        self.assertEqual(
            sum(value >= 0.5 for value in self.direct.selector_values),
            1,
        )
        self.assertEqual(self.direct.selected_tap_vector, fixed_best.tap_vector)
        self.assertAlmostEqual(
            self.direct.lower_bound,
            fixed_best.lower_bound,
            delta=2e-4,
        )
        self.assertGreaterEqual(
            self.direct.ac_upper_bound,
            self.direct.lower_bound - 1e-6,
        )

    def test_selector_and_selected_ac_solution_are_independently_audited(self):
        tap_vectors = self.study.tap_vectors()
        selected_index = tap_vectors.index(self.direct.selected_tap_vector)

        self.assertLessEqual(self.direct.selector_integrality_residual, 1e-7)
        self.assertGreaterEqual(self.direct.selector_values[selected_index], 1.0 - 1e-7)
        self.assertEqual(self.direct.ac_result.tap_vector, self.direct.selected_tap_vector)
        self.assertLessEqual(self.direct.ac_result.max_power_balance_residual_mva, 1e-6)
        self.assertLessEqual(self.direct.ac_result.max_limit_violation, 1e-6)

    def test_invalid_time_limit_fails_fast(self):
        with self.assertRaisesRegex(ValueError, "time limit"):
            solve_matpower_direct_disjunction(self.study, time_limit_seconds=0.0)


if __name__ == "__main__":
    unittest.main()
