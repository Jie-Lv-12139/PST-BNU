from __future__ import annotations

import warnings
from dataclasses import dataclass

import cvxpy as cp
import numpy as np

from .ring_ac_pst import RingACCase
from .ring_cycle_topology import RingSimpleCycle, find_ring_sdp_cycles

SOLVED_STATUSES = {"optimal", "optimal_inaccurate"}
SUPPORTED_SDP_CYCLE_FAMILY = "all_simple_cycles"


def supported_ring_sdp_cycle_lengths(case: RingACCase) -> tuple[int, ...]:
    return tuple(sorted({len(cycle.cycle) for cycle in find_ring_sdp_cycles(case)}))


@dataclass(frozen=True)
class RingCycleSDPCut:
    cut_id: str
    source: str
    cycle: tuple[int, ...]
    branch_indices: tuple[int, ...]
    s_signs: tuple[int, ...]
    alpha: tuple[float, ...]
    beta: float
    violation: float
    solver_status: str

    def evaluate(
        self,
        c_values: tuple[float, ...],
        s_values: tuple[float, ...],
        v_sq_values: tuple[float, ...],
    ) -> float:
        z = tuple(
            value
            for branch_idx, s_sign in zip(self.branch_indices, self.s_signs)
            for value in (c_values[branch_idx], s_sign * s_values[branch_idx])
        ) + tuple(
            v_sq_values[bus_idx]
            for bus_idx in self.cycle
        )
        return float(sum(coeff * value for coeff, value in zip(self.alpha, z)))


def _z_values(
    c_values: tuple[float, ...],
    s_values: tuple[float, ...],
    v_sq_values: tuple[float, ...],
    cycle: RingSimpleCycle,
) -> np.ndarray:
    return np.array(
        tuple(
            value
            for branch_idx, s_sign in zip(cycle.branch_indices, cycle.s_signs)
            for value in (c_values[branch_idx], s_sign * s_values[branch_idx])
        )
        + tuple(v_sq_values[bus_idx] for bus_idx in cycle.cycle),
        dtype=float,
    )


def _add(matrix, row: int, col: int, value) -> None:
    matrix[row][col] = matrix[row][col] + value


def _cycle_sdp_dual_matrix(
    cycle: RingSimpleCycle,
    bus_count: int,
    alpha,
) -> list[list]:
    matrix = [[0.0 for _col in range(2 * bus_count)] for _row in range(2 * bus_count)]
    edge_buses = tuple(
        (cycle.cycle[idx], cycle.cycle[(idx + 1) % len(cycle.cycle)])
        for idx in range(len(cycle.cycle))
    )
    for edge_idx, (from_bus, to_bus) in enumerate(edge_buses):
        c_alpha = alpha[2 * edge_idx]
        s_alpha = alpha[2 * edge_idx + 1]
        _add(matrix, from_bus, to_bus, 0.5 * c_alpha)
        _add(matrix, to_bus, from_bus, 0.5 * c_alpha)
        _add(matrix, from_bus + bus_count, to_bus + bus_count, 0.5 * c_alpha)
        _add(matrix, to_bus + bus_count, from_bus + bus_count, 0.5 * c_alpha)
        _add(matrix, from_bus, to_bus + bus_count, 0.5 * s_alpha)
        _add(matrix, to_bus + bus_count, from_bus, 0.5 * s_alpha)
        _add(matrix, to_bus, from_bus + bus_count, -0.5 * s_alpha)
        _add(matrix, from_bus + bus_count, to_bus, -0.5 * s_alpha)
    for local_idx, bus_idx in enumerate(cycle.cycle):
        v_alpha = alpha[2 * len(cycle.branch_indices) + local_idx]
        _add(matrix, bus_idx, bus_idx, v_alpha)
        _add(matrix, bus_idx + bus_count, bus_idx + bus_count, v_alpha)
    return matrix


def separate_ring_cycle_sdp_cuts(
    case: RingACCase,
    c_values: tuple[float, ...],
    s_values: tuple[float, ...],
    v_sq_values: tuple[float, ...],
    *,
    tolerance: float = 1e-7,
    cut_id_prefix: str = "cycle_sdp_sep_ring_0",
) -> tuple[RingCycleSDPCut, ...]:
    cuts: tuple[RingCycleSDPCut, ...] = ()
    for cycle_idx, cycle in enumerate(find_ring_sdp_cycles(case)):
        z_star = _z_values(c_values, s_values, v_sq_values, cycle)
        if not bool(np.all(np.isfinite(z_star))):
            continue

        alpha = cp.Variable(3 * len(cycle.cycle))
        dual_matrix = cp.bmat(_cycle_sdp_dual_matrix(cycle, case.bus_count, alpha))
        problem = cp.Problem(
            cp.Maximize(-alpha @ z_star),
            [
                dual_matrix >> 0,
                alpha <= 1.0,
                alpha >= -1.0,
            ],
        )
        solver = "CLARABEL" if "CLARABEL" in cp.installed_solvers() else None
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            problem.solve(solver=solver)
        if problem.status not in SOLVED_STATUSES or problem.value is None:
            continue
        violation = float(problem.value)
        if violation <= tolerance or alpha.value is None:
            continue
        cuts = cuts + (
            RingCycleSDPCut(
                cut_id=f"{cut_id_prefix}_{cycle_idx}",
                source="kocuk_sep_s_cycle_sdp",
                cycle=cycle.cycle,
                branch_indices=cycle.branch_indices,
                s_signs=cycle.s_signs,
                alpha=tuple(float(value) for value in alpha.value),  # type: ignore[arg-type]
                beta=0.0,
                violation=violation,
                solver_status=problem.status,
            ),
        )
    return cuts
