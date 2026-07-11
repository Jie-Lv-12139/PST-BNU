from __future__ import annotations

import math
from dataclasses import dataclass, replace
from heapq import heappop, heappush

from .at_envelopes import compute_at_planes
from .ring_ac_pst import RingACCase, solve_ring_fixed_tap
from .ring_cycle_mccormick import (
    RingCycleMcCormickCut,
    separate_ring_cycle_discretized_mccormick_cuts,
    separate_ring_cycle_mccormick_cuts,
)
from .ring_cycle_ms import separate_ring_cycle_ms_cuts
from .ring_cycle_sdp import (
    SUPPORTED_SDP_CYCLE_FAMILY,
    RingCycleSDPCut,
    separate_ring_cycle_sdp_cuts,
    supported_ring_sdp_cycle_lengths,
)
from .ring_cycle_topology import (
    select_ring_cycles,
)
from .ring_obbt import RingOBBTResult, solve_ring_obbt_bounds
from .parametric_obbt import ParametricOBBTCut
from .ring_socp_node import (
    SOLVED_STATUSES,
    RingSOCPNodeResult,
    build_ring_root_bounds,
    ring_ac_lifted_objective,
    solve_ring_socp_node,
)
from .spatial_branching import Bounds
from .spatial_tree import SpatialTreeCertificate, SpatialTreeLeaf, certify_box_partition


@dataclass(frozen=True)
class RingSpatialNodeTrace:
    node_id: int
    depth: int
    lower_bound: float
    solver_name: str
    solver_status: str
    max_angle_residual: float
    branch_variable: str | None


@dataclass(frozen=True)
class RingSpatialLeaf:
    leaf_id: int
    depth: int
    bounds: Bounds
    node: RingSOCPNodeResult
    reason: str


@dataclass(frozen=True)
class RingFixedTapSpatialBNBResult:
    status: str
    tap: int
    solver_name: str
    kocuk_callback_policy_status: str
    cycle_callback_scheduler_status: str
    detected_three_cycle_count: int
    scheduled_three_cycle_count: int
    sdp_cycle_callback_scheduler_status: str
    cycle_sdp_supported_family_status: str
    cycle_sdp_supported_cycle_lengths: tuple[int, ...]
    detected_sdp_cycle_count: int
    scheduled_sdp_cycle_count: int
    kocuk_cycle_family_scheduler_status: str
    kocuk_cycle_topology_scope_status: str
    supported_kocuk_cycle_family_lengths: tuple[int, ...]
    detected_kocuk_cycle_family_count: int
    scheduled_kocuk_cycle_family_count: int
    unsupported_kocuk_cycle_family_count: int
    lower_bound: float
    upper_bound: float
    gap: float
    solved_node_count: int
    leaf_count: int
    coverage: SpatialTreeCertificate
    traces: tuple[RingSpatialNodeTrace, ...]
    leaves: tuple[RingSpatialLeaf, ...]
    cut_loop_status: str
    cut_loop_node_count: int
    cut_loop_solve_count: int
    separated_cut_count: int
    max_separated_cut_violation: float
    max_final_cut_violation: float
    cycle_mccormick_cut_loop_status: str
    cycle_mccormick_cut_loop_node_count: int
    cycle_mccormick_separated_cut_count: int
    max_cycle_mccormick_separated_violation: float
    max_final_cycle_mccormick_violation: float
    cycle_sdp_cut_loop_status: str
    cycle_sdp_cut_loop_node_count: int
    cycle_sdp_separated_cut_count: int
    max_cycle_sdp_separated_violation: float
    max_final_cycle_sdp_violation: float
    cycle_ms_cut_loop_status: str
    cycle_ms_cut_loop_node_count: int
    cycle_ms_separated_cut_count: int
    max_cycle_ms_separated_violation: float
    max_final_cycle_ms_violation: float
    obbt_status: str
    obbt_node_count: int
    obbt_problem_count: int
    obbt_improved_bound_count: int
    max_obbt_bound_improvement: float
    obbt_dual_improvement_status: str
    obbt_dual_improved_bound_count: int
    max_obbt_dual_bound_improvement: float
    obbt_dual_bound_row_count: int
    max_obbt_bound_dual_abs: float


@dataclass(frozen=True)
class RingATCutLoopResult:
    node: RingSOCPNodeResult
    solve_count: int
    separated_cut_count: int
    max_separated_cut_violation: float
    final_cut_violation: float
    cycle_mccormick_separated_cut_count: int = 0
    max_cycle_mccormick_separated_violation: float = 0.0
    final_cycle_mccormick_violation: float = 0.0
    cycle_sdp_separated_cut_count: int = 0
    max_cycle_sdp_separated_violation: float = 0.0
    final_cycle_sdp_violation: float = 0.0
    cycle_ms_separated_cut_count: int = 0
    max_cycle_ms_separated_violation: float = 0.0
    final_cycle_ms_violation: float = 0.0
    obbt_problem_count: int = 0
    obbt_improved_bound_count: int = 0
    max_obbt_bound_improvement: float = 0.0
    obbt_dual_improved_bound_count: int = 0
    max_obbt_dual_bound_improvement: float = 0.0
    obbt_dual_bound_row_count: int = 0
    max_obbt_bound_dual_abs: float = 0.0


def _interior_margin(value: float, interval: tuple[float, float]) -> float:
    lo, hi = interval
    return min(value - lo, hi - value)


def _bisection_split(interval: tuple[float, float]) -> float:
    lo, hi = interval
    return 0.5 * (lo + hi)


def _branch_variable(
    node: RingSOCPNodeResult,
    bounds: Bounds,
) -> tuple[str, float] | None:
    if not node.angle_residuals:
        return None
    branch_idx = max(range(len(node.angle_residuals)), key=lambda idx: node.angle_residuals[idx])
    c_name = f"cij_{branch_idx}"
    s_name = f"sij_{branch_idx}"
    c_margin = _interior_margin(node.c_values[branch_idx], bounds[c_name])
    s_margin = _interior_margin(node.s_values[branch_idx], bounds[s_name])
    if c_margin >= s_margin:
        return c_name, _bisection_split(bounds[c_name])
    return s_name, _bisection_split(bounds[s_name])


def _split_bounds(bounds: Bounds, variable: str, split_value: float) -> tuple[Bounds, Bounds]:
    lo, hi = bounds[variable]
    left = dict(bounds)
    right = dict(bounds)
    left[variable] = (lo, split_value)
    right[variable] = (split_value, hi)
    return left, right


def _coverage(root_bounds: Bounds, leaves: tuple[RingSpatialLeaf, ...]) -> SpatialTreeCertificate:
    tree_leaves = tuple(
        SpatialTreeLeaf(leaf.leaf_id, leaf.depth, leaf.bounds)
        for leaf in leaves
    )
    return certify_box_partition(root_bounds, tree_leaves)


def _configured_cycle_lengths(case: RingACCase) -> tuple[int, ...]:
    return tuple(len(cycle.cycle) for cycle in select_ring_cycles(case))


def _supported_cycle_family_lengths(
    case: RingACCase,
    *,
    use_cycle_mccormick_cut_loop: bool,
    use_cycle_sdp_cut_loop: bool,
) -> tuple[int, ...]:
    supported: tuple[int, ...] = ()
    if use_cycle_mccormick_cut_loop:
        supported = supported + _configured_cycle_lengths(case)
    if use_cycle_sdp_cut_loop:
        supported = supported + supported_ring_sdp_cycle_lengths(case)
    return tuple(sorted(set(supported)))


def _kocuk_cycle_topology_scope_status(
    case: RingACCase,
    *,
    detected_cycle_count: int,
    unsupported_cycle_count: int,
    cycle_callbacks_enabled: bool,
) -> str:
    if not cycle_callbacks_enabled:
        return "DISABLED"
    if unsupported_cycle_count != 0:
        return "KOCUK_PARTIAL_CYCLE_CALLBACK_SCHEDULER_UNSUPPORTED_CYCLES"
    if detected_cycle_count <= 0:
        return "KOCUK_ACYCLIC_CALLBACK_SCHEDULER_NO_CYCLES"
    if detected_cycle_count == 1 and case.branch_count == case.bus_count:
        return "KOCUK_SINGLE_RING_SIMPLE_CYCLE_CALLBACK_SCHEDULER"
    if case.cycle_family_mode == "cycle_basis":
        return "KOCUK_GENERAL_MESHED_CYCLE_BASIS_CALLBACK_SCHEDULER"
    return "KOCUK_GENERAL_MESHED_SIMPLE_CYCLE_CALLBACK_SCHEDULER"


def _violated_angle_cut_ids(
    case: RingACCase,
    bounds: Bounds,
    node: RingSOCPNodeResult,
    active_cut_ids: frozenset[str],
    *,
    tolerance: float,
) -> tuple[tuple[str, ...], float]:
    if node.solver_status not in SOLVED_STATUSES:
        return (), 0.0
    violated: tuple[str, ...] = ()
    max_violation = 0.0
    for branch_idx, branch in enumerate(case.branches):
        if branch_idx >= len(node.c_values) or branch_idx >= len(node.s_values):
            continue
        if branch.from_bus >= len(node.theta_values) or branch.to_bus >= len(node.theta_values):
            continue
        theta_diff = node.theta_values[branch.from_bus] - node.theta_values[branch.to_bus]
        c_value = node.c_values[branch_idx]
        s_value = node.s_values[branch_idx]
        if not all(math.isfinite(value) for value in (theta_diff, c_value, s_value)):
            continue
        c_bounds = bounds[f"cij_{branch_idx}"]
        s_bounds = bounds[f"sij_{branch_idx}"]
        for plane_idx, plane in enumerate(compute_at_planes(c_bounds, s_bounds)):
            row_id = f"angle_envelope_branch_{branch_idx}_{plane_idx}"
            plane_value = plane.value(c_value, s_value)
            violation = (
                theta_diff - plane_value
                if plane.is_upper
                else plane_value - theta_diff
            )
            max_violation = max(max_violation, float(violation))
            if violation > tolerance and row_id not in active_cut_ids:
                violated = violated + (row_id,)
    return violated, max(0.0, max_violation)


def _solve_node_with_dynamic_at_cuts(
    case: RingACCase,
    tap: int,
    bounds: Bounds,
    *,
    cut_tolerance: float,
    max_cut_rounds: int,
    use_angle_cut_loop: bool,
    use_cycle_mccormick_cut_loop: bool,
    use_cycle_discretized_mccormick_cut_loop: bool,
    use_cycle_sdp_cut_loop: bool,
    parametric_obbt_cuts: tuple[ParametricOBBTCut, ...],
) -> RingATCutLoopResult:
    use_cycle_ms_cut_loop = use_cycle_mccormick_cut_loop and use_cycle_sdp_cut_loop
    active_cut_ids: frozenset[str] = frozenset()
    active_cycle_cuts: tuple[RingCycleMcCormickCut, ...] = ()
    active_cycle_sdp_cuts: tuple[RingCycleSDPCut, ...] = ()
    solve_count = 0
    separated_cut_count = 0
    cycle_mccormick_separated_cut_count = 0
    cycle_sdp_separated_cut_count = 0
    cycle_ms_separated_cut_count = 0
    max_separated_violation = 0.0
    max_cycle_mccormick_separated_violation = 0.0
    max_cycle_sdp_separated_violation = 0.0
    max_cycle_ms_separated_violation = 0.0
    final_cut_violation = float("inf")
    final_cycle_mccormick_violation = float("inf")
    final_cycle_sdp_violation = float("inf")
    final_cycle_ms_violation = float("inf")
    node = solve_ring_socp_node(
        case,
        tap,
        bounds,
        angle_constraint_ids=active_cut_ids if use_angle_cut_loop else None,
        cycle_mccormick_cuts=active_cycle_cuts,
        cycle_sdp_cuts=active_cycle_sdp_cuts,
        parametric_obbt_cuts=parametric_obbt_cuts,
    )
    solve_count += 1
    for _round in range(max_cut_rounds):
        if node.solver_status not in SOLVED_STATUSES:
            return RingATCutLoopResult(
                node,
                solve_count,
                separated_cut_count,
                max_separated_violation,
                0.0,
                cycle_mccormick_separated_cut_count,
                max_cycle_mccormick_separated_violation,
                0.0,
                cycle_sdp_separated_cut_count,
                max_cycle_sdp_separated_violation,
                0.0,
                cycle_ms_separated_cut_count,
                max_cycle_ms_separated_violation,
                0.0,
            )
        new_cut_ids: tuple[str, ...] = ()
        final_cut_violation = 0.0
        if use_angle_cut_loop:
            new_cut_ids, final_cut_violation = _violated_angle_cut_ids(
                case,
                bounds,
                node,
                active_cut_ids,
                tolerance=cut_tolerance,
            )
        new_cycle_cuts: tuple[RingCycleMcCormickCut, ...] = ()
        new_cycle_sdp_cuts: tuple[RingCycleSDPCut, ...] = ()
        final_cycle_mccormick_violation = 0.0
        final_cycle_sdp_violation = 0.0
        final_cycle_ms_violation = 0.0
        if use_cycle_ms_cut_loop:
            ms_separation = separate_ring_cycle_ms_cuts(
                case,
                bounds,
                node.c_values,
                node.s_values,
                node.v_sq,
                tolerance=cut_tolerance,
                cut_id_prefix=f"cycle_ms_sep_ring_0_{len(active_cycle_cuts) + len(active_cycle_sdp_cuts)}",
                use_discretized_mccormick=use_cycle_discretized_mccormick_cut_loop,
            )
            new_cycle_cuts = ms_separation.mccormick_cuts
            new_cycle_sdp_cuts = ms_separation.sdp_cuts
            final_cycle_mccormick_violation = max(
                (cut.violation for cut in new_cycle_cuts),
                default=0.0,
            )
            final_cycle_sdp_violation = max(
                (cut.violation for cut in new_cycle_sdp_cuts),
                default=0.0,
            )
            final_cycle_ms_violation = ms_separation.max_violation
        elif use_cycle_mccormick_cut_loop:
            mccormick_separator = (
                separate_ring_cycle_discretized_mccormick_cuts
                if use_cycle_discretized_mccormick_cut_loop
                else separate_ring_cycle_mccormick_cuts
            )
            new_cycle_cuts = mccormick_separator(
                case,
                bounds,
                node.c_values,
                node.s_values,
                node.v_sq,
                tolerance=cut_tolerance,
                cut_id_prefix=(
                    f"cycle_mccormick_d_sep_ring_0_{len(active_cycle_cuts)}"
                    if use_cycle_discretized_mccormick_cut_loop
                    else f"cycle_mccormick_sep_ring_0_{len(active_cycle_cuts)}"
                ),
            )
            final_cycle_mccormick_violation = max(
                (cut.violation for cut in new_cycle_cuts),
                default=0.0,
            )
        elif use_cycle_sdp_cut_loop:
            new_cycle_sdp_cuts = separate_ring_cycle_sdp_cuts(
                case,
                node.c_values,
                node.s_values,
                node.v_sq,
                tolerance=cut_tolerance,
                cut_id_prefix=f"cycle_sdp_sep_ring_0_{len(active_cycle_sdp_cuts)}",
            )
            final_cycle_sdp_violation = max(
                (cut.violation for cut in new_cycle_sdp_cuts),
                default=0.0,
            )
        if not new_cut_ids and not new_cycle_cuts and not new_cycle_sdp_cuts:
            return RingATCutLoopResult(
                node,
                solve_count,
                separated_cut_count,
                max_separated_violation,
                final_cut_violation,
                cycle_mccormick_separated_cut_count,
                max_cycle_mccormick_separated_violation,
                final_cycle_mccormick_violation,
                cycle_sdp_separated_cut_count,
                max_cycle_sdp_separated_violation,
                final_cycle_sdp_violation,
                cycle_ms_separated_cut_count,
                max_cycle_ms_separated_violation,
                final_cycle_ms_violation,
            )
        separated_cut_count += len(new_cut_ids)
        cycle_mccormick_separated_cut_count += len(new_cycle_cuts)
        cycle_sdp_separated_cut_count += len(new_cycle_sdp_cuts)
        if use_cycle_ms_cut_loop:
            cycle_ms_separated_cut_count += (
                len(new_cycle_cuts) + len(new_cycle_sdp_cuts)
            )
        max_separated_violation = max(max_separated_violation, final_cut_violation)
        max_cycle_mccormick_separated_violation = max(
            max_cycle_mccormick_separated_violation,
            final_cycle_mccormick_violation,
        )
        max_cycle_sdp_separated_violation = max(
            max_cycle_sdp_separated_violation,
            final_cycle_sdp_violation,
        )
        if use_cycle_ms_cut_loop:
            max_cycle_ms_separated_violation = max(
                max_cycle_ms_separated_violation,
                final_cycle_ms_violation,
            )
        active_cut_ids = frozenset(set(active_cut_ids) | set(new_cut_ids))
        active_cycle_cuts = active_cycle_cuts + new_cycle_cuts
        active_cycle_sdp_cuts = active_cycle_sdp_cuts + new_cycle_sdp_cuts
        node = solve_ring_socp_node(
            case,
            tap,
            bounds,
            angle_constraint_ids=active_cut_ids if use_angle_cut_loop else None,
            cycle_mccormick_cuts=active_cycle_cuts,
            cycle_sdp_cuts=active_cycle_sdp_cuts,
            parametric_obbt_cuts=parametric_obbt_cuts,
        )
        solve_count += 1
    final_cut_violation = 0.0
    if use_angle_cut_loop:
        _new_cut_ids, final_cut_violation = _violated_angle_cut_ids(
            case,
            bounds,
            node,
            active_cut_ids,
            tolerance=cut_tolerance,
        )
    final_cycle_mccormick_violation = 0.0
    final_cycle_sdp_violation = 0.0
    final_cycle_ms_violation = 0.0
    if use_cycle_ms_cut_loop:
        ms_separation = separate_ring_cycle_ms_cuts(
            case,
            bounds,
            node.c_values,
            node.s_values,
            node.v_sq,
            tolerance=cut_tolerance,
            cut_id_prefix=f"cycle_ms_sep_ring_0_{len(active_cycle_cuts) + len(active_cycle_sdp_cuts)}",
            use_discretized_mccormick=use_cycle_discretized_mccormick_cut_loop,
        )
        final_cycle_mccormick_violation = max(
            (cut.violation for cut in ms_separation.mccormick_cuts),
            default=0.0,
        )
        final_cycle_sdp_violation = max(
            (cut.violation for cut in ms_separation.sdp_cuts),
            default=0.0,
        )
        final_cycle_ms_violation = ms_separation.max_violation
    elif use_cycle_mccormick_cut_loop:
        mccormick_separator = (
            separate_ring_cycle_discretized_mccormick_cuts
            if use_cycle_discretized_mccormick_cut_loop
            else separate_ring_cycle_mccormick_cuts
        )
        final_cycle_mccormick_violation = max(
            (
                cut.violation
                for cut in mccormick_separator(
                    case,
                    bounds,
                    node.c_values,
                    node.s_values,
                    node.v_sq,
                    tolerance=cut_tolerance,
                    cut_id_prefix=(
                        f"cycle_mccormick_d_sep_ring_0_{len(active_cycle_cuts)}"
                        if use_cycle_discretized_mccormick_cut_loop
                        else f"cycle_mccormick_sep_ring_0_{len(active_cycle_cuts)}"
                    ),
                )
            ),
            default=0.0,
        )
    elif use_cycle_sdp_cut_loop:
        final_cycle_sdp_violation = max(
            (
                cut.violation
                for cut in separate_ring_cycle_sdp_cuts(
                    case,
                    node.c_values,
                    node.s_values,
                    node.v_sq,
                    tolerance=cut_tolerance,
                    cut_id_prefix=f"cycle_sdp_sep_ring_0_{len(active_cycle_sdp_cuts)}",
                )
            ),
            default=0.0,
        )
    return RingATCutLoopResult(
        node,
        solve_count,
        separated_cut_count,
        max_separated_violation,
        final_cut_violation,
        cycle_mccormick_separated_cut_count,
        max_cycle_mccormick_separated_violation,
        final_cycle_mccormick_violation,
        cycle_sdp_separated_cut_count,
        max_cycle_sdp_separated_violation,
        final_cycle_sdp_violation,
        cycle_ms_separated_cut_count,
        max_cycle_ms_separated_violation,
        final_cycle_ms_violation,
    )


def _solve_node(
    case: RingACCase,
    tap: int,
    bounds: Bounds,
    *,
    use_obbt_bound_tightening: bool,
    use_obbt_dual_improvement: bool,
    use_cut_loop: bool,
    use_cycle_mccormick_cut_loop: bool,
    use_cycle_discretized_mccormick_cut_loop: bool,
    use_cycle_sdp_cut_loop: bool,
    cut_tolerance: float,
    max_cut_rounds: int,
    parametric_obbt_cuts: tuple[ParametricOBBTCut, ...],
) -> RingATCutLoopResult:
    obbt_result: RingOBBTResult | None = None
    solve_bounds = bounds
    if use_obbt_bound_tightening:
        obbt_result = solve_ring_obbt_bounds(
            case,
            tap,
            bounds,
            improvement_tolerance=max(cut_tolerance, 1e-6),
            use_dual_improvement=use_obbt_dual_improvement,
            parametric_obbt_cuts=parametric_obbt_cuts,
        )
        solve_bounds = obbt_result.bounds
    if use_cut_loop or use_cycle_mccormick_cut_loop or use_cycle_sdp_cut_loop:
        loop = _solve_node_with_dynamic_at_cuts(
            case,
            tap,
            solve_bounds,
            cut_tolerance=cut_tolerance,
            max_cut_rounds=max_cut_rounds,
            use_angle_cut_loop=use_cut_loop,
            use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
            use_cycle_discretized_mccormick_cut_loop=use_cycle_discretized_mccormick_cut_loop,
            use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
            parametric_obbt_cuts=parametric_obbt_cuts,
        )
    else:
        loop = RingATCutLoopResult(
            solve_ring_socp_node(
                case,
                tap,
                solve_bounds,
                parametric_obbt_cuts=parametric_obbt_cuts,
            ),
            1,
            0,
            0.0,
            0.0,
        )
    if obbt_result is None:
        return loop
    return replace(
        loop,
        obbt_problem_count=obbt_result.problem_count,
        obbt_improved_bound_count=obbt_result.improved_bound_count,
        max_obbt_bound_improvement=obbt_result.max_bound_improvement,
        obbt_dual_improved_bound_count=obbt_result.dual_improved_bound_count,
        max_obbt_dual_bound_improvement=obbt_result.max_dual_bound_improvement,
        obbt_dual_bound_row_count=obbt_result.dual_bound_row_count,
        max_obbt_bound_dual_abs=obbt_result.max_bound_dual_abs,
    )


def _global_lower_bound(leaves: tuple[RingSpatialLeaf, ...]) -> float:
    return min((leaf.node.objective_value for leaf in leaves), default=float("inf"))


def _gap_closed(upper_bound: float, lower_bound: float, tolerance: float) -> bool:
    if not math.isfinite(upper_bound) or not math.isfinite(lower_bound):
        return False
    gap = upper_bound - lower_bound
    return gap >= -tolerance and gap <= tolerance


def _make_trace(
    leaf_id: int,
    depth: int,
    node: RingSOCPNodeResult,
    branch_variable: str | None,
) -> RingSpatialNodeTrace:
    return RingSpatialNodeTrace(
        node_id=leaf_id,
        depth=depth,
        lower_bound=node.objective_value,
        solver_name=node.solver_name,
        solver_status=node.solver_status,
        max_angle_residual=node.max_angle_residual,
        branch_variable=branch_variable,
    )


def solve_ring_fixed_tap_spatial_bnb(
    case: RingACCase,
    tap: int,
    *,
    root_bounds: Bounds | None = None,
    gap_tolerance: float = 1e-3,
    angle_tolerance: float = 1e-4,
    max_nodes: int | None = 16,
    min_solved_nodes: int = 1,
    use_kocuk_callback_policy: bool = False,
    use_obbt_bound_tightening: bool = False,
    use_obbt_dual_improvement: bool = False,
    use_cut_loop: bool = False,
    use_cycle_mccormick_cut_loop: bool = False,
    use_cycle_discretized_mccormick_cut_loop: bool = False,
    use_cycle_sdp_cut_loop: bool = False,
    cut_tolerance: float = 1e-7,
    max_cut_rounds: int = 8,
    parametric_obbt_cuts: tuple[ParametricOBBTCut, ...] = (),
) -> RingFixedTapSpatialBNBResult:
    if min_solved_nodes < 1:
        raise ValueError("min_solved_nodes must be positive")
    root = build_ring_root_bounds(case) if root_bounds is None else dict(root_bounds)
    if use_kocuk_callback_policy:
        use_obbt_bound_tightening = True
        use_obbt_dual_improvement = True
        use_cut_loop = True
        use_cycle_mccormick_cut_loop = True
        use_cycle_discretized_mccormick_cut_loop = True
        use_cycle_sdp_cut_loop = True
    ac_result = solve_ring_fixed_tap(case, tap)
    upper_bound = ring_ac_lifted_objective(case, ac_result)
    root_loop = _solve_node(
        case,
        tap,
        root,
        use_obbt_bound_tightening=use_obbt_bound_tightening,
        use_obbt_dual_improvement=use_obbt_dual_improvement,
        use_cut_loop=use_cut_loop,
        use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
        use_cycle_discretized_mccormick_cut_loop=use_cycle_discretized_mccormick_cut_loop,
        use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
        cut_tolerance=cut_tolerance,
        max_cut_rounds=max_cut_rounds,
        parametric_obbt_cuts=parametric_obbt_cuts,
    )
    root_node = root_loop.node
    counter = 0
    solved_nodes = 1
    cut_loop_node_count = 1 if use_cut_loop else 0
    cut_loop_solve_count = root_loop.solve_count
    separated_cut_count = root_loop.separated_cut_count
    max_separated_cut_violation = root_loop.max_separated_cut_violation
    max_final_cut_violation = root_loop.final_cut_violation
    cycle_mccormick_cut_loop_node_count = 1 if use_cycle_mccormick_cut_loop else 0
    cycle_mccormick_separated_cut_count = root_loop.cycle_mccormick_separated_cut_count
    max_cycle_mccormick_separated_violation = (
        root_loop.max_cycle_mccormick_separated_violation
    )
    max_final_cycle_mccormick_violation = root_loop.final_cycle_mccormick_violation
    cycle_sdp_cut_loop_node_count = 1 if use_cycle_sdp_cut_loop else 0
    cycle_sdp_separated_cut_count = root_loop.cycle_sdp_separated_cut_count
    max_cycle_sdp_separated_violation = root_loop.max_cycle_sdp_separated_violation
    max_final_cycle_sdp_violation = root_loop.final_cycle_sdp_violation
    use_cycle_ms_cut_loop = use_cycle_mccormick_cut_loop and use_cycle_sdp_cut_loop
    cycle_ms_cut_loop_node_count = 1 if use_cycle_ms_cut_loop else 0
    cycle_ms_separated_cut_count = root_loop.cycle_ms_separated_cut_count
    max_cycle_ms_separated_violation = root_loop.max_cycle_ms_separated_violation
    max_final_cycle_ms_violation = root_loop.final_cycle_ms_violation
    obbt_node_count = 1 if use_obbt_bound_tightening else 0
    obbt_problem_count = root_loop.obbt_problem_count
    obbt_improved_bound_count = root_loop.obbt_improved_bound_count
    max_obbt_bound_improvement = root_loop.max_obbt_bound_improvement
    obbt_dual_improved_bound_count = root_loop.obbt_dual_improved_bound_count
    max_obbt_dual_bound_improvement = root_loop.max_obbt_dual_bound_improvement
    obbt_dual_bound_row_count = root_loop.obbt_dual_bound_row_count
    max_obbt_bound_dual_abs = root_loop.max_obbt_bound_dual_abs
    traces: tuple[RingSpatialNodeTrace, ...] = ()
    terminal: tuple[RingSpatialLeaf, ...] = ()
    heap: list[tuple[float, int, RingSpatialLeaf]] = []
    heappush(heap, (
        root_node.objective_value,
        counter,
        RingSpatialLeaf(0, 0, root, root_node, "open"),
    ))

    while heap:
        frontier = terminal + tuple(item[2] for item in heap)
        lower_bound = _global_lower_bound(frontier)
        if _gap_closed(upper_bound, lower_bound, gap_tolerance) and solved_nodes >= min_solved_nodes:
            leaves = tuple(
                RingSpatialLeaf(leaf.leaf_id, leaf.depth, leaf.bounds, leaf.node, "gap")
                for leaf in frontier
            )
            return _result(
                "PASS",
                case,
                tap,
                upper_bound,
                solved_nodes,
                root,
                traces,
                leaves,
                use_cut_loop=use_cut_loop,
                use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
                use_cycle_discretized_mccormick_cut_loop=use_cycle_discretized_mccormick_cut_loop,
                use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
                use_obbt_bound_tightening=use_obbt_bound_tightening,
                use_obbt_dual_improvement=use_obbt_dual_improvement,
                use_kocuk_callback_policy=use_kocuk_callback_policy,
                cut_loop_node_count=cut_loop_node_count,
                cut_loop_solve_count=cut_loop_solve_count,
                separated_cut_count=separated_cut_count,
                max_separated_cut_violation=max_separated_cut_violation,
                max_final_cut_violation=max_final_cut_violation,
                cycle_mccormick_cut_loop_node_count=(
                    cycle_mccormick_cut_loop_node_count
                ),
                cycle_mccormick_separated_cut_count=(
                    cycle_mccormick_separated_cut_count
                ),
                max_cycle_mccormick_separated_violation=(
                    max_cycle_mccormick_separated_violation
                ),
                max_final_cycle_mccormick_violation=(
                    max_final_cycle_mccormick_violation
                ),
                cycle_sdp_cut_loop_node_count=cycle_sdp_cut_loop_node_count,
                cycle_sdp_separated_cut_count=cycle_sdp_separated_cut_count,
                max_cycle_sdp_separated_violation=(
                    max_cycle_sdp_separated_violation
                ),
                max_final_cycle_sdp_violation=max_final_cycle_sdp_violation,
                cycle_ms_cut_loop_node_count=cycle_ms_cut_loop_node_count,
                cycle_ms_separated_cut_count=cycle_ms_separated_cut_count,
                max_cycle_ms_separated_violation=max_cycle_ms_separated_violation,
                max_final_cycle_ms_violation=max_final_cycle_ms_violation,
                obbt_node_count=obbt_node_count,
                obbt_problem_count=obbt_problem_count,
                obbt_improved_bound_count=obbt_improved_bound_count,
                max_obbt_bound_improvement=max_obbt_bound_improvement,
                obbt_dual_improved_bound_count=obbt_dual_improved_bound_count,
                max_obbt_dual_bound_improvement=max_obbt_dual_bound_improvement,
                obbt_dual_bound_row_count=obbt_dual_bound_row_count,
                max_obbt_bound_dual_abs=max_obbt_bound_dual_abs,
            )
        _lb, _ord, leaf = heappop(heap)
        if leaf.node.solver_status not in SOLVED_STATUSES:
            terminal = terminal + (
                RingSpatialLeaf(leaf.leaf_id, leaf.depth, leaf.bounds, leaf.node, "solver_status"),
            )
            continue
        branch = _branch_variable(leaf.node, leaf.bounds)
        traces = traces + (_make_trace(
            leaf.leaf_id,
            leaf.depth,
            leaf.node,
            branch[0] if branch is not None else None,
        ),)
        node_budget_hit = max_nodes is not None and solved_nodes + 2 > max_nodes
        if (
            branch is None
            or leaf.node.max_angle_residual <= angle_tolerance
            or node_budget_hit
        ):
            terminal = terminal + (
                RingSpatialLeaf(
                    leaf.leaf_id,
                    leaf.depth,
                    leaf.bounds,
                    leaf.node,
                    "node_limit" if node_budget_hit else "terminal",
                ),
            )
            continue
        left_bounds, right_bounds = _split_bounds(leaf.bounds, branch[0], branch[1])
        for child_bounds in (left_bounds, right_bounds):
            counter += 1
            child_loop = _solve_node(
                case,
                tap,
                child_bounds,
                use_obbt_bound_tightening=use_obbt_bound_tightening,
                use_obbt_dual_improvement=use_obbt_dual_improvement,
                use_cut_loop=use_cut_loop,
                use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
                use_cycle_discretized_mccormick_cut_loop=use_cycle_discretized_mccormick_cut_loop,
                use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
                cut_tolerance=cut_tolerance,
                max_cut_rounds=max_cut_rounds,
                parametric_obbt_cuts=parametric_obbt_cuts,
            )
            child_node = child_loop.node
            solved_nodes += 1
            if use_cut_loop:
                cut_loop_node_count += 1
            if use_cycle_mccormick_cut_loop:
                cycle_mccormick_cut_loop_node_count += 1
            if use_cycle_sdp_cut_loop:
                cycle_sdp_cut_loop_node_count += 1
            if use_cycle_ms_cut_loop:
                cycle_ms_cut_loop_node_count += 1
            if use_obbt_bound_tightening:
                obbt_node_count += 1
            cut_loop_solve_count += child_loop.solve_count
            separated_cut_count += child_loop.separated_cut_count
            cycle_mccormick_separated_cut_count += (
                child_loop.cycle_mccormick_separated_cut_count
            )
            cycle_sdp_separated_cut_count += child_loop.cycle_sdp_separated_cut_count
            cycle_ms_separated_cut_count += child_loop.cycle_ms_separated_cut_count
            obbt_problem_count += child_loop.obbt_problem_count
            obbt_improved_bound_count += child_loop.obbt_improved_bound_count
            obbt_dual_improved_bound_count += (
                child_loop.obbt_dual_improved_bound_count
            )
            obbt_dual_bound_row_count += child_loop.obbt_dual_bound_row_count
            max_separated_cut_violation = max(
                max_separated_cut_violation,
                child_loop.max_separated_cut_violation,
            )
            max_cycle_mccormick_separated_violation = max(
                max_cycle_mccormick_separated_violation,
                child_loop.max_cycle_mccormick_separated_violation,
            )
            max_cycle_sdp_separated_violation = max(
                max_cycle_sdp_separated_violation,
                child_loop.max_cycle_sdp_separated_violation,
            )
            max_cycle_ms_separated_violation = max(
                max_cycle_ms_separated_violation,
                child_loop.max_cycle_ms_separated_violation,
            )
            max_final_cut_violation = max(
                max_final_cut_violation,
                child_loop.final_cut_violation,
            )
            max_final_cycle_mccormick_violation = max(
                max_final_cycle_mccormick_violation,
                child_loop.final_cycle_mccormick_violation,
            )
            max_final_cycle_sdp_violation = max(
                max_final_cycle_sdp_violation,
                child_loop.final_cycle_sdp_violation,
            )
            max_final_cycle_ms_violation = max(
                max_final_cycle_ms_violation,
                child_loop.final_cycle_ms_violation,
            )
            max_obbt_bound_improvement = max(
                max_obbt_bound_improvement,
                child_loop.max_obbt_bound_improvement,
            )
            max_obbt_dual_bound_improvement = max(
                max_obbt_dual_bound_improvement,
                child_loop.max_obbt_dual_bound_improvement,
            )
            max_obbt_bound_dual_abs = max(
                max_obbt_bound_dual_abs,
                child_loop.max_obbt_bound_dual_abs,
            )
            child = RingSpatialLeaf(counter, leaf.depth + 1, child_bounds, child_node, "open")
            heappush(heap, (child_node.objective_value, counter, child))

    leaves = terminal
    final_lower_bound = _global_lower_bound(leaves)
    if _gap_closed(upper_bound, final_lower_bound, gap_tolerance) and solved_nodes >= min_solved_nodes:
        status = "PASS"
    elif (
        not math.isfinite(final_lower_bound)
        or final_lower_bound > upper_bound + gap_tolerance
    ):
        status = "ORACLE_INCONSISTENT"
    else:
        status = "NODE_LIMIT"
    return _result(
        status,
        case,
        tap,
        upper_bound,
        solved_nodes,
        root,
        traces,
        leaves,
        use_cut_loop=use_cut_loop,
        use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
        use_cycle_discretized_mccormick_cut_loop=use_cycle_discretized_mccormick_cut_loop,
        use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
        use_obbt_bound_tightening=use_obbt_bound_tightening,
        use_obbt_dual_improvement=use_obbt_dual_improvement,
        use_kocuk_callback_policy=use_kocuk_callback_policy,
        cut_loop_node_count=cut_loop_node_count,
        cut_loop_solve_count=cut_loop_solve_count,
        separated_cut_count=separated_cut_count,
        max_separated_cut_violation=max_separated_cut_violation,
        max_final_cut_violation=max_final_cut_violation,
        cycle_mccormick_cut_loop_node_count=cycle_mccormick_cut_loop_node_count,
        cycle_mccormick_separated_cut_count=cycle_mccormick_separated_cut_count,
        max_cycle_mccormick_separated_violation=(
            max_cycle_mccormick_separated_violation
        ),
        max_final_cycle_mccormick_violation=max_final_cycle_mccormick_violation,
        cycle_sdp_cut_loop_node_count=cycle_sdp_cut_loop_node_count,
        cycle_sdp_separated_cut_count=cycle_sdp_separated_cut_count,
        max_cycle_sdp_separated_violation=max_cycle_sdp_separated_violation,
        max_final_cycle_sdp_violation=max_final_cycle_sdp_violation,
        cycle_ms_cut_loop_node_count=cycle_ms_cut_loop_node_count,
        cycle_ms_separated_cut_count=cycle_ms_separated_cut_count,
        max_cycle_ms_separated_violation=max_cycle_ms_separated_violation,
        max_final_cycle_ms_violation=max_final_cycle_ms_violation,
        obbt_node_count=obbt_node_count,
        obbt_problem_count=obbt_problem_count,
        obbt_improved_bound_count=obbt_improved_bound_count,
        max_obbt_bound_improvement=max_obbt_bound_improvement,
        obbt_dual_improved_bound_count=obbt_dual_improved_bound_count,
        max_obbt_dual_bound_improvement=max_obbt_dual_bound_improvement,
        obbt_dual_bound_row_count=obbt_dual_bound_row_count,
        max_obbt_bound_dual_abs=max_obbt_bound_dual_abs,
    )


def _result(
    status: str,
    case: RingACCase,
    tap: int,
    upper_bound: float,
    solved_nodes: int,
    root_bounds: Bounds,
    traces: tuple[RingSpatialNodeTrace, ...],
    leaves: tuple[RingSpatialLeaf, ...],
    *,
    use_cut_loop: bool,
    use_cycle_mccormick_cut_loop: bool,
    use_cycle_discretized_mccormick_cut_loop: bool,
    use_cycle_sdp_cut_loop: bool,
    use_obbt_bound_tightening: bool,
    use_obbt_dual_improvement: bool,
    use_kocuk_callback_policy: bool,
    cut_loop_node_count: int,
    cut_loop_solve_count: int,
    separated_cut_count: int,
    max_separated_cut_violation: float,
    max_final_cut_violation: float,
    cycle_mccormick_cut_loop_node_count: int,
    cycle_mccormick_separated_cut_count: int,
    max_cycle_mccormick_separated_violation: float,
    max_final_cycle_mccormick_violation: float,
    cycle_sdp_cut_loop_node_count: int,
    cycle_sdp_separated_cut_count: int,
    max_cycle_sdp_separated_violation: float,
    max_final_cycle_sdp_violation: float,
    cycle_ms_cut_loop_node_count: int,
    cycle_ms_separated_cut_count: int,
    max_cycle_ms_separated_violation: float,
    max_final_cycle_ms_violation: float,
    obbt_node_count: int,
    obbt_problem_count: int,
    obbt_improved_bound_count: int,
    max_obbt_bound_improvement: float,
    obbt_dual_improved_bound_count: int,
    max_obbt_dual_bound_improvement: float,
    obbt_dual_bound_row_count: int,
    max_obbt_bound_dual_abs: float,
) -> RingFixedTapSpatialBNBResult:
    lower_bound = _global_lower_bound(leaves)
    coverage = _coverage(root_bounds, leaves)
    solver_name = leaves[0].node.solver_name if leaves else "missing"
    selected_cycles = select_ring_cycles(case)
    detected_three_cycle_count = sum(
        1 for cycle in selected_cycles if len(cycle.cycle) == 3
    )
    detected_sdp_cycle_count = len(selected_cycles)
    cycle_callbacks_enabled = use_cycle_mccormick_cut_loop or use_cycle_sdp_cut_loop
    detected_cycle_lengths = _configured_cycle_lengths(case)
    supported_cycle_lengths = _supported_cycle_family_lengths(
        case,
        use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
        use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
    )
    sdp_supported_cycle_lengths = (
        supported_ring_sdp_cycle_lengths(case)
        if use_cycle_sdp_cut_loop
        else ()
    )
    scheduled_kocuk_cycle_family_count = sum(
        1 for cycle_length in detected_cycle_lengths
        if cycle_length in supported_cycle_lengths
    )
    unsupported_kocuk_cycle_family_count = (
        len(detected_cycle_lengths) - scheduled_kocuk_cycle_family_count
    )
    kocuk_cycle_topology_scope_status = _kocuk_cycle_topology_scope_status(
        case,
        detected_cycle_count=len(detected_cycle_lengths),
        unsupported_cycle_count=unsupported_kocuk_cycle_family_count,
        cycle_callbacks_enabled=cycle_callbacks_enabled,
    )
    scheduled_three_cycle_count = (
        detected_three_cycle_count
        if cycle_callbacks_enabled
        else 0
    )
    scheduled_sdp_cycle_count = (
        detected_sdp_cycle_count
        if use_cycle_sdp_cut_loop
        else 0
    )
    return RingFixedTapSpatialBNBResult(
        status=status if coverage.status == "PASS" else "COVERAGE_FAIL",
        tap=tap,
        solver_name=solver_name,
        kocuk_callback_policy_status=(
            "KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY"
            if use_kocuk_callback_policy
            else "DISABLED"
        ),
        cycle_callback_scheduler_status=(
            (
                "KOCUK_CONFIGURED_CYCLE_BASIS_THREE_CYCLE_SUBFAMILY_SCHEDULER"
                if case.cycle_family_mode == "cycle_basis"
                else "KOCUK_DETECTED_THREE_CYCLE_CALLBACK_SCHEDULER"
            )
            if cycle_callbacks_enabled
            else "DISABLED"
        ),
        detected_three_cycle_count=detected_three_cycle_count,
        scheduled_three_cycle_count=scheduled_three_cycle_count,
        sdp_cycle_callback_scheduler_status=(
            (
                "KOCUK_CONFIGURED_CYCLE_BASIS_SDP_CALLBACK_SCHEDULER"
                if case.cycle_family_mode == "cycle_basis"
                else "KOCUK_DETECTED_SUPPORTED_SDP_CYCLE_CALLBACK_SCHEDULER"
            )
            if use_cycle_sdp_cut_loop
            else "DISABLED"
        ),
        cycle_sdp_supported_family_status=(
            (
                "cycle_basis"
                if case.cycle_family_mode == "cycle_basis"
                else SUPPORTED_SDP_CYCLE_FAMILY
            )
            if use_cycle_sdp_cut_loop
            else "DISABLED"
        ),
        cycle_sdp_supported_cycle_lengths=sdp_supported_cycle_lengths,
        detected_sdp_cycle_count=detected_sdp_cycle_count,
        scheduled_sdp_cycle_count=scheduled_sdp_cycle_count,
        kocuk_cycle_family_scheduler_status=(
            (
                "KOCUK_CONFIGURED_CYCLE_BASIS_FAMILY_SCHEDULER"
                if case.cycle_family_mode == "cycle_basis"
                else "KOCUK_DETECTED_ALL_SIMPLE_CYCLE_FAMILY_SCHEDULER"
            )
            if cycle_callbacks_enabled and unsupported_kocuk_cycle_family_count == 0
            else
            "KOCUK_DETECTED_PARTIAL_CYCLE_FAMILY_SCHEDULER_UNSUPPORTED_CYCLES"
            if cycle_callbacks_enabled
            else "DISABLED"
        ),
        kocuk_cycle_topology_scope_status=kocuk_cycle_topology_scope_status,
        supported_kocuk_cycle_family_lengths=supported_cycle_lengths,
        detected_kocuk_cycle_family_count=len(detected_cycle_lengths),
        scheduled_kocuk_cycle_family_count=scheduled_kocuk_cycle_family_count,
        unsupported_kocuk_cycle_family_count=unsupported_kocuk_cycle_family_count,
        lower_bound=lower_bound,
        upper_bound=upper_bound,
        gap=upper_bound - lower_bound,
        solved_node_count=solved_nodes,
        leaf_count=len(leaves),
        coverage=coverage,
        traces=traces,
        leaves=leaves,
        cut_loop_status=(
            "DYNAMIC_AT_ENVELOPE_CUT_LOOP"
            if use_cut_loop
            else "STATIC_ALL_ANGLE_ENVELOPE_CUTS"
        ),
        cut_loop_node_count=cut_loop_node_count,
        cut_loop_solve_count=cut_loop_solve_count,
        separated_cut_count=separated_cut_count,
        max_separated_cut_violation=max_separated_cut_violation,
        max_final_cut_violation=max_final_cut_violation,
        cycle_mccormick_cut_loop_status=(
            "KOCUK_SEP_M_D_CYCLE_DISCRETIZED_CUT_LOOP"
            if use_cycle_mccormick_cut_loop
            and use_cycle_discretized_mccormick_cut_loop
            else
            "KOCUK_SEP_M_CYCLE_CUT_LOOP"
            if use_cycle_mccormick_cut_loop
            else "DISABLED"
        ),
        cycle_mccormick_cut_loop_node_count=cycle_mccormick_cut_loop_node_count,
        cycle_mccormick_separated_cut_count=cycle_mccormick_separated_cut_count,
        max_cycle_mccormick_separated_violation=(
            max_cycle_mccormick_separated_violation
        ),
        max_final_cycle_mccormick_violation=max_final_cycle_mccormick_violation,
        cycle_sdp_cut_loop_status=(
            "KOCUK_SEP_S_CYCLE_SDP_CUT_LOOP"
            if use_cycle_sdp_cut_loop
            else "DISABLED"
        ),
        cycle_sdp_cut_loop_node_count=cycle_sdp_cut_loop_node_count,
        cycle_sdp_separated_cut_count=cycle_sdp_separated_cut_count,
        max_cycle_sdp_separated_violation=max_cycle_sdp_separated_violation,
        max_final_cycle_sdp_violation=max_final_cycle_sdp_violation,
        cycle_ms_cut_loop_status=(
            "KOCUK_SEP_M_D_S_CYCLE_DISCRETIZED_MCCORMICK_SDP_CUT_LOOP"
            if use_cycle_mccormick_cut_loop
            and use_cycle_discretized_mccormick_cut_loop
            and use_cycle_sdp_cut_loop
            else
            "KOCUK_SEP_MS_CYCLE_MCCORMICK_SDP_CUT_LOOP"
            if use_cycle_mccormick_cut_loop and use_cycle_sdp_cut_loop
            else "DISABLED"
        ),
        cycle_ms_cut_loop_node_count=cycle_ms_cut_loop_node_count,
        cycle_ms_separated_cut_count=cycle_ms_separated_cut_count,
        max_cycle_ms_separated_violation=max_cycle_ms_separated_violation,
        max_final_cycle_ms_violation=max_final_cycle_ms_violation,
        obbt_status=(
            "KOCUK_OPTIMIZATION_AND_DUAL_BASED_BOUND_TIGHTENING"
            if use_obbt_bound_tightening and use_obbt_dual_improvement
            else
            "KOCUK_OPTIMIZATION_BASED_BOUND_TIGHTENING"
            if use_obbt_bound_tightening
            else "DISABLED"
        ),
        obbt_node_count=obbt_node_count,
        obbt_problem_count=obbt_problem_count,
        obbt_improved_bound_count=obbt_improved_bound_count,
        max_obbt_bound_improvement=max_obbt_bound_improvement,
        obbt_dual_improvement_status=(
            "KOCUK_DUAL_BASED_OBBT_IMPROVEMENT"
            if use_obbt_bound_tightening
            and use_obbt_dual_improvement
            and obbt_dual_improved_bound_count > 0
            else "KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT"
            if use_obbt_bound_tightening and use_obbt_dual_improvement
            else "DISABLED"
        ),
        obbt_dual_improved_bound_count=obbt_dual_improved_bound_count,
        max_obbt_dual_bound_improvement=max_obbt_dual_bound_improvement,
        obbt_dual_bound_row_count=obbt_dual_bound_row_count,
        max_obbt_bound_dual_abs=max_obbt_bound_dual_abs,
    )
