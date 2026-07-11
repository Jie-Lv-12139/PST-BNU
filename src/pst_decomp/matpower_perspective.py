from __future__ import annotations

import math
import warnings
from dataclasses import dataclass
from math import isfinite
from typing import Any, Literal, Sequence

import cvxpy as cp
import numpy as np

from .at_envelopes import compute_at_planes
from .kocuk_edge import edge_minor_ec_planes
from .matpower_kocuk import build_matpower_root_bounds
from .matpower_network import MatpowerPSTCase, branch_admittance
from .matpower_semantics import (
    dispatchable_load_power_factor_ratio,
    generator_capability_lines,
    supported_angle_interval,
)
from .parametric_obbt import ParametricOBBTCut
from .ring_socp_duals import audit_problem_duals
from .spatial_branching import Bounds


SOLVED_STATUSES = {"optimal", "optimal_inaccurate"}


@dataclass(frozen=True)
class MatpowerPerspectiveRecourseCut:
    coefficients: tuple[float, ...]
    constant: float
    anchor: tuple[float, ...]
    primal_objective: float
    dual_objective: float
    dual_objective_gap: float
    solver_status: str

    def value(self, y: Sequence[int | float]) -> float:
        if len(y) != len(self.coefficients):
            raise ValueError("perspective cut y width mismatch")
        return float(
            self.constant
            + sum(coefficient * float(value) for coefficient, value in zip(self.coefficients, y))
        )


@dataclass(frozen=True)
class MatpowerPerspectiveRootFloor:
    status: str
    floor_value: float
    tap_vectors: tuple[tuple[int, ...], ...]
    cuts: tuple[MatpowerPerspectiveRecourseCut, ...]
    max_dual_objective_gap: float

    @property
    def cut_count(self) -> int:
        return len(self.cuts)


@dataclass(frozen=True)
class MatpowerPerspectiveOBBTPool:
    status: str
    variable_names: tuple[str, ...]
    cuts: tuple[ParametricOBBTCut, ...]
    anchor_count: int
    max_dual_objective_gap: float


@dataclass(frozen=True)
class MatpowerDirectDisjunctionModel:
    problem: Any
    selector: Any
    variables: Any
    x_names: tuple[str, ...]
    constraints: tuple[Any, ...]
    parametric_obbt_cut_count: int


@dataclass(frozen=True)
class _PerspectiveVariables:
    v_sq: Any
    c_var: Any
    s_var: Any
    theta: Any
    pg: Any
    qg: Any
    p_quadratic_cost: Any
    q_quadratic_cost: Any
    z: Any


def build_matpower_direct_disjunction_model(
    study: MatpowerPSTCase,
    *,
    bounds: Bounds | None = None,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
) -> MatpowerDirectDisjunctionModel:
    spatial_bounds = bounds or build_matpower_root_bounds(study)
    case = study.network
    tap_count = study.tap_vector_count
    names = _x_names(study)
    lower, upper = _x_bounds(study, spatial_bounds)
    selector = cp.Variable(tap_count, boolean=True, name="matpower_direct_selector")
    variables = _make_variables(
        len(case.buses),
        len(case.branches),
        len(case.generators),
        tap_count,
        len(names),
    )
    x = cp.hstack((variables.v_sq, variables.c_var, variables.s_var))
    constraints: list[Any] = [
        cp.sum(selector) == 1.0,
        *(variables.z[idx, :] >= lower * selector[idx] for idx in range(tap_count)),
        *(variables.z[idx, :] <= upper * selector[idx] for idx in range(tap_count)),
        x == cp.sum(variables.z, axis=0),
    ]
    _add_aggregate_constraints(study, spatial_bounds, variables, constraints)
    _add_global_parametric_obbt_constraints(
        names,
        selector,
        x,
        tuple(parametric_obbt_cuts),
        constraints,
    )
    objective, _constant, _sign = _perspective_objective(
        study,
        variables,
        names,
        None,
        "lower",
    )
    return MatpowerDirectDisjunctionModel(
        problem=cp.Problem(cp.Minimize(objective), constraints),
        selector=selector,
        variables=variables,
        x_names=names,
        constraints=tuple(constraints),
        parametric_obbt_cut_count=len(parametric_obbt_cuts),
    )


@dataclass(frozen=True)
class _PerspectiveModel:
    problem: cp.Problem
    constraints: tuple[Any, ...]
    lower_links: tuple[Any, ...]
    upper_links: tuple[Any, ...]
    variables: _PerspectiveVariables
    x_names: tuple[str, ...]
    y_anchor: tuple[float, ...]
    lower_bounds: np.ndarray
    upper_bounds: np.ndarray
    objective_constant: float
    objective_sign: float


def build_matpower_perspective_root_floor(
    study: MatpowerPSTCase,
    *,
    bounds: Bounds | None = None,
    core_weight: float = 0.9,
) -> MatpowerPerspectiveRootFloor:
    spatial_bounds = bounds or build_matpower_root_bounds(study)
    anchors = _core_anchors(study.tap_vector_count, core_weight)
    cuts = tuple(
        solve_matpower_perspective_recourse_cut(
            study,
            anchor,
            bounds=spatial_bounds,
        )
        for anchor in anchors
    )
    basis_values = tuple(
        max(
            cut.value(tuple(1 if idx == tap_idx else 0 for idx in range(study.tap_vector_count)))
            for cut in cuts
        )
        for tap_idx in range(study.tap_vector_count)
    )
    max_gap = max((cut.dual_objective_gap for cut in cuts), default=float("inf"))
    return MatpowerPerspectiveRootFloor(
        status=(
            "PASS"
            if cuts
            and all(cut.solver_status in SOLVED_STATUSES for cut in cuts)
            and max_gap <= 1e-4
            else "SOLVER_WARNING"
        ),
        floor_value=min(basis_values, default=float("-inf")),
        tap_vectors=study.tap_vectors(),
        cuts=cuts,
        max_dual_objective_gap=max_gap,
    )


def build_matpower_perspective_obbt_pool(
    study: MatpowerPSTCase,
    *,
    bounds: Bounds | None = None,
    core_weight: float = 0.9,
    variable_names: Sequence[str] | None = None,
) -> MatpowerPerspectiveOBBTPool:
    spatial_bounds = bounds or build_matpower_root_bounds(study)
    names = tuple(variable_names or _default_obbt_names(study))
    anchors = _core_anchors(study.tap_vector_count, core_weight)
    cuts: tuple[ParametricOBBTCut, ...] = ()
    gaps: tuple[float, ...] = ()
    for anchor in anchors:
        for variable_name in names:
            for sense in ("lower", "upper"):
                cut, gap = _solve_obbt_cut_with_gap(
                    study,
                    anchor,
                    bounds=spatial_bounds,
                    variable_name=variable_name,
                    sense=sense,
                )
                cuts += (cut,)
                gaps += (gap,)
    max_gap = max(gaps, default=float("inf"))
    return MatpowerPerspectiveOBBTPool(
        status="PASS" if cuts and max_gap <= 1e-4 else "SOLVER_WARNING",
        variable_names=names,
        cuts=cuts,
        anchor_count=len(anchors),
        max_dual_objective_gap=max_gap,
    )


def solve_matpower_perspective_recourse_cut(
    study: MatpowerPSTCase,
    y_anchor: Sequence[float],
    *,
    bounds: Bounds | None = None,
) -> MatpowerPerspectiveRecourseCut:
    model = _build_problem(
        study,
        _normalise_anchor(study, y_anchor),
        bounds or build_matpower_root_bounds(study),
        variable_name=None,
        sense="lower",
    )
    primal, dual, gap = _solve(model)
    coefficients = _link_gradient(model)
    certified_dual = dual - gap - 1e-8
    constant = certified_dual - sum(
        coefficient * value
        for coefficient, value in zip(coefficients, model.y_anchor)
    )
    return MatpowerPerspectiveRecourseCut(
        coefficients=coefficients,
        constant=float(constant),
        anchor=model.y_anchor,
        primal_objective=primal,
        dual_objective=dual,
        dual_objective_gap=gap,
        solver_status=str(model.problem.status),
    )


def solve_matpower_perspective_obbt_cut(
    study: MatpowerPSTCase,
    y_anchor: Sequence[float],
    *,
    variable_name: str,
    sense: Literal["lower", "upper"],
    bounds: Bounds | None = None,
) -> ParametricOBBTCut:
    cut, _gap = _solve_obbt_cut_with_gap(
        study,
        _normalise_anchor(study, y_anchor),
        bounds=bounds or build_matpower_root_bounds(study),
        variable_name=variable_name,
        sense=sense,
    )
    return cut


def _solve_obbt_cut_with_gap(
    study,
    y_anchor,
    *,
    bounds,
    variable_name,
    sense,
):
    model = _build_problem(
        study,
        _normalise_anchor(study, y_anchor),
        bounds,
        variable_name=variable_name,
        sense=sense,
    )
    _primal, dual, gap = _solve(model)
    gradient = _link_gradient(model)
    certified_dual = dual - gap - 1e-8
    value_constant = certified_dual - sum(
        coefficient * value
        for coefficient, value in zip(gradient, model.y_anchor)
    )
    variable_index = model.x_names.index(variable_name)
    unit = tuple(
        1.0 if idx == variable_index else 0.0
        for idx in range(len(model.x_names))
    )
    if sense == "lower":
        bound_coefficients = gradient
        bound_constant = value_constant
        r_coefficients = tuple(-value for value in gradient)
        q_coefficients = unit
        rhs = value_constant
    else:
        bound_coefficients = tuple(-value for value in gradient)
        bound_constant = -value_constant
        r_coefficients = bound_coefficients
        q_coefficients = tuple(-value for value in unit)
        rhs = value_constant
    dual_values = tuple(
        float(value)
        for constraint in model.lower_links + model.upper_links
        for value in np.asarray(constraint.dual_value, dtype=float).ravel()
    )
    return (
        ParametricOBBTCut(
            sense=sense,
            variable_name=variable_name,
            variable_index=variable_index,
            bound_coefficients=tuple(float(value) for value in bound_coefficients),
            bound_constant=float(bound_constant),
            r_coefficients=tuple(float(value) for value in r_coefficients),
            q_coefficients=tuple(float(value) for value in q_coefficients),
            rhs=float(rhs),
            dual=dual_values,
            source_dual_status=f"matpower_perspective:{model.problem.status}:gap={gap:.17g}",
        ),
        gap,
    )


def _normalise_anchor(study, y_anchor) -> tuple[float, ...]:
    y = tuple(float(value) for value in y_anchor)
    if len(y) != study.tap_vector_count:
        raise ValueError("perspective anchor width must match the tap-vector domain")
    if any(not isfinite(value) or value < -1e-10 for value in y):
        raise ValueError("perspective anchor must be finite and nonnegative")
    if abs(sum(y) - 1.0) > 1e-8:
        raise ValueError("perspective anchor must lie on the simplex")
    return y


def _core_anchors(tap_count: int, core_weight: float) -> tuple[tuple[float, ...], ...]:
    if tap_count < 2:
        raise ValueError("perspective anchors require at least two tap vectors")
    if not 1.0 / tap_count < core_weight < 1.0:
        raise ValueError("core_weight must lie between uniform and one")
    uniform = tuple(1.0 / tap_count for _ in range(tap_count))
    residual = (1.0 - core_weight) / (tap_count - 1)
    return (uniform,) + tuple(
        tuple(core_weight if idx == core else residual for idx in range(tap_count))
        for core in range(tap_count)
    )


def _x_names(study) -> tuple[str, ...]:
    case = study.network
    return (
        tuple(f"v_sq_{idx}" for idx in range(len(case.buses)))
        + tuple(f"cij_{idx}" for idx in range(len(case.branches)))
        + tuple(f"sij_{idx}" for idx in range(len(case.branches)))
    )


def _default_obbt_names(study) -> tuple[str, ...]:
    return (
        tuple(f"cij_{idx}" for idx, branch in enumerate(study.network.branches) if branch.status > 0)
        + tuple(f"sij_{idx}" for idx, branch in enumerate(study.network.branches) if branch.status > 0)
    )


def _x_bounds(study, bounds) -> tuple[np.ndarray, np.ndarray]:
    case = study.network
    lower = (
        tuple(bus.vmin**2 for bus in case.buses)
        + tuple(bounds[f"cij_{idx}"][0] for idx in range(len(case.branches)))
        + tuple(bounds[f"sij_{idx}"][0] for idx in range(len(case.branches)))
    )
    upper = (
        tuple(bus.vmax**2 for bus in case.buses)
        + tuple(bounds[f"cij_{idx}"][1] for idx in range(len(case.branches)))
        + tuple(bounds[f"sij_{idx}"][1] for idx in range(len(case.branches)))
    )
    return np.asarray(lower), np.asarray(upper)


def _build_problem(study, y_anchor, bounds, *, variable_name, sense) -> _PerspectiveModel:
    case = study.network
    bus_count = len(case.buses)
    branch_count = len(case.branches)
    generator_count = len(case.generators)
    tap_count = study.tap_vector_count
    names = _x_names(study)
    lower, upper = _x_bounds(study, bounds)
    y = cp.Parameter(tap_count, nonneg=True, value=np.asarray(y_anchor))
    variables = _make_variables(bus_count, branch_count, generator_count, tap_count, len(names))
    x = cp.hstack((variables.v_sq, variables.c_var, variables.s_var))
    lower_links = tuple(variables.z[idx, :] >= lower * y[idx] for idx in range(tap_count))
    upper_links = tuple(variables.z[idx, :] <= upper * y[idx] for idx in range(tap_count))
    constraints: list[Any] = [*lower_links, *upper_links, x == cp.sum(variables.z, axis=0)]
    _add_aggregate_constraints(study, bounds, variables, constraints)
    objective, objective_constant, objective_sign = _perspective_objective(
        study, variables, names, variable_name, sense
    )
    return _PerspectiveModel(
        problem=cp.Problem(cp.Minimize(objective), constraints),
        constraints=tuple(constraints),
        lower_links=lower_links,
        upper_links=upper_links,
        variables=variables,
        x_names=names,
        y_anchor=tuple(y_anchor),
        lower_bounds=lower,
        upper_bounds=upper,
        objective_constant=objective_constant,
        objective_sign=objective_sign,
    )


def _make_variables(bus_count, branch_count, generator_count, tap_count, x_dim):
    return _PerspectiveVariables(
        v_sq=cp.Variable(bus_count, name="matpower_perspective_v_sq"),
        c_var=cp.Variable(branch_count, name="matpower_perspective_c"),
        s_var=cp.Variable(branch_count, name="matpower_perspective_s"),
        theta=cp.Variable(bus_count, name="matpower_perspective_theta"),
        pg=cp.Variable(generator_count, name="matpower_perspective_pg"),
        qg=cp.Variable(generator_count, name="matpower_perspective_qg"),
        p_quadratic_cost=cp.Variable(generator_count, name="matpower_perspective_p_cost"),
        q_quadratic_cost=cp.Variable(generator_count, name="matpower_perspective_q_cost"),
        z=cp.Variable((tap_count, x_dim), name="matpower_perspective_z"),
    )


def _add_global_parametric_obbt_constraints(
    names,
    selector,
    x,
    cuts,
    constraints,
) -> None:
    for cut in cuts:
        if len(cut.bound_coefficients) != int(selector.shape[0]):
            raise ValueError("parametric OBBT selector width mismatch")
        try:
            variable_index = names.index(cut.variable_name)
        except ValueError as exc:
            raise ValueError(
                f"unknown parametric OBBT variable: {cut.variable_name}"
            ) from exc
        bound = cut.bound_constant + cp.sum(
            cp.multiply(np.asarray(cut.bound_coefficients), selector)
        )
        constraints.append(
            x[variable_index] >= bound
            if cut.sense == "lower"
            else x[variable_index] <= bound
        )


def _add_aggregate_constraints(study, bounds, variables, constraints) -> None:
    case = study.network
    positions = {bus.bus_id: idx for idx, bus in enumerate(case.buses)}
    reference = positions[case.reference_bus_id]
    constraints.append(variables.theta[reference] == 0.0)
    for idx, bus in enumerate(case.buses):
        constraints.extend((variables.v_sq[idx] >= bus.vmin**2, variables.v_sq[idx] <= bus.vmax**2))
    _add_generator_constraints(case, variables, constraints)
    flow_by_tap = tuple(
        tuple(
            _z_branch_flows(study, tap_idx, tap_vector, branch_idx, variables.z, positions)
            for branch_idx in range(len(case.branches))
        )
        for tap_idx, tap_vector in enumerate(study.tap_vectors())
    )
    for branch_idx, branch in enumerate(case.branches):
        if branch.status <= 0:
            constraints.extend((variables.c_var[branch_idx] == 0.0, variables.s_var[branch_idx] == 0.0))
            continue
        from_idx, to_idx = positions[branch.from_bus], positions[branch.to_bus]
        constraints.append(cp.SOC(
            0.5 * (variables.v_sq[from_idx] + variables.v_sq[to_idx]),
            cp.hstack((
                0.5 * (variables.v_sq[from_idx] - variables.v_sq[to_idx]),
                variables.c_var[branch_idx],
                variables.s_var[branch_idx],
            )),
        ))
        interval = supported_angle_interval(branch)
        if interval is not None:
            constraints.extend((
                variables.c_var[branch_idx] >= 0.0,
                variables.s_var[branch_idx] >= math.tan(math.radians(interval[0])) * variables.c_var[branch_idx],
                variables.s_var[branch_idx] <= math.tan(math.radians(interval[1])) * variables.c_var[branch_idx],
            ))
        _add_edge_and_at(study, bounds, branch_idx, variables, constraints, positions)
        aggregate_flows = tuple(
            sum(flow_by_tap[tap_idx][branch_idx][quantity] for tap_idx in range(study.tap_vector_count))
            for quantity in range(4)
        )
        if branch.rate_a_mva > 0.0:
            constraints.extend((
                cp.SOC(branch.rate_a_mva, cp.hstack(aggregate_flows[:2])),
                cp.SOC(branch.rate_a_mva, cp.hstack(aggregate_flows[2:])),
            ))
    _add_perspective_balances(study, variables, constraints, flow_by_tap)


def _add_generator_constraints(case, variables, constraints) -> None:
    for idx, generator in enumerate(case.generators):
        if generator.status > 0:
            constraints.extend((
                variables.pg[idx] >= generator.pmin_mw,
                variables.pg[idx] <= generator.pmax_mw,
                variables.qg[idx] >= generator.qmin_mvar,
                variables.qg[idx] <= generator.qmax_mvar,
            ))
        else:
            constraints.extend((variables.pg[idx] == 0.0, variables.qg[idx] == 0.0))
        capability = generator_capability_lines(generator)
        if capability:
            upper, lower = capability
            constraints.extend((
                variables.qg[idx] <= upper.slope * variables.pg[idx] + upper.intercept,
                variables.qg[idx] >= lower.slope * variables.pg[idx] + lower.intercept,
            ))
        power_factor = dispatchable_load_power_factor_ratio(generator)
        if power_factor is not None:
            constraints.append(variables.qg[idx] == power_factor * variables.pg[idx])
    _add_cost_soc_constraints(case, variables, constraints)


def _add_cost_soc_constraints(case, variables, constraints) -> None:
    count = len(case.generators)
    active_costs = case.generator_costs[:count]
    reactive_costs = case.generator_costs[count:]
    for idx, generator in enumerate(case.generators):
        p_cost = active_costs[idx]
        p_quadratic = _quadratic_coefficient(p_cost)
        if generator.status > 0 and p_quadratic > 1e-12:
            constraints.append(cp.SOC(
                variables.p_quadratic_cost[idx] + 1.0,
                cp.hstack((2.0 * math.sqrt(p_quadratic) * variables.pg[idx], variables.p_quadratic_cost[idx] - 1.0)),
            ))
        else:
            constraints.append(variables.p_quadratic_cost[idx] == 0.0)
        q_cost = reactive_costs[idx] if idx < len(reactive_costs) else None
        q_quadratic = _quadratic_coefficient(q_cost) if q_cost is not None else 0.0
        if generator.status > 0 and q_quadratic > 1e-12:
            constraints.append(cp.SOC(
                variables.q_quadratic_cost[idx] + 1.0,
                cp.hstack((2.0 * math.sqrt(q_quadratic) * variables.qg[idx], variables.q_quadratic_cost[idx] - 1.0)),
            ))
        else:
            constraints.append(variables.q_quadratic_cost[idx] == 0.0)


def _z_branch_flows(study, tap_idx, tap_vector, branch_idx, z, positions):
    case = study.network
    branch = case.branches[branch_idx]
    if branch.status <= 0:
        return 0.0, 0.0, 0.0, 0.0
    bus_count, branch_count = len(case.buses), len(case.branches)
    from_idx, to_idx = positions[branch.from_bus], positions[branch.to_bus]
    v_from = z[tap_idx, from_idx]
    v_to = z[tap_idx, to_idx]
    c_value = z[tap_idx, bus_count + branch_idx]
    s_value = z[tap_idx, bus_count + branch_count + branch_idx]
    admittance = branch_admittance(branch, shift_deg=study.branch_shift_deg(branch_idx, tap_vector))
    pf = case.base_mva * (admittance.yff.real * v_from + admittance.yft.real * c_value + admittance.yft.imag * s_value)
    qf = case.base_mva * (-admittance.yff.imag * v_from - admittance.yft.imag * c_value + admittance.yft.real * s_value)
    pt = case.base_mva * (admittance.ytt.real * v_to + admittance.ytf.real * c_value - admittance.ytf.imag * s_value)
    qt = case.base_mva * (-admittance.ytt.imag * v_to - admittance.ytf.imag * c_value - admittance.ytf.real * s_value)
    return pf, qf, pt, qt


def _add_edge_and_at(study, bounds, branch_idx, variables, constraints, positions):
    case = study.network
    branch = case.branches[branch_idx]
    from_idx, to_idx = positions[branch.from_bus], positions[branch.to_bus]
    from_bus, to_bus = case.buses[from_idx], case.buses[to_idx]
    for _m, _n, f_v, f_eta, f_delta, g_v, g_eta, g_delta in edge_minor_ec_planes(
        (from_bus.vmin**2, from_bus.vmax**2),
        (to_bus.vmin**2, to_bus.vmax**2),
        bounds[f"cij_{branch_idx}"],
        bounds[f"sij_{branch_idx}"],
    ):
        constraints.append(
            f_v + f_eta * variables.c_var[branch_idx] + f_delta * variables.s_var[branch_idx]
            >= g_v + g_eta * variables.v_sq[from_idx] + g_delta * variables.v_sq[to_idx]
        )
    if supported_angle_interval(branch) is None:
        return
    theta_difference = variables.theta[from_idx] - variables.theta[to_idx]
    for plane in compute_at_planes(bounds[f"cij_{branch_idx}"], bounds[f"sij_{branch_idx}"]):
        affine = plane.gamma + plane.alpha * variables.c_var[branch_idx] + plane.beta * variables.s_var[branch_idx]
        constraints.append(theta_difference <= affine if plane.is_upper else theta_difference >= affine)


def _add_perspective_balances(study, variables, constraints, flow_by_tap) -> None:
    case = study.network
    for bus_idx, bus in enumerate(case.buses):
        generators = tuple(idx for idx, generator in enumerate(case.generators) if generator.bus_id == bus.bus_id)
        outgoing = tuple(idx for idx, branch in enumerate(case.branches) if branch.status > 0 and branch.from_bus == bus.bus_id)
        incoming = tuple(idx for idx, branch in enumerate(case.branches) if branch.status > 0 and branch.to_bus == bus.bus_id)
        p_flow = sum(
            flow_by_tap[tap_idx][branch_idx][0]
            for tap_idx in range(study.tap_vector_count)
            for branch_idx in outgoing
        ) + sum(
            flow_by_tap[tap_idx][branch_idx][2]
            for tap_idx in range(study.tap_vector_count)
            for branch_idx in incoming
        )
        q_flow = sum(
            flow_by_tap[tap_idx][branch_idx][1]
            for tap_idx in range(study.tap_vector_count)
            for branch_idx in outgoing
        ) + sum(
            flow_by_tap[tap_idx][branch_idx][3]
            for tap_idx in range(study.tap_vector_count)
            for branch_idx in incoming
        )
        constraints.extend((
            sum(variables.pg[idx] for idx in generators) - bus.pd_mw == p_flow + bus.gs_mw_at_1pu * variables.v_sq[bus_idx],
            sum(variables.qg[idx] for idx in generators) - bus.qd_mvar == q_flow - bus.bs_mvar_at_1pu * variables.v_sq[bus_idx],
        ))


def _perspective_objective(study, variables, names, variable_name, sense):
    if variable_name is not None:
        if variable_name not in names:
            raise ValueError(f"unknown perspective variable: {variable_name}")
        index = names.index(variable_name)
        x = cp.hstack((variables.v_sq, variables.c_var, variables.s_var))
        sign = 1.0 if sense == "lower" else -1.0
        return sign * x[index], 0.0, sign
    case = study.network
    count = len(case.generators)
    active_costs = case.generator_costs[:count]
    reactive_costs = case.generator_costs[count:]
    expression = 0.0
    constant = 0.0
    for idx, generator in enumerate(case.generators):
        if generator.status <= 0:
            continue
        quadratic, linear, fixed = _cost_coefficients(active_costs[idx])
        expression += variables.p_quadratic_cost[idx] + linear * variables.pg[idx]
        constant += fixed
        if idx < len(reactive_costs):
            q_quadratic, q_linear, q_fixed = _cost_coefficients(reactive_costs[idx])
            expression += variables.q_quadratic_cost[idx] + q_linear * variables.qg[idx]
            constant += q_fixed
    return expression + constant, constant, 1.0


def _cost_coefficients(cost):
    if cost.model != 2 or len(cost.coefficients) > 3:
        raise ValueError("perspective model requires quadratic polynomial costs")
    coefficients = (0.0,) * (3 - len(cost.coefficients)) + cost.coefficients
    if coefficients[0] < -1e-12:
        raise ValueError("generator cost must be convex")
    return coefficients


def _quadratic_coefficient(cost) -> float:
    return float(_cost_coefficients(cost)[0])


def _solve(model: _PerspectiveModel) -> tuple[float, float, float]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        model.problem.solve(solver="CLARABEL")
    if model.problem.status not in SOLVED_STATUSES or model.problem.value is None:
        raise ValueError(f"perspective SOCP failed: {model.problem.status}")
    primal = float(model.problem.value)
    audit = audit_problem_duals(list(model.constraints), primal)
    dual = audit.dual_objective_value + model.objective_constant
    return primal, dual, abs(primal - dual)


def _link_gradient(model: _PerspectiveModel) -> tuple[float, ...]:
    lower_duals = np.vstack([
        np.asarray(constraint.dual_value, dtype=float)
        for constraint in model.lower_links
    ])
    upper_duals = np.vstack([
        np.asarray(constraint.dual_value, dtype=float)
        for constraint in model.upper_links
    ])
    gradient = np.sum(
        lower_duals * model.lower_bounds[None, :]
        - upper_duals * model.upper_bounds[None, :],
        axis=1,
    )
    return tuple(float(value) for value in gradient)
