from __future__ import annotations

from dataclasses import dataclass
from itertools import product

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
    partition_count: int = 1
    discretized: bool = False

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


def _z_bound_key(z_index: int) -> str:
    return (
        "cij_0",
        "sij_0",
        "cij_1",
        "sij_1",
        "cij_2",
        "sij_2",
    )[z_index]


def _split_interval(interval: tuple[float, float]) -> tuple[tuple[float, float], ...]:
    lo, hi = interval
    midpoint = 0.5 * (lo + hi)
    return ((lo, midpoint), (midpoint, hi))


def _cycle_discretization_bounds(
    bounds: Bounds,
    split_variable_indices: tuple[int, ...],
) -> tuple[Bounds, ...]:
    unique_split_indices = tuple(dict.fromkeys(split_variable_indices))
    if any(index < 0 or index > 5 for index in unique_split_indices):
        raise ValueError("split_variable_indices must contain z indices from 0 to 5")
    z_bounds = _z_bounds(bounds)
    interval_options = tuple(
        _split_interval(interval) if index in unique_split_indices else (interval,)
        for index, interval in enumerate(z_bounds)
    )
    boxes: tuple[Bounds, ...] = ()
    for intervals in product(*interval_options):
        box = dict(bounds)
        for index, interval in enumerate(intervals):
            box[_z_bound_key(index)] = interval
        boxes = boxes + (box,)
    return boxes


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


def _separate_ring_cycle_discretized_polyhedra(
    *,
    case: RingACCase,
    partition_bounds: tuple[Bounds, ...],
    z_star: np.ndarray,
    tolerance: float,
    cut_id_prefix: str,
) -> tuple[RingCycleMcCormickCut, ...]:
    cycle = _root_ring_cycle(case)
    if cycle is None or not partition_bounds:
        return ()

    alpha = cp.Variable(6)
    beta = cp.Variable()
    constraints = [
        alpha <= 1.0,
        alpha >= -1.0,
    ]
    for box in partition_bounds:
        g_matrix, h_vector, equality_matrix = _cycle_mccormick_polyhedron(box)
        multipliers = cp.Variable(len(h_vector), nonneg=True)
        equality_multipliers = cp.Variable(2)
        stationarity = (
            cp.hstack([alpha, cp.Constant(np.zeros(4))])
            + g_matrix.T @ multipliers
            + equality_matrix.T @ equality_multipliers
        )
        constraints.append(stationarity == 0.0)
        constraints.append(beta <= -h_vector @ multipliers)

    problem = cp.Problem(cp.Maximize(beta - alpha @ z_star), constraints)
    solver = "CLARABEL" if "CLARABEL" in cp.installed_solvers() else None
    problem.solve(solver=solver)
    if problem.status not in SOLVED_STATUSES or problem.value is None:
        return ()
    violation = float(problem.value)
    if violation <= tolerance or alpha.value is None or beta.value is None:
        return ()
    return (
        RingCycleMcCormickCut(
            cut_id=f"{cut_id_prefix}_0",
            source="kocuk_sep_m_d_cycle_discretized_mccormick",
            cycle=cycle,
            alpha=tuple(float(value) for value in alpha.value),  # type: ignore[arg-type]
            beta=float(beta.value),
            violation=violation,
            solver_status=problem.status,
            partition_count=len(partition_bounds),
            discretized=True,
        ),
    )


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


def separate_ring_cycle_discretized_mccormick_cuts(
    case: RingACCase,
    bounds: Bounds,
    c_values: tuple[float, ...],
    s_values: tuple[float, ...],
    *,
    split_variable_indices: tuple[int, ...] = (0, 1, 4, 5),
    tolerance: float = 1e-7,
    cut_id_prefix: str = "cycle_mccormick_d_sep_ring_0",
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
    partition_bounds = _cycle_discretization_bounds(bounds, split_variable_indices)
    return _separate_ring_cycle_discretized_polyhedra(
        case=case,
        partition_bounds=partition_bounds,
        z_star=z_star,
        tolerance=tolerance,
        cut_id_prefix=cut_id_prefix,
    )
