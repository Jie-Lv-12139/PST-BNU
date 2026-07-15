from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Sequence

import cvxpy as cp
import numpy as np

from .matpower_luo_support import (
    normalise_probabilities,
    normalise_total_variation_radius,
)


@dataclass(frozen=True)
class TotalVariationWorstCaseEpigraph:
    objective: Any
    constraints: tuple[Any, ...]
    nominal_probabilities: tuple[float, ...]
    total_variation_radius: float
    eta: Any | None
    lambda_variable: Any | None
    gamma: Any | None


def build_total_variation_worst_case_epigraph(
    scenario_costs: Sequence[Any],
    *,
    nominal_probabilities: Sequence[float] | None,
    total_variation_radius: float,
    name_prefix: str = "direct_tv",
) -> TotalVariationWorstCaseEpigraph:
    costs = tuple(
        value if isinstance(value, cp.Expression) else cp.Constant(float(value))
        for value in scenario_costs
    )
    if not costs or any(cost.shape != () for cost in costs):
        raise ValueError("TV epigraph requires nonempty scalar scenario costs")
    probabilities = normalise_probabilities(
        nominal_probabilities,
        len(costs),
    )
    radius = normalise_total_variation_radius(total_variation_radius)
    if not isinstance(name_prefix, str) or not name_prefix:
        raise ValueError("TV epigraph name prefix must be nonempty text")

    if radius == 0.0:
        objective = sum(
            probability * cost
            for probability, cost in zip(probabilities, costs)
        )
        return TotalVariationWorstCaseEpigraph(
            objective=objective,
            constraints=(),
            nominal_probabilities=probabilities,
            total_variation_radius=radius,
            eta=None,
            lambda_variable=None,
            gamma=None,
        )

    eta = cp.Variable(name=f"{name_prefix}_eta")
    lambda_variable = cp.Variable(len(costs), name=f"{name_prefix}_lambda")
    gamma = cp.Variable(nonneg=True, name=f"{name_prefix}_gamma")
    cost_vector = cp.hstack(costs)
    constraints = (
        eta + lambda_variable >= cost_vector,
        lambda_variable <= gamma,
        -lambda_variable <= gamma,
    )
    # Luo-Mehrotra (53) uses the full L1 budget, so the dual coefficient is
    # radius rather than twice the radius.
    objective = (
        eta
        + cp.sum(cp.multiply(np.asarray(probabilities), lambda_variable))
        + radius * gamma
    )
    if not objective.is_convex() or not all(row.is_dcp() for row in constraints):
        raise ValueError("TV worst-case epigraph must remain convex and DCP")
    if not math.isfinite(radius):
        raise ValueError("TV radius must be finite")
    return TotalVariationWorstCaseEpigraph(
        objective=objective,
        constraints=constraints,
        nominal_probabilities=probabilities,
        total_variation_radius=radius,
        eta=eta,
        lambda_variable=lambda_variable,
        gamma=gamma,
    )
