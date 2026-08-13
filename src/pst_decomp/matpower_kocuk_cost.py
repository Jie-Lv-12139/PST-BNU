from __future__ import annotations

import math

import cvxpy as cp


def build_kocuk_objective(
    case,
    variables,
    objective_variable,
    objective_sense,
):
    if objective_variable is not None:
        variable_name, variable_index = objective_variable
        if variable_index < 0 or variable_index >= len(case.branches):
            raise ValueError("objective branch index is outside the network")
        target = (
            variables.c_var[variable_index]
            if variable_name == "cij"
            else variables.s_var[variable_index]
        )
        if objective_sense == "max":
            target = -target
        elif objective_sense != "min":
            raise ValueError("objective sense must be min or max")
        return target, 0.0, f"{objective_sense}_{variable_name}_{variable_index}"

    expression = 0.0
    constant = 0.0
    generator_count = len(case.generators)
    active_costs = case.generator_costs[:generator_count]
    reactive_costs = case.generator_costs[generator_count:]
    for idx, (generator, cost) in enumerate(zip(case.generators, active_costs)):
        if generator.status <= 0:
            continue
        quadratic, linear, fixed = _cost_coefficients(cost)
        expression += (
            variables.p_quadratic_cost[idx]
            if quadratic > 1e-12 else 0.0
        ) + linear * variables.pg[idx]
        constant += fixed
    for idx, (generator, cost) in enumerate(zip(case.generators, reactive_costs)):
        if generator.status <= 0:
            continue
        quadratic, linear, fixed = _cost_coefficients(cost)
        expression += (
            variables.q_quadratic_cost[idx]
            if quadratic > 1e-12 else 0.0
        ) + linear * variables.qg[idx]
        constant += fixed
    return expression + constant, constant, "generation_cost"


def add_kocuk_quadratic_cost_constraints(case, variables, add) -> None:
    generator_count = len(case.generators)
    active_costs = case.generator_costs[:generator_count]
    reactive_costs = case.generator_costs[generator_count:]
    for idx, (generator, cost) in enumerate(zip(case.generators, active_costs)):
        quadratic = _cost_coefficients(cost)[0]
        _add_cost_epigraph(
            add,
            f"p_quadratic_cost_{idx}",
            variables.p_quadratic_cost[idx],
            variables.pg[idx],
            quadratic if generator.status > 0 else 0.0,
            max(
                1.0,
                abs(float(generator.pmin_mw)),
                abs(float(generator.pmax_mw)),
            ),
        )
    for idx, generator in enumerate(case.generators):
        cost = reactive_costs[idx] if idx < len(reactive_costs) else None
        quadratic = _cost_coefficients(cost)[0] if cost is not None else 0.0
        _add_cost_epigraph(
            add,
            f"q_quadratic_cost_{idx}",
            variables.q_quadratic_cost[idx],
            variables.qg[idx],
            quadratic if generator.status > 0 else 0.0,
            max(
                1.0,
                abs(float(generator.qmin_mvar)),
                abs(float(generator.qmax_mvar)),
            ),
        )


def _add_cost_epigraph(
    add,
    row_id,
    epigraph,
    dispatch,
    quadratic,
    dispatch_scale,
) -> None:
    if quadratic > 1e-12:
        cost_scale = max(1.0, float(quadratic) * dispatch_scale**2)
        add(
            row_id,
            "quadratic_cost_soc",
            cp.SOC(
                epigraph / cost_scale + 1.0,
                cp.hstack((
                    2.0 * math.sqrt(quadratic / cost_scale) * dispatch,
                    epigraph / cost_scale - 1.0,
                )),
            ),
        )
    else:
        add(f"{row_id}_zero", "quadratic_cost", epigraph == 0.0)


def _cost_coefficients(cost):
    if cost.model != 2 or len(cost.coefficients) > 3:
        raise ValueError("Kocuk node requires quadratic polynomial costs")
    coefficients = (0.0,) * (3 - len(cost.coefficients)) + cost.coefficients
    if coefficients[0] < -1e-12:
        raise ValueError("generator cost must be convex")
    return coefficients
