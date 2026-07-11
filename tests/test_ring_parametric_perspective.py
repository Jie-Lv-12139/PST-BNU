import unittest

from pst_decomp.meshed_topology_gate import build_chorded_mesh_case
from pst_decomp.ring_parametric_perspective import (
    build_ring_perspective_obbt_pool,
    build_ring_perspective_root_floor,
    solve_ring_perspective_obbt_cut,
    solve_ring_perspective_recourse_cut,
    solve_ring_perspective_value,
)


class RingParametricPerspectiveTests(unittest.TestCase):
    def test_fractional_anchor_dual_cut_is_valid_at_every_discrete_tap(self):
        case = build_chorded_mesh_case()
        anchor = tuple(1.0 / len(case.tap_values) for _ in case.tap_values)

        cut = solve_ring_perspective_recourse_cut(case, anchor)
        discrete_values = tuple(
            solve_ring_perspective_value(
                case,
                tuple(1.0 if idx == tap_idx else 0.0 for idx in range(len(case.tap_values))),
            )
            for tap_idx in range(len(case.tap_values))
        )

        self.assertIn(cut.solver_status, {"optimal", "optimal_inaccurate"})
        self.assertLessEqual(cut.dual_objective_gap, 1e-7)
        self.assertAlmostEqual(cut.value(anchor), cut.dual_objective, places=7)
        self.assertTrue(
            all(
                cut.value(
                    tuple(
                        1.0 if idx == tap_idx else 0.0
                        for idx in range(len(case.tap_values))
                    )
                )
                <= value + 1e-7
                for tap_idx, value in enumerate(discrete_values)
            )
        )
        self.assertTrue(all(cut.value_at_tap(idx) > 0.0 for idx in range(3)))

    def test_solver_backed_pobbt_bounds_are_global_on_one_hot_taps(self):
        case = build_chorded_mesh_case()
        anchor = tuple(1.0 / len(case.tap_values) for _ in case.tap_values)
        lower = solve_ring_perspective_obbt_cut(
            case,
            anchor,
            variable_name="sij_0",
            sense="lower",
        )
        upper = solve_ring_perspective_obbt_cut(
            case,
            anchor,
            variable_name="sij_0",
            sense="upper",
        )

        for tap_idx in range(len(case.tap_values)):
            y = tuple(
                1.0 if idx == tap_idx else 0.0
                for idx in range(len(case.tap_values))
            )
            primal_lower = solve_ring_perspective_value(
                case,
                y,
                variable_name="sij_0",
                sense="lower",
            )
            primal_upper = solve_ring_perspective_value(
                case,
                y,
                variable_name="sij_0",
                sense="upper",
            )
            self.assertLessEqual(lower.bound_value(y), primal_lower + 1e-7)
            self.assertGreaterEqual(upper.bound_value(y), primal_upper - 1e-7)

        self.assertIn("perspective_socp_dual", lower.source_dual_status)
        self.assertIn("perspective_socp_dual", upper.source_dual_status)

    def test_core_point_cut_pool_produces_positive_global_master_floor(self):
        result = build_ring_perspective_root_floor(build_chorded_mesh_case())

        self.assertIn(result.status, {"PASS", "PASS_WITH_SOLVER_WARNING"})
        self.assertGreaterEqual(result.solver_warning_count, 0)
        self.assertEqual(result.cut_count, 4)
        self.assertGreater(result.floor_value, 0.0)
        self.assertTrue(all(value >= result.floor_value for value in result.tap_values))
        self.assertLessEqual(result.max_dual_objective_gap, 1e-7)

    def test_selective_pobbt_pool_covers_both_pst_branch_coordinates(self):
        result = build_ring_perspective_obbt_pool(build_chorded_mesh_case())

        self.assertIn(result.status, {"PASS", "PASS_WITH_SOLVER_WARNING"})
        self.assertEqual(result.variable_names, ("cij_1", "sij_1"))
        self.assertEqual(result.anchor_count, 4)
        self.assertEqual(len(result.cuts), 16)
        self.assertEqual(
            {(cut.variable_name, cut.sense) for cut in result.cuts},
            {
                ("cij_1", "lower"),
                ("cij_1", "upper"),
                ("sij_1", "lower"),
                ("sij_1", "upper"),
            },
        )


if __name__ == "__main__":
    unittest.main()
