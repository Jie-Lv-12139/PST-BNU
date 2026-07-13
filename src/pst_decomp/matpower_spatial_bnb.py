from __future__ import annotations

import heapq
import math
from dataclasses import dataclass
from typing import Sequence

from .matpower_acopf import MatpowerACOPFResult, solve_fixed_tap_acopf
from .matpower_kocuk import (
    MatpowerKocukCutLoopResult,
    MatpowerKocukNodeResult,
    SOLVED_STATUSES,
    build_matpower_root_bounds,
    solve_matpower_kocuk_root_cut_loop,
)
from .matpower_network import MatpowerPSTCase
from .matpower_obbt import MatpowerOBBTResult, solve_matpower_obbt_bounds
from .parametric_obbt import ParametricOBBTCut
from .spatial_branching import Bounds
from .spatial_tree import SpatialTreeCertificate, SpatialTreeLeaf, certify_box_partition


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
    missing_dual_leaf_count: int
    max_dual_objective_gap: float
    parametric_obbt_cut_count: int
    obbt_solver_failure_count: int = 0
    min_cycle_sdp_eigenvalue: float = float("inf")
    cycle_mccormick_cut_count: int = 0
    cycle_discretized_mccormick_cut_count: int = 0
    cycle_sdp_cut_count: int = 0


@dataclass(frozen=True)
class _NodeSolve:
    node: MatpowerKocukNodeResult
    loop: MatpowerKocukCutLoopResult
    obbt: MatpowerOBBTResult | None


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
    solver_name: str = "CLARABEL",
    parametric_obbt_cuts: tuple[ParametricOBBTCut, ...] = (),
) -> MatpowerFixedTapSpatialBNBResult:
    if relative_gap_tolerance < 0.0 or angle_tolerance < 0.0:
        raise ValueError("spatial tolerances must be nonnegative")
    if min_solved_nodes < 1:
        raise ValueError("min_solved_nodes must be positive")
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
    ac_result = solve_fixed_tap_acopf(
        study,
        taps,
        time_limit_seconds=ac_time_limit_seconds,
    )
    upper_bound = ac_result.objective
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
        parametric_obbt_cuts=parametric_obbt_cuts,
    )
    root_leaf = MatpowerSpatialLeaf(0, 0, root, root_solve.node, "open")
    heap: list[tuple[float, int, MatpowerSpatialLeaf]] = [
        (root_solve.node.lower_bound, 0, root_leaf)
    ]
    terminal: tuple[MatpowerSpatialLeaf, ...] = ()
    traces: tuple[MatpowerSpatialNodeTrace, ...] = ()
    solved_nodes = 1
    counter = 0
    metrics = _metrics_from_solve(root_solve)

    while heap:
        frontier = terminal + tuple(item[2] for item in heap)
        lower_bound = _global_lower_bound(frontier)
        if _gap_closed(
            upper_bound,
            lower_bound,
            relative_gap_tolerance,
        ) and solved_nodes >= min_solved_nodes:
            leaves = tuple(
                MatpowerSpatialLeaf(
                    leaf.leaf_id, leaf.depth, leaf.bounds, leaf.node, "gap"
                )
                for leaf in frontier
            )
            return _result(
                "PASS", study, taps, upper_bound, solved_nodes, root,
                leaves, traces, ac_result, use_kocuk_callback_policy, metrics,
                len(parametric_obbt_cuts),
            )

        _bound, _order, leaf = heapq.heappop(heap)
        if leaf.node.solver_status not in SOLVED_STATUSES:
            terminal += (_with_termination(leaf, "solver_status"),)
            continue
        if (
            leaf.node.lower_bound >= upper_bound - 1e-7
            and solved_nodes >= min_solved_nodes
        ):
            terminal += (_with_termination(leaf, "bound"),)
            continue
        branch = _branch_variable(leaf.node, leaf.bounds)
        node_budget_hit = max_nodes is not None and solved_nodes + 2 > max_nodes
        if (
            branch is None
            or leaf.node.max_angle_residual <= angle_tolerance
            or node_budget_hit
        ):
            termination = "node_limit" if node_budget_hit else "angle"
            terminal += (_with_termination(leaf, termination),)
            continue

        variable, split_value = branch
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
        for child_bounds in _split_bounds(leaf.bounds, variable, split_value):
            counter += 1
            child = _solve_node(
                study,
                taps,
                child_bounds,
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
                parametric_obbt_cuts=parametric_obbt_cuts,
            )
            solved_nodes += 1
            metrics = _add_metrics(metrics, _metrics_from_solve(child))
            child_leaf = MatpowerSpatialLeaf(
                counter,
                leaf.depth + 1,
                child_bounds,
                child.node,
                "open",
            )
            heapq.heappush(heap, (child.node.lower_bound, counter, child_leaf))

    lower_bound = _global_lower_bound(terminal)
    status = "PASS" if _gap_closed(
        upper_bound, lower_bound, relative_gap_tolerance
    ) else "NODE_LIMIT_OR_STALLED"
    return _result(
        status, study, taps, upper_bound, solved_nodes, root,
        terminal, traces, ac_result, use_kocuk_callback_policy, metrics,
        len(parametric_obbt_cuts),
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
    parametric_obbt_cuts,
) -> _NodeSolve:
    obbt = None
    solve_bounds = bounds
    if use_obbt_bound_tightening:
        obbt = solve_matpower_obbt_bounds(
            study,
            taps,
            bounds,
            use_dual_improvement=use_obbt_dual_improvement,
            improvement_tolerance=max(1e-7, cut_tolerance),
            parametric_obbt_cuts=parametric_obbt_cuts,
        )
        solve_bounds = obbt.bounds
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
        leaf.leaf_id, leaf.depth, leaf.bounds, leaf.node, termination
    )


def _global_lower_bound(leaves) -> float:
    return min((leaf.node.lower_bound for leaf in leaves), default=float("inf"))


def _gap_closed(upper_bound, lower_bound, tolerance) -> bool:
    if not math.isfinite(upper_bound) or not math.isfinite(lower_bound):
        return False
    if lower_bound > upper_bound + 1e-4:
        return False
    return max(0.0, upper_bound - lower_bound) / max(abs(upper_bound), 1.0) <= tolerance


def _coverage(root, leaves) -> SpatialTreeCertificate:
    return certify_box_partition(
        root,
        tuple(SpatialTreeLeaf(leaf.leaf_id, leaf.depth, leaf.bounds) for leaf in leaves),
    )


def _metrics_from_solve(
    solve: _NodeSolve,
) -> tuple[int, int, int, int, int, int, int, int, int, float]:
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
) -> MatpowerFixedTapSpatialBNBResult:
    lower_bound = _global_lower_bound(leaves)
    absolute_gap = max(0.0, upper_bound - lower_bound)
    relative_gap = absolute_gap / max(abs(upper_bound), 1.0)
    dual_backed = sum(leaf.node.dual_available for leaf in leaves)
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
        missing_dual_leaf_count=len(leaves) - dual_backed,
        max_dual_objective_gap=max(
            (leaf.node.dual_objective_gap for leaf in leaves),
            default=float("inf"),
        ),
        parametric_obbt_cut_count=parametric_obbt_cut_count,
        obbt_solver_failure_count=metrics[8],
        min_cycle_sdp_eigenvalue=metrics[9],
        cycle_mccormick_cut_count=metrics[3],
        cycle_discretized_mccormick_cut_count=metrics[4],
        cycle_sdp_cut_count=metrics[5],
    )
