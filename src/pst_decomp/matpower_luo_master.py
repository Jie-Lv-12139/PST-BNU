from __future__ import annotations

import math
import operator
from dataclasses import dataclass
from math import inf
from typing import Sequence

from scipy.optimize import Bounds as ScipyBounds
from scipy.optimize import LinearConstraint, milp


DEFAULT_MAX_WALL_SECONDS = 1800.0
MASTER_SELECTOR_DECODE_TOLERANCE = 1e-5


@dataclass(frozen=True)
class MatpowerMasterCut:
    coefficients: tuple[float, ...]
    constant: float
    source: str
    selected_tap_vector: tuple[int, ...] | None
    scenario_names: tuple[str, ...]
    probabilities: tuple[float, ...]
    cglp_certificate_count: int
    max_cglp_certificate_residual: float
    raw_dual_row_count: int
    missing_dual_row_count: int

    def value(self, y: Sequence[int | float]) -> float:
        if len(y) != len(self.coefficients):
            raise ValueError("master cut y width mismatch")
        return float(
            self.constant
            + sum(
                coefficient * float(value)
                for coefficient, value in zip(self.coefficients, y)
            )
        )


@dataclass(frozen=True)
class MatpowerMasterSolution:
    status: str
    selected_tap_vector: tuple[int, ...]
    y: tuple[int, ...]
    eta: float
    lower_bound: float
    active_cut_count: int
    max_cut_violation: float


def normalise_iteration_limit(value):
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("max_iterations must be a positive integer or None")
    try:
        limit = operator.index(value)
    except TypeError as exc:
        raise ValueError(
            "max_iterations must be a positive integer or None"
        ) from exc
    if limit <= 0:
        raise ValueError("max_iterations must be a positive integer or None")
    return limit


def normalise_wall_limit(value):
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("max_wall_seconds must be positive and finite or None")
    try:
        limit = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "max_wall_seconds must be positive and finite or None"
        ) from exc
    if not math.isfinite(limit) or limit <= 0.0:
        raise ValueError("max_wall_seconds must be positive and finite or None")
    return limit


def master_lb_improved(current, previous):
    tolerance = 1e-9 * max(1.0, abs(current), abs(previous))
    return current > previous + tolerance


def perspective_structure_counts(contexts):
    perspectives = tuple(
        context.perspective
        for context in contexts
        if context.perspective is not None
    )
    if not perspectives:
        assert all(context.perspective is None for context in contexts)
        return 0, 0
    assert len(perspectives) == len(contexts)
    local_copy_counts = {item.local_copy_count for item in perspectives}
    anchor_counts = {item.anchor_count for item in perspectives}
    assert len(local_copy_counts) == 1
    assert len(anchor_counts) == 1
    return next(iter(local_copy_counts)), next(iter(anchor_counts))


def solve_factorized_master(
    study,
    cuts: Sequence[MatpowerMasterCut],
    global_floor: float,
    *,
    excluded_tap_vectors: Sequence[Sequence[int]] = (),
) -> MatpowerMasterSolution:
    layout = study.selector_layout
    master_cuts = tuple(cuts)
    floor = float(global_floor)
    if not math.isfinite(floor):
        raise ValueError("master global floor must be finite")
    if any(len(cut.coefficients) != layout.width for cut in master_cuts):
        raise ValueError("master cut width must match the selector layout")
    excluded = tuple(
        study.validate_tap_vector(tap_vector)
        for tap_vector in excluded_tap_vectors
    )
    if len(frozenset(excluded)) != len(excluded):
        raise ValueError("excluded master tap vectors must be unique")

    variable_count = layout.width + 1
    objective = [0.0] * layout.width + [1.0]
    rows: list[list[float]] = []
    lower: list[float] = []
    upper: list[float] = []
    for device_index in range(len(layout.block_sizes)):
        block = layout.block_slice(device_index)
        rows.append(
            [
                1.0 if block.start <= index < block.stop else 0.0
                for index in range(variable_count)
            ]
        )
        lower.append(1.0)
        upper.append(1.0)
    for cut in master_cuts:
        rows.append([-value for value in cut.coefficients] + [1.0])
        lower.append(cut.constant)
        upper.append(inf)
    for tap_vector in excluded:
        encoded = layout.encode(tap_vector)
        rows.append([float(value) for value in encoded] + [0.0])
        lower.append(-inf)
        upper.append(float(len(layout.block_sizes) - 1))

    bounds = ScipyBounds(
        [0.0] * layout.width + [floor],
        [1.0] * layout.width + [inf],
    )
    integrality = [1] * layout.width + [0]
    result = milp(
        c=objective,
        integrality=integrality,
        bounds=bounds,
        constraints=LinearConstraint(rows, lower, upper),
        options={"disp": False},
    )
    if not result.success or result.x is None:
        zero_tap = tuple(0 for _ in layout.tap_values_by_device)
        return MatpowerMasterSolution(
            status="infeasible",
            selected_tap_vector=zero_tap,
            y=layout.encode(zero_tap),
            eta=inf,
            lower_bound=inf,
            active_cut_count=0,
            max_cut_violation=inf,
        )

    primary = float(
        result.fun
        if result.fun is not None
        else sum(value * coefficient for value, coefficient in zip(result.x, objective))
    )
    tie_rows = rows + [objective]
    tie_result = milp(
        c=_additive_tie_objective(layout),
        integrality=integrality,
        bounds=bounds,
        constraints=LinearConstraint(
            tie_rows,
            lower + [-inf],
            upper + [primary + 1e-7],
        ),
        options={"disp": False},
    )
    values = (
        tie_result.x
        if tie_result.success and tie_result.x is not None
        else result.x
    )
    selected_tap = layout.decode(
        values[: layout.width],
        tolerance=MASTER_SELECTOR_DECODE_TOLERANCE,
    )
    y = layout.encode(selected_tap)
    eta = max(floor, max((cut.value(y) for cut in master_cuts), default=floor))
    slacks = tuple(eta - cut.value(y) for cut in master_cuts)
    return MatpowerMasterSolution(
        status="optimal",
        selected_tap_vector=selected_tap,
        y=y,
        eta=eta,
        lower_bound=eta,
        active_cut_count=sum(abs(slack) <= 1e-7 for slack in slacks),
        max_cut_violation=max(
            (max(0.0, -slack) for slack in slacks),
            default=0.0,
        ),
    )


def _additive_tie_objective(layout) -> list[float]:
    base = max(layout.block_sizes) + 1
    coefficients = tuple(
        abs(tap) + 0.25 * local_index / (base ** (device_index + 1))
        for device_index, block in enumerate(layout.tap_values_by_device)
        for local_index, tap in enumerate(block)
    )
    return [float(value) for value in coefficients] + [0.0]
