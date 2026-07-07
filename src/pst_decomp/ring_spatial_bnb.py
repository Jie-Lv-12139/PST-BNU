from __future__ import annotations

from dataclasses import dataclass
from heapq import heappop, heappush

from .ring_ac_pst import RingACCase, solve_ring_fixed_tap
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
    lower_bound: float
    upper_bound: float
    gap: float
    solved_node_count: int
    leaf_count: int
    coverage: SpatialTreeCertificate
    traces: tuple[RingSpatialNodeTrace, ...]
    leaves: tuple[RingSpatialLeaf, ...]


def _interior_margin(value: float, interval: tuple[float, float]) -> float:
    lo, hi = interval
    return min(value - lo, hi - value)


def _safe_split(value: float, interval: tuple[float, float]) -> float:
    lo, hi = interval
    if value <= lo + 1e-7 or value >= hi - 1e-7:
        return 0.5 * (lo + hi)
    return value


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
        return c_name, _safe_split(node.c_values[branch_idx], bounds[c_name])
    return s_name, _safe_split(node.s_values[branch_idx], bounds[s_name])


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


def _global_lower_bound(leaves: tuple[RingSpatialLeaf, ...]) -> float:
    return min((leaf.node.objective_value for leaf in leaves), default=float("inf"))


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
    max_nodes: int = 16,
) -> RingFixedTapSpatialBNBResult:
    root = build_ring_root_bounds(case) if root_bounds is None else dict(root_bounds)
    ac_result = solve_ring_fixed_tap(case, tap)
    upper_bound = ring_ac_lifted_objective(case, ac_result)
    root_node = solve_ring_socp_node(case, tap, root)
    counter = 0
    solved_nodes = 1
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
        if upper_bound - lower_bound <= gap_tolerance:
            leaves = tuple(
                RingSpatialLeaf(leaf.leaf_id, leaf.depth, leaf.bounds, leaf.node, "gap")
                for leaf in frontier
            )
            return _result("PASS", tap, upper_bound, solved_nodes, root, traces, leaves)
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
        if (
            branch is None
            or leaf.node.max_angle_residual <= angle_tolerance
            or solved_nodes + 2 > max_nodes
        ):
            terminal = terminal + (
                RingSpatialLeaf(leaf.leaf_id, leaf.depth, leaf.bounds, leaf.node, "terminal"),
            )
            continue
        left_bounds, right_bounds = _split_bounds(leaf.bounds, branch[0], branch[1])
        for child_bounds in (left_bounds, right_bounds):
            counter += 1
            child_node = solve_ring_socp_node(case, tap, child_bounds)
            solved_nodes += 1
            child = RingSpatialLeaf(counter, leaf.depth + 1, child_bounds, child_node, "open")
            heappush(heap, (child_node.objective_value, counter, child))

    leaves = terminal
    status = "PASS" if upper_bound - _global_lower_bound(leaves) <= gap_tolerance else "NODE_LIMIT"
    return _result(status, tap, upper_bound, solved_nodes, root, traces, leaves)


def _result(
    status: str,
    tap: int,
    upper_bound: float,
    solved_nodes: int,
    root_bounds: Bounds,
    traces: tuple[RingSpatialNodeTrace, ...],
    leaves: tuple[RingSpatialLeaf, ...],
) -> RingFixedTapSpatialBNBResult:
    lower_bound = _global_lower_bound(leaves)
    coverage = _coverage(root_bounds, leaves)
    solver_name = leaves[0].node.solver_name if leaves else "missing"
    return RingFixedTapSpatialBNBResult(
        status=status if coverage.status == "PASS" else "COVERAGE_FAIL",
        tap=tap,
        solver_name=solver_name,
        lower_bound=lower_bound,
        upper_bound=upper_bound,
        gap=upper_bound - lower_bound,
        solved_node_count=solved_nodes,
        leaf_count=len(leaves),
        coverage=coverage,
        traces=traces,
        leaves=leaves,
    )
