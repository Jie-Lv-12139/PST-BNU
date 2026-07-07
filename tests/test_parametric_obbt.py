import unittest

from pst_decomp.parametric_obbt import (
    LinearParametricRelaxation,
    build_recourse_lower_bound_from_duals,
    build_sample_parametric_obbt_validation,
    generate_parametric_obbt_cut,
    render_parametric_obbt_report,
    solve_parametric_obbt_cut,
    validate_parametric_cut_on_points,
)


class ParametricOBBTTests(unittest.TestCase):
    def _sample_relaxation(self):
        return LinearParametricRelaxation(
            a_matrix=((1.0,), (-1.0,)),
            b_vector=(1.0, -5.0),
            b_matrix=((2.0, -1.0), (1.0, -1.0)),
            variable_names=("z",),
            y_names=("build_a", "build_b"),
        )

    def _feasible_points(self):
        points = []
        for y0 in (0, 1):
            for y1 in (0, 1):
                y = (y0, y1)
                lower = 1.0 - 2.0 * y0 + y1
                upper = 5.0 + y0 - y1
                points.extend(
                    (
                        (y, (lower,)),
                        (y, ((lower + upper) / 2.0,)),
                        (y, (upper,)),
                    )
                )
        return tuple(points)

    def test_lower_and_upper_dual_cuts_have_expected_affine_forms(self):
        relaxation = self._sample_relaxation()

        lower = generate_parametric_obbt_cut(
            relaxation,
            variable_name="z",
            sense="lower",
            dual=(1.0, 0.0),
        )
        upper = generate_parametric_obbt_cut(
            relaxation,
            variable_name="z",
            sense="upper",
            dual=(0.0, 1.0),
        )

        self.assertEqual(lower.bound_coefficients, (-2.0, 1.0))
        self.assertEqual(lower.bound_constant, 1.0)
        self.assertEqual(lower.r_coefficients, (2.0, -1.0))
        self.assertEqual(lower.q_coefficients, (1.0,))
        self.assertEqual(lower.rhs, 1.0)

        self.assertEqual(upper.bound_coefficients, (1.0, -1.0))
        self.assertEqual(upper.bound_constant, 5.0)
        self.assertEqual(upper.r_coefficients, (1.0, -1.0))
        self.assertEqual(upper.q_coefficients, (-1.0,))
        self.assertEqual(upper.rhs, -5.0)

    def test_parametric_obbt_cuts_are_valid_for_all_binary_y_points(self):
        relaxation = self._sample_relaxation()
        lower = generate_parametric_obbt_cut(
            relaxation,
            variable_name="z",
            sense="lower",
            dual=(1.0, 0.0),
        )
        upper = generate_parametric_obbt_cut(
            relaxation,
            variable_name="z",
            sense="upper",
            dual=(0.0, 1.0),
        )

        points = self._feasible_points()

        self.assertTrue(validate_parametric_cut_on_points(lower, points))
        self.assertTrue(validate_parametric_cut_on_points(upper, points))

    def test_parametric_obbt_dual_lp_solver_returns_global_cut(self):
        relaxation = self._sample_relaxation()

        lower = solve_parametric_obbt_cut(
            relaxation,
            variable_name="z",
            sense="lower",
            y_fixed=(1, 0),
        )
        upper = solve_parametric_obbt_cut(
            relaxation,
            variable_name="z",
            sense="upper",
            y_fixed=(1, 0),
        )

        self.assertEqual(lower.bound_coefficients, (-2.0, 1.0))
        self.assertEqual(lower.bound_constant, 1.0)
        self.assertEqual(upper.bound_coefficients, (1.0, -1.0))
        self.assertEqual(upper.bound_constant, 5.0)

    def test_invalid_dual_certificate_is_rejected(self):
        relaxation = self._sample_relaxation()

        with self.assertRaises(ValueError):
            generate_parametric_obbt_cut(
                relaxation,
                variable_name="z",
                sense="lower",
                dual=(0.0, 1.0),
            )

    def test_parametric_obbt_cut_enters_recourse_dual_lower_bound(self):
        relaxation = self._sample_relaxation()
        lower = generate_parametric_obbt_cut(
            relaxation,
            variable_name="z",
            sense="lower",
            dual=(1.0, 0.0),
        )

        recourse_cut = build_recourse_lower_bound_from_duals(
            objective=(1.0,),
            recourse_matrix=(),
            recourse_rhs=(),
            technology_matrix=(),
            parametric_cuts=(lower,),
            recourse_dual=(),
            parametric_dual=(1.0,),
        )

        self.assertEqual(recourse_cut.coefficients, (-2.0, 1.0))
        self.assertEqual(recourse_cut.constant, 1.0)
        self.assertLessEqual(recourse_cut.value((1, 0)), 0.0)
        self.assertLessEqual(recourse_cut.value((0, 1)), 2.0)

    def test_validation_report_records_core_pobbt_evidence(self):
        result = build_sample_parametric_obbt_validation()
        report = render_parametric_obbt_report(result)

        self.assertEqual(result.status, "PASS")
        self.assertIn("parametric_obbt_dual_cut_generation", report)
        self.assertIn("lower_cut_valid_all_y", report)
        self.assertIn("upper_cut_valid_all_y", report)
        self.assertIn("recourse_dual_uses_parametric_cut", report)


if __name__ == "__main__":
    unittest.main()
