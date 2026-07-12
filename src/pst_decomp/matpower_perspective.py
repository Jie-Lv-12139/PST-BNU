from __future__ import annotations

import math
import warnings
from dataclasses import dataclass
from math import isfinite
from typing import Any, Literal, Sequence

import cvxpy as cp
import numpy as np
from scipy.optimize import linprog

from .at_envelopes import compute_at_planes
from .kocuk_edge import edge_minor_ec_planes
from .matpower_kocuk import _add_voltage_generator_constraints, build_matpower_root_bounds
from .matpower_kocuk_cost import add_kocuk_quadratic_cost_constraints, build_kocuk_objective
from .matpower_network import MatpowerPSTCase, branch_admittance
from .matpower_semantics import supported_angle_interval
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
    selector_block_sizes: tuple[int, ...]
    selector_width: int
    anchor_count: int
    local_copy_count: int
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
    z: tuple[Any, ...]


@dataclass(frozen=True)
class _PerspectiveLink:
    lower: Any
    upper: Any
    lower_bounds: tuple[float, ...]
    upper_bounds: tuple[float, ...]


def build_matpower_direct_disjunction_model(
    study: MatpowerPSTCase,
    *,
    bounds: Bounds | None = None,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
) -> MatpowerDirectDisjunctionModel:
    spatial_bounds = bounds or build_matpower_root_bounds(study)
    layout = study.selector_layout
    names = _x_names(study)
    selector = cp.Variable(layout.width, boolean=True, name="matpower_direct_selector")
    variables = _make_variables(study)
    x = cp.hstack((variables.v_sq, variables.c_var, variables.s_var))
    links, aggregate_links = _local_copy_links(study, spatial_bounds, variables, selector)
    constraints: list[Any] = [
        *(
            cp.sum(selector[layout.block_slice(device_index)]) == 1.0
            for device_index in range(len(layout.block_sizes))
        ),
        *(link.lower for link in links),
        *(link.upper for link in links),
        *aggregate_links,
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
    links: tuple[_PerspectiveLink, ...]
    variables: _PerspectiveVariables
    x_names: tuple[str, ...]
    y_anchor: tuple[float, ...]
    objective_constant: float
    objective_sign: float


def build_matpower_perspective_root_floor(
    study: MatpowerPSTCase,
    *,
    bounds: Bounds | None = None,
    core_weight: float = 0.9,
) -> MatpowerPerspectiveRootFloor:
    spatial_bounds = bounds or build_matpower_root_bounds(study)
    layout = study.selector_layout
    anchors = _factorized_anchors(layout, core_weight)
    cuts = tuple(
        solve_matpower_perspective_recourse_cut(
            study,
            anchor,
            bounds=spatial_bounds,
        )
        for anchor in anchors
    )
    floor_value = _solve_perspective_floor(layout, cuts)
    max_gap = max((cut.dual_objective_gap for cut in cuts), default=float("inf"))
    return MatpowerPerspectiveRootFloor(
        status=(
            "PASS"
            if cuts
            and all(cut.solver_status in SOLVED_STATUSES for cut in cuts)
            and max_gap <= 1e-4
            else "SOLVER_WARNING"
        ),
        floor_value=floor_value,
        selector_block_sizes=layout.block_sizes,
        selector_width=layout.width,
        anchor_count=len(anchors),
        local_copy_count=4 * layout.width,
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
    anchors = _factorized_anchors(study.selector_layout, core_weight)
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
        for link in model.links
        for constraint in (link.lower, link.upper)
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
    try:
        y = tuple(float(value) for value in y_anchor)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("perspective anchor must contain finite numbers") from exc
    layout = study.selector_layout
    if len(y) != layout.width:
        raise ValueError("perspective anchor width must match the selector layout")
    if any(not isfinite(value) or value < 0.0 for value in y):
        raise ValueError("perspective anchor must be finite and nonnegative")
    if any(
        abs(sum(y[layout.block_slice(device_index)]) - 1.0) > 1e-8
        for device_index in range(len(layout.block_sizes))
    ):
        raise ValueError("each perspective anchor block must sum to one")
    return y


def _factorized_anchors(layout, core_weight: float) -> tuple[tuple[float, ...], ...]:
    try:
        weight = float(core_weight)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("core weight must be finite") from exc
    if not isfinite(weight):
        raise ValueError("core weight must be finite")
    nontrivial_sizes = tuple(size for size in layout.block_sizes if size > 1)
    if any(not 1.0 / size < weight < 1.0 for size in nontrivial_sizes):
        raise ValueError("core weight must lie between local uniform and one")

    uniform = tuple(
        1.0 / size
        for size in layout.block_sizes
        for _ in range(size)
    )
    heavy = tuple(
        tuple(
            (
                weight
                if block_index == device_index and index == local_index
                else (1.0 - weight) / (size - 1)
                if block_index == device_index
                else 1.0 / size
            )
            for block_index, size in enumerate(layout.block_sizes)
            for index in range(size)
        )
        for device_index, device_size in enumerate(layout.block_sizes)
        if device_size > 1
        for local_index in range(device_size)
    )
    return (uniform,) + heavy


def _solve_perspective_floor(layout, cuts) -> float:
    variable_count = layout.width + 1
    objective = np.zeros(variable_count)
    objective[-1] = 1.0
    inequalities = np.asarray(
        [tuple(cut.coefficients) + (-1.0,) for cut in cuts],
        dtype=float,
    )
    inequality_rhs = np.asarray([-cut.constant for cut in cuts], dtype=float)
    equalities = np.zeros((len(layout.block_sizes), variable_count))
    for device_index in range(len(layout.block_sizes)):
        equalities[device_index, layout.block_slice(device_index)] = 1.0
    result = linprog(
        objective,
        A_ub=inequalities,
        b_ub=inequality_rhs,
        A_eq=equalities,
        b_eq=np.ones(len(layout.block_sizes)),
        bounds=((0.0, 1.0),) * layout.width + ((None, None),),
        method="highs",
    )
    if not result.success or result.fun is None or not isfinite(float(result.fun)):
        raise ValueError(f"perspective floor LP failed: {result.message}")
    return float(result.fun)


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


def _build_problem(study, y_anchor, bounds, *, variable_name, sense) -> _PerspectiveModel:
    layout = study.selector_layout
    names = _x_names(study)
    y = cp.Parameter(layout.width, nonneg=True, value=np.asarray(y_anchor))
    variables = _make_variables(study)
    links, aggregate_links = _local_copy_links(study, bounds, variables, y)
    constraints: list[Any] = [
        *(link.lower for link in links),
        *(link.upper for link in links),
        *aggregate_links,
    ]
    _add_aggregate_constraints(study, bounds, variables, constraints)
    objective, objective_constant, objective_sign = _perspective_objective(
        study, variables, names, variable_name, sense
    )
    return _PerspectiveModel(
        problem=cp.Problem(cp.Minimize(objective), constraints),
        constraints=tuple(constraints),
        links=links,
        variables=variables,
        x_names=names,
        y_anchor=tuple(y_anchor),
        objective_constant=objective_constant,
        objective_sign=objective_sign,
    )


def _make_variables(study):
    case = study.network
    return _PerspectiveVariables(
        v_sq=cp.Variable(len(case.buses), name="matpower_perspective_v_sq"),
        c_var=cp.Variable(len(case.branches), name="matpower_perspective_c"),
        s_var=cp.Variable(len(case.branches), name="matpower_perspective_s"),
        theta=cp.Variable(len(case.buses), name="matpower_perspective_theta"),
        pg=cp.Variable(len(case.generators), name="matpower_perspective_pg"),
        qg=cp.Variable(len(case.generators), name="matpower_perspective_qg"),
        p_quadratic_cost=cp.Variable(
            len(case.generators), name="matpower_perspective_p_cost"
        ),
        q_quadratic_cost=cp.Variable(
            len(case.generators), name="matpower_perspective_q_cost"
        ),
        z=tuple(
            cp.Variable(
                (len(device.tap_values), 4),
                name=f"matpower_perspective_z_{device_index}",
            )
            for device_index, device in enumerate(study.pst_devices)
        ),
    )


def _local_copy_links(study, bounds, variables, selector):
    case = study.network
    layout = study.selector_layout
    positions = {bus.bus_id: idx for idx, bus in enumerate(case.buses)}
    links: tuple[_PerspectiveLink, ...] = ()
    aggregate_links: tuple[Any, ...] = ()
    for device_index, device in enumerate(study.pst_devices):
        branch = case.branches[device.branch_index]
        from_idx, to_idx = positions[branch.from_bus], positions[branch.to_bus]
        lower = (
            case.buses[from_idx].vmin**2,
            case.buses[to_idx].vmin**2,
            bounds[f"cij_{device.branch_index}"][0],
            bounds[f"sij_{device.branch_index}"][0],
        )
        upper = (
            case.buses[from_idx].vmax**2,
            case.buses[to_idx].vmax**2,
            bounds[f"cij_{device.branch_index}"][1],
            bounds[f"sij_{device.branch_index}"][1],
        )
        block_start = layout.block_slice(device_index).start
        device_links = tuple(
            _PerspectiveLink(
                lower=variables.z[device_index][local_index, :]
                >= cp.multiply(np.asarray(lower), selector[block_start + local_index]),
                upper=variables.z[device_index][local_index, :]
                <= cp.multiply(np.asarray(upper), selector[block_start + local_index]),
                lower_bounds=lower,
                upper_bounds=upper,
            )
            for local_index in range(len(device.tap_values))
        )
        shared = cp.hstack((
            variables.v_sq[from_idx],
            variables.v_sq[to_idx],
            variables.c_var[device.branch_index],
            variables.s_var[device.branch_index],
        ))
        links += device_links
        aggregate_links += (cp.sum(variables.z[device_index], axis=0) == shared,)
    return links, aggregate_links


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
    add = lambda _row_id, _category, constraint: constraints.append(constraint)
    _add_voltage_generator_constraints(case, variables, add)
    add_kocuk_quadratic_cost_constraints(case, variables, add)
    flows = _branch_flows(study, variables, positions)
    for branch_idx, branch in enumerate(case.branches):
        if branch.status <= 0:
            constraints.extend((
                variables.c_var[branch_idx] == 0.0,
                variables.s_var[branch_idx] == 0.0,
            ))
            continue
        from_idx, to_idx = positions[branch.from_bus], positions[branch.to_bus]
        c_lower, c_upper = bounds[f"cij_{branch_idx}"]
        s_lower, s_upper = bounds[f"sij_{branch_idx}"]
        constraints.extend((
            variables.c_var[branch_idx] >= c_lower,
            variables.c_var[branch_idx] <= c_upper,
            variables.s_var[branch_idx] >= s_lower,
            variables.s_var[branch_idx] <= s_upper,
        ))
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
                variables.s_var[branch_idx]
                >= math.tan(math.radians(interval[0]))
                * variables.c_var[branch_idx],
                variables.s_var[branch_idx]
                <= math.tan(math.radians(interval[1]))
                * variables.c_var[branch_idx],
            ))
        _add_edge_and_at(study, bounds, branch_idx, variables, constraints, positions)
        if branch.rate_a_mva > 0.0:
            constraints.extend((
                cp.SOC(branch.rate_a_mva, cp.hstack(flows[branch_idx][:2])),
                cp.SOC(branch.rate_a_mva, cp.hstack(flows[branch_idx][2:])),
            ))
    _add_balances(study, variables, constraints, flows)


def _branch_flows(study, variables, positions):
    case = study.network
    device_by_branch = {
        device.branch_index: device_index
        for device_index, device in enumerate(study.pst_devices)
    }
    return tuple(
        (0.0, 0.0, 0.0, 0.0)
        if branch.status <= 0
        else _pst_branch_flows(study, device_by_branch[branch_index], variables)
        if branch_index in device_by_branch
        else _shared_branch_flows(case, branch_index, variables, positions)
        for branch_index, branch in enumerate(case.branches)
    )


def _pst_branch_flows(study, device_index, variables):
    case = study.network
    device = study.pst_devices[device_index]
    branch = case.branches[device.branch_index]
    local_flows = tuple(
        _local_tap_flows(
            case,
            branch,
            device.shift_deg(tap),
            variables.z[device_index][local_index, :],
        )
        for local_index, tap in enumerate(device.tap_values)
    )
    return tuple(sum(flow[quantity] for flow in local_flows) for quantity in range(4))


def _local_tap_flows(case, branch, additional_shift_deg, local_copy):
    return _flow_expressions(
        case,
        branch_admittance(branch, shift_deg=branch.angle_deg + additional_shift_deg),
        local_copy[0],
        local_copy[1],
        local_copy[2],
        local_copy[3],
    )


def _shared_branch_flows(case, branch_index, variables, positions):
    branch = case.branches[branch_index]
    from_idx, to_idx = positions[branch.from_bus], positions[branch.to_bus]
    return _flow_expressions(
        case,
        branch_admittance(branch, shift_deg=branch.angle_deg),
        variables.v_sq[from_idx],
        variables.v_sq[to_idx],
        variables.c_var[branch_index],
        variables.s_var[branch_index],
    )


def _flow_expressions(case, admittance, v_from, v_to, c_value, s_value):
    pf = case.base_mva * (
        admittance.yff.real * v_from + admittance.yft.real * c_value
        + admittance.yft.imag * s_value
    )
    qf = case.base_mva * (
        -admittance.yff.imag * v_from - admittance.yft.imag * c_value
        + admittance.yft.real * s_value
    )
    pt = case.base_mva * (
        admittance.ytt.real * v_to + admittance.ytf.real * c_value
        - admittance.ytf.imag * s_value
    )
    qt = case.base_mva * (
        -admittance.ytt.imag * v_to - admittance.ytf.imag * c_value
        - admittance.ytf.real * s_value
    )
    return pf, qf, pt, qt


def _add_edge_and_at(study, bounds, branch_idx, variables, constraints, positions):
    case = study.network
    branch = case.branches[branch_idx]
    from_idx, to_idx = positions[branch.from_bus], positions[branch.to_bus]
    from_bus, to_bus = case.buses[from_idx], case.buses[to_idx]
    if supported_angle_interval(branch) is not None:
        for _m, _n, f_v, f_eta, f_delta, g_v, g_eta, g_delta in edge_minor_ec_planes(
            (from_bus.vmin**2, from_bus.vmax**2),
            (to_bus.vmin**2, to_bus.vmax**2),
            bounds[f"cij_{branch_idx}"],
            bounds[f"sij_{branch_idx}"],
        ):
            constraints.append(
                f_v + f_eta * variables.c_var[branch_idx]
                + f_delta * variables.s_var[branch_idx]
                >= g_v + g_eta * variables.v_sq[from_idx]
                + g_delta * variables.v_sq[to_idx]
            )
    theta_difference = variables.theta[from_idx] - variables.theta[to_idx]
    for plane in compute_at_planes(bounds[f"cij_{branch_idx}"], bounds[f"sij_{branch_idx}"]):
        affine = (
            plane.gamma + plane.alpha * variables.c_var[branch_idx]
            + plane.beta * variables.s_var[branch_idx]
        )
        constraints.append(
            theta_difference <= affine
            if plane.is_upper
            else theta_difference >= affine
        )


def _add_balances(study, variables, constraints, flows) -> None:
    case = study.network
    for bus_idx, bus in enumerate(case.buses):
        generators = tuple(
            idx for idx, generator in enumerate(case.generators)
            if generator.bus_id == bus.bus_id
        )
        outgoing = tuple(
            idx for idx, branch in enumerate(case.branches)
            if branch.status > 0 and branch.from_bus == bus.bus_id
        )
        incoming = tuple(
            idx for idx, branch in enumerate(case.branches)
            if branch.status > 0 and branch.to_bus == bus.bus_id
        )
        p_flow = sum(flows[idx][0] for idx in outgoing) + sum(
            flows[idx][2] for idx in incoming
        )
        q_flow = sum(flows[idx][1] for idx in outgoing) + sum(
            flows[idx][3] for idx in incoming
        )
        constraints.extend((
            sum(variables.pg[idx] for idx in generators) - bus.pd_mw
            == p_flow + bus.gs_mw_at_1pu * variables.v_sq[bus_idx],
            sum(variables.qg[idx] for idx in generators) - bus.qd_mvar
            == q_flow - bus.bs_mvar_at_1pu * variables.v_sq[bus_idx],
        ))


def _perspective_objective(study, variables, names, variable_name, sense):
    if variable_name is not None:
        if variable_name not in names:
            raise ValueError(f"unknown perspective variable: {variable_name}")
        index = names.index(variable_name)
        x = cp.hstack((variables.v_sq, variables.c_var, variables.s_var))
        sign = 1.0 if sense == "lower" else -1.0
        return sign * x[index], 0.0, sign
    objective, constant, _mode = build_kocuk_objective(
        study.network,
        variables,
        objective_variable=None,
        objective_sense="min",
    )
    return objective, constant, 1.0


def _solve(model: _PerspectiveModel) -> tuple[float, float, float]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        model.problem.solve(
            solver="CLARABEL",
            tol_gap_abs=1e-10,
            tol_gap_rel=1e-10,
            tol_feas=1e-10,
            max_iter=1000,
        )
    if model.problem.status not in SOLVED_STATUSES or model.problem.value is None:
        raise ValueError(f"perspective SOCP failed: {model.problem.status}")
    primal = float(model.problem.value)
    audit = audit_problem_duals(list(model.constraints), primal)
    dual = audit.dual_objective_value + model.objective_constant
    return primal, dual, abs(primal - dual)


def _link_gradient(model: _PerspectiveModel) -> tuple[float, ...]:
    return tuple(
        float(
            np.dot(
                np.asarray(link.lower.dual_value, dtype=float).ravel(),
                link.lower_bounds,
            )
            - np.dot(
                np.asarray(link.upper.dual_value, dtype=float).ravel(),
                link.upper_bounds,
            )
        )
        for link in model.links
    )
