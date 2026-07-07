from __future__ import annotations

import math
import warnings
from dataclasses import dataclass
from importlib import import_module

import cvxpy as cp

from .at_envelopes import compute_at_planes
from .ring_ac_pst import RingACCase, RingACPFTapResult, _ybus
from .spatial_branching import Bounds

SOLVED_STATUSES = {"optimal", "optimal_inaccurate"}


@dataclass(frozen=True)
class RingSOCPNodeResult:
    tap: int
    solver_name: str
    solver_status: str
    dual_available: bool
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
    mean_angle = 0.5 * (abs(result.theta_1) + abs(result.theta_2))
    voltage_penalty = 0.5 * max(
        abs(result.vm_1 * result.vm_1 - 1.0),
        abs(result.vm_2 * result.vm_2 - 1.0),
    )
    return float(
        max(0.0, result.real_loss)
        + case.angle_weight * mean_angle
        + case.voltage_weight * voltage_penalty
    )


def preferred_conic_solver() -> str:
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

def _total_real_injection(case: RingACCase, tap: int, v_sq, c_var, s_var):
    return sum(
        _balance_exprs(case, tap, node, v_sq, c_var, s_var)[0]
        for node in range(case.bus_count)
    )

def _add_angle_envelopes(case: RingACCase, bounds: Bounds, c_var, s_var, theta_var):
    constraints = []
    for idx, branch in enumerate(case.branches):
        c_bounds = bounds[f"cij_{idx}"]
        s_bounds = bounds[f"sij_{idx}"]
        theta_diff = theta_var[branch.from_bus] - theta_var[branch.to_bus]
        for plane in compute_at_planes(c_bounds, s_bounds):
            plane_expr = plane.gamma + plane.alpha * c_var[idx] + plane.beta * s_var[idx]
            constraints.append(theta_diff <= plane_expr if plane.is_upper else theta_diff >= plane_expr)
    return constraints

def _solve_problem(problem: cp.Problem, solver_name: str) -> tuple[str, float]:
    kwargs = {"solver": solver_name}
    if solver_name == "GUROBI":
        kwargs["QCPDual"] = 1
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        value = problem.solve(**kwargs)
    return problem.status, float(value) if value is not None else float("inf")

def _solve_with_fallback(problem: cp.Problem, requested_solver: str) -> tuple[str, str, float]:
    for solver_name in (requested_solver, "CLARABEL"):
        try:
            status, value = _solve_problem(problem, solver_name)
        except Exception:
            if solver_name == "CLARABEL":
                raise
            continue
        return solver_name, status, value
    raise RuntimeError("unreachable solver fallback")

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


def _residuals(
    case: RingACCase,
    tap: int,
    v_values: tuple[float, ...],
    c_values: tuple[float, ...],
    s_values: tuple[float, ...],
) -> tuple[float, float, float]:
    ybus = _ybus(case, tap)
    max_p = 0.0
    max_q = 0.0
    for node in range(1, case.bus_count):
        p_value = 0.0
        q_value = 0.0
        for other in range(case.bus_count):
            y_value = ybus[node][other]
            if abs(y_value) == 0.0:
                continue
            if node == other:
                c_item, s_item = v_values[node], 0.0
            else:
                for idx, branch in enumerate(case.branches):
                    if branch.from_bus == node and branch.to_bus == other:
                        c_item, s_item = c_values[idx], s_values[idx]
                        break
                    if branch.from_bus == other and branch.to_bus == node:
                        c_item, s_item = c_values[idx], -s_values[idx]
                        break
                else:
                    raise ValueError(f"missing branch {node}->{other}")
            p_value += y_value.real * c_item + y_value.imag * s_item
            q_value += y_value.real * s_item - y_value.imag * c_item
        p_load, q_load = case.pq_loads[node]
        max_p = max(max_p, abs(p_value + p_load))
        max_q = max(max_q, abs(q_value + q_load))
    max_soc = 0.0
    for idx, branch in enumerate(case.branches):
        lhs = c_values[idx] * c_values[idx] + s_values[idx] * s_values[idx]
        rhs = v_values[branch.from_bus] * v_values[branch.to_bus]
        max_soc = max(max_soc, max(0.0, lhs - rhs))
    return max_p, max_q, max_soc


def solve_ring_socp_node(
    case: RingACCase,
    tap: int,
    bounds: Bounds,
    *,
    solver_name: str | None = None,
) -> RingSOCPNodeResult:
    bus_count = case.bus_count
    branch_count = case.branch_count
    v_sq = cp.Variable(bus_count, name="v_sq")
    c_var = cp.Variable(branch_count, name="c")
    s_var = cp.Variable(branch_count, name="s")
    theta_var = cp.Variable(bus_count, name="theta")
    abs_theta_1 = cp.Variable(name="abs_theta_1")
    abs_theta_2 = cp.Variable(name="abs_theta_2")
    vdev = cp.Variable(name="vdev")
    loss = cp.Variable(name="loss")

    constraints = [
        v_sq >= 0.81,
        v_sq <= 1.21,
        v_sq[0] == 1.0,
        theta_var[0] == 0.0,
        abs_theta_1 >= theta_var[1],
        abs_theta_1 >= -theta_var[1],
        abs_theta_2 >= theta_var[2],
        abs_theta_2 >= -theta_var[2],
        abs_theta_1 >= 0.0,
        abs_theta_2 >= 0.0,
        vdev >= 0.0,
        loss >= 0.0,
    ]
    for idx, branch in enumerate(case.branches):
        c_lo, c_hi = bounds[f"cij_{idx}"]
        s_lo, s_hi = bounds[f"sij_{idx}"]
        constraints.extend([c_var[idx] >= c_lo, c_var[idx] <= c_hi])
        constraints.extend([s_var[idx] >= s_lo, s_var[idx] <= s_hi])
        constraints.append(
            cp.SOC(
                0.5 * (v_sq[branch.from_bus] + v_sq[branch.to_bus]),
                cp.hstack([
                    0.5 * (v_sq[branch.from_bus] - v_sq[branch.to_bus]),
                    c_var[idx],
                    s_var[idx],
                ]),
            )
        )
    constraints.extend(_add_angle_envelopes(case, bounds, c_var, s_var, theta_var))
    constraints.extend([
        vdev >= 0.5 * (v_sq[1] - 1.0),
        vdev >= -0.5 * (v_sq[1] - 1.0),
        vdev >= 0.5 * (v_sq[2] - 1.0),
        vdev >= -0.5 * (v_sq[2] - 1.0),
        loss >= _total_real_injection(case, tap, v_sq, c_var, s_var),
    ])
    for node in range(1, bus_count):
        p_expr, q_expr = _balance_exprs(case, tap, node, v_sq, c_var, s_var)
        p_load, q_load = case.pq_loads[node]
        constraints.extend([p_expr + p_load == 0.0, q_expr + q_load == 0.0])

    objective = cp.Minimize(
        loss
        + case.angle_weight * 0.5 * (abs_theta_1 + abs_theta_2)
        + case.voltage_weight * vdev
    )
    problem = cp.Problem(objective, constraints)
    requested = solver_name if solver_name is not None else preferred_conic_solver()
    actual_solver, status, value = _solve_with_fallback(problem, requested)
    values = (
        tuple(float(item) for item in v_sq.value.tolist()),
        tuple(float(item) for item in c_var.value.tolist()),
        tuple(float(item) for item in s_var.value.tolist()),
        tuple(float(item) for item in theta_var.value.tolist()),
    )
    angle_residuals = _angle_residuals(case, values[1], values[2], values[3])
    max_p, max_q, max_soc = _residuals(case, tap, values[0], values[1], values[2])
    return RingSOCPNodeResult(
        tap=tap,
        solver_name=actual_solver,
        solver_status=status,
        dual_available=actual_solver == "GUROBI" and status in SOLVED_STATUSES,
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
    )
