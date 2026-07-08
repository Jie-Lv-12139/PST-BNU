from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, permutations

from .ring_ac_pst import RingACCase


@dataclass(frozen=True)
class RingSimpleCycle:
    cycle: tuple[int, ...]
    branch_indices: tuple[int, ...]
    s_signs: tuple[int, ...]


RingThreeCycle = RingSimpleCycle


def _oriented_branch(
    case: RingACCase,
    from_bus: int,
    to_bus: int,
) -> tuple[int, int] | None:
    for idx, branch in enumerate(case.branches):
        if branch.from_bus == from_bus and branch.to_bus == to_bus:
            return idx, 1
        if branch.from_bus == to_bus and branch.to_bus == from_bus:
            return idx, -1
    return None


def find_ring_three_cycles(case: RingACCase) -> tuple[RingThreeCycle, ...]:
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
    case: RingACCase,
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


def find_ring_sdp_cycles(case: RingACCase) -> tuple[RingSimpleCycle, ...]:
    cycles: tuple[RingSimpleCycle, ...] = ()
    for cycle_size in range(3, case.bus_count + 1):
        cycles = cycles + find_ring_simple_cycles(case, cycle_size=cycle_size)
    return cycles
