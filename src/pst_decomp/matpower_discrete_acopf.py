from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

import gurobipy as gp
from gurobipy import GRB

from .matpower_acopf import (
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    _add_angle_constraints,
    _add_generator_semantics,
    _apply_global_solve_options,
    _audit_solution,
    _cost_expression,
    _status_name,
)
from .matpower_network import MatpowerPSTCase, branch_admittance
from .matpower_semantics import evaluate_generator_costs


FORMULATION_NAME = "one_hot_voltage_disaggregation_miqcp_v1"


@dataclass(frozen=True)
class MatpowerDiscreteACOPFResult:
    status: str
    tap_vector: tuple[int, ...]
    selector_values: tuple[float, ...]
    objective: float
    lower_bound: float
    relative_gap: float
    runtime_seconds: float
    work_units: float
    node_count: float
    solution_count: int
    binary_variable_count: int
    cartesian_tap_count: int
    cartesian_vectors_materialized: bool
    formulation: str
    pg_mw: tuple[float, ...]
    qg_mvar: tuple[float, ...]
    vm: tuple[float, ...]
    va_deg: tuple[float, ...]
    branch_from_mva: tuple[float, ...]
    branch_to_mva: tuple[float, ...]
    max_power_balance_residual_mva: float
    max_limit_violation: float
    solver_status_code: int


@dataclass(frozen=True)
class MatpowerDiscreteACOPFWarmStart:
    tap_vector: tuple[int, ...]
    acopf: MatpowerACOPFWarmStart

    def __post_init__(self) -> None:
        if not isinstance(self.tap_vector, tuple):
            raise ValueError("discrete ACOPF warm-start taps must be a tuple")
        if not isinstance(self.acopf, MatpowerACOPFWarmStart):
            raise ValueError("discrete ACOPF warm start must contain AC variables")


@dataclass(frozen=True)
class _ScenarioVariables:
    e: tuple[gp.Var, ...]
    f: tuple[gp.Var, ...]
    pg: tuple[gp.Var, ...]
    qg: tuple[gp.Var, ...]
    pf: tuple[gp.Var, ...]
    qf: tuple[gp.Var, ...]
    pt: tuple[gp.Var, ...]
    qt: tuple[gp.Var, ...]


def solve_discrete_tap_acopf(
    study: MatpowerPSTCase,
    *,
    time_limit_seconds: float = 300.0,
    relative_gap_tolerance: float = 1e-8,
    solve_options: MatpowerACOPFSolveOptions | None = None,
    warm_start: MatpowerDiscreteACOPFWarmStart | None = None,
    fixed_tap_vector: Sequence[int] | None = None,
) -> MatpowerDiscreteACOPFResult:
    """Globally solve the discrete-tap ACOPF as one nonconvex MIQCP.

    One binary block is created per PST.  Tap-dependent branch equations use
    exact binary-voltage copies, so the formulation never constructs the
    Cartesian product of complete tap vectors.
    """
    if not isinstance(study, MatpowerPSTCase):
        raise ValueError("discrete ACOPF requires a MatpowerPSTCase")
    if not math.isfinite(float(time_limit_seconds)) or time_limit_seconds <= 0.0:
        raise ValueError("discrete ACOPF time limit must be finite and positive")
    if (
        not math.isfinite(float(relative_gap_tolerance))
        or relative_gap_tolerance < 0.0
    ):
        raise ValueError("discrete ACOPF gap tolerance must be finite and nonnegative")
    options = MatpowerACOPFSolveOptions() if solve_options is None else solve_options
    if not isinstance(options, MatpowerACOPFSolveOptions):
        raise ValueError("discrete ACOPF options must use MatpowerACOPFSolveOptions")
    if warm_start is not None and not isinstance(
        warm_start,
        MatpowerDiscreteACOPFWarmStart,
    ):
        raise ValueError(
            "discrete ACOPF warm start must use MatpowerDiscreteACOPFWarmStart"
        )

    fixed_taps = (
        None
        if fixed_tap_vector is None
        else study.validate_tap_vector(fixed_tap_vector)
    )
    start_taps = (
        fixed_taps
        if fixed_taps is not None
        else study.validate_tap_vector(
            warm_start.tap_vector
            if warm_start is not None
            else tuple(0 for _ in study.pst_devices)
        )
    )
    if fixed_taps is not None and warm_start is not None:
        if study.validate_tap_vector(warm_start.tap_vector) != fixed_taps:
            raise ValueError("fixed taps and warm-start taps must agree")
    ac_start = warm_start.acopf if warm_start is not None else None
    _validate_ac_warm_start_dimensions(study, ac_start)

    case = study.network
    layout = study.selector_layout
    model = gp.Model(f"discrete_acopf_{case.name}")
    model.Params.OutputFlag = 0
    model.Params.NonConvex = 2
    model.Params.TimeLimit = float(time_limit_seconds)
    model.Params.MIPGap = float(relative_gap_tolerance)
    model.Params.FeasibilityTol = 1e-9
    model.Params.OptimalityTol = 1e-9
    model.Params.IntFeasTol = 1e-9
    model.Params.Seed = 0
    _apply_global_solve_options(model, options)

    selector = tuple(
        model.addVar(vtype=GRB.BINARY, name=f"y_{device_index}_{tap}")
        for device_index, device in enumerate(study.pst_devices)
        for tap in device.tap_values
    )
    for device_index, device in enumerate(study.pst_devices):
        block = selector[layout.block_slice(device_index)]
        model.addConstr(gp.quicksum(block) == 1.0, name=f"one_hot_{device_index}")
        selected_index = device.tap_values.index(start_taps[device_index])
        for local_index, variable in enumerate(block):
            variable.Start = float(local_index == selected_index)
            if fixed_taps is not None:
                model.addConstr(
                    variable == float(local_index == selected_index),
                    name=f"fixed_tap_{device_index}_{local_index}",
                )

    variables = _add_ac_scenario_block(
        model,
        study,
        selector,
        start_taps,
        ac_start,
        prefix="ac",
    )
    objective_expression = _cost_expression(variables.pg, variables.qg, case)
    if options.objective_ceiling is not None:
        model.addQConstr(
            objective_expression <= options.objective_ceiling,
            name="objective_ceiling",
        )
    model.setObjective(objective_expression, GRB.MINIMIZE)
    model.optimize()

    status = _status_name(
        model.Status,
        model.SolCount,
        bound_target_requested=options.best_bound_stop is not None,
        objective_cutoff_requested=options.objective_cutoff is not None,
        objective_ceiling_requested=options.objective_ceiling is not None,
        solution_limit_requested=options.solution_limit is not None,
    )
    if model.SolCount <= 0:
        return _empty_result(
            study,
            model,
            status=status,
            selector=selector,
            lower_bound_floor=(
                options.objective_ceiling
                if status == "OBJECTIVE_CEILING_SET_INFEASIBLE"
                else None
            ),
            lower_bound_cap=options.objective_ceiling,
        )

    selector_values = tuple(float(variable.X) for variable in selector)
    taps = layout.decode(selector_values, tolerance=1e-7)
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
    audit = _audit_solution(study, taps, pg, qg, e_values, f_values)
    objective = float(evaluate_generator_costs(case, pg, qg))
    lower_bound = _finite_model_bound(model)
    relative_gap = max(0.0, objective - lower_bound) / max(abs(objective), 1e-12)
    return MatpowerDiscreteACOPFResult(
        status=status,
        tap_vector=taps,
        selector_values=selector_values,
        objective=objective,
        lower_bound=lower_bound,
        relative_gap=float(relative_gap),
        runtime_seconds=float(model.Runtime),
        work_units=float(model.Work),
        node_count=float(model.NodeCount),
        solution_count=int(model.SolCount),
        binary_variable_count=layout.width,
        cartesian_tap_count=layout.cartesian_point_count,
        cartesian_vectors_materialized=False,
        formulation=FORMULATION_NAME,
        pg_mw=pg,
        qg_mvar=qg,
        vm=vm,
        va_deg=va,
        branch_from_mva=audit.branch_from_mva,
        branch_to_mva=audit.branch_to_mva,
        max_power_balance_residual_mva=audit.max_balance_residual,
        max_limit_violation=audit.max_limit_violation,
        solver_status_code=int(model.Status),
    )


def _add_ac_scenario_block(
    model: gp.Model,
    study: MatpowerPSTCase,
    selector: tuple[gp.Var, ...],
    start_taps: tuple[int, ...],
    warm_start: MatpowerACOPFWarmStart | None,
    *,
    prefix: str,
) -> _ScenarioVariables:
    case = study.network
    layout = study.selector_layout
    bus_ids = tuple(bus.bus_id for bus in case.buses)
    bus_position = {bus_id: index for index, bus_id in enumerate(bus_ids)}
    pst_by_branch = {
        device.branch_index: device_index
        for device_index, device in enumerate(study.pst_devices)
    }

    e_vars = tuple(
        model.addVar(
            lb=_voltage_bounds(bus, case.reference_bus_id, imaginary=False)[0],
            ub=_voltage_bounds(bus, case.reference_bus_id, imaginary=False)[1],
            name=f"{prefix}_e_{bus.bus_id}",
        )
        for bus in case.buses
    )
    f_vars = tuple(
        model.addVar(
            lb=_voltage_bounds(bus, case.reference_bus_id, imaginary=True)[0],
            ub=_voltage_bounds(bus, case.reference_bus_id, imaginary=True)[1],
            name=f"{prefix}_f_{bus.bus_id}",
        )
        for bus in case.buses
    )
    pg_vars = tuple(
        model.addVar(
            lb=generator.pmin_mw if generator.status > 0 else 0.0,
            ub=generator.pmax_mw if generator.status > 0 else 0.0,
            name=f"{prefix}_pg_{index}",
        )
        for index, generator in enumerate(case.generators)
    )
    qg_vars = tuple(
        model.addVar(
            lb=generator.qmin_mvar if generator.status > 0 else 0.0,
            ub=generator.qmax_mvar if generator.status > 0 else 0.0,
            name=f"{prefix}_qg_{index}",
        )
        for index, generator in enumerate(case.generators)
    )
    pf_vars = tuple(
        model.addVar(lb=-GRB.INFINITY, name=f"{prefix}_pf_{index}")
        for index in range(len(case.branches))
    )
    qf_vars = tuple(
        model.addVar(lb=-GRB.INFINITY, name=f"{prefix}_qf_{index}")
        for index in range(len(case.branches))
    )
    pt_vars = tuple(
        model.addVar(lb=-GRB.INFINITY, name=f"{prefix}_pt_{index}")
        for index in range(len(case.branches))
    )
    qt_vars = tuple(
        model.addVar(lb=-GRB.INFINITY, name=f"{prefix}_qt_{index}")
        for index in range(len(case.branches))
    )
    model.update()

    start_vm = (
        tuple(float(value) for value in warm_start.vm)
        if warm_start is not None
        else tuple(bus.vm for bus in case.buses)
    )
    start_va = (
        tuple(float(value) for value in warm_start.va_deg)
        if warm_start is not None
        else tuple(bus.va_deg for bus in case.buses)
    )
    e_start = tuple(
        min(bus.vmax, max(bus.vmin, vm_value))
        * math.cos(
            0.0
            if bus.bus_id == case.reference_bus_id
            else math.radians(va_value)
        )
        for bus, vm_value, va_value in zip(case.buses, start_vm, start_va)
    )
    f_start = tuple(
        min(bus.vmax, max(bus.vmin, vm_value))
        * math.sin(
            0.0
            if bus.bus_id == case.reference_bus_id
            else math.radians(va_value)
        )
        for bus, vm_value, va_value in zip(case.buses, start_vm, start_va)
    )
    for index, bus in enumerate(case.buses):
        e_vars[index].Start = e_start[index]
        f_vars[index].Start = f_start[index]
        voltage_square = e_vars[index] * e_vars[index] + f_vars[index] * f_vars[index]
        model.addQConstr(
            voltage_square >= bus.vmin * bus.vmin,
            name=f"{prefix}_vmin_{bus.bus_id}",
        )
        model.addQConstr(
            voltage_square <= bus.vmax * bus.vmax,
            name=f"{prefix}_vmax_{bus.bus_id}",
        )

    start_pg = (
        warm_start.pg_mw
        if warm_start is not None
        else tuple(generator.pg_mw for generator in case.generators)
    )
    start_qg = (
        warm_start.qg_mvar
        if warm_start is not None
        else tuple(generator.qg_mvar for generator in case.generators)
    )
    for index, generator in enumerate(case.generators):
        pg_vars[index].Start = (
            min(generator.pmax_mw, max(generator.pmin_mw, start_pg[index]))
            if generator.status > 0
            else 0.0
        )
        qg_vars[index].Start = (
            min(generator.qmax_mvar, max(generator.qmin_mvar, start_qg[index]))
            if generator.status > 0
            else 0.0
        )
        _add_generator_semantics(
            model,
            f"{prefix}_{index}",
            generator,
            pg_vars[index],
            qg_vars[index],
        )

    for branch_index, branch in enumerate(case.branches):
        if branch.status <= 0:
            for variable in (
                pf_vars[branch_index],
                qf_vars[branch_index],
                pt_vars[branch_index],
                qt_vars[branch_index],
            ):
                model.addConstr(variable == 0.0)
                variable.Start = 0.0
            continue

        from_index = bus_position[branch.from_bus]
        to_index = bus_position[branch.to_bus]
        e_from, f_from = e_vars[from_index], f_vars[from_index]
        e_to, f_to = e_vars[to_index], f_vars[to_index]
        c_global = e_from * e_to + f_from * f_to
        s_global = f_from * e_to - e_from * f_to

        if branch_index in pst_by_branch:
            device_index = pst_by_branch[branch_index]
            device = study.pst_devices[device_index]
            block = selector[layout.block_slice(device_index)]
            flow_terms = tuple(
                _pst_level_flow_terms(
                    model,
                    branch,
                    branch_index,
                    device_index,
                    tap,
                    block[local_index],
                    e_from,
                    f_from,
                    e_to,
                    f_to,
                    _voltage_bounds(
                        case.buses[from_index],
                        case.reference_bus_id,
                        imaginary=False,
                    ),
                    _voltage_bounds(
                        case.buses[from_index],
                        case.reference_bus_id,
                        imaginary=True,
                    ),
                    _voltage_bounds(
                        case.buses[to_index],
                        case.reference_bus_id,
                        imaginary=False,
                    ),
                    _voltage_bounds(
                        case.buses[to_index],
                        case.reference_bus_id,
                        imaginary=True,
                    ),
                    selected=tap == start_taps[device_index],
                    start_values=(
                        e_start[from_index],
                        f_start[from_index],
                        e_start[to_index],
                        f_start[to_index],
                    ),
                    prefix=prefix,
                    shift_deg=branch.angle_deg + device.shift_deg(tap),
                )
                for local_index, tap in enumerate(device.tap_values)
            )
            pf_pu = gp.quicksum(terms[0] for terms in flow_terms)
            qf_pu = gp.quicksum(terms[1] for terms in flow_terms)
            pt_pu = gp.quicksum(terms[2] for terms in flow_terms)
            qt_pu = gp.quicksum(terms[3] for terms in flow_terms)
            start_shift = branch.angle_deg + device.shift_deg(start_taps[device_index])
        else:
            v_from = e_from * e_from + f_from * f_from
            v_to = e_to * e_to + f_to * f_to
            admittance = branch_admittance(branch, shift_deg=branch.angle_deg)
            pf_pu = (
                admittance.yff.real * v_from
                + admittance.yft.real * c_global
                + admittance.yft.imag * s_global
            )
            qf_pu = (
                -admittance.yff.imag * v_from
                - admittance.yft.imag * c_global
                + admittance.yft.real * s_global
            )
            pt_pu = (
                admittance.ytt.real * v_to
                + admittance.ytf.real * c_global
                - admittance.ytf.imag * s_global
            )
            qt_pu = (
                -admittance.ytt.imag * v_to
                - admittance.ytf.imag * c_global
                - admittance.ytf.real * s_global
            )
            start_shift = branch.angle_deg

        model.addQConstr(
            pf_vars[branch_index] == case.base_mva * pf_pu,
            name=f"{prefix}_pf_definition_{branch_index}",
        )
        model.addQConstr(
            qf_vars[branch_index] == case.base_mva * qf_pu,
            name=f"{prefix}_qf_definition_{branch_index}",
        )
        model.addQConstr(
            pt_vars[branch_index] == case.base_mva * pt_pu,
            name=f"{prefix}_pt_definition_{branch_index}",
        )
        model.addQConstr(
            qt_vars[branch_index] == case.base_mva * qt_pu,
            name=f"{prefix}_qt_definition_{branch_index}",
        )
        _set_branch_flow_start(
            case.base_mva,
            branch,
            start_shift,
            complex(e_start[from_index], f_start[from_index]),
            complex(e_start[to_index], f_start[to_index]),
            pf_vars[branch_index],
            qf_vars[branch_index],
            pt_vars[branch_index],
            qt_vars[branch_index],
        )
        _add_angle_constraints(
            model,
            f"{prefix}_{branch_index}",
            branch,
            c_global,
            s_global,
        )
        if branch.rate_a_mva > 0.0:
            rate_square = branch.rate_a_mva * branch.rate_a_mva
            model.addQConstr(
                pf_vars[branch_index] * pf_vars[branch_index]
                + qf_vars[branch_index] * qf_vars[branch_index]
                <= rate_square,
                name=f"{prefix}_thermal_from_{branch_index}",
            )
            model.addQConstr(
                pt_vars[branch_index] * pt_vars[branch_index]
                + qt_vars[branch_index] * qt_vars[branch_index]
                <= rate_square,
                name=f"{prefix}_thermal_to_{branch_index}",
            )

    for bus_index, bus in enumerate(case.buses):
        generator_indices = tuple(
            index
            for index, generator in enumerate(case.generators)
            if generator.bus_id == bus.bus_id
        )
        from_indices = tuple(
            index
            for index, branch in enumerate(case.branches)
            if branch.from_bus == bus.bus_id
        )
        to_indices = tuple(
            index
            for index, branch in enumerate(case.branches)
            if branch.to_bus == bus.bus_id
        )
        voltage_square = (
            e_vars[bus_index] * e_vars[bus_index]
            + f_vars[bus_index] * f_vars[bus_index]
        )
        model.addQConstr(
            gp.quicksum(pg_vars[index] for index in generator_indices) - bus.pd_mw
            == gp.quicksum(pf_vars[index] for index in from_indices)
            + gp.quicksum(pt_vars[index] for index in to_indices)
            + bus.gs_mw_at_1pu * voltage_square,
            name=f"{prefix}_p_balance_{bus.bus_id}",
        )
        model.addQConstr(
            gp.quicksum(qg_vars[index] for index in generator_indices) - bus.qd_mvar
            == gp.quicksum(qf_vars[index] for index in from_indices)
            + gp.quicksum(qt_vars[index] for index in to_indices)
            - bus.bs_mvar_at_1pu * voltage_square,
            name=f"{prefix}_q_balance_{bus.bus_id}",
        )

    return _ScenarioVariables(
        e=e_vars,
        f=f_vars,
        pg=pg_vars,
        qg=qg_vars,
        pf=pf_vars,
        qf=qf_vars,
        pt=pt_vars,
        qt=qt_vars,
    )


def _pst_level_flow_terms(
    model: gp.Model,
    branch,
    branch_index: int,
    device_index: int,
    tap: int,
    selector: gp.Var,
    e_from: gp.Var,
    f_from: gp.Var,
    e_to: gp.Var,
    f_to: gp.Var,
    e_from_bounds: tuple[float, float],
    f_from_bounds: tuple[float, float],
    e_to_bounds: tuple[float, float],
    f_to_bounds: tuple[float, float],
    *,
    selected: bool,
    start_values: tuple[float, float, float, float],
    prefix: str,
    shift_deg: float,
) -> tuple[gp.QuadExpr, gp.QuadExpr, gp.QuadExpr, gp.QuadExpr]:
    local_values = tuple(
        _add_binary_voltage_copy(
            model,
            source,
            selector,
            bounds,
            name=f"{prefix}_d{device_index}_t{tap}_{component}",
            start_value=start if selected else 0.0,
        )
        for source, bounds, component, start in zip(
            (e_from, f_from, e_to, f_to),
            (e_from_bounds, f_from_bounds, e_to_bounds, f_to_bounds),
            ("ef", "ff", "et", "ft"),
            start_values,
        )
    )
    local_e_from, local_f_from, local_e_to, local_f_to = local_values
    v_from = local_e_from * local_e_from + local_f_from * local_f_from
    v_to = local_e_to * local_e_to + local_f_to * local_f_to
    c_value = local_e_from * local_e_to + local_f_from * local_f_to
    s_value = local_f_from * local_e_to - local_e_from * local_f_to
    admittance = branch_admittance(branch, shift_deg=shift_deg)
    pf_pu = (
        admittance.yff.real * v_from
        + admittance.yft.real * c_value
        + admittance.yft.imag * s_value
    )
    qf_pu = (
        -admittance.yff.imag * v_from
        - admittance.yft.imag * c_value
        + admittance.yft.real * s_value
    )
    pt_pu = (
        admittance.ytt.real * v_to
        + admittance.ytf.real * c_value
        - admittance.ytf.imag * s_value
    )
    qt_pu = (
        -admittance.ytt.imag * v_to
        - admittance.ytf.imag * c_value
        - admittance.ytf.real * s_value
    )
    return pf_pu, qf_pu, pt_pu, qt_pu


def _add_binary_voltage_copy(
    model: gp.Model,
    source: gp.Var,
    selector: gp.Var,
    bounds: tuple[float, float],
    *,
    name: str,
    start_value: float,
) -> gp.Var:
    lower, upper = bounds
    local = model.addVar(
        lb=min(0.0, lower),
        ub=max(0.0, upper),
        name=name,
    )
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


def _set_branch_flow_start(
    base_mva: float,
    branch,
    shift_deg: float,
    from_voltage: complex,
    to_voltage: complex,
    pf_var: gp.Var,
    qf_var: gp.Var,
    pt_var: gp.Var,
    qt_var: gp.Var,
) -> None:
    admittance = branch_admittance(branch, shift_deg=shift_deg)
    from_current = admittance.yff * from_voltage + admittance.yft * to_voltage
    to_current = admittance.ytf * from_voltage + admittance.ytt * to_voltage
    from_flow = base_mva * from_voltage * from_current.conjugate()
    to_flow = base_mva * to_voltage * to_current.conjugate()
    pf_var.Start = float(from_flow.real)
    qf_var.Start = float(from_flow.imag)
    pt_var.Start = float(to_flow.real)
    qt_var.Start = float(to_flow.imag)


def _voltage_bounds(bus, reference_bus_id: int, *, imaginary: bool) -> tuple[float, float]:
    if imaginary and bus.bus_id == reference_bus_id:
        return 0.0, 0.0
    if imaginary:
        return -float(bus.vmax), float(bus.vmax)
    if bus.bus_id == reference_bus_id:
        return float(bus.vmin), float(bus.vmax)
    return -float(bus.vmax), float(bus.vmax)


def _validate_ac_warm_start_dimensions(
    study: MatpowerPSTCase,
    warm_start: MatpowerACOPFWarmStart | None,
) -> None:
    if warm_start is None:
        return
    case = study.network
    if (
        len(warm_start.pg_mw) != len(case.generators)
        or len(warm_start.qg_mvar) != len(case.generators)
        or len(warm_start.vm) != len(case.buses)
        or len(warm_start.va_deg) != len(case.buses)
    ):
        raise ValueError("discrete ACOPF warm-start dimensions do not match the network")


def _finite_model_bound(model: gp.Model) -> float:
    return float(model.ObjBound) if math.isfinite(model.ObjBound) else float("-inf")


def _empty_result(
    study: MatpowerPSTCase,
    model: gp.Model,
    *,
    status: str,
    selector: tuple[gp.Var, ...],
    lower_bound_floor: float | None = None,
    lower_bound_cap: float | None = None,
) -> MatpowerDiscreteACOPFResult:
    model_bound = _finite_model_bound(model)
    capped_bound = (
        min(model_bound, lower_bound_cap)
        if lower_bound_cap is not None
        else model_bound
    )
    lower_bound = (
        max(capped_bound, lower_bound_floor)
        if lower_bound_floor is not None
        else capped_bound
    )
    return MatpowerDiscreteACOPFResult(
        status=status,
        tap_vector=(),
        selector_values=(),
        objective=float("inf"),
        lower_bound=float(lower_bound),
        relative_gap=float("inf"),
        runtime_seconds=float(model.Runtime),
        work_units=float(model.Work),
        node_count=float(model.NodeCount),
        solution_count=int(model.SolCount),
        binary_variable_count=len(selector),
        cartesian_tap_count=study.selector_layout.cartesian_point_count,
        cartesian_vectors_materialized=False,
        formulation=FORMULATION_NAME,
        pg_mw=(),
        qg_mvar=(),
        vm=(),
        va_deg=(),
        branch_from_mva=(),
        branch_to_mva=(),
        max_power_balance_residual_mva=float("inf"),
        max_limit_violation=float("inf"),
        solver_status_code=int(model.Status),
    )
