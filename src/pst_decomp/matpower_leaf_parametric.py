from __future__ import annotations

import math
import time
from dataclasses import dataclass, replace
from typing import Sequence

from .luo_mehrotra_decomposition import FirstStageRegion, ScenarioNodeCut
from .matpower_cglp import (
    MatpowerCGLPResult,
    product_simplex_region,
    solve_matpower_local_cglp,
)
from .matpower_kocuk import CERTIFIED_INFEASIBLE_STATUSES, SOLVED_STATUSES
from .matpower_network import MatpowerPSTCase
from .matpower_perspective import (
    MatpowerPerspectiveFeasibilityCut,
    MatpowerPerspectiveRecourseCut,
    build_matpower_perspective_complete_recourse_workspace,
    solve_matpower_perspective_complete_recourse_cut,
    solve_matpower_perspective_complete_recourse_workspace,
    solve_matpower_perspective_feasibility_cut,
    solve_matpower_perspective_obbt_cut,
    solve_matpower_perspective_reference_cuts,
    solve_matpower_perspective_recourse_cut,
)
from .matpower_perspective_dual_selection import (
    ConicReferenceSelectionOrder,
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
# A certified-infeasible leaf needs both a complete-recourse row and a
# feasibility row. Give those two solves the same per-cut allowance.
LEAF_INFEASIBLE_CUT_MAX_WALL_SECONDS = 2.0 * LEAF_CUT_MAX_WALL_SECONDS
LEAF_DUAL_ABSOLUTE_GAP_TOLERANCE = 1e-4
LEAF_DUAL_RELATIVE_GAP_TOLERANCE = 1e-6
LEAF_DUAL_REFINEMENT_PROFILES = (
    "balanced_equilibration",
    "wide_equilibration",
)
LEAF_SOLVER_RECOVERY_PROFILES = (
    "wide_equilibration",
    "balanced_equilibration",
)
LEAF_LOCAL_POBBT_IMPROVEMENT_TOLERANCE = 1e-6
LEAF_LOCAL_POBBT_MIN_RECOURSE_SECONDS = 0.25
LEAF_FEASIBILITY_CUT_WALL_FRACTION = 0.5
LEAF_FEASIBILITY_ANCHOR_MARGIN_TOLERANCE = 1e-7
LEAF_ARTIFICIAL_ACTIVE_TOLERANCE = 1e-8


@dataclass(frozen=True)
class MatpowerLeafParametricOBBTTarget:
    variable_name: str
    branch_index: int
    sense: str
    fixed_bound: float
    fixed_improvement: float

    @property
    def label(self) -> str:
        return f"{self.variable_name}:{self.sense}"


@dataclass(frozen=True)
class MatpowerLeafLocalParametricOBBT:
    targets: tuple[MatpowerLeafParametricOBBTTarget, ...]
    cuts: tuple[ParametricOBBTCut, ...]
    attempted_problem_count: int
    solver_failure_count: int
    rejected_cut_count: int
    time_limit_reached: bool
    wall_seconds: float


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
    local_parametric_obbt: MatpowerLeafLocalParametricOBBT | None = None
    feasibility_cut: MatpowerPerspectiveFeasibilityCut | None = None
    reference_cuts: tuple[MatpowerPerspectiveRecourseCut, ...] = ()
    reference_selection_failures: tuple[str, ...] = ()
    reference_selection_fallbacks: tuple[str, ...] = ()
    partition_bounds: tuple[tuple[str, tuple[float, float]], ...] = ()
    cycle_mccormick_cuts: tuple[object, ...] = ()
    cycle_sdp_cuts: tuple[object, ...] = ()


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
class MatpowerLeafPartitionReferenceCut:
    reference_id: str
    y_reference: tuple[float, ...]
    status: str
    cglp: MatpowerCGLPResult | None
    selected_cglp: MatpowerCGLPResult | None
    leaf_baseline_cuts: tuple[MatpowerPerspectiveRecourseCut, ...]
    leaf_selected_cuts: tuple[MatpowerPerspectiveRecourseCut | None, ...]
    selected_row_count: int
    selection_failure_count: int
    wall_seconds: float
    failure_reason: str | None = None
    selection_failure_reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class MatpowerLeafPartitionReferencePool:
    status: str
    rows: tuple[MatpowerLeafPartitionReferenceCut, ...]
    attempted_leaf_solve_count: int
    completed_leaf_solve_count: int
    baseline_failure_count: int
    selection_failure_count: int
    time_limit_reached: bool
    wall_seconds: float
    model_build_count: int = 0
    reoptimization_count: int = 0
    solver_recovery_attempt_count: int = 0
    solver_recovered_cut_count: int = 0
    solver_recovery_failure_count: int = 0
    refinement_solve_count: int = 0
    refined_cut_count: int = 0


@dataclass(frozen=True)
class MatpowerLeafSourceReferenceCut:
    reference_id: str
    y_selection_reference: tuple[float, ...]
    y_separation: tuple[float, ...]
    status: str
    cglp: MatpowerCGLPResult | None
    selected_row_count: int
    selection_failure_count: int
    wall_seconds: float
    failure_reason: str | None = None
    selection_failure_reasons: tuple[str, ...] = ()
    selection_fallback_count: int = 0
    selection_fallback_reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class MatpowerLeafSourceReferencePool:
    status: str
    rows: tuple[MatpowerLeafSourceReferenceCut, ...]
    source_anchor_leaf_solve_count: int
    selection_attempted_count: int
    selection_failure_count: int
    time_limit_reached: bool
    wall_seconds: float
    selection_fallback_count: int = 0
    selection_recovery_attempted_count: int = 0
    selection_recovered_count: int = 0
    selection_recovery_failure_count: int = 0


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
    local_parametric_obbt_candidate_count: int = 0
    local_parametric_obbt_attempted_problem_count: int = 0
    local_parametric_obbt_cut_count: int = 0
    local_parametric_obbt_solver_failure_count: int = 0
    local_parametric_obbt_rejected_cut_count: int = 0
    local_parametric_obbt_time_limit_count: int = 0
    local_parametric_obbt_wall_seconds: float = 0.0
    feasibility_cut_attempted_count: int = 0
    feasibility_cut_required_count: int = 0
    feasibility_cut_count: int = 0
    feasibility_cut_solver_failure_count: int = 0
    feasibility_cut_certificate_failure_count: int = 0
    feasibility_cut_time_limit_count: int = 0
    feasibility_cut_refinement_solve_count: int = 0
    feasibility_cut_refinement_solver_failure_count: int = 0
    hard_recourse_strengthening_attempted_count: int = 0
    hard_recourse_strengthening_cut_count: int = 0
    hard_recourse_strengthening_solver_failure_count: int = 0
    hard_recourse_strengthening_certificate_failure_count: int = 0
    hard_recourse_strengthening_time_limit_count: int = 0
    hard_recourse_strengthening_refinement_solve_count: int = 0
    hard_recourse_strengthening_refinement_solver_failure_count: int = 0
    solver_recovery_solve_count: int = 0
    solver_recovery_failed_attempt_count: int = 0
    solver_recovered_leaf_count: int = 0
    reference_selection_attempted_count: int = 0
    reference_selection_cut_count: int = 0
    reference_selection_failure_count: int = 0
    reference_selection_time_limit_count: int = 0
    reference_selection_wall_seconds: float = 0.0
    reference_selection_recovery_attempted_count: int = 0
    reference_selection_recovered_count: int = 0
    reference_selection_recovery_failure_count: int = 0

    @property
    def complete(self) -> bool:
        return (
            self.status == "PASS"
            and len(self.cuts) == self.frontier_leaf_count
            and self.feasibility_cut_count
            == self.feasibility_cut_required_count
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

    @property
    def max_feasibility_dual_objective_gap(self) -> float:
        return max(
            (
                record.feasibility_cut.dual_objective_gap
                for record in self.cuts
                if record.feasibility_cut is not None
            ),
            default=0.0,
        )

    @property
    def max_feasibility_dual_relative_gap(self) -> float:
        return max(
            (
                record.feasibility_cut.dual_relative_gap
                for record in self.cuts
                if record.feasibility_cut is not None
            ),
            default=0.0,
        )

    @property
    def min_feasibility_anchor_margin(self) -> float:
        return min(
            (
                record.feasibility_cut.value(record.feasibility_cut.anchor)
                for record in self.cuts
                if record.feasibility_cut is not None
            ),
            default=float("inf"),
        )


def select_matpower_leaf_parametric_obbt_targets(
    leaf: MatpowerSpatialLeaf,
    *,
    max_targets: int,
    improvement_tolerance: float = LEAF_LOCAL_POBBT_IMPROVEMENT_TOLERANCE,
) -> tuple[MatpowerLeafParametricOBBTTarget, ...]:
    target_limit = _normalise_local_parametric_obbt_target_limit(max_targets)
    if target_limit == 0 or leaf.fixed_tap_obbt is None:
        return ()
    rows = tuple(
        row
        for row in leaf.fixed_tap_obbt.problem_results
        if row.variable_name in {"cij", "sij"}
        and row.sense in {"lower", "upper"}
        and row.solver_status in SOLVED_STATUSES
        and math.isfinite(row.new_bound)
        and math.isfinite(row.improvement)
        and row.improvement > improvement_tolerance
    )
    ordered = sorted(
        rows,
        key=lambda row: (
            -float(row.improvement),
            str(row.variable_name),
            int(row.variable_index),
            str(row.sense),
        ),
    )
    return tuple(
        MatpowerLeafParametricOBBTTarget(
            variable_name=f"{row.variable_name}_{row.variable_index}",
            branch_index=int(row.variable_index),
            sense=str(row.sense),
            fixed_bound=float(row.new_bound),
            fixed_improvement=float(row.improvement),
        )
        for row in ordered[:target_limit]
    )


def solve_matpower_leaf_local_parametric_obbt(
    study: MatpowerPSTCase,
    y_anchor: Sequence[int | float],
    leaf: MatpowerSpatialLeaf,
    *,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    max_targets: int = 2,
    max_wall_seconds: float | None = None,
) -> MatpowerLeafLocalParametricOBBT:
    start = time.perf_counter()
    anchor = tuple(float(value) for value in y_anchor)
    targets = select_matpower_leaf_parametric_obbt_targets(
        leaf,
        max_targets=max_targets,
    )
    wall_limit = _normalise_local_parametric_obbt_wall_limit(max_wall_seconds)
    deadline = start + wall_limit if wall_limit is not None else None
    if not targets:
        return MatpowerLeafLocalParametricOBBT(
            targets=(),
            cuts=(),
            attempted_problem_count=0,
            solver_failure_count=0,
            rejected_cut_count=0,
            time_limit_reached=False,
            wall_seconds=time.perf_counter() - start,
        )
    if wall_limit == 0.0:
        return MatpowerLeafLocalParametricOBBT(
            targets=targets,
            cuts=(),
            attempted_problem_count=0,
            solver_failure_count=0,
            rejected_cut_count=0,
            time_limit_reached=True,
            wall_seconds=time.perf_counter() - start,
        )

    cycle_mccormick = (
        tuple(leaf.cycle_mccormick_cuts)
        + tuple(leaf.cycle_discretized_mccormick_cuts)
    )
    active_parametric_cuts = tuple(parametric_obbt_cuts)
    generated: tuple[ParametricOBBTCut, ...] = ()
    attempted = 0
    solver_failures = 0
    rejected = 0
    time_limited = False
    for target in targets:
        remaining = deadline - time.perf_counter() if deadline is not None else None
        if remaining is not None and remaining <= 0.0:
            time_limited = True
            break
        attempted += 1
        try:
            cut = solve_matpower_perspective_obbt_cut(
                study,
                anchor,
                variable_name=target.variable_name,
                sense=target.sense,
                bounds=leaf.bounds,
                parametric_obbt_cuts=active_parametric_cuts,
                cycle_mccormick_cuts=cycle_mccormick,
                cycle_sdp_cuts=tuple(leaf.cycle_sdp_cuts),
                time_limit_seconds=remaining,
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
        if not _leaf_local_parametric_obbt_cut_is_usable(
            leaf,
            target,
            cut,
            anchor,
        ):
            rejected += 1
            continue
        generated += (cut,)
        active_parametric_cuts += (cut,)
    return MatpowerLeafLocalParametricOBBT(
        targets=targets,
        cuts=generated,
        attempted_problem_count=attempted,
        solver_failure_count=solver_failures,
        rejected_cut_count=rejected,
        time_limit_reached=time_limited,
        wall_seconds=time.perf_counter() - start,
    )


def solve_matpower_leaf_parametric_bundle(
    study: MatpowerPSTCase,
    tap_vector: Sequence[int],
    leaves: Sequence[MatpowerSpatialLeaf],
    *,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    artificial_penalty: float = 1e6,
    max_wall_seconds: float | None = None,
    local_parametric_obbt_max_targets: int = 0,
    local_parametric_obbt_wall_fraction: float = 0.4,
) -> MatpowerLeafParametricBundle:
    taps = study.validate_tap_vector(tap_vector)
    frontier = tuple(leaves)
    if not frontier:
        raise ValueError("leaf-parametric bundle requires a spatial frontier")
    wall_limit = normalise_perspective_time_limit(max_wall_seconds)
    local_target_limit = _normalise_local_parametric_obbt_target_limit(
        local_parametric_obbt_max_targets
    )
    local_wall_fraction = _normalise_local_parametric_obbt_wall_fraction(
        local_parametric_obbt_wall_fraction
    )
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
    local_candidate_count = 0
    local_attempted = 0
    local_cut_count = 0
    local_solver_failures = 0
    local_rejected = 0
    local_time_limits = 0
    local_wall = 0.0
    feasibility_required = 0
    feasibility_attempted = 0
    feasibility_cut_count = 0
    feasibility_solver_failures = 0
    feasibility_certificate_failures = 0
    feasibility_time_limits = 0
    feasibility_refinement_solves = 0
    feasibility_refinement_solver_failures = 0
    hard_strengthening_attempted = 0
    hard_strengthening_cut_count = 0
    hard_strengthening_solver_failures = 0
    hard_strengthening_certificate_failures = 0
    hard_strengthening_time_limits = 0
    hard_strengthening_refinement_solves = 0
    hard_strengthening_refinement_solver_failures = 0
    solver_recovery_solves = 0
    solver_recovery_failed_attempts = 0
    solver_recovered_leaves = 0

    for leaf in frontier:
        remaining = deadline - time.perf_counter() if deadline is not None else None
        if remaining is not None and remaining <= 0.0:
            time_limited = True
            break
        attempted += 1
        leaf_start = time.perf_counter()
        fixed_node_infeasible = (
            leaf.node.solver_status in CERTIFIED_INFEASIBLE_STATUSES
        )
        leaf_wall_cap = (
            LEAF_INFEASIBLE_CUT_MAX_WALL_SECONDS
            if fixed_node_infeasible
            else LEAF_CUT_MAX_WALL_SECONDS
        )
        solve_limit = (
            leaf_wall_cap
            if remaining is None
            else min(leaf_wall_cap, remaining)
        )
        leaf_deadline = time.perf_counter() + solve_limit
        cycle_mccormick = (
            tuple(leaf.cycle_mccormick_cuts)
            + tuple(leaf.cycle_discretized_mccormick_cuts)
        )
        local_parametric_obbt = None
        leaf_parametric_obbt_cuts = tuple(parametric_obbt_cuts)
        if local_target_limit > 0:
            local_budget = min(
                solve_limit * local_wall_fraction,
                max(
                    0.0,
                    leaf_deadline
                    - time.perf_counter()
                    - LEAF_LOCAL_POBBT_MIN_RECOURSE_SECONDS,
                ),
            )
            local_parametric_obbt = solve_matpower_leaf_local_parametric_obbt(
                study,
                anchor,
                leaf,
                parametric_obbt_cuts=leaf_parametric_obbt_cuts,
                max_targets=local_target_limit,
                max_wall_seconds=local_budget,
            )
            local_candidate_count += len(local_parametric_obbt.targets)
            local_attempted += local_parametric_obbt.attempted_problem_count
            local_cut_count += len(local_parametric_obbt.cuts)
            local_solver_failures += local_parametric_obbt.solver_failure_count
            local_rejected += local_parametric_obbt.rejected_cut_count
            local_time_limits += local_parametric_obbt.time_limit_reached
            local_wall += local_parametric_obbt.wall_seconds
            leaf_parametric_obbt_cuts += local_parametric_obbt.cuts
        recourse_start = time.perf_counter()
        recourse_deadline = leaf_deadline
        if fixed_node_infeasible:
            recourse_deadline = recourse_start + (
                leaf_deadline - recourse_start
            ) * LEAF_FEASIBILITY_CUT_WALL_FRACTION
        recourse_remaining = recourse_deadline - recourse_start
        if recourse_remaining <= 0.0:
            time_limited = True
            break
        use_complete_recourse = fixed_node_infeasible
        try:
            cut = _solve_leaf_parametric_recourse_cut(
                study,
                anchor,
                leaf=leaf,
                bounds=leaf.bounds,
                parametric_obbt_cuts=leaf_parametric_obbt_cuts,
                cycle_mccormick_cuts=cycle_mccormick,
                cycle_sdp_cuts=tuple(leaf.cycle_sdp_cuts),
                artificial_penalty=artificial_penalty,
                time_limit_seconds=recourse_remaining,
                force_complete_recourse=use_complete_recourse,
            )
        except PerspectiveTimeLimit:
            time_limited = True
            break
        except (PerspectiveUserLimit, PerspectiveSolverFailure):
            if deadline is not None and time.perf_counter() >= deadline:
                time_limited = True
                break
            if use_complete_recourse:
                (
                    cut,
                    recovery_solves,
                    recovery_failures,
                    recovery_time_limited,
                ) = _recover_leaf_parametric_recourse_cut(
                    study,
                    anchor,
                    leaf=leaf,
                    parametric_obbt_cuts=leaf_parametric_obbt_cuts,
                    cycle_mccormick_cuts=cycle_mccormick,
                    cycle_sdp_cuts=tuple(leaf.cycle_sdp_cuts),
                    artificial_penalty=artificial_penalty,
                    deadline=recourse_deadline,
                    outer_deadline=deadline,
                    force_complete_recourse=True,
                )
                solver_recovery_solves += recovery_solves
                solver_recovery_failed_attempts += recovery_failures
                if cut is None:
                    if recovery_time_limited:
                        time_limited = True
                        break
                    solver_failures += 1
                    continue
                solver_recovered_leaves += 1
            else:
                hard_strengthening_attempted += 1
                hard_strengthening_solver_failures += 1
                fallback_remaining = recourse_deadline - time.perf_counter()
                if deadline is not None:
                    fallback_remaining = min(
                        fallback_remaining,
                        deadline - time.perf_counter(),
                    )
                if fallback_remaining <= 0.0:
                    time_limited = True
                    break
                use_complete_recourse = True
                try:
                    cut = _solve_leaf_parametric_recourse_cut(
                        study,
                        anchor,
                        leaf=leaf,
                        bounds=leaf.bounds,
                        parametric_obbt_cuts=leaf_parametric_obbt_cuts,
                        cycle_mccormick_cuts=cycle_mccormick,
                        cycle_sdp_cuts=tuple(leaf.cycle_sdp_cuts),
                        artificial_penalty=artificial_penalty,
                        time_limit_seconds=fallback_remaining,
                        force_complete_recourse=True,
                    )
                except PerspectiveTimeLimit:
                    time_limited = True
                    break
                except (PerspectiveUserLimit, PerspectiveSolverFailure):
                    (
                        cut,
                        recovery_solves,
                        recovery_failures,
                        recovery_time_limited,
                    ) = _recover_leaf_parametric_recourse_cut(
                        study,
                        anchor,
                        leaf=leaf,
                        parametric_obbt_cuts=leaf_parametric_obbt_cuts,
                        cycle_mccormick_cuts=cycle_mccormick,
                        cycle_sdp_cuts=tuple(leaf.cycle_sdp_cuts),
                        artificial_penalty=artificial_penalty,
                        deadline=recourse_deadline,
                        outer_deadline=deadline,
                        force_complete_recourse=True,
                    )
                    solver_recovery_solves += recovery_solves
                    solver_recovery_failed_attempts += recovery_failures
                    if cut is None:
                        if recovery_time_limited:
                            time_limited = True
                            break
                        solver_failures += 1
                        continue
                    solver_recovered_leaves += 1

        selected_value, closure_gap, failure_reason = _audit_leaf_cut(
            study, leaf, cut, anchor
        )
        if failure_reason == "dual_objective_gap":
            for numerical_profile in LEAF_DUAL_REFINEMENT_PROFILES:
                retry_remaining = recourse_deadline - time.perf_counter()
                if deadline is not None:
                    retry_remaining = min(
                        retry_remaining,
                        deadline - time.perf_counter(),
                    )
                if retry_remaining <= 0.0:
                    break
                refinement_solves += 1
                try:
                    candidate = _solve_leaf_parametric_recourse_cut(
                        study,
                        anchor,
                        leaf=leaf,
                        bounds=leaf.bounds,
                        parametric_obbt_cuts=leaf_parametric_obbt_cuts,
                        cycle_mccormick_cuts=cycle_mccormick,
                        cycle_sdp_cuts=tuple(leaf.cycle_sdp_cuts),
                        artificial_penalty=artificial_penalty,
                        time_limit_seconds=retry_remaining,
                        numerical_profile=numerical_profile,
                        force_complete_recourse=use_complete_recourse,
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

        feasibility_cut = None
        requires_feasibility_cut = (
            fixed_node_infeasible
            and cut.artificial_slack > LEAF_ARTIFICIAL_ACTIVE_TOLERANCE
        )
        if requires_feasibility_cut:
            feasibility_attempted += 1
            feasibility_remaining = leaf_deadline - time.perf_counter()
            if deadline is not None:
                feasibility_remaining = min(
                    feasibility_remaining,
                    deadline - time.perf_counter(),
                )
            if feasibility_remaining <= 0.0:
                feasibility_time_limits += 1
                time_limited = True
                break
            try:
                feasibility_cut = solve_matpower_perspective_feasibility_cut(
                    study,
                    anchor,
                    bounds=leaf.bounds,
                    parametric_obbt_cuts=leaf_parametric_obbt_cuts,
                    cycle_mccormick_cuts=cycle_mccormick,
                    cycle_sdp_cuts=tuple(leaf.cycle_sdp_cuts),
                    time_limit_seconds=feasibility_remaining,
                )
            except PerspectiveTimeLimit:
                feasibility_time_limits += 1
                time_limited = True
                break
            except PerspectiveUserLimit:
                if time.perf_counter() >= leaf_deadline or (
                    deadline is not None and time.perf_counter() >= deadline
                ):
                    feasibility_time_limits += 1
                    time_limited = True
                    break
                feasibility_solver_failures += 1
                solver_failures += 1
                continue
            except PerspectiveSolverFailure:
                feasibility_solver_failures += 1
                solver_failures += 1
                continue

            feasibility_reason = _leaf_feasibility_cut_failure_reason(
                study,
                leaf,
                feasibility_cut,
                anchor,
            )
            if feasibility_reason in {
                "dual_objective_gap",
                "anchor_not_excluded",
            }:
                for numerical_profile in LEAF_DUAL_REFINEMENT_PROFILES:
                    retry_remaining = leaf_deadline - time.perf_counter()
                    if deadline is not None:
                        retry_remaining = min(
                            retry_remaining,
                            deadline - time.perf_counter(),
                        )
                    if retry_remaining <= 0.0:
                        break
                    feasibility_refinement_solves += 1
                    try:
                        candidate = solve_matpower_perspective_feasibility_cut(
                            study,
                            anchor,
                            bounds=leaf.bounds,
                            parametric_obbt_cuts=leaf_parametric_obbt_cuts,
                            cycle_mccormick_cuts=cycle_mccormick,
                            cycle_sdp_cuts=tuple(leaf.cycle_sdp_cuts),
                            time_limit_seconds=retry_remaining,
                            numerical_profile=numerical_profile,
                        )
                    except (
                        PerspectiveSolverFailure,
                        PerspectiveTimeLimit,
                        PerspectiveUserLimit,
                    ):
                        feasibility_refinement_solver_failures += 1
                        continue
                    candidate_reason = _leaf_feasibility_cut_failure_reason(
                        study,
                        leaf,
                        candidate,
                        anchor,
                    )
                    if _prefer_feasibility_refinement(
                        feasibility_cut,
                        feasibility_reason,
                        candidate,
                        candidate_reason,
                        anchor,
                    ):
                        feasibility_cut = candidate
                        feasibility_reason = candidate_reason
                    if feasibility_reason is None:
                        break
            feasibility_is_required = (
                feasibility_cut.primal_slack
                > LEAF_FEASIBILITY_ANCHOR_MARGIN_TOLERANCE
            )
            if feasibility_is_required:
                feasibility_required += 1
            if feasibility_reason is not None:
                feasibility_certificate_failures += 1
                certificate_failures += 1
                failures += (
                    MatpowerLeafParametricFailure(
                        leaf_id=leaf.leaf_id,
                        reason=f"feasibility_{feasibility_reason}",
                        fixed_node_status=leaf.node.solver_status,
                        primal_objective=cut.primal_objective,
                        dual_objective_gap=(
                            feasibility_cut.dual_objective_gap
                        ),
                        dual_relative_gap=(
                            feasibility_cut.dual_relative_gap
                        ),
                        artificial_slack=feasibility_cut.primal_slack,
                        selected_closure_gap=feasibility_cut.value(anchor),
                        solver_status=feasibility_cut.solver_status,
                        numerical_profile=feasibility_cut.numerical_profile,
                    ),
                )
                continue
            if feasibility_is_required:
                feasibility_cut_count += 1
            else:
                feasibility_cut = None
                hard_strengthening_attempted += 1
                hard_remaining = leaf_deadline - time.perf_counter()
                if deadline is not None:
                    hard_remaining = min(
                        hard_remaining,
                        deadline - time.perf_counter(),
                    )
                if hard_remaining <= 0.0:
                    hard_strengthening_time_limits += 1
                else:
                    hard_cut = None
                    try:
                        hard_cut = solve_matpower_perspective_recourse_cut(
                            study,
                            anchor,
                            bounds=leaf.bounds,
                            parametric_obbt_cuts=leaf_parametric_obbt_cuts,
                            cycle_mccormick_cuts=cycle_mccormick,
                            cycle_sdp_cuts=tuple(leaf.cycle_sdp_cuts),
                            time_limit_seconds=hard_remaining,
                        )
                    except PerspectiveTimeLimit:
                        hard_strengthening_time_limits += 1
                    except PerspectiveUserLimit:
                        if time.perf_counter() >= leaf_deadline or (
                            deadline is not None
                            and time.perf_counter() >= deadline
                        ):
                            hard_strengthening_time_limits += 1
                        else:
                            hard_strengthening_solver_failures += 1
                    except PerspectiveSolverFailure:
                        hard_strengthening_solver_failures += 1
                    if hard_cut is not None:
                        hard_value, hard_closure, hard_reason = _audit_leaf_cut(
                            study,
                            leaf,
                            hard_cut,
                            anchor,
                        )
                        if hard_reason == "dual_objective_gap":
                            for numerical_profile in LEAF_DUAL_REFINEMENT_PROFILES:
                                retry_remaining = (
                                    leaf_deadline - time.perf_counter()
                                )
                                if deadline is not None:
                                    retry_remaining = min(
                                        retry_remaining,
                                        deadline - time.perf_counter(),
                                    )
                                if retry_remaining <= 0.0:
                                    break
                                hard_strengthening_refinement_solves += 1
                                try:
                                    candidate = (
                                        solve_matpower_perspective_recourse_cut(
                                            study,
                                            anchor,
                                            bounds=leaf.bounds,
                                            parametric_obbt_cuts=(
                                                leaf_parametric_obbt_cuts
                                            ),
                                            cycle_mccormick_cuts=cycle_mccormick,
                                            cycle_sdp_cuts=tuple(
                                                leaf.cycle_sdp_cuts
                                            ),
                                            time_limit_seconds=retry_remaining,
                                            numerical_profile=numerical_profile,
                                        )
                                    )
                                except (
                                    PerspectiveSolverFailure,
                                    PerspectiveTimeLimit,
                                    PerspectiveUserLimit,
                                ):
                                    hard_strengthening_refinement_solver_failures += 1
                                    continue
                                (
                                    candidate_value,
                                    candidate_closure,
                                    candidate_reason,
                                ) = _audit_leaf_cut(
                                    study,
                                    leaf,
                                    candidate,
                                    anchor,
                                )
                                if candidate_reason is None or (
                                    candidate_reason == "dual_objective_gap"
                                    and _dual_gap_violation_score(candidate)
                                    < _dual_gap_violation_score(hard_cut)
                                ):
                                    hard_cut = candidate
                                    hard_value = candidate_value
                                    hard_closure = candidate_closure
                                    hard_reason = candidate_reason
                                if hard_reason is None:
                                    break
                        if hard_reason is None:
                            cut = hard_cut
                            selected_value = hard_value
                            closure_gap = hard_closure
                            hard_strengthening_cut_count += 1
                        else:
                            hard_strengthening_certificate_failures += 1
        records += (
            MatpowerLeafParametricCut(
                leaf_id=leaf.leaf_id,
                termination=leaf.termination,
                fixed_node_status=leaf.node.solver_status,
                cut=cut,
                selected_value=selected_value,
                selected_closure_gap=closure_gap,
                artificial_active=(
                    cut.artificial_slack
                    > LEAF_ARTIFICIAL_ACTIVE_TOLERANCE
                ),
                wall_seconds=time.perf_counter() - leaf_start,
                local_parametric_obbt=local_parametric_obbt,
                feasibility_cut=feasibility_cut,
                partition_bounds=tuple(
                    (
                        name,
                        (float(interval[0]), float(interval[1])),
                    )
                    for name, interval in sorted(leaf.bounds.items())
                ),
                cycle_mccormick_cuts=cycle_mccormick,
                cycle_sdp_cuts=tuple(leaf.cycle_sdp_cuts),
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
        local_parametric_obbt_candidate_count=local_candidate_count,
        local_parametric_obbt_attempted_problem_count=local_attempted,
        local_parametric_obbt_cut_count=local_cut_count,
        local_parametric_obbt_solver_failure_count=local_solver_failures,
        local_parametric_obbt_rejected_cut_count=local_rejected,
        local_parametric_obbt_time_limit_count=local_time_limits,
        local_parametric_obbt_wall_seconds=local_wall,
        feasibility_cut_attempted_count=feasibility_attempted,
        feasibility_cut_required_count=feasibility_required,
        feasibility_cut_count=feasibility_cut_count,
        feasibility_cut_solver_failure_count=feasibility_solver_failures,
        feasibility_cut_certificate_failure_count=(
            feasibility_certificate_failures
        ),
        feasibility_cut_time_limit_count=feasibility_time_limits,
        feasibility_cut_refinement_solve_count=feasibility_refinement_solves,
        feasibility_cut_refinement_solver_failure_count=(
            feasibility_refinement_solver_failures
        ),
        hard_recourse_strengthening_attempted_count=(
            hard_strengthening_attempted
        ),
        hard_recourse_strengthening_cut_count=hard_strengthening_cut_count,
        hard_recourse_strengthening_solver_failure_count=(
            hard_strengthening_solver_failures
        ),
        hard_recourse_strengthening_certificate_failure_count=(
            hard_strengthening_certificate_failures
        ),
        hard_recourse_strengthening_time_limit_count=(
            hard_strengthening_time_limits
        ),
        hard_recourse_strengthening_refinement_solve_count=(
            hard_strengthening_refinement_solves
        ),
        hard_recourse_strengthening_refinement_solver_failure_count=(
            hard_strengthening_refinement_solver_failures
        ),
        solver_recovery_solve_count=solver_recovery_solves,
        solver_recovery_failed_attempt_count=solver_recovery_failed_attempts,
        solver_recovered_leaf_count=solver_recovered_leaves,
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
    node_regions = tuple(
        _leaf_parametric_first_stage_region(region, record)
        for record in bundle.cuts
    )
    return solve_matpower_local_cglp(
        scenario=scenario,
        y_current=y_current,
        node_cuts=node_cuts,
        node_regions=node_regions,
    )


def strengthen_matpower_leaf_parametric_bundle(
    study: MatpowerPSTCase,
    tap_vector: Sequence[int],
    leaves: Sequence[MatpowerSpatialLeaf],
    bundle: MatpowerLeafParametricBundle,
    reference_points: Sequence[tuple[str, Sequence[float]]],
    *,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    reference_selection_order: ConicReferenceSelectionOrder = (
        "linf_then_reference"
    ),
    reference_linf_weight: float = 1e-6,
    max_wall_seconds: float | None = None,
) -> MatpowerLeafParametricBundle:
    """Add native-SOCP dual rows without replacing baseline rows."""
    if not bundle.complete:
        raise ValueError(
            "leaf reference selection requires a complete PASS bundle"
        )
    points = tuple(reference_points)
    if not points:
        return bundle
    taps = study.validate_tap_vector(tap_vector)
    anchor = study.selector_layout.encode(taps)
    frontier = tuple(leaves)
    leaves_by_id = {leaf.leaf_id: leaf for leaf in frontier}
    if (
        len(leaves_by_id) != len(frontier)
        or frozenset(leaves_by_id)
        != frozenset(record.leaf_id for record in bundle.cuts)
    ):
        raise ValueError("leaf reference frontier does not match the bundle")
    descriptors = tuple(
        (
            record,
            dict(leaves_by_id[record.leaf_id].bounds),
            tuple(leaves_by_id[record.leaf_id].cycle_mccormick_cuts)
            + tuple(
                leaves_by_id[record.leaf_id].cycle_discretized_mccormick_cuts
            ),
            tuple(leaves_by_id[record.leaf_id].cycle_sdp_cuts),
        )
        for record in bundle.cuts
    )
    return _strengthen_matpower_leaf_parametric_records(
        study,
        anchor,
        bundle,
        points,
        descriptors,
        parametric_obbt_cuts=parametric_obbt_cuts,
        reference_selection_order=reference_selection_order,
        reference_linf_weight=reference_linf_weight,
        max_wall_seconds=max_wall_seconds,
    )


def strengthen_matpower_leaf_partition_bundle(
    study: MatpowerPSTCase,
    tap_vector: Sequence[int],
    bundle: MatpowerLeafParametricBundle,
    reference_points: Sequence[tuple[str, Sequence[float]]],
    *,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    reference_selection_order: ConicReferenceSelectionOrder = (
        "linf_then_reference"
    ),
    reference_linf_weight: float = 1e-6,
    max_wall_seconds: float | None = None,
) -> MatpowerLeafParametricBundle:
    """Select native dual rows on an inherited Kocuk source partition.

    Unlike partition re-anchoring, this keeps every leaf SOCP fixed at the
    tap where the spatial tree was certified.  Depending on the requested
    selection order, the new dual may stay source-optimal or trade source
    tightness for reference support.  The retained baseline closes the source;
    every selected dual remains globally valid on the product-simplex.
    """
    if not bundle.complete:
        raise ValueError(
            "leaf source-reference selection requires a complete PASS bundle"
        )
    points = tuple(reference_points)
    if not points:
        return bundle
    taps = study.validate_tap_vector(tap_vector)
    anchor = study.selector_layout.encode(taps)
    if any(not record.partition_bounds for record in bundle.cuts):
        raise ValueError("leaf partition descriptors are missing")
    descriptors = tuple(
        (
            record,
            dict(record.partition_bounds),
            tuple(record.cycle_mccormick_cuts),
            tuple(record.cycle_sdp_cuts),
        )
        for record in bundle.cuts
    )
    return _strengthen_matpower_leaf_parametric_records(
        study,
        anchor,
        bundle,
        points,
        descriptors,
        parametric_obbt_cuts=parametric_obbt_cuts,
        reference_selection_order=reference_selection_order,
        reference_linf_weight=reference_linf_weight,
        max_wall_seconds=max_wall_seconds,
    )


def _strengthen_matpower_leaf_parametric_records(
    study,
    anchor,
    bundle,
    points,
    descriptors,
    *,
    parametric_obbt_cuts,
    reference_selection_order,
    reference_linf_weight,
    max_wall_seconds,
):
    wall_limit = normalise_perspective_time_limit(max_wall_seconds)
    start = time.perf_counter()
    deadline = None if wall_limit is None else start + wall_limit
    attempted = 0
    selected_count = 0
    failure_count = 0
    time_limit_count = 0
    recovery_attempted_count = 0
    recovered_count = 0
    recovery_failure_count = 0
    records: tuple[MatpowerLeafParametricCut, ...] = ()

    for record, bounds, cycle_mccormick, cycle_sdp in descriptors:
        remaining = deadline - time.perf_counter() if deadline is not None else None
        if remaining is not None and remaining <= 0.0:
            time_limit_count += 1
            records += (record,)
            continue
        active_pobbt = tuple(parametric_obbt_cuts)
        if record.local_parametric_obbt is not None:
            active_pobbt += record.local_parametric_obbt.cuts
        attempted += len(points)
        try:
            selections = solve_matpower_perspective_reference_cuts(
                study,
                anchor,
                points,
                bounds=bounds,
                parametric_obbt_cuts=active_pobbt,
                cycle_mccormick_cuts=cycle_mccormick,
                cycle_sdp_cuts=cycle_sdp,
                selection_order=reference_selection_order,
                reference_linf_weight=reference_linf_weight,
                artificial_penalty=(
                    record.cut.artificial_penalty
                    if record.cut.artificial_penalty > 0.0 else None
                ),
                time_limit_seconds=remaining,
                numerical_profile=record.cut.numerical_profile,
            )
        except PerspectiveTimeLimit:
            time_limit_count += 1
            records += (record,)
            continue
        except (PerspectiveUserLimit, PerspectiveSolverFailure):
            failure_count += len(points)
            records += (
                replace(
                    record,
                    reference_selection_failures=tuple(
                        f"{reference_id}:solver_failure"
                        for reference_id, _point in points
                    ),
                ),
            )
            continue
        selected = tuple(
            result.selected_cut
            for result in selections
            if result.selected_cut is not None
        )
        recovery_attempted_count += sum(
            result.selection.fallback_recovery_attempted
            for result in selections
        )
        recovered_count += sum(
            result.selection.fallback_recovery_succeeded
            for result in selections
        )
        recovery_failure_count += sum(
            result.selection.fallback_recovery_attempted
            and not result.selection.fallback_recovery_succeeded
            for result in selections
        )
        failures = tuple(
            f"{result.selection.reference_id}:"
            f"{_reference_selection_failure_detail(result.selection)}"
            for result in selections
            if result.selected_cut is None
        )
        fallbacks = tuple(
            f"{result.selection.reference_id}:"
            f"{_reference_selection_fallback_detail(result.selection)}"
            for result in selections
            if result.selected_cut is not None
            and result.selection.secondary_objective_fallback
        )
        selected_count += len(selected)
        failure_count += len(failures)
        records += (
            replace(
                record,
                reference_cuts=selected,
                reference_selection_failures=failures,
                reference_selection_fallbacks=fallbacks,
            ),
        )

    return replace(
        bundle,
        cuts=records,
        reference_selection_attempted_count=attempted,
        reference_selection_cut_count=selected_count,
        reference_selection_failure_count=failure_count,
        reference_selection_time_limit_count=time_limit_count,
        reference_selection_wall_seconds=time.perf_counter() - start,
        reference_selection_recovery_attempted_count=(
            recovery_attempted_count
        ),
        reference_selection_recovered_count=recovered_count,
        reference_selection_recovery_failure_count=recovery_failure_count,
    )


def _reference_selection_failure_detail(selection) -> str:
    reason = selection.failure_reason or "selection_failure"
    canonical = selection.source_canonical_support
    source_dual = selection.source_dual_objective
    if reason != "canonical_source_dual_mismatch" or canonical is None:
        return reason
    return (
        f"{reason}[canonical={canonical:.12g},"
        f"audited={source_dual:.12g},"
        f"gap={abs(canonical - source_dual):.12g}]"
    )


def _reference_selection_fallback_detail(selection) -> str:
    reason = selection.secondary_objective_fallback_reason or "fallback"
    if not selection.fallback_recovery_attempted:
        return reason
    recovery = selection.fallback_recovery_failure_reason or "uncertified"
    return f"{reason}[pareto_recovery={recovery}]"


def solve_matpower_leaf_parametric_reference_cglp(
    *,
    scenario: str,
    y_reference: Sequence[int | float],
    reference_id: str,
    block_sizes: Sequence[int],
    bundle: MatpowerLeafParametricBundle,
) -> MatpowerCGLPResult:
    """Solve a reference CGLP from leaf optimal-face SOCP rows."""
    if not bundle.complete:
        raise ValueError(
            "leaf reference CGLP requires a complete PASS bundle"
        )
    region = product_simplex_region(block_sizes)
    selected: tuple[MatpowerPerspectiveRecourseCut, ...] = ()
    for record in bundle.cuts:
        matching = tuple(
            cut
            for cut in record.reference_cuts
            if cut.reference_id == reference_id
        )
        if len(matching) != 1:
            raise ValueError(
                "leaf reference CGLP requires one selected row per leaf"
            )
        selected += matching
    node_cuts = tuple(
        ScenarioNodeCut(
            leaf_id=f"{scenario}_leaf_{record.leaf_id}",
            coefficients=cut.coefficients,
            constant=cut.constant,
        )
        for record, cut in zip(bundle.cuts, selected)
    )
    node_regions = tuple(
        _leaf_parametric_first_stage_region(region, record)
        for record in bundle.cuts
    )
    return solve_matpower_local_cglp(
        scenario=scenario,
        y_current=y_reference,
        node_cuts=node_cuts,
        node_regions=node_regions,
    )


def solve_matpower_leaf_source_reference_pool(
    study: MatpowerPSTCase,
    tap_vector: Sequence[int],
    bundle: MatpowerLeafParametricBundle,
    selection_references: Sequence[tuple[str, Sequence[float]]],
    *,
    y_separation: Sequence[float] | None,
    scenario: str,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    separation_references: Sequence[tuple[str, Sequence[float]]] = (),
    reference_selection_order: ConicReferenceSelectionOrder = (
        "reference_dual_feasible"
    ),
    reference_linf_weight: float = 1e-6,
    max_wall_seconds: float | None = None,
) -> MatpowerLeafSourceReferencePool:
    """Build native-dual reference CGLPs on an inherited spatial partition.

    The leaf SOCPs stay anchored at ``tap_vector`` while their native conic
    dual feasible sets are exposed against product-simplex references.  The
    baseline source rows remain in the master, so a transfer row may either
    stay on the source-optimal face or trade source tightness for reference
    support.  Each selected family is combined over the inherited Kocuk
    partition by the ordinary Luo CGLP at its separation point.
    """
    if not bundle.complete:
        raise ValueError(
            "leaf source-reference pool requires a complete PASS bundle"
        )
    points = tuple(
        (
            reference_id,
            tuple(float(value) for value in reference),
        )
        for reference_id, reference in selection_references
    )
    if not points:
        raise ValueError("source-reference pool requires a reference point")
    reference_ids = tuple(reference_id for reference_id, _point in points)
    if (
        any(not isinstance(reference_id, str) or not reference_id.strip()
            for reference_id in reference_ids)
        or len(frozenset(reference_ids)) != len(reference_ids)
    ):
        raise ValueError("source-reference ids must be unique and nonempty")
    separations = tuple(separation_references)
    if separations and y_separation is not None:
        raise ValueError(
            "source-reference separations and common separation are exclusive"
        )
    separation_by_id = {
        reference_id: tuple(float(value) for value in point)
        for reference_id, point in separations
    }
    if separation_by_id:
        if (
            len(separation_by_id) != len(separations)
            or frozenset(separation_by_id) != frozenset(reference_ids)
        ):
            raise ValueError(
                "source-reference separations must match reference ids"
            )
        common_separation = None
    else:
        if y_separation is None:
            raise ValueError(
                "source-reference pool requires a separation point"
            )
        common_separation = tuple(float(value) for value in y_separation)
    start = time.perf_counter()
    strengthened = strengthen_matpower_leaf_partition_bundle(
        study,
        tap_vector,
        bundle,
        points,
        parametric_obbt_cuts=parametric_obbt_cuts,
        reference_selection_order=reference_selection_order,
        reference_linf_weight=reference_linf_weight,
        max_wall_seconds=max_wall_seconds,
    )
    rows: tuple[MatpowerLeafSourceReferenceCut, ...] = ()
    for reference_id, selection_reference in points:
        separation = separation_by_id.get(reference_id, common_separation)
        assert separation is not None
        row_start = time.perf_counter()
        failure_reasons: tuple[str, ...] = ()
        fallback_reasons: tuple[str, ...] = ()
        selected_row_count = 0
        for record in strengthened.cuts:
            matching = tuple(
                cut
                for cut in record.reference_cuts
                if cut.reference_id == reference_id
            )
            if len(matching) == 1:
                selected_row_count += 1
                continue
            recorded = tuple(
                reason
                for reason in record.reference_selection_failures
                if reason.startswith(f"{reference_id}:")
            )
            failure_reasons += recorded or (
                f"leaf_{record.leaf_id}:selection_unavailable",
            )
            continue
        for record in strengthened.cuts:
            fallback_reasons += tuple(
                reason
                for reason in record.reference_selection_fallbacks
                if reason.startswith(f"{reference_id}:")
            )

        cglp = None
        failure_reason = None
        if selected_row_count != len(strengthened.cuts):
            failure_reason = "SELECTION_FAILURE"
        else:
            try:
                cglp = solve_matpower_leaf_parametric_reference_cglp(
                    scenario=scenario,
                    y_reference=separation,
                    reference_id=reference_id,
                    block_sizes=study.selector_layout.block_sizes,
                    bundle=strengthened,
                )
            except ValueError:
                failure_reason = "CGLP_FAILURE"
        rows += (
            MatpowerLeafSourceReferenceCut(
                reference_id=reference_id,
                y_selection_reference=selection_reference,
                y_separation=separation,
                status=(
                    "PASS"
                    if failure_reason is None and not fallback_reasons
                    else "PARTIAL"
                ),
                cglp=cglp,
                selected_row_count=selected_row_count,
                selection_failure_count=(
                    len(strengthened.cuts) - selected_row_count
                ),
                wall_seconds=time.perf_counter() - row_start,
                failure_reason=failure_reason,
                selection_failure_reasons=failure_reasons,
                selection_fallback_count=len(fallback_reasons),
                selection_fallback_reasons=fallback_reasons,
            ),
        )

    time_limited = strengthened.reference_selection_time_limit_count > 0
    status = (
        "TIME_LIMIT"
        if time_limited
        else "PASS"
        if all(row.status == "PASS" for row in rows)
        else "PARTIAL"
    )
    return MatpowerLeafSourceReferencePool(
        status=status,
        rows=rows,
        source_anchor_leaf_solve_count=(
            strengthened.reference_selection_attempted_count // len(points)
        ),
        selection_attempted_count=(
            strengthened.reference_selection_attempted_count
        ),
        selection_failure_count=sum(
            row.selection_failure_count for row in rows
        ),
        time_limit_reached=time_limited,
        wall_seconds=time.perf_counter() - start,
        selection_fallback_count=sum(
            row.selection_fallback_count for row in rows
        ),
        selection_recovery_attempted_count=(
            strengthened.reference_selection_recovery_attempted_count
        ),
        selection_recovered_count=(
            strengthened.reference_selection_recovered_count
        ),
        selection_recovery_failure_count=(
            strengthened.reference_selection_recovery_failure_count
        ),
    )


def solve_matpower_leaf_partition_reference_pool(
    study: MatpowerPSTCase,
    bundle: MatpowerLeafParametricBundle,
    reference_points: Sequence[tuple[str, Sequence[float]]],
    *,
    scenario: str,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    artificial_penalty: float = 1e6,
    select_optimal_face: bool = True,
    max_wall_seconds: float | None = None,
) -> MatpowerLeafPartitionReferencePool:
    """Separate inherited Kocuk partitions at master reference points.

    Every leaf is re-solved as the same parameterized complete-recourse SOCP
    at the supplied reference.  No new spatial branch or AC solve is created.
    The existing partition and its globally valid feasibility regions are then
    aggregated by the ordinary Luo CGLP.
    """
    if not bundle.complete:
        raise ValueError(
            "leaf partition transfer requires a complete PASS bundle"
        )
    points = tuple(
        (
            reference_id,
            tuple(float(value) for value in reference),
        )
        for reference_id, reference in reference_points
    )
    if not points:
        raise ValueError("leaf partition transfer requires a reference point")
    reference_ids = tuple(reference_id for reference_id, _point in points)
    if (
        any(not isinstance(reference_id, str) or not reference_id.strip()
            for reference_id in reference_ids)
        or len(frozenset(reference_ids)) != len(reference_ids)
    ):
        raise ValueError("partition reference ids must be unique and nonempty")
    if any(not record.partition_bounds for record in bundle.cuts):
        raise ValueError("leaf partition descriptors are missing")
    wall_limit = normalise_perspective_time_limit(max_wall_seconds)
    start = time.perf_counter()
    deadline = None if wall_limit is None else start + wall_limit
    rows: tuple[MatpowerLeafPartitionReferenceCut, ...] = ()
    attempted = 0
    completed = 0
    baseline_failures = 0
    selection_failures = 0
    time_limited = False
    base_region = product_simplex_region(study.selector_layout.block_sizes)
    reusable_workspaces = [None] * len(bundle.cuts)
    model_build_count = 0
    reoptimization_count = 0
    solver_recovery_attempt_count = 0
    solver_recovered_cut_count = 0
    solver_recovery_failure_count = 0
    refinement_solve_count = 0
    refined_cut_count = 0

    for reference_id, reference in points:
        row_start = time.perf_counter()
        leaf_baselines: tuple[MatpowerPerspectiveRecourseCut, ...] = ()
        leaf_selected: tuple[MatpowerPerspectiveRecourseCut | None, ...] = ()
        selection_failure_reasons: tuple[str, ...] = ()
        failure_reason = None
        for record_index, record in enumerate(bundle.cuts):
            remaining = (
                deadline - time.perf_counter()
                if deadline is not None else None
            )
            if remaining is not None and remaining <= 0.0:
                time_limited = True
                failure_reason = "TIME_LIMIT"
                break
            active_pobbt = tuple(parametric_obbt_cuts)
            if record.local_parametric_obbt is not None:
                active_pobbt += record.local_parametric_obbt.cuts
            attempted += 1
            try:
                if select_optimal_face:
                    model_build_count += 1
                    reference_bundle = (
                        solve_matpower_perspective_reference_cuts(
                            study,
                            reference,
                            ((reference_id, reference),),
                            bounds=dict(record.partition_bounds),
                            parametric_obbt_cuts=active_pobbt,
                            cycle_mccormick_cuts=record.cycle_mccormick_cuts,
                            cycle_sdp_cuts=record.cycle_sdp_cuts,
                            artificial_penalty=artificial_penalty,
                            time_limit_seconds=remaining,
                        )[0]
                    )
                    baseline_cut = reference_bundle.baseline_cut
                    selected_cut = reference_bundle.selected_cut
                else:
                    workspace = reusable_workspaces[record_index]
                    if workspace is None:
                        workspace = (
                            build_matpower_perspective_complete_recourse_workspace(
                                study,
                                reference,
                                bounds=dict(record.partition_bounds),
                                parametric_obbt_cuts=active_pobbt,
                                cycle_mccormick_cuts=record.cycle_mccormick_cuts,
                                cycle_sdp_cuts=record.cycle_sdp_cuts,
                                artificial_penalty=artificial_penalty,
                            )
                        )
                        reusable_workspaces[record_index] = workspace
                        model_build_count += 1
                    reoptimization_count += 1
                    try:
                        baseline_cut = (
                            solve_matpower_perspective_complete_recourse_workspace(
                                workspace,
                                reference,
                                time_limit_seconds=remaining,
                            )
                        )
                    except PerspectiveTimeLimit:
                        raise
                    except (PerspectiveUserLimit, PerspectiveSolverFailure):
                        solver_recovery_attempt_count += 1
                        recovery_remaining = (
                            deadline - time.perf_counter()
                            if deadline is not None else None
                        )
                        if (
                            recovery_remaining is not None
                            and recovery_remaining <= 0.0
                        ):
                            raise PerspectiveTimeLimit(
                                "partition re-anchor wall budget expired"
                            )
                        model_build_count += 1
                        try:
                            baseline_cut = (
                                solve_matpower_perspective_complete_recourse_cut(
                                    study,
                                    reference,
                                    bounds=dict(record.partition_bounds),
                                    parametric_obbt_cuts=active_pobbt,
                                    cycle_mccormick_cuts=(
                                        record.cycle_mccormick_cuts
                                    ),
                                    cycle_sdp_cuts=record.cycle_sdp_cuts,
                                    artificial_penalty=artificial_penalty,
                                    time_limit_seconds=recovery_remaining,
                                )
                            )
                        except PerspectiveTimeLimit:
                            raise
                        except (PerspectiveUserLimit, PerspectiveSolverFailure):
                            solver_recovery_failure_count += 1
                            raise
                        solver_recovered_cut_count += 1
                    selected_cut = None
            except PerspectiveTimeLimit:
                time_limited = True
                failure_reason = "TIME_LIMIT"
                break
            except (PerspectiveUserLimit, PerspectiveSolverFailure):
                baseline_failures += 1
                failure_reason = "BASELINE_SOLVER_FAILURE"
                break
            certificate_reason = _partition_reference_cut_failure_reason(
                baseline_cut,
                reference,
            )
            if certificate_reason is not None and not select_optimal_face:
                for numerical_profile in LEAF_DUAL_REFINEMENT_PROFILES:
                    retry_remaining = (
                        deadline - time.perf_counter()
                        if deadline is not None else None
                    )
                    if (
                        retry_remaining is not None
                        and retry_remaining <= 0.0
                    ):
                        time_limited = True
                        failure_reason = "TIME_LIMIT"
                        break
                    refinement_solve_count += 1
                    reoptimization_count += 1
                    try:
                        candidate = (
                            solve_matpower_perspective_complete_recourse_workspace(
                                workspace,
                                reference,
                                time_limit_seconds=retry_remaining,
                                numerical_profile=numerical_profile,
                            )
                        )
                    except PerspectiveTimeLimit:
                        time_limited = True
                        failure_reason = "TIME_LIMIT"
                        break
                    except (PerspectiveUserLimit, PerspectiveSolverFailure):
                        continue
                    candidate_reason = _partition_reference_cut_failure_reason(
                        candidate,
                        reference,
                    )
                    if candidate_reason is None:
                        baseline_cut = candidate
                        certificate_reason = None
                        refined_cut_count += 1
                        break
                if time_limited:
                    break
                if certificate_reason is not None:
                    for numerical_profile in (
                        "default",
                        *LEAF_DUAL_REFINEMENT_PROFILES,
                    ):
                        retry_remaining = (
                            deadline - time.perf_counter()
                            if deadline is not None else None
                        )
                        if (
                            retry_remaining is not None
                            and retry_remaining <= 0.0
                        ):
                            time_limited = True
                            failure_reason = "TIME_LIMIT"
                            break
                        refinement_solve_count += 1
                        model_build_count += 1
                        try:
                            candidate = (
                                solve_matpower_perspective_complete_recourse_cut(
                                    study,
                                    reference,
                                    bounds=dict(record.partition_bounds),
                                    parametric_obbt_cuts=active_pobbt,
                                    cycle_mccormick_cuts=(
                                        record.cycle_mccormick_cuts
                                    ),
                                    cycle_sdp_cuts=record.cycle_sdp_cuts,
                                    artificial_penalty=artificial_penalty,
                                    time_limit_seconds=retry_remaining,
                                    numerical_profile=numerical_profile,
                                )
                            )
                        except PerspectiveTimeLimit:
                            time_limited = True
                            failure_reason = "TIME_LIMIT"
                            break
                        except (
                            PerspectiveUserLimit,
                            PerspectiveSolverFailure,
                        ):
                            continue
                        candidate_reason = (
                            _partition_reference_cut_failure_reason(
                                candidate,
                                reference,
                            )
                        )
                        if candidate_reason is None:
                            baseline_cut = candidate
                            certificate_reason = None
                            refined_cut_count += 1
                            break
                    if time_limited:
                        break
            if certificate_reason is not None:
                baseline_failures += 1
                failure_reason = (
                    f"BASELINE_CERTIFICATE_FAILURE:{certificate_reason}"
                )
                break
            if select_optimal_face and selected_cut is None:
                selection_failures += 1
                selection_failure_reasons += (
                    f"leaf_{record.leaf_id}:"
                    f"{reference_bundle.selection.failure_reason or 'unknown'}",
                )
            leaf_baselines += (baseline_cut,)
            leaf_selected += (selected_cut,)
            completed += 1

        cglp = None
        selected_cglp = None
        if failure_reason is None:
            node_cuts = tuple(
                ScenarioNodeCut(
                    leaf_id=f"{scenario}_leaf_{record.leaf_id}",
                    coefficients=cut.coefficients,
                    constant=cut.constant,
                )
                for record, cut in zip(bundle.cuts, leaf_baselines)
            )
            node_regions = tuple(
                _leaf_parametric_first_stage_region(base_region, record)
                for record in bundle.cuts
            )
            try:
                cglp = solve_matpower_local_cglp(
                    scenario=scenario,
                    y_current=reference,
                    node_cuts=node_cuts,
                    node_regions=node_regions,
                )
            except ValueError:
                failure_reason = "CGLP_FAILURE"
            if select_optimal_face and cglp is not None and all(
                cut is not None for cut in leaf_selected
            ):
                selected_node_cuts = tuple(
                    ScenarioNodeCut(
                        leaf_id=f"{scenario}_leaf_{record.leaf_id}",
                        coefficients=cut.coefficients,
                        constant=cut.constant,
                    )
                    for record, cut in zip(bundle.cuts, leaf_selected)
                    if cut is not None
                )
                try:
                    selected_cglp = solve_matpower_local_cglp(
                        scenario=scenario,
                        y_current=reference,
                        node_cuts=selected_node_cuts,
                        node_regions=node_regions,
                    )
                except ValueError:
                    selected_cglp = None
        rows += (
            MatpowerLeafPartitionReferenceCut(
                reference_id=reference_id,
                y_reference=reference,
                status="PASS" if failure_reason is None else "PARTIAL",
                cglp=cglp,
                selected_cglp=selected_cglp,
                leaf_baseline_cuts=leaf_baselines,
                leaf_selected_cuts=leaf_selected,
                selected_row_count=sum(
                    cut is not None for cut in leaf_selected
                ),
                selection_failure_count=(
                    sum(cut is None for cut in leaf_selected)
                    if select_optimal_face else 0
                ),
                wall_seconds=time.perf_counter() - row_start,
                failure_reason=failure_reason,
                selection_failure_reasons=selection_failure_reasons,
            ),
        )
        if time_limited:
            break

    status = (
        "TIME_LIMIT"
        if time_limited
        else "PASS"
        if len(rows) == len(points) and all(row.status == "PASS" for row in rows)
        else "PARTIAL"
    )
    return MatpowerLeafPartitionReferencePool(
        status=status,
        rows=rows,
        attempted_leaf_solve_count=attempted,
        completed_leaf_solve_count=completed,
        baseline_failure_count=baseline_failures,
        selection_failure_count=selection_failures,
        time_limit_reached=time_limited,
        wall_seconds=time.perf_counter() - start,
        model_build_count=model_build_count,
        reoptimization_count=reoptimization_count,
        solver_recovery_attempt_count=solver_recovery_attempt_count,
        solver_recovered_cut_count=solver_recovered_cut_count,
        solver_recovery_failure_count=solver_recovery_failure_count,
        refinement_solve_count=refinement_solve_count,
        refined_cut_count=refined_cut_count,
    )


def _solve_leaf_parametric_recourse_cut(
    study,
    anchor,
    *,
    leaf,
    bounds,
    parametric_obbt_cuts,
    cycle_mccormick_cuts,
    cycle_sdp_cuts,
    artificial_penalty,
    time_limit_seconds,
    numerical_profile="default",
    force_complete_recourse=False,
):
    common = {
        "bounds": bounds,
        "parametric_obbt_cuts": parametric_obbt_cuts,
        "cycle_mccormick_cuts": cycle_mccormick_cuts,
        "cycle_sdp_cuts": cycle_sdp_cuts,
        "time_limit_seconds": time_limit_seconds,
        "numerical_profile": numerical_profile,
    }
    if (
        force_complete_recourse
        or leaf.node.solver_status in CERTIFIED_INFEASIBLE_STATUSES
    ):
        return solve_matpower_perspective_complete_recourse_cut(
            study,
            anchor,
            artificial_penalty=artificial_penalty,
            **common,
        )
    return solve_matpower_perspective_recourse_cut(
        study,
        anchor,
        **common,
    )


def _recover_leaf_parametric_recourse_cut(
    study,
    anchor,
    *,
    leaf,
    parametric_obbt_cuts,
    cycle_mccormick_cuts,
    cycle_sdp_cuts,
    artificial_penalty,
    deadline,
    outer_deadline,
    force_complete_recourse,
):
    attempts = 0
    failures = 0
    for numerical_profile in LEAF_SOLVER_RECOVERY_PROFILES:
        remaining = deadline - time.perf_counter()
        if outer_deadline is not None:
            remaining = min(remaining, outer_deadline - time.perf_counter())
        if remaining <= 0.0:
            return None, attempts, failures, True
        attempts += 1
        try:
            cut = _solve_leaf_parametric_recourse_cut(
                study,
                anchor,
                leaf=leaf,
                bounds=leaf.bounds,
                parametric_obbt_cuts=parametric_obbt_cuts,
                cycle_mccormick_cuts=cycle_mccormick_cuts,
                cycle_sdp_cuts=cycle_sdp_cuts,
                artificial_penalty=artificial_penalty,
                time_limit_seconds=remaining,
                numerical_profile=numerical_profile,
                force_complete_recourse=force_complete_recourse,
            )
        except PerspectiveTimeLimit:
            return None, attempts, failures, True
        except (PerspectiveUserLimit, PerspectiveSolverFailure):
            failures += 1
            continue
        return cut, attempts, failures, False
    return None, attempts, failures, False


def _leaf_parametric_first_stage_region(
    base: FirstStageRegion,
    record: MatpowerLeafParametricCut,
) -> FirstStageRegion:
    cut = record.feasibility_cut
    if cut is None:
        return base
    # phi(y) <= rho*(y), so every physically feasible point in this leaf has
    # phi(y) <= 0.  FirstStageRegion uses the convention F y >= a.
    return FirstStageRegion(
        base.f_matrix
        + (tuple(-coefficient for coefficient in cut.coefficients),),
        base.a_vector + (float(cut.constant),),
    )


def _leaf_local_parametric_obbt_cut_is_usable(
    leaf,
    target,
    cut,
    anchor,
) -> bool:
    if (
        cut.variable_name != target.variable_name
        or cut.sense != target.sense
        or len(cut.bound_coefficients) != len(anchor)
        or len(cut.r_coefficients) != len(anchor)
        or not math.isfinite(cut.bound_constant)
        or not math.isfinite(cut.rhs)
        or any(not math.isfinite(value) for value in cut.bound_coefficients)
        or any(not math.isfinite(value) for value in cut.q_coefficients)
    ):
        return False
    value = cut.bound_value(anchor)
    if not math.isfinite(value):
        return False
    # The fixed-tap row ranks targets only; retained valid cycle cuts can make
    # the all-y local model strictly tighter than that earlier OBBT solve.
    old_lower, old_upper = leaf.bounds[target.variable_name]
    if target.sense == "lower":
        return value > old_lower + LEAF_LOCAL_POBBT_IMPROVEMENT_TOLERANCE
    return value < old_upper - LEAF_LOCAL_POBBT_IMPROVEMENT_TOLERANCE


def _normalise_local_parametric_obbt_target_limit(value) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(
            "local parametric OBBT target limit must be a nonnegative integer"
        )
    return value


def _normalise_local_parametric_obbt_wall_fraction(value) -> float:
    if isinstance(value, bool):
        raise ValueError(
            "local parametric OBBT wall fraction must be in [0, 1)"
        )
    try:
        fraction = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "local parametric OBBT wall fraction must be in [0, 1)"
        ) from exc
    if not math.isfinite(fraction) or fraction < 0.0 or fraction >= 1.0:
        raise ValueError(
            "local parametric OBBT wall fraction must be in [0, 1)"
        )
    return fraction


def _normalise_local_parametric_obbt_wall_limit(value) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError(
            "local parametric OBBT wall limit must be finite and nonnegative"
        )
    try:
        wall_limit = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "local parametric OBBT wall limit must be finite and nonnegative"
        ) from exc
    if not math.isfinite(wall_limit) or wall_limit < 0.0:
        raise ValueError(
            "local parametric OBBT wall limit must be finite and nonnegative"
        )
    return wall_limit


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


def _prefer_feasibility_refinement(
    current,
    current_reason,
    candidate,
    candidate_reason,
    anchor,
) -> bool:
    if candidate_reason is None:
        return True
    if current_reason == "dual_objective_gap":
        if candidate_reason == "anchor_not_excluded":
            return True
        if candidate_reason == "dual_objective_gap":
            return _dual_gap_violation_score(candidate) < _dual_gap_violation_score(
                current
            )
    if (
        current_reason == "anchor_not_excluded"
        and candidate_reason == "anchor_not_excluded"
    ):
        return candidate.value(anchor) > current.value(anchor)
    return False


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


def _partition_reference_cut_failure_reason(cut, reference) -> str | None:
    anchor = tuple(float(value) for value in reference)
    if cut.solver_status not in SOLVED_STATUSES:
        return "solver_status"
    if len(cut.coefficients) != len(anchor) or tuple(cut.anchor) != anchor:
        return "anchor_mismatch"
    anchor_value = cut.value(anchor)
    if (
        not math.isfinite(cut.constant)
        or any(not math.isfinite(value) for value in cut.coefficients)
        or not math.isfinite(cut.primal_objective)
        or not math.isfinite(cut.dual_objective)
        or not math.isfinite(cut.dual_objective_gap)
        or not math.isfinite(cut.dual_relative_gap)
        or not math.isfinite(anchor_value)
    ):
        return "nonfinite_certificate"
    if not _dual_gap_is_acceptable(cut):
        return "dual_objective_gap"
    if anchor_value > cut.primal_objective + 1e-6 * max(
        1.0,
        abs(anchor_value),
        abs(cut.primal_objective),
    ):
        return "anchor_dual_dominance"
    return None


def _leaf_feasibility_cut_failure_reason(
    study,
    leaf,
    cut,
    anchor,
) -> str | None:
    width = study.selector_layout.width
    if leaf.node.solver_status not in CERTIFIED_INFEASIBLE_STATUSES:
        return "unexpected_fixed_node_status"
    if cut.solver_status not in SOLVED_STATUSES:
        return "solver_status"
    if len(cut.coefficients) != width:
        return "selector_width"
    if tuple(cut.anchor) != tuple(float(value) for value in anchor):
        return "anchor_mismatch"
    anchor_value = cut.value(anchor)
    if (
        not math.isfinite(cut.constant)
        or any(not math.isfinite(value) for value in cut.coefficients)
        or not math.isfinite(cut.primal_slack)
        or not math.isfinite(cut.dual_objective)
        or not math.isfinite(cut.dual_objective_gap)
        or not math.isfinite(cut.dual_relative_gap)
        or not math.isfinite(anchor_value)
    ):
        return "nonfinite_certificate"
    if not _dual_gap_is_acceptable(cut):
        return "dual_objective_gap"
    if anchor_value > cut.primal_slack + 1e-6 * max(
        1.0,
        abs(cut.primal_slack),
    ):
        return "selected_dual_dominance"
    if (
        cut.primal_slack > LEAF_FEASIBILITY_ANCHOR_MARGIN_TOLERANCE
        and anchor_value <= LEAF_FEASIBILITY_ANCHOR_MARGIN_TOLERANCE
    ):
        return "anchor_not_excluded"
    return None


def _dual_gap_is_acceptable(cut) -> bool:
    return (
        cut.dual_objective_gap <= LEAF_DUAL_ABSOLUTE_GAP_TOLERANCE
        or cut.dual_relative_gap <= LEAF_DUAL_RELATIVE_GAP_TOLERANCE
    )
