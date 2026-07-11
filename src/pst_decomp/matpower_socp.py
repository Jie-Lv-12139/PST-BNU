from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

import cvxpy as cp
import numpy as np

from .matpower_network import MatpowerPSTCase, branch_admittance
from .matpower_semantics import (
    dispatchable_load_power_factor_ratio,
    generator_capability_lines,
    supported_angle_interval,
)


@dataclass(frozen=True)
class MatpowerSOCPResult:
    status: str
    tap_vector: tuple[int, ...]
    lower_bound: float
    solver_name: str
    solve_time_seconds: float
    pg_mw: tuple[float, ...]
    qg_mvar: tuple[float, ...]
    v_sq: tuple[float, ...]
    c_values: tuple[float, ...]
    s_values: tuple[float, ...]
    max_constraint_violation: float
    constraint_count: int


def solve_fixed_tap_socp_relaxation(
    study: MatpowerPSTCase,
    tap_vector: Sequence[int],
    *,
    solver_name: str = "CLARABEL",
) -> MatpowerSOCPResult:
    taps = study.validate_tap_vector(tap_vector)
    case = study.network
    if solver_name not in cp.installed_solvers():
        raise ValueError(f"conic solver is not installed: {solver_name}")
    bus_count = len(case.buses)
    generator_count = len(case.generators)
    branch_count = len(case.branches)
    positions = {bus.bus_id: idx for idx, bus in enumerate(case.buses)}
    v_sq = cp.Variable(bus_count, name="matpower_v_sq")
    c_var = cp.Variable(branch_count, name="matpower_c")
    s_var = cp.Variable(branch_count, name="matpower_s")
    pg = cp.Variable(generator_count, name="matpower_pg")
    qg = cp.Variable(generator_count, name="matpower_qg")
    constraints: list[object] = []

    for idx, bus in enumerate(case.buses):
        constraints.extend((
            v_sq[idx] >= bus.vmin * bus.vmin,
            v_sq[idx] <= bus.vmax * bus.vmax,
        ))
    for idx, generator in enumerate(case.generators):
        if generator.status > 0:
            constraints.extend((
                pg[idx] >= generator.pmin_mw,
                pg[idx] <= generator.pmax_mw,
                qg[idx] >= generator.qmin_mvar,
                qg[idx] <= generator.qmax_mvar,
            ))
        else:
            constraints.extend((pg[idx] == 0.0, qg[idx] == 0.0))
        capability = generator_capability_lines(generator)
        if capability:
            upper, lower = capability
            constraints.extend((
                qg[idx] <= upper.slope * pg[idx] + upper.intercept,
                qg[idx] >= lower.slope * pg[idx] + lower.intercept,
            ))
        power_factor = dispatchable_load_power_factor_ratio(generator)
        if power_factor is not None:
            constraints.append(qg[idx] == power_factor * pg[idx])

    from_p: list[object] = []
    from_q: list[object] = []
    to_p: list[object] = []
    to_q: list[object] = []
    for branch_idx, branch in enumerate(case.branches):
        if branch.status <= 0:
            from_p.append(0.0)
            from_q.append(0.0)
            to_p.append(0.0)
            to_q.append(0.0)
            constraints.extend((c_var[branch_idx] == 0.0, s_var[branch_idx] == 0.0))
            continue
        from_idx = positions[branch.from_bus]
        to_idx = positions[branch.to_bus]
        admittance = branch_admittance(
            branch,
            shift_deg=study.branch_shift_deg(branch_idx, taps),
        )
        pf = case.base_mva * (
            admittance.yff.real * v_sq[from_idx]
            + admittance.yft.real * c_var[branch_idx]
            + admittance.yft.imag * s_var[branch_idx]
        )
        qf = case.base_mva * (
            -admittance.yff.imag * v_sq[from_idx]
            - admittance.yft.imag * c_var[branch_idx]
            + admittance.yft.real * s_var[branch_idx]
        )
        pt = case.base_mva * (
            admittance.ytt.real * v_sq[to_idx]
            + admittance.ytf.real * c_var[branch_idx]
            - admittance.ytf.imag * s_var[branch_idx]
        )
        qt = case.base_mva * (
            -admittance.ytt.imag * v_sq[to_idx]
            - admittance.ytf.imag * c_var[branch_idx]
            - admittance.ytf.real * s_var[branch_idx]
        )
        from_p.append(pf)
        from_q.append(qf)
        to_p.append(pt)
        to_q.append(qt)
        constraints.append(
            cp.SOC(
                0.5 * (v_sq[from_idx] + v_sq[to_idx]),
                cp.hstack((
                    0.5 * (v_sq[from_idx] - v_sq[to_idx]),
                    c_var[branch_idx],
                    s_var[branch_idx],
                )),
            )
        )
        _add_angle_constraints(
            constraints,
            branch,
            c_var[branch_idx],
            s_var[branch_idx],
        )
        if branch.rate_a_mva > 0.0:
            constraints.extend((
                cp.SOC(branch.rate_a_mva, cp.hstack((pf, qf))),
                cp.SOC(branch.rate_a_mva, cp.hstack((pt, qt))),
            ))

    for bus_idx, bus in enumerate(case.buses):
        generator_indices = tuple(
            idx for idx, gen in enumerate(case.generators) if gen.bus_id == bus.bus_id
        )
        from_indices = tuple(
            idx for idx, branch in enumerate(case.branches) if branch.from_bus == bus.bus_id
        )
        to_indices = tuple(
            idx for idx, branch in enumerate(case.branches) if branch.to_bus == bus.bus_id
        )
        constraints.extend((
            cp.sum(pg[list(generator_indices)]) - bus.pd_mw
            == sum(from_p[idx] for idx in from_indices)
            + sum(to_p[idx] for idx in to_indices)
            + bus.gs_mw_at_1pu * v_sq[bus_idx],
            cp.sum(qg[list(generator_indices)]) - bus.qd_mvar
            == sum(from_q[idx] for idx in from_indices)
            + sum(to_q[idx] for idx in to_indices)
            - bus.bs_mvar_at_1pu * v_sq[bus_idx],
        ))

    objective = cp.Minimize(_generator_cost(case, pg, qg))
    problem = cp.Problem(objective, constraints)
    problem.solve(solver=solver_name)
    status = str(problem.status)
    if status not in {"optimal", "optimal_inaccurate"} or problem.value is None:
        return _empty_result(status, taps, solver_name, len(constraints))
    return MatpowerSOCPResult(
        status=status,
        tap_vector=taps,
        lower_bound=float(problem.value),
        solver_name=solver_name,
        solve_time_seconds=float(problem.solver_stats.solve_time or 0.0),
        pg_mw=tuple(float(value) for value in np.asarray(pg.value).ravel()),
        qg_mvar=tuple(float(value) for value in np.asarray(qg.value).ravel()),
        v_sq=tuple(float(value) for value in np.asarray(v_sq.value).ravel()),
        c_values=tuple(float(value) for value in np.asarray(c_var.value).ravel()),
        s_values=tuple(float(value) for value in np.asarray(s_var.value).ravel()),
        max_constraint_violation=_max_constraint_violation(constraints),
        constraint_count=len(constraints),
    )


def _generator_cost(case, pg, qg) -> object:
    expression = 0.0
    generator_count = len(case.generators)
    active_costs = case.generator_costs[:generator_count]
    reactive_costs = case.generator_costs[generator_count:]
    for idx, (generator, cost) in enumerate(zip(case.generators, active_costs)):
        if generator.status <= 0:
            continue
        expression += _polynomial_cost(cost, pg[idx])
    for idx, (generator, cost) in enumerate(zip(case.generators, reactive_costs)):
        if generator.status <= 0:
            continue
        expression += _polynomial_cost(cost, qg[idx])
    return expression


def _polynomial_cost(cost, variable) -> object:
    if cost.model != 2 or len(cost.coefficients) > 3:
        raise ValueError("SOCP currently requires quadratic polynomial generator costs")
    padded = (0.0,) * (3 - len(cost.coefficients)) + cost.coefficients
    quadratic, linear, constant = padded
    if quadratic < -1e-12:
        raise ValueError("generator cost must be convex")
    return quadratic * cp.square(variable) + linear * variable + constant


def _add_angle_constraints(
    constraints: list[object],
    branch,
    c_value,
    s_value,
) -> None:
    interval = supported_angle_interval(branch)
    if interval is None:
        return
    angle_min_deg, angle_max_deg = interval
    constraints.extend((
        c_value >= 0.0,
        s_value >= math.tan(math.radians(angle_min_deg)) * c_value,
        s_value <= math.tan(math.radians(angle_max_deg)) * c_value,
    ))


def _max_constraint_violation(constraints: Sequence[object]) -> float:
    violations = tuple(
        float(np.max(np.asarray(constraint.violation(), dtype=float)))
        for constraint in constraints
    )
    return max(violations, default=0.0)


def _empty_result(
    status: str,
    taps: tuple[int, ...],
    solver_name: str,
    constraint_count: int,
) -> MatpowerSOCPResult:
    return MatpowerSOCPResult(
        status=status,
        tap_vector=taps,
        lower_bound=float("inf"),
        solver_name=solver_name,
        solve_time_seconds=0.0,
        pg_mw=(),
        qg_mvar=(),
        v_sq=(),
        c_values=(),
        s_values=(),
        max_constraint_violation=float("inf"),
        constraint_count=constraint_count,
    )
