from __future__ import annotations

from dataclasses import dataclass
from math import pi
from typing import Mapping, Sequence

import numpy as np
from scipy.optimize import linprog

from pst_decomp.matpower_case import MatpowerCase


@dataclass(frozen=True)
class DCSolution:
    status: str
    objective: float | None
    generation_mw: tuple[float, ...]
    theta_deg: tuple[float, ...]
    branch_flow_mw: tuple[float, ...]
    pst_shift_deg: tuple[tuple[int, float], ...]
    maximum_loading_ratio: float | None
    balance_residual_mw: float | None


def solve_dc_opf(
    case: MatpowerCase,
    load_factors: Sequence[float],
    *,
    phase_bounds_deg: Mapping[int, tuple[float, float]] | None = None,
) -> DCSolution:
    if len(load_factors) != len(case.buses):
        raise ValueError("load factor count must match the bus count")
    if any(not np.isfinite(value) or value <= 0.0 for value in load_factors):
        raise ValueError("load factors must be finite and positive")

    phase_bounds = dict(phase_bounds_deg or {})
    active = [
        (index, branch)
        for index, branch in enumerate(case.branches)
        if branch.status > 0
    ]
    active_indices = {index for index, _branch in active}
    if not set(phase_bounds).issubset(active_indices):
        raise ValueError("PST phase bounds reference an inactive branch")

    bus_position = {bus.bus_id: index for index, bus in enumerate(case.buses)}
    phase_branches = tuple(sorted(phase_bounds))
    phase_position = {
        branch_index: index for index, branch_index in enumerate(phase_branches)
    }
    n_bus = len(case.buses)
    n_gen = len(case.generators)
    n_phase = len(phase_branches)
    n_var = n_bus + n_gen + n_phase

    incidence = np.zeros((len(active), n_bus))
    branch_b = np.zeros(len(active))
    for row, (_branch_index, branch) in enumerate(active):
        incidence[row, bus_position[branch.from_bus]] = 1.0
        incidence[row, bus_position[branch.to_bus]] = -1.0
        ratio = branch.ratio if branch.ratio > 0.0 else 1.0
        branch_b[row] = case.base_mva / (branch.x_pu * ratio)

    a_eq = np.zeros((n_bus, n_var))
    a_eq[:, :n_bus] = incidence.T @ np.diag(branch_b) @ incidence
    for gen_index, generator in enumerate(case.generators):
        a_eq[bus_position[generator.bus_id], n_bus + gen_index] = -1.0
    for row, (branch_index, _branch) in enumerate(active):
        if branch_index not in phase_position:
            continue
        column = n_bus + n_gen + phase_position[branch_index]
        a_eq[:, column] = -incidence[row, :] * branch_b[row]

    demand = np.array([
        bus.pd_mw * float(load_factors[index])
        for index, bus in enumerate(case.buses)
    ])
    b_eq = -demand

    inequality_rows: list[np.ndarray] = []
    inequality_rhs: list[float] = []
    for row, (branch_index, branch) in enumerate(active):
        if branch.rate_a_mva <= 0.0:
            continue
        flow_row = np.zeros(n_var)
        flow_row[:n_bus] = branch_b[row] * incidence[row, :]
        if branch_index in phase_position:
            column = n_bus + n_gen + phase_position[branch_index]
            flow_row[column] = -branch_b[row]
        inequality_rows.extend((flow_row, -flow_row))
        inequality_rhs.extend((branch.rate_a_mva, branch.rate_a_mva))

    objective = np.zeros(n_var)
    for index, cost in enumerate(case.generator_costs):
        quadratic, linear, _fixed = cost.coefficients
        if abs(quadratic) > 1e-12:
            raise ValueError("DC prescreen requires linear generator costs")
        objective[n_bus + index] = linear

    bounds: list[tuple[float | None, float | None]] = []
    bounds.extend([(0.0, 0.0)] + [(None, None)] * (n_bus - 1))
    bounds.extend(
        (generator.pmin_mw, generator.pmax_mw)
        for generator in case.generators
    )
    bounds.extend(
        (
            float(phase_bounds[index][0]) * pi / 180.0,
            float(phase_bounds[index][1]) * pi / 180.0,
        )
        for index in phase_branches
    )

    result = linprog(
        objective,
        A_ub=np.array(inequality_rows) if inequality_rows else None,
        b_ub=np.array(inequality_rhs) if inequality_rhs else None,
        A_eq=a_eq,
        b_eq=b_eq,
        bounds=bounds,
        method="highs",
    )
    if not result.success:
        return DCSolution(
            status="INFEASIBLE" if result.status == 2 else "SOLVER_FAILURE",
            objective=None,
            generation_mw=(),
            theta_deg=(),
            branch_flow_mw=(),
            pst_shift_deg=(),
            maximum_loading_ratio=None,
            balance_residual_mw=None,
        )

    values = np.asarray(result.x)
    theta = values[:n_bus]
    generation = values[n_bus:n_bus + n_gen]
    phase = values[n_bus + n_gen:]
    flows = branch_b * (incidence @ theta)
    for row, (branch_index, _branch) in enumerate(active):
        if branch_index in phase_position:
            flows[row] -= branch_b[row] * phase[phase_position[branch_index]]

    loading = [
        abs(float(flows[row])) / branch.rate_a_mva
        for row, (_index, branch) in enumerate(active)
        if branch.rate_a_mva > 0.0
    ]
    residual = a_eq @ values - b_eq
    return DCSolution(
        status="OPTIMAL",
        objective=float(result.fun),
        generation_mw=tuple(float(value) for value in generation),
        theta_deg=tuple(float(value * 180.0 / pi) for value in theta),
        branch_flow_mw=tuple(float(value) for value in flows),
        pst_shift_deg=tuple(
            (
                branch_index,
                float(phase[phase_position[branch_index]] * 180.0 / pi),
            )
            for branch_index in phase_branches
        ),
        maximum_loading_ratio=max(loading, default=0.0),
        balance_residual_mw=float(np.max(np.abs(residual))),
    )


def total_preserving_transfer(
    case: MatpowerCase,
    *,
    recipient_buses: Sequence[int],
    transfer_share: float,
) -> tuple[float, ...]:
    if not 0.0 <= transfer_share < 1.0:
        raise ValueError("transfer share must lie in [0, 1)")
    recipients = frozenset(int(bus_id) for bus_id in recipient_buses)
    positive = [bus for bus in case.buses if bus.pd_mw > 0.0]
    recipient_load = sum(bus.pd_mw for bus in positive if bus.bus_id in recipients)
    donor_load = sum(bus.pd_mw for bus in positive if bus.bus_id not in recipients)
    if recipient_load <= 0.0 or donor_load <= 0.0:
        raise ValueError("recipient set must split positive-load buses")

    transferred = donor_load * float(transfer_share)
    donor_factor = 1.0 - float(transfer_share)
    recipient_factor = 1.0 + transferred / recipient_load
    return tuple(
        (
            recipient_factor
            if bus.pd_mw > 0.0 and bus.bus_id in recipients
            else donor_factor
            if bus.pd_mw > 0.0
            else 1.0
        )
        for bus in case.buses
    )
