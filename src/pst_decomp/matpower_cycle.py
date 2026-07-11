from __future__ import annotations

from dataclasses import dataclass

from .matpower_case import MatpowerCase


@dataclass(frozen=True)
class MatpowerCycleBranch:
    from_bus: int
    to_bus: int
    status: int


@dataclass(frozen=True)
class MatpowerCycleTopology:
    bus_count: int
    branches: tuple[MatpowerCycleBranch, ...]
    cycle_family_mode: str = "cycle_basis"


def build_matpower_cycle_topology(case: MatpowerCase) -> MatpowerCycleTopology:
    positions = {bus.bus_id: idx for idx, bus in enumerate(case.buses)}
    return MatpowerCycleTopology(
        bus_count=len(case.buses),
        branches=tuple(
            MatpowerCycleBranch(
                positions[branch.from_bus],
                positions[branch.to_bus],
                branch.status,
            )
            for branch in case.branches
        ),
    )
