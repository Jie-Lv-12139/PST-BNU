from __future__ import annotations

import math
from dataclasses import dataclass
from math import isfinite
from typing import Literal, Sequence

import gurobipy as gp
from gurobipy import GRB

from .at_envelopes import compute_at_planes
from .kocuk_edge import edge_minor_ec_planes
from .matpower_network import MatpowerPSTCase, branch_admittance
from .matpower_semantics import (
    dispatchable_load_power_factor_ratio,
    generator_capability_lines,
    supported_angle_interval,
)
from .parametric_obbt import ParametricOBBTCut
from .spatial_branching import Bounds


@dataclass(frozen=True)
class NativeGurobiOBBTModel:
    model: gp.Model
    c_variables: tuple[gp.Var, ...]
    s_variables: tuple[gp.Var, ...]


def build_native_gurobi_obbt_model(
    study: MatpowerPSTCase,
    tap_vector: Sequence[int],
    bounds: Bounds,
    *,
    parametric_obbt_cuts: tuple[ParametricOBBTCut, ...] = (),
    solver_threads: int = 1,
    time_limit_seconds: float | None = None,
    thermal_limit_model: Literal[
        "apparent_power", "active_power"
    ] = "apparent_power",
) -> NativeGurobiOBBTModel:
    """Build the fixed-tap Kocuk OBBT projection directly in Gurobi.

    Quadratic generation-cost epigraphs are omitted because OBBT optimizes a
    branch c/s variable and those unbounded-above epigraphs do not restrict the
    projection onto the physical variables.
    """

    taps = study.validate_tap_vector(tap_vector)
    _validate_bounds(study, bounds)
    threads = _positive_integer(solver_threads, "OBBT solver threads")
    time_limit = _positive_optional_float(
        time_limit_seconds,
        "OBBT solver time limit",
    )
    if thermal_limit_model not in {"apparent_power", "active_power"}:
        raise ValueError(
            "native OBBT thermal limit model must be apparent_power or "
            "active_power"
        )

    case = study.network
    model = gp.Model("matpower_native_gurobi_obbt")
    _configure_model(model, threads, time_limit)

    v_sq = tuple(
        model.addVar(
            lb=bus.vmin**2,
            ub=bus.vmax**2,
            name=f"v_sq_{index}",
        )
        for index, bus in enumerate(case.buses)
    )
    c_variables = tuple(
        model.addVar(
            lb=bounds[f"cij_{index}"][0] if branch.status > 0 else 0.0,
            ub=bounds[f"cij_{index}"][1] if branch.status > 0 else 0.0,
            name=f"cij_{index}",
        )
        for index, branch in enumerate(case.branches)
    )
    s_variables = tuple(
        model.addVar(
            lb=bounds[f"sij_{index}"][0] if branch.status > 0 else 0.0,
            ub=bounds[f"sij_{index}"][1] if branch.status > 0 else 0.0,
            name=f"sij_{index}",
        )
        for index, branch in enumerate(case.branches)
    )
    theta = tuple(
        model.addVar(
            lb=-GRB.INFINITY,
            ub=GRB.INFINITY,
            name=f"theta_{index}",
        )
        for index in range(len(case.buses))
    )
    pg = tuple(
        model.addVar(
            lb=generator.pmin_mw if generator.status > 0 else 0.0,
            ub=generator.pmax_mw if generator.status > 0 else 0.0,
            name=f"pg_{index}",
        )
        for index, generator in enumerate(case.generators)
    )
    qg = tuple(
        model.addVar(
            lb=generator.qmin_mvar if generator.status > 0 else 0.0,
            ub=generator.qmax_mvar if generator.status > 0 else 0.0,
            name=f"qg_{index}",
        )
        for index, generator in enumerate(case.generators)
    )

    positions = {bus.bus_id: index for index, bus in enumerate(case.buses)}
    reference_position = positions[case.reference_bus_id]
    model.addConstr(theta[reference_position] == 0.0, name="reference_angle")
    _add_generator_constraints(model, case, pg, qg)

    flows: list[tuple[gp.LinExpr, gp.LinExpr, gp.LinExpr, gp.LinExpr]] = []
    for index, branch in enumerate(case.branches):
        if branch.status <= 0:
            flows.append(tuple(gp.LinExpr(0.0) for _ in range(4)))
            continue
        from_index = positions[branch.from_bus]
        to_index = positions[branch.to_bus]
        c_value = c_variables[index]
        s_value = s_variables[index]
        soc_radius = model.addVar(lb=0.0, name=f"edge_soc_radius_{index}")
        soc_difference = model.addVar(
            lb=-GRB.INFINITY,
            ub=GRB.INFINITY,
            name=f"edge_soc_difference_{index}",
        )
        model.addConstr(
            2.0 * soc_radius == v_sq[from_index] + v_sq[to_index],
            name=f"edge_soc_radius_definition_{index}",
        )
        model.addConstr(
            2.0 * soc_difference == v_sq[from_index] - v_sq[to_index],
            name=f"edge_soc_difference_definition_{index}",
        )
        model.addQConstr(
            soc_difference * soc_difference
            + c_value * c_value
            + s_value * s_value
            <= soc_radius * soc_radius,
            name=f"edge_soc_{index}",
        )
        interval = supported_angle_interval(branch)
        if interval is not None:
            model.addConstr(c_value >= 0.0, name=f"angle_c_positive_{index}")
            model.addConstr(
                s_value >= math.tan(math.radians(interval[0])) * c_value,
                name=f"angle_min_{index}",
            )
            model.addConstr(
                s_value <= math.tan(math.radians(interval[1])) * c_value,
                name=f"angle_max_{index}",
            )
        flow_expressions = _branch_flow_expressions(
            study,
            taps,
            index,
            v_sq,
            c_variables,
            s_variables,
            positions,
        )
        active_flow_limit = (
            branch.rate_a_mva
            if branch.rate_a_mva > 0.0 else GRB.INFINITY
        )
        branch_flows = tuple(
            model.addVar(
                lb=(
                    -active_flow_limit
                    if flow_name in {"pf", "pt"}
                    or thermal_limit_model == "apparent_power"
                    else -GRB.INFINITY
                ),
                ub=(
                    active_flow_limit
                    if flow_name in {"pf", "pt"}
                    or thermal_limit_model == "apparent_power"
                    else GRB.INFINITY
                ),
                name=f"{flow_name}_{index}",
            )
            for flow_name in ("pf", "qf", "pt", "qt")
        )
        for flow_name, flow_variable, flow_expression in zip(
            ("pf", "qf", "pt", "qt"),
            branch_flows,
            flow_expressions,
        ):
            model.addConstr(
                flow_variable == flow_expression,
                name=f"{flow_name}_definition_{index}",
            )
        flows.append(branch_flows)
        if (
            branch.rate_a_mva > 0.0
            and thermal_limit_model == "apparent_power"
        ):
            pf, qf, pt, qt = branch_flows
            model.addQConstr(
                pf * pf + qf * qf <= branch.rate_a_mva**2,
                name=f"thermal_from_{index}",
            )
            model.addQConstr(
                pt * pt + qt * qt <= branch.rate_a_mva**2,
                name=f"thermal_to_{index}",
            )

    _add_edge_minor_constraints(
        model,
        study,
        bounds,
        v_sq,
        c_variables,
        s_variables,
        positions,
    )
    _add_angle_envelopes(
        model,
        study,
        bounds,
        theta,
        c_variables,
        s_variables,
        positions,
    )
    _add_parametric_obbt_constraints(
        model,
        study,
        taps,
        parametric_obbt_cuts,
        v_sq,
        c_variables,
        s_variables,
    )
    _add_balance_constraints(model, study, v_sq, pg, qg, tuple(flows))
    model.update()
    return NativeGurobiOBBTModel(
        model=model,
        c_variables=c_variables,
        s_variables=s_variables,
    )


def _configure_model(
    model: gp.Model,
    threads: int,
    time_limit: float | None,
) -> None:
    model.Params.OutputFlag = 0
    model.Params.Threads = threads
    model.Params.QCPDual = 0
    model.Params.NumericFocus = 1
    model.Params.Presolve = 2
    model.Params.Aggregate = 1
    model.Params.ScaleFlag = 2
    model.Params.BarQCPConvTol = 1e-8
    model.Params.BarConvTol = 1e-8
    model.Params.NonConvex = 0
    if time_limit is not None:
        model.Params.TimeLimit = time_limit


def _add_generator_constraints(model, case, pg, qg) -> None:
    for index, generator in enumerate(case.generators):
        capability = generator_capability_lines(generator)
        if capability:
            upper, lower = capability
            model.addConstr(
                qg[index] <= upper.slope * pg[index] + upper.intercept,
                name=f"generator_capability_upper_{index}",
            )
            model.addConstr(
                qg[index] >= lower.slope * pg[index] + lower.intercept,
                name=f"generator_capability_lower_{index}",
            )
        power_factor = dispatchable_load_power_factor_ratio(generator)
        if power_factor is not None:
            model.addConstr(
                qg[index] == power_factor * pg[index],
                name=f"dispatchable_load_power_factor_{index}",
            )


def _branch_flow_expressions(
    study,
    taps,
    branch_index,
    v_sq,
    c_variables,
    s_variables,
    positions,
):
    case = study.network
    branch = case.branches[branch_index]
    from_index = positions[branch.from_bus]
    to_index = positions[branch.to_bus]
    admittance = branch_admittance(
        branch,
        shift_deg=study.branch_shift_deg(branch_index, taps),
    )
    c_value = c_variables[branch_index]
    s_value = s_variables[branch_index]
    pf = case.base_mva * (
        admittance.yff.real * v_sq[from_index]
        + admittance.yft.real * c_value
        + admittance.yft.imag * s_value
    )
    qf = case.base_mva * (
        -admittance.yff.imag * v_sq[from_index]
        - admittance.yft.imag * c_value
        + admittance.yft.real * s_value
    )
    pt = case.base_mva * (
        admittance.ytt.real * v_sq[to_index]
        + admittance.ytf.real * c_value
        - admittance.ytf.imag * s_value
    )
    qt = case.base_mva * (
        -admittance.ytt.imag * v_sq[to_index]
        - admittance.ytf.imag * c_value
        - admittance.ytf.real * s_value
    )
    return pf, qf, pt, qt


def _add_edge_minor_constraints(
    model,
    study,
    bounds,
    v_sq,
    c_variables,
    s_variables,
    positions,
) -> None:
    case = study.network
    for index, branch in enumerate(case.branches):
        if branch.status <= 0 or supported_angle_interval(branch) is None:
            continue
        from_index = positions[branch.from_bus]
        to_index = positions[branch.to_bus]
        from_bus = case.buses[from_index]
        to_bus = case.buses[to_index]
        for plane_index, plane in enumerate(
            edge_minor_ec_planes(
                (from_bus.vmin**2, from_bus.vmax**2),
                (to_bus.vmin**2, to_bus.vmax**2),
                bounds[f"cij_{index}"],
                bounds[f"sij_{index}"],
            )
        ):
            m_index, n_index, f_v, f_eta, f_delta, g_v, g_eta, g_delta = plane
            model.addConstr(
                f_v
                + f_eta * c_variables[index]
                + f_delta * s_variables[index]
                >= g_v
                + g_eta * v_sq[from_index]
                + g_delta * v_sq[to_index],
                name=(
                    f"edge_minor_ec_{index}_m{m_index}_n{n_index}_"
                    f"{plane_index}"
                ),
            )


def _add_angle_envelopes(
    model,
    study,
    bounds,
    theta,
    c_variables,
    s_variables,
    positions,
) -> None:
    for index, branch in enumerate(study.network.branches):
        if branch.status <= 0:
            continue
        theta_difference = (
            theta[positions[branch.from_bus]]
            - theta[positions[branch.to_bus]]
        )
        for plane_index, plane in enumerate(
            compute_at_planes(
                bounds[f"cij_{index}"],
                bounds[f"sij_{index}"],
            )
        ):
            affine = (
                plane.gamma
                + plane.alpha * c_variables[index]
                + plane.beta * s_variables[index]
            )
            if plane.is_upper:
                model.addConstr(
                    theta_difference <= affine,
                    name=f"angle_envelope_{index}_{plane_index}",
                )
            else:
                model.addConstr(
                    theta_difference >= affine,
                    name=f"angle_envelope_{index}_{plane_index}",
                )


def _add_parametric_obbt_constraints(
    model,
    study,
    taps,
    cuts,
    v_sq,
    c_variables,
    s_variables,
) -> None:
    if not cuts:
        return
    selector = study.selector_layout.encode(taps)
    for cut_index, cut in enumerate(cuts):
        variable = _parametric_variable(
            cut.variable_name,
            v_sq,
            c_variables,
            s_variables,
        )
        bound = cut.bound_value(selector)
        if cut.sense == "lower":
            model.addConstr(
                variable >= bound,
                name=f"parametric_obbt_{cut_index}_lower",
            )
        else:
            model.addConstr(
                variable <= bound,
                name=f"parametric_obbt_{cut_index}_upper",
            )


def _parametric_variable(variable_name, v_sq, c_variables, s_variables):
    prefix, separator, index_text = variable_name.rpartition("_")
    if not separator:
        raise ValueError(f"invalid parametric OBBT variable: {variable_name}")
    try:
        index = int(index_text)
    except ValueError as exc:
        raise ValueError(
            f"invalid parametric OBBT variable: {variable_name}"
        ) from exc
    arrays = {
        "v_sq": v_sq,
        "cij": c_variables,
        "sij": s_variables,
    }
    if prefix not in arrays or index < 0 or index >= len(arrays[prefix]):
        raise ValueError(f"unsupported parametric OBBT variable: {variable_name}")
    return arrays[prefix][index]


def _add_balance_constraints(model, study, v_sq, pg, qg, flows) -> None:
    case = study.network
    positions = {bus.bus_id: index for index, bus in enumerate(case.buses)}
    for bus_index, bus in enumerate(case.buses):
        generators = tuple(
            index
            for index, generator in enumerate(case.generators)
            if generator.bus_id == bus.bus_id
        )
        outgoing = tuple(
            index
            for index, branch in enumerate(case.branches)
            if branch.status > 0 and branch.from_bus == bus.bus_id
        )
        incoming = tuple(
            index
            for index, branch in enumerate(case.branches)
            if branch.status > 0 and branch.to_bus == bus.bus_id
        )
        p_flow = gp.quicksum(flows[index][0] for index in outgoing) + gp.quicksum(
            flows[index][2] for index in incoming
        )
        q_flow = gp.quicksum(flows[index][1] for index in outgoing) + gp.quicksum(
            flows[index][3] for index in incoming
        )
        model.addConstr(
            gp.quicksum(pg[index] for index in generators) - bus.pd_mw
            == p_flow + bus.gs_mw_at_1pu * v_sq[bus_index],
            name=f"p_balance_{bus.bus_id}",
        )
        model.addConstr(
            gp.quicksum(qg[index] for index in generators) - bus.qd_mvar
            == q_flow - bus.bs_mvar_at_1pu * v_sq[bus_index],
            name=f"q_balance_{bus.bus_id}",
        )


def _validate_bounds(study: MatpowerPSTCase, bounds: Bounds) -> None:
    for branch_index in range(len(study.network.branches)):
        for prefix in ("cij", "sij"):
            key = f"{prefix}_{branch_index}"
            if key not in bounds:
                raise ValueError(f"missing spatial bound: {key}")
            lower, upper = bounds[key]
            if not isfinite(lower) or not isfinite(upper) or lower > upper:
                raise ValueError(f"invalid spatial bound: {key}")


def _positive_integer(value: int, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{label} must be a positive integer")
    return value


def _positive_optional_float(value: float | None, label: str) -> float | None:
    if value is None:
        return None
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0.0
    ):
        raise ValueError(f"{label} must be finite and positive")
    return float(value)
