from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

from .ring_ac_pst import RingACCase


@dataclass(frozen=True)
class RingThreeCycle:
    cycle: tuple[int, int, int]
    branch_indices: tuple[int, int, int]
    s_signs: tuple[int, int, int]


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
            RingThreeCycle(
                cycle=(a_bus, b_bus, c_bus),
                branch_indices=(edge_ab[0], edge_bc[0], edge_ca[0]),
                s_signs=(edge_ab[1], edge_bc[1], edge_ca[1]),
            ),
        )
    return cycles
