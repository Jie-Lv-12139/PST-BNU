from __future__ import annotations

import heapq
import math
import time
from dataclasses import dataclass, replace
from typing import Literal, Sequence

from cvxpy.error import SolverError

from .matpower_acopf import (
    MatpowerACOPFSolveOptions,
    MatpowerACOPFResult,
    MatpowerACOPFWarmStart,
    build_unsolved_matpower_acopf_result,
    solve_fixed_tap_acopf,
)
from .matpower_kocuk import (
    CERTIFIED_INFEASIBLE_STATUSES,
    CERTIFIED_NODE_STATUSES,
    MatpowerKocukCutLoopResult,
    MatpowerKocukNodeResult,
    SOLVED_STATUSES,
    build_matpower_kocuk_unsolved_result,
    build_matpower_root_bounds,
    solve_matpower_kocuk_root_cut_loop,
)
from .matpower_network import MatpowerPSTCase
from .matpower_obbt import MatpowerOBBTResult, solve_matpower_obbt_bounds
from .parametric_obbt import ParametricOBBTCut
from .ring_cycle_mccormick import RingCycleMcCormickCut
from .ring_cycle_sdp import RingCycleSDPCut
from .spatial_branching import Bounds
from .spatial_tree import SpatialTreeCertificate, SpatialTreeLeaf, certify_box_partition

NODE_OBBT_WALL_FRACTION = 0.25


@dataclass(frozen=True)
class MatpowerSpatialNodeTrace:
    node_id: int
    depth: int
    lower_bound: float
    max_angle_residual: float
    branch_variable: str
    split_value: float


@dataclass(frozen=True)
class MatpowerSpatialLeaf:
    leaf_id: int
    depth: int
    bounds: Bounds
    node: MatpowerKocukNodeResult
    termination: str
    cycle_mccormick_cuts: tuple[RingCycleMcCormickCut, ...] = ()
    cycle_discretized_mccormick_cuts: tuple[RingCycleMcCormickCut, ...] = ()
    cycle_sdp_cuts: tuple[RingCycleSDPCut, ...] = ()
    fixed_tap_obbt: MatpowerOBBTResult | None = None


@dataclass(frozen=True)
class MatpowerFixedTapSpatialBNBResult:
    status: str
    tap_vector: tuple[int, ...]
    upper_bound: float
    lower_bound: float
    absolute_gap: float
    relative_gap: float
    solved_nodes: int
    leaves: tuple[MatpowerSpatialLeaf, ...]
    traces: tuple[MatpowerSpatialNodeTrace, ...]
    coverage: SpatialTreeCertificate
    ac_result: MatpowerACOPFResult
    kocuk_callback_policy: bool
    obbt_problem_count: int
    obbt_improved_bound_count: int
    dual_obbt_improved_bound_count: int
    cycle_cut_count: int
    edge_minor_cut_count: int
    angle_envelope_count: int
    dual_backed_leaf_count: int
    certified_infeasible_leaf_count: int
    missing_dual_leaf_count: int
    max_dual_objective_gap: float
    parametric_obbt_cut_count: int
    obbt_solver_failure_count: int = 0
    obbt_model_build_count: int = 0
    obbt_native_reoptimization_count: int = 0
    min_cycle_sdp_eigenvalue: float = float("inf")
    cycle_mccormick_cut_count: int = 0
    cycle_discretized_mccormick_cut_count: int = 0
    cycle_sdp_cut_count: int = 0
    wall_seconds: float = 0.0
    wall_time_limit_seconds: float | None = None
    time_limit_reached: bool = False
    root_node: MatpowerKocukNodeResult | None = None
    root_obbt_problem_count: int = 0
    root_cycle_cut_count: int = 0
    root_obbt_solver_failure_count: int = 0
    root_obbt_model_build_count: int = 0
    root_obbt_native_reoptimization_count: int = 0
    root_phase_wall_seconds: float = 0.0
    branch_phase_wall_seconds: float = 0.0
    continuation_wall_fraction: float | None = None
    continuation_budget_reached: bool = False
    cycle_sdp_solver_error_count: int = 0
    cycle_sdp_skipped_cycle_count: int = 0
    root_cycle_sdp_solver_error_count: int = 0
    root_cycle_sdp_skipped_cycle_count: int = 0
    kocuk_solver_attempt_count: int = 0
    kocuk_solver_recovered_solve_count: int = 0
    kocuk_solver_exhausted_recovery_count: int = 0


@dataclass(frozen=True)
class MatpowerFixedTapRootCertificate:
    """Strict fixed-tap root-relaxation certificate without an AC solve.

    ``CERTIFIED_INFEASIBLE`` is the only status that may support a discrete
    feasibility conflict. ``RELAXATION_FEASIBLE`` merely means that the root
    relaxation did not prove infeasibility; it is not an AC-feasibility claim.
    """

    status: str
    tap_vector: tuple[int, ...]
    solver_status: str
    lower_bound: float
    wall_seconds: float
    wall_time_limit_seconds: float | None
    time_limit_reached: bool
    kocuk_callback_policy: bool
    parametric_obbt_cut_count: int
    obbt_problem_count: int
    obbt_improved_bound_count: int
    dual_obbt_improved_bound_count: int
    obbt_solver_failure_count: int
    obbt_model_build_count: int
    obbt_native_reoptimization_count: int
    cycle_mccormick_cut_count: int
    cycle_discretized_mccormick_cut_count: int
    cycle_sdp_cut_count: int
    cycle_sdp_solver_error_count: int
    cycle_sdp_skipped_cycle_count: int
    edge_minor_cut_count: int
    angle_envelope_count: int
    min_cycle_sdp_eigenvalue: float
    root_node: MatpowerKocukNodeResult
    kocuk_solver_attempt_count: int = 0
    kocuk_solver_recovered_solve_count: int = 0
    kocuk_solver_exhausted_recovery_count: int = 0


@dataclass(frozen=True)
class _NodeSolve:
    node: MatpowerKocukNodeResult
    loop: MatpowerKocukCutLoopResult
    obbt: MatpowerOBBTResult | None


def solve_matpower_fixed_tap_root_certificate(
    study: MatpowerPSTCase,
    tap_vector: Sequence[int],
    *,
    root_bounds: Bounds | None = None,
    use_kocuk_callback_policy: bool = True,
    use_obbt_bound_tightening: bool = False,
    use_obbt_dual_improvement: bool = False,
    use_edge_minor_cuts: bool = False,
    use_angle_envelopes: bool = False,
    use_cycle_mccormick: bool = False,
    use_cycle_discretized_mccormick: bool = False,
    use_cycle_sdp: bool = False,
    max_cut_rounds: int = 8,
    cut_tolerance: float = 1e-7,
    solver_name: str = "CLARABEL",
    obbt_solver_name: str = "CLARABEL",
    obbt_solver_threads: int = 1,
    parametric_obbt_cuts: tuple[ParametricOBBTCut, ...] = (),
    max_wall_seconds: float | None = None,
    thermal_limit_model: Literal[
        "apparent_power", "active_power"
    ] = "apparent_power",
) -> MatpowerFixedTapRootCertificate:
    """Solve only the strong fixed-tap Kocuk root relaxation.

    This intentionally omits original-AC recovery and spatial continuation so
    that a family of discrete completions can be checked without importing AC
    feasibility or incumbent information into the first-stage master.
    """

    wall_limit = _normalise_wall_limit(max_wall_seconds)
    start = time.perf_counter()
    taps = study.validate_tap_vector(tap_vector)
    root = dict(root_bounds or build_matpower_root_bounds(study))
    if use_kocuk_callback_policy:
        use_obbt_bound_tightening = True
        use_obbt_dual_improvement = True
        use_edge_minor_cuts = True
        use_angle_envelopes = True
        use_cycle_mccormick = True
        use_cycle_discretized_mccormick = True
        use_cycle_sdp = True
    solve = _solve_node(
        study,
        taps,
        root,
        use_obbt_bound_tightening=use_obbt_bound_tightening,
        use_obbt_dual_improvement=use_obbt_dual_improvement,
        use_edge_minor_cuts=use_edge_minor_cuts,
        use_angle_envelopes=use_angle_envelopes,
        use_cycle_mccormick=use_cycle_mccormick,
        use_cycle_discretized_mccormick=use_cycle_discretized_mccormick,
        use_cycle_sdp=use_cycle_sdp,
        max_cut_rounds=max_cut_rounds,
        cut_tolerance=cut_tolerance,
        solver_name=solver_name,
        obbt_solver_name=obbt_solver_name,
        obbt_solver_threads=obbt_solver_threads,
        parametric_obbt_cuts=parametric_obbt_cuts,
        obbt_branch_indices=None,
        cycle_branch_indices=None,
        initial_cycle_mccormick_cuts=(),
        initial_cycle_discretized_mccormick_cuts=(),
        initial_cycle_sdp_cuts=(),
        cut_id_namespace="fixed_tap_root_certificate",
        max_wall_seconds=wall_limit,
        thermal_limit_model=thermal_limit_model,
    )
    solver_status = str(solve.node.solver_status)
    timed_out = _node_time_limit(solve)
    status = (
        "CERTIFIED_INFEASIBLE"
        if solver_status in CERTIFIED_INFEASIBLE_STATUSES
        else "RELAXATION_FEASIBLE"
        if solver_status in SOLVED_STATUSES
        else "TIME_LIMIT"
        if timed_out
        else "UNPROVEN"
    )
    metrics = _metrics_from_solve(solve)
    return MatpowerFixedTapRootCertificate(
        status=status,
        tap_vector=taps,
        solver_status=solver_status,
        lower_bound=float(solve.node.lower_bound),
        wall_seconds=time.perf_counter() - start,
        wall_time_limit_seconds=wall_limit,
        time_limit_reached=timed_out,
        kocuk_callback_policy=use_kocuk_callback_policy,
        parametric_obbt_cut_count=len(parametric_obbt_cuts),
        obbt_problem_count=metrics[0],
        obbt_improved_bound_count=metrics[1],
        dual_obbt_improved_bound_count=metrics[2],
        obbt_solver_failure_count=metrics[8],
        obbt_model_build_count=metrics[11],
        obbt_native_reoptimization_count=metrics[12],
        cycle_mccormick_cut_count=metrics[3],
        cycle_discretized_mccormick_cut_count=metrics[4],
        cycle_sdp_cut_count=metrics[5],
        cycle_sdp_solver_error_count=metrics[9],
        cycle_sdp_skipped_cycle_count=metrics[10],
        edge_minor_cut_count=metrics[6],
        angle_envelope_count=metrics[7],
        min_cycle_sdp_eigenvalue=metrics[16],
        root_node=solve.node,
        kocuk_solver_attempt_count=metrics[13],
        kocuk_solver_recovered_solve_count=metrics[14],
        kocuk_solver_exhausted_recovery_count=metrics[15],
    )


def solve_matpower_fixed_tap_spatial_bnb(
    study: MatpowerPSTCase,
    tap_vector: Sequence[int],
    *,
    root_bounds: Bounds | None = None,
    relative_gap_tolerance: float = 1e-4,
    angle_tolerance: float = 1e-5,
    max_nodes: int | None = 255,
    min_solved_nodes: int = 1,
    use_kocuk_callback_policy: bool = True,
    use_obbt_bound_tightening: bool = False,
    use_obbt_dual_improvement: bool = False,
    use_edge_minor_cuts: bool = False,
    use_angle_envelopes: bool = False,
    use_cycle_mccormick: bool = False,
    use_cycle_discretized_mccormick: bool = False,
    use_cycle_sdp: bool = False,
    max_cut_rounds: int = 8,
    cut_tolerance: float = 1e-7,
    ac_time_limit_seconds: float = 300.0,
    ac_solve_options: MatpowerACOPFSolveOptions | None = None,
    ac_warm_start: MatpowerACOPFWarmStart | None = None,
    solver_name: str = "CLARABEL",
    obbt_solver_name: str = "CLARABEL",
    obbt_solver_threads: int = 1,
    parametric_obbt_cuts: tuple[ParametricOBBTCut, ...] = (),
    max_wall_seconds: float | None = None,
    continuation_wall_fraction: float | None = None,
    thermal_limit_model: Literal[
        "apparent_power", "active_power"
    ] = "apparent_power",
) -> MatpowerFixedTapSpatialBNBResult:
    if relative_gap_tolerance < 0.0 or angle_tolerance < 0.0:
        raise ValueError("spatial tolerances must be nonnegative")
    if min_solved_nodes < 1:
        raise ValueError("min_solved_nodes must be positive")
    if thermal_limit_model not in {"apparent_power", "active_power"}:
        raise ValueError(
            "spatial thermal limit model must be apparent_power or active_power"
        )
    if ac_warm_start is not None and not isinstance(
        ac_warm_start,
        MatpowerACOPFWarmStart,
    ):
        raise ValueError("AC warm start must use MatpowerACOPFWarmStart")
    wall_limit = _normalise_wall_limit(max_wall_seconds)
    continuation_fraction = _normalise_continuation_wall_fraction(
        continuation_wall_fraction
    )
    start = time.perf_counter()
    deadline = start + wall_limit if wall_limit is not None else None
    taps = study.validate_tap_vector(tap_vector)
    root = dict(root_bounds or build_matpower_root_bounds(study))
    if use_kocuk_callback_policy:
        use_obbt_bound_tightening = True
        use_obbt_dual_improvement = True
        use_edge_minor_cuts = True
        use_angle_envelopes = True
        use_cycle_mccormick = True
        use_cycle_discretized_mccormick = True
        use_cycle_sdp = True
    remaining = _remaining_seconds(deadline)
    if remaining is not None and remaining <= 0.0:
        return _expired_spatial_result(
            study,
            taps,
            root,
            build_unsolved_matpower_acopf_result(study, taps),
            use_kocuk_callback_policy,
            len(parametric_obbt_cuts),
            start,
            wall_limit,
            solver_name,
        )
    root_solve = _solve_node(
        study,
        taps,
        root,
        use_obbt_bound_tightening=use_obbt_bound_tightening,
        use_obbt_dual_improvement=use_obbt_dual_improvement,
        use_edge_minor_cuts=use_edge_minor_cuts,
        use_angle_envelopes=use_angle_envelopes,
        use_cycle_mccormick=use_cycle_mccormick,
        use_cycle_discretized_mccormick=use_cycle_discretized_mccormick,
        use_cycle_sdp=use_cycle_sdp,
        max_cut_rounds=max_cut_rounds,
        cut_tolerance=cut_tolerance,
        solver_name=solver_name,
        obbt_solver_name=obbt_solver_name,
        obbt_solver_threads=obbt_solver_threads,
        parametric_obbt_cuts=parametric_obbt_cuts,
        obbt_branch_indices=None,
        cycle_branch_indices=None,
        initial_cycle_mccormick_cuts=(),
        initial_cycle_discretized_mccormick_cuts=(),
        initial_cycle_sdp_cuts=(),
        cut_id_namespace="node_root",
        max_wall_seconds=remaining,
        thermal_limit_model=thermal_limit_model,
    )
    remaining = _remaining_seconds(deadline)
    if root_solve.node.solver_status in CERTIFIED_INFEASIBLE_STATUSES:
        ac_result = build_unsolved_matpower_acopf_result(
            study,
            taps,
            status="INFEASIBLE",
        )
    elif remaining is not None and remaining <= 0.0:
        ac_result = build_unsolved_matpower_acopf_result(study, taps)
    else:
        ac_result = solve_fixed_tap_acopf(
            study,
            taps,
            time_limit_seconds=_ac_budget(
                ac_time_limit_seconds,
                remaining,
            ),
            solve_options=(
                ac_solve_options
                if ac_solve_options is not None
                else MatpowerACOPFSolveOptions(
                    thermal_limit_model=thermal_limit_model
                )
            ),
            warm_start=(
                ac_warm_start
                if ac_warm_start is not None
                else _ac_warm_start(root_solve.node, study)
            ),
        )
    upper_bound = ac_result.objective
    root_phase_wall_seconds = time.perf_counter() - start
    continuation_deadline = deadline
    if continuation_fraction is not None and deadline is not None:
        now = time.perf_counter()
        remaining_after_root = max(0.0, deadline - now)
        continuation_deadline = now + (
            continuation_fraction * remaining_after_root
        )
    root_leaf = MatpowerSpatialLeaf(
        0,
        0,
        root,
        root_solve.node,
        "open",
        getattr(root_solve.loop, "active_cycle_mccormick_cuts", ()),
        getattr(root_solve.loop, "active_cycle_discretized_mccormick_cuts", ()),
        getattr(root_solve.loop, "active_cycle_sdp_cuts", ()),
        root_solve.obbt,
    )
    heap: list[tuple[float, int, MatpowerSpatialLeaf]] = [
        (root_solve.node.lower_bound, 0, root_leaf)
    ]
    terminal: tuple[MatpowerSpatialLeaf, ...] = ()
    traces: tuple[MatpowerSpatialNodeTrace, ...] = ()
    solved_nodes = 1
    counter = 0
    metrics = _metrics_from_solve(root_solve)
    budget_stopped = False

    while heap:
        frontier = terminal + tuple(item[2] for item in heap)
        if _deadline_reached(deadline):
            leaves = tuple(
                _with_termination(leaf, "time_limit") for leaf in frontier
            )
            return _result(
                "TIME_LIMIT", study, taps, upper_bound, solved_nodes, root,
                leaves, traces, ac_result, use_kocuk_callback_policy, metrics,
                len(parametric_obbt_cuts), start, wall_limit, True,
                root_solve=root_solve,
                root_phase_wall_seconds=root_phase_wall_seconds,
                continuation_wall_fraction=continuation_fraction,
            )
        if _deadline_reached(continuation_deadline):
            leaves = tuple(
                _with_termination(leaf, "continuation_budget")
                for leaf in frontier
            )
            return _result(
                "CONTINUATION_BUDGET", study, taps, upper_bound,
                solved_nodes, root, leaves, traces, ac_result,
                use_kocuk_callback_policy, metrics,
                len(parametric_obbt_cuts), start, wall_limit, False,
                root_solve=root_solve,
                root_phase_wall_seconds=root_phase_wall_seconds,
                continuation_wall_fraction=continuation_fraction,
                continuation_budget_reached=True,
            )

        lower_bound = _global_lower_bound(frontier)
        if _gap_closed(
            upper_bound,
            lower_bound,
            relative_gap_tolerance,
        ) and solved_nodes >= min_solved_nodes:
            leaves = tuple(
                MatpowerSpatialLeaf(
                    leaf.leaf_id,
                    leaf.depth,
                    leaf.bounds,
                    leaf.node,
                    "gap",
                    leaf.cycle_mccormick_cuts,
                    leaf.cycle_discretized_mccormick_cuts,
                    leaf.cycle_sdp_cuts,
                    leaf.fixed_tap_obbt,
                )
                for leaf in frontier
            )
            return _result(
                "PASS", study, taps, upper_bound, solved_nodes, root,
                leaves, traces, ac_result, use_kocuk_callback_policy, metrics,
                len(parametric_obbt_cuts), start, wall_limit, False,
                root_solve=root_solve,
                root_phase_wall_seconds=root_phase_wall_seconds,
                continuation_wall_fraction=continuation_fraction,
            )

        _bound, _order, leaf = heapq.heappop(heap)
        if leaf.node.solver_status in CERTIFIED_INFEASIBLE_STATUSES:
            terminal += (_with_termination(leaf, "infeasible"),)
            continue
        if leaf.node.solver_status not in SOLVED_STATUSES:
            timed_out = _node_time_limit(root_solve) if leaf.leaf_id == 0 else False
            budget_stopped = budget_stopped or timed_out
            terminal += (
                _with_termination(
                    leaf,
                    "time_limit" if timed_out else "solver_status",
                ),
            )
            continue
        if (
            leaf.node.lower_bound >= upper_bound - 1e-7
            and solved_nodes >= min_solved_nodes
        ):
            terminal += (_with_termination(leaf, "bound"),)
            continue
        effective_parent_bounds = (
            leaf.fixed_tap_obbt.bounds
            if leaf.fixed_tap_obbt is not None
            else leaf.bounds
        )
        branch = _branch_variable(leaf.node, effective_parent_bounds)
        node_budget_hit = max_nodes is not None and solved_nodes + 2 > max_nodes
        if (
            branch is None
            or node_budget_hit
        ):
            termination = "node_limit" if node_budget_hit else "no_branch_variable"
            terminal += (_with_termination(leaf, termination),)
            continue

        variable, split_value = branch
        local_obbt_branch_indices = _local_obbt_branch_indices(study, variable)
        child_solves: tuple[tuple[Bounds, _NodeSolve], ...] = ()
        coverage_split_bounds = _split_bounds(
            leaf.bounds, variable, split_value
        )
        solve_split_bounds = _split_bounds(
            effective_parent_bounds, variable, split_value
        )
        child_pairs = tuple(zip(coverage_split_bounds, solve_split_bounds))
        branch_timed_out = False
        branch_solver_failed = False
        for child_index, (coverage_bounds, solve_bounds) in enumerate(
            child_pairs
        ):
            remaining = _remaining_seconds(continuation_deadline)
            if remaining is not None and remaining <= 0.0:
                branch_timed_out = True
                break
            child_budget = (
                remaining / (len(child_pairs) - child_index)
                if remaining is not None
                else None
            )
            try:
                child = _solve_node(
                    study,
                    taps,
                    solve_bounds,
                    use_obbt_bound_tightening=use_obbt_bound_tightening,
                    use_obbt_dual_improvement=use_obbt_dual_improvement,
                    use_edge_minor_cuts=use_edge_minor_cuts,
                    use_angle_envelopes=use_angle_envelopes,
                    use_cycle_mccormick=use_cycle_mccormick,
                    use_cycle_discretized_mccormick=(
                        use_cycle_discretized_mccormick
                    ),
                    use_cycle_sdp=use_cycle_sdp,
                    max_cut_rounds=max_cut_rounds,
                    cut_tolerance=cut_tolerance,
                    solver_name=solver_name,
                    obbt_solver_name=obbt_solver_name,
                    obbt_solver_threads=obbt_solver_threads,
                    parametric_obbt_cuts=parametric_obbt_cuts,
                    obbt_branch_indices=local_obbt_branch_indices,
                    cycle_branch_indices=(
                        int(variable.rsplit("_", 1)[1]),
                    ),
                    initial_cycle_mccormick_cuts=(
                        leaf.cycle_mccormick_cuts
                    ),
                    initial_cycle_discretized_mccormick_cuts=(
                        leaf.cycle_discretized_mccormick_cuts
                    ),
                    initial_cycle_sdp_cuts=leaf.cycle_sdp_cuts,
                    cut_id_namespace=(
                        f"node_{leaf.leaf_id}_child_{child_index}"
                    ),
                    max_wall_seconds=child_budget,
                    thermal_limit_model=thermal_limit_model,
                )
            except SolverError:
                branch_solver_failed = True
                break
            if child.node.solver_status not in CERTIFIED_NODE_STATUSES:
                branch_timed_out = (
                    _node_time_limit(child)
                    or _deadline_reached(continuation_deadline)
                )
                branch_solver_failed = not branch_timed_out
                break
            if (
                child.node.solver_status in SOLVED_STATUSES
                and not math.isfinite(child.node.lower_bound)
            ):
                branch_timed_out = (
                    _node_time_limit(child)
                    or _deadline_reached(continuation_deadline)
                )
                branch_solver_failed = not branch_timed_out
                break
            if (
                child.node.solver_status in SOLVED_STATUSES
                and math.isfinite(child.node.lower_bound)
                and math.isfinite(leaf.node.lower_bound)
                and child.node.lower_bound < leaf.node.lower_bound
            ):
                inherited_node = replace(
                    child.node,
                    lower_bound=leaf.node.lower_bound,
                    lower_bound_source=(
                        child.node.lower_bound_source
                        + "+inherited_parent_certified_bound"
                    ),
                )
                child = _NodeSolve(
                    inherited_node,
                    replace(child.loop, node=inherited_node),
                    child.obbt,
                )
            child_solves += ((coverage_bounds, child),)
        if branch_timed_out or branch_solver_failed or len(child_solves) != 2:
            budget_stopped = budget_stopped or branch_timed_out
            continuation_stopped = (
                branch_timed_out
                and continuation_fraction is not None
                and not _deadline_reached(deadline)
            )
            terminal += (
                _with_termination(
                    leaf,
                    "continuation_budget"
                    if continuation_stopped
                    else "time_limit"
                    if branch_timed_out
                    else "solver_status",
                ),
            )
            continue
        traces += (
            MatpowerSpatialNodeTrace(
                leaf.leaf_id,
                leaf.depth,
                leaf.node.lower_bound,
                leaf.node.max_angle_residual,
                variable,
                split_value,
            ),
        )
        for child_bounds, child in child_solves:
            counter += 1
            solved_nodes += 1
            metrics = _add_metrics(metrics, _metrics_from_solve(child))
            child_leaf = MatpowerSpatialLeaf(
                counter,
                leaf.depth + 1,
                child_bounds,
                child.node,
                "open",
                getattr(child.loop, "active_cycle_mccormick_cuts", ()),
                getattr(child.loop, "active_cycle_discretized_mccormick_cuts", ()),
                getattr(child.loop, "active_cycle_sdp_cuts", ()),
                child.obbt,
            )
            heapq.heappush(heap, (child.node.lower_bound, counter, child_leaf))

    lower_bound = _global_lower_bound(terminal)
    gap_closed = (
        _gap_closed(upper_bound, lower_bound, relative_gap_tolerance)
        and solved_nodes >= min_solved_nodes
    )
    wall_time_reached = _deadline_reached(deadline)
    continuation_budget_reached = (
        continuation_fraction is not None
        and not wall_time_reached
        and (
            budget_stopped
            or _deadline_reached(continuation_deadline)
        )
    )
    time_limit_reached = wall_time_reached or (
        budget_stopped and not continuation_budget_reached
    )
    status = (
        "PASS"
        if gap_closed
        else "CONTINUATION_BUDGET"
        if continuation_budget_reached
        else "TIME_LIMIT"
        if time_limit_reached
        else "NODE_LIMIT_OR_STALLED"
    )
    return _result(
        status, study, taps, upper_bound, solved_nodes, root,
        terminal, traces, ac_result, use_kocuk_callback_policy, metrics,
        len(parametric_obbt_cuts), start, wall_limit, time_limit_reached,
        root_solve=root_solve,
        root_phase_wall_seconds=root_phase_wall_seconds,
        continuation_wall_fraction=continuation_fraction,
        continuation_budget_reached=continuation_budget_reached,
    )


def _ac_warm_start(node, study) -> MatpowerACOPFWarmStart | None:
    if node.solver_status not in SOLVED_STATUSES:
        return None
    network = getattr(study, "network", None)
    if network is None:
        return None
    pg = tuple(getattr(node, "pg_mw", ()))
    qg = tuple(getattr(node, "qg_mvar", ()))
    v_sq = tuple(getattr(node, "v_sq", ()))
    theta = tuple(getattr(node, "theta_values", ()))
    if (
        len(pg) != len(network.generators)
        or len(qg) != len(network.generators)
        or len(v_sq) != len(network.buses)
        or len(theta) != len(network.buses)
        or any(not math.isfinite(value) or value <= 0.0 for value in v_sq)
    ):
        return None
    return MatpowerACOPFWarmStart(
        pg_mw=pg,
        qg_mvar=qg,
        vm=tuple(math.sqrt(value) for value in v_sq),
        va_deg=tuple(math.degrees(value) for value in theta),
    )


def _solve_node(
    study,
    taps,
    bounds,
    *,
    use_obbt_bound_tightening,
    use_obbt_dual_improvement,
    use_edge_minor_cuts,
    use_angle_envelopes,
    use_cycle_mccormick,
    use_cycle_discretized_mccormick,
    use_cycle_sdp,
    max_cut_rounds,
    cut_tolerance,
    solver_name,
    obbt_solver_name,
    obbt_solver_threads,
    parametric_obbt_cuts,
    obbt_branch_indices,
    cycle_branch_indices,
    initial_cycle_mccormick_cuts,
    initial_cycle_discretized_mccormick_cuts,
    initial_cycle_sdp_cuts,
    cut_id_namespace,
    max_wall_seconds,
    thermal_limit_model,
) -> _NodeSolve:
    wall_limit = _normalise_wall_limit(max_wall_seconds)
    start = time.perf_counter()
    deadline = start + wall_limit if wall_limit is not None else None
    obbt = None
    solve_bounds = bounds
    remaining = _remaining_seconds(deadline)
    if remaining is not None and remaining <= 0.0:
        return _expired_node_solve(
            study,
            taps,
            solver_name,
            thermal_limit_model=thermal_limit_model,
        )
    if use_obbt_bound_tightening:
        obbt_budget = _obbt_budget(remaining)
        obbt = solve_matpower_obbt_bounds(
            study,
            taps,
            bounds,
            use_dual_improvement=use_obbt_dual_improvement,
            improvement_tolerance=max(1e-7, cut_tolerance),
            parametric_obbt_cuts=parametric_obbt_cuts,
            branch_indices=obbt_branch_indices,
            max_wall_seconds=obbt_budget,
            solver_name=obbt_solver_name,
            solver_threads=obbt_solver_threads,
            thermal_limit_model=thermal_limit_model,
        )
        solve_bounds = obbt.bounds
    remaining = _remaining_seconds(deadline)
    if remaining is not None and remaining <= 0.0:
        return _expired_node_solve(
            study,
            taps,
            solver_name,
            obbt=obbt,
            thermal_limit_model=thermal_limit_model,
        )
    loop = solve_matpower_kocuk_root_cut_loop(
        study,
        taps,
        solve_bounds,
        max_cut_rounds=max_cut_rounds,
        cut_tolerance=cut_tolerance,
        solver_name=solver_name,
        use_cycle_mccormick=use_cycle_mccormick,
        use_cycle_discretized_mccormick=use_cycle_discretized_mccormick,
        use_cycle_sdp=use_cycle_sdp,
        use_edge_minor_cuts=use_edge_minor_cuts,
        use_angle_envelopes=use_angle_envelopes,
        parametric_obbt_cuts=parametric_obbt_cuts,
        cycle_branch_indices=cycle_branch_indices,
        initial_cycle_mccormick_cuts=initial_cycle_mccormick_cuts,
        initial_cycle_discretized_mccormick_cuts=(
            initial_cycle_discretized_mccormick_cuts
        ),
        initial_cycle_sdp_cuts=initial_cycle_sdp_cuts,
        cut_id_namespace=cut_id_namespace,
        max_wall_seconds=remaining,
        thermal_limit_model=thermal_limit_model,
    )
    return _NodeSolve(loop.node, loop, obbt)


def _branch_variable(node, bounds) -> tuple[str, float] | None:
    if not node.angle_residuals:
        return None
    branch_idx = max(
        range(len(node.angle_residuals)),
        key=lambda idx: node.angle_residuals[idx],
    )
    c_name, s_name = f"cij_{branch_idx}", f"sij_{branch_idx}"
    c_margin = _interior_margin(node.c_values[branch_idx], bounds[c_name])
    s_margin = _interior_margin(node.s_values[branch_idx], bounds[s_name])
    variable = c_name if c_margin >= s_margin else s_name
    lower, upper = bounds[variable]
    if upper - lower <= 1e-12:
        return None
    return variable, 0.5 * (lower + upper)


def _local_obbt_branch_indices(
    study: MatpowerPSTCase,
    branch_variable: str,
) -> tuple[int, ...]:
    try:
        branch_idx = int(branch_variable.rsplit("_", 1)[1])
        parent = study.network.branches[branch_idx]
    except (IndexError, ValueError) as exc:
        raise ValueError("invalid spatial branch variable") from exc
    parent_buses = {parent.from_bus, parent.to_bus}
    return tuple(
        candidate_idx
        for candidate_idx, candidate in enumerate(study.network.branches)
        if candidate.status > 0
        and parent_buses.intersection((candidate.from_bus, candidate.to_bus))
    )


def _interior_margin(value: float, interval: tuple[float, float]) -> float:
    return min(value - interval[0], interval[1] - value)


def _split_bounds(bounds, variable, split_value) -> tuple[Bounds, Bounds]:
    lower, upper = bounds[variable]
    return (
        {**bounds, variable: (lower, split_value)},
        {**bounds, variable: (split_value, upper)},
    )


def _with_termination(leaf, termination) -> MatpowerSpatialLeaf:
    return MatpowerSpatialLeaf(
        leaf.leaf_id,
        leaf.depth,
        leaf.bounds,
        leaf.node,
        termination,
        leaf.cycle_mccormick_cuts,
        leaf.cycle_discretized_mccormick_cuts,
        leaf.cycle_sdp_cuts,
        leaf.fixed_tap_obbt,
    )


def _global_lower_bound(leaves) -> float:
    return min((leaf.node.lower_bound for leaf in leaves), default=float("inf"))


def _gap_closed(upper_bound, lower_bound, tolerance) -> bool:
    if not math.isfinite(upper_bound) or not math.isfinite(lower_bound):
        return False
    scale = max(abs(upper_bound), 1.0)
    allowed_numerical_inversion = max(1e-4, tolerance * scale)
    if lower_bound > upper_bound + allowed_numerical_inversion:
        return False
    return max(0.0, upper_bound - lower_bound) / scale <= tolerance


def _coverage(root, leaves) -> SpatialTreeCertificate:
    return certify_box_partition(
        root,
        tuple(SpatialTreeLeaf(leaf.leaf_id, leaf.depth, leaf.bounds) for leaf in leaves),
    )


def _metrics_from_solve(
    solve: _NodeSolve,
) -> tuple[
    int, int, int, int, int, int, int, int, int, int, int, int, int,
    int, int, int, float,
]:
    obbt = solve.obbt
    return (
        obbt.problem_count if obbt is not None else 0,
        obbt.improved_bound_count if obbt is not None else 0,
        obbt.dual_improved_bound_count if obbt is not None else 0,
        solve.loop.cycle_mccormick_cut_count,
        solve.loop.cycle_discretized_mccormick_cut_count,
        solve.loop.cycle_sdp_cut_count,
        solve.node.edge_minor_cut_count,
        solve.node.angle_envelope_count,
        obbt.solver_failure_count if obbt is not None else 0,
        getattr(solve.loop, "cycle_sdp_solver_error_count", 0),
        getattr(solve.loop, "cycle_sdp_skipped_cycle_count", 0),
        obbt.model_build_count if obbt is not None else 0,
        obbt.native_reoptimization_count if obbt is not None else 0,
        getattr(solve.loop, "solver_attempt_count", 0),
        getattr(solve.loop, "solver_recovered_solve_count", 0),
        getattr(solve.loop, "solver_exhausted_recovery_count", 0),
        solve.loop.min_cycle_sdp_eigenvalue,
    )


def _add_metrics(first, second):
    return tuple(
        left + right for left, right in zip(first[:-1], second[:-1])
    ) + (min(first[-1], second[-1]),)


def _result(
    status,
    study,
    taps,
    upper_bound,
    solved_nodes,
    root,
    leaves,
    traces,
    ac_result,
    policy,
    metrics,
    parametric_obbt_cut_count,
    start,
    wall_limit,
    time_limit_reached,
    *,
    root_solve=None,
    root_phase_wall_seconds=0.0,
    continuation_wall_fraction=None,
    continuation_budget_reached=False,
) -> MatpowerFixedTapSpatialBNBResult:
    lower_bound = _global_lower_bound(leaves)
    if math.isfinite(upper_bound) and math.isfinite(lower_bound):
        absolute_gap = max(0.0, upper_bound - lower_bound)
        relative_gap = absolute_gap / max(abs(upper_bound), 1.0)
    else:
        absolute_gap = float("inf")
        relative_gap = float("inf")
    dual_backed = sum(
        leaf.node.solver_status in SOLVED_STATUSES
        and leaf.node.dual_available
        and leaf.node.constraint_inventory_count > 0
        and leaf.node.missing_dual_constraint_count == 0
        and math.isfinite(leaf.node.dual_objective_value)
        and math.isfinite(leaf.node.dual_objective_gap)
        for leaf in leaves
    )
    certified_infeasible = sum(
        leaf.node.solver_status in CERTIFIED_INFEASIBLE_STATUSES
        for leaf in leaves
    )
    missing_dual = len(leaves) - dual_backed - certified_infeasible
    if missing_dual < 0:
        raise ValueError("spatial leaf certificate counts are inconsistent")
    wall_seconds = time.perf_counter() - start
    root_metrics = (
        _metrics_from_solve(root_solve)
        if root_solve is not None
        else (
            0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
            math.inf,
        )
    )
    return MatpowerFixedTapSpatialBNBResult(
        status=status,
        tap_vector=taps,
        upper_bound=upper_bound,
        lower_bound=lower_bound,
        absolute_gap=absolute_gap,
        relative_gap=relative_gap,
        solved_nodes=solved_nodes,
        leaves=tuple(leaves),
        traces=tuple(traces),
        coverage=_coverage(root, tuple(leaves)),
        ac_result=ac_result,
        kocuk_callback_policy=policy,
        obbt_problem_count=metrics[0],
        obbt_improved_bound_count=metrics[1],
        dual_obbt_improved_bound_count=metrics[2],
        cycle_cut_count=metrics[3] + metrics[4] + metrics[5],
        edge_minor_cut_count=metrics[6],
        angle_envelope_count=metrics[7],
        dual_backed_leaf_count=dual_backed,
        certified_infeasible_leaf_count=certified_infeasible,
        missing_dual_leaf_count=missing_dual,
        max_dual_objective_gap=max(
            (leaf.node.dual_objective_gap for leaf in leaves),
            default=float("inf"),
        ),
        parametric_obbt_cut_count=parametric_obbt_cut_count,
        obbt_solver_failure_count=metrics[8],
        obbt_model_build_count=metrics[11],
        obbt_native_reoptimization_count=metrics[12],
        min_cycle_sdp_eigenvalue=metrics[16],
        cycle_mccormick_cut_count=metrics[3],
        cycle_discretized_mccormick_cut_count=metrics[4],
        cycle_sdp_cut_count=metrics[5],
        wall_seconds=wall_seconds,
        wall_time_limit_seconds=wall_limit,
        time_limit_reached=time_limit_reached,
        root_node=(root_solve.node if root_solve is not None else None),
        root_obbt_problem_count=root_metrics[0],
        root_cycle_cut_count=sum(root_metrics[3:6]),
        root_obbt_solver_failure_count=root_metrics[8],
        root_obbt_model_build_count=root_metrics[11],
        root_obbt_native_reoptimization_count=root_metrics[12],
        root_phase_wall_seconds=root_phase_wall_seconds,
        branch_phase_wall_seconds=max(
            0.0,
            wall_seconds - root_phase_wall_seconds,
        ),
        continuation_wall_fraction=continuation_wall_fraction,
        continuation_budget_reached=continuation_budget_reached,
        cycle_sdp_solver_error_count=metrics[9],
        cycle_sdp_skipped_cycle_count=metrics[10],
        root_cycle_sdp_solver_error_count=root_metrics[9],
        root_cycle_sdp_skipped_cycle_count=root_metrics[10],
        kocuk_solver_attempt_count=metrics[13],
        kocuk_solver_recovered_solve_count=metrics[14],
        kocuk_solver_exhausted_recovery_count=metrics[15],
    )


def _expired_spatial_result(
    study,
    taps,
    root,
    ac_result,
    policy,
    parametric_obbt_cut_count,
    start,
    wall_limit,
    solver_name,
) -> MatpowerFixedTapSpatialBNBResult:
    solve = _expired_node_solve(study, taps, solver_name)
    leaf = MatpowerSpatialLeaf(0, 0, root, solve.node, "time_limit")
    return _result(
        "TIME_LIMIT",
        study,
        taps,
        ac_result.objective,
        0,
        root,
        (leaf,),
        (),
        ac_result,
        policy,
        _metrics_from_solve(solve),
        parametric_obbt_cut_count,
        start,
        wall_limit,
        True,
    )


def _expired_node_solve(
    study,
    taps,
    solver_name,
    *,
    obbt=None,
    thermal_limit_model="apparent_power",
) -> _NodeSolve:
    node = build_matpower_kocuk_unsolved_result(
        study,
        taps,
        solver_name=solver_name,
        thermal_limit_model=thermal_limit_model,
    )
    loop = MatpowerKocukCutLoopResult(
        node=node,
        solve_count=0,
        cycle_basis_count=0,
        cycle_mccormick_cut_count=0,
        cycle_discretized_mccormick_cut_count=0,
        cycle_sdp_cut_count=0,
        max_separated_violation=0.0,
        final_separation_violation=0.0,
        time_limit_reached=True,
    )
    return _NodeSolve(node, loop, obbt)


def _normalise_wall_limit(value: float | None) -> float | None:
    if value is None:
        return None
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0.0
    ):
        raise ValueError("spatial wall limit must be finite and positive")
    return float(value)


def _normalise_continuation_wall_fraction(
    value: float | None,
) -> float | None:
    if value is None:
        return None
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0.0
        or value > 1.0
    ):
        raise ValueError(
            "spatial continuation wall fraction must be finite in (0, 1]"
        )
    return float(value)


def _remaining_seconds(deadline: float | None) -> float | None:
    return None if deadline is None else deadline - time.perf_counter()


def _deadline_reached(deadline: float | None) -> bool:
    return deadline is not None and time.perf_counter() >= deadline


def _node_time_limit(solve: _NodeSolve) -> bool:
    return bool(getattr(solve.loop, "time_limit_reached", False)) or str(
        solve.node.solver_status
    ).lower() in {"user_limit", "time_limit", "timelimit"}


def _ac_budget(configured: float, remaining: float | None) -> float:
    if remaining is None:
        return configured
    return min(configured, 0.75 * remaining)


def _obbt_budget(remaining: float | None) -> float | None:
    return (
        None
        if remaining is None
        else NODE_OBBT_WALL_FRACTION * remaining
    )
