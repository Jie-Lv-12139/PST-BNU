from __future__ import annotations

import warnings

import cvxpy as cp

from .ring_socp_duals import audit_problem_duals


SOLVED_STATUSES = frozenset({"optimal", "optimal_inaccurate"})


class PerspectiveSolverFailure(RuntimeError):
    pass


def solve_perspective_problem(
    problem: cp.Problem,
    constraints,
    objective_constant: float,
) -> tuple[float, float, float]:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            problem.solve(
                solver="CLARABEL",
                tol_gap_abs=1e-10,
                tol_gap_rel=1e-10,
                tol_feas=1e-10,
                max_iter=1000,
            )
    except cp.error.SolverError as exc:
        raise PerspectiveSolverFailure("perspective SOCP solver failed") from exc
    if problem.status not in SOLVED_STATUSES or problem.value is None:
        raise PerspectiveSolverFailure(f"perspective SOCP failed: {problem.status}")
    primal = float(problem.value)
    audit = audit_problem_duals(list(constraints), primal)
    dual = audit.dual_objective_value + objective_constant
    return primal, dual, abs(primal - dual)
