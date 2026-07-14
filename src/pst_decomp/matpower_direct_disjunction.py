from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Sequence

import cvxpy as cp
import numpy as np

from .matpower_acopf import MatpowerACOPFResult, solve_fixed_tap_acopf
from .matpower_bounds import build_matpower_root_bounds
from .matpower_network import MatpowerPSTCase
from .matpower_perspective import build_matpower_direct_disjunction_model
from .parametric_obbt import ParametricOBBTCut


_ADMISSIBLE_INCUMBENT_STATUSES = frozenset({
    "optimal",
    "optimal_inaccurate",
    "user_limit",
})


@dataclass(frozen=True)
class MatpowerDirectDisjunctionResult:
    status: str
    solver_name: str
    solver_status: str
    selected_tap_vector: tuple[int, ...]
    selector_values: tuple[float, ...]
    selector_integrality_residual: float
    selector_encoding: str
    selector_binary_count: int
    cartesian_tap_vector_count: int
    active_path_materialized_tap_vectors: bool
    lower_bound: float
    misocp_objective: float
    ac_upper_bound: float
    relative_gap: float
    model_solve_count: int
    ac_oracle_calls: int
    parametric_obbt_cut_count: int
    active_path_uses_exhaustive_truth: bool
    misocp_runtime_seconds: float
    runtime_seconds: float
    ac_result: MatpowerACOPFResult


def solve_matpower_direct_disjunction(
    study: MatpowerPSTCase,
    *,
    ac_time_limit_seconds: float,
    time_limit_seconds: float = 300.0,
    relative_gap_tolerance: float = 1e-6,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
) -> MatpowerDirectDisjunctionResult:
    misocp_time_limit = float(time_limit_seconds)
    if not math.isfinite(misocp_time_limit) or misocp_time_limit <= 0.0:
        raise ValueError("direct-disjunction time limit must be positive")
    effective_ac_time_limit = float(ac_time_limit_seconds)
    if (
        not math.isfinite(effective_ac_time_limit)
        or effective_ac_time_limit <= 0.0
    ):
        raise ValueError(
            "direct-disjunction AC recovery time limit must be positive"
        )
    if relative_gap_tolerance < 0.0:
        raise ValueError("direct-disjunction gap tolerance must be nonnegative")
    if "GUROBI" not in cp.installed_solvers():
        raise ValueError("GUROBI is required for the direct finite-disjunction MISOCP")
    start = time.perf_counter()
    model = build_matpower_direct_disjunction_model(
        study,
        bounds=build_matpower_root_bounds(study),
        parametric_obbt_cuts=parametric_obbt_cuts,
    )
    solve_start = time.perf_counter()
    model.problem.solve(
        solver="GUROBI",
        verbose=False,
        TimeLimit=misocp_time_limit,
        MIPGap=min(float(relative_gap_tolerance), 1e-9),
        FeasibilityTol=1e-9,
        IntFeasTol=1e-9,
        OptimalityTol=1e-9,
        Presolve=2,
        OutputFlag=0,
    )
    solve_wall = time.perf_counter() - solve_start
    layout = study.selector_layout
    raw_selector = _incumbent_selector_value(model.problem, model.selector)
    selector = _selector_values(raw_selector, layout.width)
    selected_tap = layout.decode(selector)
    ac = solve_fixed_tap_acopf(
        study,
        selected_tap,
        time_limit_seconds=effective_ac_time_limit,
        relative_gap_tolerance=relative_gap_tolerance,
    )
    return _build_result(
        model,
        layout,
        selector,
        selected_tap,
        ac,
        solve_wall,
        time.perf_counter() - start,
    )


def _incumbent_selector_value(problem: cp.Problem, selector_variable):
    status = str(problem.status)
    if status not in _ADMISSIBLE_INCUMBENT_STATUSES:
        raise ValueError(
            "direct finite-disjunction MISOCP has no admissible incumbent; "
            f"solver status={status}"
        )
    try:
        objective = float(problem.value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "direct finite-disjunction MISOCP incumbent objective is invalid; "
            f"solver status={status}"
        ) from exc
    if not math.isfinite(objective):
        raise ValueError(
            "direct finite-disjunction MISOCP incumbent objective is nonfinite; "
            f"solver status={status}"
        )
    raw_selector = selector_variable.value
    if raw_selector is None:
        raise ValueError(
            "direct finite-disjunction MISOCP returned no incumbent selector; "
            f"solver status={status}"
        )
    return raw_selector


def _selector_values(raw_values, expected_width: int) -> tuple[float, ...]:
    if raw_values is None:
        raise ValueError("direct finite-disjunction MISOCP returned no selector")
    values = tuple(float(value) for value in np.asarray(raw_values).ravel())
    if len(values) != expected_width or any(not math.isfinite(value) for value in values):
        raise ValueError("direct finite-disjunction selector is invalid")
    return values


def _solver_lower_bound(problem: cp.Problem) -> float:
    if problem.value is None or not math.isfinite(float(problem.value)):
        raise ValueError(f"direct finite-disjunction MISOCP failed: {problem.status}")
    extra = problem.solver_stats.extra_stats
    candidate = getattr(extra, "ObjBound", problem.value)
    return float(min(float(candidate), float(problem.value)))


def _build_result(model, layout, selector, selected_tap, ac, solve_wall, total_wall):
    objective = float(model.problem.value)
    lower_bound = _solver_lower_bound(model.problem)
    integrality = max(abs(value - round(value)) for value in selector)
    relative_gap = max(0.0, ac.objective - lower_bound) / max(abs(ac.objective), 1.0)
    successful = (
        model.problem.status in {"optimal", "optimal_inaccurate"}
        and integrality <= 1e-7
        and ac.status == "OPTIMAL"
        and lower_bound <= ac.objective + 1e-6
        and ac.max_power_balance_residual_mva <= 1e-6
        and ac.max_limit_violation <= 1e-6
    )
    return MatpowerDirectDisjunctionResult(
        status="PASS" if successful else "PARTIAL",
        solver_name="GUROBI",
        solver_status=str(model.problem.status),
        selected_tap_vector=tuple(selected_tap),
        selector_values=selector,
        selector_integrality_residual=integrality,
        selector_encoding="factorized_per_pst_one_hot",
        selector_binary_count=layout.width,
        cartesian_tap_vector_count=layout.cartesian_point_count,
        active_path_materialized_tap_vectors=False,
        lower_bound=lower_bound,
        misocp_objective=objective,
        ac_upper_bound=ac.objective,
        relative_gap=relative_gap,
        model_solve_count=1,
        ac_oracle_calls=1,
        parametric_obbt_cut_count=model.parametric_obbt_cut_count,
        active_path_uses_exhaustive_truth=False,
        misocp_runtime_seconds=solve_wall,
        runtime_seconds=total_wall,
        ac_result=ac,
    )
