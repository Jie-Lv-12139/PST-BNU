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
    raw_symbolic_multiplier_coverage_status: str
    raw_symbolic_multiplier_covered_solver_row_count: int
    raw_symbolic_multiplier_uncovered_solver_row_count: int
    validated_all_taps: bool
    scenario_count: int = 1
    scenario_probabilities: tuple[float, ...] = (1.0,)
    scenario_names: tuple[str, ...] = ("ring_pst",)
    scenario_aggregation_source: str = "single_scenario_cglp_aggregation"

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
    validated_fallback_cut_count: int
    best_tap: int | None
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
    iterations: tuple[RingBendersIteration, ...]
    cuts: tuple[RingBendersCut, ...]
    oracles: tuple[RingFixedTapSpatialBNBResult, ...]
    finite_domain_bnu_audit: RingFiniteDomainBNUAudit | None = None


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
        raw_symbolic_multiplier_coverage_status="NO_SOLVER_DUAL_ROWS_FOR_SYMBOLIC_MULTIPLIER_COVERAGE",
        raw_symbolic_multiplier_covered_solver_row_count=0,
        raw_symbolic_multiplier_uncovered_solver_row_count=0,
        validated_all_taps=validated_all_taps,
    )


def _validate_cut(case: RingACCase, cut: RingBendersCut, tolerance: float) -> bool:
    for tap in case.tap_values:
        y = _one_hot(case.tap_values, tap)
        ac_value = ring_ac_lifted_objective(case, solve_ring_fixed_tap(case, tap))
        if cut.value(y) > ac_value + tolerance:
            return False
    return True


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
) -> RingBendersCut:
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


def _aggregate_recourse_scenarios(
    *,
    cglp_cut,
    y_current: Sequence[int | float],
    scenario_count: int,
    total_variation_radius: float,
) -> tuple[
    tuple[float, ...],
    float,
    str,
    tuple[float, ...],
    tuple[str, ...],
    str,
]:
    if scenario_count <= 0:
        raise ValueError("scenario_count must be positive")
    if scenario_count == 1:
        return (
            cglp_cut.coefficients,
            cglp_cut.constant,
            "luo_mehrotra_leaf_cglp_single_scenario",
            (1.0,),
            ("ring_pst",),
            "single_scenario_cglp_aggregation",
        )
    scenario_names = tuple(f"ring_pst_omega_{idx + 1}" for idx in range(scenario_count))
    scenario_cuts = tuple(
        ScenarioCut(
            scenario=name,
            coefficients=cglp_cut.coefficients,
            constant=cglp_cut.constant,
            leaf_count=cglp_cut.leaf_count,
            cglp_objective=cglp_cut.constant
            + sum(float(value) * coefficient for value, coefficient in zip(y_current, cglp_cut.coefficients)),
            node_ids=tuple(f"{name}:{node_id}" for node_id in cglp_cut.node_ids),
        )
        for name in scenario_names
    )
    values = tuple(cut.value(y_current) for cut in scenario_cuts)
    nominal = tuple(1.0 / scenario_count for _ in scenario_cuts)
    probabilities = solve_worst_case_distribution(
        values,
        nominal=nominal,
        total_variation_radius=total_variation_radius,
    )
    aggregated = aggregate_scenario_cuts(
        probabilities=probabilities,
        scenario_cuts=scenario_cuts,
    )
    return (
        aggregated.coefficients,
        aggregated.constant,
        "luo_mehrotra_worst_case_aggregated_scenario_cuts",
        aggregated.probabilities,
        aggregated.scenario_names,
        aggregated.source,
    )


def _ring_benders_cut_from_cglp(
    *,
    cglp_cut,
    selected_tap: int,
    master_y: Sequence[int | float],
    scenario_count: int,
    total_variation_radius: float,
) -> RingBendersCut:
    (
        aggregated_coefficients,
        aggregated_constant,
        cut_source,
        scenario_probabilities,
        scenario_names,
        aggregation_source,
    ) = _aggregate_recourse_scenarios(
        cglp_cut=cglp_cut,
        y_current=master_y,
        scenario_count=scenario_count,
        total_variation_radius=total_variation_radius,
    )
    return RingBendersCut(
        selected_tap=selected_tap,
        coefficients=aggregated_coefficients,
        constant=aggregated_constant,
        source=cut_source,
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
        raw_symbolic_multiplier_coverage_status=(
            cglp_cut.raw_symbolic_multiplier_coverage_status
        ),
        raw_symbolic_multiplier_covered_solver_row_count=(
            cglp_cut.raw_symbolic_multiplier_covered_solver_row_count
        ),
        raw_symbolic_multiplier_uncovered_solver_row_count=(
            cglp_cut.raw_symbolic_multiplier_uncovered_solver_row_count
        ),
        validated_all_taps=False,
        scenario_count=scenario_count,
        scenario_probabilities=scenario_probabilities,
        scenario_names=scenario_names,
        scenario_aggregation_source=aggregation_source,
    )


def _has_ring_network(case: RingACCase) -> bool:
    return case.bus_count >= 3 and case.branch_count >= case.bus_count


def _pst_on_ring(case: RingACCase) -> bool:
    return _has_ring_network(case) and any(branch.has_pst for branch in case.branches)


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
    y_values = tuple(1 if value >= 0.5 else 0 for value in result.x[: len(tap_values)])
    selected_idx = y_values.index(1)
    selected_tap = tap_values[selected_idx]
    eta_value = float(result.x[eta_idx])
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


def _oracle_for_tap(
    *,
    case: RingACCase,
    tap: int,
    oracles: Sequence[RingFixedTapSpatialBNBResult],
    max_nodes_per_tap: int | None,
    gap_tolerance: float,
    use_kocuk_callback_policy: bool,
    use_obbt_bound_tightening: bool,
    use_obbt_dual_improvement: bool,
    use_cut_loop: bool,
    use_cycle_mccormick_cut_loop: bool,
    use_cycle_discretized_mccormick_cut_loop: bool,
    use_cycle_sdp_cut_loop: bool,
) -> RingFixedTapSpatialBNBResult:
    for oracle in oracles:
        if oracle.tap == tap:
            return oracle
    return solve_ring_fixed_tap_spatial_bnb(
        case,
        tap,
        max_nodes=max_nodes_per_tap,
        gap_tolerance=gap_tolerance,
        use_kocuk_callback_policy=use_kocuk_callback_policy,
        use_obbt_bound_tightening=use_obbt_bound_tightening,
        use_obbt_dual_improvement=use_obbt_dual_improvement,
        use_cut_loop=use_cut_loop,
        use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
        use_cycle_discretized_mccormick_cut_loop=use_cycle_discretized_mccormick_cut_loop,
        use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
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
    gap_tolerance: float,
    global_floor: float,
    use_kocuk_callback_policy: bool,
    use_obbt_bound_tightening: bool,
    use_obbt_dual_improvement: bool,
    use_cut_loop: bool,
    use_cycle_mccormick_cut_loop: bool,
    use_cycle_discretized_mccormick_cut_loop: bool,
    use_cycle_sdp_cut_loop: bool,
) -> RingFiniteDomainBNUAudit:
    oracle = _oracle_for_tap(
        case=case,
        tap=selected_tap,
        oracles=oracles,
        max_nodes_per_tap=max_nodes_per_tap,
        gap_tolerance=gap_tolerance,
        use_kocuk_callback_policy=use_kocuk_callback_policy,
        use_obbt_bound_tightening=use_obbt_bound_tightening,
        use_obbt_dual_improvement=use_obbt_dual_improvement,
        use_cut_loop=use_cut_loop,
        use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
        use_cycle_discretized_mccormick_cut_loop=use_cycle_discretized_mccormick_cut_loop,
        use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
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
    gap_tolerance: float = 1e-3,
    global_floor: float = 0.0,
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
    total_variation_radius: float = 0.0,
    include_finite_domain_bnu_audit: bool = False,
) -> RingBendersPSTResult:
    cuts: tuple[RingBendersCut, ...] = ()
    iterations: tuple[RingBendersIteration, ...] = ()
    oracles: tuple[RingFixedTapSpatialBNBResult, ...] = ()
    evaluated_taps: tuple[int, ...] = ()
    incumbent_tap: int | None = None
    incumbent_upper = inf
    lower_bound = global_floor
    first_selected: int | None = None

    for iteration in range(1, max_iterations + 1):
        master = _solve_master(case, cuts, global_floor=global_floor)
        lower_bound = master.lower_bound
        if first_selected is None:
            first_selected = master.selected_tap
        if incumbent_tap is not None and incumbent_upper - lower_bound <= gap_tolerance:
            break
        oracle = solve_ring_fixed_tap_spatial_bnb(
            case,
            master.selected_tap,
            max_nodes=max_nodes_per_tap,
            gap_tolerance=gap_tolerance,
            use_kocuk_callback_policy=use_kocuk_callback_policy,
            use_obbt_bound_tightening=use_obbt_bound_tightening,
            use_obbt_dual_improvement=use_obbt_dual_improvement,
            use_cut_loop=use_cut_loop,
            use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
            use_cycle_discretized_mccormick_cut_loop=use_cycle_discretized_mccormick_cut_loop,
            use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
        )
        oracle_upper = oracle.upper_bound + _tap_direct_cost(case, master.selected_tap)
        if oracle_upper < incumbent_upper:
            incumbent_upper = oracle_upper
            incumbent_tap = master.selected_tap
        cglp_cut = solve_leaf_cglp_cut(
            case=case,
            tap_values=case.tap_values,
            selected_tap=master.selected_tap,
            oracle=oracle,
            global_floor=global_floor,
            parametric_all_tap_rows=parametric_all_tap_rows,
            parametric_max_nodes=max_nodes_per_tap,
            use_selected_tap_raw_symbolic_node_rows=use_selected_tap_raw_symbolic_node_rows,
            use_kocuk_callback_policy=use_kocuk_callback_policy,
            use_obbt_bound_tightening=use_obbt_bound_tightening,
            use_obbt_dual_improvement=use_obbt_dual_improvement,
            use_cut_loop=use_cut_loop,
            use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
            use_cycle_discretized_mccormick_cut_loop=use_cycle_discretized_mccormick_cut_loop,
            use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
        )
        (
            aggregated_coefficients,
            aggregated_constant,
            cut_source,
            scenario_probabilities,
            scenario_names,
            aggregation_source,
        ) = _aggregate_recourse_scenarios(
            cglp_cut=cglp_cut,
            y_current=master.y,
            scenario_count=scenario_count,
            total_variation_radius=total_variation_radius,
        )
        cut = RingBendersCut(
            selected_tap=master.selected_tap,
            coefficients=aggregated_coefficients,
            constant=aggregated_constant,
            source=cut_source,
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
            raw_symbolic_multiplier_coverage_status=(
                cglp_cut.raw_symbolic_multiplier_coverage_status
            ),
            raw_symbolic_multiplier_covered_solver_row_count=(
                cglp_cut.raw_symbolic_multiplier_covered_solver_row_count
            ),
            raw_symbolic_multiplier_uncovered_solver_row_count=(
                cglp_cut.raw_symbolic_multiplier_uncovered_solver_row_count
            ),
            validated_all_taps=False,
            scenario_count=scenario_count,
            scenario_probabilities=scenario_probabilities,
            scenario_names=scenario_names,
            scenario_aggregation_source=aggregation_source,
        )
        cut = RingBendersCut(
            selected_tap=cut.selected_tap,
            coefficients=cut.coefficients,
            constant=cut.constant,
            source=cut.source,
            row_mode=cut.row_mode,
            dual_backed_leaf_count=cut.dual_backed_leaf_count,
            dual_row_count=cut.dual_row_count,
            bnu_tap_domain_status=cut.bnu_tap_domain_status,
            bnu_tap_count=cut.bnu_tap_count,
            bnu_covered_tap_count=cut.bnu_covered_tap_count,
            bnu_missing_tap_count=cut.bnu_missing_tap_count,
            bnu_leaf_union_status=cut.bnu_leaf_union_status,
            bnu_leaf_count=cut.bnu_leaf_count,
            bnu_dual_backed_leaf_count=cut.bnu_dual_backed_leaf_count,
            bnu_missing_dual_leaf_count=cut.bnu_missing_dual_leaf_count,
            bnu_partition_status=cut.bnu_partition_status,
            bnu_partition_leaf_count=cut.bnu_partition_leaf_count,
            bnu_partition_volume_gap=cut.bnu_partition_volume_gap,
            bnu_partition_max_depth=cut.bnu_partition_max_depth,
            max_dual_row_gap=cut.max_dual_row_gap,
            cglp_certificate_count=cut.cglp_certificate_count,
            max_cglp_certificate_residual=cut.max_cglp_certificate_residual,
            symbolic_row_count=cut.symbolic_row_count,
            symbolic_row_status=cut.symbolic_row_status,
            raw_pst_constraint_dual_row_count=cut.raw_pst_constraint_dual_row_count,
            max_raw_pst_constraint_dual_abs=cut.max_raw_pst_constraint_dual_abs,
            raw_pst_loss_dual_row_count=cut.raw_pst_loss_dual_row_count,
            max_raw_pst_loss_dual_abs=cut.max_raw_pst_loss_dual_abs,
            raw_pst_loss_parametric_row_count=cut.raw_pst_loss_parametric_row_count,
            max_raw_pst_loss_parametric_row_residual=cut.max_raw_pst_loss_parametric_row_residual,
            raw_pst_parametric_row_count=cut.raw_pst_parametric_row_count,
            max_raw_pst_parametric_row_residual=cut.max_raw_pst_parametric_row_residual,
            raw_pst_multiplier_row_count=cut.raw_pst_multiplier_row_count,
            raw_pst_multiplier_active_row_count=cut.raw_pst_multiplier_active_row_count,
            raw_pst_multiplier_coefficient_l1=cut.raw_pst_multiplier_coefficient_l1,
            raw_pst_symbolic_master_row_count=cut.raw_pst_symbolic_master_row_count,
            raw_pst_symbolic_master_coefficient_l1=(
                cut.raw_pst_symbolic_master_coefficient_l1
            ),
            max_raw_pst_symbolic_master_row_residual=(
                cut.max_raw_pst_symbolic_master_row_residual
            ),
            raw_affine_multiplier_row_count=cut.raw_affine_multiplier_row_count,
            raw_affine_multiplier_active_row_count=cut.raw_affine_multiplier_active_row_count,
            raw_affine_multiplier_coefficient_l1=cut.raw_affine_multiplier_coefficient_l1,
            raw_affine_multiplier_constant_l1=cut.raw_affine_multiplier_constant_l1,
            raw_affine_symbolic_constant_row_count=cut.raw_affine_symbolic_constant_row_count,
            raw_affine_symbolic_constant_l1=cut.raw_affine_symbolic_constant_l1,
            max_raw_affine_symbolic_constant_residual=(
                cut.max_raw_affine_symbolic_constant_residual
            ),
            raw_constraint_inventory_row_count=cut.raw_constraint_inventory_row_count,
            raw_constraint_inventory_unexported_count=cut.raw_constraint_inventory_unexported_count,
            max_raw_constraint_inventory_dual_objective_gap=(
                cut.max_raw_constraint_inventory_dual_objective_gap
            ),
            raw_affine_recourse_row_count=cut.raw_affine_recourse_row_count,
            raw_affine_recourse_unexported_conic_count=(
                cut.raw_affine_recourse_unexported_conic_count
            ),
            max_raw_affine_recourse_residual=cut.max_raw_affine_recourse_residual,
            raw_conic_recourse_row_count=cut.raw_conic_recourse_row_count,
            raw_recourse_unexported_count=cut.raw_recourse_unexported_count,
            max_raw_conic_recourse_residual=cut.max_raw_conic_recourse_residual,
            raw_conic_symbolic_support_row_count=cut.raw_conic_symbolic_support_row_count,
            raw_conic_symbolic_support_coefficient_l1=(
                cut.raw_conic_symbolic_support_coefficient_l1
            ),
            raw_conic_symbolic_support_constant_l1=cut.raw_conic_symbolic_support_constant_l1,
            max_raw_conic_symbolic_support_residual=(
                cut.max_raw_conic_symbolic_support_residual
            ),
            raw_symbolic_multiplier_piece_row_count=cut.raw_symbolic_multiplier_piece_row_count,
            raw_symbolic_multiplier_replaced_affine_row_count=(
                cut.raw_symbolic_multiplier_replaced_affine_row_count
            ),
            raw_symbolic_projection_source_row_count=cut.raw_symbolic_projection_source_row_count,
            raw_symbolic_projection_projected_row_count=(
                cut.raw_symbolic_projection_projected_row_count
            ),
            raw_symbolic_projection_replaced_row_count=(
                cut.raw_symbolic_projection_replaced_row_count
            ),
            raw_symbolic_projection_unaccounted_row_count=(
                cut.raw_symbolic_projection_unaccounted_row_count
            ),
            raw_symbolic_projection_status=cut.raw_symbolic_projection_status,
            raw_symbolic_multiplier_candidate_count=cut.raw_symbolic_multiplier_candidate_count,
            max_raw_symbolic_multiplier_objective_gap=(
                cut.max_raw_symbolic_multiplier_objective_gap
            ),
            raw_symbolic_node_cut_count=cut.raw_symbolic_node_cut_count,
            max_raw_symbolic_node_cut_value_gap=cut.max_raw_symbolic_node_cut_value_gap,
            raw_symbolic_multiplier_coverage_status=cut.raw_symbolic_multiplier_coverage_status,
            raw_symbolic_multiplier_covered_solver_row_count=(
                cut.raw_symbolic_multiplier_covered_solver_row_count
            ),
            raw_symbolic_multiplier_uncovered_solver_row_count=(
                cut.raw_symbolic_multiplier_uncovered_solver_row_count
            ),
            validated_all_taps=False,
            scenario_count=cut.scenario_count,
            scenario_probabilities=cut.scenario_probabilities,
            scenario_names=cut.scenario_names,
            scenario_aggregation_source=cut.scenario_aggregation_source,
        )
        if (
            use_selected_tap_raw_symbolic_node_rows
            and not _validate_cut(case, cut, gap_tolerance)
        ):
            complement_cglp_cut = solve_leaf_cglp_cut(
                case=case,
                tap_values=case.tap_values,
                selected_tap=master.selected_tap,
                oracle=oracle,
                global_floor=global_floor,
                parametric_all_tap_rows=False,
                parametric_max_nodes=max_nodes_per_tap,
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
            cut = _ring_benders_cut_from_cglp(
                cglp_cut=complement_cglp_cut,
                selected_tap=master.selected_tap,
                master_y=master.y,
                scenario_count=scenario_count,
                total_variation_radius=total_variation_radius,
            )
        cut = _validated_fallback_cut(
            case=case,
            cut=cut,
            selected_tap=master.selected_tap,
            recourse_lower_bound=oracle.lower_bound,
            global_floor=global_floor,
            tolerance=gap_tolerance,
        )
        cuts = cuts + (cut,)
        oracles = oracles + (oracle,)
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
                oracle_lower_bound=oracle.lower_bound + _tap_direct_cost(case, master.selected_tap),
                oracle_upper_bound=oracle_upper,
                incumbent_tap=incumbent_tap,
                incumbent_upper_bound=incumbent_upper,
                global_gap=incumbent_upper - master.lower_bound,
                cut_source=cut.source,
                dual_backed_leaf_count=cut.dual_backed_leaf_count,
                dual_row_count=cut.dual_row_count,
                max_dual_row_gap=cut.max_dual_row_gap,
            ),
        )

    final_master = _solve_master(case, cuts, global_floor=global_floor)
    lower_bound = final_master.lower_bound
    gap = incumbent_upper - lower_bound
    zero = solve_ring_fixed_tap(case, 0)
    zero_objective = ring_ac_lifted_objective(case, zero)
    benders_gap_closed = (
        incumbent_tap is not None
        and gap <= gap_tolerance
        and incumbent_tap != 0
        and _pst_on_ring(case)
        and all(cut.validated_all_taps for cut in cuts)
    )
    bnu_row_modes = {
        "selected_tap_raw_symbolic_multiplier_node_rows",
        "selected_tap_raw_symbolic_multiplier_node_rows_with_complement_floor",
        "finite_domain_raw_symbolic_multiplier_node_rows",
    }
    fallback_row_mode = (
        "selected_tap_validated_integer_l_shaped_fallback_from_invalid_raw_symbolic"
    )
    complement_floor_row_mode = (
        "selected_tap_raw_symbolic_multiplier_node_rows_with_complement_floor"
    )
    validated_fallback_cut_count = sum(
        1 for cut in cuts if cut.row_mode == fallback_row_mode
    )
    complement_floor_cut_count = sum(
        1 for cut in cuts if cut.row_mode == complement_floor_row_mode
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
                "SELECTED_TAP_BNU_CUTS_DRIVE_MASTER_WITH_COMPLEMENT_FLOOR_NOT_FULL_PARAMETRIC"
                if complement_floor_cut_count > 0
                else "SELECTED_TAP_BNU_CUTS_DRIVE_MASTER_NOT_FULL_PARAMETRIC"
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
            gap_tolerance=gap_tolerance,
            global_floor=global_floor,
            use_kocuk_callback_policy=use_kocuk_callback_policy,
            use_obbt_bound_tightening=use_obbt_bound_tightening,
            use_obbt_dual_improvement=use_obbt_dual_improvement,
            use_cut_loop=use_cut_loop,
            use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
            use_cycle_discretized_mccormick_cut_loop=use_cycle_discretized_mccormick_cut_loop,
            use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
        )
        if include_finite_domain_bnu_audit
        else None
    )
    theory_closure_status = "NOT_FULL_KOCUK_LUO_SYMBOLIC_CLOSURE"
    return RingBendersPSTResult(
        status="PARTIAL",
        architecture_status="BENDERS_LOOP",
        bnu_connection_status=bnu_connection_status,
        oracle_call_policy=oracle_call_policy,
        bnu_cuts_drive_master=bnu_cuts_drive_master,
        cglp_cuts_drive_master=cglp_cuts_drive_master,
        validated_fallback_cut_count=validated_fallback_cut_count,
        best_tap=incumbent_tap,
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
        dual_row_status=(
            "FINITE_DOMAIN_RAW_SYMBOLIC_MULTIPLIER_NODE_CUTS_NOT_FULL_KOCUK_LUO"
            if parametric_all_tap_rows
            else (
                (
                    "SELECTED_TAP_RAW_SYMBOLIC_MULTIPLIER_NODE_ROWS_WITH_"
                    "VALIDATED_INTEGER_FALLBACKS_NOT_FULL_KOCUK_LUO"
                )
                if use_selected_tap_raw_symbolic_node_rows
                and validated_fallback_cut_count > 0
                else (
                    (
                        "SELECTED_TAP_RAW_SYMBOLIC_MULTIPLIER_NODE_ROWS_WITH_"
                        "COMPLEMENT_FLOOR_NOT_FULL_KOCUK_LUO"
                    )
                    if use_selected_tap_raw_symbolic_node_rows
                    and complement_floor_cut_count > 0
                    else (
                        "SELECTED_TAP_RAW_SYMBOLIC_MULTIPLIER_NODE_ROWS_NOT_FULL_KOCUK_LUO"
                        if use_selected_tap_raw_symbolic_node_rows
                        else "AUDITED_SOCP_DUAL_ROWS_PLUS_RAW_PST_SYMBOLIC_CANDIDATES_NOT_FULL_PARAMETRIC"
                    )
                )
            )
        ),
        iterations=iterations,
        cuts=cuts,
        oracles=oracles,
        finite_domain_bnu_audit=finite_domain_bnu_audit,
    )
