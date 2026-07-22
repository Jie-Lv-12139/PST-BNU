from __future__ import annotations

import math
import time
import warnings
from dataclasses import dataclass
from typing import Callable, Generic, Iterable, TypeVar

import cvxpy as cp

from .ring_socp_duals import audit_problem_duals


SOLVED_STATUSES = frozenset({"optimal", "optimal_inaccurate"})
PERSPECTIVE_NUMERICAL_PROFILES = frozenset({
    "default",
    "balanced_equilibration",
    "wide_equilibration",
})


class PerspectiveSolverFailure(RuntimeError):
    pass


class PerspectiveTimeLimit(PerspectiveSolverFailure):
    pass


class PerspectiveUserLimit(PerspectiveSolverFailure):
    pass


Task = TypeVar("Task")
Solved = TypeVar("Solved")


@dataclass(frozen=True)
class PerspectiveBatchResult(Generic[Solved]):
    solved: tuple[Solved, ...]
    attempted_problem_count: int
    solver_failure_count: int
    time_limit_reached: bool
    wall_seconds: float


def run_perspective_batch(
    tasks: Iterable[Task],
    solve_task: Callable[[Task, float | None], Solved],
    *,
    max_wall_seconds: float | None,
) -> PerspectiveBatchResult[Solved]:
    start = time.perf_counter()
    wall_limit = normalise_perspective_time_limit(max_wall_seconds)
    deadline = start + wall_limit if wall_limit is not None else None
    solved: list[Solved] = []
    attempted = 0
    failures = 0
    limited = False
    for task in tasks:
        remaining = deadline - time.perf_counter() if deadline is not None else None
        if remaining is not None and remaining <= 0.0:
            limited = True
            break
        attempted += 1
        try:
            solved.append(solve_task(task, deadline))
        except PerspectiveTimeLimit:
            limited = True
            break
        except PerspectiveSolverFailure:
            failures += 1
    return PerspectiveBatchResult(
        solved=tuple(solved),
        attempted_problem_count=attempted,
        solver_failure_count=failures,
        time_limit_reached=limited,
        wall_seconds=time.perf_counter() - start,
    )


def solve_perspective_problem(
    problem: cp.Problem,
    constraints,
    objective_constant: float,
    *,
    time_limit_seconds: float | None = None,
    numerical_profile: str = "default",
) -> tuple[float, float, float]:
    time_limit = normalise_perspective_time_limit(time_limit_seconds)
    if numerical_profile not in PERSPECTIVE_NUMERICAL_PROFILES:
        raise ValueError("unknown perspective numerical profile")
    solve_options = {
        "solver": "CLARABEL",
        "tol_gap_abs": 1e-10,
        "tol_gap_rel": 1e-10,
        "tol_feas": 1e-10,
        "reduced_tol_gap_abs": 1e-4,
        "reduced_tol_gap_rel": 1e-6,
        "reduced_tol_feas": 1e-6,
        "reduced_tol_infeas_rel": 1e-6,
        "reduced_tol_ktratio": 1e-6,
        "max_iter": 1000,
    }
    if numerical_profile == "balanced_equilibration":
        solve_options.update({
            "equilibrate_max_iter": 20,
            "equilibrate_min_scaling": 1e-6,
            "equilibrate_max_scaling": 1e6,
        })
    elif numerical_profile == "wide_equilibration":
        solve_options.update({
            "equilibrate_max_iter": 50,
            "equilibrate_min_scaling": 1e-8,
            "equilibrate_max_scaling": 1e8,
        })
    if time_limit is not None:
        solve_options["time_limit"] = time_limit
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            problem.solve(**solve_options)
    except cp.error.SolverError as exc:
        raise PerspectiveSolverFailure("perspective SOCP solver failed") from exc
    if problem.status == "user_limit":
        raise PerspectiveUserLimit("perspective SOCP reached an ambiguous user limit")
    if problem.status not in SOLVED_STATUSES or problem.value is None:
        raise PerspectiveSolverFailure(f"perspective SOCP failed: {problem.status}")
    primal = float(problem.value)
    audit = audit_problem_duals(list(constraints), primal)
    dual = audit.dual_objective_value + objective_constant
    return primal, dual, abs(primal - dual)


def normalise_perspective_time_limit(value) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("perspective solver time limit must be finite and positive")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "perspective solver time limit must be finite and positive"
        ) from exc
    if not math.isfinite(result) or result <= 0.0:
        raise ValueError("perspective solver time limit must be finite and positive")
    return result
