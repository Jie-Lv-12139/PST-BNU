from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from .ring_ac_pst import RingACCase
from .ring_socp_node import SOLVED_STATUSES, solve_ring_socp_node
from .spatial_branching import Bounds


@dataclass(frozen=True)
class RingOBBTBoundResult:
    variable_name: str
    variable_index: int
    sense: str
    solver_status: str
    old_bound: float
    candidate_bound: float
    new_bound: float
    improvement: float


@dataclass(frozen=True)
class RingOBBTResult:
    status: str
    source: str
    bounds: Bounds
    problem_results: tuple[RingOBBTBoundResult, ...]

    @property
    def problem_count(self) -> int:
        return len(self.problem_results)

    @property
    def improved_bound_count(self) -> int:
        return sum(1 for result in self.problem_results if result.improvement > 0.0)

    @property
    def max_bound_improvement(self) -> float:
        return max((result.improvement for result in self.problem_results), default=0.0)


def _target_value(node, variable_name: str, variable_index: int) -> float:
    if variable_name == "cij":
        return float(node.c_values[variable_index])
    if variable_name == "sij":
        return float(node.s_values[variable_index])
    raise ValueError("variable_name must be 'cij' or 'sij'")


def _apply_bound(
    bounds: Bounds,
    *,
    variable_name: str,
    variable_index: int,
    sense: str,
    candidate: float,
    improvement_tolerance: float,
) -> tuple[Bounds, RingOBBTBoundResult]:
    key = f"{variable_name}_{variable_index}"
    lo, hi = bounds[key]
    if sense == "lower":
        old = lo
        safe_candidate = min(max(candidate, lo), hi)
        improvement = max(0.0, safe_candidate - lo)
        new_lo = safe_candidate if improvement > improvement_tolerance else lo
        new_bounds = {**bounds, key: (new_lo, hi)}
        return new_bounds, RingOBBTBoundResult(
            variable_name,
            variable_index,
            sense,
            "optimal",
            old,
            safe_candidate,
            new_lo,
            improvement if improvement > improvement_tolerance else 0.0,
        )
    if sense == "upper":
        old = hi
        safe_candidate = min(max(candidate, lo), hi)
        improvement = max(0.0, hi - safe_candidate)
        new_hi = safe_candidate if improvement > improvement_tolerance else hi
        new_bounds = {**bounds, key: (lo, new_hi)}
        return new_bounds, RingOBBTBoundResult(
            variable_name,
            variable_index,
            sense,
            "optimal",
            old,
            safe_candidate,
            new_hi,
            improvement if improvement > improvement_tolerance else 0.0,
        )
    raise ValueError("sense must be 'lower' or 'upper'")


def _unchanged_result(
    bounds: Bounds,
    *,
    variable_name: str,
    variable_index: int,
    sense: str,
    solver_status: str,
) -> RingOBBTBoundResult:
    key = f"{variable_name}_{variable_index}"
    lo, hi = bounds[key]
    old = lo if sense == "lower" else hi
    return RingOBBTBoundResult(
        variable_name,
        variable_index,
        sense,
        solver_status,
        old,
        old,
        old,
        0.0,
    )


def solve_ring_obbt_bounds(
    case: RingACCase,
    tap: int,
    bounds: Bounds,
    *,
    improvement_tolerance: float = 1e-3,
) -> RingOBBTResult:
    updated: Bounds = dict(bounds)
    problem_results: tuple[RingOBBTBoundResult, ...] = ()
    candidate_updates: dict[str, tuple[float, float]] = dict(bounds)
    for variable_name in ("cij", "sij"):
        for variable_index in range(case.branch_count):
            for sense in ("lower", "upper"):
                objective_sense = "min" if sense == "lower" else "max"
                node = solve_ring_socp_node(
                    case,
                    tap,
                    bounds,
                    objective_variable=(variable_name, variable_index),
                    objective_sense=objective_sense,
                )
                if node.solver_status not in SOLVED_STATUSES:
                    problem_results = problem_results + (
                        _unchanged_result(
                            bounds,
                            variable_name=variable_name,
                            variable_index=variable_index,
                            sense=sense,
                            solver_status=node.solver_status,
                        ),
                    )
                    continue
                candidate = _target_value(node, variable_name, variable_index)
                if not isfinite(candidate):
                    problem_results = problem_results + (
                        _unchanged_result(
                            bounds,
                            variable_name=variable_name,
                            variable_index=variable_index,
                            sense=sense,
                            solver_status="nonfinite",
                        ),
                    )
                    continue
                candidate_updates, result = _apply_bound(
                    candidate_updates,
                    variable_name=variable_name,
                    variable_index=variable_index,
                    sense=sense,
                    candidate=candidate,
                    improvement_tolerance=improvement_tolerance,
                )
                problem_results = problem_results + (
                    RingOBBTBoundResult(
                        result.variable_name,
                        result.variable_index,
                        result.sense,
                        node.solver_status,
                        result.old_bound,
                        result.candidate_bound,
                        result.new_bound,
                        result.improvement,
                    ),
                )
    updated = candidate_updates
    improved = any(result.improvement > 0.0 for result in problem_results)
    return RingOBBTResult(
        status=(
            "KOCUK_OBBT_BOUNDS_TIGHTENED"
            if improved
            else "KOCUK_OBBT_NO_BOUND_IMPROVEMENT"
        ),
        source="kocuk_3_8_optimization_based_bound_tightening",
        bounds=updated,
        problem_results=problem_results,
    )
