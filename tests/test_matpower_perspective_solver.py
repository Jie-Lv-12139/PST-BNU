import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import cvxpy as cp

from pst_decomp.matpower_perspective_solver import (
    PerspectiveSolverFailure,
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
            )

        self.assertEqual((primal, dual, gap), (10.0, 9.0, 1.0))
        audit_duals.assert_called_once_with(["constraint"], 10.0)


if __name__ == "__main__":
    unittest.main()
