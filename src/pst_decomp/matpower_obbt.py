from __future__ import annotations

import math
import time
from dataclasses import dataclass
from math import isfinite
from typing import Literal

from cvxpy.error import SolverError

from .matpower_kocuk import (
    MatpowerDualInventoryRow,
    MatpowerKocukNodeResult,
    SOLVED_STATUSES,
    solve_matpower_kocuk_node,
)
from .matpower_network import MatpowerPSTCase
from .parametric_obbt import ParametricOBBTCut
from .spatial_branching import Bounds


@dataclass(frozen=True)
class MatpowerOBBTBoundResult:
    variable_name: str
    variable_index: int
    sense: str
    solver_status: str
    old_bound: float
    candidate_bound: float
    new_bound: float
    improvement: float


@dataclass(frozen=True)
class MatpowerDualOBBTResult:
    variable_name: str
    variable_index: int
    sense: str
    candidate_bound: float
    old_bound: float
    new_bound: float
    improvement: float
    bound_row_count: int
    max_bound_dual_abs: float


@dataclass(frozen=True)
class MatpowerOBBTResult:
    status: str
    bounds: Bounds
    problem_results: tuple[MatpowerOBBTBoundResult, ...]
    dual_results: tuple[MatpowerDualOBBTResult, ...]
    time_limit_reached: bool = False

    @property
    def problem_count(self) -> int:
        return len(self.problem_results)

    @property
    def improved_bound_count(self) -> int:
        return sum(result.improvement > 0.0 for result in self.problem_results)

    @property
    def max_bound_improvement(self) -> float:
        return max((result.improvement for result in self.problem_results), default=0.0)

    @property
    def dual_improved_bound_count(self) -> int:
        return sum(result.improvement > 0.0 for result in self.dual_results)

    @property
    def dual_bound_row_count(self) -> int:
        return sum(result.bound_row_count for result in self.dual_results)

    @property
    def solver_failure_count(self) -> int:
        return sum(
            result.solver_status == "solver_error"
            for result in self.problem_results
        )


@dataclass(frozen=True)
class _SolveRecord:
    variable_name: Literal["cij", "sij"]
    variable_index: int
    sense: Literal["lower", "upper"]
    node: MatpowerKocukNodeResult


def solve_matpower_obbt_bounds(
    study: MatpowerPSTCase,
    tap_vector: tuple[int, ...],
    bounds: Bounds,
    *,
    improvement_tolerance: float = 1e-6,
    use_dual_improvement: bool = True,
    parametric_obbt_cuts: tuple[ParametricOBBTCut, ...] = (),
    branch_indices: tuple[int, ...] | None = None,
    max_wall_seconds: float | None = None,
) -> MatpowerOBBTResult:
    if improvement_tolerance < 0.0:
        raise ValueError("OBBT improvement tolerance must be nonnegative")
    wall_limit = _normalise_wall_limit(max_wall_seconds)
    deadline = time.perf_counter() + wall_limit if wall_limit is not None else None
    taps = study.validate_tap_vector(tap_vector)
    candidate_bounds: Bounds = dict(bounds)
    problem_results: tuple[MatpowerOBBTBoundResult, ...] = ()
    records: tuple[_SolveRecord, ...] = ()
    time_limit_reached = False
    target_branch_indices = _target_branch_indices(study, branch_indices)
    targets = tuple(
        (variable_name, variable_index, sense)
        for variable_name in ("cij", "sij")
        for variable_index in target_branch_indices
        for sense in ("lower", "upper")
    )
    for variable_name, variable_index, sense in targets:
        remaining = _remaining_seconds(deadline)
        if remaining is not None and remaining <= 0.0:
            time_limit_reached = True
            break
        try:
            node = solve_matpower_kocuk_node(
                study,
                taps,
                bounds,
                objective_variable=(variable_name, variable_index),
                objective_sense="min" if sense == "lower" else "max",
                parametric_obbt_cuts=parametric_obbt_cuts,
                time_limit_seconds=remaining,
            )
        except SolverError:
            candidate_bounds, row = _apply_candidate(
                candidate_bounds,
                variable_name,
                variable_index,
                sense,
                float("nan"),
                "solver_error",
                improvement_tolerance,
            )
            problem_results += (row,)
            continue
        candidate = _target_value(node, variable_name, variable_index)
        candidate_bounds, row = _apply_candidate(
            candidate_bounds,
            variable_name,
            variable_index,
            sense,
            candidate,
            node.solver_status,
            improvement_tolerance,
        )
        problem_results += (row,)
        if _is_time_limit_status(node.solver_status):
            time_limit_reached = True
            break
        if node.solver_status in SOLVED_STATUSES and isfinite(candidate):
            records += (_SolveRecord(variable_name, variable_index, sense, node),)

    tightened = candidate_bounds
    dual_results: tuple[MatpowerDualOBBTResult, ...] = ()
    if use_dual_improvement:
        for record in records:
            tightened, dual_row = _apply_dual_candidate(
                record,
                bounds,
                tightened,
                improvement_tolerance,
            )
            dual_results += (dual_row,)
    solver_failed = any(
        result.solver_status == "solver_error" for result in problem_results
    )
    improved = any(result.improvement > 0.0 for result in problem_results)
    dual_improved = any(result.improvement > 0.0 for result in dual_results)
    return MatpowerOBBTResult(
        status=(
            "KOCUK_OBBT_TIME_LIMIT"
            if time_limit_reached
            else "KOCUK_OBBT_PARTIAL_SOLVER_FAILURE"
            if solver_failed
            else "KOCUK_OBBT_WITH_DUAL_IMPROVEMENT"
            if dual_improved
            else "KOCUK_OBBT_TIGHTENED"
            if improved
            else "KOCUK_OBBT_NO_IMPROVEMENT"
        ),
        bounds=tightened,
        problem_results=problem_results,
        dual_results=dual_results,
        time_limit_reached=time_limit_reached,
    )


def _target_branch_indices(
    study: MatpowerPSTCase,
    requested: tuple[int, ...] | None,
) -> tuple[int, ...]:
    active = tuple(
        branch_idx
        for branch_idx, branch in enumerate(study.network.branches)
        if branch.status > 0
    )
    if requested is None:
        return active
    if len(set(requested)) != len(requested):
        raise ValueError("OBBT branch indices must be unique")
    for branch_idx in requested:
        if (
            isinstance(branch_idx, bool)
            or not isinstance(branch_idx, int)
            or branch_idx not in active
        ):
            raise ValueError("OBBT branch index must identify an active branch")
    return requested


def _normalise_wall_limit(value: float | None) -> float | None:
    if value is None:
        return None
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0.0
    ):
        raise ValueError("OBBT wall limit must be finite and positive")
    return float(value)


def _remaining_seconds(deadline: float | None) -> float | None:
    return None if deadline is None else deadline - time.perf_counter()


def _is_time_limit_status(status: str) -> bool:
    return str(status).lower() in {"user_limit", "time_limit", "timelimit"}


def _target_value(node, variable_name: str, variable_index: int) -> float:
    values = node.c_values if variable_name == "cij" else node.s_values
    return float(values[variable_index]) if values else float("nan")


def _apply_candidate(
    bounds: Bounds,
    variable_name: str,
    variable_index: int,
    sense: str,
    candidate: float,
    solver_status: str,
    tolerance: float,
) -> tuple[Bounds, MatpowerOBBTBoundResult]:
    key = f"{variable_name}_{variable_index}"
    lower, upper = bounds[key]
    old = lower if sense == "lower" else upper
    if solver_status not in SOLVED_STATUSES or not isfinite(candidate):
        return bounds, MatpowerOBBTBoundResult(
            variable_name, variable_index, sense, solver_status,
            old, old, old, 0.0,
        )
    safe = min(max(float(candidate), lower), upper)
    improvement = safe - lower if sense == "lower" else upper - safe
    improvement = max(0.0, improvement)
    new_value = safe if improvement > tolerance else old
    new_interval = (new_value, upper) if sense == "lower" else (lower, new_value)
    return (
        {**bounds, key: new_interval},
        MatpowerOBBTBoundResult(
            variable_name,
            variable_index,
            sense,
            solver_status,
            old,
            safe,
            new_value,
            improvement if improvement > tolerance else 0.0,
        ),
    )


def _box_rows(node: MatpowerKocukNodeResult) -> tuple[MatpowerDualInventoryRow, ...]:
    return tuple(
        row
        for row in node.constraint_inventory
        if row.category == "box_bound" and _box_row_parts(row.row_id) is not None
    )


def _box_row_parts(row_id: str) -> tuple[str, int, str] | None:
    parts = row_id.split("_")
    if len(parts) != 4 or parts[1] != "branch" or parts[3] not in {"lower", "upper"}:
        return None
    variable_name = {"c": "cij", "s": "sij"}.get(parts[0])
    if variable_name is None:
        return None
    try:
        return variable_name, int(parts[2]), parts[3]
    except ValueError:
        return None


def _bound_value(bounds: Bounds, row_id: str) -> float:
    parts = _box_row_parts(row_id)
    if parts is None:
        raise ValueError(f"unsupported OBBT box row: {row_id}")
    variable_name, index, sense = parts
    interval = bounds[f"{variable_name}_{index}"]
    return interval[0] if sense == "lower" else interval[1]


def _bound_coefficient(row: MatpowerDualInventoryRow, bounds: Bounds) -> float:
    old_bound = _bound_value(bounds, row.row_id)
    if abs(old_bound) > 1e-12:
        return row.dual_objective_contribution / old_bound
    parts = _box_row_parts(row.row_id)
    if parts is None:
        return 0.0
    return row.max_dual_abs if parts[2] == "lower" else -row.max_dual_abs


def _apply_dual_candidate(
    record: _SolveRecord,
    original_bounds: Bounds,
    tightened_bounds: Bounds,
    tolerance: float,
) -> tuple[Bounds, MatpowerDualOBBTResult]:
    rows = _box_rows(record.node)
    original_contribution = sum(row.dual_objective_contribution for row in rows)
    constant = record.node.dual_objective_value - original_contribution
    updated_contribution = sum(
        _bound_coefficient(row, original_bounds) * _bound_value(tightened_bounds, row.row_id)
        for row in rows
    )
    dual_objective = constant + updated_contribution
    candidate = dual_objective if record.sense == "lower" else -dual_objective
    new_bounds, applied = _apply_candidate(
        tightened_bounds,
        record.variable_name,
        record.variable_index,
        record.sense,
        candidate,
        record.node.solver_status,
        tolerance,
    )
    return new_bounds, MatpowerDualOBBTResult(
        variable_name=record.variable_name,
        variable_index=record.variable_index,
        sense=record.sense,
        candidate_bound=candidate,
        old_bound=applied.old_bound,
        new_bound=applied.new_bound,
        improvement=applied.improvement,
        bound_row_count=len(rows),
        max_bound_dual_abs=max((row.max_dual_abs for row in rows), default=0.0),
    )
