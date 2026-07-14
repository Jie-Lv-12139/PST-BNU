from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, permutations
from typing import Protocol


class CycleBranch(Protocol):
    from_bus: int
    to_bus: int


class CycleNetwork(Protocol):
    bus_count: int
    branches: tuple[CycleBranch, ...]
    cycle_family_mode: str


def _is_active(branch: CycleBranch) -> bool:
    return int(getattr(branch, "status", 1)) > 0


@dataclass(frozen=True)
class RingSimpleCycle:
    cycle: tuple[int, ...]
    branch_indices: tuple[int, ...]
    s_signs: tuple[int, ...]


RingThreeCycle = RingSimpleCycle


def _oriented_branch(
    case: CycleNetwork,
    from_bus: int,
    to_bus: int,
) -> tuple[int, int] | None:
    for idx, branch in enumerate(case.branches):
        if not _is_active(branch):
            continue
        if branch.from_bus == from_bus and branch.to_bus == to_bus:
            return idx, 1
        if branch.from_bus == to_bus and branch.to_bus == from_bus:
            return idx, -1
    return None


def find_ring_three_cycles(case: CycleNetwork) -> tuple[RingThreeCycle, ...]:
    cycles: tuple[RingThreeCycle, ...] = ()
    for a_bus, b_bus, c_bus in combinations(range(case.bus_count), 3):
        edges = (
            _oriented_branch(case, a_bus, b_bus),
            _oriented_branch(case, b_bus, c_bus),
            _oriented_branch(case, c_bus, a_bus),
        )
        if any(edge is None for edge in edges):
            continue
        edge_ab, edge_bc, edge_ca = edges
        if edge_ab is None or edge_bc is None or edge_ca is None:
            continue
        cycles = cycles + (
            RingSimpleCycle(
                cycle=(a_bus, b_bus, c_bus),
                branch_indices=(edge_ab[0], edge_bc[0], edge_ca[0]),
                s_signs=(edge_ab[1], edge_bc[1], edge_ca[1]),
            ),
        )
    return cycles


def _canonical_cycle(cycle: tuple[int, ...]) -> tuple[int, ...]:
    options: tuple[tuple[int, ...], ...] = ()
    for ordered in (cycle, tuple(reversed(cycle))):
        rotations = tuple(
            ordered[idx:] + ordered[:idx]
            for idx in range(len(ordered))
        )
        options = options + rotations
    return min(options)


def find_ring_simple_cycles(
    case: CycleNetwork,
    *,
    cycle_size: int,
) -> tuple[RingSimpleCycle, ...]:
    if cycle_size < 3:
        raise ValueError("cycle_size must be at least 3")
    cycles: tuple[RingSimpleCycle, ...] = ()
    seen: frozenset[tuple[int, ...]] = frozenset()
    for node_set in combinations(range(case.bus_count), cycle_size):
        for ordered_tail in permutations(node_set[1:]):
            ordered = (node_set[0],) + ordered_tail
            edges = tuple(
                _oriented_branch(case, ordered[idx], ordered[(idx + 1) % cycle_size])
                for idx in range(cycle_size)
            )
            if any(edge is None for edge in edges):
                continue
            canonical = _canonical_cycle(ordered)
            if canonical in seen:
                continue
            branch_indices: tuple[int, ...] = ()
            s_signs: tuple[int, ...] = ()
            for edge in edges:
                if edge is None:
                    continue
                branch_indices = branch_indices + (edge[0],)
                s_signs = s_signs + (edge[1],)
            cycles = cycles + (
                RingSimpleCycle(
                    cycle=ordered,
                    branch_indices=branch_indices,
                    s_signs=s_signs,
                ),
            )
            seen = frozenset(set(seen) | {canonical})
    return cycles


def find_ring_sdp_cycles(case: CycleNetwork) -> tuple[RingSimpleCycle, ...]:
    cycles: tuple[RingSimpleCycle, ...] = ()
    for cycle_size in range(3, case.bus_count + 1):
        cycles = cycles + find_ring_simple_cycles(case, cycle_size=cycle_size)
    return cycles


def _branch_sign(
    case: CycleNetwork,
    branch_idx: int,
    from_bus: int,
    to_bus: int,
) -> int:
    branch = case.branches[branch_idx]
    if branch.from_bus == from_bus and branch.to_bus == to_bus:
        return 1
    if branch.from_bus == to_bus and branch.to_bus == from_bus:
        return -1
    raise ValueError(f"branch {branch_idx} does not connect {from_bus} and {to_bus}")


def _tree_path(
    case: CycleNetwork,
    adjacency: tuple[tuple[tuple[int, int], ...], ...],
    start: int,
    target: int,
) -> tuple[tuple[int, ...], tuple[int, ...]]:
    parent: dict[int, tuple[int, int] | None] = {start: None}
    frontier = [start]
    while frontier and target not in parent:
        node = frontier.pop()
        for neighbour, branch_idx in adjacency[node]:
            if neighbour in parent:
                continue
            parent[neighbour] = (node, branch_idx)
            frontier.append(neighbour)
    if target not in parent:
        raise ValueError(f"spanning forest has no path from {start} to {target}")

    reversed_nodes = [target]
    reversed_edges: list[int] = []
    node = target
    while node != start:
        predecessor = parent[node]
        if predecessor is None:
            raise ValueError("invalid spanning-tree predecessor chain")
        previous, branch_idx = predecessor
        reversed_edges.append(branch_idx)
        reversed_nodes.append(previous)
        node = previous
    return tuple(reversed(reversed_nodes)), tuple(reversed(reversed_edges))


def find_ring_cycle_basis(case: CycleNetwork) -> tuple[RingSimpleCycle, ...]:
    """Return a deterministic fundamental cycle basis in branch input order."""

    component_parent = list(range(case.bus_count))

    def find_component(node: int) -> int:
        while component_parent[node] != node:
            node = component_parent[node]
        return node

    tree_edges: list[int] = []
    non_tree_edges: list[int] = []
    for branch_idx, branch in enumerate(case.branches):
        if not _is_active(branch):
            continue
        from_root = find_component(branch.from_bus)
        to_root = find_component(branch.to_bus)
        if from_root == to_root:
            non_tree_edges.append(branch_idx)
            continue
        component_parent[to_root] = from_root
        tree_edges.append(branch_idx)

    adjacency_lists: list[list[tuple[int, int]]] = [
        [] for _ in range(case.bus_count)
    ]
    for branch_idx in tree_edges:
        branch = case.branches[branch_idx]
        adjacency_lists[branch.from_bus].append((branch.to_bus, branch_idx))
        adjacency_lists[branch.to_bus].append((branch.from_bus, branch_idx))
    adjacency = tuple(
        tuple(sorted(neighbours, key=lambda item: (item[0], item[1])))
        for neighbours in adjacency_lists
    )

    cycles: tuple[RingSimpleCycle, ...] = ()
    for branch_idx in non_tree_edges:
        branch = case.branches[branch_idx]
        path_nodes, path_edges = _tree_path(
            case,
            adjacency,
            branch.from_bus,
            branch.to_bus,
        )
        if len(path_nodes) < 3:
            continue
        path_signs = tuple(
            _branch_sign(case, edge_idx, path_nodes[idx], path_nodes[idx + 1])
            for idx, edge_idx in enumerate(path_edges)
        )
        closing_sign = _branch_sign(
            case,
            branch_idx,
            path_nodes[-1],
            path_nodes[0],
        )
        cycles = cycles + (
            RingSimpleCycle(
                cycle=path_nodes,
                branch_indices=path_edges + (branch_idx,),
                s_signs=path_signs + (closing_sign,),
            ),
        )
    return cycles


def select_ring_cycles(case: CycleNetwork) -> tuple[RingSimpleCycle, ...]:
    if case.cycle_family_mode == "all_simple":
        return find_ring_sdp_cycles(case)
    if case.cycle_family_mode == "cycle_basis":
        return find_ring_cycle_basis(case)
    raise ValueError(
        "cycle_family_mode must be either 'all_simple' or 'cycle_basis'"
    )


def select_ring_cycles_for_branches(
    case: CycleNetwork,
    required_branch_indices: tuple[int, ...] | None,
) -> tuple[RingSimpleCycle, ...]:
    cycles = select_ring_cycles(case)
    if required_branch_indices is None:
        return cycles
    required = frozenset(required_branch_indices)
    return tuple(
        cycle
        for cycle in cycles
        if required.intersection(cycle.branch_indices)
    )
