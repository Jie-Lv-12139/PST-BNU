from __future__ import annotations

import math
from dataclasses import replace
from math import inf


def scale_matpower_loads(study, multiplier):
    return replace(
        study,
        network=replace(
            study.network,
            buses=tuple(
                replace(
                    bus,
                    pd_mw=bus.pd_mw * multiplier,
                    qd_mvar=bus.qd_mvar * multiplier,
                )
                for bus in study.network.buses
            ),
        ),
    )


def normalise_load_multipliers(values):
    multipliers = tuple(float(value) for value in values)
    if not multipliers or any(
        not math.isfinite(value) or value <= 0.0
        for value in multipliers
    ):
        raise ValueError("scenario load multipliers must be positive and finite")
    return multipliers


def normalise_probabilities(values, count):
    probabilities = (
        tuple(float(value) for value in values)
        if values is not None
        else tuple(1.0 / count for _ in range(count))
    )
    if len(probabilities) != count or any(value < 0.0 for value in probabilities):
        raise ValueError("nominal probability width or sign is invalid")
    if abs(sum(probabilities) - 1.0) > 1e-9:
        raise ValueError("nominal probabilities must sum to one")
    return probabilities


def network_independent_cost_floor(study):
    case = study.network
    count = len(case.generators)
    active_costs = case.generator_costs[:count]
    reactive_costs = case.generator_costs[count:]
    floor = 0.0
    for index, generator in enumerate(case.generators):
        if generator.status <= 0:
            continue
        floor += minimum_polynomial_cost(
            active_costs[index],
            generator.pmin_mw,
            generator.pmax_mw,
        )
        if index < len(reactive_costs):
            floor += minimum_polynomial_cost(
                reactive_costs[index],
                generator.qmin_mvar,
                generator.qmax_mvar,
            )
    return float(floor)


def minimum_polynomial_cost(cost, lower, upper):
    if cost.model != 2 or len(cost.coefficients) > 3:
        raise ValueError("decomposition requires quadratic polynomial costs")
    quadratic, linear, _constant = (
        (0.0,) * (3 - len(cost.coefficients)) + cost.coefficients
    )
    candidates = (lower, upper)
    if quadratic > 1e-12:
        stationary = min(max(-linear / (2.0 * quadratic), lower), upper)
        candidates += (stationary,)
    return min(cost.evaluate(value) for value in candidates)


def relative_optimality_gap(upper_bound, lower_bound):
    if not math.isfinite(upper_bound) or not math.isfinite(lower_bound):
        return inf
    return max(0.0, upper_bound - lower_bound) / max(abs(upper_bound), 1.0)
