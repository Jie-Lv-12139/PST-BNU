from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from .ring_ac_pst import RingACCase
from .parametric_obbt import ParametricOBBTCut
from .ring_socp_node import RawConstraintInventoryRow, RingSOCPNodeResult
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
class RingOBBTDualImprovement:
    variable_name: str
    variable_index: int
    sense: str
    solver_status: str
    pi_constant: float
    dual_candidate_bound: float
    old_bound: float
    new_bound: float
    improvement: float
    bound_row_count: int
    max_bound_dual_abs: float


@dataclass(frozen=True)
class RingOBBTResult:
    status: str
    source: str
    bounds: Bounds
    problem_results: tuple[RingOBBTBoundResult, ...]
    dual_improvement_status: str = "DISABLED"
    dual_improvements: tuple[RingOBBTDualImprovement, ...] = ()

    @property
    def problem_count(self) -> int:
        return len(self.problem_results)

    @property
    def improved_bound_count(self) -> int:
        return sum(1 for result in self.problem_results if result.improvement > 0.0)

    @property
    def max_bound_improvement(self) -> float:
        return max((result.improvement for result in self.problem_results), default=0.0)

    @property
    def dual_improved_bound_count(self) -> int:
        return sum(1 for result in self.dual_improvements if result.improvement > 0.0)

    @property
    def max_dual_bound_improvement(self) -> float:
        return max((result.improvement for result in self.dual_improvements), default=0.0)

    @property
    def dual_bound_row_count(self) -> int:
        return sum(result.bound_row_count for result in self.dual_improvements)

    @property
    def max_bound_dual_abs(self) -> float:
        return max((result.max_bound_dual_abs for result in self.dual_improvements), default=0.0)


@dataclass(frozen=True)
class _RingOBBTSolveRecord:
    variable_name: str
    variable_index: int
    sense: str
    node: RingSOCPNodeResult


def _target_value(node, variable_name: str, variable_index: int) -> float:
    if variable_name == "cij":
        return float(node.c_values[variable_index])
    if variable_name == "sij":
        return float(node.s_values[variable_index])
    raise ValueError("variable_name must be 'cij' or 'sij'")


def _box_row_parts(row_id: str) -> tuple[str, int, str] | None:
    parts = row_id.split("_")
    if len(parts) != 4 or parts[1] != "branch":
        return None
    variable_name = {"c": "cij", "s": "sij"}.get(parts[0])
    if variable_name is None or parts[3] not in {"lower", "upper"}:
        return None
    try:
        variable_index = int(parts[2])
    except ValueError:
        return None
    return variable_name, variable_index, parts[3]


def _cs_box_bound_rows(
    node: RingSOCPNodeResult,
) -> tuple[RawConstraintInventoryRow, ...]:
    return tuple(
        row
        for row in node.raw_constraint_inventory_rows
        if row.category == "box_bound"
        and _box_row_parts(row.row_id) is not None
        and row.dual_entry_count > 0
    )


def _box_bound_value(bounds: Bounds, row_id: str) -> float:
    parts = _box_row_parts(row_id)
    if parts is None:
        raise ValueError(f"unsupported box-bound row id: {row_id}")
    variable_name, variable_index, sense = parts
    lo, hi = bounds[f"{variable_name}_{variable_index}"]
    return lo if sense == "lower" else hi


def _row_bound_coefficient(row: RawConstraintInventoryRow, bounds: Bounds) -> float:
    old_bound = _box_bound_value(bounds, row.row_id)
    if abs(old_bound) > 1e-12:
        return row.dual_objective_contribution / old_bound
    parts = _box_row_parts(row.row_id)
    if parts is None:
        return 0.0
    sign = 1.0 if parts[2] == "lower" else -1.0
    return sign * row.max_dual_abs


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


def _apply_dual_bound(
    bounds: Bounds,
    *,
    variable_name: str,
    variable_index: int,
    sense: str,
    candidate: float,
    improvement_tolerance: float,
) -> tuple[Bounds, float, float, float]:
    key = f"{variable_name}_{variable_index}"
    lo, hi = bounds[key]
    safe_candidate = min(max(candidate, lo), hi)
    if sense == "lower":
        improvement = max(0.0, safe_candidate - lo)
        new_lo = safe_candidate if improvement > improvement_tolerance else lo
        return {**bounds, key: (new_lo, hi)}, lo, new_lo, (
            improvement if improvement > improvement_tolerance else 0.0
        )
    if sense == "upper":
        improvement = max(0.0, hi - safe_candidate)
        new_hi = safe_candidate if improvement > improvement_tolerance else hi
        return {**bounds, key: (lo, new_hi)}, hi, new_hi, (
            improvement if improvement > improvement_tolerance else 0.0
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


def _dual_improvement_for_record(
    record: _RingOBBTSolveRecord,
    original_bounds: Bounds,
    updated_bounds: Bounds,
    *,
    improvement_tolerance: float,
) -> tuple[Bounds, RingOBBTDualImprovement]:
    bound_rows = _cs_box_bound_rows(record.node)
    old_bound_contribution = sum(
        row.dual_objective_contribution
        for row in bound_rows
    )
    pi_constant = float(record.node.objective_value) - old_bound_contribution
    updated_bound_contribution = sum(
        _row_bound_coefficient(row, original_bounds)
        * _box_bound_value(updated_bounds, row.row_id)
        for row in bound_rows
    )
    dual_objective_candidate = pi_constant + updated_bound_contribution
    dual_candidate = (
        -dual_objective_candidate
        if record.sense == "upper"
        else dual_objective_candidate
    )
    new_bounds, old_bound, new_bound, improvement = _apply_dual_bound(
        updated_bounds,
        variable_name=record.variable_name,
        variable_index=record.variable_index,
        sense=record.sense,
        candidate=dual_candidate,
        improvement_tolerance=improvement_tolerance,
    )
    return new_bounds, RingOBBTDualImprovement(
        variable_name=record.variable_name,
        variable_index=record.variable_index,
        sense=record.sense,
        solver_status=record.node.solver_status,
        pi_constant=pi_constant,
        dual_candidate_bound=dual_candidate,
        old_bound=old_bound,
        new_bound=new_bound,
        improvement=improvement,
        bound_row_count=len(bound_rows),
        max_bound_dual_abs=max((row.max_dual_abs for row in bound_rows), default=0.0),
    )


def solve_ring_obbt_bounds(
    case: RingACCase,
    tap: int,
    bounds: Bounds,
    *,
    improvement_tolerance: float = 1e-3,
    use_dual_improvement: bool = False,
    parametric_obbt_cuts: tuple[ParametricOBBTCut, ...] = (),
) -> RingOBBTResult:
    updated: Bounds = dict(bounds)
    problem_results: tuple[RingOBBTBoundResult, ...] = ()
    candidate_updates: dict[str, tuple[float, float]] = dict(bounds)
    solve_records: tuple[_RingOBBTSolveRecord, ...] = ()
    for variable_name in ("cij", "sij"):
        for variable_index in range(case.branch_count):
            for sense in ("lower", "upper"):
                objective_sense = "min" if sense == "lower" else "max"
                node = solve_ring_socp_node(
                    case,
                    tap,
                    bounds,
                    parametric_obbt_cuts=parametric_obbt_cuts,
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
                solve_records = solve_records + (
                    _RingOBBTSolveRecord(variable_name, variable_index, sense, node),
                )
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
    dual_improvements: tuple[RingOBBTDualImprovement, ...] = ()
    if use_dual_improvement:
        for record in solve_records:
            updated, dual_result = _dual_improvement_for_record(
                record,
                bounds,
                updated,
                improvement_tolerance=improvement_tolerance,
            )
            dual_improvements = dual_improvements + (dual_result,)
    improved = any(result.improvement > 0.0 for result in problem_results)
    dual_improved = any(result.improvement > 0.0 for result in dual_improvements)
    return RingOBBTResult(
        status=(
            "KOCUK_OBBT_BOUNDS_TIGHTENED_WITH_DUAL_IMPROVEMENT"
            if dual_improved
            else "KOCUK_OBBT_BOUNDS_TIGHTENED"
            if improved
            else "KOCUK_OBBT_NO_BOUND_IMPROVEMENT"
        ),
        source=(
            "kocuk_3_8_optimization_and_dual_based_bound_tightening"
            if use_dual_improvement
            else "kocuk_3_8_optimization_based_bound_tightening"
        ),
        bounds=updated,
        problem_results=problem_results,
        dual_improvement_status=(
            "KOCUK_DUAL_BASED_OBBT_IMPROVEMENT"
            if dual_improved
            else "KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT"
            if use_dual_improvement
            else "DISABLED"
        ),
        dual_improvements=dual_improvements,
    )
