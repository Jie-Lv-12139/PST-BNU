from __future__ import annotations

import math
import warnings
from dataclasses import dataclass
from importlib import import_module
from math import isfinite
from typing import Any

import cvxpy as cp

from .parametric_obbt import ParametricOBBTCut
from .at_envelopes import compute_at_planes
from .ring_ac_pst import RingACCase, RingACPFTapResult, _ybus
from .ring_cycle_mccormick import RingCycleMcCormickCut
from .ring_cycle_sdp import RingCycleSDPCut
from .ring_socp_duals import audit_problem_duals, dual_constant_contribution
from .ring_socp_residuals import ring_lifted_residuals
from .spatial_branching import Bounds

SOLVED_STATUSES = {"optimal", "optimal_inaccurate"}


@dataclass(frozen=True)
class RawPSTBalanceDualRow:
    row_id: str
    node: int
    quantity: str
    dual_value: float


@dataclass(frozen=True)
class RawPSTLossDualRow:
    row_id: str
    quantity: str
    dual_value: float


@dataclass(frozen=True)
class RawPSTParametricRow:
    row_id: str
    source_dual_row_id: str
    node: int
    quantity: str
    sign: int
    form: str
    x_coefficients: tuple[float, ...]
    x_coefficients_by_tap: tuple[tuple[float, ...], ...]
    technology_coefficients: tuple[float, ...]
    rhs_constant: float
    active_residual: float


@dataclass(frozen=True)
class RawConstraintInventoryRow:
    row_id: str
    category: str
    cone_type: str
    pst_dependent: bool
    exported_parametric: bool
    dual_entry_count: int
    max_dual_abs: float
    dual_objective_contribution: float


@dataclass(frozen=True)
class RawAffineRecourseRow:
    row_id: str
    source_constraint_id: str
    category: str
    cone_type: str
    form: str
    recourse_coefficients: tuple[float, ...]
    constant: float
    dual_value: float
    active_residual: float


@dataclass(frozen=True)
class RawConicRecourseRow:
    row_id: str
    source_constraint_id: str
    category: str
    cone_type: str
    form: str
    t_coefficients: tuple[float, ...]
    t_constant: float
    x_coefficients: tuple[tuple[float, ...], ...]
    x_constants: tuple[float, ...]
    dual_head: float
    dual_tail: tuple[float, ...]
    active_residual: float


@dataclass(frozen=True)
class RingSOCPNodeResult:
    tap: int
    solver_name: str
    solver_status: str
    dual_available: bool
    dual_constraint_count: int
    dual_soc_constraint_count: int
    dual_objective_value: float
    dual_objective_gap: float
    dual_objective_source: str
    raw_pst_balance_dual_rows: tuple[RawPSTBalanceDualRow, ...]
    raw_pst_balance_dual_row_count: int
    raw_pst_balance_dual_status: str
    max_raw_pst_balance_dual_abs: float
    raw_pst_loss_dual_rows: tuple[RawPSTLossDualRow, ...]
    raw_pst_loss_dual_row_count: int
    raw_pst_loss_dual_status: str
    max_raw_pst_loss_dual_abs: float
    raw_pst_constraint_dual_row_count: int
    max_raw_pst_constraint_dual_abs: float
    raw_pst_parametric_rows: tuple[RawPSTParametricRow, ...]
    raw_pst_parametric_row_count: int
    raw_pst_parametric_row_status: str
    max_raw_pst_parametric_row_residual: float
    raw_constraint_inventory_rows: tuple[RawConstraintInventoryRow, ...]
    raw_constraint_inventory_status: str
    raw_constraint_inventory_row_count: int
    raw_constraint_inventory_dual_constraint_count: int
    raw_constraint_inventory_soc_constraint_count: int
    raw_constraint_inventory_pst_dependent_count: int
    raw_constraint_inventory_exported_parametric_count: int
    raw_constraint_inventory_unexported_count: int
    raw_constraint_inventory_category_counts: tuple[tuple[str, int], ...]
    raw_constraint_inventory_dual_objective_sum: float
    raw_constraint_inventory_dual_objective_gap: float
    raw_constraint_inventory_category_dual_objective_contributions: tuple[tuple[str, float], ...]
    raw_affine_recourse_rows: tuple[RawAffineRecourseRow, ...]
    raw_affine_recourse_status: str
    raw_affine_recourse_row_count: int
    raw_affine_recourse_unexported_conic_count: int
    max_raw_affine_recourse_residual: float
    raw_affine_recourse_category_counts: tuple[tuple[str, int], ...]
    raw_conic_recourse_rows: tuple[RawConicRecourseRow, ...]
    raw_conic_recourse_status: str
    raw_conic_recourse_row_count: int
    max_raw_conic_recourse_residual: float
    raw_conic_recourse_category_counts: tuple[tuple[str, int], ...]
    raw_recourse_unexported_count: int
    objective_value: float
    bus_count: int
    branch_count: int
    v_sq: tuple[float, ...]
    c_values: tuple[float, ...]
    s_values: tuple[float, ...]
    theta_values: tuple[float, ...]
    angle_residuals: tuple[float, ...]
    max_angle_residual: float
    max_soc_violation: float
    max_p_balance_residual: float
    max_q_balance_residual: float
    abs_theta_values: tuple[float, ...]
    voltage_deviation_value: float
    loss_value: float


def build_ring_root_bounds(
    case: RingACCase,
    *,
    c_bounds: tuple[float, float] = (0.8, 1.1),
    s_bounds: tuple[float, float] = (-0.35, 0.35),
) -> Bounds:
    bounds: Bounds = {}
    for idx in range(case.branch_count):
        bounds[f"cij_{idx}"] = c_bounds
        bounds[f"sij_{idx}"] = s_bounds
    return bounds


def ring_ac_lifted_objective(
    case: RingACCase,
    result: RingACPFTapResult,
) -> float:
    theta_values = (
        result.theta_values[1:]
        if result.theta_values
        else (result.theta_1, result.theta_2)
    )
    vm_values = (
        result.vm_values[1:]
        if result.vm_values
        else (result.vm_1, result.vm_2)
    )
    mean_angle = (
        sum(abs(value) for value in theta_values) / len(theta_values)
        if theta_values else 0.0
    )
    voltage_penalty = 0.5 * max(
        (abs(value * value - 1.0) for value in vm_values),
        default=0.0,
    )
    return float(
        case.loss_weight * max(0.0, result.real_loss)
        + case.angle_weight * mean_angle
        + case.voltage_weight * voltage_penalty
    )


def preferred_conic_solver() -> str:
    if "CLARABEL" in cp.installed_solvers():
        return "CLARABEL"
    try:
        import_module("gurobipy")
    except ImportError:
        return "CLARABEL"
    return "GUROBI"

def _w_expr(
    case: RingACCase,
    from_bus: int,
    to_bus: int,
    v_sq,
    c_var,
    s_var,
):
    if from_bus == to_bus:
        return v_sq[from_bus], 0.0
    for idx, branch in enumerate(case.branches):
        if branch.from_bus == from_bus and branch.to_bus == to_bus:
            return c_var[idx], s_var[idx]
        if branch.from_bus == to_bus and branch.to_bus == from_bus:
            return c_var[idx], -s_var[idx]
    raise ValueError(f"missing branch {from_bus}->{to_bus}")

def _balance_exprs(
    case: RingACCase,
    tap: int,
    node: int,
    v_sq,
    c_var,
    s_var,
):
    ybus = _ybus(case, tap)
    p_expr = 0.0
    q_expr = 0.0
    for other in range(case.bus_count):
        y_value = ybus[node][other]
        if abs(y_value) == 0.0:
            continue
        c_expr, s_expr = _w_expr(case, node, other, v_sq, c_var, s_var)
        p_expr += y_value.real * c_expr + y_value.imag * s_expr
        q_expr += y_value.real * s_expr - y_value.imag * c_expr
    return p_expr, q_expr

def _node_incident_to_pst(case: RingACCase, node: int) -> bool:
    return any(
        branch.has_pst and node in {branch.from_bus, branch.to_bus}
        for branch in case.branches
    )

def _flatten_dual(value: Any) -> tuple[float, ...]:
    if value is None:
        return ()
    if isinstance(value, (list, tuple)):
        values: tuple[float, ...] = ()
        for item in value:
            values = values + _flatten_dual(item)
        return values
    if hasattr(value, "tolist"):
        return _flatten_dual(value.tolist())
    try:
        return (float(value),)
    except (TypeError, ValueError):
        return ()


def _finite_dual_values(value: Any) -> tuple[float, ...]:
    return tuple(item for item in _flatten_dual(value) if isfinite(item))


def _scalar_dual(value: Any) -> float:
    values = _finite_dual_values(value)
    return values[0] if values else float("nan")


def _constraint_cone_type(constraint: Any) -> str:
    class_name = constraint.__class__.__name__
    if class_name == "SOC":
        return "soc"
    if class_name == "Equality":
        return "equality"
    if class_name == "Inequality":
        return "linear_inequality"
    return class_name


def _raw_constraint_inventory(
    specs: tuple[tuple[str, str, bool, bool, Any], ...],
) -> tuple[RawConstraintInventoryRow, ...]:
    rows: tuple[RawConstraintInventoryRow, ...] = ()
    for row_id, category, pst_dependent, exported_parametric, constraint in specs:
        dual_values = _finite_dual_values(getattr(constraint, "dual_value", None))
        rows = rows + (
            RawConstraintInventoryRow(
                row_id=row_id,
                category=category,
                cone_type=_constraint_cone_type(constraint),
                pst_dependent=pst_dependent,
                exported_parametric=exported_parametric,
                dual_entry_count=len(dual_values),
                max_dual_abs=max((abs(value) for value in dual_values), default=0.0),
                dual_objective_contribution=dual_constant_contribution(constraint),
            ),
        )
    return rows


def _category_counts(rows: tuple[RawConstraintInventoryRow, ...]) -> tuple[tuple[str, int], ...]:
    categories = sorted({row.category for row in rows})
    return tuple(
        (category, sum(1 for row in rows if row.category == category))
        for category in categories
    )


def _category_dual_objective_contributions(
    rows: tuple[RawConstraintInventoryRow, ...],
) -> tuple[tuple[str, float], ...]:
    categories = sorted({row.category for row in rows})
    return tuple(
        (
            category,
            float(
                sum(
                    row.dual_objective_contribution
                    for row in rows
                    if row.category == category
                )
            ),
        )
        for category in categories
    )


def _scalar_value(value: Any) -> float:
    values = _flatten_dual(value)
    return float(values[0]) if values else float("nan")


def _recourse_specs(
    v_sq,
    c_var,
    s_var,
    theta_var,
    abs_theta,
    vdev,
    loss,
) -> tuple[tuple[str, Any, int], ...]:
    return (
        ("v_sq", v_sq, int(v_sq.size)),
        ("c", c_var, int(c_var.size)),
        ("s", s_var, int(s_var.size)),
        ("theta", theta_var, int(theta_var.size)),
        ("abs_theta", abs_theta, int(abs_theta.size)),
        ("vdev", vdev, 1),
        ("loss", loss, 1),
    )


def _recourse_values(
    v_sq_values: tuple[float, ...],
    c_values: tuple[float, ...],
    s_values: tuple[float, ...],
    theta_values: tuple[float, ...],
    abs_theta_values: tuple[float, ...],
    vdev_value: float,
    loss_value: float,
) -> tuple[float, ...]:
    return (
        v_sq_values
        + c_values
        + s_values
        + theta_values
        + abs_theta_values
        + (vdev_value, loss_value)
    )


def _set_variable_flat_value(variable: Any, width: int, values: tuple[float, ...]) -> None:
    if width == 1 and getattr(variable, "shape", ()) == ():
        variable.value = float(values[0])
        return
    variable.value = [float(value) for value in values]


def _assign_recourse_values(
    recourse_specs: tuple[tuple[str, Any, int], ...],
    values: tuple[float, ...],
) -> None:
    cursor = 0
    for _name, variable, width in recourse_specs:
        _set_variable_flat_value(variable, width, values[cursor:cursor + width])
        cursor += width


def _assign_recourse_unit(
    recourse_specs: tuple[tuple[str, Any, int], ...],
    active_index: int | None,
) -> None:
    total_width = sum(width for _name, _variable, width in recourse_specs)
    values = tuple(1.0 if idx == active_index else 0.0 for idx in range(total_width))
    _assign_recourse_values(recourse_specs, values)


def _expression_values(expr: Any) -> tuple[float, ...]:
    return tuple(float(value) for value in _flatten_dual(expr.value))


def _raw_affine_recourse_rows(
    specs: tuple[tuple[str, str, bool, bool, Any], ...],
    recourse_specs: tuple[tuple[str, Any, int], ...],
    recourse_values: tuple[float, ...],
) -> tuple[RawAffineRecourseRow, ...]:
    rows: tuple[RawAffineRecourseRow, ...] = ()
    total_width = len(recourse_values)
    saved_values = tuple(variable.value for _name, variable, _width in recourse_specs)
    try:
        for row_id, category, _pst_dependent, _exported_parametric, constraint in specs:
            cone_type = _constraint_cone_type(constraint)
            if cone_type == "soc":
                continue
            dual_values = _finite_dual_values(getattr(constraint, "dual_value", None))
            if not dual_values:
                continue
            _assign_recourse_unit(recourse_specs, None)
            constants = _expression_values(constraint.expr)
            coefficients_by_component = [
                [0.0 for _ in range(total_width)]
                for _component in constants
            ]
            for col in range(total_width):
                _assign_recourse_unit(recourse_specs, col)
                unit_values = _expression_values(constraint.expr)
                for row_idx, (unit_value, constant) in enumerate(zip(unit_values, constants)):
                    coefficients_by_component[row_idx][col] = unit_value - constant
            form = "affine_expr_eq_0" if cone_type == "equality" else "affine_expr_le_0"
            for component_idx, dual_value in enumerate(dual_values):
                if component_idx >= len(coefficients_by_component):
                    break
                coefficients = tuple(float(value) for value in coefficients_by_component[component_idx])
                constant = float(constants[component_idx])
                lhs = _dot(coefficients, recourse_values) + constant
                residual = abs(lhs) if form == "affine_expr_eq_0" else max(0.0, lhs)
                scalar_row_id = (
                    f"{row_id}[{component_idx}]"
                    if len(dual_values) > 1 else row_id
                )
                rows = rows + (
                    RawAffineRecourseRow(
                        row_id=scalar_row_id,
                        source_constraint_id=row_id,
                        category=category,
                        cone_type=cone_type,
                        form=form,
                        recourse_coefficients=coefficients,
                        constant=constant,
                        dual_value=dual_value,
                        active_residual=float(abs(residual)),
                    ),
                )
    finally:
        for (_name, variable, _width), saved in zip(recourse_specs, saved_values):
            variable.value = saved
    return rows


def _affine_recourse_category_counts(
    inventory_rows: tuple[RawConstraintInventoryRow, ...],
    affine_rows: tuple[RawAffineRecourseRow, ...],
) -> tuple[tuple[str, int], ...]:
    categories = sorted({row.category for row in inventory_rows})
    return tuple(
        (
            category,
            sum(1 for row in affine_rows if row.category == category),
        )
        for category in categories
    )


def _soc_dual_parts(value: Any) -> tuple[float, tuple[float, ...]]:
    if isinstance(value, (list, tuple)) and len(value) >= 2:
        return _scalar_dual(value[0]), _finite_dual_values(value[1])
    values = _finite_dual_values(value)
    if not values:
        return float("nan"), ()
    return values[0], values[1:]


def _linear_components(
    expr: Any,
    recourse_specs: tuple[tuple[str, Any, int], ...],
    total_width: int,
) -> tuple[tuple[tuple[float, ...], float], ...]:
    _assign_recourse_unit(recourse_specs, None)
    constants = _expression_values(expr)
    coefficients_by_component = [
        [0.0 for _ in range(total_width)]
        for _component in constants
    ]
    for col in range(total_width):
        _assign_recourse_unit(recourse_specs, col)
        unit_values = _expression_values(expr)
        for row_idx, (unit_value, constant) in enumerate(zip(unit_values, constants)):
            coefficients_by_component[row_idx][col] = unit_value - constant
    return tuple(
        (
            tuple(float(value) for value in coefficients),
            float(constant),
        )
        for coefficients, constant in zip(coefficients_by_component, constants)
    )


def _raw_conic_recourse_rows(
    specs: tuple[tuple[str, str, bool, bool, Any], ...],
    recourse_specs: tuple[tuple[str, Any, int], ...],
    recourse_values: tuple[float, ...],
) -> tuple[RawConicRecourseRow, ...]:
    rows: tuple[RawConicRecourseRow, ...] = ()
    total_width = len(recourse_values)
    saved_values = tuple(variable.value for _name, variable, _width in recourse_specs)
    try:
        for row_id, category, _pst_dependent, _exported_parametric, constraint in specs:
            cone_type = _constraint_cone_type(constraint)
            if cone_type != "soc":
                continue
            dual_head, dual_tail = _soc_dual_parts(getattr(constraint, "dual_value", None))
            if not isfinite(dual_head) or not dual_tail:
                continue
            if len(getattr(constraint, "args", ())) < 2:
                continue
            t_components = _linear_components(constraint.args[0], recourse_specs, total_width)
            x_components = _linear_components(constraint.args[1], recourse_specs, total_width)
            if not t_components:
                continue
            t_coefficients, t_constant = t_components[0]
            x_coefficients = tuple(coefficients for coefficients, _constant in x_components)
            x_constants = tuple(constant for _coefficients, constant in x_components)
            t_value = _dot(t_coefficients, recourse_values) + t_constant
            x_values = tuple(
                _dot(coefficients, recourse_values) + constant
                for coefficients, constant in zip(x_coefficients, x_constants)
            )
            residual = max(
                0.0,
                math.sqrt(sum(value * value for value in x_values)) - t_value,
            )
            rows = rows + (
                RawConicRecourseRow(
                    row_id=row_id,
                    source_constraint_id=row_id,
                    category=category,
                    cone_type=cone_type,
                    form="soc_t_ge_norm_x",
                    t_coefficients=t_coefficients,
                    t_constant=float(t_constant),
                    x_coefficients=x_coefficients,
                    x_constants=x_constants,
                    dual_head=float(dual_head),
                    dual_tail=tuple(float(value) for value in dual_tail),
                    active_residual=float(residual),
                ),
            )
    finally:
        for (_name, variable, _width), saved in zip(recourse_specs, saved_values):
            variable.value = saved
    return rows


def _conic_recourse_category_counts(
    inventory_rows: tuple[RawConstraintInventoryRow, ...],
    conic_rows: tuple[RawConicRecourseRow, ...],
) -> tuple[tuple[str, int], ...]:
    categories = sorted({row.category for row in inventory_rows})
    return tuple(
        (
            category,
            sum(1 for row in conic_rows if row.category == category),
        )
        for category in categories
    )


def _raw_recourse_unexported_count(
    inventory_rows: tuple[RawConstraintInventoryRow, ...],
    affine_rows: tuple[RawAffineRecourseRow, ...],
    conic_rows: tuple[RawConicRecourseRow, ...],
) -> int:
    exported_ids = (
        {row.source_constraint_id for row in affine_rows}
        | {row.source_constraint_id for row in conic_rows}
    )
    return sum(
        1
        for row in inventory_rows
        if row.dual_entry_count > 0 and row.row_id not in exported_ids
    )


def _raw_pst_balance_rows(
    balance_constraints: tuple[tuple[str, int, str, Any], ...],
) -> tuple[RawPSTBalanceDualRow, ...]:
    rows: tuple[RawPSTBalanceDualRow, ...] = ()
    for row_id, node, quantity, constraint in balance_constraints:
        dual_value = _scalar_dual(getattr(constraint, "dual_value", None))
        if not isfinite(dual_value):
            continue
        rows = rows + (
            RawPSTBalanceDualRow(
                row_id=row_id,
                node=node,
                quantity=quantity,
                dual_value=dual_value,
            ),
        )
    return rows


def _raw_pst_loss_rows(
    loss_constraints: tuple[tuple[str, str, Any], ...],
) -> tuple[RawPSTLossDualRow, ...]:
    rows: tuple[RawPSTLossDualRow, ...] = ()
    for row_id, quantity, constraint in loss_constraints:
        dual_value = _scalar_dual(getattr(constraint, "dual_value", None))
        if not isfinite(dual_value):
            continue
        rows = rows + (
            RawPSTLossDualRow(
                row_id=row_id,
                quantity=quantity,
                dual_value=dual_value,
            ),
        )
    return rows


def _x_vector(
    v_sq_values: tuple[float, ...],
    c_values: tuple[float, ...],
    s_values: tuple[float, ...],
    loss_value: float,
) -> tuple[float, ...]:
    return v_sq_values + c_values + s_values + (loss_value,)

def _dot(first: tuple[float, ...], second: tuple[float, ...]) -> float:
    return float(sum(left * right for left, right in zip(first, second)))

def _w_linear_coefficients(
    case: RingACCase,
    from_bus: int,
    to_bus: int,
) -> tuple[tuple[float, ...], tuple[float, ...]]:
    c_expr_coeff = [0.0 for _ in range(case.bus_count + 2 * case.branch_count)]
    s_expr_coeff = [0.0 for _ in range(case.bus_count + 2 * case.branch_count)]
    if from_bus == to_bus:
        c_expr_coeff[from_bus] = 1.0
        return tuple(c_expr_coeff), tuple(s_expr_coeff)
    for idx, branch in enumerate(case.branches):
        if branch.from_bus == from_bus and branch.to_bus == to_bus:
            c_expr_coeff[case.bus_count + idx] = 1.0
            s_expr_coeff[case.bus_count + case.branch_count + idx] = 1.0
            return tuple(c_expr_coeff), tuple(s_expr_coeff)
        if branch.from_bus == to_bus and branch.to_bus == from_bus:
            c_expr_coeff[case.bus_count + idx] = 1.0
            s_expr_coeff[case.bus_count + case.branch_count + idx] = -1.0
            return tuple(c_expr_coeff), tuple(s_expr_coeff)
    raise ValueError(f"missing branch {from_bus}->{to_bus}")

def _balance_linear_coefficients(
    case: RingACCase,
    tap: int,
    node: int,
    quantity: str,
) -> tuple[float, ...]:
    coeff = [0.0 for _ in range(case.bus_count + 2 * case.branch_count)]
    ybus = _ybus(case, tap)
    for other in range(case.bus_count):
        y_value = ybus[node][other]
        if abs(y_value) == 0.0:
            continue
        if node == other:
            c_coeff = [0.0 for _ in coeff]
            s_coeff = [0.0 for _ in coeff]
            c_coeff[node] = 1.0
        else:
            c_coeff, s_coeff = _w_linear_coefficients(case, node, other)
        if quantity == "p":
            for idx, value in enumerate(c_coeff):
                coeff[idx] += y_value.real * value
            for idx, value in enumerate(s_coeff):
                coeff[idx] += y_value.imag * value
        elif quantity == "q":
            for idx, value in enumerate(c_coeff):
                coeff[idx] += -y_value.imag * value
            for idx, value in enumerate(s_coeff):
                coeff[idx] += y_value.real * value
        else:
            raise ValueError(f"unknown balance quantity {quantity}")
    return tuple(float(value) for value in coeff)


def _append_loss_zero(coefficients: tuple[float, ...]) -> tuple[float, ...]:
    return coefficients + (0.0,)


def _loss_epigraph_linear_coefficients(
    case: RingACCase,
    tap: int,
) -> tuple[float, ...]:
    coeff = [0.0 for _ in range(case.bus_count + 2 * case.branch_count + 1)]
    for node in range(case.bus_count):
        injection_coefficients = _balance_linear_coefficients(case, tap, node, "p")
        for idx, value in enumerate(injection_coefficients):
            coeff[idx] -= value
    coeff[-1] = 1.0
    return tuple(float(value) for value in coeff)


def _raw_pst_balance_parametric_rows(
    *,
    case: RingACCase,
    tap: int,
    balance_rows: tuple[RawPSTBalanceDualRow, ...],
    x_values: tuple[float, ...],
) -> tuple[RawPSTParametricRow, ...]:
    rows: tuple[RawPSTParametricRow, ...] = ()
    tap_idx = case.tap_values.index(tap)
    for balance_row in balance_rows:
        load = case.pq_loads[balance_row.node][0 if balance_row.quantity == "p" else 1]
        for sign, suffix in ((1, "positive"), (-1, "negative")):
            x_coefficients_by_tap = tuple(
                tuple(
                    sign * value
                    for value in _append_loss_zero(
                        _balance_linear_coefficients(
                            case,
                            domain_tap,
                            balance_row.node,
                            balance_row.quantity,
                        )
                    )
                )
                for domain_tap in case.tap_values
            )
            x_coefficients = x_coefficients_by_tap[tap_idx]
            technology = [0.0 for _ in case.tap_values]
            technology[tap_idx] = sign * load
            rhs_constant = 0.0
            y_value = tuple(1.0 if idx == tap_idx else 0.0 for idx in range(len(case.tap_values)))
            rhs = rhs_constant - _dot(tuple(technology), y_value)
            lhs = _dot(x_coefficients, x_values)
            rows = rows + (
                RawPSTParametricRow(
                    row_id=f"{balance_row.row_id}_{suffix}",
                    source_dual_row_id=balance_row.row_id,
                    node=balance_row.node,
                    quantity=balance_row.quantity,
                    sign=sign,
                    form="W_x_ge_r_minus_T_y",
                    x_coefficients=x_coefficients,
                    x_coefficients_by_tap=x_coefficients_by_tap,
                    technology_coefficients=tuple(float(value) for value in technology),
                    rhs_constant=rhs_constant,
                    active_residual=abs(lhs - rhs),
                ),
            )
    return rows


def _raw_pst_loss_parametric_rows(
    *,
    case: RingACCase,
    tap: int,
    loss_rows: tuple[RawPSTLossDualRow, ...],
    x_values: tuple[float, ...],
) -> tuple[RawPSTParametricRow, ...]:
    rows: tuple[RawPSTParametricRow, ...] = ()
    tap_idx = case.tap_values.index(tap)
    for loss_row in loss_rows:
        x_coefficients_by_tap = tuple(
            _loss_epigraph_linear_coefficients(case, domain_tap)
            for domain_tap in case.tap_values
        )
        x_coefficients = x_coefficients_by_tap[tap_idx]
        technology = tuple(0.0 for _ in case.tap_values)
        rhs_constant = 0.0
        lhs = _dot(x_coefficients, x_values)
        rows = rows + (
            RawPSTParametricRow(
                row_id=f"{loss_row.row_id}_positive",
                source_dual_row_id=loss_row.row_id,
                node=-1,
                quantity=loss_row.quantity,
                sign=1,
                form="W_x_ge_r_minus_T_y",
                x_coefficients=x_coefficients,
                x_coefficients_by_tap=x_coefficients_by_tap,
                technology_coefficients=technology,
                rhs_constant=rhs_constant,
                active_residual=abs(lhs - rhs_constant),
            ),
        )
    return rows


def _parametric_obbt_variable(
    case: RingACCase,
    variable_name: str,
    v_sq,
    c_var,
    s_var,
) -> tuple[Any, int]:
    if variable_name.startswith("v_sq_"):
        idx = int(variable_name.removeprefix("v_sq_"))
        if idx < 0 or idx >= case.bus_count:
            raise ValueError(f"invalid pOBBT variable {variable_name}")
        return v_sq[idx], idx
    if variable_name.startswith("cij_"):
        idx = int(variable_name.removeprefix("cij_"))
        if idx < 0 or idx >= case.branch_count:
            raise ValueError(f"invalid pOBBT variable {variable_name}")
        return c_var[idx], case.bus_count + idx
    if variable_name.startswith("sij_"):
        idx = int(variable_name.removeprefix("sij_"))
        if idx < 0 or idx >= case.branch_count:
            raise ValueError(f"invalid pOBBT variable {variable_name}")
        return s_var[idx], case.bus_count + case.branch_count + idx
    raise ValueError(f"unsupported pOBBT variable {variable_name}")


def _raw_parametric_obbt_rows(
    *,
    case: RingACCase,
    tap: int,
    constraints: tuple[tuple[str, ParametricOBBTCut, int, Any], ...],
    x_values: tuple[float, ...],
) -> tuple[RawPSTParametricRow, ...]:
    y = tuple(1.0 if domain_tap == tap else 0.0 for domain_tap in case.tap_values)
    rows: tuple[RawPSTParametricRow, ...] = ()
    for row_id, cut, x_index, _constraint in constraints:
        x_coefficients = tuple(
            float(value) for value in cut.q_coefficients
        ) + (0.0,)
        lhs = _dot(tuple(float(value) for value in cut.r_coefficients), y) + _dot(
            x_coefficients,
            x_values,
        )
        rows = rows + (
            RawPSTParametricRow(
                row_id=row_id,
                source_dual_row_id=row_id,
                node=-1,
                quantity=f"parametric_obbt_{cut.sense}",
                sign=1,
                form="R_y_plus_Q_x_ge_rhs_parametric_obbt",
                x_coefficients=x_coefficients,
                x_coefficients_by_tap=tuple(
                    x_coefficients for _domain_tap in case.tap_values
                ),
                technology_coefficients=tuple(
                    float(value) for value in cut.r_coefficients
                ),
                rhs_constant=float(cut.rhs),
                active_residual=max(0.0, float(cut.rhs) - lhs),
            ),
        )
    return rows


def _raw_parametric_obbt_dual_rows(
    constraints: tuple[tuple[str, ParametricOBBTCut, int, Any], ...],
) -> tuple[RawPSTBalanceDualRow, ...]:
    rows: tuple[RawPSTBalanceDualRow, ...] = ()
    for row_id, cut, _x_index, constraint in constraints:
        dual_value = _scalar_dual(getattr(constraint, "dual_value", None))
        if not isfinite(dual_value):
            continue
        rows = rows + (
            RawPSTBalanceDualRow(
                row_id=row_id,
                node=-1,
                quantity=f"parametric_obbt_{cut.sense}",
                dual_value=dual_value,
            ),
        )
    return rows

def _total_real_injection(case: RingACCase, tap: int, v_sq, c_var, s_var):
    return sum(
        _balance_exprs(case, tap, node, v_sq, c_var, s_var)[0]
        for node in range(case.bus_count)
    )

def _angle_envelope_constraints(case: RingACCase, bounds: Bounds, c_var, s_var, theta_var):
    constraints = []
    for idx, branch in enumerate(case.branches):
        c_bounds = bounds[f"cij_{idx}"]
        s_bounds = bounds[f"sij_{idx}"]
        theta_diff = theta_var[branch.from_bus] - theta_var[branch.to_bus]
        for plane_idx, plane in enumerate(compute_at_planes(c_bounds, s_bounds)):
            plane_expr = plane.gamma + plane.alpha * c_var[idx] + plane.beta * s_var[idx]
            constraint = theta_diff <= plane_expr if plane.is_upper else theta_diff >= plane_expr
            constraints.append((f"angle_envelope_branch_{idx}_{plane_idx}", constraint))
    return tuple(constraints)


def _edge_minor_ec_planes(
    cii_bounds: tuple[float, float],
    cjj_bounds: tuple[float, float],
    cij_bounds: tuple[float, float],
    sij_bounds: tuple[float, float],
) -> tuple[tuple[int, int, float, float, float, float, float, float], ...]:
    cii_lo, cii_hi = cii_bounds
    cjj_lo, cjj_hi = cjj_bounds
    cij_lo, cij_hi = cij_bounds
    sij_lo, sij_hi = sij_bounds
    if min(cii_lo, cjj_lo) <= 0.0:
        raise ValueError("Kocuk EC rows require positive voltage-square lower bounds")
    if cii_lo > cii_hi or cjj_lo > cjj_hi or cij_lo >= cij_hi or sij_lo >= sij_hi:
        raise ValueError("Kocuk EC rows require ordered nondegenerate c/s bounds")

    eta_1 = math.sqrt(cjj_lo) / (math.sqrt(cii_lo) + math.sqrt(cii_hi))
    delta_1 = math.sqrt(cii_lo) / (math.sqrt(cjj_lo) + math.sqrt(cjj_hi))
    v_1 = math.sqrt(cii_lo * cjj_lo) - eta_1 * cii_lo - delta_1 * cjj_lo
    eta_2 = math.sqrt(cjj_hi) / (math.sqrt(cii_lo) + math.sqrt(cii_hi))
    delta_2 = math.sqrt(cii_hi) / (math.sqrt(cjj_lo) + math.sqrt(cjj_hi))
    v_2 = math.sqrt(cii_hi * cjj_hi) - eta_2 * cii_hi - delta_2 * cjj_hi

    corner_ll = math.sqrt(cij_lo * cij_lo + sij_lo * sij_lo)
    corner_lh = math.sqrt(cij_lo * cij_lo + sij_hi * sij_hi)
    corner_hl = math.sqrt(cij_hi * cij_hi + sij_lo * sij_lo)
    corner_hh = math.sqrt(cij_hi * cij_hi + sij_hi * sij_hi)
    omega_total = corner_hh + corner_ll - corner_hl - corner_lh
    omega = (corner_hl - corner_ll) / (cij_hi - cij_lo)
    omega_prime = (corner_hh - corner_lh) / (cij_hi - cij_lo)
    eta_3 = omega if omega_total < 0.0 else omega_prime
    delta_3 = (corner_lh - corner_ll) / (sij_hi - sij_lo)
    v_3 = corner_ll - eta_3 * cij_lo - delta_3 * sij_lo
    eta_4 = omega_prime if omega_total < 0.0 else omega
    delta_4 = (corner_hh - corner_hl) / (sij_hi - sij_lo)
    v_4 = corner_hh - eta_4 * cij_hi - delta_4 * sij_hi

    g_planes = ((1, v_1, eta_1, delta_1), (2, v_2, eta_2, delta_2))
    f_planes = ((3, v_3, eta_3, delta_3), (4, v_4, eta_4, delta_4))
    return tuple(
        (m_idx, n_idx, f_v, f_eta, f_delta, g_v, g_eta, g_delta)
        for m_idx, g_v, g_eta, g_delta in g_planes
        for n_idx, f_v, f_eta, f_delta in f_planes
    )


def _edge_minor_ec_constraints(case: RingACCase, bounds: Bounds, v_sq, c_var, s_var):
    constraints = []
    voltage_bounds = (0.81, 1.21)
    for idx, branch in enumerate(case.branches):
        for m_idx, n_idx, f_v, f_eta, f_delta, g_v, g_eta, g_delta in _edge_minor_ec_planes(
            voltage_bounds,
            voltage_bounds,
            bounds[f"cij_{idx}"],
            bounds[f"sij_{idx}"],
        ):
            f_expr = f_v + f_eta * c_var[idx] + f_delta * s_var[idx]
            g_expr = g_v + g_eta * v_sq[branch.from_bus] + g_delta * v_sq[branch.to_bus]
            constraints.append((
                f"edge_minor_ec_branch_{idx}_m{m_idx}_n{n_idx}",
                f_expr >= g_expr,
            ))
    return tuple(constraints)


def _cycle_mccormick_constraints(
    cuts: tuple[RingCycleMcCormickCut, ...],
    c_var,
    s_var,
    v_sq,
):
    constraints = []
    for cut in cuts:
        lhs = sum(
            cut.alpha[2 * local_idx] * c_var[branch_idx]
            + cut.alpha[2 * local_idx + 1] * cut.s_signs[local_idx] * s_var[branch_idx]
            for local_idx, branch_idx in enumerate(cut.branch_indices)
        ) + sum(
            cut.voltage_alpha[local_idx] * v_sq[bus_idx]
            for local_idx, bus_idx in enumerate(cut.cycle)
        )
        constraints.append((cut.cut_id, lhs >= cut.beta))
    return tuple(constraints)


def _cycle_sdp_constraints(
    cuts: tuple[RingCycleSDPCut, ...],
    c_var,
    s_var,
    v_sq,
):
    constraints = []
    for cut in cuts:
        lhs = sum(
            cut.alpha[2 * local_idx] * c_var[branch_idx]
            + cut.alpha[2 * local_idx + 1] * cut.s_signs[local_idx] * s_var[branch_idx]
            for local_idx, branch_idx in enumerate(cut.branch_indices)
        ) + sum(
            cut.alpha[2 * len(cut.branch_indices) + local_idx] * v_sq[bus_idx]
            for local_idx, bus_idx in enumerate(cut.cycle)
        )
        constraints.append((cut.cut_id, lhs >= cut.beta))
    return tuple(constraints)


def _solve_problem(problem: cp.Problem, solver_name: str) -> tuple[str, float]:
    kwargs = {"solver": solver_name}
    if solver_name == "CLARABEL":
        kwargs.update(
            tol_gap_abs=1e-10,
            tol_gap_rel=1e-10,
            tol_feas=1e-10,
            max_iter=500,
        )
    elif solver_name == "GUROBI":
        kwargs["QCPDual"] = 1
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        value = problem.solve(**kwargs)
    return problem.status, float(value) if value is not None else float("inf")

def _solve_with_fallback(problem: cp.Problem, requested_solver: str) -> tuple[str, str, float]:
    solver_candidates = tuple(
        dict.fromkeys(
            solver
            for solver in (requested_solver, "CLARABEL", "GUROBI")
            if solver in cp.installed_solvers()
        )
    )
    last_error: Exception | None = None
    last_outcome: tuple[str, str, float] | None = None
    for solver_name in solver_candidates:
        try:
            status, value = _solve_problem(problem, solver_name)
        except Exception as exc:
            last_error = exc
            continue
        last_outcome = (solver_name, status, value)
        if status in SOLVED_STATUSES:
            return last_outcome
    if last_outcome is not None:
        return last_outcome
    if last_error is not None:
        raise last_error
    raise RuntimeError("no conic solver is installed")

def _angle_residuals(
    case: RingACCase,
    c_values: tuple[float, ...],
    s_values: tuple[float, ...],
    theta_values: tuple[float, ...],
) -> tuple[float, ...]:
    residuals: tuple[float, ...] = ()
    for idx, branch in enumerate(case.branches):
        theta_diff = theta_values[branch.from_bus] - theta_values[branch.to_bus]
        raw = theta_diff - math.atan2(s_values[idx], c_values[idx])
        residuals = residuals + (abs(math.atan2(math.sin(raw), math.cos(raw))),)
    return residuals


def solve_ring_socp_node(
    case: RingACCase,
    tap: int,
    bounds: Bounds,
    *,
    solver_name: str | None = None,
    angle_constraint_ids: frozenset[str] | None = None,
    cycle_mccormick_cuts: tuple[RingCycleMcCormickCut, ...] = (),
    cycle_sdp_cuts: tuple[RingCycleSDPCut, ...] = (),
    parametric_obbt_cuts: tuple[ParametricOBBTCut, ...] = (),
    objective_variable: tuple[str, int] | None = None,
    objective_sense: str = "min",
) -> RingSOCPNodeResult:
    bus_count = case.bus_count
    branch_count = case.branch_count
    v_sq = cp.Variable(bus_count, name="v_sq")
    c_var = cp.Variable(branch_count, name="c")
    s_var = cp.Variable(branch_count, name="s")
    theta_var = cp.Variable(bus_count, name="theta")
    abs_theta = cp.Variable(bus_count - 1, name="abs_theta")
    vdev = cp.Variable(name="vdev")
    loss = cp.Variable(name="loss")

    constraints = []
    constraint_specs: list[tuple[str, str, bool, bool, Any]] = []

    def add_constraint(
        row_id: str,
        category: str,
        constraint: Any,
        *,
        pst_dependent: bool = False,
        exported_parametric: bool = False,
    ) -> Any:
        constraints.append(constraint)
        constraint_specs.append(
            (row_id, category, pst_dependent, exported_parametric, constraint)
        )
        return constraint

    add_constraint("v_sq_lower", "box_bound", v_sq >= 0.81)
    add_constraint("v_sq_upper", "box_bound", v_sq <= 1.21)
    add_constraint("slack_voltage_square", "reference", v_sq[0] == 1.0)
    add_constraint("slack_angle", "reference", theta_var[0] == 0.0)
    for node in range(1, bus_count):
        abs_idx = node - 1
        add_constraint(
            f"abs_theta_{node}_positive",
            "absolute_value",
            abs_theta[abs_idx] >= theta_var[node],
        )
        add_constraint(
            f"abs_theta_{node}_negative",
            "absolute_value",
            abs_theta[abs_idx] >= -theta_var[node],
        )
        add_constraint(
            f"abs_theta_{node}_nonnegative",
            "nonnegative",
            abs_theta[abs_idx] >= 0.0,
        )
    add_constraint("vdev_nonnegative", "nonnegative", vdev >= 0.0)
    add_constraint("loss_nonnegative", "nonnegative", loss >= 0.0)
    for idx, branch in enumerate(case.branches):
        c_lo, c_hi = bounds[f"cij_{idx}"]
        s_lo, s_hi = bounds[f"sij_{idx}"]
        add_constraint(f"c_branch_{idx}_lower", "box_bound", c_var[idx] >= c_lo)
        add_constraint(f"c_branch_{idx}_upper", "box_bound", c_var[idx] <= c_hi)
        add_constraint(f"s_branch_{idx}_lower", "box_bound", s_var[idx] >= s_lo)
        add_constraint(f"s_branch_{idx}_upper", "box_bound", s_var[idx] <= s_hi)
        add_constraint(
            f"edge_soc_branch_{idx}",
            "edge_soc",
            cp.SOC(
                0.5 * (v_sq[branch.from_bus] + v_sq[branch.to_bus]),
                cp.hstack([
                    0.5 * (v_sq[branch.from_bus] - v_sq[branch.to_bus]),
                    c_var[idx],
                    s_var[idx],
                ]),
            ),
        )
    for row_id, edge_minor_constraint in _edge_minor_ec_constraints(
        case,
        bounds,
        v_sq,
        c_var,
        s_var,
    ):
        add_constraint(row_id, "edge_minor_ec", edge_minor_constraint)
    for row_id, cycle_mccormick_constraint in _cycle_mccormick_constraints(
        cycle_mccormick_cuts,
        c_var,
        s_var,
        v_sq,
    ):
        add_constraint(row_id, "cycle_mccormick_sep", cycle_mccormick_constraint)
    for row_id, cycle_sdp_constraint in _cycle_sdp_constraints(
        cycle_sdp_cuts,
        c_var,
        s_var,
        v_sq,
    ):
        add_constraint(row_id, "cycle_sdp_sep", cycle_sdp_constraint)
    for row_id, angle_constraint in _angle_envelope_constraints(
        case,
        bounds,
        c_var,
        s_var,
        theta_var,
    ):
        if angle_constraint_ids is not None and row_id not in angle_constraint_ids:
            continue
        add_constraint(row_id, "angle_envelope", angle_constraint)
    y = tuple(1.0 if domain_tap == tap else 0.0 for domain_tap in case.tap_values)
    raw_parametric_obbt_constraints: tuple[
        tuple[str, ParametricOBBTCut, int, Any], ...
    ] = ()
    for cut_idx, cut in enumerate(parametric_obbt_cuts):
        variable, x_index = _parametric_obbt_variable(
            case,
            cut.variable_name,
            v_sq,
            c_var,
            s_var,
        )
        bound = cut.bound_value(y)
        constraint = variable >= bound if cut.sense == "lower" else variable <= bound
        row_id = f"parametric_obbt_{cut_idx}_{cut.sense}_{cut.variable_name}"
        add_constraint(
            row_id,
            "parametric_obbt",
            constraint,
            pst_dependent=True,
            exported_parametric=True,
        )
        raw_parametric_obbt_constraints = raw_parametric_obbt_constraints + (
            (row_id, cut, x_index, constraint),
        )
    loss_epigraph_constraint = loss >= _total_real_injection(case, tap, v_sq, c_var, s_var)
    for node in range(1, bus_count):
        add_constraint(
            f"vdev_node_{node}_positive",
            "voltage_deviation",
            vdev >= 0.5 * (v_sq[node] - 1.0),
        )
        add_constraint(
            f"vdev_node_{node}_negative",
            "voltage_deviation",
            vdev >= -0.5 * (v_sq[node] - 1.0),
        )
    add_constraint(
        "loss_epigraph_total_real_injection",
        "loss_epigraph",
        loss_epigraph_constraint,
        pst_dependent=True,
        exported_parametric=True,
    )
    raw_pst_loss_constraints: tuple[tuple[str, str, Any], ...] = (
        ("loss_epigraph_total_real_injection", "loss_epigraph", loss_epigraph_constraint),
    )
    raw_pst_balance_constraints: tuple[tuple[str, int, str, Any], ...] = ()
    for node in range(1, bus_count):
        p_expr, q_expr = _balance_exprs(case, tap, node, v_sq, c_var, s_var)
        p_load, q_load = case.pq_loads[node]
        p_constraint = p_expr + p_load == 0.0
        q_constraint = q_expr + q_load == 0.0
        pst_dependent = _node_incident_to_pst(case, node)
        add_constraint(
            f"balance_p_node_{node}",
            "power_balance",
            p_constraint,
            pst_dependent=pst_dependent,
            exported_parametric=pst_dependent,
        )
        add_constraint(
            f"balance_q_node_{node}",
            "power_balance",
            q_constraint,
            pst_dependent=pst_dependent,
            exported_parametric=pst_dependent,
        )
        if pst_dependent:
            raw_pst_balance_constraints = raw_pst_balance_constraints + (
                (f"balance_p_node_{node}", node, "p", p_constraint),
                (f"balance_q_node_{node}", node, "q", q_constraint),
            )

    if objective_variable is None:
        objective_expr = (
            case.loss_weight * loss
            + case.angle_weight * cp.sum(abs_theta) / (bus_count - 1)
            + case.voltage_weight * vdev
        )
    else:
        variable_name, variable_index = objective_variable
        if variable_name == "cij":
            objective_expr = c_var[variable_index]
        elif variable_name == "sij":
            objective_expr = s_var[variable_index]
        else:
            raise ValueError("objective_variable must target 'cij' or 'sij'")
        if objective_sense == "max":
            objective_expr = -objective_expr
        elif objective_sense != "min":
            raise ValueError("objective_sense must be 'min' or 'max'")
    objective = cp.Minimize(objective_expr)
    problem = cp.Problem(objective, constraints)
    requested = solver_name if solver_name is not None else preferred_conic_solver()
    actual_solver, status, value = _solve_with_fallback(problem, requested)
    dual_audit = audit_problem_duals(constraints, value)
    if (
        v_sq.value is None
        or c_var.value is None
        or s_var.value is None
        or theta_var.value is None
        or abs_theta.value is None
        or vdev.value is None
        or loss.value is None
    ):
        nan_v = tuple(float("nan") for _ in range(bus_count))
        nan_e = tuple(float("nan") for _ in range(branch_count))
        return RingSOCPNodeResult(
            tap=tap,
            solver_name=actual_solver,
            solver_status=status,
            dual_available=False,
            dual_constraint_count=0,
            dual_soc_constraint_count=0,
            dual_objective_value=float("nan"),
            dual_objective_gap=float("inf"),
            dual_objective_source="unavailable",
            raw_pst_balance_dual_rows=(),
            raw_pst_balance_dual_row_count=0,
            raw_pst_balance_dual_status="UNAVAILABLE",
            max_raw_pst_balance_dual_abs=0.0,
            raw_pst_loss_dual_rows=(),
            raw_pst_loss_dual_row_count=0,
            raw_pst_loss_dual_status="UNAVAILABLE",
            max_raw_pst_loss_dual_abs=0.0,
            raw_pst_constraint_dual_row_count=0,
            max_raw_pst_constraint_dual_abs=0.0,
            raw_pst_parametric_rows=(),
            raw_pst_parametric_row_count=0,
            raw_pst_parametric_row_status="UNAVAILABLE",
            max_raw_pst_parametric_row_residual=float("inf"),
            raw_constraint_inventory_rows=(),
            raw_constraint_inventory_status="UNAVAILABLE",
            raw_constraint_inventory_row_count=0,
            raw_constraint_inventory_dual_constraint_count=0,
            raw_constraint_inventory_soc_constraint_count=0,
            raw_constraint_inventory_pst_dependent_count=0,
            raw_constraint_inventory_exported_parametric_count=0,
            raw_constraint_inventory_unexported_count=0,
            raw_constraint_inventory_category_counts=(),
            raw_constraint_inventory_dual_objective_sum=float("nan"),
            raw_constraint_inventory_dual_objective_gap=float("inf"),
            raw_constraint_inventory_category_dual_objective_contributions=(),
            raw_affine_recourse_rows=(),
            raw_affine_recourse_status="UNAVAILABLE",
            raw_affine_recourse_row_count=0,
            raw_affine_recourse_unexported_conic_count=0,
            max_raw_affine_recourse_residual=float("inf"),
            raw_affine_recourse_category_counts=(),
            raw_conic_recourse_rows=(),
            raw_conic_recourse_status="UNAVAILABLE",
            raw_conic_recourse_row_count=0,
            max_raw_conic_recourse_residual=float("inf"),
            raw_conic_recourse_category_counts=(),
            raw_recourse_unexported_count=0,
            objective_value=value,
            bus_count=bus_count,
            branch_count=branch_count,
            v_sq=nan_v,
            c_values=nan_e,
            s_values=nan_e,
            theta_values=nan_v,
            angle_residuals=(),
            max_angle_residual=float("inf"),
            max_soc_violation=float("inf"),
            max_p_balance_residual=float("inf"),
            max_q_balance_residual=float("inf"),
            abs_theta_values=tuple(float("nan") for _ in range(bus_count - 1)),
            voltage_deviation_value=float("nan"),
            loss_value=float("nan"),
        )
    values = (
        tuple(float(item) for item in v_sq.value.tolist()),
        tuple(float(item) for item in c_var.value.tolist()),
        tuple(float(item) for item in s_var.value.tolist()),
        tuple(float(item) for item in theta_var.value.tolist()),
        tuple(float(item) for item in abs_theta.value.tolist()),
        _scalar_value(vdev.value),
        _scalar_value(loss.value),
    )
    angle_residuals = _angle_residuals(case, values[1], values[2], values[3])
    max_p, max_q, max_soc = ring_lifted_residuals(case, tap, values[0], values[1], values[2])
    raw_balance_rows = _raw_pst_balance_rows(raw_pst_balance_constraints)
    raw_parametric_obbt_dual_rows = _raw_parametric_obbt_dual_rows(
        raw_parametric_obbt_constraints
    )
    raw_pst_rows = raw_balance_rows + raw_parametric_obbt_dual_rows
    raw_pst_loss_rows = _raw_pst_loss_rows(raw_pst_loss_constraints)
    x_values = _x_vector(values[0], values[1], values[2], values[6])
    raw_pst_parametric_rows = (
        _raw_pst_balance_parametric_rows(
            case=case,
            tap=tap,
            balance_rows=raw_balance_rows,
            x_values=x_values,
        )
        + _raw_pst_loss_parametric_rows(
            case=case,
            tap=tap,
            loss_rows=raw_pst_loss_rows,
            x_values=x_values,
        )
        + _raw_parametric_obbt_rows(
            case=case,
            tap=tap,
            constraints=raw_parametric_obbt_constraints,
            x_values=x_values,
        )
    )
    max_balance_dual = max((abs(row.dual_value) for row in raw_pst_rows), default=0.0)
    max_loss_dual = max((abs(row.dual_value) for row in raw_pst_loss_rows), default=0.0)
    inventory_rows = _raw_constraint_inventory(tuple(constraint_specs))
    dual_inventory_rows = tuple(row for row in inventory_rows if row.dual_entry_count > 0)
    recourse_specs = _recourse_specs(
        v_sq,
        c_var,
        s_var,
        theta_var,
        abs_theta,
        vdev,
        loss,
    )
    raw_affine_recourse_values = _recourse_values(
        values[0],
        values[1],
        values[2],
        values[3],
        values[4],
        values[5],
        values[6],
    )
    raw_affine_rows = _raw_affine_recourse_rows(
        tuple(constraint_specs),
        recourse_specs,
        raw_affine_recourse_values,
    )
    raw_conic_rows = _raw_conic_recourse_rows(
        tuple(constraint_specs),
        recourse_specs,
        raw_affine_recourse_values,
    )
    raw_dual_objective_sum = float(
        sum(row.dual_objective_contribution for row in inventory_rows)
    )
    raw_dual_objective_gap = abs(raw_dual_objective_sum - dual_audit.dual_objective_value)
    return RingSOCPNodeResult(
        tap=tap,
        solver_name=actual_solver,
        solver_status=status,
        dual_available=status in SOLVED_STATUSES and dual_audit.dual_constraint_count > 0,
        dual_constraint_count=dual_audit.dual_constraint_count,
        dual_soc_constraint_count=dual_audit.dual_soc_constraint_count,
        dual_objective_value=dual_audit.dual_objective_value,
        dual_objective_gap=dual_audit.dual_objective_gap,
        dual_objective_source=dual_audit.dual_objective_source,
        raw_pst_balance_dual_rows=raw_pst_rows,
        raw_pst_balance_dual_row_count=len(raw_pst_rows),
        raw_pst_balance_dual_status=(
            "PST_DEPENDENT_BALANCE_DUAL_ROWS_EXTRACTED_NOT_PARAMETRIC_CUT"
            if raw_pst_rows else "NO_PST_DEPENDENT_BALANCE_DUAL_ROWS"
        ),
        max_raw_pst_balance_dual_abs=max_balance_dual,
        raw_pst_loss_dual_rows=raw_pst_loss_rows,
        raw_pst_loss_dual_row_count=len(raw_pst_loss_rows),
        raw_pst_loss_dual_status=(
            "PST_DEPENDENT_LOSS_EPIGRAPH_DUAL_ROWS_EXTRACTED_NOT_PARAMETRIC_CUT"
            if raw_pst_loss_rows else "NO_PST_DEPENDENT_LOSS_EPIGRAPH_DUAL_ROWS"
        ),
        max_raw_pst_loss_dual_abs=max_loss_dual,
        raw_pst_constraint_dual_row_count=len(raw_pst_rows) + len(raw_pst_loss_rows),
        max_raw_pst_constraint_dual_abs=max(max_balance_dual, max_loss_dual),
        raw_pst_parametric_rows=raw_pst_parametric_rows,
        raw_pst_parametric_row_count=len(raw_pst_parametric_rows),
        raw_pst_parametric_row_status=(
            "PST_BALANCE_AND_LOSS_EPIGRAPH_EXPORTED_AS_FINITE_DOMAIN_ROWS"
            if raw_pst_parametric_rows else "NO_PST_PARAMETRIC_ROWS"
        ),
        max_raw_pst_parametric_row_residual=max(
            (row.active_residual for row in raw_pst_parametric_rows),
            default=float("inf"),
        ),
        raw_constraint_inventory_rows=inventory_rows,
        raw_constraint_inventory_status=(
            "ALL_SOLVER_CONSTRAINTS_AUDITED_NOT_ALL_EXPORTED_AS_CUTS"
            if len(dual_inventory_rows) == dual_audit.dual_constraint_count
            else "RAW_CONSTRAINT_INVENTORY_MISMATCH"
        ),
        raw_constraint_inventory_row_count=len(inventory_rows),
        raw_constraint_inventory_dual_constraint_count=len(dual_inventory_rows),
        raw_constraint_inventory_soc_constraint_count=sum(
            1 for row in dual_inventory_rows if row.cone_type == "soc"
        ),
        raw_constraint_inventory_pst_dependent_count=sum(
            1 for row in dual_inventory_rows if row.pst_dependent
        ),
        raw_constraint_inventory_exported_parametric_count=sum(
            1 for row in dual_inventory_rows if row.exported_parametric
        ),
        raw_constraint_inventory_unexported_count=sum(
            1 for row in dual_inventory_rows if not row.exported_parametric
        ),
        raw_constraint_inventory_category_counts=_category_counts(inventory_rows),
        raw_constraint_inventory_dual_objective_sum=raw_dual_objective_sum,
        raw_constraint_inventory_dual_objective_gap=float(raw_dual_objective_gap),
        raw_constraint_inventory_category_dual_objective_contributions=(
            _category_dual_objective_contributions(inventory_rows)
        ),
        raw_affine_recourse_rows=raw_affine_rows,
        raw_affine_recourse_status=(
            "NON_SOC_AFFINE_ROWS_EXPORTED_SOC_CONIC_ROWS_PENDING"
            if raw_affine_rows else "NO_AFFINE_RECOURSE_ROWS_EXPORTED"
        ),
        raw_affine_recourse_row_count=len(raw_affine_rows),
        raw_affine_recourse_unexported_conic_count=sum(
            1 for row in dual_inventory_rows if row.cone_type == "soc"
        ),
        max_raw_affine_recourse_residual=max(
            (row.active_residual for row in raw_affine_rows),
            default=float("inf"),
        ),
        raw_affine_recourse_category_counts=_affine_recourse_category_counts(
            inventory_rows,
            raw_affine_rows,
        ),
        raw_conic_recourse_rows=raw_conic_rows,
        raw_conic_recourse_status=(
            "SOC_CONIC_ROWS_EXPORTED_NOT_MASTER_CUTS"
            if raw_conic_rows else "NO_SOC_CONIC_RECOURSE_ROWS_EXPORTED"
        ),
        raw_conic_recourse_row_count=len(raw_conic_rows),
        max_raw_conic_recourse_residual=max(
            (row.active_residual for row in raw_conic_rows),
            default=float("inf"),
        ),
        raw_conic_recourse_category_counts=_conic_recourse_category_counts(
            inventory_rows,
            raw_conic_rows,
        ),
        raw_recourse_unexported_count=_raw_recourse_unexported_count(
            inventory_rows,
            raw_affine_rows,
            raw_conic_rows,
        ),
        objective_value=value,
        bus_count=bus_count,
        branch_count=branch_count,
        v_sq=values[0],
        c_values=values[1],
        s_values=values[2],
        theta_values=values[3],
        angle_residuals=angle_residuals,
        max_angle_residual=max(angle_residuals, default=float("inf")),
        max_soc_violation=max_soc,
        max_p_balance_residual=max_p,
        max_q_balance_residual=max_q,
        abs_theta_values=values[4],
        voltage_deviation_value=values[5],
        loss_value=values[6],
    )
