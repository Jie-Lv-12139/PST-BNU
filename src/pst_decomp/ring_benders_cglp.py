from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Sequence

from scipy.optimize import linprog

from .luo_mehrotra_decomposition import (
    FirstStageRegion,
    ScenarioCut,
    ScenarioNodeCut,
    aggregate_scenario_cuts,
    solve_scenario_cut_by_cglp,
)
from .ring_ac_pst import RingACCase
from .ring_socp_node import SOLVED_STATUSES
from .ring_spatial_bnb import RingFixedTapSpatialBNBResult, solve_ring_fixed_tap_spatial_bnb


@dataclass(frozen=True)
class RawPSTSymbolicMasterRow:
    row_id: str
    source_parametric_row_id: str
    source_dual_row_id: str
    coefficients: tuple[float, ...]
    constant: float
    multiplier: float
    active_residual: float


@dataclass(frozen=True)
class RawAffineSymbolicConstantRow:
    row_id: str
    source_recourse_row_id: str
    constant: float
    multiplier: float
    active_residual: float


@dataclass(frozen=True)
class RawConicSymbolicSupportRow:
    row_id: str
    source_recourse_row_id: str
    coefficient_l1: float
    constant: float
    dual_norm_l1: float
    active_residual: float


@dataclass(frozen=True)
class RingLeafDualRow:
    leaf_id: str
    coefficients: tuple[float, ...]
    constant: float
    primal_lower_bound: float
    dual_objective: float
    duality_gap: float
    raw_pst_constraint_dual_row_count: int
    max_raw_pst_constraint_dual_abs: float
    raw_pst_loss_dual_row_count: int
    max_raw_pst_loss_dual_abs: float
    raw_pst_loss_parametric_row_count: int
    max_raw_pst_loss_parametric_row_residual: float
    raw_pst_parametric_row_count: int
    max_raw_pst_parametric_row_residual: float
    raw_pst_recourse_matrix_parametric_row_count: int
    raw_pst_recourse_matrix_cglp_row_count: int
    raw_pst_recourse_matrix_cglp_status: str
    raw_pst_recourse_matrix_coefficient_l1: float
    max_raw_pst_recourse_matrix_selected_residual: float
    raw_pst_multiplier_row_count: int
    raw_pst_multiplier_active_row_count: int
    raw_pst_multiplier_coefficient_l1: float
    raw_pst_symbolic_master_row_count: int
    raw_pst_symbolic_master_coefficient_l1: float
    max_raw_pst_symbolic_master_row_residual: float
    raw_affine_multiplier_row_count: int
    raw_affine_multiplier_active_row_count: int
    raw_affine_multiplier_coefficient_l1: float
    raw_affine_multiplier_constant_l1: float
    raw_affine_symbolic_constant_row_count: int
    raw_affine_symbolic_constant_l1: float
    max_raw_affine_symbolic_constant_residual: float
    raw_constraint_inventory_row_count: int
    raw_constraint_inventory_unexported_count: int
    raw_constraint_inventory_dual_objective_gap: float
    raw_affine_recourse_row_count: int
    raw_affine_recourse_unexported_conic_count: int
    max_raw_affine_recourse_residual: float
    raw_conic_recourse_row_count: int
    raw_recourse_unexported_count: int
    max_raw_conic_recourse_residual: float
    raw_conic_symbolic_support_row_count: int
    raw_conic_symbolic_support_coefficient_l1: float
    raw_conic_symbolic_support_constant_l1: float
    max_raw_conic_symbolic_support_residual: float
    raw_symbolic_multiplier_piece_row_count: int
    raw_symbolic_multiplier_replaced_affine_row_count: int
    raw_symbolic_projection_source_row_count: int
    raw_symbolic_projection_projected_row_count: int
    raw_symbolic_projection_replaced_row_count: int
    raw_symbolic_projection_unaccounted_row_count: int
    raw_symbolic_multiplier_candidate_count: int
    max_raw_symbolic_multiplier_objective_gap: float
    raw_symbolic_node_cut_count: int
    max_raw_symbolic_node_cut_value_gap: float
    raw_symbolic_node_full_coefficient_row_count: int
    raw_symbolic_node_selector_value_row_count: int
    raw_symbolic_node_nonselected_coefficient_l1: float
    raw_symbolic_node_raw_constant_l1: float


@dataclass(frozen=True)
class RingCGLPCutData:
    coefficients: tuple[float, ...]
    constant: float
    leaf_count: int
    dual_backed_leaf_count: int
    dual_row_count: int
    bnu_tap_domain_status: str
    bnu_tap_count: int
    bnu_covered_tap_count: int
    bnu_missing_tap_count: int
    bnu_leaf_union_status: str
    bnu_leaf_count: int
    bnu_dual_backed_leaf_count: int
    bnu_missing_dual_leaf_count: int
    bnu_partition_status: str
    bnu_partition_leaf_count: int
    bnu_partition_volume_gap: float
    bnu_partition_max_depth: int
    max_dual_row_gap: float
    cglp_certificate_count: int
    max_cglp_certificate_residual: float
    symbolic_row_count: int
    symbolic_row_status: str
    raw_pst_constraint_dual_row_count: int
    max_raw_pst_constraint_dual_abs: float
    raw_pst_loss_dual_row_count: int
    max_raw_pst_loss_dual_abs: float
    raw_pst_loss_parametric_row_count: int
    max_raw_pst_loss_parametric_row_residual: float
    raw_pst_parametric_row_count: int
    max_raw_pst_parametric_row_residual: float
    raw_pst_recourse_matrix_parametric_row_count: int
    raw_pst_recourse_matrix_cglp_row_count: int
    raw_pst_recourse_matrix_cglp_status: str
    raw_pst_recourse_matrix_coefficient_l1: float
    max_raw_pst_recourse_matrix_selected_residual: float
    raw_pst_multiplier_row_count: int
    raw_pst_multiplier_active_row_count: int
    raw_pst_multiplier_coefficient_l1: float
    raw_pst_symbolic_master_row_count: int
    raw_pst_symbolic_master_coefficient_l1: float
    max_raw_pst_symbolic_master_row_residual: float
    raw_affine_multiplier_row_count: int
    raw_affine_multiplier_active_row_count: int
    raw_affine_multiplier_coefficient_l1: float
    raw_affine_multiplier_constant_l1: float
    raw_affine_symbolic_constant_row_count: int
    raw_affine_symbolic_constant_l1: float
    max_raw_affine_symbolic_constant_residual: float
    raw_constraint_inventory_row_count: int
    raw_constraint_inventory_unexported_count: int
    max_raw_constraint_inventory_dual_objective_gap: float
    raw_affine_recourse_row_count: int
    raw_affine_recourse_unexported_conic_count: int
    max_raw_affine_recourse_residual: float
    raw_conic_recourse_row_count: int
    raw_recourse_unexported_count: int
    max_raw_conic_recourse_residual: float
    raw_conic_symbolic_support_row_count: int
    raw_conic_symbolic_support_coefficient_l1: float
    raw_conic_symbolic_support_constant_l1: float
    max_raw_conic_symbolic_support_residual: float
    raw_symbolic_multiplier_piece_row_count: int
    raw_symbolic_multiplier_replaced_affine_row_count: int
    raw_symbolic_projection_source_row_count: int
    raw_symbolic_projection_projected_row_count: int
    raw_symbolic_projection_replaced_row_count: int
    raw_symbolic_projection_unaccounted_row_count: int
    raw_symbolic_projection_status: str
    raw_symbolic_multiplier_candidate_count: int
    max_raw_symbolic_multiplier_objective_gap: float
    raw_symbolic_node_cut_count: int
    max_raw_symbolic_node_cut_value_gap: float
    raw_symbolic_node_full_coefficient_row_count: int
    raw_symbolic_node_selector_value_row_count: int
    raw_symbolic_node_nonselected_coefficient_l1: float
    raw_symbolic_node_raw_constant_l1: float
    raw_symbolic_multiplier_coverage_status: str
    raw_symbolic_multiplier_covered_solver_row_count: int
    raw_symbolic_multiplier_uncovered_solver_row_count: int
    raw_multiplier_row_ledger_status: str
    raw_multiplier_row_ledger_covered_count: int
    raw_multiplier_row_ledger_uncovered_count: int
    node_ids: tuple[str, ...]
    row_mode: str
    domain_bundle_target_taps: tuple[int, ...] = ()
    domain_bundle_coefficients: tuple[tuple[float, ...], ...] = ()
    domain_bundle_constants: tuple[float, ...] = ()
    domain_bundle_cut_values: tuple[float, ...] = ()
    domain_bundle_oracle_lower_bounds: tuple[float, ...] = ()
    domain_bundle_cglp_certificate_counts: tuple[int, ...] = ()
    domain_bundle_max_certificate_residuals: tuple[float, ...] = ()


@dataclass(frozen=True)
class LocalCGLPMultiplierCertificate:
    node_id: str
    sigma_multipliers: tuple[float, ...]
    gamma_multipliers: tuple[float, ...]
    max_residual: float


@dataclass(frozen=True)
class LocalCGLPResult:
    scenario_cut: ScenarioCut
    certificates: tuple[LocalCGLPMultiplierCertificate, ...]
    max_certificate_residual: float


def _raw_symbolic_multiplier_coverage_status(
    *,
    covered_solver_row_count: int,
    uncovered_solver_row_count: int,
    dual_row_count: int,
) -> str:
    if dual_row_count <= 0:
        return "NO_SOLVER_DUAL_ROWS_FOR_SYMBOLIC_MULTIPLIER_COVERAGE"
    if covered_solver_row_count > 0 and uncovered_solver_row_count == 0:
        return "FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC"
    return "FIXED_LEAF_RAW_AC_SOC_DUAL_ROW_EXPORT_INCOMPLETE"


def _raw_symbolic_projection_status(
    *,
    source_row_count: int,
    unaccounted_row_count: int,
    dual_row_count: int,
) -> str:
    if dual_row_count <= 0:
        return "NO_DUAL_LEAF_ROWS_FOR_RAW_SYMBOLIC_PROJECTION"
    if source_row_count <= 0:
        return "NO_RAW_SYMBOLIC_ROWS_FOR_PROJECTION"
    if unaccounted_row_count == 0:
        return "ALL_RAW_SYMBOLIC_ROWS_PROJECTED_OR_REPLACED_NOT_FULL_PARAMETRIC"
    return "PARTIAL_RAW_SYMBOLIC_ROWS_PROJECTED_NOT_FULL_PARAMETRIC"


def _raw_multiplier_row_ledger_status(
    *,
    raw_pst_parametric_row_count: int,
    raw_pst_multiplier_row_count: int,
    raw_affine_recourse_row_count: int,
    raw_affine_multiplier_row_count: int,
    raw_conic_recourse_row_count: int,
    raw_conic_symbolic_support_row_count: int,
    raw_recourse_unexported_count: int,
    raw_symbolic_multiplier_uncovered_solver_row_count: int,
    raw_symbolic_projection_unaccounted_row_count: int,
    max_raw_constraint_inventory_dual_objective_gap: float,
    tolerance: float = 1e-7,
) -> tuple[str, int, int]:
    covered_count = (
        raw_pst_parametric_row_count
        + raw_affine_recourse_row_count
        + raw_conic_recourse_row_count
    )
    uncovered_count = (
        max(0, raw_pst_parametric_row_count - raw_pst_multiplier_row_count)
        + max(0, raw_affine_recourse_row_count - raw_affine_multiplier_row_count)
        + max(0, raw_conic_recourse_row_count - raw_conic_symbolic_support_row_count)
        + raw_recourse_unexported_count
        + raw_symbolic_multiplier_uncovered_solver_row_count
        + raw_symbolic_projection_unaccounted_row_count
    )
    if covered_count <= 0:
        return ("NO_RAW_MULTIPLIER_LEDGER_ROWS", covered_count, uncovered_count)
    if uncovered_count != 0:
        return (
            "RAW_MULTIPLIER_ROW_LEDGER_INCOMPLETE",
            covered_count,
            uncovered_count,
        )
    if max_raw_constraint_inventory_dual_objective_gap > tolerance:
        return (
            "RAW_MULTIPLIER_ROW_LEDGER_DUAL_OBJECTIVE_FAIL",
            covered_count,
            uncovered_count,
        )
    return ("PASS", covered_count, uncovered_count)


def one_hot_region(tap_values: Sequence[int]) -> FirstStageRegion:
    width = len(tap_values)
    if width <= 0:
        raise ValueError("tap domain must be nonempty")
    return FirstStageRegion(
        (
            tuple(1.0 for _ in tap_values),
            tuple(-1.0 for _ in tap_values),
        ),
        (1.0, -1.0),
    )


def _fixed_tap_region(tap_values: Sequence[int], tap: int) -> FirstStageRegion:
    if tap not in tap_values:
        raise ValueError("tap is outside the tap domain")
    tap_idx = tuple(tap_values).index(tap)
    fixed = tuple(1.0 if idx == tap_idx else 0.0 for idx in range(len(tap_values)))
    return FirstStageRegion(
        one_hot_region(tap_values).f_matrix + (fixed, tuple(-value for value in fixed)),
        one_hot_region(tap_values).a_vector + (1.0, -1.0),
    )


def _tap_complement_region(
    tap_values: Sequence[int],
    covered_taps: Sequence[int],
) -> FirstStageRegion:
    tap_index = {tap: idx for idx, tap in enumerate(tap_values)}
    if any(tap not in tap_index for tap in covered_taps):
        raise ValueError("covered tap is outside the tap domain")
    base = one_hot_region(tap_values)
    rows = list(base.f_matrix)
    rhs = list(base.a_vector)
    for tap in covered_taps:
        idx = tap_index[tap]
        rows.append(tuple(-1.0 if col == idx else 0.0 for col in range(len(tap_values))))
        rhs.append(0.0)
    return FirstStageRegion(tuple(rows), tuple(rhs))


def _raw_pst_multiplier_summary(node) -> tuple[int, int, float]:
    dual_by_id = {
        row.row_id: row.dual_value
        for row in node.raw_pst_balance_dual_rows
    }
    dual_by_id.update({
        row.row_id: row.dual_value
        for row in node.raw_pst_loss_dual_rows
    })
    width = (
        len(node.raw_pst_parametric_rows[0].technology_coefficients)
        if node.raw_pst_parametric_rows else 0
    )
    coefficients = [0.0 for _ in range(width)]
    active_count = 0
    for row in node.raw_pst_parametric_rows:
        dual_value = dual_by_id.get(row.source_dual_row_id, float("nan"))
        if not isfinite(dual_value):
            continue
        multiplier = max(row.sign * dual_value, 0.0)
        if row.quantity == "loss_epigraph":
            multiplier = max(dual_value, 0.0)
        if multiplier <= 1e-12:
            continue
        active_count += 1
        for idx, value in enumerate(row.technology_coefficients):
            coefficients[idx] += multiplier * value
    return (
        len(node.raw_pst_parametric_rows),
        active_count,
        float(sum(abs(value) for value in coefficients)),
    )


def _raw_pst_symbolic_master_rows(node) -> tuple[RawPSTSymbolicMasterRow, ...]:
    dual_by_id = {
        row.row_id: row.dual_value
        for row in node.raw_pst_balance_dual_rows
    }
    dual_by_id.update({
        row.row_id: row.dual_value
        for row in node.raw_pst_loss_dual_rows
    })
    rows: tuple[RawPSTSymbolicMasterRow, ...] = ()
    for row in node.raw_pst_parametric_rows:
        dual_value = dual_by_id.get(row.source_dual_row_id, float("nan"))
        if not isfinite(dual_value):
            continue
        multiplier = max(row.sign * dual_value, 0.0)
        if row.quantity == "loss_epigraph":
            multiplier = max(dual_value, 0.0)
        if multiplier <= 1e-12:
            continue
        coefficient_scale = (
            -multiplier
            if row.quantity.startswith("parametric_obbt_")
            else multiplier
        )
        constant = (
            multiplier * row.rhs_constant
            if row.quantity.startswith("parametric_obbt_")
            else -multiplier * row.rhs_constant
        )
        rows = rows + (
            RawPSTSymbolicMasterRow(
                row_id=f"symbolic_master_{row.row_id}",
                source_parametric_row_id=row.row_id,
                source_dual_row_id=row.source_dual_row_id,
                coefficients=tuple(
                    coefficient_scale * value
                    for value in row.technology_coefficients
                ),
                constant=constant,
                multiplier=float(multiplier),
                active_residual=row.active_residual,
            ),
        )
    return rows


def _raw_pst_symbolic_master_summary(node) -> tuple[int, float, float]:
    rows = _raw_pst_symbolic_master_rows(node)
    return (
        len(rows),
        float(sum(sum(abs(value) for value in row.coefficients) for row in rows)),
        max((row.active_residual for row in rows), default=float("inf")),
    )


def _raw_pst_recourse_matrix_summary(
    node,
    tap_values: Sequence[int],
) -> tuple[int, float, float]:
    if node.tap not in tap_values:
        return (0, 0.0, float("inf"))
    selected_idx = tuple(tap_values).index(node.tap)
    row_count = 0
    coefficient_l1 = 0.0
    selected_residual = 0.0
    for row in node.raw_pst_parametric_rows:
        if len(row.x_coefficients_by_tap) != len(tap_values):
            continue
        row_count += 1
        coefficient_l1 += sum(
            abs(value)
            for tap_coefficients in row.x_coefficients_by_tap
            for value in tap_coefficients
        )
        selected_residual = max(
            selected_residual,
            sum(
                abs(left - right)
                for left, right in zip(
                    row.x_coefficients_by_tap[selected_idx],
                    row.x_coefficients,
                )
            ),
        )
    return (row_count, float(coefficient_l1), float(selected_residual))


def _raw_pst_recourse_matrix_cglp_summary(
    *,
    raw_pst_matrix_rows: int,
    raw_pst_parametric_rows: int,
    fixed_tap_region_used: bool,
) -> tuple[int, str]:
    if raw_pst_parametric_rows <= 0:
        return (0, "NO_PST_RECOURSE_MATRIX_ROWS")
    if fixed_tap_region_used and raw_pst_matrix_rows == raw_pst_parametric_rows:
        return (raw_pst_matrix_rows, "PASS")
    return (0, "NOT_CGLP_INTEGRATED")


def _raw_affine_multiplier_summary(node) -> tuple[int, int, float, float]:
    coefficient_l1 = 0.0
    constant_l1 = 0.0
    active_count = 0
    for row in node.raw_affine_recourse_rows:
        if row.form == "affine_expr_eq_0":
            multiplier = abs(row.dual_value)
        else:
            multiplier = max(row.dual_value, 0.0)
        if multiplier <= 1e-12:
            continue
        active_count += 1
        coefficient_l1 += multiplier * sum(abs(value) for value in row.recourse_coefficients)
        constant_l1 += multiplier * abs(row.constant)
    return (
        len(node.raw_affine_recourse_rows),
        active_count,
        float(coefficient_l1),
        float(constant_l1),
    )


def _raw_affine_symbolic_constant_rows(node) -> tuple[RawAffineSymbolicConstantRow, ...]:
    rows: tuple[RawAffineSymbolicConstantRow, ...] = ()
    for row in node.raw_affine_recourse_rows:
        if row.form == "affine_expr_eq_0":
            multiplier = row.dual_value
            active = abs(multiplier) > 1e-12
        else:
            multiplier = max(row.dual_value, 0.0)
            active = multiplier > 1e-12
        if not active:
            continue
        rows = rows + (
            RawAffineSymbolicConstantRow(
                row_id=f"symbolic_constant_{row.row_id}",
                source_recourse_row_id=row.row_id,
                constant=float(multiplier * row.constant),
                multiplier=float(multiplier),
                active_residual=row.active_residual,
            ),
        )
    return rows


def _raw_affine_symbolic_constant_summary(node) -> tuple[int, float, float]:
    rows = _raw_affine_symbolic_constant_rows(node)
    return (
        len(rows),
        float(sum(abs(row.constant) for row in rows)),
        max((row.active_residual for row in rows), default=float("inf")),
    )


def _raw_conic_symbolic_support_rows(node) -> tuple[RawConicSymbolicSupportRow, ...]:
    rows: tuple[RawConicSymbolicSupportRow, ...] = ()
    for row in node.raw_conic_recourse_rows:
        dual_norm_l1 = abs(row.dual_head) + sum(abs(value) for value in row.dual_tail)
        if dual_norm_l1 <= 1e-12:
            continue
        coefficients = [row.dual_head * value for value in row.t_coefficients]
        for dual_value, x_coefficients in zip(row.dual_tail, row.x_coefficients):
            for idx, value in enumerate(x_coefficients):
                coefficients[idx] += dual_value * value
        constant = row.dual_head * row.t_constant + sum(
            dual_value * value
            for dual_value, value in zip(row.dual_tail, row.x_constants)
        )
        rows = rows + (
            RawConicSymbolicSupportRow(
                row_id=f"symbolic_support_{row.row_id}",
                source_recourse_row_id=row.row_id,
                coefficient_l1=float(sum(abs(value) for value in coefficients)),
                constant=float(constant),
                dual_norm_l1=float(dual_norm_l1),
                active_residual=row.active_residual,
            ),
        )
    return rows


def _raw_conic_symbolic_support_summary(node) -> tuple[int, float, float, float]:
    rows = _raw_conic_symbolic_support_rows(node)
    return (
        len(rows),
        float(sum(row.coefficient_l1 for row in rows)),
        float(sum(abs(row.constant) for row in rows)),
        max((row.active_residual for row in rows), default=float("inf")),
    )


def _raw_symbolic_multiplier_candidate_summary(
    node,
    tap_values: Sequence[int],
) -> tuple[int, int, int, float]:
    pst_rows = _raw_pst_symbolic_master_rows(node)
    pst_source_ids = {row.source_dual_row_id for row in pst_rows}
    all_affine_rows = _raw_affine_symbolic_constant_rows(node)
    replaced_affine_rows = tuple(
        row for row in all_affine_rows
        if row.source_recourse_row_id in pst_source_ids
    )
    affine_rows = tuple(
        row for row in all_affine_rows
        if row.source_recourse_row_id not in pst_source_ids
    )
    conic_rows = _raw_conic_symbolic_support_rows(node)
    if not (pst_rows or affine_rows or conic_rows):
        return (0, 0, 0, float("inf"))
    y = tuple(1.0 if tap == node.tap else 0.0 for tap in tap_values)
    pst_value = sum(
        row.constant + sum(coef * value for coef, value in zip(row.coefficients, y))
        for row in pst_rows
    )
    affine_value = sum(row.constant for row in affine_rows)
    conic_value = sum(row.constant for row in conic_rows)
    assembled_value = pst_value + affine_value + conic_value
    return (
        len(pst_rows) + len(affine_rows) + len(conic_rows),
        1,
        len(replaced_affine_rows),
        abs(float(node.dual_objective_value) - assembled_value),
    )


def _raw_symbolic_multiplier_node_cut(
    node,
    tap_values: Sequence[int],
) -> tuple[tuple[float, ...], float, float]:
    pst_rows = _raw_pst_symbolic_master_rows(node)
    pst_source_ids = {row.source_dual_row_id for row in pst_rows}
    all_affine_rows = _raw_affine_symbolic_constant_rows(node)
    affine_rows = tuple(
        row for row in all_affine_rows
        if row.source_recourse_row_id not in pst_source_ids
    )
    conic_rows = _raw_conic_symbolic_support_rows(node)
    width = len(tap_values)
    if not (pst_rows or affine_rows or conic_rows):
        return (tuple(0.0 for _ in range(width)), 0.0, float("inf"))
    coefficients = [0.0 for _ in range(width)]
    constant = 0.0
    for row in pst_rows:
        for idx, value in enumerate(row.coefficients):
            coefficients[idx] += value
        constant += row.constant
    for row in affine_rows:
        constant += row.constant
    for row in conic_rows:
        constant += row.constant
    y = tuple(1.0 if tap == node.tap else 0.0 for tap in tap_values)
    value_at_leaf = constant + sum(
        coefficient * y_value
        for coefficient, y_value in zip(coefficients, y)
    )
    return (
        tuple(float(value) for value in coefficients),
        float(constant),
        abs(float(node.dual_objective_value) - value_at_leaf),
    )


def _clean_float(value: float, tolerance: float = 1e-9) -> float:
    return 0.0 if abs(value) <= tolerance else float(value)


def _clean_tuple(values: Sequence[float], tolerance: float = 1e-9) -> tuple[float, ...]:
    return tuple(_clean_float(float(value), tolerance) for value in values)


def _solve_scenario_cut_by_local_cglp(
    *,
    scenario: str,
    y_current: Sequence[int | float],
    node_cuts: Sequence[ScenarioNodeCut],
    node_regions: Sequence[FirstStageRegion],
) -> LocalCGLPResult:
    if len(node_cuts) != len(node_regions):
        raise ValueError("node cuts and node regions must match")
    if not node_cuts:
        raise ValueError("at least one local node cut is required")
    y_dim = len(y_current)
    if any(region.y_dim != y_dim for region in node_regions):
        raise ValueError("node regions must share y dimension")
    if any(len(node.coefficients) != y_dim for node in node_cuts):
        raise ValueError("node cut width mismatch")

    zeta_idx = y_dim
    offsets: list[tuple[int, int, int]] = []
    total_vars = y_dim + 1
    for region in node_regions:
        sigma_start = total_vars
        gamma_start = sigma_start + region.row_count
        total_vars = gamma_start + y_dim
        offsets.append((sigma_start, gamma_start, region.row_count))

    objective = [0.0 for _ in range(total_vars)]
    for idx, value in enumerate(y_current):
        objective[idx] = -float(value)
    objective[zeta_idx] = -1.0

    inequalities: list[list[float]] = []
    rhs: list[float] = []
    for node, region, (sigma_start, gamma_start, _row_count) in zip(
        node_cuts, node_regions, offsets
    ):
        for col in range(y_dim):
            row = [0.0 for _ in range(total_vars)]
            row[col] = 1.0
            for f_idx, f_row in enumerate(region.f_matrix):
                row[sigma_start + f_idx] = f_row[col]
            row[gamma_start + col] = -1.0
            inequalities.append(row)
            rhs.append(float(node.coefficients[col]))

        row = [0.0 for _ in range(total_vars)]
        row[zeta_idx] = 1.0
        for f_idx, a_value in enumerate(region.a_vector):
            row[sigma_start + f_idx] = -float(a_value)
        for col in range(y_dim):
            row[gamma_start + col] = 1.0
        inequalities.append(row)
        rhs.append(float(node.constant))

    bounds = [(None, None) for _ in range(y_dim + 1)]
    bounds.extend((0.0, None) for _ in range(total_vars - y_dim - 1))
    result = linprog(
        c=objective,
        A_ub=inequalities,
        b_ub=rhs,
        bounds=bounds,
        method="highs",
    )
    if not result.success:
        raise ValueError(f"local CGLP solve failed for {scenario}: {result.message}")
    cut = ScenarioCut(
        scenario=scenario,
        coefficients=_clean_tuple(result.x[:y_dim]),
        constant=_clean_float(result.x[zeta_idx]),
        leaf_count=len(node_cuts),
        cglp_objective=float(-result.fun),
        node_ids=tuple(node.leaf_id for node in node_cuts),
    )
    certificates: tuple[LocalCGLPMultiplierCertificate, ...] = ()
    for node, region, (sigma_start, gamma_start, _row_count) in zip(
        node_cuts, node_regions, offsets
    ):
        sigma = tuple(float(value) for value in result.x[sigma_start:gamma_start])
        gamma = tuple(float(value) for value in result.x[gamma_start:gamma_start + y_dim])
        residuals: list[float] = []
        for col in range(y_dim):
            lhs = (
                cut.coefficients[col]
                + sum(f_row[col] * sigma_value for f_row, sigma_value in zip(region.f_matrix, sigma))
                - gamma[col]
            )
            residuals.append(lhs - node.coefficients[col])
        constant_lhs = (
            cut.constant
            - sum(a_value * sigma_value for a_value, sigma_value in zip(region.a_vector, sigma))
            + sum(gamma)
        )
        residuals.append(constant_lhs - node.constant)
        residuals.extend(-value for value in sigma)
        residuals.extend(-value for value in gamma)
        max_residual = max((max(0.0, value) for value in residuals), default=0.0)
        certificates = certificates + (
            LocalCGLPMultiplierCertificate(
                node_id=node.leaf_id,
                sigma_multipliers=sigma,
                gamma_multipliers=gamma,
                max_residual=float(max_residual),
            ),
        )
    return LocalCGLPResult(
        scenario_cut=cut,
        certificates=certificates,
        max_certificate_residual=max(
            (certificate.max_residual for certificate in certificates),
            default=float("inf"),
        ),
    )


def solve_leaf_cglp_cut(
    *,
    case: RingACCase | None = None,
    tap_values: Sequence[int],
    selected_tap: int,
    oracle: RingFixedTapSpatialBNBResult,
    global_floor: float,
    parametric_all_tap_rows: bool = False,
    parametric_max_nodes: int | None = 4,
    covered_tap_oracles: Sequence[tuple[int, RingFixedTapSpatialBNBResult]] | None = None,
    use_selected_tap_raw_symbolic_node_rows: bool = False,
    use_selected_tap_complement_floor: bool = False,
    use_kocuk_callback_policy: bool = False,
    use_obbt_bound_tightening: bool = False,
    use_obbt_dual_improvement: bool = False,
    use_cut_loop: bool = False,
    use_cycle_mccormick_cut_loop: bool = True,
    use_cycle_discretized_mccormick_cut_loop: bool = False,
    use_cycle_sdp_cut_loop: bool = True,
    spatial_angle_tolerance: float = 1e-4,
) -> RingCGLPCutData:
    if selected_tap not in tap_values:
        raise ValueError("selected tap is outside the tap domain")
    if parametric_all_tap_rows and case is None:
        raise ValueError("case is required for finite-domain parametric leaf rows")
    selected_idx = tuple(tap_values).index(selected_tap)
    y_current = tuple(1 if idx == selected_idx else 0 for idx in range(len(tap_values)))
    covered_tap_oracles_tuple = tuple(covered_tap_oracles or ())
    covered_taps = tuple(
        tap
        for tap, _tap_oracle in covered_tap_oracles_tuple
        if tap in tap_values
    )
    use_accumulated_tap_rows = (
        bool(covered_tap_oracles_tuple)
        and use_selected_tap_raw_symbolic_node_rows
        and not parametric_all_tap_rows
    )
    dual_rows: tuple[RingLeafDualRow, ...] = ()
    solved_leaves = tuple(
        leaf for leaf in oracle.leaves
        if leaf.node.solver_status in SOLVED_STATUSES
        and isfinite(leaf.node.objective_value)
    )
    leaves = tuple(
        leaf for leaf in solved_leaves
        if leaf.node.dual_available
    )
    bnu_leaf_count = len(solved_leaves)
    bnu_dual_backed_leaf_count = len(leaves)
    bnu_missing_dual_leaf_count = max(0, bnu_leaf_count - bnu_dual_backed_leaf_count)
    bnu_partition_statuses = (oracle.coverage.status,)
    bnu_partition_leaf_count = oracle.coverage.leaf_count
    bnu_partition_volume_gap = oracle.coverage.volume_gap
    bnu_partition_max_depth = oracle.coverage.max_depth
    bnu_tap_count = len(tap_values)
    bnu_covered_tap_count = 1
    node_regions: tuple[FirstStageRegion, ...] = ()
    domain_bundle_oracle_lower_bounds: tuple[float, ...] = ()
    if parametric_all_tap_rows or use_accumulated_tap_rows:
        bnu_leaf_count = 0
        bnu_dual_backed_leaf_count = 0
        bnu_missing_dual_leaf_count = 0
        bnu_partition_statuses = ()
        bnu_partition_leaf_count = 0
        bnu_partition_volume_gap = 0.0
        bnu_partition_max_depth = 0
        bnu_covered_tap_count = 0
        for tap_idx, tap in enumerate(tap_values):
            accumulated_tap_oracles = tuple(
                tap_oracle
                for covered_tap, tap_oracle in covered_tap_oracles_tuple
                if covered_tap == tap
            )
            if use_accumulated_tap_rows and not accumulated_tap_oracles:
                continue
            bnu_covered_tap_count += 1
            tap_oracle = (
                accumulated_tap_oracles[-1]
                if accumulated_tap_oracles
                else (
                    oracle
                    if tap == selected_tap
                    else solve_ring_fixed_tap_spatial_bnb(
                        case,
                        tap,
                        max_nodes=parametric_max_nodes,
                        gap_tolerance=max(1e-3, oracle.gap),
                        angle_tolerance=spatial_angle_tolerance,
                        use_kocuk_callback_policy=use_kocuk_callback_policy,
                        use_obbt_bound_tightening=use_obbt_bound_tightening,
                        use_obbt_dual_improvement=use_obbt_dual_improvement,
                        use_cut_loop=use_cut_loop,
                        use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
                        use_cycle_discretized_mccormick_cut_loop=use_cycle_discretized_mccormick_cut_loop,
                        use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
                    )
                )
            )
            domain_bundle_oracle_lower_bounds = domain_bundle_oracle_lower_bounds + (
                float(tap_oracle.lower_bound),
            )
            bnu_partition_statuses = bnu_partition_statuses + (tap_oracle.coverage.status,)
            bnu_partition_leaf_count += tap_oracle.coverage.leaf_count
            bnu_partition_volume_gap = max(
                bnu_partition_volume_gap,
                tap_oracle.coverage.volume_gap,
            )
            bnu_partition_max_depth = max(
                bnu_partition_max_depth,
                tap_oracle.coverage.max_depth,
            )
            tap_solved_leaves = tuple(
                leaf for leaf in tap_oracle.leaves
                if leaf.node.solver_status in SOLVED_STATUSES
                and isfinite(leaf.node.objective_value)
            )
            tap_leaves = tuple(
                leaf for leaf in tap_solved_leaves
                if leaf.node.dual_available
            )
            bnu_leaf_count += len(tap_solved_leaves)
            bnu_dual_backed_leaf_count += len(tap_leaves)
            bnu_missing_dual_leaf_count += max(0, len(tap_solved_leaves) - len(tap_leaves))
            for leaf in tap_leaves:
                multiplier_rows, multiplier_active_rows, multiplier_l1 = (
                    _raw_pst_multiplier_summary(leaf.node)
                )
                (
                    pst_symbolic_rows,
                    pst_symbolic_coeff_l1,
                    max_pst_symbolic_residual,
                ) = _raw_pst_symbolic_master_summary(leaf.node)
                (
                    raw_pst_matrix_rows,
                    raw_pst_matrix_l1,
                    max_raw_pst_matrix_selected_residual,
                ) = _raw_pst_recourse_matrix_summary(leaf.node, tap_values)
                (
                    raw_pst_matrix_cglp_rows,
                    raw_pst_matrix_cglp_status,
                ) = _raw_pst_recourse_matrix_cglp_summary(
                    raw_pst_matrix_rows=raw_pst_matrix_rows,
                    raw_pst_parametric_rows=leaf.node.raw_pst_parametric_row_count,
                    fixed_tap_region_used=(
                        bool(parametric_all_tap_rows)
                        or bool(use_selected_tap_complement_floor)
                    ),
                )
                (
                    affine_multiplier_rows,
                    affine_multiplier_active_rows,
                    affine_multiplier_coeff_l1,
                    affine_multiplier_const_l1,
                ) = _raw_affine_multiplier_summary(leaf.node)
                (
                    affine_symbolic_rows,
                    affine_symbolic_const_l1,
                    max_affine_symbolic_residual,
                ) = _raw_affine_symbolic_constant_summary(leaf.node)
                (
                    conic_symbolic_rows,
                    conic_symbolic_coeff_l1,
                    conic_symbolic_const_l1,
                    max_conic_symbolic_residual,
                ) = _raw_conic_symbolic_support_summary(leaf.node)
                (
                    raw_symbolic_piece_rows,
                    raw_symbolic_candidate_count,
                    raw_symbolic_replaced_affine_rows,
                    raw_symbolic_objective_gap,
                ) = _raw_symbolic_multiplier_candidate_summary(
                    leaf.node,
                    tap_values,
                )
                raw_symbolic_source_rows = (
                    pst_symbolic_rows
                    + affine_symbolic_rows
                    + conic_symbolic_rows
                )
                raw_symbolic_unaccounted_rows = max(
                    0,
                    raw_symbolic_source_rows
                    - raw_symbolic_piece_rows
                    - raw_symbolic_replaced_affine_rows,
                )
                (
                    raw_symbolic_coefficients,
                    raw_symbolic_constant,
                    raw_symbolic_node_cut_gap,
                ) = _raw_symbolic_multiplier_node_cut(
                    leaf.node,
                    tap_values,
                )
                coefficients = raw_symbolic_coefficients
                constant = raw_symbolic_constant
                raw_symbolic_nonselected_l1 = sum(
                    abs(coefficient)
                    for idx, coefficient in enumerate(raw_symbolic_coefficients)
                    if idx != tap_idx
                )
                dual_rows = dual_rows + (
                    RingLeafDualRow(
                        leaf_id=f"tap={tap}:leaf={leaf.leaf_id}",
                        coefficients=coefficients,
                        constant=constant,
                        primal_lower_bound=leaf.node.objective_value,
                        dual_objective=leaf.node.dual_objective_value,
                        duality_gap=leaf.node.dual_objective_gap,
                        raw_pst_constraint_dual_row_count=leaf.node.raw_pst_constraint_dual_row_count,
                        max_raw_pst_constraint_dual_abs=leaf.node.max_raw_pst_constraint_dual_abs,
                        raw_pst_loss_dual_row_count=leaf.node.raw_pst_loss_dual_row_count,
                        max_raw_pst_loss_dual_abs=leaf.node.max_raw_pst_loss_dual_abs,
                        raw_pst_loss_parametric_row_count=sum(
                            1
                            for row in leaf.node.raw_pst_parametric_rows
                            if row.quantity == "loss_epigraph"
                        ),
                        max_raw_pst_loss_parametric_row_residual=max(
                            (
                                row.active_residual
                                for row in leaf.node.raw_pst_parametric_rows
                                if row.quantity == "loss_epigraph"
                            ),
                            default=float("inf"),
                        ),
                        raw_pst_parametric_row_count=leaf.node.raw_pst_parametric_row_count,
                        max_raw_pst_parametric_row_residual=leaf.node.max_raw_pst_parametric_row_residual,
                        raw_pst_recourse_matrix_parametric_row_count=raw_pst_matrix_rows,
                        raw_pst_recourse_matrix_cglp_row_count=(
                            raw_pst_matrix_cglp_rows
                        ),
                        raw_pst_recourse_matrix_cglp_status=(
                            raw_pst_matrix_cglp_status
                        ),
                        raw_pst_recourse_matrix_coefficient_l1=raw_pst_matrix_l1,
                        max_raw_pst_recourse_matrix_selected_residual=(
                            max_raw_pst_matrix_selected_residual
                        ),
                        raw_pst_multiplier_row_count=multiplier_rows,
                        raw_pst_multiplier_active_row_count=multiplier_active_rows,
                        raw_pst_multiplier_coefficient_l1=multiplier_l1,
                        raw_pst_symbolic_master_row_count=pst_symbolic_rows,
                        raw_pst_symbolic_master_coefficient_l1=pst_symbolic_coeff_l1,
                        max_raw_pst_symbolic_master_row_residual=max_pst_symbolic_residual,
                        raw_affine_multiplier_row_count=affine_multiplier_rows,
                        raw_affine_multiplier_active_row_count=affine_multiplier_active_rows,
                        raw_affine_multiplier_coefficient_l1=affine_multiplier_coeff_l1,
                        raw_affine_multiplier_constant_l1=affine_multiplier_const_l1,
                        raw_affine_symbolic_constant_row_count=affine_symbolic_rows,
                        raw_affine_symbolic_constant_l1=affine_symbolic_const_l1,
                        max_raw_affine_symbolic_constant_residual=max_affine_symbolic_residual,
                        raw_constraint_inventory_row_count=(
                            leaf.node.raw_constraint_inventory_row_count
                        ),
                        raw_constraint_inventory_unexported_count=(
                            leaf.node.raw_constraint_inventory_unexported_count
                        ),
                        raw_constraint_inventory_dual_objective_gap=(
                            leaf.node.raw_constraint_inventory_dual_objective_gap
                        ),
                        raw_affine_recourse_row_count=leaf.node.raw_affine_recourse_row_count,
                        raw_affine_recourse_unexported_conic_count=(
                            leaf.node.raw_affine_recourse_unexported_conic_count
                        ),
                        max_raw_affine_recourse_residual=leaf.node.max_raw_affine_recourse_residual,
                        raw_conic_recourse_row_count=leaf.node.raw_conic_recourse_row_count,
                        raw_recourse_unexported_count=leaf.node.raw_recourse_unexported_count,
                        max_raw_conic_recourse_residual=leaf.node.max_raw_conic_recourse_residual,
                        raw_conic_symbolic_support_row_count=conic_symbolic_rows,
                        raw_conic_symbolic_support_coefficient_l1=conic_symbolic_coeff_l1,
                        raw_conic_symbolic_support_constant_l1=conic_symbolic_const_l1,
                        max_raw_conic_symbolic_support_residual=max_conic_symbolic_residual,
                        raw_symbolic_multiplier_piece_row_count=raw_symbolic_piece_rows,
                        raw_symbolic_multiplier_replaced_affine_row_count=(
                            raw_symbolic_replaced_affine_rows
                        ),
                        raw_symbolic_projection_source_row_count=raw_symbolic_source_rows,
                        raw_symbolic_projection_projected_row_count=raw_symbolic_piece_rows,
                        raw_symbolic_projection_replaced_row_count=(
                            raw_symbolic_replaced_affine_rows
                        ),
                        raw_symbolic_projection_unaccounted_row_count=(
                            raw_symbolic_unaccounted_rows
                        ),
                        raw_symbolic_multiplier_candidate_count=raw_symbolic_candidate_count,
                        max_raw_symbolic_multiplier_objective_gap=raw_symbolic_objective_gap,
                        raw_symbolic_node_cut_count=1,
                        max_raw_symbolic_node_cut_value_gap=raw_symbolic_node_cut_gap,
                        raw_symbolic_node_full_coefficient_row_count=1,
                        raw_symbolic_node_selector_value_row_count=0,
                        raw_symbolic_node_nonselected_coefficient_l1=(
                            raw_symbolic_nonselected_l1
                        ),
                        raw_symbolic_node_raw_constant_l1=abs(constant),
                    ),
                )
                node_region = (
                    one_hot_region(tap_values)
                    if (
                        use_accumulated_tap_rows
                        and not use_selected_tap_complement_floor
                    )
                    else _fixed_tap_region(tap_values, tap)
                )
                node_regions = node_regions + (node_region,)
    else:
        for leaf in leaves:
            multiplier_rows, multiplier_active_rows, multiplier_l1 = (
                _raw_pst_multiplier_summary(leaf.node)
            )
            (
                pst_symbolic_rows,
                pst_symbolic_coeff_l1,
                max_pst_symbolic_residual,
            ) = _raw_pst_symbolic_master_summary(leaf.node)
            (
                raw_pst_matrix_rows,
                raw_pst_matrix_l1,
                max_raw_pst_matrix_selected_residual,
            ) = _raw_pst_recourse_matrix_summary(leaf.node, tap_values)
            (
                raw_pst_matrix_cglp_rows,
                raw_pst_matrix_cglp_status,
            ) = _raw_pst_recourse_matrix_cglp_summary(
                raw_pst_matrix_rows=raw_pst_matrix_rows,
                raw_pst_parametric_rows=leaf.node.raw_pst_parametric_row_count,
                fixed_tap_region_used=(
                    bool(use_selected_tap_raw_symbolic_node_rows)
                    and bool(use_selected_tap_complement_floor)
                ),
            )
            (
                affine_multiplier_rows,
                affine_multiplier_active_rows,
                affine_multiplier_coeff_l1,
                affine_multiplier_const_l1,
            ) = _raw_affine_multiplier_summary(leaf.node)
            (
                affine_symbolic_rows,
                affine_symbolic_const_l1,
                max_affine_symbolic_residual,
            ) = _raw_affine_symbolic_constant_summary(leaf.node)
            (
                conic_symbolic_rows,
                conic_symbolic_coeff_l1,
                conic_symbolic_const_l1,
                max_conic_symbolic_residual,
            ) = _raw_conic_symbolic_support_summary(leaf.node)
            (
                raw_symbolic_piece_rows,
                raw_symbolic_candidate_count,
                raw_symbolic_replaced_affine_rows,
                raw_symbolic_objective_gap,
            ) = _raw_symbolic_multiplier_candidate_summary(
                leaf.node,
                tap_values,
            )
            raw_symbolic_source_rows = (
                pst_symbolic_rows
                + affine_symbolic_rows
                + conic_symbolic_rows
            )
            raw_symbolic_unaccounted_rows = max(
                0,
                raw_symbolic_source_rows
                - raw_symbolic_piece_rows
                - raw_symbolic_replaced_affine_rows,
            )
            if use_selected_tap_raw_symbolic_node_rows:
                (
                    coefficients,
                    constant,
                    raw_symbolic_node_cut_gap,
                ) = _raw_symbolic_multiplier_node_cut(
                    leaf.node,
                    tap_values,
                )
                raw_symbolic_node_cut_count = 1
                raw_symbolic_node_full_coefficient_row_count = 1
                raw_symbolic_node_selector_value_row_count = 0
                raw_symbolic_node_nonselected_coefficient_l1 = sum(
                    abs(coefficient)
                    for idx, coefficient in enumerate(coefficients)
                    if idx != selected_idx
                )
                raw_symbolic_node_raw_constant_l1 = abs(constant)
                if use_selected_tap_complement_floor:
                    node_regions = node_regions + (
                        _fixed_tap_region(tap_values, selected_tap),
                    )
            else:
                coefficients = tuple(
                    leaf.node.dual_objective_value - global_floor
                    if idx == selected_idx else 0.0
                    for idx in range(len(tap_values))
                )
                constant = global_floor
                raw_symbolic_node_cut_gap = float("inf")
                raw_symbolic_node_cut_count = 0
                raw_symbolic_node_full_coefficient_row_count = 0
                raw_symbolic_node_selector_value_row_count = 0
                raw_symbolic_node_nonselected_coefficient_l1 = 0.0
                raw_symbolic_node_raw_constant_l1 = 0.0
            row_dual_objective = leaf.node.dual_objective_value
            row_primal_lower_bound = leaf.node.objective_value
            row_duality_gap = leaf.node.dual_objective_gap
            leaf_id = f"tap={selected_tap}:leaf={leaf.leaf_id}"
            dual_rows = dual_rows + (
                RingLeafDualRow(
                    leaf_id=leaf_id,
                    coefficients=coefficients,
                    constant=constant,
                    primal_lower_bound=row_primal_lower_bound,
                    dual_objective=row_dual_objective,
                    duality_gap=row_duality_gap,
                    raw_pst_constraint_dual_row_count=leaf.node.raw_pst_constraint_dual_row_count,
                    max_raw_pst_constraint_dual_abs=leaf.node.max_raw_pst_constraint_dual_abs,
                    raw_pst_loss_dual_row_count=leaf.node.raw_pst_loss_dual_row_count,
                    max_raw_pst_loss_dual_abs=leaf.node.max_raw_pst_loss_dual_abs,
                    raw_pst_loss_parametric_row_count=sum(
                        1
                        for row in leaf.node.raw_pst_parametric_rows
                        if row.quantity == "loss_epigraph"
                    ),
                    max_raw_pst_loss_parametric_row_residual=max(
                        (
                            row.active_residual
                            for row in leaf.node.raw_pst_parametric_rows
                            if row.quantity == "loss_epigraph"
                        ),
                        default=float("inf"),
                    ),
                    raw_pst_parametric_row_count=leaf.node.raw_pst_parametric_row_count,
                    max_raw_pst_parametric_row_residual=leaf.node.max_raw_pst_parametric_row_residual,
                    raw_pst_recourse_matrix_parametric_row_count=raw_pst_matrix_rows,
                    raw_pst_recourse_matrix_cglp_row_count=(
                        raw_pst_matrix_cglp_rows
                    ),
                    raw_pst_recourse_matrix_cglp_status=(
                        raw_pst_matrix_cglp_status
                    ),
                    raw_pst_recourse_matrix_coefficient_l1=raw_pst_matrix_l1,
                    max_raw_pst_recourse_matrix_selected_residual=(
                        max_raw_pst_matrix_selected_residual
                    ),
                    raw_pst_multiplier_row_count=multiplier_rows,
                    raw_pst_multiplier_active_row_count=multiplier_active_rows,
                    raw_pst_multiplier_coefficient_l1=multiplier_l1,
                    raw_pst_symbolic_master_row_count=pst_symbolic_rows,
                    raw_pst_symbolic_master_coefficient_l1=pst_symbolic_coeff_l1,
                    max_raw_pst_symbolic_master_row_residual=max_pst_symbolic_residual,
                    raw_affine_multiplier_row_count=affine_multiplier_rows,
                    raw_affine_multiplier_active_row_count=affine_multiplier_active_rows,
                    raw_affine_multiplier_coefficient_l1=affine_multiplier_coeff_l1,
                    raw_affine_multiplier_constant_l1=affine_multiplier_const_l1,
                    raw_affine_symbolic_constant_row_count=affine_symbolic_rows,
                    raw_affine_symbolic_constant_l1=affine_symbolic_const_l1,
                    max_raw_affine_symbolic_constant_residual=max_affine_symbolic_residual,
                    raw_constraint_inventory_row_count=leaf.node.raw_constraint_inventory_row_count,
                    raw_constraint_inventory_unexported_count=(
                        leaf.node.raw_constraint_inventory_unexported_count
                    ),
                    raw_constraint_inventory_dual_objective_gap=(
                        leaf.node.raw_constraint_inventory_dual_objective_gap
                    ),
                    raw_affine_recourse_row_count=leaf.node.raw_affine_recourse_row_count,
                    raw_affine_recourse_unexported_conic_count=(
                        leaf.node.raw_affine_recourse_unexported_conic_count
                    ),
                    max_raw_affine_recourse_residual=leaf.node.max_raw_affine_recourse_residual,
                    raw_conic_recourse_row_count=leaf.node.raw_conic_recourse_row_count,
                    raw_recourse_unexported_count=leaf.node.raw_recourse_unexported_count,
                    max_raw_conic_recourse_residual=leaf.node.max_raw_conic_recourse_residual,
                    raw_conic_symbolic_support_row_count=conic_symbolic_rows,
                    raw_conic_symbolic_support_coefficient_l1=conic_symbolic_coeff_l1,
                    raw_conic_symbolic_support_constant_l1=conic_symbolic_const_l1,
                    max_raw_conic_symbolic_support_residual=max_conic_symbolic_residual,
                    raw_symbolic_multiplier_piece_row_count=raw_symbolic_piece_rows,
                    raw_symbolic_multiplier_replaced_affine_row_count=(
                        raw_symbolic_replaced_affine_rows
                    ),
                    raw_symbolic_projection_source_row_count=raw_symbolic_source_rows,
                    raw_symbolic_projection_projected_row_count=raw_symbolic_piece_rows,
                    raw_symbolic_projection_replaced_row_count=(
                        raw_symbolic_replaced_affine_rows
                    ),
                    raw_symbolic_projection_unaccounted_row_count=(
                        raw_symbolic_unaccounted_rows
                    ),
                    raw_symbolic_multiplier_candidate_count=raw_symbolic_candidate_count,
                    max_raw_symbolic_multiplier_objective_gap=raw_symbolic_objective_gap,
                    raw_symbolic_node_cut_count=raw_symbolic_node_cut_count,
                    max_raw_symbolic_node_cut_value_gap=raw_symbolic_node_cut_gap,
                    raw_symbolic_node_full_coefficient_row_count=(
                        raw_symbolic_node_full_coefficient_row_count
                    ),
                    raw_symbolic_node_selector_value_row_count=(
                        raw_symbolic_node_selector_value_row_count
                    ),
                    raw_symbolic_node_nonselected_coefficient_l1=(
                        raw_symbolic_node_nonselected_coefficient_l1
                    ),
                    raw_symbolic_node_raw_constant_l1=(
                        raw_symbolic_node_raw_constant_l1
                    ),
                ),
            )
    node_cuts = tuple(
        ScenarioNodeCut(row.leaf_id, row.coefficients, row.constant)
        for row in dual_rows
    )
    selected_tap_complement_floor_added = False
    if (
        use_accumulated_tap_rows
        and dual_rows
        and len(tap_values) > len(set(covered_taps))
        and use_selected_tap_complement_floor
    ):
        node_cuts = node_cuts + (
            ScenarioNodeCut(
                leaf_id="master_selected_tap_set:complement_floor",
                coefficients=tuple(0.0 for _ in tap_values),
                constant=global_floor,
            ),
        )
        node_regions = node_regions + (
            _tap_complement_region(tap_values, covered_taps),
        )
        selected_tap_complement_floor_added = True
    if (
        use_selected_tap_raw_symbolic_node_rows
        and dual_rows
        and not use_accumulated_tap_rows
        and len(tap_values) > 1
        and use_selected_tap_complement_floor
    ):
        node_cuts = node_cuts + (
            ScenarioNodeCut(
                leaf_id=f"tap={selected_tap}:complement_floor",
                coefficients=tuple(0.0 for _ in tap_values),
                constant=global_floor,
            ),
        )
        node_regions = node_regions + (
            _tap_complement_region(tap_values, (selected_tap,)),
        )
        selected_tap_complement_floor_added = True
    if not node_cuts:
        coefficients = tuple(
            oracle.lower_bound - global_floor if idx == selected_idx else 0.0
            for idx in range(len(tap_values))
        )
        node_cuts = (
            ScenarioNodeCut(
                leaf_id=f"tap={selected_tap}:root",
                coefficients=coefficients,
                constant=global_floor,
            ),
        )
    cglp_certificate_count = 0
    max_cglp_certificate_residual = float("inf")
    domain_bundle_cuts: tuple[ScenarioCut, ...] = ()
    domain_bundle_cglp_results: tuple[LocalCGLPResult, ...] = ()
    if (parametric_all_tap_rows or use_accumulated_tap_rows) and dual_rows:
        local_cglp = _solve_scenario_cut_by_local_cglp(
            scenario="ring_pst",
            y_current=y_current,
            node_cuts=node_cuts,
            node_regions=node_regions,
        )
        scenario_cut = local_cglp.scenario_cut
        cglp_certificate_count = len(local_cglp.certificates)
        max_cglp_certificate_residual = local_cglp.max_certificate_residual
        if parametric_all_tap_rows:
            domain_bundle_cglp_results = tuple(
                _solve_scenario_cut_by_local_cglp(
                    scenario="ring_pst",
                    y_current=tuple(
                        1.0 if idx == target_idx else 0.0
                        for idx in range(len(tap_values))
                    ),
                    node_cuts=node_cuts,
                    node_regions=node_regions,
                )
                for target_idx in range(len(tap_values))
            )
            domain_bundle_cuts = tuple(
                result.scenario_cut for result in domain_bundle_cglp_results
            )
    elif use_selected_tap_raw_symbolic_node_rows and dual_rows:
        if not use_selected_tap_complement_floor:
            global_region = one_hot_region(tap_values)
            node_regions = tuple(global_region for _node in node_cuts)
        local_cglp = _solve_scenario_cut_by_local_cglp(
            scenario="ring_pst",
            y_current=y_current,
            node_cuts=node_cuts,
            node_regions=node_regions,
        )
        scenario_cut = local_cglp.scenario_cut
        cglp_certificate_count = len(local_cglp.certificates)
        max_cglp_certificate_residual = local_cglp.max_certificate_residual
    else:
        scenario_cut = solve_scenario_cut_by_cglp(
            scenario="ring_pst",
            y_current=y_current,
            region=one_hot_region(tap_values),
            node_cuts=node_cuts,
        )
    aggregated = aggregate_scenario_cuts(
        probabilities=(1.0,),
        scenario_cuts=(scenario_cut,),
    )
    covered_solver_row_count = sum(
        row.raw_affine_recourse_row_count + row.raw_conic_recourse_row_count
        for row in dual_rows
    )
    uncovered_solver_row_count = sum(row.raw_recourse_unexported_count for row in dual_rows)
    if parametric_all_tap_rows and dual_rows:
        bnu_leaf_union_status = (
            "FINITE_DOMAIN_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_KOCUK_LUO"
            if bnu_missing_dual_leaf_count == 0
            else "FINITE_DOMAIN_PARTIAL_SOLVED_LEAF_BNU_CGLP_NOT_FULL_KOCUK_LUO"
        )
        bnu_tap_domain_status = (
            "FINITE_DOMAIN_ALL_TAPS_IN_BNU_CGLP_NOT_FULL_KOCUK_LUO"
            if bnu_covered_tap_count == bnu_tap_count
            else "FINITE_DOMAIN_PARTIAL_TAPS_IN_BNU_CGLP_NOT_FULL_KOCUK_LUO"
        )
    elif use_accumulated_tap_rows and dual_rows:
        bnu_leaf_union_status = (
            "MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC"
            if bnu_missing_dual_leaf_count == 0
            else "MASTER_SELECTED_TAP_SET_PARTIAL_SOLVED_LEAF_BNU_CGLP_NOT_FULL_PARAMETRIC"
        )
        bnu_tap_domain_status = (
            "MASTER_SELECTED_TAP_SET_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC"
            if selected_tap_complement_floor_added
            else "MASTER_SELECTED_TAP_SET_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC"
        )
    elif use_selected_tap_raw_symbolic_node_rows and dual_rows:
        bnu_leaf_union_status = (
            "SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC"
            if bnu_missing_dual_leaf_count == 0
            else "SELECTED_TAP_PARTIAL_SOLVED_LEAF_BNU_CGLP_NOT_FULL_PARAMETRIC"
        )
        bnu_tap_domain_status = (
            "SELECTED_TAP_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC"
            if selected_tap_complement_floor_added
            else "SELECTED_TAP_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC"
        )
    elif dual_rows:
        bnu_leaf_union_status = "PERSPECTIVE_LEAF_EPIGRAPH_ROWS_NOT_RAW_BNU"
        bnu_tap_domain_status = "SELECTED_TAP_PERSPECTIVE_ROWS_NOT_RAW_BNU"
    else:
        bnu_leaf_union_status = "NO_DUAL_LEAF_ROWS_FALLBACK_ROOT_CUT"
        bnu_tap_domain_status = "NO_DUAL_TAP_ROWS_FALLBACK_ROOT_CUT"
    bnu_partition_status = (
        "PASS"
        if bnu_partition_statuses
        and all(status == "PASS" for status in bnu_partition_statuses)
        else "FAIL"
    )
    raw_symbolic_projection_source_row_count = sum(
        row.raw_symbolic_projection_source_row_count for row in dual_rows
    )
    raw_symbolic_projection_projected_row_count = sum(
        row.raw_symbolic_projection_projected_row_count for row in dual_rows
    )
    raw_symbolic_projection_replaced_row_count = sum(
        row.raw_symbolic_projection_replaced_row_count for row in dual_rows
    )
    raw_symbolic_projection_unaccounted_row_count = sum(
        row.raw_symbolic_projection_unaccounted_row_count for row in dual_rows
    )
    raw_pst_parametric_row_count = sum(
        row.raw_pst_parametric_row_count for row in dual_rows
    )
    raw_pst_recourse_matrix_parametric_row_count = sum(
        row.raw_pst_recourse_matrix_parametric_row_count for row in dual_rows
    )
    raw_pst_recourse_matrix_cglp_row_count = sum(
        row.raw_pst_recourse_matrix_cglp_row_count for row in dual_rows
    )
    raw_pst_recourse_matrix_cglp_status = (
        "PASS"
        if raw_pst_parametric_row_count > 0
        and raw_pst_recourse_matrix_cglp_row_count == raw_pst_parametric_row_count
        else (
            "NO_PST_RECOURSE_MATRIX_ROWS"
            if raw_pst_parametric_row_count == 0
            else "NOT_CGLP_INTEGRATED"
        )
    )
    raw_pst_recourse_matrix_coefficient_l1 = sum(
        row.raw_pst_recourse_matrix_coefficient_l1 for row in dual_rows
    )
    max_raw_pst_recourse_matrix_selected_residual = max(
        (
            row.max_raw_pst_recourse_matrix_selected_residual
            for row in dual_rows
        ),
        default=float("inf"),
    )
    raw_pst_multiplier_row_count = sum(
        row.raw_pst_multiplier_row_count for row in dual_rows
    )
    raw_affine_recourse_row_count = sum(
        row.raw_affine_recourse_row_count for row in dual_rows
    )
    raw_affine_multiplier_row_count = sum(
        row.raw_affine_multiplier_row_count for row in dual_rows
    )
    raw_conic_recourse_row_count = sum(
        row.raw_conic_recourse_row_count for row in dual_rows
    )
    raw_conic_symbolic_support_row_count = sum(
        row.raw_conic_symbolic_support_row_count for row in dual_rows
    )
    raw_recourse_unexported_count = sum(
        row.raw_recourse_unexported_count for row in dual_rows
    )
    max_raw_constraint_inventory_dual_objective_gap = max(
        (row.raw_constraint_inventory_dual_objective_gap for row in dual_rows),
        default=float("inf"),
    )
    (
        raw_multiplier_row_ledger_status,
        raw_multiplier_row_ledger_covered_count,
        raw_multiplier_row_ledger_uncovered_count,
    ) = _raw_multiplier_row_ledger_status(
        raw_pst_parametric_row_count=raw_pst_parametric_row_count,
        raw_pst_multiplier_row_count=raw_pst_multiplier_row_count,
        raw_affine_recourse_row_count=raw_affine_recourse_row_count,
        raw_affine_multiplier_row_count=raw_affine_multiplier_row_count,
        raw_conic_recourse_row_count=raw_conic_recourse_row_count,
        raw_conic_symbolic_support_row_count=raw_conic_symbolic_support_row_count,
        raw_recourse_unexported_count=raw_recourse_unexported_count,
        raw_symbolic_multiplier_uncovered_solver_row_count=(
            uncovered_solver_row_count
        ),
        raw_symbolic_projection_unaccounted_row_count=(
            raw_symbolic_projection_unaccounted_row_count
        ),
        max_raw_constraint_inventory_dual_objective_gap=(
            max_raw_constraint_inventory_dual_objective_gap
        ),
    )
    return RingCGLPCutData(
        coefficients=aggregated.coefficients,
        constant=aggregated.constant,
        leaf_count=scenario_cut.leaf_count,
        dual_backed_leaf_count=len(dual_rows),
        dual_row_count=len(dual_rows),
        bnu_tap_domain_status=bnu_tap_domain_status,
        bnu_tap_count=bnu_tap_count,
        bnu_covered_tap_count=bnu_covered_tap_count,
        bnu_missing_tap_count=max(0, bnu_tap_count - bnu_covered_tap_count),
        bnu_leaf_union_status=bnu_leaf_union_status,
        bnu_leaf_count=bnu_leaf_count,
        bnu_dual_backed_leaf_count=bnu_dual_backed_leaf_count,
        bnu_missing_dual_leaf_count=bnu_missing_dual_leaf_count,
        bnu_partition_status=bnu_partition_status,
        bnu_partition_leaf_count=bnu_partition_leaf_count,
        bnu_partition_volume_gap=bnu_partition_volume_gap,
        bnu_partition_max_depth=bnu_partition_max_depth,
        max_dual_row_gap=max((row.duality_gap for row in dual_rows), default=float("inf")),
        cglp_certificate_count=cglp_certificate_count,
        max_cglp_certificate_residual=max_cglp_certificate_residual,
        symbolic_row_count=len(dual_rows),
        symbolic_row_status=(
            "RAW_SYMBOLIC_MULTIPLIER_NODE_CUTS_ON_FIXED_TAP_REGIONS_NOT_FULL_KOCUK_LUO"
            if (parametric_all_tap_rows or use_accumulated_tap_rows) and dual_rows
            else (
                "SELECTED_TAP_RAW_SYMBOLIC_MULTIPLIER_NODE_ROWS_NOT_FULL_KOCUK_LUO"
                if use_selected_tap_raw_symbolic_node_rows and dual_rows
                else (
                    "PERSPECTIVE_LEAF_EPIGRAPH_PLUS_RAW_PST_SYMBOLIC_CANDIDATES_NOT_FULL_AC_SOC"
                    if dual_rows else "NO_SYMBOLIC_LEAF_ROWS_FALLBACK_ROOT_CUT"
                )
            )
        ),
        raw_pst_constraint_dual_row_count=sum(
            row.raw_pst_constraint_dual_row_count for row in dual_rows
        ),
        max_raw_pst_constraint_dual_abs=max(
            (row.max_raw_pst_constraint_dual_abs for row in dual_rows),
            default=0.0,
        ),
        raw_pst_loss_dual_row_count=sum(
            row.raw_pst_loss_dual_row_count for row in dual_rows
        ),
        max_raw_pst_loss_dual_abs=max(
            (row.max_raw_pst_loss_dual_abs for row in dual_rows),
            default=0.0,
        ),
        raw_pst_loss_parametric_row_count=sum(
            row.raw_pst_loss_parametric_row_count for row in dual_rows
        ),
        max_raw_pst_loss_parametric_row_residual=max(
            (row.max_raw_pst_loss_parametric_row_residual for row in dual_rows),
            default=float("inf"),
        ),
        raw_pst_parametric_row_count=raw_pst_parametric_row_count,
        max_raw_pst_parametric_row_residual=max(
            (row.max_raw_pst_parametric_row_residual for row in dual_rows),
            default=float("inf"),
        ),
        raw_pst_recourse_matrix_parametric_row_count=(
            raw_pst_recourse_matrix_parametric_row_count
        ),
        raw_pst_recourse_matrix_cglp_row_count=(
            raw_pst_recourse_matrix_cglp_row_count
        ),
        raw_pst_recourse_matrix_cglp_status=(
            raw_pst_recourse_matrix_cglp_status
        ),
        raw_pst_recourse_matrix_coefficient_l1=(
            raw_pst_recourse_matrix_coefficient_l1
        ),
        max_raw_pst_recourse_matrix_selected_residual=(
            max_raw_pst_recourse_matrix_selected_residual
        ),
        raw_pst_multiplier_row_count=raw_pst_multiplier_row_count,
        raw_pst_multiplier_active_row_count=sum(
            row.raw_pst_multiplier_active_row_count for row in dual_rows
        ),
        raw_pst_multiplier_coefficient_l1=sum(
            row.raw_pst_multiplier_coefficient_l1 for row in dual_rows
        ),
        raw_pst_symbolic_master_row_count=sum(
            row.raw_pst_symbolic_master_row_count for row in dual_rows
        ),
        raw_pst_symbolic_master_coefficient_l1=sum(
            row.raw_pst_symbolic_master_coefficient_l1 for row in dual_rows
        ),
        max_raw_pst_symbolic_master_row_residual=max(
            (
                row.max_raw_pst_symbolic_master_row_residual
                for row in dual_rows
            ),
            default=float("inf"),
        ),
        raw_affine_multiplier_row_count=sum(
            row.raw_affine_multiplier_row_count for row in dual_rows
        ),
        raw_affine_multiplier_active_row_count=sum(
            row.raw_affine_multiplier_active_row_count for row in dual_rows
        ),
        raw_affine_multiplier_coefficient_l1=sum(
            row.raw_affine_multiplier_coefficient_l1 for row in dual_rows
        ),
        raw_affine_multiplier_constant_l1=sum(
            row.raw_affine_multiplier_constant_l1 for row in dual_rows
        ),
        raw_affine_symbolic_constant_row_count=sum(
            row.raw_affine_symbolic_constant_row_count for row in dual_rows
        ),
        raw_affine_symbolic_constant_l1=sum(
            row.raw_affine_symbolic_constant_l1 for row in dual_rows
        ),
        max_raw_affine_symbolic_constant_residual=max(
            (
                row.max_raw_affine_symbolic_constant_residual
                for row in dual_rows
            ),
            default=float("inf"),
        ),
        raw_constraint_inventory_row_count=sum(
            row.raw_constraint_inventory_row_count for row in dual_rows
        ),
        raw_constraint_inventory_unexported_count=sum(
            row.raw_constraint_inventory_unexported_count for row in dual_rows
        ),
        max_raw_constraint_inventory_dual_objective_gap=(
            max_raw_constraint_inventory_dual_objective_gap
        ),
        raw_affine_recourse_row_count=raw_affine_recourse_row_count,
        raw_affine_recourse_unexported_conic_count=sum(
            row.raw_affine_recourse_unexported_conic_count for row in dual_rows
        ),
        max_raw_affine_recourse_residual=max(
            (row.max_raw_affine_recourse_residual for row in dual_rows),
            default=float("inf"),
        ),
        raw_conic_recourse_row_count=raw_conic_recourse_row_count,
        raw_recourse_unexported_count=raw_recourse_unexported_count,
        max_raw_conic_recourse_residual=max(
            (row.max_raw_conic_recourse_residual for row in dual_rows),
            default=float("inf"),
        ),
        raw_conic_symbolic_support_row_count=raw_conic_symbolic_support_row_count,
        raw_conic_symbolic_support_coefficient_l1=sum(
            row.raw_conic_symbolic_support_coefficient_l1 for row in dual_rows
        ),
        raw_conic_symbolic_support_constant_l1=sum(
            row.raw_conic_symbolic_support_constant_l1 for row in dual_rows
        ),
        max_raw_conic_symbolic_support_residual=max(
            (
                row.max_raw_conic_symbolic_support_residual
                for row in dual_rows
            ),
            default=float("inf"),
        ),
        raw_symbolic_multiplier_piece_row_count=sum(
            row.raw_symbolic_multiplier_piece_row_count for row in dual_rows
        ),
        raw_symbolic_multiplier_replaced_affine_row_count=sum(
            row.raw_symbolic_multiplier_replaced_affine_row_count
            for row in dual_rows
        ),
        raw_symbolic_projection_source_row_count=raw_symbolic_projection_source_row_count,
        raw_symbolic_projection_projected_row_count=raw_symbolic_projection_projected_row_count,
        raw_symbolic_projection_replaced_row_count=raw_symbolic_projection_replaced_row_count,
        raw_symbolic_projection_unaccounted_row_count=(
            raw_symbolic_projection_unaccounted_row_count
        ),
        raw_symbolic_projection_status=_raw_symbolic_projection_status(
            source_row_count=raw_symbolic_projection_source_row_count,
            unaccounted_row_count=raw_symbolic_projection_unaccounted_row_count,
            dual_row_count=len(dual_rows),
        ),
        raw_symbolic_multiplier_candidate_count=sum(
            row.raw_symbolic_multiplier_candidate_count for row in dual_rows
        ),
        max_raw_symbolic_multiplier_objective_gap=max(
            (row.max_raw_symbolic_multiplier_objective_gap for row in dual_rows),
            default=float("inf"),
        ),
        raw_symbolic_node_cut_count=sum(
            row.raw_symbolic_node_cut_count for row in dual_rows
        ),
        max_raw_symbolic_node_cut_value_gap=max(
            (row.max_raw_symbolic_node_cut_value_gap for row in dual_rows),
            default=float("inf"),
        ),
        raw_symbolic_node_full_coefficient_row_count=sum(
            row.raw_symbolic_node_full_coefficient_row_count for row in dual_rows
        ),
        raw_symbolic_node_selector_value_row_count=sum(
            row.raw_symbolic_node_selector_value_row_count for row in dual_rows
        ),
        raw_symbolic_node_nonselected_coefficient_l1=sum(
            row.raw_symbolic_node_nonselected_coefficient_l1 for row in dual_rows
        ),
        raw_symbolic_node_raw_constant_l1=sum(
            row.raw_symbolic_node_raw_constant_l1 for row in dual_rows
        ),
        raw_symbolic_multiplier_coverage_status=_raw_symbolic_multiplier_coverage_status(
            covered_solver_row_count=covered_solver_row_count,
            uncovered_solver_row_count=uncovered_solver_row_count,
            dual_row_count=len(dual_rows),
        ),
        raw_symbolic_multiplier_covered_solver_row_count=covered_solver_row_count,
        raw_symbolic_multiplier_uncovered_solver_row_count=uncovered_solver_row_count,
        raw_multiplier_row_ledger_status=raw_multiplier_row_ledger_status,
        raw_multiplier_row_ledger_covered_count=raw_multiplier_row_ledger_covered_count,
        raw_multiplier_row_ledger_uncovered_count=(
            raw_multiplier_row_ledger_uncovered_count
        ),
        node_ids=scenario_cut.node_ids,
        row_mode=(
            "finite_domain_full_raw_symbolic_multiplier_node_rows"
            if parametric_all_tap_rows
            else (
                (
                    "selected_tap_set_full_raw_symbolic_multiplier_node_rows_with_complement_floor"
                    if selected_tap_complement_floor_added
                    else "selected_tap_set_full_raw_symbolic_multiplier_node_rows"
                )
                if use_accumulated_tap_rows and dual_rows
                else (
                    "selected_tap_raw_symbolic_multiplier_node_rows_with_complement_floor"
                    if selected_tap_complement_floor_added
                    else "selected_tap_raw_symbolic_multiplier_node_rows"
                )
                if use_selected_tap_raw_symbolic_node_rows and dual_rows
                else "selected_tap_dual_objective_rows"
            )
        ),
        domain_bundle_target_taps=(
            tuple(int(tap) for tap in tap_values)
            if domain_bundle_cuts
            else ()
        ),
        domain_bundle_coefficients=tuple(
            cut.coefficients for cut in domain_bundle_cuts
        ),
        domain_bundle_constants=tuple(cut.constant for cut in domain_bundle_cuts),
        domain_bundle_cut_values=tuple(
            cut.value(
                tuple(
                    1.0 if idx == target_idx else 0.0
                    for idx in range(len(tap_values))
                )
            )
            for target_idx, cut in enumerate(domain_bundle_cuts)
        ),
        domain_bundle_oracle_lower_bounds=domain_bundle_oracle_lower_bounds,
        domain_bundle_cglp_certificate_counts=tuple(
            len(result.certificates) for result in domain_bundle_cglp_results
        ),
        domain_bundle_max_certificate_residuals=tuple(
            result.max_certificate_residual for result in domain_bundle_cglp_results
        ),
    )
