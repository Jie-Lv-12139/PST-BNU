from __future__ import annotations

from dataclasses import dataclass, replace
from math import inf
from typing import Sequence

from scipy.optimize import Bounds as ScipyBounds
from scipy.optimize import LinearConstraint, milp

from .ring_benders_cglp import RingCGLPCutData, solve_leaf_cglp_cut
from .luo_mehrotra_decomposition import (
    ScenarioCut,
    aggregate_scenario_cuts,
    solve_worst_case_distribution,
)
from .ring_ac_pst import RingACCase, solve_ring_fixed_tap
from .ring_parametric_perspective import build_ring_perspective_root_floor
from .ring_parametric_perspective import build_ring_perspective_obbt_pool
from .parametric_obbt import ParametricOBBTCut
from .ring_socp_node import ring_ac_lifted_objective
from .ring_spatial_bnb import RingFixedTapSpatialBNBResult, solve_ring_fixed_tap_spatial_bnb


@dataclass(frozen=True)
class RingBendersCut:
    selected_tap: int
    coefficients: tuple[float, ...]
    constant: float
    source: str
    row_mode: str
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
    validated_all_taps: bool
    scenario_count: int = 1
    scenario_probabilities: tuple[float, ...] = (1.0,)
    scenario_names: tuple[str, ...] = ("ring_pst",)
    scenario_cut_values: tuple[float, ...] = (0.0,)
    scenario_load_multipliers: tuple[float, ...] = (1.0,)
    scenario_aggregation_source: str = "single_scenario_cglp_aggregation"
    scenario_total_variation_radius: float = 0.0
    scenario_oracle_lower_bounds: tuple[float, ...] = (0.0,)
    scenario_cut_oracle_lower_slacks: tuple[float, ...] = (0.0,)
    scenario_cut_oracle_lower_status: str = "NOT_AUDITED"
    scenario_aggregated_cut_oracle_lower_slack: float = 0.0
    scenario_cglp_certificate_counts: tuple[int, ...] = ()
    scenario_cglp_certificate_residuals: tuple[float, ...] = ()
    scenario_raw_multiplier_row_ledger_statuses: tuple[str, ...] = ()
    scenario_raw_multiplier_row_ledger_covered_counts: tuple[int, ...] = ()
    scenario_raw_multiplier_row_ledger_uncovered_counts: tuple[int, ...] = ()
    domain_bundle_target_taps: tuple[int, ...] = ()
    domain_bundle_cut_values: tuple[float, ...] = ()
    domain_bundle_probability_rows: tuple[tuple[float, ...], ...] = ()
    domain_bundle_scenario_cut_values: tuple[tuple[float, ...], ...] = ()
    domain_bundle_scenario_oracle_lower_bounds: tuple[tuple[float, ...], ...] = ()
    domain_bundle_scenario_cut_oracle_lower_slacks: tuple[tuple[float, ...], ...] = ()
    domain_bundle_oracle_lower_values: tuple[float, ...] = ()
    domain_bundle_cut_oracle_lower_slacks: tuple[float, ...] = ()
    domain_bundle_cut_oracle_lower_status: str = "NOT_AUDITED"
    domain_bundle_scenario_cglp_certificate_counts: tuple[tuple[int, ...], ...] = ()
    domain_bundle_scenario_cglp_certificate_residuals: tuple[tuple[float, ...], ...] = ()
    domain_bundle_cglp_certificate_count: int = 0
    max_domain_bundle_cglp_certificate_residual: float = 0.0
    domain_bundle_cglp_certificate_status: str = "NOT_AUDITED"

    def value(self, y: Sequence[int | float]) -> float:
        if len(y) != len(self.coefficients):
            raise ValueError("cut y width mismatch")
        return float(self.constant + sum(a * float(v) for a, v in zip(self.coefficients, y)))


@dataclass(frozen=True)
class RingMasterSolution:
    status: str
    selected_tap: int
    eta_value: float
    lower_bound: float
    y: tuple[int, ...]
    master_cut_row_count: int
    master_active_cut_count: int
    max_master_cut_violation: float
    min_master_cut_slack: float


@dataclass(frozen=True)
class RingBendersIteration:
    iteration: int
    selected_tap: int
    master_lower_bound: float
    master_cut_row_count: int
    master_active_cut_count: int
    max_master_cut_violation: float
    min_master_cut_slack: float
    oracle_status: str
    oracle_lower_bound: float
    oracle_upper_bound: float
    incumbent_tap: int
    incumbent_upper_bound: float
    global_gap: float
    cut_source: str
    dual_backed_leaf_count: int
    dual_row_count: int
    max_dual_row_gap: float
    generated_cut_count: int = 1


@dataclass(frozen=True)
class RingFiniteDomainBNUAudit:
    status: str
    selected_tap: int
    row_mode: str
    tap_count: int
    covered_tap_count: int
    missing_tap_count: int
    leaf_count: int
    dual_backed_leaf_count: int
    missing_dual_leaf_count: int
    partition_status: str
    partition_leaf_count: int
    partition_volume_gap: float
    partition_max_depth: int
    dual_row_count: int
    cglp_certificate_count: int
    max_cglp_certificate_residual: float


@dataclass(frozen=True)
class RingBendersPSTResult:
    status: str
    architecture_status: str
    bnu_connection_status: str
    oracle_call_policy: str
    bnu_cuts_drive_master: bool
    cglp_cuts_drive_master: bool
    master_solver_backed_cut_status: str
    fixed_leaf_symbolic_multiplier_closure_status: str
    raw_multiplier_row_ledger_closure_status: str
    pst_recourse_matrix_parametric_status: str
    strict_luo_decomposition_status: str
    integrated_benders_kocuk_luo_status: str
    active_ring_kocuk_luo_solver_backed_closure_status: str
    second_stage_branching_certificate_status: str
    second_stage_branching_certificate_solved_nodes: int
    second_stage_branching_certificate_leaf_count: int
    second_stage_branching_certificate_gap: float
    validated_fallback_cut_count: int
    best_tap: int | None
    reported_solution_tap: int | None
    objective_value: float
    lower_bound: float
    upper_bound: float
    gap: float
    benders_gap_closed: bool
    theory_closure_status: str
    final_master_selected_tap: int
    final_master_eta_value: float
    final_master_y: tuple[int, ...]
    final_master_cut_row_count: int
    final_master_active_cut_count: int
    final_master_max_cut_violation: float
    final_master_min_cut_slack: float
    first_selected_tap: int | None
    evaluated_taps: tuple[int, ...]
    pst_on_ring: bool
    has_ring_network: bool
    zero_tap_feasible: bool
    zero_tap_objective: float
    aggregation_status: str
    dual_row_status: str
    second_stage_oracle_min_solved_nodes: int
    second_stage_scenario_kocuk_status: str
    parametric_perspective_floor_status: str
    parametric_perspective_core_weight: float
    parametric_perspective_floor_value: float
    parametric_perspective_floor_cut_count: int
    parametric_perspective_floor_dual_gap: float
    parametric_perspective_floor_solver_warning_count: int
    parametric_perspective_obbt_status: str
    parametric_perspective_obbt_cut_count: int
    parametric_perspective_obbt_dual_gap: float
    parametric_perspective_obbt_solver_warning_count: int
    iterations: tuple[RingBendersIteration, ...]
    cuts: tuple[RingBendersCut, ...]
    oracles: tuple[RingFixedTapSpatialBNBResult, ...]
    scenario_oracles: tuple[tuple[RingFixedTapSpatialBNBResult, ...], ...] = ()
    finite_domain_bnu_audit: RingFiniteDomainBNUAudit | None = None


@dataclass(frozen=True)
class _ScenarioAggregationResult:
    coefficients: tuple[float, ...]
    constant: float
    source: str
    probabilities: tuple[float, ...]
    names: tuple[str, ...]
    aggregation_source: str
    cut_values: tuple[float, ...]
    load_multipliers: tuple[float, ...]
    total_variation_radius: float


def _one_hot(tap_values: Sequence[int], selected_tap: int) -> tuple[int, ...]:
    if selected_tap not in tap_values:
        raise ValueError("selected tap is outside the tap domain")
    return tuple(1 if tap == selected_tap else 0 for tap in tap_values)


def build_one_hot_optimality_cut(
    *,
    tap_values: Sequence[int],
    selected_tap: int,
    recourse_lower_bound: float,
    global_floor: float,
    validated_all_taps: bool = True,
) -> RingBendersCut:
    if recourse_lower_bound + 1e-12 < global_floor:
        raise ValueError("recourse lower bound cannot be below the global floor")
    coefficients = tuple(
        recourse_lower_bound - global_floor if tap == selected_tap else 0.0
        for tap in tap_values
    )
    return RingBendersCut(
        selected_tap=selected_tap,
        coefficients=coefficients,
        constant=float(global_floor),
        source="integer_l_shaped_one_hot_optimality_cut",
        row_mode="selected_tap_integer_l_shaped",
        dual_backed_leaf_count=0,
        dual_row_count=0,
        bnu_tap_domain_status="NO_BNU_TAP_DOMAIN_INTEGER_L_SHAPED_CUT",
        bnu_tap_count=len(tap_values),
        bnu_covered_tap_count=0,
        bnu_missing_tap_count=len(tap_values),
        bnu_leaf_union_status="NO_BNU_LEAF_UNION_INTEGER_L_SHAPED_CUT",
        bnu_leaf_count=0,
        bnu_dual_backed_leaf_count=0,
        bnu_missing_dual_leaf_count=0,
        bnu_partition_status="NO_BNU_PARTITION_INTEGER_L_SHAPED_CUT",
        bnu_partition_leaf_count=0,
        bnu_partition_volume_gap=float("inf"),
        bnu_partition_max_depth=0,
        max_dual_row_gap=float("inf"),
        cglp_certificate_count=0,
        max_cglp_certificate_residual=float("inf"),
        symbolic_row_count=0,
        symbolic_row_status="INTEGER_L_SHAPED_NO_SYMBOLIC_LEAF_ROWS",
        raw_pst_constraint_dual_row_count=0,
        max_raw_pst_constraint_dual_abs=0.0,
        raw_pst_loss_dual_row_count=0,
        max_raw_pst_loss_dual_abs=0.0,
        raw_pst_loss_parametric_row_count=0,
        max_raw_pst_loss_parametric_row_residual=float("inf"),
        raw_pst_parametric_row_count=0,
        max_raw_pst_parametric_row_residual=float("inf"),
        raw_pst_recourse_matrix_parametric_row_count=0,
        raw_pst_recourse_matrix_cglp_row_count=0,
        raw_pst_recourse_matrix_cglp_status="NO_PST_RECOURSE_MATRIX_ROWS",
        raw_pst_recourse_matrix_coefficient_l1=0.0,
        max_raw_pst_recourse_matrix_selected_residual=float("inf"),
        raw_pst_multiplier_row_count=0,
        raw_pst_multiplier_active_row_count=0,
        raw_pst_multiplier_coefficient_l1=0.0,
        raw_pst_symbolic_master_row_count=0,
        raw_pst_symbolic_master_coefficient_l1=0.0,
        max_raw_pst_symbolic_master_row_residual=float("inf"),
        raw_affine_multiplier_row_count=0,
        raw_affine_multiplier_active_row_count=0,
        raw_affine_multiplier_coefficient_l1=0.0,
        raw_affine_multiplier_constant_l1=0.0,
        raw_affine_symbolic_constant_row_count=0,
        raw_affine_symbolic_constant_l1=0.0,
        max_raw_affine_symbolic_constant_residual=float("inf"),
        raw_constraint_inventory_row_count=0,
        raw_constraint_inventory_unexported_count=0,
        max_raw_constraint_inventory_dual_objective_gap=float("inf"),
        raw_affine_recourse_row_count=0,
        raw_affine_recourse_unexported_conic_count=0,
        max_raw_affine_recourse_residual=float("inf"),
        raw_conic_recourse_row_count=0,
        raw_recourse_unexported_count=0,
        max_raw_conic_recourse_residual=float("inf"),
        raw_conic_symbolic_support_row_count=0,
        raw_conic_symbolic_support_coefficient_l1=0.0,
        raw_conic_symbolic_support_constant_l1=0.0,
        max_raw_conic_symbolic_support_residual=float("inf"),
        raw_symbolic_multiplier_piece_row_count=0,
        raw_symbolic_multiplier_replaced_affine_row_count=0,
        raw_symbolic_projection_source_row_count=0,
        raw_symbolic_projection_projected_row_count=0,
        raw_symbolic_projection_replaced_row_count=0,
        raw_symbolic_projection_unaccounted_row_count=0,
        raw_symbolic_projection_status="NO_RAW_SYMBOLIC_ROWS_FOR_INTEGER_L_SHAPED_CUT",
        raw_symbolic_multiplier_candidate_count=0,
        max_raw_symbolic_multiplier_objective_gap=float("inf"),
        raw_symbolic_node_cut_count=0,
        max_raw_symbolic_node_cut_value_gap=float("inf"),
        raw_symbolic_node_full_coefficient_row_count=0,
        raw_symbolic_node_selector_value_row_count=0,
        raw_symbolic_node_nonselected_coefficient_l1=0.0,
        raw_symbolic_node_raw_constant_l1=0.0,
        raw_symbolic_multiplier_coverage_status="NO_SOLVER_DUAL_ROWS_FOR_SYMBOLIC_MULTIPLIER_COVERAGE",
        raw_symbolic_multiplier_covered_solver_row_count=0,
        raw_symbolic_multiplier_uncovered_solver_row_count=0,
        raw_multiplier_row_ledger_status="NO_RAW_MULTIPLIER_LEDGER_FOR_INTEGER_CUT",
        raw_multiplier_row_ledger_covered_count=0,
        raw_multiplier_row_ledger_uncovered_count=0,
        validated_all_taps=validated_all_taps,
    )


def _scale_ring_case_loads(case: RingACCase, multiplier: float) -> RingACCase:
    return replace(
        case,
        pq_loads=tuple((p * multiplier, q * multiplier) for p, q in case.pq_loads),
    )


def _normalise_scenario_load_multipliers(
    scenario_count: int,
    scenario_load_multipliers: Sequence[float] | None,
) -> tuple[float, ...]:
    if scenario_count <= 0:
        raise ValueError("scenario_count must be positive")
    if scenario_load_multipliers is None:
        return tuple(1.0 for _ in range(scenario_count))
    multipliers = tuple(float(value) for value in scenario_load_multipliers)
    if len(multipliers) != scenario_count:
        raise ValueError("scenario_load_multipliers width must match scenario_count")
    if any(value <= 0.0 for value in multipliers):
        raise ValueError("scenario load multipliers must be positive")
    return multipliers


def _total_variation_extreme_probability_rows(
    scenario_count: int,
    total_variation_radius: float,
) -> tuple[tuple[float, ...], ...]:
    if scenario_count <= 1 or total_variation_radius <= 1e-12:
        return ()
    nominal = tuple(1.0 / scenario_count for _ in range(scenario_count))
    max_shift = 0.5 * float(total_variation_radius)
    rows: set[tuple[float, ...]] = set()
    for source_idx in range(scenario_count):
        for target_idx in range(scenario_count):
            if source_idx == target_idx:
                continue
            shift = min(max_shift, nominal[source_idx], 1.0 - nominal[target_idx])
            if shift <= 1e-12:
                continue
            probability = list(nominal)
            probability[source_idx] -= shift
            probability[target_idx] += shift
            rows.add(tuple(round(max(0.0, value), 12) for value in probability))
    return tuple(sorted(rows))


def _probability_rows_equal(
    left: Sequence[float],
    right: Sequence[float],
    *,
    tolerance: float = 1e-10,
) -> bool:
    return len(left) == len(right) and all(
        abs(float(left_value) - float(right_value)) <= tolerance
        for left_value, right_value in zip(left, right)
    )


def _cut_validation_case_objective(
    *,
    base_case: RingACCase,
    cut: RingBendersCut,
    tap: int,
) -> float:
    multipliers = cut.scenario_load_multipliers
    scenario_values = []
    for multiplier in multipliers:
        scenario_case = _scale_ring_case_loads(base_case, multiplier)
        scenario_values.append(
            ring_ac_lifted_objective(
                scenario_case,
                solve_ring_fixed_tap(scenario_case, tap),
            )
        )
    probabilities = solve_worst_case_distribution(
        scenario_values,
        nominal=tuple(1.0 / len(scenario_values) for _ in scenario_values),
        total_variation_radius=cut.scenario_total_variation_radius,
    )
    return float(
        sum(
            probability * value
            for probability, value in zip(probabilities, scenario_values)
        )
    )


def _validate_cut(case: RingACCase, cut: RingBendersCut, tolerance: float) -> bool:
    for tap in case.tap_values:
        y = _one_hot(case.tap_values, tap)
        ac_value = _cut_validation_case_objective(
            base_case=case,
            cut=cut,
            tap=tap,
        )
        if cut.value(y) > ac_value + tolerance:
            return False
    return True


def _complement_floor_certificate_valid(cut: RingBendersCut) -> bool:
    if not cut.row_mode.endswith("_with_complement_floor"):
        return True
    expected_certificate_count = cut.dual_row_count + 1
    return (
        cut.bnu_missing_tap_count > 0
        and "WITH_COMPLEMENT_FLOOR" in cut.bnu_tap_domain_status
        and cut.cglp_certificate_count == expected_certificate_count
        and all(
            count == expected_certificate_count
            for count in cut.scenario_cglp_certificate_counts
        )
    )


def _solver_backed_symbolic_cut_certificate_valid(
    cut: RingBendersCut,
    tolerance: float,
) -> bool:
    certificate_tolerance = min(float(tolerance), 1e-7)
    scenario_certificate_counts = cut.scenario_cglp_certificate_counts
    scenario_certificate_residuals = cut.scenario_cglp_certificate_residuals
    scenario_raw_ledger_statuses = cut.scenario_raw_multiplier_row_ledger_statuses
    scenario_raw_ledger_covered_counts = (
        cut.scenario_raw_multiplier_row_ledger_covered_counts
    )
    scenario_raw_ledger_uncovered_counts = (
        cut.scenario_raw_multiplier_row_ledger_uncovered_counts
    )
    return (
        cut.dual_row_count > 0
        and cut.symbolic_row_count == cut.dual_row_count
        and cut.raw_symbolic_node_cut_count == cut.dual_row_count
        and cut.cglp_certificate_count >= cut.dual_row_count
        and _complement_floor_certificate_valid(cut)
        and len(scenario_certificate_counts) == cut.scenario_count
        and len(scenario_certificate_residuals) == cut.scenario_count
        and len(scenario_raw_ledger_statuses) == cut.scenario_count
        and len(scenario_raw_ledger_covered_counts) == cut.scenario_count
        and len(scenario_raw_ledger_uncovered_counts) == cut.scenario_count
        and all(count > 0 for count in scenario_certificate_counts)
        and all(
            residual <= certificate_tolerance
            for residual in scenario_certificate_residuals
        )
        and all(status == "PASS" for status in scenario_raw_ledger_statuses)
        and all(count > 0 for count in scenario_raw_ledger_covered_counts)
        and all(count == 0 for count in scenario_raw_ledger_uncovered_counts)
        and cut.scenario_cut_oracle_lower_status == "PASS"
        and cut.scenario_aggregated_cut_oracle_lower_slack >= -certificate_tolerance
        and cut.max_dual_row_gap <= certificate_tolerance
        and cut.max_cglp_certificate_residual <= certificate_tolerance
        and cut.max_raw_symbolic_node_cut_value_gap <= certificate_tolerance
        and cut.bnu_missing_dual_leaf_count == 0
        and cut.bnu_partition_status == "PASS"
        and (
            cut.raw_symbolic_projection_status
            == "ALL_RAW_SYMBOLIC_ROWS_PROJECTED_OR_REPLACED_NOT_FULL_PARAMETRIC"
        )
        and (
            cut.raw_symbolic_multiplier_coverage_status
            == "FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC"
        )
        and cut.raw_symbolic_multiplier_uncovered_solver_row_count == 0
        and cut.raw_multiplier_row_ledger_status == "PASS"
        and cut.raw_multiplier_row_ledger_covered_count
        == (
            cut.raw_pst_parametric_row_count
            + cut.raw_affine_recourse_row_count
            + cut.raw_conic_recourse_row_count
        )
        and cut.raw_multiplier_row_ledger_uncovered_count == 0
    )


def _master_solver_backed_cut_status(
    cuts: Sequence[RingBendersCut],
    *,
    tolerance: float,
) -> str:
    if not cuts:
        return "NO_MASTER_CUTS"
    if any(
        not _solver_backed_symbolic_cut_certificate_valid(cut, tolerance)
        for cut in cuts
    ):
        return "MASTER_CUT_CERTIFICATE_FAIL"
    return "PASS"


def _raw_multiplier_row_ledger_closure_status(
    cuts: Sequence[RingBendersCut],
    *,
    tolerance: float,
) -> str:
    certificate_tolerance = min(float(tolerance), 1e-7)
    if not cuts:
        return "NO_MASTER_CUTS"
    for cut in cuts:
        if cut.raw_multiplier_row_ledger_status != "PASS":
            return "RAW_MULTIPLIER_ROW_LEDGER_FAIL"
        if cut.raw_multiplier_row_ledger_covered_count <= 0:
            return "NO_RAW_MULTIPLIER_LEDGER_ROWS"
        if cut.raw_multiplier_row_ledger_uncovered_count != 0:
            return "RAW_MULTIPLIER_ROW_LEDGER_INCOMPLETE"
        if len(cut.scenario_raw_multiplier_row_ledger_statuses) != cut.scenario_count:
            return "SCENARIO_RAW_MULTIPLIER_ROW_LEDGER_WIDTH_MISMATCH"
        if (
            len(cut.scenario_raw_multiplier_row_ledger_covered_counts)
            != cut.scenario_count
        ):
            return "SCENARIO_RAW_MULTIPLIER_ROW_LEDGER_WIDTH_MISMATCH"
        if (
            len(cut.scenario_raw_multiplier_row_ledger_uncovered_counts)
            != cut.scenario_count
        ):
            return "SCENARIO_RAW_MULTIPLIER_ROW_LEDGER_WIDTH_MISMATCH"
        if any(
            status != "PASS"
            for status in cut.scenario_raw_multiplier_row_ledger_statuses
        ):
            return "SCENARIO_RAW_MULTIPLIER_ROW_LEDGER_FAIL"
        if any(
            count <= 0
            for count in cut.scenario_raw_multiplier_row_ledger_covered_counts
        ):
            return "SCENARIO_NO_RAW_MULTIPLIER_LEDGER_ROWS"
        if any(
            count != 0
            for count in cut.scenario_raw_multiplier_row_ledger_uncovered_counts
        ):
            return "SCENARIO_RAW_MULTIPLIER_ROW_LEDGER_INCOMPLETE"
        expected_count = (
            cut.raw_pst_parametric_row_count
            + cut.raw_affine_recourse_row_count
            + cut.raw_conic_recourse_row_count
        )
        if cut.raw_multiplier_row_ledger_covered_count != expected_count:
            return "RAW_MULTIPLIER_ROW_LEDGER_COUNT_MISMATCH"
        if cut.max_raw_constraint_inventory_dual_objective_gap > certificate_tolerance:
            return "RAW_MULTIPLIER_ROW_LEDGER_DUAL_OBJECTIVE_FAIL"
    return "PASS"


def _fixed_leaf_symbolic_multiplier_closure_status(
    cuts: Sequence[RingBendersCut],
    *,
    tolerance: float,
) -> str:
    certificate_tolerance = min(float(tolerance), 1e-7)
    if not cuts:
        return "NO_MASTER_CUTS"
    for cut in cuts:
        if not _solver_backed_symbolic_cut_certificate_valid(cut, tolerance):
            return "MASTER_CUT_CERTIFICATE_FAIL"
        if cut.raw_multiplier_row_ledger_status != "PASS":
            return "RAW_MULTIPLIER_ROW_LEDGER_FAIL"
        if cut.raw_multiplier_row_ledger_uncovered_count != 0:
            return "RAW_MULTIPLIER_ROW_LEDGER_INCOMPLETE"
        if cut.raw_affine_recourse_row_count <= 0:
            return "NO_RAW_AFFINE_RECOURSE_ROWS"
        if cut.raw_conic_recourse_row_count <= 0:
            return "NO_RAW_CONIC_RECOURSE_ROWS"
        if cut.raw_recourse_unexported_count != 0:
            return "RAW_RECOURSE_ROWS_UNEXPORTED"
        if (
            cut.raw_symbolic_multiplier_covered_solver_row_count
            != cut.raw_affine_recourse_row_count + cut.raw_conic_recourse_row_count
        ):
            return "RAW_SOLVER_ROW_COVERAGE_MISMATCH"
        if cut.raw_symbolic_projection_source_row_count <= 0:
            return "NO_RAW_SYMBOLIC_SOURCE_ROWS"
        expected_source_rows = (
            cut.raw_pst_symbolic_master_row_count
            + cut.raw_affine_symbolic_constant_row_count
            + cut.raw_conic_symbolic_support_row_count
        )
        if cut.raw_symbolic_projection_source_row_count != expected_source_rows:
            return "RAW_SYMBOLIC_SOURCE_ROW_MISMATCH"
        if (
            cut.raw_symbolic_projection_source_row_count
            != cut.raw_symbolic_projection_projected_row_count
            + cut.raw_symbolic_projection_replaced_row_count
        ):
            return "RAW_SYMBOLIC_PROJECTION_ROW_MISMATCH"
        if (
            cut.raw_symbolic_projection_projected_row_count
            != cut.raw_symbolic_multiplier_piece_row_count
        ):
            return "RAW_SYMBOLIC_PROJECTED_PIECE_ROW_MISMATCH"
        if (
            cut.raw_symbolic_projection_replaced_row_count
            != cut.raw_symbolic_multiplier_replaced_affine_row_count
        ):
            return "RAW_SYMBOLIC_REPLACED_ROW_MISMATCH"
        if cut.raw_symbolic_projection_unaccounted_row_count != 0:
            return "RAW_SYMBOLIC_PROJECTION_UNACCOUNTED"
        if cut.raw_symbolic_multiplier_candidate_count != cut.dual_row_count:
            return "RAW_SYMBOLIC_CANDIDATE_COUNT_MISMATCH"
        if cut.raw_symbolic_node_cut_count != cut.dual_row_count:
            return "RAW_SYMBOLIC_NODE_CUT_COUNT_MISMATCH"
        residuals = (
            cut.max_raw_pst_loss_parametric_row_residual,
            cut.max_raw_pst_parametric_row_residual,
            cut.max_raw_pst_symbolic_master_row_residual,
            cut.max_raw_affine_symbolic_constant_residual,
            cut.max_raw_conic_symbolic_support_residual,
            cut.max_raw_symbolic_multiplier_objective_gap,
            cut.max_raw_symbolic_node_cut_value_gap,
            cut.max_raw_affine_recourse_residual,
            cut.max_raw_conic_recourse_residual,
            cut.max_raw_constraint_inventory_dual_objective_gap,
        )
        if any(residual > certificate_tolerance for residual in residuals):
            return "RAW_SYMBOLIC_RESIDUAL_FAIL"
    return "PASS"


def _second_stage_branching_certificate_status(
    certificate: RingFixedTapSpatialBNBResult | None,
    *,
    min_solved_nodes: int,
    use_kocuk_callback_policy: bool,
) -> str:
    if certificate is None:
        return "NOT_REQUESTED"
    if certificate.status != "PASS":
        return "CERTIFICATE_ORACLE_NOT_PASS"
    if certificate.coverage.status != "PASS":
        return "CERTIFICATE_COVERAGE_FAIL"
    if certificate.solved_node_count < min_solved_nodes:
        return "CERTIFICATE_NOT_MULTI_NODE"
    if certificate.leaf_count <= 1:
        return "CERTIFICATE_NOT_BRANCHING"
    if (
        use_kocuk_callback_policy
        and certificate.kocuk_callback_policy_status
        != "KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY"
    ):
        return "CERTIFICATE_KOCUK_POLICY_FAIL"
    if certificate.unsupported_kocuk_cycle_family_count != 0:
        return "CERTIFICATE_UNSUPPORTED_KOCUK_FAMILIES"
    return "PASS"


def _contains_post_hoc_fallback_cut(cuts: Sequence[RingBendersCut]) -> bool:
    return any(
        "fallback" in cut.row_mode.lower() or "fallback" in cut.source.lower()
        for cut in cuts
    )


def _cut_preserves_incumbent_upper(
    *,
    cut: RingBendersCut,
    tap_values: Sequence[int],
    incumbent_tap: int | None,
    incumbent_upper: float,
    tolerance: float,
) -> bool:
    if incumbent_tap is None or incumbent_upper == inf:
        return True
    incumbent_y = _one_hot(tap_values, incumbent_tap)
    return cut.value(incumbent_y) <= incumbent_upper + min(float(tolerance), 1e-7)


def _incumbent_capped_one_hot_cut(
    *,
    cut: RingBendersCut,
    tap_values: Sequence[int],
    incumbent_tap: int,
    incumbent_upper: float,
    global_floor: float,
) -> RingBendersCut:
    values = tuple(
        cut.value(_one_hot(tap_values, tap))
        if tap == cut.selected_tap
        else (
            min(cut.value(_one_hot(tap_values, tap)), incumbent_upper)
            if tap == incumbent_tap
            else float(global_floor)
        )
        for tap in tap_values
    )
    coefficients = tuple(
        max(float(global_floor), value) - float(global_floor)
        for value in values
    )
    return replace(
        cut,
        coefficients=coefficients,
        constant=float(global_floor),
        row_mode=f"{cut.row_mode}_incumbent_capped",
        bnu_tap_domain_status=(
            f"{cut.bnu_tap_domain_status}_INCUMBENT_CAPPED"
        ),
    )


def _incumbent_preserving_master_cut(
    *,
    cut: RingBendersCut,
    tap_values: Sequence[int],
    incumbent_tap: int | None,
    incumbent_upper: float,
    global_floor: float,
    tolerance: float,
) -> RingBendersCut | None:
    if _cut_preserves_incumbent_upper(
        cut=cut,
        tap_values=tap_values,
        incumbent_tap=incumbent_tap,
        incumbent_upper=incumbent_upper,
        tolerance=tolerance,
    ):
        return cut
    if (
        incumbent_tap is not None
        and cut.row_mode == "selected_tap_raw_symbolic_multiplier_node_rows"
    ):
        capped_cut = _incumbent_capped_one_hot_cut(
            cut=cut,
            tap_values=tap_values,
            incumbent_tap=incumbent_tap,
            incumbent_upper=incumbent_upper,
            global_floor=global_floor,
        )
        if _cut_preserves_incumbent_upper(
            cut=capped_cut,
            tap_values=tap_values,
            incumbent_tap=incumbent_tap,
            incumbent_upper=incumbent_upper,
            tolerance=tolerance,
        ):
            return capped_cut
    return None


def _strict_luo_decomposition_status(
    *,
    benders_gap_closed: bool,
    oracle_call_policy: str,
    bnu_cuts_drive_master: bool,
    cglp_cuts_drive_master: bool,
    master_solver_backed_cut_status: str,
    fixed_leaf_symbolic_multiplier_closure_status: str,
    second_stage_scenario_kocuk_status: str,
    validated_fallback_cut_count: int,
    final_master: RingMasterSolution,
    cuts: Sequence[RingBendersCut],
    tolerance: float,
) -> str:
    certificate_tolerance = min(float(tolerance), 1e-7)
    if not benders_gap_closed:
        return "BENDERS_GAP_OPEN"
    if oracle_call_policy != "MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION":
        return "ORACLE_CALL_POLICY_FAIL"
    if not bnu_cuts_drive_master or not cglp_cuts_drive_master:
        return "MASTER_CUT_ENFORCEMENT_FAIL"
    if master_solver_backed_cut_status != "PASS":
        return "MASTER_CUT_CERTIFICATE_FAIL"
    if fixed_leaf_symbolic_multiplier_closure_status != "PASS":
        return "FIXED_LEAF_SYMBOLIC_MULTIPLIER_CLOSURE_FAIL"
    if second_stage_scenario_kocuk_status != "PASS":
        return "SECOND_STAGE_SCENARIO_ORACLE_FAIL"
    if validated_fallback_cut_count != 0:
        return "POST_HOC_FALLBACK_CUT_USED"
    if _contains_post_hoc_fallback_cut(cuts):
        return "POST_HOC_FALLBACK_CUT_USED"
    if final_master.status != "optimal":
        return "FINAL_MASTER_NOT_OPTIMAL"
    if final_master.master_cut_row_count != len(cuts):
        return "FINAL_MASTER_CUT_ROW_MISMATCH"
    if final_master.max_master_cut_violation > certificate_tolerance:
        return "FINAL_MASTER_CUT_VIOLATION"
    if sum(final_master.y) != 1:
        return "FINAL_MASTER_NOT_ONE_HOT"
    if any(cut.scenario_cut_oracle_lower_status != "PASS" for cut in cuts):
        return "SCENARIO_CUT_ORACLE_LOWER_FAIL"
    if any(
        cut.scenario_aggregation_source
        not in {
            "single_scenario_cglp_aggregation",
            "worst_case_probability_aggregation",
            "finite_domain_worst_case_selector_aggregation",
        }
        for cut in cuts
    ):
        return "SCENARIO_AGGREGATION_FAIL"
    return "PASS"


def _integrated_benders_kocuk_luo_status(
    *,
    strict_luo_decomposition_status: str,
    oracle_call_policy: str,
    bnu_cuts_drive_master: bool,
    cglp_cuts_drive_master: bool,
    master_solver_backed_cut_status: str,
    fixed_leaf_symbolic_multiplier_closure_status: str,
    pst_recourse_matrix_parametric_status: str,
    second_stage_branching_certificate_status: str,
    second_stage_scenario_kocuk_status: str,
    validated_fallback_cut_count: int,
    final_master: RingMasterSolution,
    incumbent_tap: int | None,
    evaluated_taps: Sequence[int],
    tap_values: Sequence[int],
    pst_on_ring: bool,
    has_ring_network: bool,
    cuts: Sequence[RingBendersCut],
    tolerance: float,
) -> str:
    certificate_tolerance = min(float(tolerance), 1e-7)
    allowed_row_modes = {
        "selected_tap_raw_symbolic_multiplier_node_rows",
        "selected_tap_raw_symbolic_multiplier_node_rows_incumbent_capped",
        "selected_tap_raw_symbolic_multiplier_node_rows_with_complement_floor",
        "selected_tap_set_full_raw_symbolic_multiplier_node_rows",
        "selected_tap_set_full_raw_symbolic_multiplier_node_rows_with_complement_floor",
    }
    allowed_aggregation_sources = {
        "single_scenario_cglp_aggregation",
        "worst_case_probability_aggregation",
    }
    if strict_luo_decomposition_status != "PASS":
        return "STRICT_LUO_GATE_FAIL"
    if oracle_call_policy != "MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION":
        return "ORACLE_CALL_POLICY_FAIL"
    if not bnu_cuts_drive_master or not cglp_cuts_drive_master:
        return "MASTER_CUT_ENFORCEMENT_FAIL"
    if master_solver_backed_cut_status != "PASS":
        return "MASTER_CUT_CERTIFICATE_FAIL"
    if fixed_leaf_symbolic_multiplier_closure_status != "PASS":
        return "FIXED_LEAF_SYMBOLIC_MULTIPLIER_CLOSURE_FAIL"
    if pst_recourse_matrix_parametric_status != "PASS":
        return "PST_RECOURSE_MATRIX_PARAMETRIC_FAIL"
    if second_stage_branching_certificate_status not in {"PASS", "NOT_REQUESTED"}:
        return "SECOND_STAGE_BRANCHING_CERTIFICATE_FAIL"
    if second_stage_scenario_kocuk_status != "PASS":
        return "SECOND_STAGE_KOCUK_ORACLE_FAIL"
    if validated_fallback_cut_count != 0:
        return "POST_HOC_FALLBACK_CUT_USED"
    if _contains_post_hoc_fallback_cut(cuts):
        return "POST_HOC_FALLBACK_CUT_USED"
    if final_master.status != "optimal":
        return "FINAL_MASTER_NOT_OPTIMAL"
    if final_master.master_cut_row_count != len(cuts):
        return "FINAL_MASTER_CUT_ROW_MISMATCH"
    if final_master.max_master_cut_violation > certificate_tolerance:
        return "FINAL_MASTER_CUT_VIOLATION"
    if sum(final_master.y) != 1:
        return "FINAL_MASTER_NOT_ONE_HOT"
    if incumbent_tap is None or incumbent_tap == 0:
        return "NONZERO_PST_SOLUTION_FAIL"
    if not pst_on_ring or not has_ring_network:
        return "PST_RING_TOPOLOGY_FAIL"
    if len(set(evaluated_taps)) >= len(tuple(tap_values)):
        return "MASTER_VISITED_ALL_TAPS"
    if any(cut.domain_bundle_target_taps for cut in cuts):
        return "FINITE_DOMAIN_SELECTOR_BUNDLE_USED"
    if any(cut.row_mode not in allowed_row_modes for cut in cuts):
        return "NON_MASTER_SELECTED_BNU_ROW_MODE"
    if any(
        cut.scenario_aggregation_source not in allowed_aggregation_sources
        for cut in cuts
    ):
        return "SCENARIO_AGGREGATION_FAIL"
    return "PASS"


def _kocuk_solver_backed_oracle_trace_status(
    oracles: Sequence[RingFixedTapSpatialBNBResult],
    *,
    min_solved_nodes: int = 1,
) -> str:
    if not oracles:
        return "NO_SECOND_STAGE_ORACLES"
    for oracle in oracles:
        if oracle.status != "PASS":
            return "ORACLE_NOT_PASS"
        if oracle.coverage.status != "PASS":
            return "ORACLE_COVERAGE_FAIL"
        if (
            oracle.kocuk_callback_policy_status
            != "KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY"
        ):
            return "ORACLE_KOCUK_POLICY_FAIL"
        if oracle.unsupported_kocuk_cycle_family_count != 0:
            return "ORACLE_UNSUPPORTED_KOCUK_FAMILIES"
        if (
            oracle.kocuk_cycle_family_scheduler_status
            not in {
                "KOCUK_DETECTED_ALL_SIMPLE_CYCLE_FAMILY_SCHEDULER",
                "KOCUK_CONFIGURED_CYCLE_BASIS_FAMILY_SCHEDULER",
            }
        ):
            return "ORACLE_KOCUK_FAMILY_SCHEDULER_FAIL"
        if oracle.cut_loop_status != "DYNAMIC_AT_ENVELOPE_CUT_LOOP":
            return "ORACLE_AT_CUT_LOOP_FAIL"
        if oracle.cycle_mccormick_cut_loop_status not in {
            "KOCUK_SEP_M_CYCLE_CUT_LOOP",
            "KOCUK_SEP_M_D_CYCLE_DISCRETIZED_CUT_LOOP",
        }:
            return "ORACLE_MCCORMICK_CYCLE_CUT_LOOP_FAIL"
        if oracle.cycle_sdp_cut_loop_status != "KOCUK_SEP_S_CYCLE_SDP_CUT_LOOP":
            return "ORACLE_SDP_CYCLE_CUT_LOOP_FAIL"
        if oracle.cycle_ms_cut_loop_status not in {
            "KOCUK_SEP_MS_CYCLE_MCCORMICK_SDP_CUT_LOOP",
            "KOCUK_SEP_M_D_S_CYCLE_DISCRETIZED_MCCORMICK_SDP_CUT_LOOP",
        }:
            return "ORACLE_COMBINED_CYCLE_CUT_LOOP_FAIL"
        if oracle.solved_node_count <= 0 or oracle.leaf_count <= 0:
            return "ORACLE_EMPTY_BRANCH_TREE"
        if oracle.solved_node_count < min_solved_nodes:
            return "ORACLE_NOT_MULTI_NODE"
        if min_solved_nodes > 1 and oracle.leaf_count <= 1:
            return "ORACLE_NOT_BRANCHING"
    return "PASS"


def _active_ring_kocuk_luo_solver_backed_closure_status(
    *,
    integrated_benders_kocuk_luo_status: str,
    strict_luo_decomposition_status: str,
    master_solver_backed_cut_status: str,
    fixed_leaf_symbolic_multiplier_closure_status: str,
    second_stage_branching_certificate_status: str,
    second_stage_scenario_kocuk_status: str,
    oracle_call_policy: str,
    benders_gap_closed: bool,
    final_master: RingMasterSolution,
    incumbent_tap: int | None,
    pst_on_ring: bool,
    has_ring_network: bool,
    cuts: Sequence[RingBendersCut],
    oracles: Sequence[RingFixedTapSpatialBNBResult],
    scenario_oracles: Sequence[Sequence[RingFixedTapSpatialBNBResult]],
    second_stage_oracle_min_solved_nodes: int,
    tolerance: float,
) -> str:
    certificate_tolerance = min(float(tolerance), 1e-7)
    if integrated_benders_kocuk_luo_status != "PASS":
        return "INTEGRATED_KOCUK_LUO_GATE_FAIL"
    if strict_luo_decomposition_status != "PASS":
        return "STRICT_LUO_GATE_FAIL"
    if master_solver_backed_cut_status != "PASS":
        return "MASTER_CUT_CERTIFICATE_FAIL"
    if fixed_leaf_symbolic_multiplier_closure_status != "PASS":
        return "FIXED_LEAF_SYMBOLIC_MULTIPLIER_CLOSURE_FAIL"
    if second_stage_branching_certificate_status != "PASS":
        return "SECOND_STAGE_BRANCHING_CERTIFICATE_REQUIRED"
    if second_stage_scenario_kocuk_status != "PASS":
        return "SECOND_STAGE_SCENARIO_KOCUK_FAIL"
    if oracle_call_policy != "MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION":
        return "ORACLE_CALL_POLICY_FAIL"
    if not benders_gap_closed:
        return "BENDERS_GAP_OPEN"
    if final_master.status != "optimal":
        return "FINAL_MASTER_NOT_OPTIMAL"
    if final_master.master_cut_row_count != len(cuts):
        return "FINAL_MASTER_CUT_ROW_MISMATCH"
    if final_master.max_master_cut_violation > certificate_tolerance:
        return "FINAL_MASTER_CUT_VIOLATION"
    if sum(final_master.y) != 1:
        return "FINAL_MASTER_NOT_ONE_HOT"
    if incumbent_tap is None or incumbent_tap == 0:
        return "NONZERO_PST_SOLUTION_FAIL"
    if not pst_on_ring or not has_ring_network:
        return "PST_RING_TOPOLOGY_FAIL"
    if not cuts:
        return "NO_MASTER_CUTS"
    if any(cut.domain_bundle_target_taps for cut in cuts):
        return "FINITE_DOMAIN_SELECTOR_BUNDLE_USED"
    if _contains_post_hoc_fallback_cut(cuts):
        return "POST_HOC_FALLBACK_CUT_USED"
    if any(
        not _solver_backed_symbolic_cut_certificate_valid(cut, tolerance)
        for cut in cuts
    ):
        return "MASTER_CUT_CERTIFICATE_FAIL"
    if any(
        cut.scenario_aggregation_source
        not in {"single_scenario_cglp_aggregation", "worst_case_probability_aggregation"}
        for cut in cuts
    ):
        return "SCENARIO_AGGREGATION_FAIL"
    if any(
        cut.scenario_count > 1
        and cut.scenario_aggregation_source != "worst_case_probability_aggregation"
        for cut in cuts
    ):
        return "WORST_CASE_AGGREGATION_MISSING"
    primary_oracle_status = _kocuk_solver_backed_oracle_trace_status(
        oracles,
        min_solved_nodes=second_stage_oracle_min_solved_nodes,
    )
    if primary_oracle_status != "PASS":
        return primary_oracle_status
    flattened_scenario_oracles = tuple(
        scenario_oracle
        for oracle_group in scenario_oracles
        for scenario_oracle in oracle_group
    )
    scenario_oracle_status = _kocuk_solver_backed_oracle_trace_status(
        flattened_scenario_oracles,
        min_solved_nodes=second_stage_oracle_min_solved_nodes,
    )
    if scenario_oracle_status != "PASS":
        return f"SCENARIO_{scenario_oracle_status}"
    return "PASS"


def _tap_direct_cost(case: RingACCase, tap: int) -> float:
    return 0.0


def _validated_fallback_cut(
    *,
    case: RingACCase,
    cut: RingBendersCut,
    selected_tap: int,
    recourse_lower_bound: float,
    global_floor: float,
    tolerance: float,
    allow_post_hoc_validation_fallback: bool = True,
) -> RingBendersCut:
    if _solver_backed_symbolic_cut_certificate_valid(cut, tolerance):
        return replace(cut, validated_all_taps=True)
    if not allow_post_hoc_validation_fallback:
        raise RuntimeError(
            "solver-backed cut certificate failed and post-hoc fallback is disabled"
        )
    if _validate_cut(case, cut, tolerance):
        return replace(cut, validated_all_taps=True)
    selected_idx = case.tap_values.index(selected_tap)
    coefficients = tuple(
        recourse_lower_bound - global_floor if idx == selected_idx else 0.0
        for idx in range(len(case.tap_values))
    )
    fallback = replace(
        cut,
        coefficients=coefficients,
        constant=global_floor,
        source="validated_integer_l_shaped_fallback_from_invalid_raw_symbolic",
        row_mode=(
            "selected_tap_validated_integer_l_shaped_fallback_from_invalid_raw_symbolic"
        ),
        validated_all_taps=False,
    )
    return replace(
        fallback,
        validated_all_taps=_validate_cut(case, fallback, tolerance),
    )


def _audit_scenario_cut_oracle_lower_bounds(
    *,
    cut: RingBendersCut,
    scenario_oracles: Sequence[RingFixedTapSpatialBNBResult],
    tolerance: float = 1e-7,
) -> RingBendersCut:
    if len(scenario_oracles) != cut.scenario_count:
        return replace(
            cut,
            scenario_oracle_lower_bounds=tuple(
                float(oracle.lower_bound) for oracle in scenario_oracles
            ),
            scenario_cut_oracle_lower_slacks=(),
            scenario_cut_oracle_lower_status="SCENARIO_ORACLE_WIDTH_MISMATCH",
            scenario_aggregated_cut_oracle_lower_slack=0.0,
        )
    if len(cut.scenario_cut_values) != cut.scenario_count:
        return replace(
            cut,
            scenario_oracle_lower_bounds=tuple(
                float(oracle.lower_bound) for oracle in scenario_oracles
            ),
            scenario_cut_oracle_lower_slacks=(),
            scenario_cut_oracle_lower_status="SCENARIO_CUT_VALUE_WIDTH_MISMATCH",
            scenario_aggregated_cut_oracle_lower_slack=0.0,
        )
    lower_bounds = tuple(float(oracle.lower_bound) for oracle in scenario_oracles)
    slacks = tuple(
        lower_bound - float(cut_value)
        for lower_bound, cut_value in zip(lower_bounds, cut.scenario_cut_values)
    )
    aggregated_slack = sum(
        probability * slack
        for probability, slack in zip(cut.scenario_probabilities, slacks)
    )
    status = "PASS" if min(slacks, default=0.0) >= -tolerance else "FAIL"
    return replace(
        cut,
        scenario_oracle_lower_bounds=lower_bounds,
        scenario_cut_oracle_lower_slacks=slacks,
        scenario_cut_oracle_lower_status=status,
        scenario_aggregated_cut_oracle_lower_slack=float(aggregated_slack),
    )


def _flatten_scenario_oracles(
    scenario_oracles: Sequence[Sequence[RingFixedTapSpatialBNBResult]],
) -> tuple[RingFixedTapSpatialBNBResult, ...]:
    return tuple(
        oracle
        for oracle_group in scenario_oracles
        for oracle in oracle_group
    )


def _scenario_kocuk_oracle_status(
    scenario_oracles: Sequence[Sequence[RingFixedTapSpatialBNBResult]],
    *,
    use_kocuk_callback_policy: bool,
    min_solved_nodes: int = 1,
) -> str:
    oracles = _flatten_scenario_oracles(scenario_oracles)
    if not oracles:
        return "NOT_AUDITED"
    if any(oracle.status != "PASS" for oracle in oracles):
        return "ORACLE_STATUS_FAIL"
    if any(oracle.coverage.status != "PASS" for oracle in oracles):
        return "SPATIAL_PARTITION_FAIL"
    if any(oracle.solved_node_count < min_solved_nodes for oracle in oracles):
        return "SPATIAL_BRANCHING_ORACLE_NOT_MULTI_NODE"
    if min_solved_nodes > 1 and any(oracle.leaf_count <= 1 for oracle in oracles):
        return "SPATIAL_BRANCHING_ORACLE_NOT_BRANCHING"
    if use_kocuk_callback_policy and any(
        oracle.kocuk_callback_policy_status
        != "KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY"
        for oracle in oracles
    ):
        return "KOCUK_CALLBACK_POLICY_FAIL"
    if any(oracle.unsupported_kocuk_cycle_family_count != 0 for oracle in oracles):
        return "UNSUPPORTED_KOCUK_CYCLE_FAMILY"
    if any(
        oracle.detected_kocuk_cycle_family_count
        != oracle.scheduled_kocuk_cycle_family_count
        for oracle in oracles
    ):
        return "KOCUK_CYCLE_FAMILY_NOT_SCHEDULED"
    return "PASS"


def _aggregate_recourse_scenarios(
    *,
    cglp_cut: RingCGLPCutData,
    y_current: Sequence[int | float],
    scenario_count: int,
    total_variation_radius: float,
    scenario_cglp_cuts: Sequence[RingCGLPCutData] | None = None,
    scenario_load_multipliers: Sequence[float] | None = None,
    probability_override: Sequence[float] | None = None,
) -> _ScenarioAggregationResult:
    if scenario_count <= 0:
        raise ValueError("scenario_count must be positive")
    load_multipliers = _normalise_scenario_load_multipliers(
        scenario_count,
        scenario_load_multipliers,
    )
    cglp_cuts = (
        tuple(scenario_cglp_cuts)
        if scenario_cglp_cuts is not None
        else tuple(cglp_cut for _ in range(scenario_count))
    )
    if len(cglp_cuts) != scenario_count:
        raise ValueError("scenario CGLP cut count must match scenario_count")
    if scenario_count == 1:
        single_cut = cglp_cuts[0]
        single_value = single_cut.constant + sum(
            float(value) * coefficient
            for value, coefficient in zip(y_current, single_cut.coefficients)
        )
        return _ScenarioAggregationResult(
            coefficients=single_cut.coefficients,
            constant=single_cut.constant,
            source="luo_mehrotra_leaf_cglp_single_scenario",
            probabilities=(1.0,),
            names=("ring_pst",),
            aggregation_source="single_scenario_cglp_aggregation",
            cut_values=(float(single_value),),
            load_multipliers=load_multipliers,
            total_variation_radius=total_variation_radius,
        )
    scenario_names = tuple(f"ring_pst_omega_{idx + 1}" for idx in range(scenario_count))
    scenario_cuts = tuple(
        ScenarioCut(
            scenario=name,
            coefficients=scenario_cut.coefficients,
            constant=scenario_cut.constant,
            leaf_count=scenario_cut.leaf_count,
            cglp_objective=scenario_cut.constant
            + sum(
                float(value) * coefficient
                for value, coefficient in zip(y_current, scenario_cut.coefficients)
            ),
            node_ids=tuple(f"{name}:{node_id}" for node_id in scenario_cut.node_ids),
        )
        for name, scenario_cut in zip(scenario_names, cglp_cuts)
    )
    values = tuple(cut.value(y_current) for cut in scenario_cuts)
    nominal = tuple(1.0 / scenario_count for _ in scenario_cuts)
    probabilities = (
        tuple(float(value) for value in probability_override)
        if probability_override is not None
        else solve_worst_case_distribution(
            values,
            nominal=nominal,
            total_variation_radius=total_variation_radius,
        )
    )
    aggregated = aggregate_scenario_cuts(
        probabilities=probabilities,
        scenario_cuts=scenario_cuts,
    )
    return _ScenarioAggregationResult(
        coefficients=aggregated.coefficients,
        constant=aggregated.constant,
        source="luo_mehrotra_worst_case_aggregated_scenario_cuts",
        probabilities=aggregated.probabilities,
        names=aggregated.scenario_names,
        aggregation_source=aggregated.source,
        cut_values=values,
        load_multipliers=load_multipliers,
        total_variation_radius=total_variation_radius,
    )


def _ring_benders_cut_from_cglp(
    *,
    cglp_cut: RingCGLPCutData,
    selected_tap: int,
    master_y: Sequence[int | float],
    scenario_count: int,
    total_variation_radius: float,
    scenario_cglp_cuts: Sequence[RingCGLPCutData] | None = None,
    scenario_load_multipliers: Sequence[float] | None = None,
    probability_override: Sequence[float] | None = None,
) -> RingBendersCut:
    scenario_cglp_cut_tuple = (
        tuple(scenario_cglp_cuts)
        if scenario_cglp_cuts is not None
        else tuple(cglp_cut for _ in range(scenario_count))
    )
    aggregation = _aggregate_recourse_scenarios(
        cglp_cut=cglp_cut,
        y_current=master_y,
        scenario_count=scenario_count,
        total_variation_radius=total_variation_radius,
        scenario_cglp_cuts=scenario_cglp_cut_tuple,
        scenario_load_multipliers=scenario_load_multipliers,
        probability_override=probability_override,
    )
    return RingBendersCut(
        selected_tap=selected_tap,
        coefficients=aggregation.coefficients,
        constant=aggregation.constant,
        source=aggregation.source,
        row_mode=cglp_cut.row_mode,
        dual_backed_leaf_count=cglp_cut.dual_backed_leaf_count,
        dual_row_count=cglp_cut.dual_row_count,
        bnu_tap_domain_status=cglp_cut.bnu_tap_domain_status,
        bnu_tap_count=cglp_cut.bnu_tap_count,
        bnu_covered_tap_count=cglp_cut.bnu_covered_tap_count,
        bnu_missing_tap_count=cglp_cut.bnu_missing_tap_count,
        bnu_leaf_union_status=cglp_cut.bnu_leaf_union_status,
        bnu_leaf_count=cglp_cut.bnu_leaf_count,
        bnu_dual_backed_leaf_count=cglp_cut.bnu_dual_backed_leaf_count,
        bnu_missing_dual_leaf_count=cglp_cut.bnu_missing_dual_leaf_count,
        bnu_partition_status=cglp_cut.bnu_partition_status,
        bnu_partition_leaf_count=cglp_cut.bnu_partition_leaf_count,
        bnu_partition_volume_gap=cglp_cut.bnu_partition_volume_gap,
        bnu_partition_max_depth=cglp_cut.bnu_partition_max_depth,
        max_dual_row_gap=cglp_cut.max_dual_row_gap,
        cglp_certificate_count=cglp_cut.cglp_certificate_count,
        max_cglp_certificate_residual=cglp_cut.max_cglp_certificate_residual,
        symbolic_row_count=cglp_cut.symbolic_row_count,
        symbolic_row_status=cglp_cut.symbolic_row_status,
        raw_pst_constraint_dual_row_count=cglp_cut.raw_pst_constraint_dual_row_count,
        max_raw_pst_constraint_dual_abs=cglp_cut.max_raw_pst_constraint_dual_abs,
        raw_pst_loss_dual_row_count=cglp_cut.raw_pst_loss_dual_row_count,
        max_raw_pst_loss_dual_abs=cglp_cut.max_raw_pst_loss_dual_abs,
        raw_pst_loss_parametric_row_count=cglp_cut.raw_pst_loss_parametric_row_count,
        max_raw_pst_loss_parametric_row_residual=(
            cglp_cut.max_raw_pst_loss_parametric_row_residual
        ),
        raw_pst_parametric_row_count=cglp_cut.raw_pst_parametric_row_count,
        max_raw_pst_parametric_row_residual=cglp_cut.max_raw_pst_parametric_row_residual,
        raw_pst_recourse_matrix_parametric_row_count=(
            cglp_cut.raw_pst_recourse_matrix_parametric_row_count
        ),
        raw_pst_recourse_matrix_cglp_row_count=(
            cglp_cut.raw_pst_recourse_matrix_cglp_row_count
        ),
        raw_pst_recourse_matrix_cglp_status=(
            cglp_cut.raw_pst_recourse_matrix_cglp_status
        ),
        raw_pst_recourse_matrix_coefficient_l1=(
            cglp_cut.raw_pst_recourse_matrix_coefficient_l1
        ),
        max_raw_pst_recourse_matrix_selected_residual=(
            cglp_cut.max_raw_pst_recourse_matrix_selected_residual
        ),
        raw_pst_multiplier_row_count=cglp_cut.raw_pst_multiplier_row_count,
        raw_pst_multiplier_active_row_count=cglp_cut.raw_pst_multiplier_active_row_count,
        raw_pst_multiplier_coefficient_l1=cglp_cut.raw_pst_multiplier_coefficient_l1,
        raw_pst_symbolic_master_row_count=cglp_cut.raw_pst_symbolic_master_row_count,
        raw_pst_symbolic_master_coefficient_l1=(
            cglp_cut.raw_pst_symbolic_master_coefficient_l1
        ),
        max_raw_pst_symbolic_master_row_residual=(
            cglp_cut.max_raw_pst_symbolic_master_row_residual
        ),
        raw_affine_multiplier_row_count=cglp_cut.raw_affine_multiplier_row_count,
        raw_affine_multiplier_active_row_count=(
            cglp_cut.raw_affine_multiplier_active_row_count
        ),
        raw_affine_multiplier_coefficient_l1=(
            cglp_cut.raw_affine_multiplier_coefficient_l1
        ),
        raw_affine_multiplier_constant_l1=cglp_cut.raw_affine_multiplier_constant_l1,
        raw_affine_symbolic_constant_row_count=(
            cglp_cut.raw_affine_symbolic_constant_row_count
        ),
        raw_affine_symbolic_constant_l1=cglp_cut.raw_affine_symbolic_constant_l1,
        max_raw_affine_symbolic_constant_residual=(
            cglp_cut.max_raw_affine_symbolic_constant_residual
        ),
        raw_constraint_inventory_row_count=cglp_cut.raw_constraint_inventory_row_count,
        raw_constraint_inventory_unexported_count=(
            cglp_cut.raw_constraint_inventory_unexported_count
        ),
        max_raw_constraint_inventory_dual_objective_gap=(
            cglp_cut.max_raw_constraint_inventory_dual_objective_gap
        ),
        raw_affine_recourse_row_count=cglp_cut.raw_affine_recourse_row_count,
        raw_affine_recourse_unexported_conic_count=(
            cglp_cut.raw_affine_recourse_unexported_conic_count
        ),
        max_raw_affine_recourse_residual=cglp_cut.max_raw_affine_recourse_residual,
        raw_conic_recourse_row_count=cglp_cut.raw_conic_recourse_row_count,
        raw_recourse_unexported_count=cglp_cut.raw_recourse_unexported_count,
        max_raw_conic_recourse_residual=cglp_cut.max_raw_conic_recourse_residual,
        raw_conic_symbolic_support_row_count=(
            cglp_cut.raw_conic_symbolic_support_row_count
        ),
        raw_conic_symbolic_support_coefficient_l1=(
            cglp_cut.raw_conic_symbolic_support_coefficient_l1
        ),
        raw_conic_symbolic_support_constant_l1=(
            cglp_cut.raw_conic_symbolic_support_constant_l1
        ),
        max_raw_conic_symbolic_support_residual=(
            cglp_cut.max_raw_conic_symbolic_support_residual
        ),
        raw_symbolic_multiplier_piece_row_count=(
            cglp_cut.raw_symbolic_multiplier_piece_row_count
        ),
        raw_symbolic_multiplier_replaced_affine_row_count=(
            cglp_cut.raw_symbolic_multiplier_replaced_affine_row_count
        ),
        raw_symbolic_projection_source_row_count=(
            cglp_cut.raw_symbolic_projection_source_row_count
        ),
        raw_symbolic_projection_projected_row_count=(
            cglp_cut.raw_symbolic_projection_projected_row_count
        ),
        raw_symbolic_projection_replaced_row_count=(
            cglp_cut.raw_symbolic_projection_replaced_row_count
        ),
        raw_symbolic_projection_unaccounted_row_count=(
            cglp_cut.raw_symbolic_projection_unaccounted_row_count
        ),
        raw_symbolic_projection_status=cglp_cut.raw_symbolic_projection_status,
        raw_symbolic_multiplier_candidate_count=(
            cglp_cut.raw_symbolic_multiplier_candidate_count
        ),
        max_raw_symbolic_multiplier_objective_gap=(
            cglp_cut.max_raw_symbolic_multiplier_objective_gap
        ),
        raw_symbolic_node_cut_count=cglp_cut.raw_symbolic_node_cut_count,
        max_raw_symbolic_node_cut_value_gap=(
            cglp_cut.max_raw_symbolic_node_cut_value_gap
        ),
        raw_symbolic_node_full_coefficient_row_count=(
            cglp_cut.raw_symbolic_node_full_coefficient_row_count
        ),
        raw_symbolic_node_selector_value_row_count=(
            cglp_cut.raw_symbolic_node_selector_value_row_count
        ),
        raw_symbolic_node_nonselected_coefficient_l1=(
            cglp_cut.raw_symbolic_node_nonselected_coefficient_l1
        ),
        raw_symbolic_node_raw_constant_l1=(
            cglp_cut.raw_symbolic_node_raw_constant_l1
        ),
        raw_symbolic_multiplier_coverage_status=(
            cglp_cut.raw_symbolic_multiplier_coverage_status
        ),
        raw_symbolic_multiplier_covered_solver_row_count=(
            cglp_cut.raw_symbolic_multiplier_covered_solver_row_count
        ),
        raw_symbolic_multiplier_uncovered_solver_row_count=(
            cglp_cut.raw_symbolic_multiplier_uncovered_solver_row_count
        ),
        raw_multiplier_row_ledger_status=cglp_cut.raw_multiplier_row_ledger_status,
        raw_multiplier_row_ledger_covered_count=(
            cglp_cut.raw_multiplier_row_ledger_covered_count
        ),
        raw_multiplier_row_ledger_uncovered_count=(
            cglp_cut.raw_multiplier_row_ledger_uncovered_count
        ),
        validated_all_taps=False,
        scenario_count=scenario_count,
        scenario_probabilities=aggregation.probabilities,
        scenario_names=aggregation.names,
        scenario_cut_values=aggregation.cut_values,
        scenario_load_multipliers=aggregation.load_multipliers,
        scenario_aggregation_source=aggregation.aggregation_source,
        scenario_total_variation_radius=aggregation.total_variation_radius,
        scenario_cglp_certificate_counts=tuple(
            scenario_cut.cglp_certificate_count
            for scenario_cut in scenario_cglp_cut_tuple
        ),
        scenario_cglp_certificate_residuals=tuple(
            scenario_cut.max_cglp_certificate_residual
            for scenario_cut in scenario_cglp_cut_tuple
        ),
        scenario_raw_multiplier_row_ledger_statuses=tuple(
            scenario_cut.raw_multiplier_row_ledger_status
            for scenario_cut in scenario_cglp_cut_tuple
        ),
        scenario_raw_multiplier_row_ledger_covered_counts=tuple(
            scenario_cut.raw_multiplier_row_ledger_covered_count
            for scenario_cut in scenario_cglp_cut_tuple
        ),
        scenario_raw_multiplier_row_ledger_uncovered_counts=tuple(
            scenario_cut.raw_multiplier_row_ledger_uncovered_count
            for scenario_cut in scenario_cglp_cut_tuple
        ),
    )


def _ring_benders_probability_extreme_cuts_from_cglp(
    *,
    base_cut: RingBendersCut,
    cglp_cut: RingCGLPCutData,
    selected_tap: int,
    master_y: Sequence[int | float],
    scenario_count: int,
    total_variation_radius: float,
    scenario_cglp_cuts: Sequence[RingCGLPCutData] | None = None,
    scenario_load_multipliers: Sequence[float] | None = None,
) -> tuple[RingBendersCut, ...]:
    rows = _total_variation_extreme_probability_rows(
        scenario_count,
        total_variation_radius,
    )
    cuts: tuple[RingBendersCut, ...] = ()
    for probability_row in rows:
        if _probability_rows_equal(probability_row, base_cut.scenario_probabilities):
            continue
        cuts = cuts + (
            _ring_benders_cut_from_cglp(
                cglp_cut=cglp_cut,
                selected_tap=selected_tap,
                master_y=master_y,
                scenario_count=scenario_count,
                total_variation_radius=total_variation_radius,
                scenario_cglp_cuts=scenario_cglp_cuts,
                scenario_load_multipliers=scenario_load_multipliers,
                probability_override=probability_row,
            ),
        )
    return cuts


def _finite_domain_selector_cut_from_cglp_bundle(
    *,
    base_cut: RingBendersCut,
    cglp_cut: RingCGLPCutData,
    tap_values: Sequence[int],
    scenario_count: int,
    total_variation_radius: float,
    global_floor: float,
    scenario_cglp_cuts: Sequence[RingCGLPCutData] | None = None,
) -> RingBendersCut:
    cglp_cuts = (
        tuple(scenario_cglp_cuts)
        if scenario_cglp_cuts is not None
        else tuple(cglp_cut for _ in range(scenario_count))
    )
    if len(cglp_cuts) != scenario_count:
        raise ValueError("scenario CGLP cut count must match scenario_count")
    taps = tuple(int(tap) for tap in tap_values)
    if any(cut.domain_bundle_target_taps != taps for cut in cglp_cuts):
        raise ValueError("finite-domain selector cut requires matching BNU bundles")
    if any(len(cut.domain_bundle_cut_values) != len(taps) for cut in cglp_cuts):
        raise ValueError("finite-domain BNU bundle width must match tap domain")
    if any(len(cut.domain_bundle_oracle_lower_bounds) != len(taps) for cut in cglp_cuts):
        raise ValueError("finite-domain BNU oracle bundle width must match tap domain")
    if any(len(cut.domain_bundle_cglp_certificate_counts) != len(taps) for cut in cglp_cuts):
        raise ValueError("finite-domain BNU certificate bundle width must match tap domain")
    if any(len(cut.domain_bundle_max_certificate_residuals) != len(taps) for cut in cglp_cuts):
        raise ValueError("finite-domain BNU certificate residual width must match tap domain")

    nominal = tuple(1.0 / scenario_count for _ in range(scenario_count))
    selector_values: list[float] = []
    selector_oracle_lower_values: list[float] = []
    probability_rows: list[tuple[float, ...]] = []
    for target_idx, _tap in enumerate(taps):
        scenario_values = tuple(
            cut.domain_bundle_cut_values[target_idx] for cut in cglp_cuts
        )
        scenario_oracle_lower_values = tuple(
            cut.domain_bundle_oracle_lower_bounds[target_idx] for cut in cglp_cuts
        )
        probabilities = solve_worst_case_distribution(
            scenario_values,
            nominal=nominal,
            total_variation_radius=total_variation_radius,
        )
        oracle_probabilities = solve_worst_case_distribution(
            scenario_oracle_lower_values,
            nominal=nominal,
            total_variation_radius=total_variation_radius,
        )
        probability_rows.append(probabilities)
        selector_values.append(
            sum(
                probability * value
                for probability, value in zip(probabilities, scenario_values)
            )
        )
        selector_oracle_lower_values.append(
            sum(
                probability * value
                for probability, value in zip(
                    oracle_probabilities,
                    scenario_oracle_lower_values,
                )
            )
        )

    selected_idx = taps.index(base_cut.selected_tap)
    selected_scenario_values = tuple(
        cut.domain_bundle_cut_values[selected_idx] for cut in cglp_cuts
    )
    scenario_cut_values = tuple(cut.domain_bundle_cut_values for cut in cglp_cuts)
    scenario_oracle_lower_bounds = tuple(
        cut.domain_bundle_oracle_lower_bounds for cut in cglp_cuts
    )
    scenario_certificate_counts = tuple(
        cut.domain_bundle_cglp_certificate_counts for cut in cglp_cuts
    )
    scenario_certificate_residuals = tuple(
        cut.domain_bundle_max_certificate_residuals for cut in cglp_cuts
    )
    scenario_slacks = tuple(
        tuple(
            lower_bound - cut_value
            for cut_value, lower_bound in zip(cut_values, lower_bounds)
        )
        for cut_values, lower_bounds in zip(
            scenario_cut_values,
            scenario_oracle_lower_bounds,
        )
    )
    selector_slacks = tuple(
        lower_bound - cut_value
        for cut_value, lower_bound in zip(
            selector_values,
            selector_oracle_lower_values,
        )
    )
    min_scenario_slack = min(
        (slack for row in scenario_slacks for slack in row),
        default=0.0,
    )
    min_selector_slack = min(selector_slacks, default=0.0)
    bundle_status = (
        "PASS"
        if min(min_scenario_slack, min_selector_slack) >= -1e-7
        else "FAIL"
    )
    certificate_count = sum(
        count for row in scenario_certificate_counts for count in row
    )
    max_certificate_residual = max(
        (residual for row in scenario_certificate_residuals for residual in row),
        default=0.0,
    )
    certificate_status = (
        "PASS"
        if certificate_count > 0 and max_certificate_residual <= 1e-7
        else "FAIL"
    )
    return replace(
        base_cut,
        coefficients=tuple(value - global_floor for value in selector_values),
        constant=global_floor,
        source="luo_mehrotra_finite_domain_bnu_selector_cut",
        row_mode="finite_domain_bnu_selector_cut_from_cglp_bundle",
        scenario_probabilities=probability_rows[selected_idx],
        scenario_cut_values=selected_scenario_values,
        scenario_aggregation_source="finite_domain_worst_case_selector_aggregation",
        domain_bundle_target_taps=taps,
        domain_bundle_cut_values=tuple(selector_values),
        domain_bundle_probability_rows=tuple(probability_rows),
        domain_bundle_scenario_cut_values=scenario_cut_values,
        domain_bundle_scenario_oracle_lower_bounds=scenario_oracle_lower_bounds,
        domain_bundle_scenario_cut_oracle_lower_slacks=scenario_slacks,
        domain_bundle_oracle_lower_values=tuple(selector_oracle_lower_values),
        domain_bundle_cut_oracle_lower_slacks=selector_slacks,
        domain_bundle_cut_oracle_lower_status=bundle_status,
        domain_bundle_scenario_cglp_certificate_counts=scenario_certificate_counts,
        domain_bundle_scenario_cglp_certificate_residuals=scenario_certificate_residuals,
        domain_bundle_cglp_certificate_count=certificate_count,
        max_domain_bundle_cglp_certificate_residual=max_certificate_residual,
        domain_bundle_cglp_certificate_status=certificate_status,
    )


def _has_ring_network(case: RingACCase) -> bool:
    return case.bus_count >= 3 and case.branch_count >= case.bus_count


def _pst_on_ring(case: RingACCase) -> bool:
    return _has_ring_network(case) and any(branch.has_pst for branch in case.branches)


def _pst_recourse_matrix_parametric_status(
    *,
    case: RingACCase,
    cuts: Sequence[RingBendersCut],
    use_selected_tap_raw_symbolic_node_rows: bool,
) -> str:
    if not _pst_on_ring(case):
        return "NOT_APPLICABLE_NO_PST_ON_RING"
    if not cuts:
        return "NO_MASTER_CUTS"
    if not use_selected_tap_raw_symbolic_node_rows:
        return "PST_RECOURSE_MATRIX_PARAMETRIC_NOT_REQUESTED"
    pst_cuts = tuple(
        cut for cut in cuts
        if getattr(cut, "raw_pst_parametric_row_count", 0) > 0
    )
    if any("NOT_FULL_PARAMETRIC" in cut.bnu_tap_domain_status for cut in pst_cuts):
        matrix_rows_exported = all(
            getattr(cut, "raw_pst_recourse_matrix_parametric_row_count", 0)
            == cut.raw_pst_parametric_row_count
            and getattr(cut, "raw_pst_recourse_matrix_coefficient_l1", 0.0) > 0.0
            and getattr(
                cut,
                "max_raw_pst_recourse_matrix_selected_residual",
                float("inf"),
            )
            <= 1e-9
            for cut in pst_cuts
        )
        if matrix_rows_exported:
            matrix_rows_cglp_integrated = all(
                getattr(cut, "raw_pst_recourse_matrix_cglp_row_count", 0)
                == cut.raw_pst_parametric_row_count
                and getattr(
                    cut,
                    "raw_pst_recourse_matrix_cglp_status",
                    "NOT_CGLP_INTEGRATED",
                )
                == "PASS"
                for cut in pst_cuts
            )
            if matrix_rows_cglp_integrated:
                return "PASS"
            return "PST_RECOURSE_MATRIX_ROWS_EXPORTED_NOT_CGLP_INTEGRATED"
        return "PST_RECOURSE_MATRIX_DEPENDENCE_NOT_PARAMETRIC"
    return "PASS"


def _pst_recourse_matrix_cut_cglp_integrated(cut: RingBendersCut) -> bool:
    if cut.raw_pst_parametric_row_count <= 0:
        return True
    return (
        cut.raw_pst_recourse_matrix_cglp_status == "PASS"
        and cut.raw_pst_recourse_matrix_cglp_row_count
        == cut.raw_pst_parametric_row_count
    )


def _master_solution_for_tap(
    case: RingACCase,
    cuts: Sequence[RingBendersCut],
    *,
    tap: int,
    global_floor: float,
) -> RingMasterSolution:
    y_values = _one_hot(case.tap_values, tap)
    eta_value = max(
        (cut.value(y_values) for cut in cuts),
        default=global_floor,
    )
    eta_value = max(global_floor, float(eta_value))
    lower_bound = _tap_direct_cost(case, tap) + eta_value
    cut_slacks = tuple(eta_value - cut.value(y_values) for cut in cuts)
    max_cut_violation = max((max(0.0, -slack) for slack in cut_slacks), default=0.0)
    return RingMasterSolution(
        "optimal",
        tap,
        eta_value,
        lower_bound,
        y_values,
        len(cuts),
        sum(1 for slack in cut_slacks if abs(slack) <= 1e-7),
        float(max_cut_violation),
        min(cut_slacks, default=0.0),
    )


def _master_solution_from_solver_vector(
    case: RingACCase,
    cuts: Sequence[RingBendersCut],
    *,
    x_values: Sequence[float],
    global_floor: float,
) -> RingMasterSolution:
    tap_values = case.tap_values
    if len(x_values) != len(tap_values) + 1:
        raise ValueError("master solution vector width mismatch")
    selected_idx = max(range(len(tap_values)), key=lambda idx: float(x_values[idx]))
    selected_tap = tap_values[selected_idx]
    y_values = tuple(1 if idx == selected_idx else 0 for idx in range(len(tap_values)))
    eta_value = max(
        (cut.value(y_values) for cut in cuts),
        default=global_floor,
    )
    eta_value = max(global_floor, float(eta_value))
    lower_bound = _tap_direct_cost(case, selected_tap) + eta_value
    cut_slacks = tuple(eta_value - cut.value(y_values) for cut in cuts)
    max_cut_violation = max((max(0.0, -slack) for slack in cut_slacks), default=0.0)
    return RingMasterSolution(
        "optimal",
        selected_tap,
        eta_value,
        lower_bound,
        y_values,
        len(cuts),
        sum(1 for slack in cut_slacks if abs(slack) <= 1e-7),
        float(max_cut_violation),
        min(cut_slacks, default=0.0),
    )


def _solve_master(
    case: RingACCase,
    cuts: Sequence[RingBendersCut],
    *,
    global_floor: float,
) -> RingMasterSolution:
    tap_values = case.tap_values
    width = len(tap_values) + 1
    eta_idx = width - 1
    objective = [_tap_direct_cost(case, tap) for tap in tap_values]
    objective.append(1.0)
    rows = []
    lower = []
    upper = []

    row = [0.0] * width
    for idx in range(len(tap_values)):
        row[idx] = 1.0
    rows.append(row)
    lower.append(1.0)
    upper.append(1.0)

    for cut in cuts:
        row = [-coef for coef in cut.coefficients] + [1.0]
        rows.append(row)
        lower.append(cut.constant)
        upper.append(inf)

    result = milp(
        c=objective,
        integrality=[1] * len(tap_values) + [0],
        bounds=ScipyBounds([0.0] * len(tap_values) + [global_floor], [1.0] * len(tap_values) + [inf]),
        constraints=LinearConstraint(rows, lower, upper),
        options={"disp": False},
    )
    if not result.success or result.x is None:
        return RingMasterSolution(
            "infeasible",
            tap_values[0],
            inf,
            inf,
            tuple(0 for _ in tap_values),
            len(cuts),
            0,
            inf,
            -inf,
        )

    primary_lower_bound = float(
        result.fun
        if result.fun is not None
        else sum(coef * value for coef, value in zip(objective, result.x))
    )
    max_abs_tap = max((abs(tap) for tap in tap_values), default=1)
    tie_epsilon = 1e-6 / max(1.0, float(max_abs_tap))
    tie_objective = [
        abs(tap) + tie_epsilon * tap
        for tap in tap_values
    ] + [0.0]
    tie_rows = rows + [objective]
    tie_lower = lower + [-inf]
    tie_upper = upper + [primary_lower_bound + 1e-9]
    tie_result = milp(
        c=tie_objective,
        integrality=[1] * len(tap_values) + [0],
        bounds=ScipyBounds(
            [0.0] * len(tap_values) + [global_floor],
            [1.0] * len(tap_values) + [inf],
        ),
        constraints=LinearConstraint(tie_rows, tie_lower, tie_upper),
        options={"disp": False},
    )
    return _master_solution_from_solver_vector(
        case,
        cuts,
        x_values=(
            tie_result.x
            if tie_result.success and tie_result.x is not None
            else result.x
        ),
        global_floor=global_floor,
    )


def _oracle_for_tap(
    *,
    case: RingACCase,
    tap: int,
    oracles: Sequence[RingFixedTapSpatialBNBResult],
    max_nodes_per_tap: int | None,
    min_solved_nodes: int,
    gap_tolerance: float,
    angle_tolerance: float,
    use_kocuk_callback_policy: bool,
    use_obbt_bound_tightening: bool,
    use_obbt_dual_improvement: bool,
    use_cut_loop: bool,
    use_cycle_mccormick_cut_loop: bool,
    use_cycle_discretized_mccormick_cut_loop: bool,
    use_cycle_sdp_cut_loop: bool,
    parametric_obbt_cuts: tuple[ParametricOBBTCut, ...],
) -> RingFixedTapSpatialBNBResult:
    for oracle in oracles:
        if oracle.tap == tap:
            return oracle
    return solve_ring_fixed_tap_spatial_bnb(
        case,
        tap,
        max_nodes=max_nodes_per_tap,
        min_solved_nodes=min_solved_nodes,
        gap_tolerance=gap_tolerance,
        angle_tolerance=angle_tolerance,
        use_kocuk_callback_policy=use_kocuk_callback_policy,
        use_obbt_bound_tightening=use_obbt_bound_tightening,
        use_obbt_dual_improvement=use_obbt_dual_improvement,
        use_cut_loop=use_cut_loop,
        use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
        use_cycle_discretized_mccormick_cut_loop=use_cycle_discretized_mccormick_cut_loop,
        use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
        parametric_obbt_cuts=parametric_obbt_cuts,
    )


def _finite_domain_bnu_audit_from_cut(
    *,
    selected_tap: int,
    cut: RingCGLPCutData,
) -> RingFiniteDomainBNUAudit:
    return RingFiniteDomainBNUAudit(
        status=cut.bnu_tap_domain_status,
        selected_tap=selected_tap,
        row_mode=cut.row_mode,
        tap_count=cut.bnu_tap_count,
        covered_tap_count=cut.bnu_covered_tap_count,
        missing_tap_count=cut.bnu_missing_tap_count,
        leaf_count=cut.bnu_leaf_count,
        dual_backed_leaf_count=cut.bnu_dual_backed_leaf_count,
        missing_dual_leaf_count=cut.bnu_missing_dual_leaf_count,
        partition_status=cut.bnu_partition_status,
        partition_leaf_count=cut.bnu_partition_leaf_count,
        partition_volume_gap=cut.bnu_partition_volume_gap,
        partition_max_depth=cut.bnu_partition_max_depth,
        dual_row_count=cut.dual_row_count,
        cglp_certificate_count=cut.cglp_certificate_count,
        max_cglp_certificate_residual=cut.max_cglp_certificate_residual,
    )


def _build_finite_domain_bnu_audit(
    *,
    case: RingACCase,
    selected_tap: int,
    oracles: Sequence[RingFixedTapSpatialBNBResult],
    max_nodes_per_tap: int | None,
    min_solved_nodes: int,
    gap_tolerance: float,
    angle_tolerance: float,
    global_floor: float,
    use_kocuk_callback_policy: bool,
    use_obbt_bound_tightening: bool,
    use_obbt_dual_improvement: bool,
    use_cut_loop: bool,
    use_cycle_mccormick_cut_loop: bool,
    use_cycle_discretized_mccormick_cut_loop: bool,
    use_cycle_sdp_cut_loop: bool,
    parametric_obbt_cuts: tuple[ParametricOBBTCut, ...],
) -> RingFiniteDomainBNUAudit:
    oracle = _oracle_for_tap(
        case=case,
        tap=selected_tap,
        oracles=oracles,
        max_nodes_per_tap=max_nodes_per_tap,
        min_solved_nodes=min_solved_nodes,
        gap_tolerance=gap_tolerance,
        angle_tolerance=angle_tolerance,
        use_kocuk_callback_policy=use_kocuk_callback_policy,
        use_obbt_bound_tightening=use_obbt_bound_tightening,
        use_obbt_dual_improvement=use_obbt_dual_improvement,
        use_cut_loop=use_cut_loop,
        use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
        use_cycle_discretized_mccormick_cut_loop=use_cycle_discretized_mccormick_cut_loop,
        use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
        parametric_obbt_cuts=parametric_obbt_cuts,
    )
    cut = solve_leaf_cglp_cut(
        case=case,
        tap_values=case.tap_values,
        selected_tap=selected_tap,
        oracle=oracle,
        global_floor=global_floor,
        parametric_all_tap_rows=True,
        parametric_max_nodes=max_nodes_per_tap,
        use_kocuk_callback_policy=use_kocuk_callback_policy,
        use_obbt_bound_tightening=use_obbt_bound_tightening,
        use_obbt_dual_improvement=use_obbt_dual_improvement,
        use_cut_loop=use_cut_loop,
        use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
        use_cycle_discretized_mccormick_cut_loop=use_cycle_discretized_mccormick_cut_loop,
        use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
        spatial_angle_tolerance=angle_tolerance,
    )
    return _finite_domain_bnu_audit_from_cut(
        selected_tap=selected_tap,
        cut=cut,
    )


def solve_ring_benders_pst(
    *,
    case: RingACCase,
    max_iterations: int = 16,
    max_nodes_per_tap: int | None = 12,
    second_stage_oracle_min_solved_nodes: int = 1,
    gap_tolerance: float = 1e-3,
    second_stage_angle_tolerance: float = 1e-4,
    global_floor: float = 0.0,
    use_parametric_perspective_floor: bool = False,
    use_parametric_perspective_obbt: bool = False,
    parametric_perspective_core_weight: float = 0.8,
    parametric_all_tap_rows: bool = False,
    use_selected_tap_raw_symbolic_node_rows: bool = False,
    use_kocuk_callback_policy: bool = False,
    use_obbt_bound_tightening: bool = False,
    use_obbt_dual_improvement: bool = False,
    use_cut_loop: bool = True,
    use_cycle_mccormick_cut_loop: bool = True,
    use_cycle_discretized_mccormick_cut_loop: bool = False,
    use_cycle_sdp_cut_loop: bool = True,
    scenario_count: int = 1,
    scenario_load_multipliers: Sequence[float] | None = None,
    total_variation_radius: float = 0.0,
    use_finite_domain_selector_cut_bundle: bool = False,
    include_finite_domain_bnu_audit: bool = False,
    use_accumulated_selected_tap_bnu_regions: bool = False,
    include_second_stage_branching_certificate: bool = False,
    second_stage_branching_certificate_min_nodes: int = 3,
) -> RingBendersPSTResult:
    if second_stage_oracle_min_solved_nodes < 1:
        raise ValueError("second_stage_oracle_min_solved_nodes must be positive")
    cuts: tuple[RingBendersCut, ...] = ()
    iterations: tuple[RingBendersIteration, ...] = ()
    oracles: tuple[RingFixedTapSpatialBNBResult, ...] = ()
    scenario_oracles_by_iteration: tuple[
        tuple[RingFixedTapSpatialBNBResult, ...],
        ...,
    ] = ()
    accumulated_selected_tap_oracles: tuple[
        tuple[int, RingFixedTapSpatialBNBResult],
        ...,
    ] = ()
    accumulated_scenario_selected_tap_oracles: tuple[
        tuple[tuple[int, RingFixedTapSpatialBNBResult], ...],
        ...,
    ] = tuple(() for _scenario in range(scenario_count))
    evaluated_taps: tuple[int, ...] = ()
    incumbent_tap: int | None = None
    incumbent_upper = inf
    lower_bound = global_floor
    first_selected: int | None = None
    scenario_load_multipliers_tuple = _normalise_scenario_load_multipliers(
        scenario_count,
        scenario_load_multipliers,
    )
    scenario_cases = tuple(
        _scale_ring_case_loads(case, multiplier)
        for multiplier in scenario_load_multipliers_tuple
    )
    uses_distinct_scenario_cases = any(
        abs(multiplier - 1.0) > 1e-12
        for multiplier in scenario_load_multipliers_tuple
    )
    nominal_probabilities = tuple(1.0 / scenario_count for _ in range(scenario_count))
    perspective_floors = (
        tuple(
            build_ring_perspective_root_floor(
                scenario_case,
                core_weight=parametric_perspective_core_weight,
            )
            for scenario_case in scenario_cases
        )
        if use_parametric_perspective_floor
        else ()
    )
    perspective_floor_status = "DISABLED"
    perspective_floor_value = 0.0
    perspective_floor_cut_count = 0
    perspective_floor_dual_gap = inf
    perspective_floor_warning_count = 0
    if perspective_floors:
        floor_statuses = {floor.status for floor in perspective_floors}
        perspective_floor_status = (
            "FAIL"
            if "FAIL" in floor_statuses
            else "PASS_WITH_SOLVER_WARNING"
            if "PASS_WITH_SOLVER_WARNING" in floor_statuses
            else "PASS"
        )
        perspective_floor_cut_count = sum(floor.cut_count for floor in perspective_floors)
        perspective_floor_dual_gap = max(
            floor.max_dual_objective_gap for floor in perspective_floors
        )
        perspective_floor_warning_count = sum(
            floor.solver_warning_count for floor in perspective_floors
        )
        if perspective_floor_status in {"PASS", "PASS_WITH_SOLVER_WARNING"}:
            aggregated_tap_floors = tuple(
                sum(
                    probability * scenario_floor.tap_values[tap_idx]
                    for probability, scenario_floor in zip(
                        solve_worst_case_distribution(
                            tuple(
                                floor.tap_values[tap_idx]
                                for floor in perspective_floors
                            ),
                            nominal=nominal_probabilities,
                            total_variation_radius=total_variation_radius,
                        ),
                        perspective_floors,
                    )
                )
                for tap_idx in range(len(case.tap_values))
            )
            perspective_floor_value = min(aggregated_tap_floors)
            global_floor = max(global_floor, perspective_floor_value)
    perspective_obbt_pools = (
        tuple(
            build_ring_perspective_obbt_pool(
                scenario_case,
                core_weight=parametric_perspective_core_weight,
            )
            for scenario_case in scenario_cases
        )
        if use_parametric_perspective_obbt
        else ()
    )
    perspective_obbt_status = "DISABLED"
    perspective_obbt_cut_count = 0
    perspective_obbt_dual_gap = inf
    perspective_obbt_warning_count = 0
    if perspective_obbt_pools:
        obbt_statuses = {pool.status for pool in perspective_obbt_pools}
        perspective_obbt_status = (
            "FAIL"
            if "FAIL" in obbt_statuses
            else "PASS_WITH_SOLVER_WARNING"
            if "PASS_WITH_SOLVER_WARNING" in obbt_statuses
            else "PASS"
        )
        perspective_obbt_cut_count = sum(
            len(pool.cuts) for pool in perspective_obbt_pools
        )
        perspective_obbt_dual_gap = max(
            pool.max_dual_objective_gap for pool in perspective_obbt_pools
        )
        perspective_obbt_warning_count = sum(
            pool.solver_warning_count for pool in perspective_obbt_pools
        )
    scenario_parametric_obbt_cuts = (
        tuple(
            pool.cuts
            if pool.status in {"PASS", "PASS_WITH_SOLVER_WARNING"}
            else ()
            for pool in perspective_obbt_pools
        )
        if perspective_obbt_pools
        else tuple(() for _scenario_case in scenario_cases)
    )
    parametric_obbt_cuts = (
        scenario_parametric_obbt_cuts[0]
        if scenario_parametric_obbt_cuts and not uses_distinct_scenario_cases
        else ()
    )

    for iteration in range(1, max_iterations + 1):
        master = _solve_master(case, cuts, global_floor=global_floor)
        lower_bound = master.lower_bound
        if first_selected is None:
            first_selected = master.selected_tap
        if incumbent_tap is not None and incumbent_upper - lower_bound <= gap_tolerance:
            break
        if uses_distinct_scenario_cases:
            scenario_oracles = tuple(
                solve_ring_fixed_tap_spatial_bnb(
                    scenario_case,
                    master.selected_tap,
                    max_nodes=max_nodes_per_tap,
                    min_solved_nodes=second_stage_oracle_min_solved_nodes,
                    gap_tolerance=gap_tolerance,
                    angle_tolerance=second_stage_angle_tolerance,
                    use_kocuk_callback_policy=use_kocuk_callback_policy,
                    use_obbt_bound_tightening=use_obbt_bound_tightening,
                    use_obbt_dual_improvement=use_obbt_dual_improvement,
                    use_cut_loop=use_cut_loop,
                    use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
                    use_cycle_discretized_mccormick_cut_loop=(
                        use_cycle_discretized_mccormick_cut_loop
                    ),
                    use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
                    parametric_obbt_cuts=scenario_cuts,
                )
                for scenario_case, scenario_cuts in zip(
                    scenario_cases,
                    scenario_parametric_obbt_cuts,
                )
            )
            if use_accumulated_selected_tap_bnu_regions:
                accumulated_scenario_selected_tap_oracles = tuple(
                    tuple(
                        (tap, tap_oracle)
                        for tap, tap_oracle in scenario_history
                        if tap != master.selected_tap
                    ) + ((master.selected_tap, scenario_oracle),)
                    for scenario_history, scenario_oracle in zip(
                        accumulated_scenario_selected_tap_oracles,
                        scenario_oracles,
                    )
                )
            oracle = scenario_oracles[0]
        else:
            oracle = solve_ring_fixed_tap_spatial_bnb(
                case,
                master.selected_tap,
                max_nodes=max_nodes_per_tap,
                min_solved_nodes=second_stage_oracle_min_solved_nodes,
                gap_tolerance=gap_tolerance,
                angle_tolerance=second_stage_angle_tolerance,
                use_kocuk_callback_policy=use_kocuk_callback_policy,
                use_obbt_bound_tightening=use_obbt_bound_tightening,
                use_obbt_dual_improvement=use_obbt_dual_improvement,
                use_cut_loop=use_cut_loop,
                use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
                use_cycle_discretized_mccormick_cut_loop=(
                    use_cycle_discretized_mccormick_cut_loop
                ),
                use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
                parametric_obbt_cuts=parametric_obbt_cuts,
            )
            scenario_oracles = tuple(oracle for _ in range(scenario_count))
            if use_accumulated_selected_tap_bnu_regions:
                accumulated_selected_tap_oracles = tuple(
                    (tap, tap_oracle)
                    for tap, tap_oracle in accumulated_selected_tap_oracles
                    if tap != master.selected_tap
                ) + ((master.selected_tap, oracle),)

        scenario_upper_values = tuple(
            scenario_oracle.upper_bound for scenario_oracle in scenario_oracles
        )
        scenario_lower_values = tuple(
            scenario_oracle.lower_bound for scenario_oracle in scenario_oracles
        )
        upper_probabilities = solve_worst_case_distribution(
            scenario_upper_values,
            nominal=nominal_probabilities,
            total_variation_radius=total_variation_radius,
        )
        lower_probabilities = solve_worst_case_distribution(
            scenario_lower_values,
            nominal=nominal_probabilities,
            total_variation_radius=total_variation_radius,
        )
        oracle_upper = (
            sum(
                probability * value
                for probability, value in zip(upper_probabilities, scenario_upper_values)
            )
            + _tap_direct_cost(case, master.selected_tap)
        )
        oracle_lower = (
            sum(
                probability * value
                for probability, value in zip(lower_probabilities, scenario_lower_values)
            )
            + _tap_direct_cost(case, master.selected_tap)
        )
        if oracle_upper < incumbent_upper:
            incumbent_upper = oracle_upper
            incumbent_tap = master.selected_tap
        if uses_distinct_scenario_cases:
            scenario_cglp_cuts = tuple(
                solve_leaf_cglp_cut(
                    case=scenario_case,
                    tap_values=scenario_case.tap_values,
                    selected_tap=master.selected_tap,
                    oracle=scenario_oracle,
                    global_floor=global_floor,
                    parametric_all_tap_rows=parametric_all_tap_rows,
                    parametric_max_nodes=max_nodes_per_tap,
                    covered_tap_oracles=None,
                    use_selected_tap_raw_symbolic_node_rows=(
                        use_selected_tap_raw_symbolic_node_rows
                    ),
                    use_selected_tap_complement_floor=False,
                    use_kocuk_callback_policy=use_kocuk_callback_policy,
                    use_obbt_bound_tightening=use_obbt_bound_tightening,
                    use_obbt_dual_improvement=use_obbt_dual_improvement,
                    use_cut_loop=use_cut_loop,
                    use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
                    use_cycle_discretized_mccormick_cut_loop=(
                        use_cycle_discretized_mccormick_cut_loop
                    ),
                    use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
                )
                for scenario_case, scenario_oracle, scenario_history in zip(
                    scenario_cases,
                    scenario_oracles,
                    accumulated_scenario_selected_tap_oracles,
                )
            )
            cglp_cut = scenario_cglp_cuts[0]
        else:
            cglp_cut = solve_leaf_cglp_cut(
                case=case,
                tap_values=case.tap_values,
                selected_tap=master.selected_tap,
                oracle=oracle,
                global_floor=global_floor,
                parametric_all_tap_rows=parametric_all_tap_rows,
                parametric_max_nodes=max_nodes_per_tap,
                covered_tap_oracles=None,
                use_selected_tap_raw_symbolic_node_rows=(
                    use_selected_tap_raw_symbolic_node_rows
                ),
                use_selected_tap_complement_floor=False,
                use_kocuk_callback_policy=use_kocuk_callback_policy,
                use_obbt_bound_tightening=use_obbt_bound_tightening,
                use_obbt_dual_improvement=use_obbt_dual_improvement,
                use_cut_loop=use_cut_loop,
                use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
                use_cycle_discretized_mccormick_cut_loop=(
                    use_cycle_discretized_mccormick_cut_loop
                ),
                use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
            )
            scenario_cglp_cuts = None

        active_cglp_cut = cglp_cut
        active_scenario_cglp_cuts = scenario_cglp_cuts
        cut = _ring_benders_cut_from_cglp(
            cglp_cut=cglp_cut,
            selected_tap=master.selected_tap,
            master_y=master.y,
            scenario_count=scenario_count,
            total_variation_radius=total_variation_radius,
            scenario_cglp_cuts=scenario_cglp_cuts,
            scenario_load_multipliers=scenario_load_multipliers_tuple,
        )
        if use_finite_domain_selector_cut_bundle:
            cut = _finite_domain_selector_cut_from_cglp_bundle(
                base_cut=cut,
                cglp_cut=cglp_cut,
                tap_values=case.tap_values,
                scenario_count=scenario_count,
                total_variation_radius=total_variation_radius,
                global_floor=global_floor,
                scenario_cglp_cuts=scenario_cglp_cuts,
            )
        cut = _audit_scenario_cut_oracle_lower_bounds(
            cut=cut,
            scenario_oracles=scenario_oracles,
        )
        if (
            use_selected_tap_raw_symbolic_node_rows
            and (
                not _solver_backed_symbolic_cut_certificate_valid(
                    cut,
                    gap_tolerance,
                )
                or not _pst_recourse_matrix_cut_cglp_integrated(cut)
            )
        ):
            if uses_distinct_scenario_cases:
                complement_scenario_cglp_cuts = tuple(
                    solve_leaf_cglp_cut(
                        case=scenario_case,
                        tap_values=scenario_case.tap_values,
                        selected_tap=master.selected_tap,
                        oracle=scenario_oracle,
                        global_floor=global_floor,
                        parametric_all_tap_rows=False,
                        parametric_max_nodes=max_nodes_per_tap,
                        covered_tap_oracles=None,
                        use_selected_tap_raw_symbolic_node_rows=True,
                        use_selected_tap_complement_floor=True,
                        use_kocuk_callback_policy=use_kocuk_callback_policy,
                        use_obbt_bound_tightening=use_obbt_bound_tightening,
                        use_obbt_dual_improvement=use_obbt_dual_improvement,
                        use_cut_loop=use_cut_loop,
                        use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
                        use_cycle_discretized_mccormick_cut_loop=(
                            use_cycle_discretized_mccormick_cut_loop
                        ),
                        use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
                    )
                    for scenario_case, scenario_oracle in zip(
                        scenario_cases,
                        scenario_oracles,
                    )
                )
                complement_cglp_cut = complement_scenario_cglp_cuts[0]
            else:
                complement_cglp_cut = solve_leaf_cglp_cut(
                    case=case,
                    tap_values=case.tap_values,
                    selected_tap=master.selected_tap,
                    oracle=oracle,
                    global_floor=global_floor,
                    parametric_all_tap_rows=False,
                    parametric_max_nodes=max_nodes_per_tap,
                    covered_tap_oracles=None,
                    use_selected_tap_raw_symbolic_node_rows=True,
                    use_selected_tap_complement_floor=True,
                    use_kocuk_callback_policy=use_kocuk_callback_policy,
                    use_obbt_bound_tightening=use_obbt_bound_tightening,
                    use_obbt_dual_improvement=use_obbt_dual_improvement,
                    use_cut_loop=use_cut_loop,
                    use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
                    use_cycle_discretized_mccormick_cut_loop=(
                        use_cycle_discretized_mccormick_cut_loop
                    ),
                    use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
                )
                complement_scenario_cglp_cuts = None
            active_cglp_cut = complement_cglp_cut
            active_scenario_cglp_cuts = complement_scenario_cglp_cuts
            cut = _ring_benders_cut_from_cglp(
                cglp_cut=complement_cglp_cut,
                selected_tap=master.selected_tap,
                master_y=master.y,
                scenario_count=scenario_count,
                total_variation_radius=total_variation_radius,
                scenario_cglp_cuts=complement_scenario_cglp_cuts,
                scenario_load_multipliers=scenario_load_multipliers_tuple,
            )
            cut = _audit_scenario_cut_oracle_lower_bounds(
                cut=cut,
                scenario_oracles=scenario_oracles,
            )
        cut = _validated_fallback_cut(
            case=case,
            cut=cut,
            selected_tap=master.selected_tap,
            recourse_lower_bound=oracle_lower,
            global_floor=global_floor,
            tolerance=gap_tolerance,
            allow_post_hoc_validation_fallback=(
                not use_selected_tap_raw_symbolic_node_rows
            ),
        )
        probability_extreme_cuts = (
            ()
            if use_finite_domain_selector_cut_bundle
            else tuple(
                _validated_fallback_cut(
                    case=case,
                    cut=_audit_scenario_cut_oracle_lower_bounds(
                        cut=probability_cut,
                        scenario_oracles=scenario_oracles,
                    ),
                    selected_tap=master.selected_tap,
                    recourse_lower_bound=oracle_lower,
                    global_floor=global_floor,
                    tolerance=gap_tolerance,
                    allow_post_hoc_validation_fallback=(
                        not use_selected_tap_raw_symbolic_node_rows
                    ),
                )
                for probability_cut in _ring_benders_probability_extreme_cuts_from_cglp(
                    base_cut=cut,
                    cglp_cut=active_cglp_cut,
                    selected_tap=master.selected_tap,
                    master_y=master.y,
                    scenario_count=scenario_count,
                    total_variation_radius=total_variation_radius,
                    scenario_cglp_cuts=active_scenario_cglp_cuts,
                    scenario_load_multipliers=scenario_load_multipliers_tuple,
                )
            )
        )
        cuts_to_add: tuple[RingBendersCut, ...] = ()
        master_safe_cut = _incumbent_preserving_master_cut(
            cut=cut,
            tap_values=case.tap_values,
            incumbent_tap=incumbent_tap,
            incumbent_upper=incumbent_upper,
            global_floor=global_floor,
            tolerance=gap_tolerance,
        )
        if (
            master_safe_cut is not None
            and _pst_recourse_matrix_cut_cglp_integrated(master_safe_cut)
        ):
            cuts_to_add = (master_safe_cut,)
        for probability_cut in probability_extreme_cuts:
            master_safe_probability_cut = _incumbent_preserving_master_cut(
                cut=probability_cut,
                tap_values=case.tap_values,
                incumbent_tap=incumbent_tap,
                incumbent_upper=incumbent_upper,
                global_floor=global_floor,
                tolerance=gap_tolerance,
            )
            if (
                master_safe_probability_cut is not None
                and _pst_recourse_matrix_cut_cglp_integrated(
                    master_safe_probability_cut
                )
            ):
                cuts_to_add = cuts_to_add + (master_safe_probability_cut,)
        if (
            use_accumulated_selected_tap_bnu_regions
            and use_selected_tap_raw_symbolic_node_rows
        ):
            if uses_distinct_scenario_cases:
                accumulated_raw_scenario_cglp_cuts = tuple(
                    solve_leaf_cglp_cut(
                        case=scenario_case,
                        tap_values=scenario_case.tap_values,
                        selected_tap=master.selected_tap,
                        oracle=scenario_oracle,
                        global_floor=global_floor,
                        parametric_all_tap_rows=False,
                        parametric_max_nodes=max_nodes_per_tap,
                        covered_tap_oracles=scenario_history,
                        use_selected_tap_raw_symbolic_node_rows=True,
                        use_selected_tap_complement_floor=False,
                        use_kocuk_callback_policy=use_kocuk_callback_policy,
                        use_obbt_bound_tightening=use_obbt_bound_tightening,
                        use_obbt_dual_improvement=use_obbt_dual_improvement,
                        use_cut_loop=use_cut_loop,
                        use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
                        use_cycle_discretized_mccormick_cut_loop=(
                            use_cycle_discretized_mccormick_cut_loop
                        ),
                        use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
                    )
                    for scenario_case, scenario_oracle, scenario_history in zip(
                        scenario_cases,
                        scenario_oracles,
                        accumulated_scenario_selected_tap_oracles,
                    )
                )
                accumulated_raw_cglp_cut = accumulated_raw_scenario_cglp_cuts[0]
            else:
                accumulated_raw_cglp_cut = solve_leaf_cglp_cut(
                    case=case,
                    tap_values=case.tap_values,
                    selected_tap=master.selected_tap,
                    oracle=oracle,
                    global_floor=global_floor,
                    parametric_all_tap_rows=False,
                    parametric_max_nodes=max_nodes_per_tap,
                    covered_tap_oracles=accumulated_selected_tap_oracles,
                    use_selected_tap_raw_symbolic_node_rows=True,
                    use_selected_tap_complement_floor=False,
                    use_kocuk_callback_policy=use_kocuk_callback_policy,
                    use_obbt_bound_tightening=use_obbt_bound_tightening,
                    use_obbt_dual_improvement=use_obbt_dual_improvement,
                    use_cut_loop=use_cut_loop,
                    use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
                    use_cycle_discretized_mccormick_cut_loop=(
                        use_cycle_discretized_mccormick_cut_loop
                    ),
                    use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
                )
                accumulated_raw_scenario_cglp_cuts = None
            accumulated_raw_cut = _ring_benders_cut_from_cglp(
                cglp_cut=accumulated_raw_cglp_cut,
                selected_tap=master.selected_tap,
                master_y=master.y,
                scenario_count=scenario_count,
                total_variation_radius=total_variation_radius,
                scenario_cglp_cuts=accumulated_raw_scenario_cglp_cuts,
                scenario_load_multipliers=scenario_load_multipliers_tuple,
            )
            accumulated_raw_cut = _audit_scenario_cut_oracle_lower_bounds(
                cut=accumulated_raw_cut,
                scenario_oracles=scenario_oracles,
            )
            accumulated_raw_cut = _validated_fallback_cut(
                case=case,
                cut=accumulated_raw_cut,
                selected_tap=master.selected_tap,
                recourse_lower_bound=oracle_lower,
                global_floor=global_floor,
                tolerance=gap_tolerance,
                allow_post_hoc_validation_fallback=False,
            )
            master_safe_accumulated_raw_cut = _incumbent_preserving_master_cut(
                cut=accumulated_raw_cut,
                tap_values=case.tap_values,
                incumbent_tap=incumbent_tap,
                incumbent_upper=incumbent_upper,
                global_floor=global_floor,
                tolerance=gap_tolerance,
            )
            if (
                master_safe_accumulated_raw_cut is not None
                and _pst_recourse_matrix_cut_cglp_integrated(
                    master_safe_accumulated_raw_cut
                )
            ):
                cuts_to_add = cuts_to_add + (master_safe_accumulated_raw_cut,)
            if uses_distinct_scenario_cases:
                accumulated_scenario_cglp_cuts = tuple(
                    solve_leaf_cglp_cut(
                        case=scenario_case,
                        tap_values=scenario_case.tap_values,
                        selected_tap=master.selected_tap,
                        oracle=scenario_oracle,
                        global_floor=global_floor,
                        parametric_all_tap_rows=False,
                        parametric_max_nodes=max_nodes_per_tap,
                        covered_tap_oracles=scenario_history,
                        use_selected_tap_raw_symbolic_node_rows=True,
                        use_selected_tap_complement_floor=True,
                        use_kocuk_callback_policy=use_kocuk_callback_policy,
                        use_obbt_bound_tightening=use_obbt_bound_tightening,
                        use_obbt_dual_improvement=use_obbt_dual_improvement,
                        use_cut_loop=use_cut_loop,
                        use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
                        use_cycle_discretized_mccormick_cut_loop=(
                            use_cycle_discretized_mccormick_cut_loop
                        ),
                        use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
                    )
                    for scenario_case, scenario_oracle, scenario_history in zip(
                        scenario_cases,
                        scenario_oracles,
                        accumulated_scenario_selected_tap_oracles,
                    )
                )
                accumulated_cglp_cut = accumulated_scenario_cglp_cuts[0]
            else:
                accumulated_cglp_cut = solve_leaf_cglp_cut(
                    case=case,
                    tap_values=case.tap_values,
                    selected_tap=master.selected_tap,
                    oracle=oracle,
                    global_floor=global_floor,
                    parametric_all_tap_rows=False,
                    parametric_max_nodes=max_nodes_per_tap,
                    covered_tap_oracles=accumulated_selected_tap_oracles,
                    use_selected_tap_raw_symbolic_node_rows=True,
                    use_selected_tap_complement_floor=True,
                    use_kocuk_callback_policy=use_kocuk_callback_policy,
                    use_obbt_bound_tightening=use_obbt_bound_tightening,
                    use_obbt_dual_improvement=use_obbt_dual_improvement,
                    use_cut_loop=use_cut_loop,
                    use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
                    use_cycle_discretized_mccormick_cut_loop=(
                        use_cycle_discretized_mccormick_cut_loop
                    ),
                    use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
                )
                accumulated_scenario_cglp_cuts = None
            accumulated_cut = _ring_benders_cut_from_cglp(
                cglp_cut=accumulated_cglp_cut,
                selected_tap=master.selected_tap,
                master_y=master.y,
                scenario_count=scenario_count,
                total_variation_radius=total_variation_radius,
                scenario_cglp_cuts=accumulated_scenario_cglp_cuts,
                scenario_load_multipliers=scenario_load_multipliers_tuple,
            )
            accumulated_cut = _audit_scenario_cut_oracle_lower_bounds(
                cut=accumulated_cut,
                scenario_oracles=scenario_oracles,
            )
            accumulated_cut = _validated_fallback_cut(
                case=case,
                cut=accumulated_cut,
                selected_tap=master.selected_tap,
                recourse_lower_bound=oracle_lower,
                global_floor=global_floor,
                tolerance=gap_tolerance,
                allow_post_hoc_validation_fallback=False,
            )
            master_safe_accumulated_cut = _incumbent_preserving_master_cut(
                cut=accumulated_cut,
                tap_values=case.tap_values,
                incumbent_tap=incumbent_tap,
                incumbent_upper=incumbent_upper,
                global_floor=global_floor,
                tolerance=gap_tolerance,
            )
            if master_safe_accumulated_cut is not None:
                cuts_to_add = cuts_to_add + (master_safe_accumulated_cut,)
        iteration_cut = cuts_to_add[0] if cuts_to_add else cut
        cuts = cuts + cuts_to_add
        oracles = oracles + (oracle,)
        scenario_oracles_by_iteration = scenario_oracles_by_iteration + (
            scenario_oracles,
        )
        evaluated_taps = evaluated_taps + (master.selected_tap,)
        iterations = iterations + (
            RingBendersIteration(
                iteration=iteration,
                selected_tap=master.selected_tap,
                master_lower_bound=master.lower_bound,
                master_cut_row_count=master.master_cut_row_count,
                master_active_cut_count=master.master_active_cut_count,
                max_master_cut_violation=master.max_master_cut_violation,
                min_master_cut_slack=master.min_master_cut_slack,
                oracle_status=oracle.status,
                oracle_lower_bound=oracle_lower,
                oracle_upper_bound=oracle_upper,
                incumbent_tap=incumbent_tap,
                incumbent_upper_bound=incumbent_upper,
                global_gap=incumbent_upper - master.lower_bound,
                cut_source=iteration_cut.source,
                dual_backed_leaf_count=iteration_cut.dual_backed_leaf_count,
                dual_row_count=iteration_cut.dual_row_count,
                max_dual_row_gap=iteration_cut.max_dual_row_gap,
                generated_cut_count=len(cuts_to_add),
            ),
        )

    final_master = _solve_master(case, cuts, global_floor=global_floor)
    lower_bound = final_master.lower_bound
    gap = incumbent_upper - lower_bound
    zero = solve_ring_fixed_tap(case, 0)
    zero_objective = ring_ac_lifted_objective(case, zero)
    second_stage_scenario_kocuk_status = _scenario_kocuk_oracle_status(
        scenario_oracles_by_iteration,
        use_kocuk_callback_policy=use_kocuk_callback_policy,
        min_solved_nodes=second_stage_oracle_min_solved_nodes,
    )
    master_solver_backed_cut_status = _master_solver_backed_cut_status(
        cuts,
        tolerance=gap_tolerance,
    )
    fixed_leaf_symbolic_multiplier_closure_status = (
        _fixed_leaf_symbolic_multiplier_closure_status(
            cuts,
            tolerance=gap_tolerance,
        )
    )
    raw_multiplier_row_ledger_closure_status = (
        _raw_multiplier_row_ledger_closure_status(
            cuts,
            tolerance=gap_tolerance,
        )
    )
    benders_gap_closed = (
        incumbent_tap is not None
        and gap <= gap_tolerance
        and gap >= -min(gap_tolerance, 1e-7)
        and incumbent_tap != 0
        and _pst_on_ring(case)
        and all(cut.validated_all_taps for cut in cuts)
        and second_stage_scenario_kocuk_status == "PASS"
        and master_solver_backed_cut_status == "PASS"
        and fixed_leaf_symbolic_multiplier_closure_status == "PASS"
        and raw_multiplier_row_ledger_closure_status == "PASS"
    )
    bnu_row_modes = {
        "selected_tap_raw_symbolic_multiplier_node_rows",
        "selected_tap_raw_symbolic_multiplier_node_rows_incumbent_capped",
        "selected_tap_raw_symbolic_multiplier_node_rows_with_complement_floor",
        "selected_tap_set_full_raw_symbolic_multiplier_node_rows",
        "selected_tap_set_full_raw_symbolic_multiplier_node_rows_with_complement_floor",
        "finite_domain_full_raw_symbolic_multiplier_node_rows",
        "finite_domain_bnu_selector_cut_from_cglp_bundle",
    }
    fallback_row_mode = (
        "selected_tap_validated_integer_l_shaped_fallback_from_invalid_raw_symbolic"
    )
    complement_floor_row_mode = (
        "selected_tap_raw_symbolic_multiplier_node_rows_with_complement_floor"
    )
    accumulated_tap_set_complement_row_mode = (
        "selected_tap_set_full_raw_symbolic_multiplier_node_rows_with_complement_floor"
    )
    validated_fallback_cut_count = sum(
        1 for cut in cuts if cut.row_mode == fallback_row_mode
    )
    complement_floor_cut_count = sum(
        1 for cut in cuts if cut.row_mode == complement_floor_row_mode
    )
    accumulated_tap_set_complement_cut_count = sum(
        1 for cut in cuts if cut.row_mode == accumulated_tap_set_complement_row_mode
    )
    bnu_cuts_drive_master = (
        len(cuts) > 0
        and final_master.master_cut_row_count == len(cuts)
        and final_master.max_master_cut_violation <= 1e-7
        and all(cut.row_mode in bnu_row_modes for cut in cuts)
    )
    cglp_cuts_drive_master = (
        len(cuts) > 0
        and final_master.master_cut_row_count == len(cuts)
        and final_master.max_master_cut_violation <= 1e-7
    )
    if use_selected_tap_raw_symbolic_node_rows:
        if bnu_cuts_drive_master:
            bnu_connection_status = (
                "MASTER_SELECTED_TAP_SET_BNU_CUTS_DRIVE_MASTER_WITH_COMPLEMENT_FLOOR_NOT_FULL_PARAMETRIC"
                if accumulated_tap_set_complement_cut_count > 0
                else (
                    "SELECTED_TAP_BNU_CUTS_DRIVE_MASTER_WITH_COMPLEMENT_FLOOR_NOT_FULL_PARAMETRIC"
                    if complement_floor_cut_count > 0
                    else "SELECTED_TAP_BNU_CUTS_DRIVE_MASTER_NOT_FULL_PARAMETRIC"
                )
            )
        elif cglp_cuts_drive_master and validated_fallback_cut_count > 0:
            bnu_connection_status = (
                "VALIDATED_SELECTED_TAP_CGLP_CUTS_DRIVE_MASTER_WITH_"
                "INTEGER_FALLBACKS_NOT_FULL_PARAMETRIC"
            )
        else:
            bnu_connection_status = "SELECTED_TAP_BNU_CUTS_NOT_MASTER_ENFORCED"
        oracle_call_policy = "MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION"
    elif parametric_all_tap_rows:
        bnu_connection_status = (
            "FINITE_DOMAIN_BNU_CUTS_DRIVE_MASTER_NOT_FULL_KOCUK_LUO"
            if bnu_cuts_drive_master
            else "FINITE_DOMAIN_BNU_CUTS_NOT_MASTER_ENFORCED"
        )
        oracle_call_policy = "MASTER_SELECTED_TAP_WITH_FINITE_DOMAIN_BNU_AUX_ORACLES"
    else:
        bnu_connection_status = (
            "DUAL_OBJECTIVE_CGLP_CUTS_DRIVE_MASTER_NOT_RAW_BNU"
            if cglp_cuts_drive_master
            else "DUAL_OBJECTIVE_CGLP_CUTS_NOT_MASTER_ENFORCED"
        )
        oracle_call_policy = "MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION"
    audit_tap = incumbent_tap if incumbent_tap is not None else final_master.selected_tap
    finite_domain_bnu_audit = (
        _build_finite_domain_bnu_audit(
            case=case,
            selected_tap=audit_tap,
            oracles=oracles,
            max_nodes_per_tap=max_nodes_per_tap,
            min_solved_nodes=second_stage_oracle_min_solved_nodes,
            gap_tolerance=gap_tolerance,
            angle_tolerance=second_stage_angle_tolerance,
            global_floor=global_floor,
            use_kocuk_callback_policy=use_kocuk_callback_policy,
            use_obbt_bound_tightening=use_obbt_bound_tightening,
            use_obbt_dual_improvement=use_obbt_dual_improvement,
            use_cut_loop=use_cut_loop,
            use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
            use_cycle_discretized_mccormick_cut_loop=use_cycle_discretized_mccormick_cut_loop,
            use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
            parametric_obbt_cuts=parametric_obbt_cuts,
        )
        if include_finite_domain_bnu_audit
        else None
    )
    second_stage_branching_certificate = (
        solve_ring_fixed_tap_spatial_bnb(
            case,
            incumbent_tap,
            max_nodes=max(second_stage_branching_certificate_min_nodes, 8),
            min_solved_nodes=second_stage_branching_certificate_min_nodes,
            gap_tolerance=gap_tolerance,
            angle_tolerance=second_stage_angle_tolerance,
            use_kocuk_callback_policy=use_kocuk_callback_policy,
            use_obbt_bound_tightening=use_obbt_bound_tightening,
            use_obbt_dual_improvement=use_obbt_dual_improvement,
            use_cut_loop=use_cut_loop,
            use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
            use_cycle_discretized_mccormick_cut_loop=(
                use_cycle_discretized_mccormick_cut_loop
            ),
            use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
            parametric_obbt_cuts=parametric_obbt_cuts,
        )
        if include_second_stage_branching_certificate
        and incumbent_tap is not None
        else None
    )
    second_stage_branching_certificate_status = (
        _second_stage_branching_certificate_status(
            second_stage_branching_certificate,
            min_solved_nodes=second_stage_branching_certificate_min_nodes,
            use_kocuk_callback_policy=use_kocuk_callback_policy,
        )
    )
    theory_closure_status = "NOT_FULL_KOCUK_LUO_SYMBOLIC_CLOSURE"
    if parametric_all_tap_rows:
        dual_row_status = (
            "FINITE_DOMAIN_FULL_RAW_SYMBOLIC_MULTIPLIER_NODE_CUTS_NOT_FULL_KOCUK_LUO"
        )
    elif use_selected_tap_raw_symbolic_node_rows and validated_fallback_cut_count > 0:
        dual_row_status = (
            "SELECTED_TAP_RAW_SYMBOLIC_MULTIPLIER_NODE_ROWS_WITH_"
            "VALIDATED_INTEGER_FALLBACKS_NOT_FULL_KOCUK_LUO"
        )
    elif (
        use_selected_tap_raw_symbolic_node_rows
        and accumulated_tap_set_complement_cut_count > 0
    ):
        dual_row_status = (
            "MASTER_SELECTED_TAP_SET_RAW_SYMBOLIC_MULTIPLIER_NODE_ROWS_WITH_"
            "COMPLEMENT_FLOOR_NOT_FULL_KOCUK_LUO"
        )
    elif use_selected_tap_raw_symbolic_node_rows and complement_floor_cut_count > 0:
        dual_row_status = (
            "SELECTED_TAP_RAW_SYMBOLIC_MULTIPLIER_NODE_ROWS_WITH_"
            "COMPLEMENT_FLOOR_NOT_FULL_KOCUK_LUO"
        )
    elif use_selected_tap_raw_symbolic_node_rows:
        dual_row_status = (
            "SELECTED_TAP_RAW_SYMBOLIC_MULTIPLIER_NODE_ROWS_NOT_FULL_KOCUK_LUO"
        )
    else:
        dual_row_status = (
            "AUDITED_SOCP_DUAL_ROWS_PLUS_RAW_PST_SYMBOLIC_CANDIDATES_NOT_FULL_PARAMETRIC"
        )
    strict_luo_decomposition_status = _strict_luo_decomposition_status(
        benders_gap_closed=benders_gap_closed,
        oracle_call_policy=oracle_call_policy,
        bnu_cuts_drive_master=bnu_cuts_drive_master,
        cglp_cuts_drive_master=cglp_cuts_drive_master,
        master_solver_backed_cut_status=master_solver_backed_cut_status,
        fixed_leaf_symbolic_multiplier_closure_status=(
            fixed_leaf_symbolic_multiplier_closure_status
        ),
        second_stage_scenario_kocuk_status=second_stage_scenario_kocuk_status,
        validated_fallback_cut_count=validated_fallback_cut_count,
        final_master=final_master,
        cuts=cuts,
        tolerance=gap_tolerance,
    )
    pst_recourse_matrix_parametric_status = (
        _pst_recourse_matrix_parametric_status(
            case=case,
            cuts=cuts,
            use_selected_tap_raw_symbolic_node_rows=(
                use_selected_tap_raw_symbolic_node_rows
            ),
        )
    )
    integrated_benders_kocuk_luo_status = _integrated_benders_kocuk_luo_status(
        strict_luo_decomposition_status=strict_luo_decomposition_status,
        oracle_call_policy=oracle_call_policy,
        bnu_cuts_drive_master=bnu_cuts_drive_master,
        cglp_cuts_drive_master=cglp_cuts_drive_master,
        master_solver_backed_cut_status=master_solver_backed_cut_status,
        fixed_leaf_symbolic_multiplier_closure_status=(
            fixed_leaf_symbolic_multiplier_closure_status
        ),
        pst_recourse_matrix_parametric_status=pst_recourse_matrix_parametric_status,
        second_stage_branching_certificate_status=(
            second_stage_branching_certificate_status
        ),
        second_stage_scenario_kocuk_status=second_stage_scenario_kocuk_status,
        validated_fallback_cut_count=validated_fallback_cut_count,
        final_master=final_master,
        incumbent_tap=incumbent_tap,
        evaluated_taps=evaluated_taps,
        tap_values=case.tap_values,
        pst_on_ring=_pst_on_ring(case),
        has_ring_network=_has_ring_network(case),
        cuts=cuts,
        tolerance=gap_tolerance,
    )
    active_ring_kocuk_luo_solver_backed_closure_status = (
        _active_ring_kocuk_luo_solver_backed_closure_status(
            integrated_benders_kocuk_luo_status=integrated_benders_kocuk_luo_status,
            strict_luo_decomposition_status=strict_luo_decomposition_status,
            master_solver_backed_cut_status=master_solver_backed_cut_status,
            fixed_leaf_symbolic_multiplier_closure_status=(
                fixed_leaf_symbolic_multiplier_closure_status
            ),
            second_stage_branching_certificate_status=(
                second_stage_branching_certificate_status
            ),
            second_stage_scenario_kocuk_status=second_stage_scenario_kocuk_status,
            oracle_call_policy=oracle_call_policy,
            benders_gap_closed=benders_gap_closed,
            final_master=final_master,
            incumbent_tap=incumbent_tap,
            pst_on_ring=_pst_on_ring(case),
            has_ring_network=_has_ring_network(case),
            cuts=cuts,
            oracles=oracles,
            scenario_oracles=scenario_oracles_by_iteration,
            second_stage_oracle_min_solved_nodes=(
                second_stage_oracle_min_solved_nodes
            ),
            tolerance=gap_tolerance,
        )
    )
    result_status = (
        "COMPLETE"
        if active_ring_kocuk_luo_solver_backed_closure_status == "PASS"
        else "PARTIAL"
    )
    theory_closure_status = (
        "KOCUK_LUO_TWO_STAGE_AC_PST_CLOSURE"
        if active_ring_kocuk_luo_solver_backed_closure_status == "PASS"
        else theory_closure_status
    )
    return RingBendersPSTResult(
        status=result_status,
        architecture_status="BENDERS_LOOP",
        bnu_connection_status=bnu_connection_status,
        oracle_call_policy=oracle_call_policy,
        bnu_cuts_drive_master=bnu_cuts_drive_master,
        cglp_cuts_drive_master=cglp_cuts_drive_master,
        master_solver_backed_cut_status=master_solver_backed_cut_status,
        fixed_leaf_symbolic_multiplier_closure_status=(
            fixed_leaf_symbolic_multiplier_closure_status
        ),
        raw_multiplier_row_ledger_closure_status=(
            raw_multiplier_row_ledger_closure_status
        ),
        pst_recourse_matrix_parametric_status=(
            pst_recourse_matrix_parametric_status
        ),
        strict_luo_decomposition_status=strict_luo_decomposition_status,
        integrated_benders_kocuk_luo_status=integrated_benders_kocuk_luo_status,
        active_ring_kocuk_luo_solver_backed_closure_status=(
            active_ring_kocuk_luo_solver_backed_closure_status
        ),
        second_stage_branching_certificate_status=(
            second_stage_branching_certificate_status
        ),
        second_stage_branching_certificate_solved_nodes=(
            second_stage_branching_certificate.solved_node_count
            if second_stage_branching_certificate is not None
            else 0
        ),
        second_stage_branching_certificate_leaf_count=(
            second_stage_branching_certificate.leaf_count
            if second_stage_branching_certificate is not None
            else 0
        ),
        second_stage_branching_certificate_gap=(
            second_stage_branching_certificate.gap
            if second_stage_branching_certificate is not None
            else inf
        ),
        validated_fallback_cut_count=validated_fallback_cut_count,
        best_tap=incumbent_tap,
        reported_solution_tap=incumbent_tap,
        objective_value=incumbent_upper,
        lower_bound=lower_bound,
        upper_bound=incumbent_upper,
        gap=gap,
        benders_gap_closed=benders_gap_closed,
        theory_closure_status=theory_closure_status,
        final_master_selected_tap=final_master.selected_tap,
        final_master_eta_value=final_master.eta_value,
        final_master_y=final_master.y,
        final_master_cut_row_count=final_master.master_cut_row_count,
        final_master_active_cut_count=final_master.master_active_cut_count,
        final_master_max_cut_violation=final_master.max_master_cut_violation,
        final_master_min_cut_slack=final_master.min_master_cut_slack,
        first_selected_tap=first_selected,
        evaluated_taps=evaluated_taps,
        pst_on_ring=_pst_on_ring(case),
        has_ring_network=_has_ring_network(case),
        zero_tap_feasible=zero.status == "converged",
        zero_tap_objective=zero_objective,
        aggregation_status=(
            "worst_case_probability_aggregation"
            if scenario_count > 1
            else "single_scenario_cglp_aggregation"
        ),
        dual_row_status=dual_row_status,
        second_stage_oracle_min_solved_nodes=second_stage_oracle_min_solved_nodes,
        second_stage_scenario_kocuk_status=second_stage_scenario_kocuk_status,
        parametric_perspective_floor_status=perspective_floor_status,
        parametric_perspective_core_weight=parametric_perspective_core_weight,
        parametric_perspective_floor_value=perspective_floor_value,
        parametric_perspective_floor_cut_count=perspective_floor_cut_count,
        parametric_perspective_floor_dual_gap=perspective_floor_dual_gap,
        parametric_perspective_floor_solver_warning_count=(
            perspective_floor_warning_count
        ),
        parametric_perspective_obbt_status=perspective_obbt_status,
        parametric_perspective_obbt_cut_count=perspective_obbt_cut_count,
        parametric_perspective_obbt_dual_gap=perspective_obbt_dual_gap,
        parametric_perspective_obbt_solver_warning_count=(
            perspective_obbt_warning_count
        ),
        iterations=iterations,
        cuts=cuts,
        oracles=oracles,
        scenario_oracles=scenario_oracles_by_iteration,
        finite_domain_bnu_audit=finite_domain_bnu_audit,
    )


def _active_ring_demo_case() -> RingACCase:
    base = RingACCase.sample()
    return replace(
        base,
        tap_values=(-1, 0, 1),
        step_deg=0.2,
        pq_loads=tuple((p * 0.05, q * 0.05) for p, q in base.pq_loads),
    )


def build_active_ring_benders_demo() -> RingBendersPSTResult:
    return solve_ring_benders_pst(
        case=_active_ring_demo_case(),
        max_iterations=3,
        max_nodes_per_tap=None,
        second_stage_oracle_min_solved_nodes=3,
        gap_tolerance=1e-4,
        use_parametric_perspective_floor=True,
        use_parametric_perspective_obbt=True,
        use_selected_tap_raw_symbolic_node_rows=True,
        use_kocuk_callback_policy=True,
        scenario_count=2,
        scenario_load_multipliers=(0.999, 1.001),
        total_variation_radius=0.4,
        use_accumulated_selected_tap_bnu_regions=True,
        include_second_stage_branching_certificate=True,
        second_stage_branching_certificate_min_nodes=3,
    )
