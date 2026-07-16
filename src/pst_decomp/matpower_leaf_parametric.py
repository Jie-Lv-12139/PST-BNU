from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Sequence

from .luo_mehrotra_decomposition import ScenarioNodeCut
from .matpower_cglp import (
    MatpowerCGLPResult,
    product_simplex_region,
    solve_matpower_local_cglp,
)
from .matpower_kocuk import SOLVED_STATUSES
from .matpower_network import MatpowerPSTCase
from .matpower_perspective import (
    MatpowerPerspectiveRecourseCut,
    solve_matpower_perspective_complete_recourse_cut,
)
from .matpower_perspective_solver import (
    PerspectiveSolverFailure,
    PerspectiveTimeLimit,
    PerspectiveUserLimit,
    normalise_perspective_time_limit,
)
from .matpower_spatial_bnb import MatpowerSpatialLeaf
from .parametric_obbt import ParametricOBBTCut


LEAF_CUT_MAX_WALL_SECONDS = 10.0
LEAF_DUAL_ABSOLUTE_GAP_TOLERANCE = 1e-4
LEAF_DUAL_RELATIVE_GAP_TOLERANCE = 1e-8
LEAF_DUAL_REFINEMENT_PROFILES = (
    "balanced_equilibration",
    "wide_equilibration",
)


@dataclass(frozen=True)
class MatpowerLeafParametricCut:
    leaf_id: int
    termination: str
    fixed_node_status: str
    cut: MatpowerPerspectiveRecourseCut
    selected_value: float
    selected_closure_gap: float
    artificial_active: bool
    wall_seconds: float


@dataclass(frozen=True)
class MatpowerLeafParametricFailure:
    leaf_id: int
    reason: str
    fixed_node_status: str
    primal_objective: float
    dual_objective_gap: float
    dual_relative_gap: float
    artificial_slack: float
    selected_closure_gap: float
    solver_status: str
    numerical_profile: str


@dataclass(frozen=True)
class MatpowerLeafParametricBundle:
    status: str
    cuts: tuple[MatpowerLeafParametricCut, ...]
    frontier_leaf_count: int
    attempted_leaf_count: int
    artificial_leaf_count: int
    max_dual_objective_gap: float
    max_selected_closure_gap: float
    solver_failure_count: int
    certificate_failure_count: int
    time_limit_reached: bool
    wall_seconds: float
    failures: tuple[MatpowerLeafParametricFailure, ...] = ()
    refinement_solve_count: int = 0
    refinement_solver_failure_count: int = 0

    @property
    def complete(self) -> bool:
        return (
            self.status == "PASS"
            and len(self.cuts) == self.frontier_leaf_count
        )

    @property
    def softened_dual_row_count(self) -> int:
        return sum(
            record.cut.softened_constraint_count for record in self.cuts
        )

    @property
    def max_dual_relative_gap(self) -> float:
        return max(
            tuple(record.cut.dual_relative_gap for record in self.cuts)
            + tuple(failure.dual_relative_gap for failure in self.failures),
            default=float("inf"),
        )

    @property
    def dual_audit_pass(self) -> bool:
        return bool(self.cuts) and all(
            _dual_gap_is_acceptable(record.cut) for record in self.cuts
        )

    @property
    def refined_leaf_count(self) -> int:
        return sum(
            record.cut.numerical_profile != "default" for record in self.cuts
        )


def solve_matpower_leaf_parametric_bundle(
    study: MatpowerPSTCase,
    tap_vector: Sequence[int],
    leaves: Sequence[MatpowerSpatialLeaf],
    *,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    artificial_penalty: float = 1e6,
    max_wall_seconds: float | None = None,
) -> MatpowerLeafParametricBundle:
    taps = study.validate_tap_vector(tap_vector)
    frontier = tuple(leaves)
    if not frontier:
        raise ValueError("leaf-parametric bundle requires a spatial frontier")
    wall_limit = normalise_perspective_time_limit(max_wall_seconds)
    start = time.perf_counter()
    deadline = start + wall_limit if wall_limit is not None else None
    anchor = study.selector_layout.encode(taps)
    records: tuple[MatpowerLeafParametricCut, ...] = ()
    attempted = 0
    solver_failures = 0
    certificate_failures = 0
    time_limited = False
    failures: tuple[MatpowerLeafParametricFailure, ...] = ()
    refinement_solves = 0
    refinement_solver_failures = 0

    for leaf in frontier:
        remaining = deadline - time.perf_counter() if deadline is not None else None
        if remaining is not None and remaining <= 0.0:
            time_limited = True
            break
        attempted += 1
        leaf_start = time.perf_counter()
        solve_limit = (
            LEAF_CUT_MAX_WALL_SECONDS
            if remaining is None
            else min(LEAF_CUT_MAX_WALL_SECONDS, remaining)
        )
        leaf_deadline = time.perf_counter() + solve_limit
        cycle_mccormick = (
            tuple(leaf.cycle_mccormick_cuts)
            + tuple(leaf.cycle_discretized_mccormick_cuts)
        )
        try:
            cut = solve_matpower_perspective_complete_recourse_cut(
                study,
                anchor,
                bounds=leaf.bounds,
                parametric_obbt_cuts=tuple(parametric_obbt_cuts),
                cycle_mccormick_cuts=cycle_mccormick,
                cycle_sdp_cuts=tuple(leaf.cycle_sdp_cuts),
                artificial_penalty=artificial_penalty,
                time_limit_seconds=solve_limit,
            )
        except PerspectiveTimeLimit:
            time_limited = True
            break
        except PerspectiveUserLimit:
            if deadline is not None and time.perf_counter() >= deadline:
                time_limited = True
                break
            solver_failures += 1
            continue
        except PerspectiveSolverFailure:
            solver_failures += 1
            continue

        selected_value, closure_gap, failure_reason = _audit_leaf_cut(
            study, leaf, cut, anchor
        )
        if failure_reason == "dual_objective_gap":
            for numerical_profile in LEAF_DUAL_REFINEMENT_PROFILES:
                retry_remaining = leaf_deadline - time.perf_counter()
                if deadline is not None:
                    retry_remaining = min(
                        retry_remaining,
                        deadline - time.perf_counter(),
                    )
                if retry_remaining <= 0.0:
                    break
                refinement_solves += 1
                try:
                    candidate = solve_matpower_perspective_complete_recourse_cut(
                        study,
                        anchor,
                        bounds=leaf.bounds,
                        parametric_obbt_cuts=tuple(parametric_obbt_cuts),
                        cycle_mccormick_cuts=cycle_mccormick,
                        cycle_sdp_cuts=tuple(leaf.cycle_sdp_cuts),
                        artificial_penalty=artificial_penalty,
                        time_limit_seconds=retry_remaining,
                        numerical_profile=numerical_profile,
                    )
                except (
                    PerspectiveSolverFailure,
                    PerspectiveTimeLimit,
                    PerspectiveUserLimit,
                ):
                    refinement_solver_failures += 1
                    continue
                candidate_value, candidate_gap, candidate_reason = (
                    _audit_leaf_cut(study, leaf, candidate, anchor)
                )
                if candidate_reason is None or (
                    candidate_reason == "dual_objective_gap"
                    and _dual_gap_violation_score(candidate)
                    < _dual_gap_violation_score(cut)
                ):
                    cut = candidate
                    selected_value = candidate_value
                    closure_gap = candidate_gap
                    failure_reason = candidate_reason
                if failure_reason is None:
                    break
        if failure_reason is not None:
            certificate_failures += 1
            failures += (
                MatpowerLeafParametricFailure(
                    leaf_id=leaf.leaf_id,
                    reason=failure_reason,
                    fixed_node_status=leaf.node.solver_status,
                    primal_objective=cut.primal_objective,
                    dual_objective_gap=cut.dual_objective_gap,
                    dual_relative_gap=cut.dual_relative_gap,
                    artificial_slack=cut.artificial_slack,
                    selected_closure_gap=closure_gap,
                    solver_status=cut.solver_status,
                    numerical_profile=cut.numerical_profile,
                ),
            )
            continue
        records += (
            MatpowerLeafParametricCut(
                leaf_id=leaf.leaf_id,
                termination=leaf.termination,
                fixed_node_status=leaf.node.solver_status,
                cut=cut,
                selected_value=selected_value,
                selected_closure_gap=closure_gap,
                artificial_active=cut.artificial_slack > 1e-8,
                wall_seconds=time.perf_counter() - leaf_start,
            ),
        )

    status = (
        "TIME_LIMIT"
        if time_limited
        else "SOLVER_WARNING"
        if solver_failures
        else "CERTIFICATE_FAILURE"
        if certificate_failures
        else "PASS"
        if len(records) == len(frontier)
        else "INCOMPLETE"
    )
    return MatpowerLeafParametricBundle(
        status=status,
        cuts=records,
        frontier_leaf_count=len(frontier),
        attempted_leaf_count=attempted,
        artificial_leaf_count=sum(record.artificial_active for record in records),
        max_dual_objective_gap=max(
            tuple(record.cut.dual_objective_gap for record in records)
            + tuple(failure.dual_objective_gap for failure in failures),
            default=float("inf"),
        ),
        max_selected_closure_gap=max(
            (record.selected_closure_gap for record in records),
            default=float("inf"),
        ),
        solver_failure_count=solver_failures,
        certificate_failure_count=certificate_failures,
        time_limit_reached=time_limited,
        wall_seconds=time.perf_counter() - start,
        failures=failures,
        refinement_solve_count=refinement_solves,
        refinement_solver_failure_count=refinement_solver_failures,
    )


def solve_matpower_leaf_parametric_cglp(
    *,
    scenario: str,
    y_current: Sequence[int | float],
    block_sizes: Sequence[int],
    bundle: MatpowerLeafParametricBundle,
) -> MatpowerCGLPResult:
    if not bundle.complete:
        raise ValueError("leaf-parametric CGLP requires a complete PASS bundle")
    region = product_simplex_region(block_sizes)
    node_cuts = tuple(
        ScenarioNodeCut(
            leaf_id=f"{scenario}_leaf_{record.leaf_id}",
            coefficients=record.cut.coefficients,
            constant=record.cut.constant,
        )
        for record in bundle.cuts
    )
    return solve_matpower_local_cglp(
        scenario=scenario,
        y_current=y_current,
        node_cuts=node_cuts,
        node_regions=tuple(region for _record in bundle.cuts),
    )


def _audit_leaf_cut(study, leaf, cut, anchor):
    selected_value = cut.value(anchor)
    closure_gap = _selected_closure_gap(leaf, cut)
    failure_reason = _leaf_cut_certificate_failure_reason(
        study,
        leaf,
        cut,
        selected_value,
        closure_gap,
    )
    return selected_value, closure_gap, failure_reason


def _dual_gap_violation_score(cut) -> float:
    return min(
        cut.dual_objective_gap / LEAF_DUAL_ABSOLUTE_GAP_TOLERANCE,
        cut.dual_relative_gap / LEAF_DUAL_RELATIVE_GAP_TOLERANCE,
    )


def _selected_closure_gap(leaf, cut) -> float:
    if leaf.node.solver_status not in SOLVED_STATUSES:
        return 0.0
    return abs(float(cut.primal_objective) - float(leaf.node.lower_bound))


def _leaf_cut_certificate_failure_reason(
    study,
    leaf,
    cut,
    selected_value,
    closure_gap,
) -> str | None:
    width = study.selector_layout.width
    if cut.solver_status not in SOLVED_STATUSES:
        return "solver_status"
    if len(cut.coefficients) != width:
        return "selector_width"
    if tuple(cut.anchor) != tuple(
        float(value)
        for value in study.selector_layout.encode(leaf.node.tap_vector)
    ):
        return "anchor_mismatch"
    if (
        not math.isfinite(cut.constant)
        or any(not math.isfinite(value) for value in cut.coefficients)
        or not math.isfinite(cut.primal_objective)
        or not math.isfinite(cut.dual_objective)
        or not math.isfinite(cut.dual_objective_gap)
        or not math.isfinite(cut.dual_relative_gap)
        or not math.isfinite(selected_value)
    ):
        return "nonfinite_certificate"
    if not _dual_gap_is_acceptable(cut):
        return "dual_objective_gap"
    if selected_value > cut.primal_objective + 1e-6 * max(
        1.0,
        abs(cut.primal_objective),
    ):
        return "selected_dual_dominance"
    # Fixed-y OBBT bounds may strengthen the search node but are deliberately
    # absent from this all-y relaxation. The closure gap is diagnostic, not a
    # validity condition; only global pOBBT rows may enter the parametric dual.
    return None


def _dual_gap_is_acceptable(cut) -> bool:
    return (
        cut.dual_objective_gap <= LEAF_DUAL_ABSOLUTE_GAP_TOLERANCE
        or cut.dual_relative_gap <= LEAF_DUAL_RELATIVE_GAP_TOLERANCE
    )
