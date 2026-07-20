from __future__ import annotations

import math
from dataclasses import dataclass

from .matpower_acopf import MatpowerACOPFResult
from .matpower_network import MatpowerPSTCase, branch_admittance


@dataclass(frozen=True)
class PSTBranchPhysicalMetric:
    branch_index: int
    from_bus: int
    to_bus: int
    phase_shift_deg: float
    from_active_power_mw: float
    to_active_power_mw: float
    from_apparent_power_mva: float
    to_apparent_power_mva: float
    loading_ratio: float | None


@dataclass(frozen=True)
class FixedTapPhysicalSnapshot:
    tap_vector: tuple[int, ...]
    objective: float
    lower_bound: float
    relative_gap: float
    runtime_seconds: float
    total_generation_mw: float
    total_load_mw: float
    generation_minus_load_mw: float
    branch_active_loss_mw: float
    active_generator_count: int
    minimum_voltage_pu: float
    maximum_voltage_pu: float
    maximum_loading_ratio: float
    maximum_loading_branch_index: int
    pst_branches: tuple[PSTBranchPhysicalMetric, ...]
    max_power_balance_residual_mva: float
    max_limit_violation: float


@dataclass(frozen=True)
class FixedTapPhysicalComparison:
    baseline_tap_vector: tuple[int, ...]
    selected_tap_vector: tuple[int, ...]
    objective_change: float
    objective_change_fraction: float
    branch_active_loss_change_mw: float
    branch_active_loss_change_fraction: float
    maximum_loading_change: float
    pst_from_active_power_changes_mw: tuple[float, ...]


def build_fixed_tap_physical_snapshot(
    study: MatpowerPSTCase,
    result: MatpowerACOPFResult,
) -> FixedTapPhysicalSnapshot:
    taps = study.validate_tap_vector(result.tap_vector)
    case = study.network
    if not math.isfinite(result.objective):
        raise ValueError("physical interpretation requires a finite ACOPF incumbent")
    if (
        len(result.pg_mw) != len(case.generators)
        or len(result.vm) != len(case.buses)
        or len(result.va_deg) != len(case.buses)
    ):
        raise ValueError("ACOPF result dimensions do not match the network")
    values = (
        result.pg_mw
        + result.vm
        + result.va_deg
        + (result.objective, result.lower_bound, result.relative_gap)
    )
    if any(not math.isfinite(float(value)) for value in values):
        raise ValueError("ACOPF physical interpretation requires finite values")

    voltages = tuple(
        magnitude
        * complex(
            math.cos(math.radians(angle_deg)),
            math.sin(math.radians(angle_deg)),
        )
        for magnitude, angle_deg in zip(result.vm, result.va_deg)
    )
    bus_positions = {
        bus.bus_id: position for position, bus in enumerate(case.buses)
    }
    branch_flows: list[tuple[complex, complex]] = []
    loading_rows: list[tuple[float, int]] = []
    for branch_index, branch in enumerate(case.branches):
        if branch.status <= 0:
            branch_flows.append((0.0j, 0.0j))
            continue
        from_voltage = voltages[bus_positions[branch.from_bus]]
        to_voltage = voltages[bus_positions[branch.to_bus]]
        admittance = branch_admittance(
            branch,
            shift_deg=study.branch_shift_deg(branch_index, taps),
        )
        from_current = (
            admittance.yff * from_voltage + admittance.yft * to_voltage
        )
        to_current = (
            admittance.ytf * from_voltage + admittance.ytt * to_voltage
        )
        from_flow = (
            case.base_mva * from_voltage * from_current.conjugate()
        )
        to_flow = case.base_mva * to_voltage * to_current.conjugate()
        branch_flows.append((from_flow, to_flow))
        if branch.rate_a_mva > 0.0:
            loading_rows.append((
                max(abs(from_flow), abs(to_flow)) / branch.rate_a_mva,
                branch_index,
            ))
    if not loading_rows:
        raise ValueError("physical interpretation requires at least one rated branch")

    pst_metrics = tuple(
        _pst_branch_metric(study, taps, device.branch_index, branch_flows)
        for device in study.pst_devices
    )
    maximum_loading_ratio, maximum_loading_branch_index = max(loading_rows)
    total_generation = float(sum(result.pg_mw))
    total_load = float(case.total_load_mw)
    return FixedTapPhysicalSnapshot(
        tap_vector=taps,
        objective=float(result.objective),
        lower_bound=float(result.lower_bound),
        relative_gap=float(result.relative_gap),
        runtime_seconds=float(result.runtime_seconds),
        total_generation_mw=total_generation,
        total_load_mw=total_load,
        generation_minus_load_mw=total_generation - total_load,
        branch_active_loss_mw=float(sum(
            (from_flow + to_flow).real
            for from_flow, to_flow in branch_flows
        )),
        active_generator_count=sum(
            abs(float(value)) > 1e-6 for value in result.pg_mw
        ),
        minimum_voltage_pu=float(min(result.vm)),
        maximum_voltage_pu=float(max(result.vm)),
        maximum_loading_ratio=float(maximum_loading_ratio),
        maximum_loading_branch_index=int(maximum_loading_branch_index),
        pst_branches=pst_metrics,
        max_power_balance_residual_mva=float(
            result.max_power_balance_residual_mva
        ),
        max_limit_violation=float(result.max_limit_violation),
    )


def compare_fixed_tap_physical_snapshots(
    baseline: FixedTapPhysicalSnapshot,
    selected: FixedTapPhysicalSnapshot,
) -> FixedTapPhysicalComparison:
    if tuple(row.branch_index for row in baseline.pst_branches) != tuple(
        row.branch_index for row in selected.pst_branches
    ):
        raise ValueError("physical snapshots use different PST branches")
    return FixedTapPhysicalComparison(
        baseline_tap_vector=baseline.tap_vector,
        selected_tap_vector=selected.tap_vector,
        objective_change=selected.objective - baseline.objective,
        objective_change_fraction=_relative_change(
            baseline.objective,
            selected.objective,
        ),
        branch_active_loss_change_mw=(
            selected.branch_active_loss_mw - baseline.branch_active_loss_mw
        ),
        branch_active_loss_change_fraction=_relative_change(
            baseline.branch_active_loss_mw,
            selected.branch_active_loss_mw,
        ),
        maximum_loading_change=(
            selected.maximum_loading_ratio - baseline.maximum_loading_ratio
        ),
        pst_from_active_power_changes_mw=tuple(
            selected_row.from_active_power_mw
            - baseline_row.from_active_power_mw
            for baseline_row, selected_row in zip(
                baseline.pst_branches,
                selected.pst_branches,
            )
        ),
    )


def _pst_branch_metric(
    study: MatpowerPSTCase,
    taps: tuple[int, ...],
    branch_index: int,
    branch_flows: list[tuple[complex, complex]],
) -> PSTBranchPhysicalMetric:
    branch = study.network.branches[branch_index]
    from_flow, to_flow = branch_flows[branch_index]
    loading_ratio = (
        max(abs(from_flow), abs(to_flow)) / branch.rate_a_mva
        if branch.rate_a_mva > 0.0
        else None
    )
    return PSTBranchPhysicalMetric(
        branch_index=branch_index,
        from_bus=branch.from_bus,
        to_bus=branch.to_bus,
        phase_shift_deg=study.branch_shift_deg(branch_index, taps),
        from_active_power_mw=float(from_flow.real),
        to_active_power_mw=float(to_flow.real),
        from_apparent_power_mva=float(abs(from_flow)),
        to_apparent_power_mva=float(abs(to_flow)),
        loading_ratio=(None if loading_ratio is None else float(loading_ratio)),
    )


def _relative_change(baseline: float, selected: float) -> float:
    if not math.isfinite(baseline) or not math.isfinite(selected):
        raise ValueError("relative change requires finite values")
    if abs(baseline) <= 1e-12:
        raise ValueError("relative change requires a nonzero baseline")
    return (selected - baseline) / abs(baseline)
