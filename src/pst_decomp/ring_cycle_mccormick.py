from __future__ import annotations

from dataclasses import dataclass
from itertools import product

import cvxpy as cp
import numpy as np

from .ring_ac_pst import RingACCase
from .ring_cycle_topology import (
    RingSimpleCycle,
    select_ring_cycles_for_branches,
)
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
    voltage_alpha: tuple[float, ...] = ()
    partition_count: int = 1
    discretized: bool = False

    def evaluate(
        self,
        c_values: tuple[float, ...],
        s_values: tuple[float, ...],
        v_sq_values: tuple[float, ...] | None = None,
    ) -> float:
        z = _z_values_for_cycle(c_values, s_values, self.branch_indices, self.s_signs)
        if self.voltage_alpha and v_sq_values is None:
            raise ValueError("v_sq_values are required for voltage-aware cycle cuts")
        voltage_values = (
            tuple(v_sq_values[bus_idx] for bus_idx in self.cycle)
            if v_sq_values is not None
            else ()
        )
        return float(
            sum(coeff * value for coeff, value in zip(self.alpha, z))
            + sum(
                coeff * value
                for coeff, value in zip(self.voltage_alpha, voltage_values)
            )
        )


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
    v_sq_values: tuple[float, ...],
    cycle: RingSimpleCycle,
) -> np.ndarray:
    return np.array(
        _z_values_for_cycle(
            c_values,
            s_values,
            cycle.branch_indices,
            cycle.s_signs,
        )
        + tuple(v_sq_values[bus_idx] for bus_idx in cycle.cycle),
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
    cycle_len = len(cycle.cycle)
    if cycle_len < 3:
        raise ValueError("cycle must contain at least three buses")
    projected_dim = 3 * cycle_len
    variable_bounds = list(_z_bounds(bounds, cycle)) + [
        (0.81, 1.21) for _ in cycle.cycle
    ]
    artificial_edges: dict[int, tuple[int, int]] = {}

    def artificial_edge(endpoint: int) -> tuple[int, int]:
        existing = artificial_edges.get(endpoint)
        if existing is not None:
            return existing
        pair = (len(variable_bounds), len(variable_bounds) + 1)
        variable_bounds.extend(((-1.21, 1.21), (-1.21, 1.21)))
        artificial_edges[endpoint] = pair
        return pair

    def anchor_edge(endpoint: int, *, forward: bool) -> tuple[tuple[int, int], tuple[int, int]]:
        if endpoint == 1:
            c_idx, s_idx = 0, 1
            stored_forward = True
        elif endpoint == cycle_len - 1:
            c_idx, s_idx = 2 * (cycle_len - 1), 2 * (cycle_len - 1) + 1
            stored_forward = False
        else:
            c_idx, s_idx = artificial_edge(endpoint)
            stored_forward = True
        s_sign = 1 if forward == stored_forward else -1
        return (c_idx, 1), (s_idx, s_sign)

    def boundary_edge(position: int) -> tuple[tuple[int, int], tuple[int, int]]:
        return (2 * position, 1), (2 * position + 1, 1)

    ProductRef = tuple[float, tuple[int, int], tuple[int, int]]
    equations: list[list[ProductRef]] = []

    def add_triangle(position: int) -> None:
        ab_c, ab_s = anchor_edge(position, forward=True)
        bc_c, bc_s = boundary_edge(position)
        ca_c, ca_s = anchor_edge(position + 1, forward=False)
        voltage = (2 * cycle_len + position, 1)
        equations.append([
            (1.0, ab_c, bc_c),
            (-1.0, ab_s, bc_s),
            (-1.0, voltage, ca_c),
        ])
        equations.append([
            (1.0, ab_s, bc_c),
            (1.0, ab_c, bc_s),
            (1.0, voltage, ca_s),
        ])

    def add_quadrilateral(position: int) -> None:
        ab_c, ab_s = anchor_edge(position, forward=True)
        bc_c, bc_s = boundary_edge(position)
        cd_c, cd_s = boundary_edge(position + 1)
        da_c, da_s = anchor_edge(position + 2, forward=False)
        equations.append([
            (1.0, ab_c, cd_c),
            (-1.0, ab_s, cd_s),
            (-1.0, da_c, bc_c),
            (1.0, da_s, bc_s),
        ])
        equations.append([
            (1.0, ab_s, cd_c),
            (1.0, ab_c, cd_s),
            (1.0, da_s, bc_c),
            (1.0, da_c, bc_s),
        ])

    position = 1
    while position < cycle_len - 1:
        remaining = cycle_len - position
        if remaining == 2:
            add_triangle(position)
            break
        add_quadrilateral(position)
        position += 2

    product_count = sum(len(equation) for equation in equations)
    base_variable_count = len(variable_bounds)
    total_vars = base_variable_count + product_count
    rows: list[np.ndarray] = []
    rhs: list[float] = []

    for var_idx, (lo, hi) in enumerate(variable_bounds):
        row = np.zeros(total_vars)
        row[var_idx] = 1.0
        rows.append(row)
        rhs.append(hi)

        row = np.zeros(total_vars)
        row[var_idx] = -1.0
        rows.append(row)
        rhs.append(-lo)

    equality_rows: list[np.ndarray] = []
    product_cursor = base_variable_count
    for equation in equations:
        equality = np.zeros(total_vars)
        for coefficient, (x_idx, x_sign), (y_idx, y_sign) in equation:
            _append_mccormick_rows(
                rows,
                rhs,
                total_vars=total_vars,
                x_idx=x_idx,
                y_idx=y_idx,
                w_idx=product_cursor,
                x_bounds=variable_bounds[x_idx],
                y_bounds=variable_bounds[y_idx],
            )
            equality[product_cursor] = coefficient * x_sign * y_sign
            product_cursor += 1
        equality_rows.append(equality)

    if product_cursor != total_vars or projected_dim > base_variable_count:
        raise RuntimeError("cycle minor McCormick layout mismatch")
    return np.vstack(rows), np.array(rhs, dtype=float), np.vstack(equality_rows)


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

    z_dim = 3 * len(cycle.cycle)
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
            alpha=tuple(
                float(value)
                for value in alpha.value[:2 * len(cycle.cycle)]  # type: ignore[index]
            ),
            voltage_alpha=tuple(
                float(value)
                for value in alpha.value[2 * len(cycle.cycle):]  # type: ignore[index]
            ),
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
    v_sq_values: tuple[float, ...],
    *,
    tolerance: float = 1e-7,
    cut_id_prefix: str = "cycle_mccormick_sep_ring_0",
    required_branch_indices: tuple[int, ...] | None = None,
) -> tuple[RingCycleMcCormickCut, ...]:
    cuts: tuple[RingCycleMcCormickCut, ...] = ()
    cycles = select_ring_cycles_for_branches(case, required_branch_indices)
    for cycle_idx, cycle in enumerate(cycles):
        z_star = _z_values(c_values, s_values, v_sq_values, cycle)
        if not bool(np.all(np.isfinite(z_star))):
            continue
        if not all(
            np.isfinite(lo) and np.isfinite(hi) and lo < hi
            for lo, hi in _z_bounds(bounds, cycle)
        ):
            continue
        g_matrix, h_vector, equality_matrix = _cycle_mccormick_polyhedron(bounds, cycle)

        z_dim = 3 * len(cycle.cycle)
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
        edge_dim = 2 * len(cycle.cycle)
        coefficients = tuple(float(value) for value in alpha.value[:edge_dim])
        voltage_coefficients = tuple(float(value) for value in alpha.value[edge_dim:])
        beta = float(-h_vector @ multipliers.value)
        cuts = cuts + (
            RingCycleMcCormickCut(
                cut_id=f"{cut_id_prefix}_{cycle_idx}",
                source="kocuk_sep_m_cycle_mccormick",
                cycle=cycle.cycle,
                branch_indices=cycle.branch_indices,
                s_signs=cycle.s_signs,
                alpha=coefficients,
                voltage_alpha=voltage_coefficients,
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
    v_sq_values: tuple[float, ...],
    *,
    split_variable_indices: tuple[int, ...] = (0, 1, 4, 5),
    tolerance: float = 1e-7,
    cut_id_prefix: str = "cycle_mccormick_d_sep_ring_0",
    required_branch_indices: tuple[int, ...] | None = None,
) -> tuple[RingCycleMcCormickCut, ...]:
    cuts: tuple[RingCycleMcCormickCut, ...] = ()
    cycles = select_ring_cycles_for_branches(case, required_branch_indices)
    for cycle_idx, cycle in enumerate(cycles):
        z_star = _z_values(c_values, s_values, v_sq_values, cycle)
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
