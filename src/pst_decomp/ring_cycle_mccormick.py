from __future__ import annotations

from dataclasses import dataclass
from itertools import product

import cvxpy as cp
import numpy as np

from .ring_ac_pst import RingACCase
from .ring_cycle_topology import RingThreeCycle, find_ring_three_cycles
from .spatial_branching import Bounds

SOLVED_STATUSES = {"optimal", "optimal_inaccurate"}


@dataclass(frozen=True)
class RingCycleMcCormickCut:
    cut_id: str
    source: str
    cycle: tuple[int, int, int]
    branch_indices: tuple[int, int, int]
    s_signs: tuple[int, int, int]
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
        z = _z_values_for_cycle(c_values, s_values, self.branch_indices, self.s_signs)
        return float(sum(coeff * value for coeff, value in zip(self.alpha, z)))


def _z_values_for_cycle(
    c_values: tuple[float, ...],
    s_values: tuple[float, ...],
    branch_indices: tuple[int, int, int],
    s_signs: tuple[int, int, int],
) -> tuple[float, float, float, float, float, float]:
    return (
        c_values[branch_indices[0]],
        s_signs[0] * s_values[branch_indices[0]],
        c_values[branch_indices[1]],
        s_signs[1] * s_values[branch_indices[1]],
        c_values[branch_indices[2]],
        s_signs[2] * s_values[branch_indices[2]],
    )


def _z_values(
    c_values: tuple[float, ...],
    s_values: tuple[float, ...],
    cycle: RingThreeCycle,
) -> np.ndarray:
    return np.array(
        _z_values_for_cycle(c_values, s_values, cycle.branch_indices, cycle.s_signs),
        dtype=float,
    )


def _oriented_interval(interval: tuple[float, float], sign: int) -> tuple[float, float]:
    lo, hi = interval
    return (lo, hi) if sign > 0 else (-hi, -lo)


def _actual_interval(interval: tuple[float, float], sign: int) -> tuple[float, float]:
    lo, hi = interval
    return (lo, hi) if sign > 0 else (-hi, -lo)


def _z_bounds(bounds: Bounds, cycle: RingThreeCycle) -> tuple[tuple[float, float], ...]:
    values: tuple[tuple[float, float], ...] = ()
    for branch_idx, s_sign in zip(cycle.branch_indices, cycle.s_signs):
        values = values + (
            bounds[f"cij_{branch_idx}"],
            _oriented_interval(bounds[f"sij_{branch_idx}"], s_sign),
        )
    return values


def _z_bound_spec(cycle: RingThreeCycle, z_index: int) -> tuple[str, int]:
    branch_position = z_index // 2
    branch_idx = cycle.branch_indices[branch_position]
    if z_index % 2 == 0:
        return f"cij_{branch_idx}", 1
    return f"sij_{branch_idx}", cycle.s_signs[branch_position]


def _split_interval(interval: tuple[float, float]) -> tuple[tuple[float, float], ...]:
    lo, hi = interval
    midpoint = 0.5 * (lo + hi)
    return ((lo, midpoint), (midpoint, hi))


def _cycle_discretization_bounds(
    bounds: Bounds,
    cycle: RingThreeCycle,
    split_variable_indices: tuple[int, ...],
) -> tuple[Bounds, ...]:
    unique_split_indices = tuple(dict.fromkeys(split_variable_indices))
    if any(index < 0 or index > 5 for index in unique_split_indices):
        raise ValueError("split_variable_indices must contain z indices from 0 to 5")
    z_bounds = _z_bounds(bounds, cycle)
    interval_options = tuple(
        _split_interval(interval) if index in unique_split_indices else (interval,)
        for index, interval in enumerate(z_bounds)
    )
    boxes: tuple[Bounds, ...] = ()
    for intervals in product(*interval_options):
        box = dict(bounds)
        for index, interval in enumerate(intervals):
            key, sign = _z_bound_spec(cycle, index)
            box[key] = _actual_interval(interval, sign)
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
    cycle: RingThreeCycle,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rows: list[np.ndarray] = []
    rhs: list[float] = []
    z_bounds = _z_bounds(bounds, cycle)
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
    cycle: RingThreeCycle,
    partition_bounds: tuple[Bounds, ...],
    z_star: np.ndarray,
    tolerance: float,
    cut_id: str,
) -> tuple[RingCycleMcCormickCut, ...]:
    if not partition_bounds:
        return ()

    alpha = cp.Variable(6)
    beta = cp.Variable()
    constraints = [
        alpha <= 1.0,
        alpha >= -1.0,
    ]
    for box in partition_bounds:
        g_matrix, h_vector, equality_matrix = _cycle_mccormick_polyhedron(box, cycle)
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
            cut_id=cut_id,
            source="kocuk_sep_m_d_cycle_discretized_mccormick",
            cycle=cycle.cycle,
            branch_indices=cycle.branch_indices,
            s_signs=cycle.s_signs,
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
    cuts: tuple[RingCycleMcCormickCut, ...] = ()
    for cycle_idx, cycle in enumerate(find_ring_three_cycles(case)):
        z_star = _z_values(c_values, s_values, cycle)
        if not bool(np.all(np.isfinite(z_star))):
            continue
        if not all(
            np.isfinite(lo) and np.isfinite(hi) and lo < hi
            for lo, hi in _z_bounds(bounds, cycle)
        ):
            continue
        g_matrix, h_vector, equality_matrix = _cycle_mccormick_polyhedron(bounds, cycle)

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
            continue
        violation = float(problem.value)
        if violation <= tolerance or alpha.value is None or multipliers.value is None:
            continue
        coefficients = tuple(float(value) for value in alpha.value)
        beta = float(-h_vector @ multipliers.value)
        cuts = cuts + (
            RingCycleMcCormickCut(
                cut_id=f"{cut_id_prefix}_{cycle_idx}",
                source="kocuk_sep_m_cycle_mccormick",
                cycle=cycle.cycle,
                branch_indices=cycle.branch_indices,
                s_signs=cycle.s_signs,
                alpha=coefficients,  # type: ignore[arg-type]
                beta=beta,
                violation=violation,
                solver_status=problem.status,
            ),
        )
    return cuts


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
    cuts: tuple[RingCycleMcCormickCut, ...] = ()
    for cycle_idx, cycle in enumerate(find_ring_three_cycles(case)):
        z_star = _z_values(c_values, s_values, cycle)
        if not bool(np.all(np.isfinite(z_star))):
            continue
        if not all(
            np.isfinite(lo) and np.isfinite(hi) and lo < hi
            for lo, hi in _z_bounds(bounds, cycle)
        ):
            continue
        partition_bounds = _cycle_discretization_bounds(
            bounds,
            cycle,
            split_variable_indices,
        )
        cuts = cuts + _separate_ring_cycle_discretized_polyhedra(
            case=case,
            cycle=cycle,
            partition_bounds=partition_bounds,
            z_star=z_star,
            tolerance=tolerance,
            cut_id=f"{cut_id_prefix}_{cycle_idx}",
        )
    return cuts
