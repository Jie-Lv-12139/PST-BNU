from __future__ import annotations

import warnings
from dataclasses import dataclass

import cvxpy as cp
import numpy as np

from .ring_ac_pst import RingACCase

SOLVED_STATUSES = {"optimal", "optimal_inaccurate"}


@dataclass(frozen=True)
class RingCycleSDPCut:
    cut_id: str
    source: str
    cycle: tuple[int, int, int]
    alpha: tuple[float, float, float, float, float, float, float, float, float]
    beta: float
    violation: float
    solver_status: str

    def evaluate(
        self,
        c_values: tuple[float, ...],
        s_values: tuple[float, ...],
        v_sq_values: tuple[float, ...],
    ) -> float:
        z = (
            c_values[0],
            s_values[0],
            c_values[1],
            s_values[1],
            c_values[2],
            s_values[2],
            v_sq_values[0],
            v_sq_values[1],
            v_sq_values[2],
        )
        return float(sum(coeff * value for coeff, value in zip(self.alpha, z)))


def _root_ring_cycle(case: RingACCase) -> tuple[int, int, int] | None:
    if case.bus_count != 3 or case.branch_count != 3:
        return None
    if tuple((branch.from_bus, branch.to_bus) for branch in case.branches) != (
        (0, 1),
        (1, 2),
        (2, 0),
    ):
        return None
    return (0, 1, 2)


def _z_values(
    c_values: tuple[float, ...],
    s_values: tuple[float, ...],
    v_sq_values: tuple[float, ...],
) -> np.ndarray:
    return np.array(
        [
            c_values[0],
            s_values[0],
            c_values[1],
            s_values[1],
            c_values[2],
            s_values[2],
            v_sq_values[0],
            v_sq_values[1],
            v_sq_values[2],
        ],
        dtype=float,
    )


def _add(matrix, row: int, col: int, value) -> None:
    matrix[row][col] = matrix[row][col] + value


def _cycle_sdp_dual_matrix(alpha) -> list[list]:
    bus_count = 3
    matrix = [[0.0 for _col in range(2 * bus_count)] for _row in range(2 * bus_count)]
    branches = ((0, 1), (1, 2), (2, 0))
    for branch_idx, (from_bus, to_bus) in enumerate(branches):
        c_alpha = alpha[2 * branch_idx]
        s_alpha = alpha[2 * branch_idx + 1]
        _add(matrix, from_bus, to_bus, 0.5 * c_alpha)
        _add(matrix, to_bus, from_bus, 0.5 * c_alpha)
        _add(matrix, from_bus + bus_count, to_bus + bus_count, 0.5 * c_alpha)
        _add(matrix, to_bus + bus_count, from_bus + bus_count, 0.5 * c_alpha)
        _add(matrix, from_bus, to_bus + bus_count, 0.5 * s_alpha)
        _add(matrix, to_bus + bus_count, from_bus, 0.5 * s_alpha)
        _add(matrix, to_bus, from_bus + bus_count, -0.5 * s_alpha)
        _add(matrix, from_bus + bus_count, to_bus, -0.5 * s_alpha)
    for bus_idx in range(bus_count):
        v_alpha = alpha[6 + bus_idx]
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
    cycle = _root_ring_cycle(case)
    if cycle is None:
        return ()
    z_star = _z_values(c_values, s_values, v_sq_values)
    if not bool(np.all(np.isfinite(z_star))):
        return ()

    alpha = cp.Variable(9)
    dual_matrix = cp.bmat(_cycle_sdp_dual_matrix(alpha))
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
        return ()
    violation = float(problem.value)
    if violation <= tolerance or alpha.value is None:
        return ()
    return (
        RingCycleSDPCut(
            cut_id=f"{cut_id_prefix}_0",
            source="kocuk_sep_s_cycle_sdp",
            cycle=cycle,
            alpha=tuple(float(value) for value in alpha.value),  # type: ignore[arg-type]
            beta=0.0,
            violation=violation,
            solver_status=problem.status,
        ),
    )
