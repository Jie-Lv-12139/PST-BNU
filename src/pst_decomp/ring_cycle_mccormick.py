from __future__ import annotations

from dataclasses import dataclass
from itertools import product

import cvxpy as cp
import numpy as np

from .ring_ac_pst import RingACCase
from .ring_cycle_topology import RingSimpleCycle, find_ring_sdp_cycles
from .spatial_branching import Bounds

SOLVED_STATUSES = {"optimal", "optimal_inaccurate"}


@dataclass(frozen=True)
class RingCycleMcCormickCut:
    cut_id: str
    source: str
    cycle: tuple[int, ...]
    branch_indices: tuple[int, ...]
    s_signs: tuple[int, ...]
    alpha: tuple[float, ...]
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
    branch_indices: tuple[int, ...],
    s_signs: tuple[int, ...],
) -> tuple[float, ...]:
    return tuple(
        value
        for branch_idx, s_sign in zip(branch_indices, s_signs)
        for value in (c_values[branch_idx], s_sign * s_values[branch_idx])
    )


def _z_values(
    c_values: tuple[float, ...],
    s_values: tuple[float, ...],
    cycle: RingSimpleCycle,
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


def _z_bounds(bounds: Bounds, cycle: RingSimpleCycle) -> tuple[tuple[float, float], ...]:
    values: tuple[tuple[float, float], ...] = ()
    for branch_idx, s_sign in zip(cycle.branch_indices, cycle.s_signs):
        values = values + (
            bounds[f"cij_{branch_idx}"],
            _oriented_interval(bounds[f"sij_{branch_idx}"], s_sign),
        )
    return values


def _z_bound_spec(cycle: RingSimpleCycle, z_index: int) -> tuple[str, int]:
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
    cycle: RingSimpleCycle,
    split_variable_indices: tuple[int, ...],
) -> tuple[Bounds, ...]:
    unique_split_indices = tuple(dict.fromkeys(split_variable_indices))
    z_dim = 2 * len(cycle.cycle)
    if any(index < 0 or index >= z_dim for index in unique_split_indices):
        raise ValueError("split_variable_indices must contain valid cycle z indices")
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
    total_vars: int,
    x_idx: int,
    y_idx: int,
    w_idx: int,
    x_bounds: tuple[float, float],
    y_bounds: tuple[float, float],
) -> None:
    x_lo, x_hi = x_bounds
    y_lo, y_hi = y_bounds
    row = np.zeros(total_vars)
    row[x_idx] = y_lo
    row[y_idx] = x_lo
    row[w_idx] = -1.0
    rows.append(row)
    rhs.append(x_lo * y_lo)

    row = np.zeros(total_vars)
    row[x_idx] = y_hi
    row[y_idx] = x_hi
    row[w_idx] = -1.0
    rows.append(row)
    rhs.append(x_hi * y_hi)

    row = np.zeros(total_vars)
    row[x_idx] = -y_lo
    row[y_idx] = -x_hi
    row[w_idx] = 1.0
    rows.append(row)
    rhs.append(-x_hi * y_lo)

    row = np.zeros(total_vars)
    row[x_idx] = -y_hi
    row[y_idx] = -x_lo
    row[w_idx] = 1.0
    rows.append(row)
    rhs.append(-x_lo * y_hi)


def _cycle_mccormick_polyhedron(
    bounds: Bounds,
    cycle: RingSimpleCycle,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    if len(cycle.cycle) == 3:
        return _three_cycle_mccormick_polyhedron(bounds, cycle)

    rows: list[np.ndarray] = []
    rhs: list[float] = []
    z_bounds = _z_bounds(bounds, cycle)
    z_dim = len(z_bounds)
    cycle_len = len(cycle.cycle)
    if cycle_len < 3:
        raise ValueError("cycle must contain at least three buses")
    multiply_count = cycle_len - 2
    aux_dim = 6 * multiply_count
    total_vars = z_dim + aux_dim
    prefix_bounds = z_bounds[0], z_bounds[1]
    equality_rows: list[np.ndarray] = []

    def add_bound(var_idx: int, interval: tuple[float, float]) -> None:
        lo, hi = interval
        row = np.zeros(total_vars)
        row[var_idx] = 1.0
        rows.append(row)
        rhs.append(hi)

        row = np.zeros(total_vars)
        row[var_idx] = -1.0
        rows.append(row)
        rhs.append(-lo)

    for idx, (lo, hi) in enumerate(z_bounds):
        add_bound(idx, (lo, hi))

    for step in range(multiply_count):
        edge_idx = step + 1
        base_idx = z_dim + 6 * step
        real_out_idx = base_idx
        imag_out_idx = base_idx + 1
        rr_idx = base_idx + 2
        ii_idx = base_idx + 3
        ir_idx = base_idx + 4
        ri_idx = base_idx + 5
        real_in_idx = 2 * step if step == 0 else z_dim + 6 * (step - 1)
        imag_in_idx = real_in_idx + 1
        edge_real_idx = 2 * edge_idx
        edge_imag_idx = edge_real_idx + 1
        real_in_bounds, imag_in_bounds = prefix_bounds
        edge_real_bounds = z_bounds[edge_real_idx]
        edge_imag_bounds = z_bounds[edge_imag_idx]
        real_out_bounds = _add_intervals(
            _multiply_intervals(real_in_bounds, edge_real_bounds),
            _negate_interval(_multiply_intervals(imag_in_bounds, edge_imag_bounds)),
        )
        imag_out_bounds = _add_intervals(
            _multiply_intervals(imag_in_bounds, edge_real_bounds),
            _multiply_intervals(real_in_bounds, edge_imag_bounds),
        )
        add_bound(real_out_idx, real_out_bounds)
        add_bound(imag_out_idx, imag_out_bounds)
        for x_idx, y_idx, w_idx, x_bounds, y_bounds in (
            (real_in_idx, edge_real_idx, rr_idx, real_in_bounds, edge_real_bounds),
            (imag_in_idx, edge_imag_idx, ii_idx, imag_in_bounds, edge_imag_bounds),
            (imag_in_idx, edge_real_idx, ir_idx, imag_in_bounds, edge_real_bounds),
            (real_in_idx, edge_imag_idx, ri_idx, real_in_bounds, edge_imag_bounds),
        ):
            _append_mccormick_rows(
                rows,
                rhs,
                total_vars=total_vars,
                x_idx=x_idx,
                y_idx=y_idx,
                w_idx=w_idx,
                x_bounds=x_bounds,
                y_bounds=y_bounds,
            )
        row = np.zeros(total_vars)
        row[real_out_idx] = 1.0
        row[rr_idx] = -1.0
        row[ii_idx] = 1.0
        equality_rows.append(row)

        row = np.zeros(total_vars)
        row[imag_out_idx] = 1.0
        row[ir_idx] = -1.0
        row[ri_idx] = -1.0
        equality_rows.append(row)
        prefix_bounds = real_out_bounds, imag_out_bounds

    last_real_idx = z_dim - 2
    last_imag_idx = z_dim - 1
    final_real_idx = z_dim + 6 * (multiply_count - 1)
    final_imag_idx = final_real_idx + 1
    row = np.zeros(total_vars)
    row[final_real_idx] = 1.0
    row[last_real_idx] = -1.0
    equality_rows.append(row)

    row = np.zeros(total_vars)
    row[final_imag_idx] = 1.0
    row[last_imag_idx] = 1.0
    equality_rows.append(row)
    return (
        np.vstack(rows),
        np.array(rhs, dtype=float),
        np.vstack(equality_rows),
    )


def _three_cycle_mccormick_polyhedron(
    bounds: Bounds,
    cycle: RingSimpleCycle,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rows: list[np.ndarray] = []
    rhs: list[float] = []
    z_bounds = _z_bounds(bounds, cycle)
    total_vars = 10
    for idx, (lo, hi) in enumerate(z_bounds):
        row = np.zeros(total_vars)
        row[idx] = 1.0
        rows.append(row)
        rhs.append(hi)

        row = np.zeros(total_vars)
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
            total_vars=total_vars,
            x_idx=x_idx,
            y_idx=y_idx,
            w_idx=w_idx,
            x_bounds=z_bounds[x_idx],
            y_bounds=z_bounds[y_idx],
        )

    equalities = np.zeros((2, total_vars))
    equalities[0, 2] = 1.0
    equalities[0, 6] = -1.0
    equalities[0, 7] = 1.0
    equalities[1, 3] = -1.0
    equalities[1, 8] = -1.0
    equalities[1, 9] = -1.0
    return np.vstack(rows), np.array(rhs, dtype=float), equalities


def _multiply_intervals(
    left: tuple[float, float],
    right: tuple[float, float],
) -> tuple[float, float]:
    products = tuple(a * b for a in left for b in right)
    return min(products), max(products)


def _add_intervals(
    left: tuple[float, float],
    right: tuple[float, float],
) -> tuple[float, float]:
    return left[0] + right[0], left[1] + right[1]


def _negate_interval(interval: tuple[float, float]) -> tuple[float, float]:
    return -interval[1], -interval[0]


def _separate_ring_cycle_discretized_polyhedra(
    *,
    case: RingACCase,
    cycle: RingSimpleCycle,
    partition_bounds: tuple[Bounds, ...],
    z_star: np.ndarray,
    tolerance: float,
    cut_id: str,
) -> tuple[RingCycleMcCormickCut, ...]:
    if not partition_bounds:
        return ()

    z_dim = 2 * len(cycle.cycle)
    alpha = cp.Variable(z_dim)
    beta = cp.Variable()
    constraints = [
        alpha <= 1.0,
        alpha >= -1.0,
    ]
    for box in partition_bounds:
        g_matrix, h_vector, equality_matrix = _cycle_mccormick_polyhedron(box, cycle)
        multipliers = cp.Variable(len(h_vector), nonneg=True)
        equality_multipliers = cp.Variable(equality_matrix.shape[0])
        stationarity = (
            cp.hstack([alpha, cp.Constant(np.zeros(equality_matrix.shape[1] - z_dim))])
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
    for cycle_idx, cycle in enumerate(find_ring_sdp_cycles(case)):
        z_star = _z_values(c_values, s_values, cycle)
        if not bool(np.all(np.isfinite(z_star))):
            continue
        if not all(
            np.isfinite(lo) and np.isfinite(hi) and lo < hi
            for lo, hi in _z_bounds(bounds, cycle)
        ):
            continue
        g_matrix, h_vector, equality_matrix = _cycle_mccormick_polyhedron(bounds, cycle)

        z_dim = 2 * len(cycle.cycle)
        alpha = cp.Variable(z_dim)
        multipliers = cp.Variable(len(h_vector), nonneg=True)
        equality_multipliers = cp.Variable(equality_matrix.shape[0])
        objective = cp.Maximize(-h_vector @ multipliers - alpha @ z_star)
        stationarity = (
            cp.hstack([alpha, cp.Constant(np.zeros(equality_matrix.shape[1] - z_dim))])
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
                alpha=coefficients,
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
    for cycle_idx, cycle in enumerate(find_ring_sdp_cycles(case)):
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
