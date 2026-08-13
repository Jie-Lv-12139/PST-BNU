"""Exact joint AC-MIQCP for Jabr generator and switched-shunt controls."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

import gurobipy as gp
from gurobipy import GRB

from .jabr_public_case import (
    JabrControlData,
    JabrDiscreteConfiguration,
    apply_jabr_configuration,
    build_jabr_selector_study,
    build_zero_pst_study,
    configuration_from_selector_tap,
)
from .matpower_acopf import _audit_solution, _status_name
from .matpower_case import MatpowerCase
from .matpower_network import branch_admittance
from .matpower_semantics import (
    dispatchable_load_power_factor_ratio,
    evaluate_generator_costs,
    generator_capability_lines,
    supported_angle_interval,
)


FORMULATION_NAME = "jabr_rectangular_exact_joint_ac_miqcp_v1"


@dataclass(frozen=True)
class JabrJointMIQCPResult:
    status: str
    solver_status_code: int
    configuration: JabrDiscreteConfiguration | None
    selector_tap: tuple[int, ...]
    selector_values: tuple[float, ...]
    objective: float
    lower_bound: float
    relative_gap: float
    runtime_seconds: float
    work_units: float
    node_count: float
    solution_count: int
    binary_variable_count: int
    cartesian_configuration_count: int
    cartesian_vectors_materialized: bool
    formulation: str
    pg_mw: tuple[float, ...]
    qg_mvar: tuple[float, ...]
    vm: tuple[float, ...]
    va_deg: tuple[float, ...]
    branch_flows_mw_mvar: tuple[tuple[float, float, float, float], ...]
    max_power_balance_residual_mva: float
    max_limit_violation: float
    max_native_model_violation: float
    maximum_selector_fractionality: float
    static_start_policy: str


@dataclass(frozen=True)
class _Variables:
    alpha: tuple[gp.Var, ...]
    shunt_blocks: tuple[tuple[gp.Var, ...], ...]
    e: tuple[gp.Var, ...]
    f: tuple[gp.Var, ...]
    v_sq: tuple[gp.Var, ...]
    pg: tuple[gp.Var, ...]
    qg: tuple[gp.Var, ...]
    pf: tuple[gp.Var, ...]
    qf: tuple[gp.Var, ...]
    pt: tuple[gp.Var, ...]
    qt: tuple[gp.Var, ...]


def solve_jabr_joint_miqcp(
    network: MatpowerCase,
    controls: JabrControlData,
    *,
    time_limit_seconds: float = 600.0,
    relative_gap_tolerance: float = 1e-5,
    threads: int = 1,
    verbose: bool = False,
    fixed_selector_tap: Sequence[int] | None = None,
) -> JabrJointMIQCPResult:
    """Globally solve the original rectangular AC model with discrete controls.

    The model is factorized by device.  It does not enumerate complete
    generator/shunt configurations, and its static start uses no result from a
    comparator or from an independently solved AC configuration.
    """
    if not math.isfinite(float(time_limit_seconds)) or time_limit_seconds <= 0.0:
        raise ValueError("joint MIQCP time limit must be finite and positive")
    if (
        not math.isfinite(float(relative_gap_tolerance))
        or relative_gap_tolerance < 0.0
    ):
        raise ValueError("joint MIQCP gap tolerance must be finite and nonnegative")
    if not isinstance(threads, int) or threads <= 0:
        raise ValueError("joint MIQCP threads must be a positive integer")
    if len(network.generator_costs) != len(network.generators):
        raise ValueError("Jabr MIQCP requires one active-power cost per generator")

    selector_study = build_jabr_selector_study(network, controls)
    fixed_tap = (
        None
        if fixed_selector_tap is None
        else selector_study.validate_tap_vector(fixed_selector_tap)
    )
    model = gp.Model(f"jabr_joint_miqcp_{network.name}")
    model.Params.OutputFlag = 1 if verbose else 0
    model.Params.NonConvex = 2
    model.Params.TimeLimit = float(time_limit_seconds)
    model.Params.MIPGap = float(relative_gap_tolerance)
    model.Params.Threads = int(threads)
    model.Params.Seed = 0
    model.Params.FeasibilityTol = 1e-9
    model.Params.OptimalityTol = 1e-9
    model.Params.IntFeasTol = 1e-9

    variables, objective = _build_model(
        model,
        network,
        controls,
        fixed_tap=fixed_tap,
    )
    model.setObjective(objective, GRB.MINIMIZE)
    model.optimize()

    status = _status_name(model.Status, model.SolCount)
    if model.SolCount <= 0:
        return _empty_result(
            network,
            controls,
            model,
            status=status,
        )

    alpha_values = tuple(float(variable.X) for variable in variables.alpha)
    shunt_values = tuple(
        tuple(float(variable.X) for variable in block)
        for block in variables.shunt_blocks
    )
    compatible_selector = tuple(
        value
        for alpha in alpha_values
        for value in (1.0 - alpha, alpha)
    ) + tuple(value for block in shunt_values for value in block)
    selector_tap = selector_study.selector_layout.decode(
        compatible_selector,
        tolerance=1e-7,
    )
    configuration = configuration_from_selector_tap(
        selector_tap,
        network,
        controls,
    )
    pg = tuple(float(variable.X) for variable in variables.pg)
    qg = tuple(float(variable.X) for variable in variables.qg)
    e_values = tuple(float(variable.X) for variable in variables.e)
    f_values = tuple(float(variable.X) for variable in variables.f)
    vm = tuple(
        math.hypot(e_value, f_value)
        for e_value, f_value in zip(e_values, f_values)
    )
    va = tuple(
        math.degrees(math.atan2(f_value, e_value))
        for e_value, f_value in zip(e_values, f_values)
    )
    branch_flows = tuple(
        (
            float(variables.pf[index].X),
            float(variables.qf[index].X),
            float(variables.pt[index].X),
            float(variables.qt[index].X),
        )
        for index in range(len(network.branches))
    )
    fixed_network = apply_jabr_configuration(
        network,
        controls,
        configuration,
    )
    fixed_study = build_zero_pst_study(fixed_network)
    audit = _audit_solution(
        fixed_study,
        (0,),
        pg,
        qg,
        e_values,
        f_values,
        thermal_limit_model="active_power",
    )
    objective_value = evaluate_generator_costs(fixed_network, pg, qg)
    lower_bound = _finite_model_bound(model)
    relative_gap = (
        max(0.0, objective_value - lower_bound)
        / max(abs(objective_value), 1e-12)
        if math.isfinite(lower_bound)
        else float("inf")
    )
    all_binary_values = alpha_values + tuple(
        value for block in shunt_values for value in block
    )
    fractionality = max(
        (min(abs(value), abs(1.0 - value)) for value in all_binary_values),
        default=0.0,
    )
    return JabrJointMIQCPResult(
        status=status,
        solver_status_code=int(model.Status),
        configuration=configuration,
        selector_tap=selector_tap,
        selector_values=compatible_selector,
        objective=float(objective_value),
        lower_bound=float(lower_bound),
        relative_gap=float(relative_gap),
        runtime_seconds=float(model.Runtime),
        work_units=float(model.Work),
        node_count=float(model.NodeCount),
        solution_count=int(model.SolCount),
        binary_variable_count=len(variables.alpha) + sum(
            len(block) for block in variables.shunt_blocks
        ),
        cartesian_configuration_count=selector_study.tap_vector_count,
        cartesian_vectors_materialized=False,
        formulation=FORMULATION_NAME,
        pg_mw=pg,
        qg_mvar=qg,
        vm=vm,
        va_deg=va,
        branch_flows_mw_mvar=branch_flows,
        max_power_balance_residual_mva=float(audit.max_balance_residual),
        max_limit_violation=float(audit.max_limit_violation),
        max_native_model_violation=_quality_value(model, "MaxVio"),
        maximum_selector_fractionality=float(fractionality),
        static_start_policy=(
            "fixed selector supplied for equivalence validation"
            if fixed_tap is not None
            else "all generators on, zero added shunts, native MATPOWER voltage and dispatch"
        ),
    )


def _build_model(
    model: gp.Model,
    network: MatpowerCase,
    controls: JabrControlData,
    *,
    fixed_tap: tuple[int, ...] | None,
) -> tuple[_Variables, gp.QuadExpr]:
    positions = {bus.bus_id: index for index, bus in enumerate(network.buses)}
    generator_count = len(network.generators)
    alpha = tuple(
        model.addVar(vtype=GRB.BINARY, name=f"alpha_{index}")
        for index in range(generator_count)
    )
    shunt_domains = (
        controls.capacitor_domains_mvar + controls.inductor_domains_mvar
    )
    shunt_blocks = tuple(
        tuple(
            model.addVar(vtype=GRB.BINARY, name=f"shunt_{bank}_{state}")
            for state in range(len(domain))
        )
        for bank, domain in enumerate(shunt_domains)
    )
    e = tuple(
        model.addVar(
            lb=(bus.vmin if bus.bus_id == network.reference_bus_id else -bus.vmax),
            ub=bus.vmax,
            name=f"e_{bus.bus_id}",
        )
        for bus in network.buses
    )
    f = tuple(
        model.addVar(
            lb=(0.0 if bus.bus_id == network.reference_bus_id else -bus.vmax),
            ub=(0.0 if bus.bus_id == network.reference_bus_id else bus.vmax),
            name=f"f_{bus.bus_id}",
        )
        for bus in network.buses
    )
    v_sq = tuple(
        model.addVar(
            lb=bus.vmin**2,
            ub=bus.vmax**2,
            name=f"v_sq_{bus.bus_id}",
        )
        for bus in network.buses
    )
    pg = tuple(
        model.addVar(
            lb=min(0.0, 0.2 * generator.pmax_mw),
            ub=max(0.0, generator.pmax_mw),
            name=f"pg_{index}",
        )
        for index, generator in enumerate(network.generators)
    )
    qg = tuple(
        model.addVar(
            lb=min(0.0, generator.qmin_mvar),
            ub=max(0.0, generator.qmax_mvar),
            name=f"qg_{index}",
        )
        for index, generator in enumerate(network.generators)
    )
    pf = tuple(
        model.addVar(lb=-GRB.INFINITY, name=f"pf_{index}")
        for index in range(len(network.branches))
    )
    qf = tuple(
        model.addVar(lb=-GRB.INFINITY, name=f"qf_{index}")
        for index in range(len(network.branches))
    )
    pt = tuple(
        model.addVar(lb=-GRB.INFINITY, name=f"pt_{index}")
        for index in range(len(network.branches))
    )
    qt = tuple(
        model.addVar(lb=-GRB.INFINITY, name=f"qt_{index}")
        for index in range(len(network.branches))
    )
    model.update()

    generator_states = (
        tuple(int(value) for value in fixed_tap[:generator_count])
        if fixed_tap is not None
        else (1,) * generator_count
    )
    shunt_states = (
        tuple(int(value) for value in fixed_tap[generator_count:])
        if fixed_tap is not None
        else tuple(_zero_domain_index(domain) for domain in shunt_domains)
    )
    for index, variable in enumerate(alpha):
        variable.Start = float(generator_states[index])
        if fixed_tap is not None:
            model.addConstr(
                variable == generator_states[index],
                name=f"fixed_alpha_{index}",
            )
    for bank, block in enumerate(shunt_blocks):
        model.addConstr(gp.quicksum(block) == 1.0, name=f"shunt_one_hot_{bank}")
        for state, variable in enumerate(block):
            selected = state == shunt_states[bank]
            variable.Start = float(selected)
            if fixed_tap is not None:
                model.addConstr(
                    variable == float(selected),
                    name=f"fixed_shunt_{bank}_{state}",
                )

    e_start = []
    f_start = []
    for index, bus in enumerate(network.buses):
        angle = 0.0 if bus.bus_id == network.reference_bus_id else math.radians(bus.va_deg)
        magnitude = min(bus.vmax, max(bus.vmin, bus.vm))
        e_value = magnitude * math.cos(angle)
        f_value = magnitude * math.sin(angle)
        e[index].Start = e_value
        f[index].Start = f_value
        v_sq[index].Start = e_value**2 + f_value**2
        e_start.append(e_value)
        f_start.append(f_value)
        model.addQConstr(
            v_sq[index] == e[index] * e[index] + f[index] * f[index],
            name=f"voltage_square_{bus.bus_id}",
        )

    objective = gp.QuadExpr()
    for index, (generator, cost) in enumerate(
        zip(network.generators, network.generator_costs)
    ):
        pmin = 0.2 * generator.pmax_mw
        model.addConstr(pg[index] >= pmin * alpha[index], name=f"pg_lb_{index}")
        model.addConstr(
            pg[index] <= generator.pmax_mw * alpha[index],
            name=f"pg_ub_{index}",
        )
        model.addConstr(
            qg[index] >= generator.qmin_mvar * alpha[index],
            name=f"qg_lb_{index}",
        )
        model.addConstr(
            qg[index] <= generator.qmax_mvar * alpha[index],
            name=f"qg_ub_{index}",
        )
        _add_switched_generator_semantics(
            model,
            index,
            generator,
            alpha[index],
            pg[index],
            qg[index],
        )
        pg[index].Start = (
            min(generator.pmax_mw, max(pmin, generator.pg_mw))
            if generator_states[index]
            else 0.0
        )
        qg[index].Start = (
            min(generator.qmax_mvar, max(generator.qmin_mvar, generator.qg_mvar))
            if generator_states[index]
            else 0.0
        )
        quadratic, linear, constant = _quadratic_cost_coefficients(cost)
        objective += (
            quadratic * pg[index] * pg[index]
            + linear * pg[index]
            + constant * alpha[index]
        )

    shunt_injections: list[gp.LinExpr | float] = [
        0.0 for _ in network.buses
    ]
    bank_rows = tuple(zip(
        controls.capacitor_bus_ids + controls.inductor_bus_ids,
        shunt_domains,
        shunt_blocks,
    ))
    for bank, (bus_id, domain, block) in enumerate(bank_rows):
        bus_index = positions[bus_id]
        bus = network.buses[bus_index]
        local = tuple(
            _add_binary_voltage_square_copy(
                model,
                v_sq[bus_index],
                block[state],
                bus.vmin**2,
                bus.vmax**2,
                name=f"shunt_v_sq_{bank}_{state}",
                start_value=(
                    e_start[bus_index] ** 2 + f_start[bus_index] ** 2
                    if state == shunt_states[bank]
                    else 0.0
                ),
            )
            for state in range(len(domain))
        )
        model.addConstr(
            gp.quicksum(local) == v_sq[bus_index],
            name=f"shunt_v_sq_sum_{bank}",
        )
        injection = gp.quicksum(
            float(level) * local[state]
            for state, level in enumerate(domain)
        )
        shunt_injections[bus_index] = (
            shunt_injections[bus_index] + injection
        )

    for branch_index, branch in enumerate(network.branches):
        if branch.status <= 0:
            for variable in (pf[branch_index], qf[branch_index], pt[branch_index], qt[branch_index]):
                model.addConstr(variable == 0.0)
                variable.Start = 0.0
            continue
        from_index = positions[branch.from_bus]
        to_index = positions[branch.to_bus]
        c_value = e[from_index] * e[to_index] + f[from_index] * f[to_index]
        s_value = f[from_index] * e[to_index] - e[from_index] * f[to_index]
        admittance = branch_admittance(branch, shift_deg=branch.angle_deg)
        pf_pu = (
            admittance.yff.real * v_sq[from_index]
            + admittance.yft.real * c_value
            + admittance.yft.imag * s_value
        )
        qf_pu = (
            -admittance.yff.imag * v_sq[from_index]
            - admittance.yft.imag * c_value
            + admittance.yft.real * s_value
        )
        pt_pu = (
            admittance.ytt.real * v_sq[to_index]
            + admittance.ytf.real * c_value
            - admittance.ytf.imag * s_value
        )
        qt_pu = (
            -admittance.ytt.imag * v_sq[to_index]
            - admittance.ytf.imag * c_value
            - admittance.ytf.real * s_value
        )
        model.addQConstr(
            pf[branch_index] == network.base_mva * pf_pu,
            name=f"pf_definition_{branch_index}",
        )
        model.addQConstr(
            qf[branch_index] == network.base_mva * qf_pu,
            name=f"qf_definition_{branch_index}",
        )
        model.addQConstr(
            pt[branch_index] == network.base_mva * pt_pu,
            name=f"pt_definition_{branch_index}",
        )
        model.addQConstr(
            qt[branch_index] == network.base_mva * qt_pu,
            name=f"qt_definition_{branch_index}",
        )
        _add_angle_constraints(
            model,
            branch_index,
            branch,
            c_value,
            s_value,
        )
        if branch.rate_a_mva > 0.0:
            for suffix, variable in (("from", pf[branch_index]), ("to", pt[branch_index])):
                model.addConstr(
                    variable >= -branch.rate_a_mva,
                    name=f"active_thermal_{suffix}_lb_{branch_index}",
                )
                model.addConstr(
                    variable <= branch.rate_a_mva,
                    name=f"active_thermal_{suffix}_ub_{branch_index}",
                )
        _set_branch_start(
            network.base_mva,
            branch,
            complex(e_start[from_index], f_start[from_index]),
            complex(e_start[to_index], f_start[to_index]),
            pf[branch_index],
            qf[branch_index],
            pt[branch_index],
            qt[branch_index],
        )

    for bus_index, bus in enumerate(network.buses):
        generator_indices = tuple(
            index for index, generator in enumerate(network.generators)
            if generator.bus_id == bus.bus_id
        )
        outgoing = tuple(
            index for index, branch in enumerate(network.branches)
            if branch.from_bus == bus.bus_id
        )
        incoming = tuple(
            index for index, branch in enumerate(network.branches)
            if branch.to_bus == bus.bus_id
        )
        model.addConstr(
            gp.quicksum(pg[index] for index in generator_indices) - bus.pd_mw
            == gp.quicksum(pf[index] for index in outgoing)
            + gp.quicksum(pt[index] for index in incoming)
            + bus.gs_mw_at_1pu * v_sq[bus_index],
            name=f"p_balance_{bus.bus_id}",
        )
        model.addConstr(
            gp.quicksum(qg[index] for index in generator_indices)
            + shunt_injections[bus_index]
            - bus.qd_mvar
            == gp.quicksum(qf[index] for index in outgoing)
            + gp.quicksum(qt[index] for index in incoming)
            - bus.bs_mvar_at_1pu * v_sq[bus_index],
            name=f"q_balance_{bus.bus_id}",
        )

    return (
        _Variables(
            alpha=alpha,
            shunt_blocks=shunt_blocks,
            e=e,
            f=f,
            v_sq=v_sq,
            pg=pg,
            qg=qg,
            pf=pf,
            qf=qf,
            pt=pt,
            qt=qt,
        ),
        objective,
    )


def _add_binary_voltage_square_copy(
    model: gp.Model,
    source: gp.Var,
    selector: gp.Var,
    lower: float,
    upper: float,
    *,
    name: str,
    start_value: float,
) -> gp.Var:
    local = model.addVar(lb=0.0, ub=upper, name=name)
    local.Start = float(start_value)
    model.addConstr(local >= lower * selector, name=f"{name}_selector_lb")
    model.addConstr(local <= upper * selector, name=f"{name}_selector_ub")
    model.addConstr(
        local >= source - upper * (1.0 - selector),
        name=f"{name}_source_lb",
    )
    model.addConstr(
        local <= source - lower * (1.0 - selector),
        name=f"{name}_source_ub",
    )
    return local


def _add_switched_generator_semantics(
    model: gp.Model,
    index: int,
    generator,
    alpha: gp.Var,
    pg: gp.Var,
    qg: gp.Var,
) -> None:
    capability = generator_capability_lines(generator)
    if capability:
        upper, lower = capability
        model.addConstr(
            qg <= upper.slope * pg + upper.intercept * alpha,
            name=f"generator_capability_upper_{index}",
        )
        model.addConstr(
            qg >= lower.slope * pg + lower.intercept * alpha,
            name=f"generator_capability_lower_{index}",
        )
    power_factor = dispatchable_load_power_factor_ratio(generator)
    if power_factor is not None:
        model.addConstr(
            qg == power_factor * pg,
            name=f"dispatchable_load_power_factor_{index}",
        )


def _add_angle_constraints(
    model: gp.Model,
    branch_index: int,
    branch,
    c_value: gp.QuadExpr,
    s_value: gp.QuadExpr,
) -> None:
    interval = supported_angle_interval(branch)
    if interval is None:
        return
    lower, upper = interval
    model.addQConstr(c_value >= 0.0, name=f"angle_c_positive_{branch_index}")
    model.addQConstr(
        s_value >= math.tan(math.radians(lower)) * c_value,
        name=f"angle_min_{branch_index}",
    )
    model.addQConstr(
        s_value <= math.tan(math.radians(upper)) * c_value,
        name=f"angle_max_{branch_index}",
    )


def _set_branch_start(
    base_mva: float,
    branch,
    from_voltage: complex,
    to_voltage: complex,
    pf: gp.Var,
    qf: gp.Var,
    pt: gp.Var,
    qt: gp.Var,
) -> None:
    admittance = branch_admittance(branch, shift_deg=branch.angle_deg)
    from_current = admittance.yff * from_voltage + admittance.yft * to_voltage
    to_current = admittance.ytf * from_voltage + admittance.ytt * to_voltage
    from_flow = base_mva * from_voltage * from_current.conjugate()
    to_flow = base_mva * to_voltage * to_current.conjugate()
    pf.Start = float(from_flow.real)
    qf.Start = float(from_flow.imag)
    pt.Start = float(to_flow.real)
    qt.Start = float(to_flow.imag)


def _quadratic_cost_coefficients(cost) -> tuple[float, float, float]:
    if cost.model != 2 or len(cost.coefficients) > 3:
        raise ValueError("Jabr MIQCP requires quadratic polynomial generator costs")
    quadratic, linear, constant = (
        (0.0,) * (3 - len(cost.coefficients)) + cost.coefficients
    )
    if quadratic < -1e-12:
        raise ValueError("Jabr MIQCP requires convex generator costs")
    return float(quadratic), float(linear), float(constant)


def _zero_domain_index(domain: Sequence[float]) -> int:
    matches = tuple(
        index for index, value in enumerate(domain)
        if abs(float(value)) <= 1e-12
    )
    if len(matches) != 1:
        raise ValueError("Jabr switched-shunt domain must contain one zero endpoint")
    return matches[0]


def _finite_model_bound(model: gp.Model) -> float:
    return float(model.ObjBound) if math.isfinite(model.ObjBound) else float("-inf")


def _quality_value(model: gp.Model, name: str) -> float:
    try:
        return float(getattr(model, name))
    except (AttributeError, gp.GurobiError):
        return float("nan")


def _empty_result(
    network: MatpowerCase,
    controls: JabrControlData,
    model: gp.Model,
    *,
    status: str,
) -> JabrJointMIQCPResult:
    selector_study = build_jabr_selector_study(network, controls)
    binary_count = len(network.generators) + sum(
        len(domain)
        for domain in (
            controls.capacitor_domains_mvar + controls.inductor_domains_mvar
        )
    )
    return JabrJointMIQCPResult(
        status=status,
        solver_status_code=int(model.Status),
        configuration=None,
        selector_tap=(),
        selector_values=(),
        objective=float("inf"),
        lower_bound=_finite_model_bound(model),
        relative_gap=float("inf"),
        runtime_seconds=float(model.Runtime),
        work_units=float(model.Work),
        node_count=float(model.NodeCount),
        solution_count=int(model.SolCount),
        binary_variable_count=binary_count,
        cartesian_configuration_count=selector_study.tap_vector_count,
        cartesian_vectors_materialized=False,
        formulation=FORMULATION_NAME,
        pg_mw=(),
        qg_mvar=(),
        vm=(),
        va_deg=(),
        branch_flows_mw_mvar=(),
        max_power_balance_residual_mva=float("inf"),
        max_limit_violation=float("inf"),
        max_native_model_violation=float("inf"),
        maximum_selector_fractionality=float("inf"),
        static_start_policy=(
            "all generators on, zero added shunts, native MATPOWER voltage and dispatch"
        ),
    )
