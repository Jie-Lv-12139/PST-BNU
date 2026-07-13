import math
import unittest
from types import SimpleNamespace

from gurobipy import GRB

from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    _apply_global_solve_options,
    _status_name,
    solve_fixed_tap_acopf,
)


class MatpowerACOPFSolveOptionsTests(unittest.TestCase):
    def test_bound_focus_and_best_bound_stop_are_applied_together(self):
        params = SimpleNamespace(MIPFocus=0, OBBT=-1, BestBdStop=math.inf)
        model = SimpleNamespace(Params=params)
        options = MatpowerACOPFSolveOptions(
            bound_focus=True,
            best_bound_stop=8013.706668,
        )

        _apply_global_solve_options(model, options)

        self.assertEqual(params.MIPFocus, 3)
        self.assertEqual(params.OBBT, 3)
        self.assertEqual(params.BestBdStop, 8013.706668)

    def test_default_options_leave_automatic_bound_strategy_unchanged(self):
        params = SimpleNamespace(MIPFocus=0, OBBT=-1, BestBdStop=math.inf)
        model = SimpleNamespace(Params=params)

        _apply_global_solve_options(model, MatpowerACOPFSolveOptions())

        self.assertEqual(params.MIPFocus, 0)
        self.assertEqual(params.OBBT, -1)
        self.assertEqual(params.BestBdStop, math.inf)

    def test_bound_stop_requires_a_finite_number(self):
        for invalid in (math.inf, -math.inf, math.nan, True, "8013"):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "best-bound stop"):
                    MatpowerACOPFSolveOptions(best_bound_stop=invalid)

    def test_bound_focus_requires_a_boolean(self):
        with self.assertRaisesRegex(ValueError, "bound focus"):
            MatpowerACOPFSolveOptions(bound_focus=1)

    def test_solver_rejects_falsey_nonoption_mapping(self):
        study = SimpleNamespace(validate_tap_vector=lambda tap: tuple(tap))

        with self.assertRaisesRegex(ValueError, "solve options"):
            solve_fixed_tap_acopf(study, (0,), solve_options={})

    def test_user_object_limit_is_named_only_for_requested_bound_stop(self):
        self.assertEqual(
            _status_name(
                GRB.USER_OBJ_LIMIT,
                1,
                bound_target_requested=True,
            ),
            "BOUND_TARGET_REACHED_WITH_SOLUTION",
        )
        self.assertEqual(
            _status_name(
                GRB.USER_OBJ_LIMIT,
                0,
                bound_target_requested=True,
            ),
            "BOUND_TARGET_REACHED_NO_SOLUTION",
        )
        self.assertEqual(
            _status_name(
                GRB.USER_OBJ_LIMIT,
                1,
                bound_target_requested=False,
            ),
            "GUROBI_STATUS_15",
        )


if __name__ == "__main__":
    unittest.main()
