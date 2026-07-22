import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import cvxpy as cp

import pst_decomp.matpower_perspective_solver as solver_module
from pst_decomp.matpower_perspective_solver import (
    PerspectiveSolverFailure,
    PerspectiveUserLimit,
    run_perspective_batch,
    solve_perspective_problem,
)


class MatpowerPerspectiveSolverTests(unittest.TestCase):
    def test_clarabel_exception_is_classified_as_solver_failure(self):
        problem = SimpleNamespace(
            solve=Mock(side_effect=cp.error.SolverError("failed")),
        )

        with self.assertRaises(PerspectiveSolverFailure):
            solve_perspective_problem(problem, (), 0.0)

    def test_unsolved_status_is_classified_as_solver_failure(self):
        problem = SimpleNamespace(
            solve=Mock(),
            status="user_limit",
            value=None,
        )

        with self.assertRaises(PerspectiveSolverFailure):
            solve_perspective_problem(problem, (), 0.0)

    def test_ambiguous_user_limit_is_not_misreported_as_wall_time(self):
        problem = SimpleNamespace(
            solve=Mock(),
            status="user_limit",
            value=None,
        )

        with self.assertRaises(PerspectiveUserLimit):
            solve_perspective_problem(problem, (), 0.0, time_limit_seconds=1.0)

    def test_batch_callback_receives_absolute_deadline(self):
        deadlines = []

        def solve_task(task, deadline):
            deadlines.append((task, deadline))
            return "cut"

        with patch.object(
            solver_module.time,
            "perf_counter",
            side_effect=(10.0, 11.0, 12.0),
        ):
            result = run_perspective_batch(
                ("task",),
                solve_task,
                max_wall_seconds=5.0,
            )

        self.assertEqual(deadlines, [("task", 15.0)])
        self.assertEqual(result.solved, ("cut",))

    def test_large_batch_preserves_order_and_returns_immutable_result(self):
        result = run_perspective_batch(
            range(10_000),
            lambda task, _deadline: task * 2,
            max_wall_seconds=None,
        )

        self.assertIsInstance(result.solved, tuple)
        self.assertEqual(result.attempted_problem_count, 10_000)
        self.assertEqual(result.solved, tuple(2 * task for task in range(10_000)))

    def test_solved_problem_returns_audited_primal_dual_gap(self):
        problem = SimpleNamespace(
            solve=Mock(),
            status="optimal",
            value=10.0,
        )
        audit = SimpleNamespace(dual_objective_value=8.5)
        with patch(
            "pst_decomp.matpower_perspective_solver.audit_problem_duals",
            return_value=audit,
        ) as audit_duals:
            primal, dual, gap = solve_perspective_problem(
                problem,
                ("constraint",),
                0.5,
                time_limit_seconds=2.5,
            )

        self.assertEqual((primal, dual, gap), (10.0, 9.0, 1.0))
        audit_duals.assert_called_once_with(["constraint"], 10.0)
        self.assertEqual(problem.solve.call_args.kwargs["time_limit"], 2.5)
        self.assertEqual(
            problem.solve.call_args.kwargs["reduced_tol_gap_rel"],
            1e-6,
        )
        self.assertEqual(
            problem.solve.call_args.kwargs["reduced_tol_feas"],
            1e-6,
        )

    def test_equilibration_profiles_are_forwarded_to_clarabel(self):
        for profile, expected in (
            ("balanced_equilibration", (20, 1e-6, 1e6)),
            ("wide_equilibration", (50, 1e-8, 1e8)),
        ):
            problem = SimpleNamespace(
                solve=Mock(),
                status="optimal",
                value=10.0,
            )
            audit = SimpleNamespace(dual_objective_value=10.0)
            with (
                self.subTest(profile=profile),
                patch(
                    "pst_decomp.matpower_perspective_solver.audit_problem_duals",
                    return_value=audit,
                ),
            ):
                solve_perspective_problem(
                    problem,
                    (),
                    0.0,
                    numerical_profile=profile,
                )
                options = problem.solve.call_args.kwargs
                self.assertEqual(options["equilibrate_max_iter"], expected[0])
                self.assertEqual(options["equilibrate_min_scaling"], expected[1])
                self.assertEqual(options["equilibrate_max_scaling"], expected[2])

    def test_unknown_numerical_profile_is_rejected_before_solve(self):
        problem = SimpleNamespace(solve=Mock())
        with self.assertRaisesRegex(ValueError, "numerical profile"):
            solve_perspective_problem(
                problem,
                (),
                0.0,
                numerical_profile="unknown",
            )
        problem.solve.assert_not_called()

    def test_time_limit_must_be_positive_and_finite(self):
        problem = SimpleNamespace(solve=Mock())
        for invalid in (True, 0.0, -1.0, float("inf"), float("nan"), "bad"):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "time limit"):
                    solve_perspective_problem(
                        problem,
                        (),
                        0.0,
                        time_limit_seconds=invalid,
                    )


if __name__ == "__main__":
    unittest.main()
