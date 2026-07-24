from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Any, Literal, Sequence

import clarabel
import cvxpy as cp
import numpy as np
from scipy import sparse


CLARABEL_SOLVED_STATUSES = frozenset({"Solved", "AlmostSolved"})
LEXICOGRAPHIC_LINF_RELATIVE_TOLERANCE = 1e-2
LEXICOGRAPHIC_LINF_ABSOLUTE_TOLERANCE = 1e-6
REFERENCE_FACE_RELATIVE_TOLERANCE = 1e-6
SOURCE_DUAL_CONSISTENCY_RELATIVE_TOLERANCE = 1e-6
ConicReferenceSelectionOrder = Literal[
    "linf_then_reference",
    "reference_then_linf",
    "reference_weighted",
    "reference_dual_feasible",
]


@dataclass(frozen=True)
class MatpowerConicReferenceSelection:
    status: str
    reference_id: str
    baseline_anchor_value: float
    baseline_reference_value: float
    source_dual_objective: float
    selection_order: str = "not_applicable"
    coefficients: tuple[float, ...] | None = None
    constant: float | None = None
    solver_status: str = "NOT_SOLVED"
    solver_raw_status: str = "NOT_SOLVED"
    selector_objective_gap: float | None = None
    selector_primal_residual: float | None = None
    selector_dual_residual: float | None = None
    min_linf_solver_status: str = "NOT_SOLVED"
    min_linf_value: float | None = None
    min_linf_cap: float | None = None
    reference_first_solver_status: str = "NOT_SOLVED"
    reference_first_support: float | None = None
    reference_first_primal_objective: float | None = None
    reference_first_dual_objective: float | None = None
    reference_first_objective_gap: float | None = None
    reference_first_support_upper_bound: float | None = None
    reference_first_support_solver_gap: float | None = None
    reference_first_primal_residual: float | None = None
    reference_first_dual_residual: float | None = None
    reference_support_floor: float | None = None
    reference_support_tolerance: float | None = None
    reference_optimality_shortfall: float | None = None
    secondary_objective_fallback: bool = False
    secondary_objective_fallback_reason: str | None = None
    fallback_recovery_attempted: bool = False
    fallback_recovery_succeeded: bool = False
    fallback_recovery_order: str | None = None
    fallback_recovery_trigger_reason: str | None = None
    fallback_recovery_failure_reason: str | None = None
    selected_linf_value: float | None = None
    raw_anchor_support: float | None = None
    certified_anchor_support: float | None = None
    raw_reference_support: float | None = None
    certified_reference_support: float | None = None
    source_canonical_support: float | None = None
    reference_improvement: float | None = None
    stationarity_residual: float | None = None
    stationarity_absolute_residual: float | None = None
    cone_residual: float | None = None
    cone_absolute_residual: float | None = None
    anchor_support_shortfall: float | None = None
    face_support_shortfall: float | None = None
    original_dual_gap: float | None = None
    certification_margin: float | None = None
    selector_row_count: int = 0
    selector_column_count: int = 0
    wall_seconds: float = 0.0
    failure_reason: str | None = None

    @property
    def success(self) -> bool:
        return (
            self.status == "PASS"
            and self.coefficients is not None
            and self.constant is not None
        )


@dataclass(frozen=True)
class _CanonicalSelectorData:
    matrix: Any
    objective_coefficients: np.ndarray
    objective_constant: float
    rhs_constant: np.ndarray
    rhs_parameter_coefficients: np.ndarray
    objective_parameter_coefficients: np.ndarray
    cone_dims: Any
    block_sizes: tuple[int, ...]

    @property
    def row_count(self) -> int:
        return int(self.matrix.shape[0])

    @property
    def column_count(self) -> int:
        return int(self.matrix.shape[1])


@dataclass(frozen=True)
class _DualSelectorProgram:
    matrix: Any
    rhs: np.ndarray
    cones: tuple[Any, ...]
    phase_one_objective: np.ndarray
    dual_scales: np.ndarray
    stationarity_scales: np.ndarray
    objective_scale: float
    coefficient_scale: float


class _SelectorPhaseFailure(RuntimeError):
    def __init__(self, reason, solver_status, min_linf_value):
        super().__init__(reason)
        self.reason = str(reason)
        self.solver_status = str(solver_status)
        self.min_linf_value = min_linf_value


def select_conic_kkt_reference_cut(
    problem: cp.Problem,
    selector_parameter: cp.Parameter,
    *,
    y_anchor: Sequence[float],
    y_reference: Sequence[float],
    block_sizes: Sequence[int],
    baseline_coefficients: Sequence[float],
    baseline_constant: float,
    primal_objective: float,
    source_dual_objective: float,
    reference_id: str,
    objective_tolerance: float = 1e-5,
    feasibility_tolerance: float = 1e-7,
    reference_linf_weight: float = 1e-6,
    selection_order: ConicReferenceSelectionOrder = "linf_then_reference",
    time_limit_seconds: float | None = None,
) -> MatpowerConicReferenceSelection:
    """Select a transferable dual from the parameterized SOCP dual.

    The returned affine row is obtained only from a dual feasible point of the
    same parameterized SOCP.  The first solve minimizes the block-gauge-fixed
    coefficient Linf norm.  ``linf_then_reference`` then fixes that norm within
    a numerical lexicographic tolerance before maximizing reference support.
    ``reference_then_linf`` computes an epsilon-reference-maximal row on the
    full anchor-optimal dual face, then minimizes Linf on that reference face.
    ``reference_weighted`` follows the native KKT selector used by the sibling
    reliability implementation: it retains the minimum-Linf representative,
    then optimizes reference support with a small Linf tie-breaker over the
    unrestricted source-optimal face.  If that secondary solve is unavailable,
    the certified minimum-Linf representative is returned and explicitly
    labelled as a secondary-objective fallback.
    ``reference_dual_feasible`` retains that baseline but releases the source
    support lower face for the added transfer row.  It first maximizes
    reference support without a Linf epigraph, then minimizes Linf on the
    certified reference-optimal face.  Stationarity, dual-cone feasibility,
    and the source weak-duality upper cap remain enforced, so the resulting
    affine row is globally valid while it can sacrifice source tightness to
    maximize support at the reference point.
    The caller must retain the baseline row alongside the selected row.
    """
    start = time.perf_counter()
    sizes = tuple(int(size) for size in block_sizes)
    anchor = _product_simplex_point(y_anchor, sizes, "anchor")
    reference = _product_simplex_point(
        y_reference,
        sizes,
        "reference",
    )
    baseline = tuple(float(value) for value in baseline_coefficients)
    if len(baseline) != len(anchor):
        raise ValueError("baseline cut width must match the selector")
    if not isinstance(reference_id, str) or not reference_id.strip():
        raise ValueError("reference id must be a nonempty string")
    primal = _finite_required(primal_objective, "primal objective")
    source_dual = _finite_required(
        source_dual_objective,
        "source dual objective",
    )
    baseline_constant_value = _finite_required(
        baseline_constant,
        "baseline constant",
    )
    objective_tol = _positive_tolerance(
        objective_tolerance,
        "objective tolerance",
    )
    feasibility_tol = _positive_tolerance(
        feasibility_tolerance,
        "feasibility tolerance",
    )
    linf_weight = _nonnegative_finite(
        reference_linf_weight,
        "reference Linf weight",
    )
    order = _normalise_selection_order(selection_order)
    wall_limit = _positive_optional_time_limit(time_limit_seconds)
    deadline = None if wall_limit is None else start + wall_limit
    baseline_anchor = _affine_value(
        baseline,
        baseline_constant_value,
        anchor,
    )
    baseline_reference = _affine_value(
        baseline,
        baseline_constant_value,
        reference,
    )

    try:
        canonical = _canonical_selector_data(
            problem,
            selector_parameter,
            anchor,
            reference,
            block_sizes=sizes,
            feasibility_tolerance=feasibility_tol,
        )
        source_solution = _solve_source_canonical_dual(
            canonical,
            anchor,
            deadline=deadline,
            feasibility_tolerance=feasibility_tol,
        )
    except (ValueError, TypeError, RuntimeError) as exc:
        return _failure(
            reference_id=reference_id,
            baseline_anchor=baseline_anchor,
            baseline_reference=baseline_reference,
            source_dual=source_dual,
            start=start,
            reason=str(exc),
        )

    source_status = str(source_solution.status)
    source_z = np.asarray(source_solution.z, dtype=float).ravel()
    if not _clarabel_solution_is_certified(
        source_solution,
        source_z,
        expected_size=canonical.row_count,
        feasibility_tolerance=feasibility_tol,
    ):
        return _failure(
            reference_id=reference_id,
            baseline_anchor=baseline_anchor,
            baseline_reference=baseline_reference,
            source_dual=source_dual,
            start=start,
            reason="canonical_source_dual_not_solved",
            solver_status=_public_solver_status(source_status),
            row_count=canonical.row_count,
            column_count=canonical.column_count,
        )
    source_canonical_support = _canonical_support(
        canonical,
        anchor,
        source_z,
    )
    source_scale = max(1.0, abs(primal), abs(source_dual))
    source_match_tolerance = max(
        1e-4,
        20.0 * objective_tol,
        SOURCE_DUAL_CONSISTENCY_RELATIVE_TOLERANCE * source_scale,
    )
    if abs(source_canonical_support - source_dual) > source_match_tolerance:
        return _failure(
            reference_id=reference_id,
            baseline_anchor=baseline_anchor,
            baseline_reference=baseline_reference,
            source_dual=source_dual,
            start=start,
            reason="canonical_source_dual_mismatch",
            solver_status=_public_solver_status(source_status),
            source_canonical_support=source_canonical_support,
            row_count=canonical.row_count,
            column_count=canonical.column_count,
        )

    source_face_support = min(
        primal,
        source_dual,
        source_canonical_support,
    )
    try:
        selector = _build_dual_selector_program(
            canonical,
            anchor,
            source_z,
            support_lower=source_face_support - objective_tol,
            support_upper=primal + objective_tol,
        )
    except (ValueError, RuntimeError) as exc:
        return _failure(
            reference_id=reference_id,
            baseline_anchor=baseline_anchor,
            baseline_reference=baseline_reference,
            source_dual=source_dual,
            start=start,
            reason=str(exc),
            solver_status=_public_solver_status(source_status),
            source_canonical_support=source_canonical_support,
            row_count=canonical.row_count,
            column_count=canonical.column_count,
        )

    reference_first_status = "NOT_SOLVED"
    reference_first_support = None
    reference_first_primal_objective = None
    reference_first_dual_objective = None
    reference_first_objective_gap = None
    reference_first_support_upper_bound = None
    reference_first_support_solver_gap = None
    reference_first_primal_residual = None
    reference_first_dual_residual = None
    reference_support_floor = None
    reference_support_tolerance = None
    secondary_objective_fallback = False
    secondary_objective_fallback_reason = None
    min_linf_cap = None
    try:
        if order == "linf_then_reference":
            min_linf_solution = _solve_conic_lp(
                selector,
                selector.phase_one_objective,
                deadline=deadline,
                feasibility_tolerance=feasibility_tol,
            )
            min_linf_status_raw = str(min_linf_solution.status)
            min_linf_vector = np.asarray(
                min_linf_solution.x,
                dtype=float,
            ).ravel()
            min_linf_certified = _clarabel_solution_is_certified(
                min_linf_solution,
                min_linf_vector,
                expected_size=canonical.row_count + 1,
                feasibility_tolerance=feasibility_tol,
            )
            min_linf_value = (
                _finite_scalar(
                    selector.coefficient_scale * min_linf_vector[-1]
                )
                if min_linf_vector.size == canonical.row_count + 1
                else None
            )
            if min_linf_value is None or not min_linf_certified:
                raise _SelectorPhaseFailure(
                    "min_linf_not_solved",
                    min_linf_status_raw,
                    min_linf_value,
                )
            min_linf_cap = _lexicographic_linf_cap(min_linf_value)
            reference_selector = _with_linf_cap(selector, min_linf_cap)
            reference_objective = _reference_objective(
                canonical,
                reference_selector,
                reference,
                min_linf_value=min_linf_value,
                reference_linf_weight=linf_weight,
            )
            final_solution = _solve_conic_lp(
                reference_selector,
                reference_objective,
                deadline=deadline,
                feasibility_tolerance=feasibility_tol,
            )
        elif order == "reference_then_linf":
            scaling_solution = _solve_conic_lp(
                selector,
                selector.phase_one_objective,
                deadline=deadline,
                feasibility_tolerance=feasibility_tol,
            )
            scaling_status_raw = str(scaling_solution.status)
            scaling_vector = np.asarray(
                scaling_solution.x,
                dtype=float,
            ).ravel()
            scaling_certified = _clarabel_solution_is_certified(
                scaling_solution,
                scaling_vector,
                expected_size=canonical.row_count + 1,
                feasibility_tolerance=feasibility_tol,
            )
            if not scaling_certified:
                raise _SelectorPhaseFailure(
                    "scaling_min_linf_not_solved",
                    scaling_status_raw,
                    None,
                )
            scaling_z = selector.dual_scales * scaling_vector[:-1]
            selector = _build_dual_selector_program(
                canonical,
                anchor,
                scaling_z,
                support_lower=source_face_support - objective_tol,
                support_upper=primal + objective_tol,
            )
            reference_face_selector = _build_dual_selector_program(
                canonical,
                anchor,
                scaling_z,
                support_lower=source_face_support - objective_tol,
                support_upper=primal + objective_tol,
                include_linf_epigraph=False,
            )
            reference_objective = _reference_objective(
                canonical,
                reference_face_selector,
                reference,
                min_linf_value=1.0,
                reference_linf_weight=0.0,
            )
            primary_solution = _solve_conic_lp(
                reference_face_selector,
                reference_objective,
                deadline=deadline,
                feasibility_tolerance=feasibility_tol,
            )
            primary_status_raw = str(primary_solution.status)
            primary_vector = np.asarray(
                primary_solution.x,
                dtype=float,
            ).ravel()
            primary_certified = _clarabel_solution_is_certified(
                primary_solution,
                primary_vector,
                expected_size=canonical.row_count,
                feasibility_tolerance=feasibility_tol,
            )
            if not primary_certified:
                raise _SelectorPhaseFailure(
                    "reference_first_not_solved",
                    primary_status_raw,
                    None,
                )
            reference_first_status = _certified_public_status(
                primary_status_raw,
                True,
            )
            reference_first_support = _dual_support_at_point(
                canonical,
                reference_face_selector,
                primary_vector,
                reference,
            )
            primary_z = (
                reference_face_selector.dual_scales * primary_vector
            )
            reference_first_primal_objective = _finite_scalar(
                getattr(primary_solution, "obj_val", None)
            )
            reference_first_dual_objective = _finite_scalar(
                getattr(primary_solution, "obj_val_dual", None)
            )
            reference_first_objective_gap = _clarabel_objective_gap(
                primary_solution
            )
            (
                reference_first_support_upper_bound,
                reference_first_support_solver_gap,
            ) = _reference_support_upper_bound(
                canonical,
                reference_face_selector,
                primary_solution,
                reference,
                reference_first_support,
            )
            reference_first_primal_residual = _finite_scalar(
                getattr(primary_solution, "r_prim", None)
            )
            reference_first_dual_residual = _finite_scalar(
                getattr(primary_solution, "r_dual", None)
            )
            reference_support_tolerance = max(
                objective_tol,
                REFERENCE_FACE_RELATIVE_TOLERANCE
                * max(1.0, abs(reference_first_support)),
            )
            reference_support_floor = (
                reference_first_support - reference_support_tolerance
            )
            selector = _build_dual_selector_program(
                canonical,
                anchor,
                primary_z,
                support_lower=source_face_support - objective_tol,
                support_upper=primal + objective_tol,
            )
            full_reference_objective = _reference_objective(
                canonical,
                selector,
                reference,
                min_linf_value=1.0,
                reference_linf_weight=0.0,
            )
            primary_selector_vector = primary_z / selector.dual_scales
            primary_objective_value = float(
                np.asarray(full_reference_objective[:-1], dtype=float)
                @ primary_selector_vector
            )
            reference_selector = _with_objective_cap(
                selector,
                full_reference_objective,
                primary_objective_value
                + reference_support_tolerance / selector.objective_scale,
            )
            final_solution = _solve_conic_lp(
                reference_selector,
                reference_selector.phase_one_objective,
                deadline=deadline,
                feasibility_tolerance=feasibility_tol,
            )
            min_linf_status_raw = str(final_solution.status)
            min_linf_vector = np.asarray(
                final_solution.x,
                dtype=float,
            ).ravel()
            min_linf_value = (
                _finite_scalar(
                    selector.coefficient_scale * min_linf_vector[-1]
                )
                if min_linf_vector.size == canonical.row_count + 1
                else None
            )
        elif order == "reference_dual_feasible":
            reference_face_selector = _build_dual_selector_program(
                canonical,
                anchor,
                source_z,
                support_lower=None,
                support_upper=primal + objective_tol,
                include_linf_epigraph=False,
            )
            reference_objective = _reference_objective(
                canonical,
                reference_face_selector,
                reference,
                min_linf_value=1.0,
                reference_linf_weight=0.0,
            )
            primary_solution = _solve_conic_lp(
                reference_face_selector,
                reference_objective,
                deadline=deadline,
                feasibility_tolerance=feasibility_tol,
            )
            primary_status_raw = str(primary_solution.status)
            primary_vector = np.asarray(
                primary_solution.x,
                dtype=float,
            ).ravel()
            primary_certified = _clarabel_solution_is_certified(
                primary_solution,
                primary_vector,
                expected_size=canonical.row_count,
                feasibility_tolerance=feasibility_tol,
            )
            reference_first_status = _certified_public_status(
                primary_status_raw,
                primary_certified,
            )
            reference_first_primal_objective = _finite_scalar(
                getattr(primary_solution, "obj_val", None)
            )
            reference_first_dual_objective = _finite_scalar(
                getattr(primary_solution, "obj_val_dual", None)
            )
            reference_first_objective_gap = _clarabel_objective_gap(
                primary_solution
            )
            if primary_certified:
                primary_support_for_bound = _dual_support_at_point(
                    canonical,
                    reference_face_selector,
                    primary_vector,
                    reference,
                )
                (
                    reference_first_support_upper_bound,
                    reference_first_support_solver_gap,
                ) = _reference_support_upper_bound(
                    canonical,
                    reference_face_selector,
                    primary_solution,
                    reference,
                    primary_support_for_bound,
                )
            reference_first_primal_residual = _finite_scalar(
                getattr(primary_solution, "r_prim", None)
            )
            reference_first_dual_residual = _finite_scalar(
                getattr(primary_solution, "r_dual", None)
            )
            if not primary_certified:
                raise _SelectorPhaseFailure(
                    "reference_first_not_solved",
                    primary_status_raw,
                    None,
                )
            reference_first_support = _dual_support_at_point(
                canonical,
                reference_face_selector,
                primary_vector,
                reference,
            )
            primary_z = (
                reference_face_selector.dual_scales * primary_vector
            )
            reference_support_tolerance = max(
                objective_tol,
                REFERENCE_FACE_RELATIVE_TOLERANCE
                * max(1.0, abs(reference_first_support)),
            )
            reference_support_floor = (
                reference_first_support - reference_support_tolerance
            )
            selector = _build_dual_selector_program(
                canonical,
                anchor,
                primary_z,
                support_lower=None,
                support_upper=primal + objective_tol,
            )
            full_reference_objective = _reference_objective(
                canonical,
                selector,
                reference,
                min_linf_value=1.0,
                reference_linf_weight=0.0,
            )
            primary_selector_vector = primary_z / selector.dual_scales
            primary_objective_value = float(
                np.asarray(full_reference_objective[:-1], dtype=float)
                @ primary_selector_vector
            )
            reference_selector = _with_objective_cap(
                selector,
                full_reference_objective,
                primary_objective_value
                + reference_support_tolerance / selector.objective_scale,
            )
            final_solution = _solve_conic_lp(
                reference_selector,
                reference_selector.phase_one_objective,
                deadline=deadline,
                feasibility_tolerance=feasibility_tol,
            )
            min_linf_status_raw = str(final_solution.status)
            min_linf_vector = np.asarray(
                final_solution.x,
                dtype=float,
            ).ravel()
            min_linf_value = (
                _finite_scalar(
                    selector.coefficient_scale * min_linf_vector[-1]
                )
                if min_linf_vector.size == canonical.row_count + 1
                else None
            )
        else:
            stable_selector = selector
            scaling_solution = _solve_conic_lp(
                stable_selector,
                stable_selector.phase_one_objective,
                deadline=deadline,
                feasibility_tolerance=feasibility_tol,
            )
            scaling_status_raw = str(scaling_solution.status)
            scaling_vector = np.asarray(
                scaling_solution.x,
                dtype=float,
            ).ravel()
            scaling_certified = _clarabel_solution_is_certified(
                scaling_solution,
                scaling_vector,
                expected_size=canonical.row_count + 1,
                feasibility_tolerance=feasibility_tol,
            )
            min_linf_value = (
                _finite_scalar(
                    stable_selector.coefficient_scale * scaling_vector[-1]
                )
                if scaling_vector.size == canonical.row_count + 1
                else None
            )
            if min_linf_value is None or not scaling_certified:
                raise _SelectorPhaseFailure(
                    "scaling_min_linf_not_solved",
                    scaling_status_raw,
                    min_linf_value,
                )
            scaling_z = (
                stable_selector.dual_scales * scaling_vector[:-1]
            )
            weighted_selector = _build_dual_selector_program(
                canonical,
                anchor,
                scaling_z,
                support_lower=source_face_support - objective_tol,
                support_upper=primal + objective_tol,
            )
            weighted_objective = _reference_objective(
                canonical,
                weighted_selector,
                reference,
                min_linf_value=min_linf_value,
                reference_linf_weight=linf_weight,
            )
            weighted_solution = _solve_conic_lp(
                weighted_selector,
                weighted_objective,
                deadline=deadline,
                feasibility_tolerance=feasibility_tol,
            )
            weighted_status_raw = str(weighted_solution.status)
            weighted_vector = np.asarray(
                weighted_solution.x,
                dtype=float,
            ).ravel()
            weighted_certified = _clarabel_solution_is_certified(
                weighted_solution,
                weighted_vector,
                expected_size=canonical.row_count + 1,
                feasibility_tolerance=feasibility_tol,
            )
            min_linf_status_raw = scaling_status_raw
            if weighted_certified:
                selector = weighted_selector
                final_solution = weighted_solution
                reference_first_status = _certified_public_status(
                    weighted_status_raw,
                    True,
                )
                reference_first_support = _dual_support_at_point(
                    canonical,
                    weighted_selector,
                    weighted_vector,
                    reference,
                )
                reference_first_primal_objective = _finite_scalar(
                    getattr(weighted_solution, "obj_val", None)
                )
                reference_first_dual_objective = _finite_scalar(
                    getattr(weighted_solution, "obj_val_dual", None)
                )
                reference_first_objective_gap = _clarabel_objective_gap(
                    weighted_solution
                )
                reference_first_primal_residual = _finite_scalar(
                    getattr(weighted_solution, "r_prim", None)
                )
                reference_first_dual_residual = _finite_scalar(
                    getattr(weighted_solution, "r_dual", None)
                )
            else:
                selector = stable_selector
                final_solution = scaling_solution
                secondary_objective_fallback = True
                secondary_objective_fallback_reason = (
                    f"{order}_{weighted_status_raw}"
                )
    except _SelectorPhaseFailure as exc:
        return _failure(
            reference_id=reference_id,
            baseline_anchor=baseline_anchor,
            baseline_reference=baseline_reference,
            source_dual=source_dual,
            start=start,
            reason=exc.reason,
            solver_status=_public_solver_status(exc.solver_status),
            min_linf_status=_public_solver_status(exc.solver_status),
            min_linf_value=exc.min_linf_value,
            source_canonical_support=source_canonical_support,
            row_count=canonical.row_count,
            column_count=canonical.column_count,
            selection_order=order,
            reference_first_status=reference_first_status,
            reference_first_support=reference_first_support,
            reference_first_primal_objective=(
                reference_first_primal_objective
            ),
            reference_first_dual_objective=reference_first_dual_objective,
            reference_first_objective_gap=reference_first_objective_gap,
            reference_first_support_upper_bound=(
                reference_first_support_upper_bound
            ),
            reference_first_support_solver_gap=(
                reference_first_support_solver_gap
            ),
            reference_first_primal_residual=(
                reference_first_primal_residual
            ),
            reference_first_dual_residual=reference_first_dual_residual,
            reference_support_floor=reference_support_floor,
            reference_support_tolerance=reference_support_tolerance,
        )
    except RuntimeError as exc:
        return _failure(
            reference_id=reference_id,
            baseline_anchor=baseline_anchor,
            baseline_reference=baseline_reference,
            source_dual=source_dual,
            start=start,
            reason=str(exc),
            solver_status="NOT_SOLVED",
            min_linf_status="NOT_SOLVED",
            min_linf_value=None,
            source_canonical_support=source_canonical_support,
            row_count=canonical.row_count,
            column_count=canonical.column_count,
            selection_order=order,
            reference_first_status=reference_first_status,
            reference_first_support=reference_first_support,
            reference_first_primal_objective=(
                reference_first_primal_objective
            ),
            reference_first_dual_objective=reference_first_dual_objective,
            reference_first_objective_gap=reference_first_objective_gap,
            reference_first_support_upper_bound=(
                reference_first_support_upper_bound
            ),
            reference_first_support_solver_gap=(
                reference_first_support_solver_gap
            ),
            reference_first_primal_residual=(
                reference_first_primal_residual
            ),
            reference_first_dual_residual=reference_first_dual_residual,
            reference_support_floor=reference_support_floor,
            reference_support_tolerance=reference_support_tolerance,
        )

    selector_status_raw = str(final_solution.status)
    selected_vector = np.asarray(final_solution.x, dtype=float).ravel()
    selector_certified = _clarabel_solution_is_certified(
        final_solution,
        selected_vector,
        expected_size=canonical.row_count + 1,
        feasibility_tolerance=feasibility_tol,
    )
    selector_status = _certified_public_status(
        selector_status_raw,
        selector_certified,
    )
    min_linf_status = _certified_public_status(
        min_linf_status_raw,
        (
            selector_certified
            if order in {"reference_then_linf", "reference_dual_feasible"}
            else True
        ),
    )
    if not selector_certified:
        return _failure(
            reference_id=reference_id,
            baseline_anchor=baseline_anchor,
            baseline_reference=baseline_reference,
            source_dual=source_dual,
            start=start,
            reason="reference_selector_not_solved",
            solver_status=selector_status,
            min_linf_status=min_linf_status,
            min_linf_value=min_linf_value,
            source_canonical_support=source_canonical_support,
            row_count=canonical.row_count,
            column_count=canonical.column_count,
            selection_order=order,
            reference_first_status=reference_first_status,
            reference_first_support=reference_first_support,
            reference_first_primal_objective=(
                reference_first_primal_objective
            ),
            reference_first_dual_objective=reference_first_dual_objective,
            reference_first_objective_gap=reference_first_objective_gap,
            reference_first_support_upper_bound=(
                reference_first_support_upper_bound
            ),
            reference_first_support_solver_gap=(
                reference_first_support_solver_gap
            ),
            reference_first_primal_residual=(
                reference_first_primal_residual
            ),
            reference_first_dual_residual=reference_first_dual_residual,
            reference_support_floor=reference_support_floor,
            reference_support_tolerance=reference_support_tolerance,
        )

    z_value = selector.dual_scales * selected_vector[:-1]
    raw_coefficients = (
        canonical.objective_parameter_coefficients
        - canonical.rhs_parameter_coefficients.T @ z_value
    )
    raw_constant = float(
        canonical.objective_constant - canonical.rhs_constant @ z_value
    )
    coefficients, constant = _centered_affine_values(
        raw_coefficients,
        raw_constant,
        anchor,
        canonical.block_sizes,
    )
    raw_anchor_support = _affine_value(coefficients, constant, anchor)
    raw_reference_support = _affine_value(
        coefficients,
        constant,
        reference,
    )
    stationarity_vector = (
        canonical.matrix.T @ z_value + canonical.objective_coefficients
    )
    stationarity_absolute = _max_abs(stationarity_vector)
    stationarity_relative = _max_abs(
        stationarity_vector / selector.stationarity_scales
    )
    cone_relative, cone_absolute = _dual_cone_residuals(
        z_value,
        selector.dual_scales,
        canonical.cone_dims,
    )
    anchor_shortfall = max(0.0, baseline_anchor - raw_anchor_support)
    requires_source_face = order != "reference_dual_feasible"
    face_shortfall = (
        max(
            0.0,
            source_face_support - objective_tol - raw_anchor_support,
        )
        if requires_source_face else 0.0
    )
    original_dual_gap = abs(primal - raw_anchor_support)
    certificate_scale = max(
        1.0,
        abs(primal),
        abs(raw_anchor_support),
    )
    support_safety = (
        original_dual_gap
        if requires_source_face
        else max(0.0, raw_anchor_support - primal)
    )
    certification_margin = (
        support_safety
        + 1e-8 * certificate_scale
        + 1e-8
        + 10.0
        * certificate_scale
        * max(stationarity_relative, cone_relative)
    )
    certified_constant = float(constant - certification_margin)
    certified_anchor = _affine_value(
        coefficients,
        certified_constant,
        anchor,
    )
    certified_reference = _affine_value(
        coefficients,
        certified_constant,
        reference,
    )
    improvement = certified_reference - baseline_reference
    selected_linf = max((abs(value) for value in coefficients), default=0.0)
    selector_objective_gap = _clarabel_objective_gap(final_solution)
    selector_primal_residual = _finite_scalar(
        getattr(final_solution, "r_prim", None)
    )
    selector_dual_residual = _finite_scalar(
        getattr(final_solution, "r_dual", None)
    )
    audit_limit = max(1e-7, 10.0 * feasibility_tol)
    source_tolerance = max(
        1e-5,
        10.0 * objective_tol,
        1e-8 * source_scale,
    )
    reference_optimality_shortfall = (
        max(0.0, reference_support_floor - raw_reference_support)
        if reference_support_floor is not None else 0.0
    )
    failure_reason = None
    finite_values = (
        raw_anchor_support,
        raw_reference_support,
        certified_anchor,
        certified_reference,
        selected_linf,
        stationarity_relative,
        stationarity_absolute,
        cone_relative,
        cone_absolute,
        certification_margin,
    )
    if not all(math.isfinite(value) for value in finite_values):
        failure_reason = "nonfinite_selected_certificate"
    elif stationarity_relative > audit_limit:
        failure_reason = "stationarity_residual"
    elif cone_relative > audit_limit:
        failure_reason = "dual_cone_residual"
    elif (
        min_linf_cap is not None
        and selected_linf
        > min_linf_cap + _linf_cap_audit_tolerance(min_linf_cap)
    ):
        failure_reason = "lexicographic_linf_cap_violation"
    elif reference_optimality_shortfall > max(
        source_tolerance,
        certification_margin,
    ):
        failure_reason = "reference_face_support_shortfall"
    elif (
        requires_source_face
        and face_shortfall > max(source_tolerance, certification_margin)
    ):
        failure_reason = "anchor_face_support_shortfall"
    elif raw_anchor_support > primal + source_tolerance:
        failure_reason = "anchor_support_exceeds_primal"

    return MatpowerConicReferenceSelection(
        status="PASS" if failure_reason is None else "PARTIAL",
        reference_id=reference_id,
        baseline_anchor_value=baseline_anchor,
        baseline_reference_value=baseline_reference,
        source_dual_objective=source_dual,
        selection_order=order,
        coefficients=(
            tuple(float(value) for value in coefficients)
            if failure_reason is None else None
        ),
        constant=(certified_constant if failure_reason is None else None),
        solver_status=selector_status,
        solver_raw_status=selector_status_raw,
        selector_objective_gap=selector_objective_gap,
        selector_primal_residual=selector_primal_residual,
        selector_dual_residual=selector_dual_residual,
        min_linf_solver_status=min_linf_status,
        min_linf_value=min_linf_value,
        min_linf_cap=min_linf_cap,
        reference_first_solver_status=reference_first_status,
        reference_first_support=reference_first_support,
        reference_first_primal_objective=reference_first_primal_objective,
        reference_first_dual_objective=reference_first_dual_objective,
        reference_first_objective_gap=reference_first_objective_gap,
        reference_first_support_upper_bound=(
            reference_first_support_upper_bound
        ),
        reference_first_support_solver_gap=(
            reference_first_support_solver_gap
        ),
        reference_first_primal_residual=reference_first_primal_residual,
        reference_first_dual_residual=reference_first_dual_residual,
        reference_support_floor=reference_support_floor,
        reference_support_tolerance=reference_support_tolerance,
        reference_optimality_shortfall=reference_optimality_shortfall,
        secondary_objective_fallback=secondary_objective_fallback,
        secondary_objective_fallback_reason=(
            secondary_objective_fallback_reason
        ),
        selected_linf_value=selected_linf,
        raw_anchor_support=raw_anchor_support,
        certified_anchor_support=certified_anchor,
        raw_reference_support=raw_reference_support,
        certified_reference_support=certified_reference,
        source_canonical_support=source_canonical_support,
        reference_improvement=improvement,
        stationarity_residual=stationarity_relative,
        stationarity_absolute_residual=stationarity_absolute,
        cone_residual=cone_relative,
        cone_absolute_residual=cone_absolute,
        anchor_support_shortfall=anchor_shortfall,
        face_support_shortfall=face_shortfall,
        original_dual_gap=original_dual_gap,
        certification_margin=certification_margin,
        selector_row_count=canonical.row_count,
        selector_column_count=canonical.column_count,
        wall_seconds=time.perf_counter() - start,
        failure_reason=failure_reason,
    )


def _canonical_selector_data(
    problem,
    selector_parameter,
    anchor,
    reference,
    *,
    block_sizes,
    feasibility_tolerance,
):
    data, _chain, _inverse = problem.get_problem_data(cp.CLARABEL)
    param_prog = data.get("param_prob")
    if param_prog is None:
        raise ValueError("CLARABEL canonical parameter program is missing")
    parameters = tuple(param_prog.parameters)
    if len(parameters) != 1 or parameters[0].id != selector_parameter.id:
        raise ValueError("perspective selector must be the only CVXPY parameter")
    width = len(anchor)
    if int(param_prog.param_id_to_size[selector_parameter.id]) != width:
        raise ValueError("canonical selector parameter width mismatch")
    if sum(block_sizes) != width:
        raise ValueError("canonical selector block width mismatch")
    if data.get("lower_bounds") is not None or data.get("upper_bounds") is not None:
        raise ValueError("canonical variable-bound duals are unsupported")

    anchor_values = {selector_parameter.id: np.asarray(anchor, dtype=float)}
    reference_values = {
        selector_parameter.id: np.asarray(reference, dtype=float)
    }
    zero_values = {selector_parameter.id: np.zeros(width, dtype=float)}
    c_anchor, d_anchor, matrix_anchor, b_anchor = (
        param_prog.apply_parameters(anchor_values)
    )
    c_reference, d_reference, matrix_reference, b_reference = (
        param_prog.apply_parameters(reference_values)
    )
    c_zero, d_zero, matrix_zero, b_zero = param_prog.apply_parameters(
        zero_values
    )
    tolerance = max(1e-10, feasibility_tolerance)
    if _sparse_max_abs(matrix_anchor - matrix_reference) > tolerance:
        raise ValueError("selector-dependent canonical matrix is unsupported")
    if _sparse_max_abs(matrix_anchor - matrix_zero) > tolerance:
        raise ValueError("selector-dependent canonical matrix is unsupported")
    if _max_abs(c_anchor - c_reference) > tolerance:
        raise ValueError("selector-dependent canonical objective is unsupported")

    rhs_columns = np.zeros((len(b_anchor), width), dtype=float)
    objective_columns = np.zeros(width, dtype=float)
    for index in range(width):
        basis = np.zeros(width, dtype=float)
        basis[index] = 1.0
        c_delta, d_delta, matrix_delta, b_delta = (
            param_prog.apply_parameters(
                {selector_parameter.id: basis},
                zero_offset=True,
            )
        )
        if _sparse_max_abs(matrix_delta) > tolerance:
            raise ValueError("selector-dependent canonical matrix is unsupported")
        if _max_abs(c_delta) > tolerance:
            raise ValueError("selector-dependent canonical objective is unsupported")
        rhs_columns[:, index] = np.asarray(b_delta, dtype=float)
        objective_columns[index] = float(d_delta)

    reconstructed_anchor = b_zero + rhs_columns @ np.asarray(anchor)
    reconstructed_reference = b_zero + rhs_columns @ np.asarray(reference)
    if _max_abs(reconstructed_anchor - b_anchor) > 10.0 * tolerance:
        raise ValueError("canonical selector RHS is not affine at the anchor")
    if _max_abs(reconstructed_reference - b_reference) > 10.0 * tolerance:
        raise ValueError("canonical selector RHS is not affine at the reference")
    if abs(float(d_zero + objective_columns @ anchor - d_anchor)) > 10.0 * tolerance:
        raise ValueError("canonical selector objective offset is not affine")
    if (
        abs(float(d_zero + objective_columns @ reference - d_reference))
        > 10.0 * tolerance
    ):
        raise ValueError("canonical selector objective offset is not affine")

    # ParamConeProg stores A*x + b in K, while CVXPY's CLARABEL interface
    # exports -A*x + s = b.  Freeze that interface contract explicitly.
    solver_matrix = -matrix_anchor
    if _sparse_max_abs(solver_matrix - data["A"]) > 10.0 * tolerance:
        raise ValueError("CLARABEL canonical matrix convention changed")
    if _max_abs(np.asarray(b_anchor) - np.asarray(data["b"])) > 10.0 * tolerance:
        raise ValueError("CLARABEL canonical RHS convention changed")
    if _max_abs(np.asarray(c_anchor) - np.asarray(data["c"])) > 10.0 * tolerance:
        raise ValueError("CLARABEL canonical objective convention changed")

    _validate_supported_cones(data["dims"])
    return _CanonicalSelectorData(
        matrix=solver_matrix,
        objective_coefficients=np.asarray(c_anchor, dtype=float),
        objective_constant=float(d_zero),
        rhs_constant=np.asarray(b_zero, dtype=float),
        rhs_parameter_coefficients=rhs_columns,
        objective_parameter_coefficients=objective_columns,
        cone_dims=data["dims"],
        block_sizes=tuple(block_sizes),
    )


def _solve_source_canonical_dual(
    canonical,
    anchor,
    *,
    deadline,
    feasibility_tolerance,
):
    rhs = (
        canonical.rhs_constant
        + canonical.rhs_parameter_coefficients @ np.asarray(anchor)
    )
    quadratic = sparse.csc_matrix(
        (canonical.column_count, canonical.column_count)
    )
    return _run_clarabel(
        quadratic,
        canonical.objective_coefficients,
        canonical.matrix,
        rhs,
        _clarabel_cones(canonical.cone_dims),
        deadline=deadline,
        feasibility_tolerance=feasibility_tolerance,
    )


def _build_dual_selector_program(
    canonical,
    anchor,
    source_z,
    *,
    support_lower,
    support_upper,
    include_linf_epigraph=True,
):
    row_count = canonical.row_count
    column_count = canonical.column_count
    width = len(anchor)
    dual_scales = _dual_variable_scales(source_z, canonical.cone_dims)
    scaled_stationarity = canonical.matrix.T @ sparse.diags(dual_scales)
    stationarity_max = np.asarray(
        abs(scaled_stationarity).max(axis=1).toarray(),
        dtype=float,
    ).ravel()
    stationarity_scales = np.maximum.reduce((
        np.ones(column_count),
        stationarity_max,
        np.abs(canonical.objective_coefficients),
    ))
    selector_width = row_count + int(bool(include_linf_epigraph))
    stationarity_rows = (
        sparse.hstack((
            sparse.diags(1.0 / stationarity_scales) @ scaled_stationarity,
            sparse.csc_matrix((column_count, 1)),
        ), format="csc")
        if include_linf_epigraph
        else sparse.diags(1.0 / stationarity_scales) @ scaled_stationarity
    )
    stationarity_rhs = (
        -canonical.objective_coefficients / stationarity_scales
    )

    anchor_array = np.asarray(anchor, dtype=float)
    anchor_rhs = (
        canonical.rhs_constant
        + canonical.rhs_parameter_coefficients @ anchor_array
    )
    anchor_objective_constant = float(
        canonical.objective_constant
        + canonical.objective_parameter_coefficients @ anchor_array
    )
    support_scales = tuple(
        abs(float(value))
        for value in (support_lower, support_upper)
        if value is not None
    )
    objective_scale = max((1.0,) + support_scales)
    center = _selector_centering_matrix(anchor, canonical.block_sizes)
    coefficient_constant = center @ canonical.objective_parameter_coefficients
    coefficient_matrix = np.asarray(
        -center
        @ canonical.rhs_parameter_coefficients.T
        @ sparse.diags(dual_scales),
        dtype=float,
    )
    scaled_source_z = np.asarray(source_z, dtype=float) / dual_scales
    source_coefficients = (
        coefficient_constant + coefficient_matrix @ scaled_source_z
    )
    coefficient_scale = max(
        objective_scale,
        _max_abs(source_coefficients),
    )

    scalar_rows: list[np.ndarray] = []
    scalar_rhs: list[float] = []

    def add_scalar_row(values, rhs, scale=1.0):
        scalar_rows.append(np.asarray(values, dtype=float) / float(scale))
        scalar_rhs.append(float(rhs) / float(scale))

    def selector_row(dual_values, linf_value=0.0):
        values = np.asarray(dual_values, dtype=float)
        return (
            np.r_[values, float(linf_value)]
            if include_linf_epigraph else values
        )

    anchor_rhs_scaled = anchor_rhs * dual_scales
    if support_lower is not None:
        add_scalar_row(
            selector_row(anchor_rhs_scaled),
            anchor_objective_constant - float(support_lower),
            objective_scale,
        )
    if support_upper is not None:
        add_scalar_row(
            selector_row(-anchor_rhs_scaled),
            float(support_upper) - anchor_objective_constant,
            objective_scale,
        )
    if include_linf_epigraph:
        for index in range(width):
            add_scalar_row(
                selector_row(
                    coefficient_matrix[index],
                    -coefficient_scale,
                ),
                -coefficient_constant[index],
                coefficient_scale,
            )
        for index in range(width):
            add_scalar_row(
                selector_row(
                    -coefficient_matrix[index],
                    -coefficient_scale,
                ),
                coefficient_constant[index],
                coefficient_scale,
            )

    nonnegative_start = int(canonical.cone_dims.zero)
    nonnegative_stop = (
        nonnegative_start + int(canonical.cone_dims.nonneg)
    )
    for index in range(nonnegative_start, nonnegative_stop):
        values = np.zeros(selector_width)
        values[index] = -1.0
        add_scalar_row(values, 0.0)
    if include_linf_epigraph:
        t_nonnegative = np.zeros(selector_width)
        t_nonnegative[-1] = -1.0
        add_scalar_row(t_nonnegative, 0.0)

    matrix_blocks = [
        stationarity_rows,
        sparse.csc_matrix(np.vstack(scalar_rows)),
    ]
    rhs_blocks = [stationarity_rhs, np.asarray(scalar_rhs, dtype=float)]
    cones: list[Any] = [
        clarabel.ZeroConeT(column_count),
        clarabel.NonnegativeConeT(len(scalar_rows)),
    ]
    offset = nonnegative_stop
    for size in canonical.cone_dims.soc:
        size = int(size)
        cone_rows = sparse.lil_matrix((size, selector_width))
        cone_rows[:, offset : offset + size] = -sparse.eye(size)
        matrix_blocks.append(cone_rows.tocsc())
        rhs_blocks.append(np.zeros(size))
        cones.append(clarabel.SecondOrderConeT(size))
        offset += size
    if offset != row_count:
        raise ValueError("canonical cone dimensions do not cover dual rows")

    phase_one = np.zeros(selector_width)
    if include_linf_epigraph:
        phase_one[-1] = 1.0
    return _DualSelectorProgram(
        matrix=sparse.vstack(matrix_blocks, format="csc"),
        rhs=np.concatenate(rhs_blocks),
        cones=tuple(cones),
        phase_one_objective=phase_one,
        dual_scales=dual_scales,
        stationarity_scales=stationarity_scales,
        objective_scale=objective_scale,
        coefficient_scale=coefficient_scale,
    )


def _reference_objective(
    canonical,
    selector,
    reference,
    *,
    min_linf_value,
    reference_linf_weight,
):
    reference_rhs = (
        canonical.rhs_constant
        + canonical.rhs_parameter_coefficients @ np.asarray(reference)
    )
    selector_width = int(selector.matrix.shape[1])
    if selector_width not in {canonical.row_count, canonical.row_count + 1}:
        raise ValueError("dual selector reference objective width mismatch")
    objective = np.zeros(selector_width)
    # Minimizing b(y_ref)'z is equivalent to maximizing the dual support
    # d(y_ref)-b(y_ref)'z; the omitted d(y_ref) is constant.
    objective[:canonical.row_count] = (
        reference_rhs
        * selector.dual_scales
        / selector.objective_scale
    )
    if selector_width == canonical.row_count + 1:
        objective[-1] = (
            float(reference_linf_weight)
            * selector.coefficient_scale
            / max(1.0, float(min_linf_value))
        )
    return objective


def _dual_support_at_point(canonical, selector, vector, point):
    values = np.asarray(vector, dtype=float).ravel()
    if values.size not in {canonical.row_count, canonical.row_count + 1}:
        raise ValueError("dual selector vector width mismatch")
    z_value = selector.dual_scales * values[:canonical.row_count]
    point_array = np.asarray(point, dtype=float)
    rhs = (
        canonical.rhs_constant
        + canonical.rhs_parameter_coefficients @ point_array
    )
    objective_constant = float(
        canonical.objective_constant
        + canonical.objective_parameter_coefficients @ point_array
    )
    return float(objective_constant - rhs @ z_value)


def _reference_support_upper_bound(
    canonical,
    selector,
    solution,
    point,
    feasible_support,
):
    """Map the conic minimization dual bound into a support upper bound.

    The primary selector minimizes ``b(y)' z / scale`` while the omitted
    canonical objective constant ``d(y)`` is fixed.  Clarabel's conic dual
    objective is a lower bound on that minimization optimum, hence
    ``d(y) - scale * obj_val_dual`` is an upper bound on the maximum affine
    dual support.  The feasible selector row supplies the matching lower
    bound.  A tiny reversed numerical gap is conservatively clipped at zero.
    """
    dual_objective = _finite_scalar(
        getattr(solution, "obj_val_dual", None)
    )
    support = _finite_scalar(feasible_support)
    if dual_objective is None or support is None:
        return None, None
    point_array = np.asarray(point, dtype=float)
    objective_constant = float(
        canonical.objective_constant
        + canonical.objective_parameter_coefficients @ point_array
    )
    upper = float(
        objective_constant
        - selector.objective_scale * dual_objective
    )
    if not math.isfinite(upper):
        return None, None
    conservative_upper = max(float(support), upper)
    return (
        conservative_upper,
        max(0.0, conservative_upper - float(support)),
    )


def _lexicographic_linf_cap(min_linf_value):
    value = float(min_linf_value)
    return value + max(
        LEXICOGRAPHIC_LINF_ABSOLUTE_TOLERANCE,
        LEXICOGRAPHIC_LINF_RELATIVE_TOLERANCE
        * max(1.0, abs(value)),
    )


def _linf_cap_audit_tolerance(cap):
    return max(1e-7, 1e-7 * max(1.0, abs(float(cap))))


def _with_linf_cap(selector, cap):
    width = int(selector.matrix.shape[1])
    row = sparse.lil_matrix((1, width))
    row[0, -1] = 1.0
    return _DualSelectorProgram(
        matrix=sparse.vstack((selector.matrix, row.tocsc()), format="csc"),
        rhs=np.r_[
            selector.rhs,
            float(cap) / selector.coefficient_scale,
        ],
        cones=selector.cones + (clarabel.NonnegativeConeT(1),),
        phase_one_objective=selector.phase_one_objective,
        dual_scales=selector.dual_scales,
        stationarity_scales=selector.stationarity_scales,
        objective_scale=selector.objective_scale,
        coefficient_scale=selector.coefficient_scale,
    )


def _with_objective_cap(selector, objective, cap):
    values = np.asarray(objective, dtype=float).ravel()
    width = int(selector.matrix.shape[1])
    if values.size != width or not np.all(np.isfinite(values)):
        raise ValueError("dual selector objective cap has invalid width")
    limit = float(cap)
    if not math.isfinite(limit):
        raise ValueError("dual selector objective cap must be finite")
    return _DualSelectorProgram(
        matrix=sparse.vstack(
            (selector.matrix, sparse.csc_matrix(values.reshape(1, width))),
            format="csc",
        ),
        rhs=np.r_[selector.rhs, limit],
        cones=selector.cones + (clarabel.NonnegativeConeT(1),),
        phase_one_objective=selector.phase_one_objective,
        dual_scales=selector.dual_scales,
        stationarity_scales=selector.stationarity_scales,
        objective_scale=selector.objective_scale,
        coefficient_scale=selector.coefficient_scale,
    )


def _solve_conic_lp(
    selector,
    objective,
    *,
    deadline,
    feasibility_tolerance,
):
    variable_count = int(selector.matrix.shape[1])
    quadratic = sparse.csc_matrix((variable_count, variable_count))
    return _run_clarabel(
        quadratic,
        np.asarray(objective, dtype=float),
        selector.matrix,
        selector.rhs,
        selector.cones,
        deadline=deadline,
        feasibility_tolerance=feasibility_tolerance,
    )


def _run_clarabel(
    quadratic,
    objective,
    matrix,
    rhs,
    cones,
    *,
    deadline,
    feasibility_tolerance,
):
    remaining = None if deadline is None else deadline - time.perf_counter()
    if remaining is not None and remaining <= 0.0:
        raise RuntimeError("perspective dual-selection wall budget expired")
    settings = clarabel.DefaultSettings()
    settings.verbose = False
    solver_tolerance = min(float(feasibility_tolerance), 1e-9)
    settings.tol_gap_abs = min(solver_tolerance, 1e-10)
    settings.tol_gap_rel = min(solver_tolerance, 1e-10)
    settings.tol_feas = min(solver_tolerance, 1e-10)
    settings.reduced_tol_gap_abs = min(1e-7, solver_tolerance)
    settings.reduced_tol_gap_rel = min(1e-7, solver_tolerance)
    settings.reduced_tol_feas = min(1e-7, solver_tolerance)
    settings.max_iter = 1000
    if remaining is not None:
        settings.time_limit = remaining
    try:
        solver = clarabel.DefaultSolver(
            quadratic,
            objective,
            matrix,
            rhs,
            list(cones),
            settings,
        )
        return solver.solve()
    except Exception as exc:
        raise RuntimeError(
            f"perspective dual-selection solver failure:{type(exc).__name__}"
        ) from exc


def _dual_variable_scales(source_z, dims):
    values = np.asarray(source_z, dtype=float).ravel()
    expected = int(dims.zero) + int(dims.nonneg) + sum(
        int(size) for size in dims.soc
    )
    if len(values) != expected or not np.all(np.isfinite(values)):
        raise ValueError("canonical source dual has invalid dimensions")
    scales = np.maximum(1.0, np.abs(values))
    offset = int(dims.zero) + int(dims.nonneg)
    for size in dims.soc:
        size = int(size)
        block_scale = max(
            1.0,
            float(np.max(np.abs(values[offset : offset + size]))),
        )
        scales[offset : offset + size] = block_scale
        offset += size
    return scales


def _dual_cone_residuals(values, scales, dims):
    z = np.asarray(values, dtype=float)
    scaled = z / np.asarray(scales, dtype=float)
    absolute_residual = 0.0
    relative_residual = 0.0
    offset = int(dims.zero)
    nonnegative = int(dims.nonneg)
    if nonnegative:
        z_block = z[offset : offset + nonnegative]
        scaled_block = scaled[offset : offset + nonnegative]
        absolute_residual = max(
            absolute_residual,
            max(0.0, -float(np.min(z_block))),
        )
        relative_residual = max(
            relative_residual,
            max(0.0, -float(np.min(scaled_block))),
        )
        offset += nonnegative
    for size in dims.soc:
        size = int(size)
        z_block = z[offset : offset + size]
        scaled_block = scaled[offset : offset + size]
        absolute_residual = max(
            absolute_residual,
            max(
                0.0,
                float(np.linalg.norm(z_block[1:]) - z_block[0]),
            ),
        )
        relative_residual = max(
            relative_residual,
            max(
                0.0,
                float(
                    np.linalg.norm(scaled_block[1:])
                    - scaled_block[0]
                ),
            ),
        )
        offset += size
    return float(relative_residual), float(absolute_residual)


def _canonical_support(canonical, point, z):
    values = np.asarray(point, dtype=float)
    rhs = canonical.rhs_constant + canonical.rhs_parameter_coefficients @ values
    objective_constant = (
        canonical.objective_constant
        + canonical.objective_parameter_coefficients @ values
    )
    return float(objective_constant - rhs @ np.asarray(z, dtype=float))


def _clarabel_cones(dims):
    _validate_supported_cones(dims)
    cones: list[Any] = []
    if int(dims.zero):
        cones.append(clarabel.ZeroConeT(int(dims.zero)))
    if int(dims.nonneg):
        cones.append(clarabel.NonnegativeConeT(int(dims.nonneg)))
    cones.extend(clarabel.SecondOrderConeT(int(size)) for size in dims.soc)
    return tuple(cones)


def _validate_supported_cones(dims):
    if (
        getattr(dims, "psd", ())
        or getattr(dims, "exp", 0)
        or getattr(dims, "p3d", ())
        or getattr(dims, "pnd", ())
    ):
        raise ValueError("unsupported cone family in perspective dual selector")


def _selector_centering_matrix(anchor, block_sizes):
    width = len(anchor)
    center = np.eye(width)
    offset = 0
    for size in block_sizes:
        stop = offset + int(size)
        center[offset:stop, offset:stop] -= (
            np.ones((int(size), 1))
            @ np.asarray(anchor[offset:stop], dtype=float)[None, :]
        )
        offset = stop
    if offset != width:
        raise ValueError("selector affine centering width mismatch")
    return center


def _centered_affine_values(coefficients, constant, anchor, block_sizes):
    centered = []
    centered_constant = float(constant)
    offset = 0
    for size in block_sizes:
        stop = offset + int(size)
        block = np.asarray(coefficients[offset:stop], dtype=float)
        shift = float(np.asarray(anchor[offset:stop], dtype=float) @ block)
        centered.extend(float(value - shift) for value in block)
        centered_constant += shift
        offset = stop
    if offset != len(coefficients):
        raise ValueError("selector affine centering width mismatch")
    return tuple(centered), float(centered_constant)


def _product_simplex_point(values, block_sizes, label):
    point = tuple(float(value) for value in values)
    sizes = tuple(int(value) for value in block_sizes)
    if not sizes or any(size <= 0 for size in sizes):
        raise ValueError("selector block sizes must be positive")
    if len(point) != sum(sizes):
        raise ValueError(f"{label} width must match selector blocks")
    if any(not math.isfinite(value) or value < -1e-9 for value in point):
        raise ValueError(f"{label} must be a finite product-simplex point")
    offset = 0
    for size in sizes:
        if abs(sum(point[offset : offset + size]) - 1.0) > 1e-8:
            raise ValueError(f"{label} must sum to one in every selector block")
        offset += size
    return point


def _failure(
    *,
    reference_id,
    baseline_anchor,
    baseline_reference,
    source_dual,
    start,
    reason,
    solver_status="NOT_SOLVED",
    min_linf_status="NOT_SOLVED",
    min_linf_value=None,
    source_canonical_support=None,
    row_count=0,
    column_count=0,
    selection_order="not_applicable",
    reference_first_status="NOT_SOLVED",
    reference_first_support=None,
    reference_first_primal_objective=None,
    reference_first_dual_objective=None,
    reference_first_objective_gap=None,
    reference_first_support_upper_bound=None,
    reference_first_support_solver_gap=None,
    reference_first_primal_residual=None,
    reference_first_dual_residual=None,
    reference_support_floor=None,
    reference_support_tolerance=None,
):
    return MatpowerConicReferenceSelection(
        status="PARTIAL",
        reference_id=reference_id,
        baseline_anchor_value=baseline_anchor,
        baseline_reference_value=baseline_reference,
        source_dual_objective=source_dual,
        selection_order=selection_order,
        reference_first_solver_status=reference_first_status,
        reference_first_support=reference_first_support,
        reference_first_primal_objective=reference_first_primal_objective,
        reference_first_dual_objective=reference_first_dual_objective,
        reference_first_objective_gap=reference_first_objective_gap,
        reference_first_support_upper_bound=(
            reference_first_support_upper_bound
        ),
        reference_first_support_solver_gap=(
            reference_first_support_solver_gap
        ),
        reference_first_primal_residual=reference_first_primal_residual,
        reference_first_dual_residual=reference_first_dual_residual,
        reference_support_floor=reference_support_floor,
        reference_support_tolerance=reference_support_tolerance,
        solver_status=solver_status,
        min_linf_solver_status=min_linf_status,
        min_linf_value=min_linf_value,
        source_canonical_support=source_canonical_support,
        selector_row_count=row_count,
        selector_column_count=column_count,
        wall_seconds=time.perf_counter() - start,
        failure_reason=reason,
    )


def _public_solver_status(status):
    if status == "Solved":
        return "optimal"
    if status == "AlmostSolved":
        return "optimal_inaccurate"
    return str(status).lower()


def _certified_public_status(status, certified):
    raw = str(status)
    if raw in CLARABEL_SOLVED_STATUSES:
        return _public_solver_status(raw)
    return "optimal_inaccurate" if certified else _public_solver_status(raw)


def _normalise_selection_order(value):
    if value not in {
        "linf_then_reference",
        "reference_then_linf",
        "reference_weighted",
        "reference_dual_feasible",
    }:
        raise ValueError(
            "conic reference selection order must be linf_then_reference, "
            "reference_then_linf, reference_weighted, or "
            "reference_dual_feasible"
        )
    return value


def _clarabel_solution_is_certified(
    solution,
    vector,
    *,
    expected_size,
    feasibility_tolerance,
):
    values = np.asarray(vector, dtype=float).ravel()
    if values.size != int(expected_size) or not np.all(np.isfinite(values)):
        return False
    status = str(solution.status)
    if status in CLARABEL_SOLVED_STATUSES:
        return True
    objective_gap = _clarabel_objective_gap(solution)
    primal_residual = _finite_scalar(getattr(solution, "r_prim", None))
    dual_residual = _finite_scalar(getattr(solution, "r_dual", None))
    primal_objective = _finite_scalar(getattr(solution, "obj_val", None))
    dual_objective = _finite_scalar(
        getattr(solution, "obj_val_dual", None)
    )
    if None in (
        objective_gap,
        primal_residual,
        dual_residual,
        primal_objective,
        dual_objective,
    ):
        return False
    residual_limit = max(1e-8, 10.0 * float(feasibility_tolerance))
    objective_scale = max(
        1.0,
        abs(float(primal_objective)),
        abs(float(dual_objective)),
    )
    gap_limit = max(
        1e-8,
        10.0 * float(feasibility_tolerance) * objective_scale,
    )
    return (
        float(objective_gap) <= gap_limit
        and abs(float(primal_residual)) <= residual_limit
        and abs(float(dual_residual)) <= residual_limit
    )


def _clarabel_objective_gap(solution):
    primal = _finite_scalar(getattr(solution, "obj_val", None))
    dual = _finite_scalar(getattr(solution, "obj_val_dual", None))
    if primal is None or dual is None:
        return None
    return abs(primal - dual)


def _sparse_max_abs(matrix):
    if not sparse.issparse(matrix):
        return _max_abs(matrix)
    return float(np.max(np.abs(matrix.data))) if matrix.nnz else 0.0


def _max_abs(values):
    array = np.asarray(values, dtype=float)
    return float(np.max(np.abs(array))) if array.size else 0.0


def _finite_scalar(value):
    if value is None:
        return None
    try:
        result = float(np.asarray(value, dtype=float).item())
    except (TypeError, ValueError, OverflowError):
        return None
    return result if math.isfinite(result) else None


def _finite_required(value, label):
    result = _finite_scalar(value)
    if result is None:
        raise ValueError(f"{label} must be finite")
    return result


def _affine_value(coefficients, constant, point):
    return float(
        constant
        + sum(
            value * coefficient
            for value, coefficient in zip(point, coefficients)
        )
    )


def _positive_tolerance(value, label):
    result = _nonnegative_finite(value, label)
    if result <= 0.0:
        raise ValueError(f"{label} must be positive")
    return result


def _nonnegative_finite(value, label):
    if isinstance(value, bool):
        raise ValueError(f"{label} must be finite and nonnegative")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{label} must be finite and nonnegative") from exc
    if not math.isfinite(result) or result < 0.0:
        raise ValueError(f"{label} must be finite and nonnegative")
    return result


def _positive_optional_time_limit(value):
    if value is None:
        return None
    result = _nonnegative_finite(value, "time limit")
    if result <= 0.0:
        raise ValueError("time limit must be positive")
    return result
