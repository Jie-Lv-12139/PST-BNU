from __future__ import annotations

import math
import time
from dataclasses import dataclass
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
    solve_matpower_perspective_complete_recourse_cut,
    solve_matpower_perspective_feasibility_cut,
    solve_matpower_perspective_obbt_cut,
    solve_matpower_perspective_recourse_cut,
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
        fixed_node_infeasible = (
            leaf.node.solver_status in CERTIFIED_INFEASIBLE_STATUSES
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
            if feasibility_reason == "dual_objective_gap":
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
                    if candidate_reason is None or (
                        candidate_reason == "dual_objective_gap"
                        and _dual_gap_violation_score(candidate)
                        < _dual_gap_violation_score(feasibility_cut)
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
