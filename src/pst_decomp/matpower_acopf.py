from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

import gurobipy as gp
from gurobipy import GRB

from .matpower_network import MatpowerPSTCase, branch_admittance
from .matpower_semantics import (
    dispatchable_load_power_factor_ratio,
    evaluate_generator_costs,
    generator_capability_lines,
    supported_angle_interval,
)


@dataclass(frozen=True)
class MatpowerACOPFResult:
    status: str
    tap_vector: tuple[int, ...]
    objective: float
    lower_bound: float
    relative_gap: float
    runtime_seconds: float
    pg_mw: tuple[float, ...]
    qg_mvar: tuple[float, ...]
    vm: tuple[float, ...]
    va_deg: tuple[float, ...]
    branch_from_mva: tuple[float, ...]
    branch_to_mva: tuple[float, ...]
    max_power_balance_residual_mva: float
    max_limit_violation: float
    solver_status_code: int


def build_unsolved_matpower_acopf_result(
    study: MatpowerPSTCase,
    tap_vector: Sequence[int],
    *,
    status: str = "WALL_TIME_LIMIT_NO_SOLUTION",
) -> MatpowerACOPFResult:
    taps = study.validate_tap_vector(tap_vector)
    return MatpowerACOPFResult(
        status=status,
        tap_vector=taps,
        objective=float("inf"),
        lower_bound=float("-inf"),
        relative_gap=float("inf"),
        runtime_seconds=0.0,
        pg_mw=(),
        qg_mvar=(),
        vm=(),
        va_deg=(),
        branch_from_mva=(),
        branch_to_mva=(),
        max_power_balance_residual_mva=float("inf"),
        max_limit_violation=float("inf"),
        solver_status_code=-1,
    )


@dataclass(frozen=True)
class MatpowerACOPFSolveOptions:
    bound_focus: bool = False
    feasibility_focus: bool = False
    best_bound_stop: float | None = None
    objective_cutoff: float | None = None
    objective_ceiling: float | None = None
    solution_limit: int | None = None
    threads: int | None = None
    thermal_limit_model: str = "apparent_power"

    def __post_init__(self) -> None:
        if not isinstance(self.bound_focus, bool):
            raise ValueError("ACOPF bound focus must be boolean")
        if not isinstance(self.feasibility_focus, bool):
            raise ValueError("ACOPF feasibility focus must be boolean")
        if self.bound_focus and self.feasibility_focus:
            raise ValueError("ACOPF bound and feasibility focus are exclusive")
        if self.best_bound_stop is not None:
            if (
                isinstance(self.best_bound_stop, bool)
                or not isinstance(self.best_bound_stop, (int, float))
                or not math.isfinite(self.best_bound_stop)
            ):
                raise ValueError("ACOPF best-bound stop must be finite")
        if self.objective_cutoff is not None and (
            isinstance(self.objective_cutoff, bool)
            or not isinstance(self.objective_cutoff, (int, float))
            or not math.isfinite(self.objective_cutoff)
        ):
            raise ValueError("ACOPF objective cutoff must be finite")
        if self.objective_ceiling is not None and (
            isinstance(self.objective_ceiling, bool)
            or not isinstance(self.objective_ceiling, (int, float))
            or not math.isfinite(self.objective_ceiling)
        ):
            raise ValueError("ACOPF objective ceiling must be finite")
        if self.solution_limit is not None and (
            isinstance(self.solution_limit, bool)
            or not isinstance(self.solution_limit, int)
            or self.solution_limit <= 0
        ):
            raise ValueError("ACOPF solution limit must be a positive integer")
        if self.threads is not None and (
            isinstance(self.threads, bool)
            or not isinstance(self.threads, int)
            or self.threads <= 0
        ):
            raise ValueError("ACOPF threads must be a positive integer")
        if self.thermal_limit_model not in {"apparent_power", "active_power"}:
            raise ValueError(
                "ACOPF thermal limit model must be apparent_power or active_power"
            )


@dataclass(frozen=True)
class MatpowerACOPFWarmStart:
    pg_mw: tuple[float, ...]
    qg_mvar: tuple[float, ...]
    vm: tuple[float, ...]
    va_deg: tuple[float, ...]

    def __post_init__(self) -> None:
        values = self.pg_mw + self.qg_mvar + self.vm + self.va_deg
        if any(not math.isfinite(float(value)) for value in values):
            raise ValueError("ACOPF warm start values must be finite")
        if any(float(value) <= 0.0 for value in self.vm):
            raise ValueError("ACOPF warm start voltage magnitudes must be positive")


def _cost_expression(
    pg_vars: Sequence[gp.Var],
    qg_vars: Sequence[gp.Var],
    case,
) -> gp.QuadExpr:
    expression = gp.QuadExpr()
    generator_count = len(case.generators)
    active_costs = case.generator_costs[:generator_count]
    reactive_costs = case.generator_costs[generator_count:]
    for generator, pg_var, cost in zip(case.generators, pg_vars, active_costs):
        if generator.status <= 0:
            continue
        expression += _polynomial_cost_expression(pg_var, cost)
    for generator, qg_var, cost in zip(case.generators, qg_vars, reactive_costs):
        if generator.status <= 0:
            continue
        expression += _polynomial_cost_expression(qg_var, cost)
    return expression


def _polynomial_cost_expression(variable: gp.Var, cost) -> gp.QuadExpr:
    expression = gp.QuadExpr()
    if cost.model != 2 or len(cost.coefficients) > 3:
        raise ValueError("ACOPF currently requires quadratic polynomial generator costs")
    padded = (0.0,) * (3 - len(cost.coefficients)) + cost.coefficients
    quadratic, linear, constant = padded
    if quadratic < -1e-12:
        raise ValueError("generator cost must be convex")
    expression += quadratic * variable * variable + linear * variable + constant
    return expression


def _status_name(
    status_code: int,
    solution_count: int,
    *,
    bound_target_requested: bool = False,
    objective_cutoff_requested: bool = False,
    objective_ceiling_requested: bool = False,
    solution_limit_requested: bool = False,
) -> str:
    if status_code == GRB.OPTIMAL:
        return "OPTIMAL"
    if status_code == GRB.TIME_LIMIT and solution_count > 0:
        return "TIME_LIMIT_WITH_SOLUTION"
    if status_code == GRB.SUBOPTIMAL and solution_count > 0:
        return "SUBOPTIMAL_WITH_SOLUTION"
    if status_code == GRB.SOLUTION_LIMIT and solution_limit_requested:
        return (
            "SOLUTION_LIMIT_WITH_SOLUTION"
            if solution_count > 0 else "SOLUTION_LIMIT_NO_SOLUTION"
        )
    if status_code == GRB.INFEASIBLE and objective_ceiling_requested:
        return "OBJECTIVE_CEILING_SET_INFEASIBLE"
    if status_code == GRB.INFEASIBLE:
        return "INFEASIBLE"
    if status_code == GRB.CUTOFF and objective_cutoff_requested:
        return "CUTOFF_PROVEN_NO_BETTER_SOLUTION"
    if status_code == GRB.USER_OBJ_LIMIT and bound_target_requested:
        return (
            "BOUND_TARGET_REACHED_WITH_SOLUTION"
            if solution_count > 0
            else "BOUND_TARGET_REACHED_NO_SOLUTION"
        )
    return f"GUROBI_STATUS_{status_code}"


def _apply_global_solve_options(
    model: gp.Model,
    options: MatpowerACOPFSolveOptions,
) -> None:
    if options.bound_focus:
        model.Params.MIPFocus = 3
        model.Params.OBBT = 3
    if options.feasibility_focus:
        model.Params.MIPFocus = 1
        model.Params.Heuristics = 0.5
    if options.best_bound_stop is not None:
        model.Params.BestBdStop = float(options.best_bound_stop)
    if options.objective_cutoff is not None:
        model.Params.Cutoff = float(options.objective_cutoff)
    if options.solution_limit is not None:
        model.Params.SolutionLimit = options.solution_limit
    if options.threads is not None:
        model.Params.Threads = options.threads


def solve_fixed_tap_acopf(
    study: MatpowerPSTCase,
    tap_vector: Sequence[int],
    *,
    time_limit_seconds: float = 300.0,
    relative_gap_tolerance: float = 1e-8,
    solve_options: MatpowerACOPFSolveOptions | None = None,
    warm_start: MatpowerACOPFWarmStart | None = None,
) -> MatpowerACOPFResult:
    taps = study.validate_tap_vector(tap_vector)
    if time_limit_seconds <= 0.0:
        raise ValueError("ACOPF time limit must be positive")
    options = (
        MatpowerACOPFSolveOptions()
        if solve_options is None
        else solve_options
    )
    if not isinstance(options, MatpowerACOPFSolveOptions):
        raise ValueError("ACOPF solve options must use MatpowerACOPFSolveOptions")
    if warm_start is not None and not isinstance(
        warm_start,
        MatpowerACOPFWarmStart,
    ):
        raise ValueError("ACOPF warm start must use MatpowerACOPFWarmStart")
    case = study.network
    if warm_start is not None and (
        len(warm_start.pg_mw) != len(case.generators)
        or len(warm_start.qg_mvar) != len(case.generators)
        or len(warm_start.vm) != len(case.buses)
        or len(warm_start.va_deg) != len(case.buses)
    ):
        raise ValueError("ACOPF warm start dimensions do not match the network")
    bus_ids = tuple(bus.bus_id for bus in case.buses)
    bus_position = {bus_id: idx for idx, bus_id in enumerate(bus_ids)}
    model = gp.Model(f"acopf_{case.name}")
    model.Params.OutputFlag = 0
    model.Params.NonConvex = 2
    model.Params.TimeLimit = float(time_limit_seconds)
    model.Params.MIPGap = float(relative_gap_tolerance)
    model.Params.FeasibilityTol = 1e-9
    model.Params.OptimalityTol = 1e-9
    _apply_global_solve_options(model, options)

    e_vars = tuple(
        model.addVar(
            lb=bus.vmin if bus.bus_id == case.reference_bus_id else -bus.vmax,
            ub=bus.vmax,
            name=f"e_{bus.bus_id}",
        )
        for bus in case.buses
    )
    f_vars = tuple(
        model.addVar(
            lb=0.0 if bus.bus_id == case.reference_bus_id else -bus.vmax,
            ub=0.0 if bus.bus_id == case.reference_bus_id else bus.vmax,
            name=f"f_{bus.bus_id}",
        )
        for bus in case.buses
    )
    pg_vars = tuple(
        model.addVar(
            lb=gen.pmin_mw if gen.status > 0 else 0.0,
            ub=gen.pmax_mw if gen.status > 0 else 0.0,
            name=f"pg_{idx}",
        )
        for idx, gen in enumerate(case.generators)
    )
    qg_vars = tuple(
        model.addVar(
            lb=gen.qmin_mvar if gen.status > 0 else 0.0,
            ub=gen.qmax_mvar if gen.status > 0 else 0.0,
            name=f"qg_{idx}",
        )
        for idx, gen in enumerate(case.generators)
    )
    pf_vars = tuple(
        model.addVar(lb=-GRB.INFINITY, ub=GRB.INFINITY, name=f"pf_{idx}")
        for idx in range(len(case.branches))
    )
    qf_vars = tuple(
        model.addVar(lb=-GRB.INFINITY, ub=GRB.INFINITY, name=f"qf_{idx}")
        for idx in range(len(case.branches))
    )
    pt_vars = tuple(
        model.addVar(lb=-GRB.INFINITY, ub=GRB.INFINITY, name=f"pt_{idx}")
        for idx in range(len(case.branches))
    )
    qt_vars = tuple(
        model.addVar(lb=-GRB.INFINITY, ub=GRB.INFINITY, name=f"qt_{idx}")
        for idx in range(len(case.branches))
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
    for idx, bus in enumerate(case.buses):
        e_vars[idx].Start = e_start[idx]
        f_vars[idx].Start = f_start[idx]
        voltage_square = e_vars[idx] * e_vars[idx] + f_vars[idx] * f_vars[idx]
        model.addQConstr(voltage_square >= bus.vmin * bus.vmin, name=f"vmin_{bus.bus_id}")
        model.addQConstr(voltage_square <= bus.vmax * bus.vmax, name=f"vmax_{bus.bus_id}")
    start_pg = warm_start.pg_mw if warm_start is not None else tuple(
        gen.pg_mw for gen in case.generators
    )
    start_qg = warm_start.qg_mvar if warm_start is not None else tuple(
        gen.qg_mvar for gen in case.generators
    )
    for idx, gen in enumerate(case.generators):
        pg_vars[idx].Start = (
            min(gen.pmax_mw, max(gen.pmin_mw, start_pg[idx]))
            if gen.status > 0 else 0.0
        )
        qg_vars[idx].Start = (
            min(gen.qmax_mvar, max(gen.qmin_mvar, start_qg[idx]))
            if gen.status > 0 else 0.0
        )
        _add_generator_semantics(model, idx, gen, pg_vars[idx], qg_vars[idx])

    for branch_idx, branch in enumerate(case.branches):
        if branch.status <= 0:
            for variable in (
                pf_vars[branch_idx],
                qf_vars[branch_idx],
                pt_vars[branch_idx],
                qt_vars[branch_idx],
            ):
                model.addConstr(variable == 0.0)
                variable.Start = 0.0
            continue
        from_idx = bus_position[branch.from_bus]
        to_idx = bus_position[branch.to_bus]
        e_from, f_from = e_vars[from_idx], f_vars[from_idx]
        e_to, f_to = e_vars[to_idx], f_vars[to_idx]
        v_from = e_from * e_from + f_from * f_from
        v_to = e_to * e_to + f_to * f_to
        c_value = e_from * e_to + f_from * f_to
        s_value = f_from * e_to - e_from * f_to
        admittance = branch_admittance(
            branch,
            shift_deg=study.branch_shift_deg(branch_idx, taps),
        )
        start_v_from = complex(e_start[from_idx], f_start[from_idx])
        start_v_to = complex(e_start[to_idx], f_start[to_idx])
        start_from_current = (
            admittance.yff * start_v_from
            + admittance.yft * start_v_to
        )
        start_to_current = (
            admittance.ytf * start_v_from
            + admittance.ytt * start_v_to
        )
        start_from_flow = (
            case.base_mva
            * start_v_from
            * start_from_current.conjugate()
        )
        start_to_flow = (
            case.base_mva
            * start_v_to
            * start_to_current.conjugate()
        )
        pf_vars[branch_idx].Start = start_from_flow.real
        qf_vars[branch_idx].Start = start_from_flow.imag
        pt_vars[branch_idx].Start = start_to_flow.real
        qt_vars[branch_idx].Start = start_to_flow.imag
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
        model.addQConstr(pf_vars[branch_idx] == case.base_mva * pf_pu)
        model.addQConstr(qf_vars[branch_idx] == case.base_mva * qf_pu)
        model.addQConstr(pt_vars[branch_idx] == case.base_mva * pt_pu)
        model.addQConstr(qt_vars[branch_idx] == case.base_mva * qt_pu)
        _add_angle_constraints(
            model,
            branch_idx,
            branch,
            c_value,
            s_value,
        )
        if branch.rate_a_mva > 0.0 and options.thermal_limit_model == "apparent_power":
            rate_square = branch.rate_a_mva * branch.rate_a_mva
            model.addQConstr(
                pf_vars[branch_idx] * pf_vars[branch_idx]
                + qf_vars[branch_idx] * qf_vars[branch_idx]
                <= rate_square,
                name=f"thermal_from_{branch_idx}",
            )
            model.addQConstr(
                pt_vars[branch_idx] * pt_vars[branch_idx]
                + qt_vars[branch_idx] * qt_vars[branch_idx]
                <= rate_square,
                name=f"thermal_to_{branch_idx}",
            )
        elif branch.rate_a_mva > 0.0:
            model.addConstr(
                pf_vars[branch_idx] >= -branch.rate_a_mva,
                name=f"active_thermal_from_lower_{branch_idx}",
            )
            model.addConstr(
                pf_vars[branch_idx] <= branch.rate_a_mva,
                name=f"active_thermal_from_upper_{branch_idx}",
            )
            model.addConstr(
                pt_vars[branch_idx] >= -branch.rate_a_mva,
                name=f"active_thermal_to_lower_{branch_idx}",
            )
            model.addConstr(
                pt_vars[branch_idx] <= branch.rate_a_mva,
                name=f"active_thermal_to_upper_{branch_idx}",
            )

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
        voltage_square = e_vars[bus_idx] * e_vars[bus_idx] + f_vars[bus_idx] * f_vars[bus_idx]
        model.addQConstr(
            gp.quicksum(pg_vars[idx] for idx in generator_indices) - bus.pd_mw
            == gp.quicksum(pf_vars[idx] for idx in from_indices)
            + gp.quicksum(pt_vars[idx] for idx in to_indices)
            + bus.gs_mw_at_1pu * voltage_square,
            name=f"p_balance_{bus.bus_id}",
        )
        model.addQConstr(
            gp.quicksum(qg_vars[idx] for idx in generator_indices) - bus.qd_mvar
            == gp.quicksum(qf_vars[idx] for idx in from_indices)
            + gp.quicksum(qt_vars[idx] for idx in to_indices)
            - bus.bs_mvar_at_1pu * voltage_square,
            name=f"q_balance_{bus.bus_id}",
        )

    objective_expression = _cost_expression(pg_vars, qg_vars, case)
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
            status,
            taps,
            model,
            lower_bound_floor=(
                options.objective_ceiling
                if status == "OBJECTIVE_CEILING_SET_INFEASIBLE"
                else None
            ),
            lower_bound_cap=options.objective_ceiling,
        )

    pg = tuple(float(variable.X) for variable in pg_vars)
    qg = tuple(float(variable.X) for variable in qg_vars)
    e_values = tuple(float(variable.X) for variable in e_vars)
    f_values = tuple(float(variable.X) for variable in f_vars)
    vm = tuple(math.hypot(e_value, f_value) for e_value, f_value in zip(e_values, f_values))
    va = tuple(
        math.degrees(math.atan2(f_value, e_value))
        for e_value, f_value in zip(e_values, f_values)
    )
    audit = _audit_solution(
        study,
        taps,
        pg,
        qg,
        e_values,
        f_values,
        thermal_limit_model=options.thermal_limit_model,
    )
    objective = evaluate_generator_costs(case, pg, qg)
    lower_bound = float(model.ObjBound)
    relative_gap = max(0.0, objective - lower_bound) / max(abs(objective), 1e-12)
    return MatpowerACOPFResult(
        status=status,
        tap_vector=taps,
        objective=float(objective),
        lower_bound=lower_bound,
        relative_gap=float(relative_gap),
        runtime_seconds=float(model.Runtime),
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
    angle_min_deg, angle_max_deg = interval
    model.addQConstr(c_value >= 0.0, name=f"angle_c_positive_{branch_index}")
    model.addQConstr(
        s_value >= math.tan(math.radians(angle_min_deg)) * c_value,
        name=f"angle_min_{branch_index}",
    )
    model.addQConstr(
        s_value <= math.tan(math.radians(angle_max_deg)) * c_value,
        name=f"angle_max_{branch_index}",
    )


def _add_generator_semantics(model, index, generator, pg_var, qg_var) -> None:
    capability = generator_capability_lines(generator)
    if capability:
        upper, lower = capability
        model.addConstr(
            qg_var <= upper.slope * pg_var + upper.intercept,
            name=f"generator_capability_upper_{index}",
        )
        model.addConstr(
            qg_var >= lower.slope * pg_var + lower.intercept,
            name=f"generator_capability_lower_{index}",
        )
    power_factor = dispatchable_load_power_factor_ratio(generator)
    if power_factor is not None:
        model.addConstr(
            qg_var == power_factor * pg_var,
            name=f"dispatchable_load_power_factor_{index}",
        )


@dataclass(frozen=True)
class _SolutionAudit:
    branch_from_mva: tuple[float, ...]
    branch_to_mva: tuple[float, ...]
    max_balance_residual: float
    max_limit_violation: float


def _audit_solution(
    study: MatpowerPSTCase,
    taps: tuple[int, ...],
    pg: tuple[float, ...],
    qg: tuple[float, ...],
    e_values: tuple[float, ...],
    f_values: tuple[float, ...],
    *,
    thermal_limit_model: str = "apparent_power",
) -> _SolutionAudit:
    case = study.network
    positions = {bus.bus_id: idx for idx, bus in enumerate(case.buses)}
    voltages = tuple(complex(e_value, f_value) for e_value, f_value in zip(e_values, f_values))
    from_flows: tuple[complex, ...] = ()
    to_flows: tuple[complex, ...] = ()
    for branch_index, branch in enumerate(case.branches):
        if branch.status <= 0:
            from_flows += (0.0j,)
            to_flows += (0.0j,)
            continue
        admittance = branch_admittance(
            branch,
            shift_deg=study.branch_shift_deg(branch_index, taps),
        )
        v_from = voltages[positions[branch.from_bus]]
        v_to = voltages[positions[branch.to_bus]]
        from_current = admittance.yff * v_from + admittance.yft * v_to
        to_current = admittance.ytf * v_from + admittance.ytt * v_to
        from_flows += (case.base_mva * v_from * from_current.conjugate(),)
        to_flows += (case.base_mva * v_to * to_current.conjugate(),)
    balances = _balance_residuals(case, pg, qg, voltages, from_flows, to_flows)
    violations = _limit_violations(
        case,
        pg,
        qg,
        voltages,
        from_flows,
        to_flows,
        thermal_limit_model=thermal_limit_model,
    )
    return _SolutionAudit(
        branch_from_mva=tuple(abs(value) for value in from_flows),
        branch_to_mva=tuple(abs(value) for value in to_flows),
        max_balance_residual=max((abs(value) for value in balances), default=0.0),
        max_limit_violation=max(violations, default=0.0),
    )


def _balance_residuals(case, pg, qg, voltages, from_flows, to_flows):
    residuals: tuple[complex, ...] = ()
    for bus_index, bus in enumerate(case.buses):
        generated = sum(
            complex(pg[idx], qg[idx])
            for idx, gen in enumerate(case.generators)
            if gen.bus_id == bus.bus_id
        )
        branch_flow = sum(
            from_flows[idx]
            for idx, branch in enumerate(case.branches)
            if branch.from_bus == bus.bus_id
        ) + sum(
            to_flows[idx]
            for idx, branch in enumerate(case.branches)
            if branch.to_bus == bus.bus_id
        )
        voltage_square = abs(voltages[bus_index]) ** 2
        shunt = complex(bus.gs_mw_at_1pu, -bus.bs_mvar_at_1pu) * voltage_square
        residuals += (generated - complex(bus.pd_mw, bus.qd_mvar) - branch_flow - shunt,)
    return residuals


def _limit_violations(
    case,
    pg,
    qg,
    voltages,
    from_flows,
    to_flows,
    *,
    thermal_limit_model: str = "apparent_power",
):
    voltage_violations = tuple(
        max(0.0, bus.vmin - abs(voltages[idx]), abs(voltages[idx]) - bus.vmax)
        for idx, bus in enumerate(case.buses)
    )
    generator_violations = tuple(
        (
            max(
                0.0,
                gen.pmin_mw - pg[idx],
                pg[idx] - gen.pmax_mw,
                gen.qmin_mvar - qg[idx],
                qg[idx] - gen.qmax_mvar,
            )
            if gen.status > 0
            else max(abs(pg[idx]), abs(qg[idx]))
        )
        for idx, gen in enumerate(case.generators)
    )
    if thermal_limit_model == "apparent_power":
        thermal_measure = abs
    elif thermal_limit_model == "active_power":
        thermal_measure = lambda value: abs(value.real)
    else:
        raise ValueError(f"unknown thermal limit model: {thermal_limit_model}")
    thermal_violations = tuple(
        max(
            0.0,
            thermal_measure(from_flows[idx]) - branch.rate_a_mva,
            thermal_measure(to_flows[idx]) - branch.rate_a_mva,
        )
        for idx, branch in enumerate(case.branches)
        if branch.status > 0 and branch.rate_a_mva > 0.0
    )
    capability_violations = tuple(
        _generator_semantic_violation(generator, pg[idx], qg[idx])
        for idx, generator in enumerate(case.generators)
    )
    angle_violations = tuple(
        _branch_angle_violation(case, branch, voltages)
        for branch in case.branches
        if branch.status > 0
    )
    return (
        voltage_violations
        + generator_violations
        + thermal_violations
        + capability_violations
        + angle_violations
    )


def _generator_semantic_violation(generator, pg_value: float, qg_value: float) -> float:
    if generator.status <= 0:
        return max(abs(pg_value), abs(qg_value))
    violation = 0.0
    capability = generator_capability_lines(generator)
    if capability:
        upper, lower = capability
        violation = max(
            violation,
            qg_value - upper.value(pg_value),
            lower.value(pg_value) - qg_value,
        )
    power_factor = dispatchable_load_power_factor_ratio(generator)
    if power_factor is not None:
        violation = max(violation, abs(qg_value - power_factor * pg_value))
    return max(0.0, float(violation))


def _branch_angle_violation(case, branch, voltages) -> float:
    interval = supported_angle_interval(branch)
    if interval is None:
        return 0.0
    positions = {bus.bus_id: idx for idx, bus in enumerate(case.buses)}
    angle = math.degrees(
        math.atan2(
            (voltages[positions[branch.from_bus]] * voltages[positions[branch.to_bus]].conjugate()).imag,
            (voltages[positions[branch.from_bus]] * voltages[positions[branch.to_bus]].conjugate()).real,
        )
    )
    return max(0.0, interval[0] - angle, angle - interval[1])


def _empty_result(
    status: str,
    taps: tuple[int, ...],
    model: gp.Model,
    *,
    lower_bound_floor: float | None = None,
    lower_bound_cap: float | None = None,
) -> MatpowerACOPFResult:
    model_bound = (
        float(model.ObjBound) if math.isfinite(model.ObjBound) else float("-inf")
    )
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
    return MatpowerACOPFResult(
        status=status,
        tap_vector=taps,
        objective=float("inf"),
        lower_bound=float(lower_bound),
        relative_gap=float("inf"),
        runtime_seconds=float(model.Runtime),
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
