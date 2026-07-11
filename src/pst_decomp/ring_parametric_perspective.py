from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Literal, Sequence

import cvxpy as cp
import numpy as np

from .parametric_obbt import ParametricOBBTCut
from .ring_ac_pst import RingACCase
from .ring_socp_duals import audit_problem_duals
from .ring_socp_node import (
    _angle_envelope_constraints,
    _balance_linear_coefficients,
    _edge_minor_ec_constraints,
    _loss_epigraph_linear_coefficients,
    build_ring_root_bounds,
)
from .spatial_branching import Bounds


@dataclass(frozen=True)
class RingPerspectiveRecourseCut:
    coefficients: tuple[float, ...]
    constant: float
    anchor: tuple[float, ...]
    primal_objective: float
    dual_objective: float
    dual_objective_gap: float
    solver_status: str

    def value(self, y: Sequence[float]) -> float:
        if len(y) != len(self.coefficients):
            raise ValueError("y width must match perspective cut width")
        return float(
            self.constant
            + sum(coefficient * float(value) for coefficient, value in zip(self.coefficients, y))
        )

    def value_at_tap(self, tap_index: int) -> float:
        if tap_index < 0 or tap_index >= len(self.coefficients):
            raise ValueError("tap index is outside the perspective cut domain")
        return float(self.constant + self.coefficients[tap_index])


@dataclass(frozen=True)
class RingPerspectiveRootFloor:
    status: str
    floor_value: float
    tap_values: tuple[float, ...]
    cuts: tuple[RingPerspectiveRecourseCut, ...]
    max_dual_objective_gap: float
    solver_warning_count: int

    @property
    def cut_count(self) -> int:
        return len(self.cuts)


@dataclass(frozen=True)
class RingPerspectiveOBBTPool:
    status: str
    variable_names: tuple[str, ...]
    cuts: tuple[ParametricOBBTCut, ...]
    anchor_count: int
    max_dual_objective_gap: float
    solver_warning_count: int


@dataclass(frozen=True)
class _PerspectiveProblem:
    problem: cp.Problem
    constraints: tuple[object, ...]
    lower_links: tuple[object, ...]
    upper_links: tuple[object, ...]
    x_names: tuple[str, ...]
    y_anchor: tuple[float, ...]
    objective_sign: float


def _normalise_anchor(case: RingACCase, y_anchor: Sequence[float]) -> tuple[float, ...]:
    y = tuple(float(value) for value in y_anchor)
    if len(y) != len(case.tap_values):
        raise ValueError("y anchor width must match the tap domain")
    if any(not isfinite(value) or value < -1e-10 for value in y):
        raise ValueError("y anchor must be finite and nonnegative")
    if abs(sum(y) - 1.0) > 1e-8:
        raise ValueError("y anchor must lie on the one-hot simplex")
    return y


def _core_anchors(tap_count: int, core_weight: float) -> tuple[tuple[float, ...], ...]:
    if tap_count < 2:
        raise ValueError("perspective core anchors require at least two tap values")
    if not 1.0 / tap_count < core_weight < 1.0:
        raise ValueError("core_weight must be between the uniform weight and one")
    uniform = tuple(1.0 / tap_count for _ in range(tap_count))
    residual_weight = (1.0 - core_weight) / (tap_count - 1)
    return (uniform,) + tuple(
        tuple(
            core_weight if idx == core_idx else residual_weight
            for idx in range(tap_count)
        )
        for core_idx in range(tap_count)
    )


def _x_names(case: RingACCase) -> tuple[str, ...]:
    return (
        tuple(f"v_sq_{idx}" for idx in range(case.bus_count))
        + tuple(f"cij_{idx}" for idx in range(case.branch_count))
        + tuple(f"sij_{idx}" for idx in range(case.branch_count))
    )


def _x_bounds(case: RingACCase, bounds: Bounds) -> tuple[np.ndarray, np.ndarray]:
    lower = (
        (0.81,) * case.bus_count
        + tuple(bounds[f"cij_{idx}"][0] for idx in range(case.branch_count))
        + tuple(bounds[f"sij_{idx}"][0] for idx in range(case.branch_count))
    )
    upper = (
        (1.21,) * case.bus_count
        + tuple(bounds[f"cij_{idx}"][1] for idx in range(case.branch_count))
        + tuple(bounds[f"sij_{idx}"][1] for idx in range(case.branch_count))
    )
    return np.asarray(lower, dtype=float), np.asarray(upper, dtype=float)


def _linear_form(coefficients: Sequence[float], variable) -> object:
    return cp.sum(cp.multiply(np.asarray(coefficients, dtype=float), variable))


def _build_problem(
    case: RingACCase,
    y_anchor: Sequence[float],
    *,
    bounds: Bounds,
    variable_name: str | None,
    sense: Literal["lower", "upper"],
) -> _PerspectiveProblem:
    y = _normalise_anchor(case, y_anchor)
    tap_count = len(case.tap_values)
    bus_count = case.bus_count
    branch_count = case.branch_count
    names = _x_names(case)
    lower, upper = _x_bounds(case, bounds)

    y_parameter = cp.Parameter(tap_count, nonneg=True, value=np.asarray(y))
    v_sq = cp.Variable(bus_count, name="perspective_v_sq")
    c_var = cp.Variable(branch_count, name="perspective_c")
    s_var = cp.Variable(branch_count, name="perspective_s")
    theta = cp.Variable(bus_count, name="perspective_theta")
    abs_theta = cp.Variable(bus_count - 1, name="perspective_abs_theta")
    vdev = cp.Variable(name="perspective_vdev")
    loss = cp.Variable(name="perspective_loss")
    z = cp.Variable((tap_count, len(names)), name="perspective_z")
    x = cp.hstack((v_sq, c_var, s_var))
    lower_links = tuple(
        z[tap_idx, :] >= lower * y_parameter[tap_idx]
        for tap_idx in range(tap_count)
    )
    upper_links = tuple(
        z[tap_idx, :] <= upper * y_parameter[tap_idx]
        for tap_idx in range(tap_count)
    )

    constraints: list[object] = [
        *lower_links,
        *upper_links,
        x == cp.sum(z, axis=0),
        v_sq[0] == 1.0,
        theta[0] == 0.0,
        abs_theta >= theta[1:],
        abs_theta >= -theta[1:],
        abs_theta >= 0.0,
        vdev >= 0.0,
        loss >= 0.0,
    ]
    for branch_idx, branch in enumerate(case.branches):
        constraints.extend((
            cp.SOC(
                0.5 * (v_sq[branch.from_bus] + v_sq[branch.to_bus]),
                cp.hstack((
                    0.5 * (v_sq[branch.from_bus] - v_sq[branch.to_bus]),
                    c_var[branch_idx],
                    s_var[branch_idx],
                )),
            ),
        ))
    constraints.extend(
        constraint
        for _row_id, constraint in _edge_minor_ec_constraints(
            case,
            bounds,
            v_sq,
            c_var,
            s_var,
        )
    )
    constraints.extend(
        constraint
        for _row_id, constraint in _angle_envelope_constraints(
            case,
            bounds,
            c_var,
            s_var,
            theta,
        )
    )
    for node in range(1, bus_count):
        for quantity, load in (
            ("p", case.pq_loads[node][0]),
            ("q", case.pq_loads[node][1]),
        ):
            expression = sum(
                _linear_form(
                    _balance_linear_coefficients(case, tap, node, quantity),
                    z[tap_idx, :],
                )
                for tap_idx, tap in enumerate(case.tap_values)
            )
            constraints.append(expression + load == 0.0)
        constraints.extend((
            vdev >= 0.5 * (v_sq[node] - 1.0),
            vdev >= -0.5 * (v_sq[node] - 1.0),
        ))
    loss_expression = loss + sum(
        _linear_form(
            _loss_epigraph_linear_coefficients(case, tap)[:-1],
            z[tap_idx, :],
        )
        for tap_idx, tap in enumerate(case.tap_values)
    )
    constraints.append(loss_expression >= 0.0)

    if variable_name is None:
        objective_expression = (
            case.loss_weight * loss
            + case.angle_weight * cp.sum(abs_theta) / (bus_count - 1)
            + case.voltage_weight * vdev
        )
        objective_sign = 1.0
    else:
        try:
            variable_index = names.index(variable_name)
        except ValueError as exc:
            raise ValueError(f"unknown perspective variable: {variable_name}") from exc
        objective_sign = 1.0 if sense == "lower" else -1.0
        objective_expression = objective_sign * x[variable_index]
    problem = cp.Problem(cp.Minimize(objective_expression), constraints)
    return _PerspectiveProblem(
        problem=problem,
        constraints=tuple(constraints),
        lower_links=lower_links,
        upper_links=upper_links,
        x_names=names,
        y_anchor=y,
        objective_sign=objective_sign,
    )


def _solve(problem: _PerspectiveProblem) -> tuple[float, float, float, tuple[float, ...]]:
    problem.problem.solve(solver="CLARABEL")
    if problem.problem.status not in {"optimal", "optimal_inaccurate"}:
        raise ValueError(f"perspective SOCP failed: {problem.problem.status}")
    if problem.problem.value is None:
        raise ValueError("perspective SOCP returned no objective")
    audit = audit_problem_duals(
        list(problem.constraints),
        float(problem.problem.value),
    )
    lower_dual = np.vstack([
        np.asarray(constraint.dual_value, dtype=float)
        for constraint in problem.lower_links
    ])
    upper_dual = np.vstack([
        np.asarray(constraint.dual_value, dtype=float)
        for constraint in problem.upper_links
    ])
    if lower_dual.shape != upper_dual.shape:
        raise ValueError("perspective link dual shapes do not match")
    return (
        float(problem.problem.value),
        audit.dual_objective_value,
        audit.dual_objective_gap,
        tuple(float(value) for value in np.ravel(lower_dual))
        + tuple(float(value) for value in np.ravel(upper_dual)),
    )


def _link_gradient(
    problem: _PerspectiveProblem,
    case: RingACCase,
    bounds: Bounds,
) -> tuple[float, ...]:
    lower, upper = _x_bounds(case, bounds)
    lower_dual = np.vstack([
        np.asarray(constraint.dual_value, dtype=float)
        for constraint in problem.lower_links
    ])
    upper_dual = np.vstack([
        np.asarray(constraint.dual_value, dtype=float)
        for constraint in problem.upper_links
    ])
    gradient = np.sum(
        lower_dual * lower[None, :] - upper_dual * upper[None, :],
        axis=1,
    )
    return tuple(float(value) for value in gradient)


def solve_ring_perspective_recourse_cut(
    case: RingACCase,
    y_anchor: Sequence[float],
    *,
    bounds: Bounds | None = None,
) -> RingPerspectiveRecourseCut:
    spatial_bounds = bounds or build_ring_root_bounds(case)
    model = _build_problem(
        case,
        y_anchor,
        bounds=spatial_bounds,
        variable_name=None,
        sense="lower",
    )
    primal, dual, gap, _dual = _solve(model)
    coefficients = _link_gradient(model, case, spatial_bounds)
    certified_dual = dual - gap - 1e-9
    constant = certified_dual - sum(
        coefficient * value
        for coefficient, value in zip(coefficients, model.y_anchor)
    )
    return RingPerspectiveRecourseCut(
        coefficients=coefficients,
        constant=float(constant),
        anchor=model.y_anchor,
        primal_objective=primal,
        dual_objective=dual,
        dual_objective_gap=gap,
        solver_status=model.problem.status,
    )


def solve_ring_perspective_value(
    case: RingACCase,
    y: Sequence[float],
    *,
    variable_name: str | None = None,
    sense: Literal["lower", "upper"] = "lower",
    bounds: Bounds | None = None,
) -> float:
    spatial_bounds = bounds or build_ring_root_bounds(case)
    model = _build_problem(
        case,
        y,
        bounds=spatial_bounds,
        variable_name=variable_name,
        sense=sense,
    )
    primal, _dual, _gap, _multipliers = _solve(model)
    return float(model.objective_sign * primal)


def solve_ring_perspective_obbt_cut(
    case: RingACCase,
    y_anchor: Sequence[float],
    *,
    variable_name: str,
    sense: Literal["lower", "upper"],
    bounds: Bounds | None = None,
) -> ParametricOBBTCut:
    spatial_bounds = bounds or build_ring_root_bounds(case)
    model = _build_problem(
        case,
        y_anchor,
        bounds=spatial_bounds,
        variable_name=variable_name,
        sense=sense,
    )
    _primal, dual, gap, multipliers = _solve(model)
    value_coefficients = _link_gradient(model, case, spatial_bounds)
    certified_dual = dual - gap - 1e-9
    value_constant = certified_dual - sum(
        coefficient * value
        for coefficient, value in zip(value_coefficients, model.y_anchor)
    )
    variable_index = model.x_names.index(variable_name)
    unit = tuple(
        1.0 if idx == variable_index else 0.0
        for idx in range(len(model.x_names))
    )
    if sense == "lower":
        bound_coefficients = value_coefficients
        bound_constant = value_constant
        r_coefficients = tuple(-value for value in bound_coefficients)
        q_coefficients = unit
        rhs = bound_constant
    else:
        bound_coefficients = tuple(-value for value in value_coefficients)
        bound_constant = -value_constant
        r_coefficients = bound_coefficients
        q_coefficients = tuple(-value for value in unit)
        rhs = -bound_constant
    return ParametricOBBTCut(
        sense=sense,
        variable_name=variable_name,
        variable_index=variable_index,
        bound_coefficients=tuple(float(value) for value in bound_coefficients),
        bound_constant=float(bound_constant),
        r_coefficients=tuple(float(value) for value in r_coefficients),
        q_coefficients=tuple(float(value) for value in q_coefficients),
        rhs=float(rhs),
        dual=multipliers,
        source_dual_status=(
            f"perspective_socp_dual:{model.problem.status}:gap={gap:.17g}"
        ),
    )


def build_ring_perspective_root_floor(
    case: RingACCase,
    *,
    core_weight: float = 0.8,
    bounds: Bounds | None = None,
) -> RingPerspectiveRootFloor:
    tap_count = len(case.tap_values)
    anchors = _core_anchors(tap_count, core_weight)
    cuts = tuple(
        solve_ring_perspective_recourse_cut(case, anchor, bounds=bounds)
        for anchor in anchors
    )
    tap_lower_bounds = tuple(
        max(cut.value_at_tap(tap_idx) for cut in cuts)
        for tap_idx in range(tap_count)
    )
    floor = min(tap_lower_bounds)
    max_gap = max(cut.dual_objective_gap for cut in cuts)
    warning_count = sum(
        cut.solver_status != "optimal"
        for cut in cuts
    )
    status = (
        "PASS"
        if warning_count == 0 and max_gap <= 1e-7 and isfinite(floor)
        else "PASS_WITH_SOLVER_WARNING"
        if max_gap <= 1e-7
        and isfinite(floor)
        else "FAIL"
    )
    return RingPerspectiveRootFloor(
        status=status,
        floor_value=float(floor),
        tap_values=tuple(float(value) for value in tap_lower_bounds),
        cuts=cuts,
        max_dual_objective_gap=float(max_gap),
        solver_warning_count=warning_count,
    )


def _cut_gap(cut: ParametricOBBTCut) -> float:
    marker = "gap="
    if marker not in cut.source_dual_status:
        return float("inf")
    try:
        return float(cut.source_dual_status.rsplit(marker, 1)[1])
    except ValueError:
        return float("inf")


def build_ring_perspective_obbt_pool(
    case: RingACCase,
    *,
    variable_names: Sequence[str] | None = None,
    core_weight: float = 0.8,
    bounds: Bounds | None = None,
) -> RingPerspectiveOBBTPool:
    selected_names = (
        tuple(variable_names)
        if variable_names is not None
        else tuple(
            name
            for branch_idx, branch in enumerate(case.branches)
            if branch.has_pst
            for name in (f"cij_{branch_idx}", f"sij_{branch_idx}")
        )
    )
    if not selected_names:
        raise ValueError("at least one perspective pOBBT variable is required")
    anchors = _core_anchors(len(case.tap_values), core_weight)
    cuts = tuple(
        solve_ring_perspective_obbt_cut(
            case,
            anchor,
            variable_name=variable_name,
            sense=sense,
            bounds=bounds,
        )
        for anchor in anchors
        for variable_name in selected_names
        for sense in ("lower", "upper")
    )
    gaps = tuple(_cut_gap(cut) for cut in cuts)
    warning_count = sum(
        ":optimal_inaccurate:" in cut.source_dual_status
        for cut in cuts
    )
    max_gap = max(gaps, default=float("inf"))
    status = (
        "PASS"
        if warning_count == 0 and max_gap <= 1e-7
        else "PASS_WITH_SOLVER_WARNING"
        if max_gap <= 1e-7
        else "FAIL"
    )
    return RingPerspectiveOBBTPool(
        status=status,
        variable_names=selected_names,
        cuts=cuts,
        anchor_count=len(anchors),
        max_dual_objective_gap=float(max_gap),
        solver_warning_count=warning_count,
    )
