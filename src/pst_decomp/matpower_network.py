from __future__ import annotations

import cmath
import itertools
import math
from dataclasses import dataclass
from typing import Sequence

from .matpower_case import MatpowerBranch, MatpowerCase


@dataclass(frozen=True)
class PSTDevice:
    branch_index: int
    tap_values: tuple[int, ...]
    step_deg: float

    def __post_init__(self) -> None:
        if self.branch_index < 0:
            raise ValueError("PST branch index must be nonnegative")
        if not self.tap_values or 0 not in self.tap_values:
            raise ValueError("PST tap domain must be nonempty and include zero")
        if len(frozenset(self.tap_values)) != len(self.tap_values):
            raise ValueError("PST tap values must be unique")
        if tuple(sorted(self.tap_values)) != self.tap_values:
            raise ValueError("PST tap values must be ordered")
        if frozenset(self.tap_values) != frozenset(-tap for tap in self.tap_values):
            raise ValueError("PST tap domain must be symmetric")
        if not math.isfinite(self.step_deg) or self.step_deg <= 0.0:
            raise ValueError("PST step size must be positive and finite")

    def shift_deg(self, tap: int) -> float:
        if tap not in self.tap_values:
            raise ValueError(f"tap {tap} is outside the PST domain")
        return float(tap) * self.step_deg


@dataclass(frozen=True)
class MatpowerPSTCase:
    network: MatpowerCase
    pst_devices: tuple[PSTDevice, ...]

    def __post_init__(self) -> None:
        if not self.pst_devices:
            raise ValueError("at least one PST device is required")
        indices = tuple(device.branch_index for device in self.pst_devices)
        if len(frozenset(indices)) != len(indices):
            raise ValueError("at most one PST device may occupy a branch")
        cycle_indices = frozenset(cycle_branch_indices(self.network))
        for device in self.pst_devices:
            if device.branch_index >= len(self.network.branches):
                raise ValueError("PST branch index is outside the network")
            if self.network.branches[device.branch_index].status <= 0:
                raise ValueError("PST must occupy an active branch")
            if device.branch_index not in cycle_indices:
                raise ValueError("PST must occupy a cycle branch")

    @property
    def tap_vector_count(self) -> int:
        return math.prod(len(device.tap_values) for device in self.pst_devices)

    def tap_vectors(self) -> tuple[tuple[int, ...], ...]:
        return tuple(
            tuple(int(value) for value in values)
            for values in itertools.product(
                *(device.tap_values for device in self.pst_devices)
            )
        )

    def validate_tap_vector(self, tap_vector: Sequence[int]) -> tuple[int, ...]:
        taps = tuple(int(value) for value in tap_vector)
        if len(taps) != len(self.pst_devices):
            raise ValueError("tap vector width does not match the PST count")
        for device, tap in zip(self.pst_devices, taps):
            if tap not in device.tap_values:
                raise ValueError(f"tap {tap} is outside the PST domain")
        return taps

    def tap_cost(self, tap_vector: Sequence[int]) -> float:
        self.validate_tap_vector(tap_vector)
        return 0.0

    def branch_shift_deg(
        self,
        branch_index: int,
        tap_vector: Sequence[int],
    ) -> float:
        taps = self.validate_tap_vector(tap_vector)
        if branch_index < 0 or branch_index >= len(self.network.branches):
            raise ValueError("branch index is outside the network")
        shift = self.network.branches[branch_index].angle_deg
        additions = tuple(
            device.shift_deg(tap)
            for device, tap in zip(self.pst_devices, taps)
            if device.branch_index == branch_index
        )
        return float(shift + sum(additions))


@dataclass(frozen=True)
class BranchAdmittance:
    yff: complex
    yft: complex
    ytf: complex
    ytt: complex


def branch_admittance(
    branch: MatpowerBranch,
    *,
    shift_deg: float,
) -> BranchAdmittance:
    impedance = complex(branch.r_pu, branch.x_pu)
    if abs(impedance) <= 1e-15:
        raise ValueError("branch series impedance must be nonzero")
    series = 1.0 / impedance
    charging = complex(0.0, branch.b_pu / 2.0)
    tap = branch.effective_ratio * cmath.exp(1j * math.radians(shift_deg))
    ytt = series + charging
    yff = ytt / (tap * tap.conjugate())
    yft = -series / tap.conjugate()
    ytf = -series / tap
    return BranchAdmittance(yff=yff, yft=yft, ytf=ytf, ytt=ytt)


def cycle_branch_indices(case: MatpowerCase) -> tuple[int, ...]:
    return tuple(
        branch_index
        for branch_index, branch in enumerate(case.branches)
        if branch.status > 0
        and _path_exists_without_branch(
            case,
            branch.from_bus,
            branch.to_bus,
            excluded_branch_index=branch_index,
        )
    )


def select_minimum_rating_cycle_branch(case: MatpowerCase) -> int:
    candidates = tuple(
        (case.branches[index].rate_a_mva, index)
        for index in cycle_branch_indices(case)
        if case.branches[index].rate_a_mva > 0.0
    )
    if not candidates:
        raise ValueError("no rated cycle branch is available for PST placement")
    return min(candidates)[1]


def _path_exists_without_branch(
    case: MatpowerCase,
    start: int,
    target: int,
    *,
    excluded_branch_index: int,
) -> bool:
    edges = tuple(
        (branch.from_bus, branch.to_bus)
        for index, branch in enumerate(case.branches)
        if branch.status > 0 and index != excluded_branch_index
    )
    visited = frozenset()
    frontier = frozenset({start})
    while frontier:
        if target in frontier:
            return True
        visited = visited | frontier
        neighbors = frozenset(
            neighbor
            for left, right in edges
            for node, neighbor in ((left, right), (right, left))
            if node in frontier
        )
        frontier = neighbors - visited
    return False
