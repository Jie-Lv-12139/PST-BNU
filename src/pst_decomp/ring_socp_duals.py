from __future__ import annotations

from dataclasses import dataclass
from math import inf, isfinite
from typing import Any

import numpy as np


@dataclass(frozen=True)
class RingSOCPDualAudit:
    dual_constraint_count: int
    dual_soc_constraint_count: int
    dual_finite_entry_count: int
    dual_objective_value: float
    dual_objective_gap: float
    dual_objective_source: str


def _finite_count(value: Any) -> int:
    if value is None:
        return 0
    if isinstance(value, (list, tuple)):
        return sum(_finite_count(item) for item in value)
    if hasattr(value, "tolist"):
        return _finite_count(value.tolist())
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return 0
    return 1 if isfinite(numeric) else 0


def _flatten(value: Any) -> tuple[float, ...]:
    if value is None:
        return ()
    if isinstance(value, (list, tuple)):
        flattened: tuple[float, ...] = ()
        for item in value:
            flattened = flattened + _flatten(item)
        return flattened
    if hasattr(value, "tolist"):
        return _flatten(value.tolist())
    try:
        return (float(value),)
    except (TypeError, ValueError):
        return ()


def _zero_shape(shape: tuple[int, ...]):
    return 0.0 if shape == () else np.zeros(shape)


def _constant_value(expr: Any):
    variables = expr.variables()
    saved = tuple(variable.value for variable in variables)
    for variable in variables:
        variable.value = _zero_shape(variable.shape)
    value = expr.value
    for variable, old_value in zip(variables, saved):
        variable.value = old_value
    return value


def _dual_constant_contribution(constraint: Any) -> float:
    dual_value = getattr(constraint, "dual_value", None)
    if dual_value is None:
        return 0.0
    class_name = constraint.__class__.__name__
    if class_name in {"Inequality", "Equality"}:
        return sum(
            dual * constant
            for dual, constant in zip(_flatten(dual_value), _flatten(_constant_value(constraint.expr)))
        )
    if class_name == "SOC":
        total = 0.0
        for dual_part, arg in zip(dual_value, constraint.args):
            total += sum(
                dual * constant
                for dual, constant in zip(_flatten(dual_part), _flatten(_constant_value(arg)))
            )
        # CVXPY represents SOC(t, x) as (t, x) in the cone and returns the
        # corresponding nonnegative dual-cone vector. Its Lagrangian constant
        # contribution therefore has the opposite sign.
        return -total
    return 0.0


def dual_constant_contribution(constraint: Any) -> float:
    return _dual_constant_contribution(constraint)


def audit_problem_duals(
    constraints: tuple[Any, ...] | list[Any],
    objective_value: float,
) -> RingSOCPDualAudit:
    dual_constraints = 0
    dual_soc_constraints = 0
    finite_entries = 0
    for constraint in constraints:
        dual_value = getattr(constraint, "dual_value", None)
        entry_count = _finite_count(dual_value)
        if entry_count <= 0:
            continue
        dual_constraints += 1
        finite_entries += entry_count
        if constraint.__class__.__name__ == "SOC":
            dual_soc_constraints += 1
    dual_objective = sum(_dual_constant_contribution(constraint) for constraint in constraints)
    gap = abs(float(objective_value) - dual_objective) if isfinite(objective_value) else inf
    return RingSOCPDualAudit(
        dual_constraint_count=dual_constraints,
        dual_soc_constraint_count=dual_soc_constraints,
        dual_finite_entry_count=finite_entries,
        dual_objective_value=float(dual_objective),
        dual_objective_gap=float(gap),
        dual_objective_source="constraint_constant_reconstruction",
    )
