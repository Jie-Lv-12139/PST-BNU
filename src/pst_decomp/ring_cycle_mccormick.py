from __future__ import annotations

from dataclasses import dataclass

import cvxpy as cp
import numpy as np

from .ring_ac_pst import RingACCase
from .spatial_branching import Bounds

SOLVED_STATUSES = {"optimal", "optimal_inaccurate"}


@dataclass(frozen=True)
class RingCycleMcCormickCut:
    cut_id: str
    source: str
    cycle: tuple[int, int, int]
    alpha: tuple[float, float, float, float, float, float]
    beta: float
    violation: float
    solver_status: str

    def evaluate(
        self,
        c_values: tuple[float, ...],
        s_values: tuple[float, ...],
    ) -> float:
        z = (
            c_values[0],
            s_values[0],
            c_values[1],
            s_values[1],
            c_values[2],
            s_values[2],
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


def _z_values(c_values: tuple[float, ...], s_values: tuple[float, ...]) -> np.ndarray:
    return np.array(
        [
            c_values[0],
            s_values[0],
            c_values[1],
            s_values[1],
            c_values[2],
            s_values[2],
        ],
        dtype=float,
    )


def _z_bounds(bounds: Bounds) -> tuple[tuple[float, float], ...]:
    return (
        bounds["cij_0"],
        bounds["sij_0"],
        bounds["cij_1"],
        bounds["sij_1"],
        bounds["cij_2"],
        bounds["sij_2"],
    )


def _append_mccormick_rows(
    rows: list[np.ndarray],
    rhs: list[float],
    *,
    x_idx: int,
    y_idx: int,
    w_idx: int,
    x_bounds: tuple[float, float],
    y_bounds: tuple[float, float],
) -> None:
    x_lo, x_hi = x_bounds
    y_lo, y_hi = y_bounds
    row = np.zeros(10)
    row[x_idx] = y_lo
    row[y_idx] = x_lo
    row[w_idx] = -1.0
    rows.append(row)
    rhs.append(x_lo * y_lo)

    row = np.zeros(10)
    row[x_idx] = y_hi
    row[y_idx] = x_hi
    row[w_idx] = -1.0
    rows.append(row)
    rhs.append(x_hi * y_hi)

    row = np.zeros(10)
    row[x_idx] = -y_lo
    row[y_idx] = -x_hi
    row[w_idx] = 1.0
    rows.append(row)
    rhs.append(-x_hi * y_lo)

    row = np.zeros(10)
    row[x_idx] = -y_hi
    row[y_idx] = -x_lo
    row[w_idx] = 1.0
    rows.append(row)
    rhs.append(-x_lo * y_hi)


def _cycle_mccormick_polyhedron(
    bounds: Bounds,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rows: list[np.ndarray] = []
    rhs: list[float] = []
    z_bounds = _z_bounds(bounds)
    for idx, (lo, hi) in enumerate(z_bounds):
        row = np.zeros(10)
        row[idx] = 1.0
        rows.append(row)
        rhs.append(hi)

        row = np.zeros(10)
        row[idx] = -1.0
        rows.append(row)
        rhs.append(-lo)

    product_terms = (
        (0, 4, 6),
        (1, 5, 7),
        (1, 4, 8),
        (0, 5, 9),
    )
    for x_idx, y_idx, w_idx in product_terms:
        _append_mccormick_rows(
            rows,
            rhs,
            x_idx=x_idx,
            y_idx=y_idx,
            w_idx=w_idx,
            x_bounds=z_bounds[x_idx],
            y_bounds=z_bounds[y_idx],
        )

    equalities = np.zeros((2, 10))
    equalities[0, 2] = 1.0
    equalities[0, 6] = -1.0
    equalities[0, 7] = 1.0
    equalities[1, 3] = -1.0
    equalities[1, 8] = -1.0
    equalities[1, 9] = -1.0
    return np.vstack(rows), np.array(rhs, dtype=float), equalities


def separate_ring_cycle_mccormick_cuts(
    case: RingACCase,
    bounds: Bounds,
    c_values: tuple[float, ...],
    s_values: tuple[float, ...],
    *,
    tolerance: float = 1e-7,
    cut_id_prefix: str = "cycle_mccormick_sep_ring_0",
) -> tuple[RingCycleMcCormickCut, ...]:
    cycle = _root_ring_cycle(case)
    if cycle is None:
        return ()
    z_star = _z_values(c_values, s_values)
    if not bool(np.all(np.isfinite(z_star))):
        return ()
    if not all(
        np.isfinite(lo) and np.isfinite(hi) and lo < hi
        for lo, hi in _z_bounds(bounds)
    ):
        return ()
    g_matrix, h_vector, equality_matrix = _cycle_mccormick_polyhedron(bounds)

    alpha = cp.Variable(6)
    multipliers = cp.Variable(len(h_vector), nonneg=True)
    equality_multipliers = cp.Variable(2)
    objective = cp.Maximize(-h_vector @ multipliers - alpha @ z_star)
    stationarity = (
        cp.hstack([alpha, cp.Constant(np.zeros(4))])
        + g_matrix.T @ multipliers
        + equality_matrix.T @ equality_multipliers
    )
    problem = cp.Problem(
        objective,
        [
            stationarity == 0.0,
            alpha <= 1.0,
            alpha >= -1.0,
        ],
    )
    solver = "CLARABEL" if "CLARABEL" in cp.installed_solvers() else None
    problem.solve(solver=solver)
    if problem.status not in SOLVED_STATUSES or problem.value is None:
        return ()
    violation = float(problem.value)
    if violation <= tolerance or alpha.value is None or multipliers.value is None:
        return ()
    coefficients = tuple(float(value) for value in alpha.value)
    beta = float(-h_vector @ multipliers.value)
    return (
        RingCycleMcCormickCut(
            cut_id=f"{cut_id_prefix}_0",
            source="kocuk_sep_m_cycle_mccormick",
            cycle=cycle,
            alpha=coefficients,  # type: ignore[arg-type]
            beta=beta,
            violation=violation,
            solver_status=problem.status,
        ),
    )
