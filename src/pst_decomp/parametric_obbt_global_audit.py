from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Sequence

from .parametric_obbt import (
    LinearParametricRelaxation,
    ParametricOBBTCut,
    generate_parametric_obbt_cut,
    solve_parametric_obbt_cut,
    validate_parametric_cut_on_points,
)


TOLERANCE = 1e-8


@dataclass(frozen=True)
class FixedIncumbentBoundViolation:
    sense: Literal["lower", "upper"]
    fixed_y: tuple[int, ...]
    fixed_bound: float
    y: tuple[int, ...]
    x: tuple[float, ...]


@dataclass(frozen=True)
class ParametricOBBTGlobalValidityAudit:
    status: str
    parametric_lower_valid_all_y: bool
    parametric_upper_valid_all_y: bool
    parametric_lower_matches_obbt_all_y: bool
    parametric_upper_matches_obbt_all_y: bool
    fixed_incumbent_lower_constant_rejected_global: bool
    fixed_incumbent_upper_constant_rejected_global: bool
    fixed_lower_violation: FixedIncumbentBoundViolation
    fixed_upper_violation: FixedIncumbentBoundViolation
    binary_y_count: int
    feasible_point_count: int


def build_parametric_obbt_global_validity_audit() -> ParametricOBBTGlobalValidityAudit:
    relaxation = _sample_relaxation()
    lower_cut = solve_parametric_obbt_cut(
        relaxation,
        variable_name="z",
        sense="lower",
        y_fixed=(1, 0),
    )
    upper_cut = solve_parametric_obbt_cut(
        relaxation,
        variable_name="z",
        sense="upper",
        y_fixed=(1, 0),
    )
    points = _feasible_points()
    y_vectors = _binary_y_vectors(relaxation.y_dim)
    lower_matches = _cut_matches_obbt_values(
        lower_cut,
        y_vectors,
        sense="lower",
    )
    upper_matches = _cut_matches_obbt_values(
        upper_cut,
        y_vectors,
        sense="upper",
    )
    fixed_lower_violation = _find_fixed_incumbent_constant_violation(
        sense="lower",
        fixed_y=(0, 0),
        fixed_bound=_linear_lower((0, 0)),
        points=points,
    )
    fixed_upper_violation = _find_fixed_incumbent_constant_violation(
        sense="upper",
        fixed_y=(0, 1),
        fixed_bound=_linear_upper((0, 1)),
        points=points,
    )
    lower_valid = validate_parametric_cut_on_points(lower_cut, points)
    upper_valid = validate_parametric_cut_on_points(upper_cut, points)
    fixed_lower_rejected = fixed_lower_violation.y != fixed_lower_violation.fixed_y
    fixed_upper_rejected = fixed_upper_violation.y != fixed_upper_violation.fixed_y
    status = (
        "PASS"
        if (
            lower_valid
            and upper_valid
            and lower_matches
            and upper_matches
            and fixed_lower_rejected
            and fixed_upper_rejected
        )
        else "FAIL"
    )
    return ParametricOBBTGlobalValidityAudit(
        status=status,
        parametric_lower_valid_all_y=lower_valid,
        parametric_upper_valid_all_y=upper_valid,
        parametric_lower_matches_obbt_all_y=lower_matches,
        parametric_upper_matches_obbt_all_y=upper_matches,
        fixed_incumbent_lower_constant_rejected_global=fixed_lower_rejected,
        fixed_incumbent_upper_constant_rejected_global=fixed_upper_rejected,
        fixed_lower_violation=fixed_lower_violation,
        fixed_upper_violation=fixed_upper_violation,
        binary_y_count=len(y_vectors),
        feasible_point_count=len(points),
    )


def render_parametric_obbt_global_validity_section(
    audit: ParametricOBBTGlobalValidityAudit,
) -> str:
    return "\n".join(
        (
            "## Global pOBBT Validity Gate",
            "",
            f"- global_validity_status: `{audit.status}`",
            f"- binary_y_vectors_checked: `{audit.binary_y_count}`",
            f"- feasible_points_checked: `{audit.feasible_point_count}`",
            f"- parametric_lower_valid_all_y: `{audit.parametric_lower_valid_all_y}`",
            f"- parametric_upper_valid_all_y: `{audit.parametric_upper_valid_all_y}`",
            f"- parametric_lower_matches_obbt_all_y: `{audit.parametric_lower_matches_obbt_all_y}`",
            f"- parametric_upper_matches_obbt_all_y: `{audit.parametric_upper_matches_obbt_all_y}`",
            f"- fixed_incumbent_lower_constant_rejected_global: `{audit.fixed_incumbent_lower_constant_rejected_global}`",
            f"- fixed_lower_counterexample: `fixed_y={audit.fixed_lower_violation.fixed_y}, "
            f"fixed_bound={audit.fixed_lower_violation.fixed_bound:.10f}, "
            f"violating_y={audit.fixed_lower_violation.y}, x={audit.fixed_lower_violation.x}`",
            f"- fixed_incumbent_upper_constant_rejected_global: `{audit.fixed_incumbent_upper_constant_rejected_global}`",
            f"- fixed_upper_counterexample: `fixed_y={audit.fixed_upper_violation.fixed_y}, "
            f"fixed_bound={audit.fixed_upper_violation.fixed_bound:.10f}, "
            f"violating_y={audit.fixed_upper_violation.y}, x={audit.fixed_upper_violation.x}`",
            "",
            "This gate separates globally valid affine pOBBT cuts from fixed-incumbent",
            "OBBT constants. The counterexamples show that constants computed at one",
            "`y^k` can cut feasible points at another `y`, while the affine cuts remain",
            "valid on every enumerated binary `y`.",
            "",
        )
    )


def _sample_relaxation() -> LinearParametricRelaxation:
    return LinearParametricRelaxation(
        a_matrix=((1.0,), (-1.0,)),
        b_vector=(1.0, -5.0),
        b_matrix=((2.0, -1.0), (1.0, -1.0)),
        variable_names=("z",),
        y_names=("build_a", "build_b"),
    )


def _feasible_points() -> tuple[tuple[tuple[int, int], tuple[float]], ...]:
    points: list[tuple[tuple[int, int], tuple[float]]] = []
    for y in _binary_y_vectors(2):
        lower = _linear_lower(y)
        upper = _linear_upper(y)
        points.extend(
            (
                (y, (lower,)),
                (y, ((lower + upper) / 2.0,)),
                (y, (upper,)),
            )
        )
    return tuple(points)


def _find_fixed_incumbent_constant_violation(
    *,
    sense: Literal["lower", "upper"],
    fixed_y: tuple[int, ...],
    fixed_bound: float,
    points: Sequence[tuple[tuple[int, ...], tuple[float, ...]]],
) -> FixedIncumbentBoundViolation:
    strongest: FixedIncumbentBoundViolation | None = None
    strongest_gap = 0.0
    for y, x in points:
        value = x[0]
        gap = fixed_bound - value if sense == "lower" else value - fixed_bound
        if y != fixed_y and gap > strongest_gap + TOLERANCE:
            strongest_gap = gap
            strongest = FixedIncumbentBoundViolation(
                sense=sense,
                fixed_y=fixed_y,
                fixed_bound=float(fixed_bound),
                y=y,
                x=x,
            )
    if strongest is not None:
        return strongest
    raise ValueError(f"no fixed-incumbent {sense} violation found")


def _cut_matches_obbt_values(
    cut: ParametricOBBTCut,
    y_vectors: Sequence[tuple[int, ...]],
    *,
    sense: Literal["lower", "upper"],
) -> bool:
    for y in y_vectors:
        target = _linear_lower(y) if sense == "lower" else _linear_upper(y)
        if abs(cut.bound_value(y) - target) > TOLERANCE:
            return False
    return True


def _linear_lower(y: Sequence[int]) -> float:
    return float(1.0 - 2.0 * y[0] + y[1])


def _linear_upper(y: Sequence[int]) -> float:
    return float(5.0 + y[0] - y[1])


def _binary_y_vectors(width: int) -> tuple[tuple[int, ...], ...]:
    if width <= 0:
        return ((),)
    return tuple(
        (bit,) + rest
        for bit in (0, 1)
        for rest in _binary_y_vectors(width - 1)
    )
