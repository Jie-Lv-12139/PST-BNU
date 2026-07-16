import math
import unittest
from types import SimpleNamespace

from gurobipy import GRB

from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    _apply_global_solve_options,
    _empty_result,
    _status_name,
    solve_fixed_tap_acopf,
)


class MatpowerACOPFSolveOptionsTests(unittest.TestCase):
    def test_bound_focus_and_best_bound_stop_are_applied_together(self):
        params = SimpleNamespace(
            MIPFocus=0,
            OBBT=-1,
            BestBdStop=math.inf,
            Cutoff=math.inf,
            Threads=0,
        )
        model = SimpleNamespace(Params=params)
        options = MatpowerACOPFSolveOptions(
            bound_focus=True,
            best_bound_stop=8013.706668,
            objective_cutoff=8013.706668,
            threads=5,
        )

        _apply_global_solve_options(model, options)

        self.assertEqual(params.MIPFocus, 3)
        self.assertEqual(params.OBBT, 3)
        self.assertEqual(params.BestBdStop, 8013.706668)
        self.assertEqual(params.Cutoff, 8013.706668)
        self.assertEqual(params.Threads, 5)

    def test_default_options_leave_automatic_bound_strategy_unchanged(self):
        params = SimpleNamespace(
            MIPFocus=0,
            OBBT=-1,
            BestBdStop=math.inf,
            Cutoff=math.inf,
            Threads=0,
        )
        model = SimpleNamespace(Params=params)

        _apply_global_solve_options(model, MatpowerACOPFSolveOptions())

        self.assertEqual(params.MIPFocus, 0)
        self.assertEqual(params.OBBT, -1)
        self.assertEqual(params.BestBdStop, math.inf)
        self.assertEqual(params.Cutoff, math.inf)
        self.assertEqual(params.Threads, 0)

    def test_feasibility_focus_and_solution_limit_are_applied(self):
        params = SimpleNamespace(
            MIPFocus=0,
            Heuristics=0.05,
            SolutionLimit=GRB.MAXINT,
        )
        model = SimpleNamespace(Params=params)

        _apply_global_solve_options(
            model,
            MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                solution_limit=1,
            ),
        )

        self.assertEqual(params.MIPFocus, 1)
        self.assertEqual(params.Heuristics, 0.5)
        self.assertEqual(params.SolutionLimit, 1)

    def test_bound_and_feasibility_focus_are_exclusive(self):
        with self.assertRaisesRegex(ValueError, "exclusive"):
            MatpowerACOPFSolveOptions(
                bound_focus=True,
                feasibility_focus=True,
            )

    def test_bound_stop_requires_a_finite_number(self):
        for invalid in (math.inf, -math.inf, math.nan, True, "8013"):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "best-bound stop"):
                    MatpowerACOPFSolveOptions(best_bound_stop=invalid)

    def test_objective_cutoff_requires_a_finite_number(self):
        for invalid in (math.inf, -math.inf, math.nan, True, "8013"):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "objective cutoff"):
                    MatpowerACOPFSolveOptions(objective_cutoff=invalid)

    def test_objective_ceiling_requires_a_finite_number(self):
        for invalid in (math.inf, -math.inf, math.nan, True, "8013"):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "objective ceiling"):
                    MatpowerACOPFSolveOptions(objective_ceiling=invalid)

    def test_bound_focus_requires_a_boolean(self):
        with self.assertRaisesRegex(ValueError, "bound focus"):
            MatpowerACOPFSolveOptions(bound_focus=1)

    def test_threads_require_a_positive_integer(self):
        for invalid in (True, 0, -1, 1.5, "5"):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "threads"):
                    MatpowerACOPFSolveOptions(threads=invalid)

    def test_solution_limit_requires_a_positive_integer(self):
        for invalid in (True, 0, -1, 1.5, "1"):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "solution limit"):
                    MatpowerACOPFSolveOptions(solution_limit=invalid)

    def test_warm_start_requires_finite_positive_voltage_values(self):
        with self.assertRaisesRegex(ValueError, "finite"):
            MatpowerACOPFWarmStart((0.0,), (0.0,), (1.0,), (math.nan,))
        with self.assertRaisesRegex(ValueError, "positive"):
            MatpowerACOPFWarmStart((0.0,), (0.0,), (0.0,), (0.0,))

    def test_solver_rejects_falsey_nonoption_mapping(self):
        study = SimpleNamespace(validate_tap_vector=lambda tap: tuple(tap))

        with self.assertRaisesRegex(ValueError, "solve options"):
            solve_fixed_tap_acopf(study, (0,), solve_options={})

        with self.assertRaisesRegex(ValueError, "warm start"):
            solve_fixed_tap_acopf(study, (0,), warm_start={})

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

    def test_solution_limit_status_is_named_only_when_requested(self):
        self.assertEqual(
            _status_name(
                GRB.SOLUTION_LIMIT,
                1,
                solution_limit_requested=True,
            ),
            "SOLUTION_LIMIT_WITH_SOLUTION",
        )
        self.assertEqual(
            _status_name(
                GRB.SOLUTION_LIMIT,
                0,
                solution_limit_requested=True,
            ),
            "SOLUTION_LIMIT_NO_SOLUTION",
        )

    def test_cutoff_status_is_named_only_for_requested_objective_cutoff(self):
        self.assertEqual(
            _status_name(
                GRB.CUTOFF,
                0,
                objective_cutoff_requested=True,
            ),
            "CUTOFF_PROVEN_NO_BETTER_SOLUTION",
        )
        self.assertEqual(
            _status_name(
                GRB.CUTOFF,
                0,
                objective_cutoff_requested=False,
            ),
            "GUROBI_STATUS_6",
        )

    def test_infeasible_status_distinguishes_objective_ceiling_proof(self):
        self.assertEqual(
            _status_name(
                GRB.INFEASIBLE,
                0,
                objective_ceiling_requested=True,
            ),
            "OBJECTIVE_CEILING_SET_INFEASIBLE",
        )
        self.assertEqual(
            _status_name(
                GRB.INFEASIBLE,
                0,
                objective_ceiling_requested=False,
            ),
            "INFEASIBLE",
        )

    def test_ceiling_certificate_caps_restricted_model_bound(self):
        result = _empty_result(
            "OBJECTIVE_CEILING_SET_INFEASIBLE",
            (1, 1),
            SimpleNamespace(ObjBound=9000.0, Runtime=1.0, Status=GRB.INFEASIBLE),
            lower_bound_floor=8013.0,
            lower_bound_cap=8013.0,
        )

        self.assertEqual(result.lower_bound, 8013.0)


if __name__ == "__main__":
    unittest.main()
