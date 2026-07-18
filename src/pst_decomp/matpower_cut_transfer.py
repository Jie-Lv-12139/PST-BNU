from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

from .matpower_luo_master import MatpowerMasterCut
from .matpower_network import MatpowerPSTCase


@dataclass(frozen=True)
class MatpowerCutTransferEntry:
    target_tap_vector: tuple[int, ...]
    initial_master_value: float
    source_baseline_value: float
    source_pareto_value: float | None
    partition_baseline_value: float | None
    partition_pareto_value: float | None
    source_pareto_lift: float | None
    partition_baseline_lift: float | None
    partition_pareto_lift: float | None
    truth_objective: float | None
    max_truth_violation: float | None
    source_current_pareto_value: float | None = None
    source_core_pareto_value: float | None = None
    source_reference_envelope_value: float | None = None
    full_transfer_value: float | None = None
    source_reference_lift: float | None = None
    full_transfer_lift: float | None = None
    fractional_reanchor_envelope_value: float | None = None
    fractional_reanchor_lift: float | None = None


@dataclass(frozen=True)
class MatpowerCutTransferMatrix:
    status: str
    source_tap_vector: tuple[int, ...]
    entries: tuple[MatpowerCutTransferEntry, ...]
    truth_complete: bool
    selected_cut_complete: bool
    max_truth_violation: float
    source_reference_family_complete: bool = False
    fractional_reanchor_family_complete: bool = False


def build_matpower_cut_transfer_matrix(
    study: MatpowerPSTCase,
    source_tap_vector: Sequence[int],
    target_tap_vectors: Sequence[Sequence[int]],
    *,
    source_baseline_cut,
    global_floor: float,
    source_pareto_cuts: Sequence[tuple[Sequence[int], object]] = (),
    partition_reference_pool=None,
    source_reference_pool=None,
    fractional_reanchor_pool=None,
    initial_master_cuts: Sequence[MatpowerMasterCut] = (),
    truth_objectives: Sequence[tuple[Sequence[int], float]] = (),
    validity_tolerance: float = 1e-6,
) -> MatpowerCutTransferMatrix:
    """Build an explicit diagnostic matrix without generating tap products."""
    source_tap = study.validate_tap_vector(source_tap_vector)
    targets = tuple(
        study.validate_tap_vector(target) for target in target_tap_vectors
    )
    if not targets or len(frozenset(targets)) != len(targets):
        raise ValueError("cut-transfer targets must be nonempty and unique")
    tolerance = float(validity_tolerance)
    if not math.isfinite(tolerance) or tolerance < 0.0:
        raise ValueError("cut-transfer validity tolerance must be nonnegative")
    floor = float(global_floor)
    if not math.isfinite(floor):
        raise ValueError("cut-transfer global floor must be finite")
    width = study.selector_layout.width
    _validate_cut_width(source_baseline_cut, width)
    master_cuts = tuple(initial_master_cuts)
    for cut in master_cuts:
        _validate_cut_width(cut, width)

    source_pareto = _cut_map(study, source_pareto_cuts, width, "source Pareto")
    truth = _truth_map(study, truth_objectives)
    partition_rows = _partition_row_map(study, partition_reference_pool, width)
    source_reference_rows = _source_reference_row_map(
        source_reference_pool,
        width,
    )
    source_current_cut = source_reference_rows.get("current_master")
    source_core_cut = source_reference_rows.get("product_simplex_core")
    source_reference_complete = (
        source_current_cut is not None and source_core_cut is not None
    )
    fractional_reanchor_rows = _source_reference_row_map(
        fractional_reanchor_pool,
        width,
    )
    expected_fractional_ids = {"product_simplex_core"}
    if len(study.selector_layout.block_sizes) > 1:
        expected_fractional_ids.update(
            f"block_{block_index}_level_{level_index}"
            for block_index, size in enumerate(
                study.selector_layout.block_sizes
            )
            for level_index in range(size)
        )
    fractional_reanchor_complete = (
        fractional_reanchor_pool is not None
        and expected_fractional_ids <= frozenset(fractional_reanchor_rows)
    )
    entries = ()
    violations = ()
    selected_complete = (
        fractional_reanchor_pool is None
        or fractional_reanchor_complete
    )
    for target in targets:
        y_target = study.selector_layout.encode(target)
        initial_value = max(
            (cut.value(y_target) for cut in master_cuts),
            default=floor,
        )
        baseline_value = float(source_baseline_cut.value(y_target))
        source_selected_cut = source_pareto.get(target)
        source_selected_value = (
            float(source_selected_cut.value(y_target))
            if source_selected_cut is not None else None
        )
        source_current_value = (
            float(source_current_cut.value(y_target))
            if source_current_cut is not None else None
        )
        source_core_value = (
            float(source_core_cut.value(y_target))
            if source_core_cut is not None else None
        )
        source_reference_envelope = _finite_max(
            source_current_value,
            source_core_value,
        )
        fractional_reanchor_envelope = _finite_max(*(
            cut.value(y_target)
            for cut in fractional_reanchor_rows.values()
        ))
        partition_row = partition_rows.get(target)
        partition_baseline_value = (
            float(partition_row.cglp.scenario_cut.value(y_target))
            if partition_row is not None and partition_row.cglp is not None
            else None
        )
        partition_selected_value = (
            float(partition_row.selected_cglp.scenario_cut.value(y_target))
            if partition_row is not None
            and partition_row.selected_cglp is not None
            else None
        )
        if source_reference_pool is None:
            selected_complete = selected_complete and all(
                value is not None
                for value in (
                    source_selected_value,
                    partition_baseline_value,
                    partition_selected_value,
                )
            )
        else:
            selected_complete = selected_complete and all(
                value is not None
                for value in (
                    source_current_value,
                    source_core_value,
                    partition_baseline_value,
                    (
                        fractional_reanchor_envelope
                        if fractional_reanchor_pool is not None else 0.0
                    ),
                )
            )
        full_transfer_value = _finite_max(
            initial_value,
            baseline_value,
            source_selected_value,
            source_current_value,
            source_core_value,
            fractional_reanchor_envelope,
            partition_baseline_value,
            partition_selected_value,
        )
        truth_value = truth.get(target)
        row_values = tuple(
            value
            for value in (
                baseline_value,
                source_selected_value,
                partition_baseline_value,
                partition_selected_value,
                source_current_value,
                source_core_value,
                fractional_reanchor_envelope,
            )
            if value is not None
        )
        row_violation = (
            max((value - truth_value for value in row_values), default=-math.inf)
            if truth_value is not None else None
        )
        if row_violation is not None:
            violations += (max(0.0, row_violation),)
        entries += (
            MatpowerCutTransferEntry(
                target_tap_vector=target,
                initial_master_value=initial_value,
                source_baseline_value=baseline_value,
                source_pareto_value=source_selected_value,
                partition_baseline_value=partition_baseline_value,
                partition_pareto_value=partition_selected_value,
                source_pareto_lift=_difference(
                    source_selected_value,
                    baseline_value,
                ),
                partition_baseline_lift=_difference(
                    partition_baseline_value,
                    initial_value,
                ),
                partition_pareto_lift=_difference(
                    partition_selected_value,
                    initial_value,
                ),
                truth_objective=truth_value,
                max_truth_violation=(
                    max(0.0, row_violation)
                    if row_violation is not None else None
                ),
                source_current_pareto_value=source_current_value,
                source_core_pareto_value=source_core_value,
                source_reference_envelope_value=source_reference_envelope,
                full_transfer_value=full_transfer_value,
                source_reference_lift=_difference(
                    source_reference_envelope,
                    baseline_value,
                ),
                full_transfer_lift=_difference(
                    full_transfer_value,
                    initial_value,
                ),
                fractional_reanchor_envelope_value=(
                    fractional_reanchor_envelope
                ),
                fractional_reanchor_lift=_difference(
                    fractional_reanchor_envelope,
                    initial_value,
                ),
            ),
        )

    truth_complete = frozenset(truth) >= frozenset(targets)
    max_violation = max(violations, default=math.inf)
    status = (
        "PASS"
        if truth_complete
        and selected_complete
        and max_violation <= tolerance
        else "PARTIAL"
    )
    return MatpowerCutTransferMatrix(
        status=status,
        source_tap_vector=source_tap,
        entries=entries,
        truth_complete=truth_complete,
        selected_cut_complete=selected_complete,
        max_truth_violation=max_violation,
        source_reference_family_complete=source_reference_complete,
        fractional_reanchor_family_complete=(
            fractional_reanchor_complete
        ),
    )


def _cut_map(study, rows, width, label):
    result = {}
    for tap_vector, cut in rows:
        tap = study.validate_tap_vector(tap_vector)
        if tap in result:
            raise ValueError(f"{label} taps must be unique")
        _validate_cut_width(cut, width)
        result[tap] = cut
    return result


def _truth_map(study, rows):
    result = {}
    for tap_vector, objective in rows:
        tap = study.validate_tap_vector(tap_vector)
        value = float(objective)
        if tap in result or not math.isfinite(value):
            raise ValueError("cut-transfer truth rows must be unique and finite")
        result[tap] = value
    return result


def _partition_row_map(study, pool, width):
    if pool is None:
        return {}
    result = {}
    for row in pool.rows:
        tap = study.selector_layout.decode(row.y_reference)
        if tap in result:
            raise ValueError("partition reference taps must be unique")
        if row.cglp is not None:
            _validate_cut_width(row.cglp.scenario_cut, width)
        if row.selected_cglp is not None:
            _validate_cut_width(row.selected_cglp.scenario_cut, width)
        result[tap] = row
    return result


def _source_reference_row_map(pool, width):
    if pool is None:
        return {}
    result = {}
    for row in pool.rows:
        if row.reference_id in result:
            raise ValueError("source-reference ids must be unique")
        if row.cglp is None:
            continue
        _validate_cut_width(row.cglp.scenario_cut, width)
        result[row.reference_id] = row.cglp.scenario_cut
    return result


def _validate_cut_width(cut, width):
    coefficients = tuple(cut.coefficients)
    if len(coefficients) != width:
        raise ValueError("cut-transfer row width must match the selector")
    if (
        not math.isfinite(float(cut.constant))
        or any(not math.isfinite(float(value)) for value in coefficients)
    ):
        raise ValueError("cut-transfer rows must be finite")


def _difference(value, baseline):
    return None if value is None else float(value - baseline)


def _finite_max(*values):
    resolved = tuple(float(value) for value in values if value is not None)
    return max(resolved) if resolved else None
