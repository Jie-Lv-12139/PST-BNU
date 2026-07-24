from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Sequence

from .luo_mehrotra_decomposition import ScenarioNodeCut
from .matpower_cglp import (
    MatpowerCGLPResult,
    product_simplex_region,
    solve_matpower_local_cglp,
)
from .matpower_leaf_parametric import (
    MatpowerLeafParametricBundle,
    MatpowerLeafParametricCut,
    _leaf_parametric_first_stage_region,
)
from .matpower_network import MatpowerPSTCase
from .matpower_perspective import (
    MatpowerPerspectiveRecourseCut,
    solve_matpower_perspective_reference_cuts,
)
from .matpower_perspective_dual_selection import (
    MatpowerConicReferenceSelection,
)
from .matpower_perspective_solver import (
    PerspectiveSolverFailure,
    PerspectiveTimeLimit,
    PerspectiveUserLimit,
    normalise_perspective_time_limit,
)
from .parametric_obbt import ParametricOBBTCut


@dataclass(frozen=True)
class MatpowerOptimalLeafSeparationCertificate:
    leaf_id: int
    active_at_challenger: bool
    optimized_at_challenger: bool
    selected_cut: MatpowerPerspectiveRecourseCut
    selection: MatpowerConicReferenceSelection | None
    certified_support: float | None
    support_upper_bound: float | None
    support_optimality_gap: float | None
    stationarity_residual: float
    cone_residual: float
    source_weak_duality_residual: float
    fallback_or_recovery_used: bool


@dataclass(frozen=True)
class MatpowerOptimalCutSeparationResult:
    status: str
    scenario: str
    y_challenger: tuple[float, ...]
    source_tap_vector: tuple[int, ...]
    production_cglp: MatpowerCGLPResult | None
    cglp: MatpowerCGLPResult | None
    leaf_certificates: tuple[
        MatpowerOptimalLeafSeparationCertificate, ...
    ]
    active_leaf_ids: tuple[int, ...]
    production_support: float | None
    optimized_cglp_support: float | None
    certified_support_lower_bound: float | None
    support_upper_bound: float | None
    certified_lift_lower_bound: float | None
    certified_lift_upper_bound: float | None
    current_master_envelope: float | None
    post_separation_envelope_lower_bound: float | None
    certified_master_lift_lower_bound: float | None
    certified_master_lift_upper_bound: float | None
    master_envelope_non_decrease: bool
    absolute_optimality_gap: float | None
    relative_optimality_gap: float | None
    extreme_point_identity_residual: float | None
    max_stationarity_residual: float
    max_cone_residual: float
    max_source_weak_duality_residual: float
    max_cglp_residual: float
    globally_valid_all_y: bool
    joint_layered_equivalence_applies: bool
    fallback_or_recovery_count: int
    wall_seconds: float
    failure_reason: str | None = None

    @property
    def success(self) -> bool:
        return self.status == "PASS"


def solve_matpower_optimal_partition_separation(
    study: MatpowerPSTCase,
    tap_vector: Sequence[int],
    bundle: MatpowerLeafParametricBundle,
    y_challenger: Sequence[float],
    *,
    scenario: str,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    objective_tolerance: float = 1e-5,
    feasibility_tolerance: float = 1e-7,
    optimality_absolute_tolerance: float = 1e-4,
    optimality_relative_tolerance: float = 1e-5,
    current_master_envelope: float | None = None,
    max_wall_seconds: float | None = None,
) -> MatpowerOptimalCutSeparationResult:
    """Certify maximum support in the inherited leaf-dual/CGLP family.

    This oracle is defined only at a pure point of the product of selector
    simplices.  At such an extreme point, the ordinary disjunctive CGLP value
    is the minimum node-row value over exactly the leaf regions containing the
    challenger.  Since every leaf has its own independent parameterized SOCP
    dual feasible set, maximizing each active leaf row independently and then
    solving the ordinary CGLP is equivalent to the joint conic/LP separation.

    No tap-vector Cartesian product is formed.  No selector heuristic,
    source-face restriction, fallback, recovery row, or penalty tuning is
    accepted.  Inactive leaves retain their already certified baseline rows;
    the extreme-point identity proves that their row choice cannot change
    support at the challenger.
    """
    start = time.perf_counter()
    if not bundle.complete:
        raise ValueError(
            "optimal partition separation requires a complete PASS bundle"
        )
    if any(not record.partition_bounds for record in bundle.cuts):
        raise ValueError(
            "optimal partition separation requires persisted leaf bounds"
        )
    challenger = _pure_product_simplex_point(
        y_challenger,
        study.selector_layout.block_sizes,
    )
    taps = study.validate_tap_vector(tap_vector)
    anchor = study.selector_layout.encode(taps)
    wall_limit = normalise_perspective_time_limit(max_wall_seconds)
    deadline = None if wall_limit is None else start + wall_limit
    base_region = product_simplex_region(
        study.selector_layout.block_sizes
    )
    regions = tuple(
        _leaf_parametric_first_stage_region(base_region, record)
        for record in bundle.cuts
    )
    active_flags = tuple(
        region.contains(challenger, tolerance=feasibility_tolerance)
        for region in regions
    )
    active_leaf_ids = tuple(
        record.leaf_id
        for record, active in zip(bundle.cuts, active_flags)
        if active
    )
    if not active_leaf_ids:
        return _failure_result(
            start=start,
            scenario=scenario,
            challenger=challenger,
            taps=taps,
            active_leaf_ids=(),
            reason="no_leaf_region_contains_pure_challenger",
        )

    production_node_cuts = tuple(
        ScenarioNodeCut(
            leaf_id=f"{scenario}_leaf_{record.leaf_id}",
            coefficients=record.cut.coefficients,
            constant=record.cut.constant,
        )
        for record in bundle.cuts
    )
    try:
        production_cglp = solve_matpower_local_cglp(
            scenario=f"{scenario}_production",
            y_current=challenger,
            node_cuts=production_node_cuts,
            node_regions=regions,
        )
    except ValueError as exc:
        return _failure_result(
            start=start,
            scenario=scenario,
            challenger=challenger,
            taps=taps,
            active_leaf_ids=active_leaf_ids,
            reason=f"production_cglp_failure:{exc}",
        )
    production_support = production_cglp.scenario_cut.value(challenger)
    envelope = (
        production_support
        if current_master_envelope is None
        else _finite_value(
            current_master_envelope,
            "current master envelope",
        )
    )

    certificates: list[MatpowerOptimalLeafSeparationCertificate] = []
    selected_cuts: list[MatpowerPerspectiveRecourseCut] = []
    failure_reason = None
    for record, active in zip(bundle.cuts, active_flags):
        if not active:
            selected_cuts.append(record.cut)
            certificates.append(
                MatpowerOptimalLeafSeparationCertificate(
                    leaf_id=record.leaf_id,
                    active_at_challenger=False,
                    optimized_at_challenger=False,
                    selected_cut=record.cut,
                    selection=None,
                    certified_support=None,
                    support_upper_bound=None,
                    support_optimality_gap=None,
                    stationarity_residual=0.0,
                    cone_residual=0.0,
                    source_weak_duality_residual=0.0,
                    fallback_or_recovery_used=False,
                )
            )
            continue

        remaining = (
            None
            if deadline is None
            else deadline - time.perf_counter()
        )
        if remaining is not None and remaining <= 0.0:
            failure_reason = "time_limit"
            break
        active_pobbt = tuple(parametric_obbt_cuts)
        if record.local_parametric_obbt is not None:
            active_pobbt += record.local_parametric_obbt.cuts
        try:
            reference_bundle = solve_matpower_perspective_reference_cuts(
                study,
                anchor,
                (("certified_optimal_challenger", challenger),),
                bounds=dict(record.partition_bounds),
                parametric_obbt_cuts=active_pobbt,
                cycle_mccormick_cuts=record.cycle_mccormick_cuts,
                cycle_sdp_cuts=record.cycle_sdp_cuts,
                objective_tolerance=objective_tolerance,
                feasibility_tolerance=feasibility_tolerance,
                reference_linf_weight=0.0,
                selection_order="reference_dual_feasible",
                artificial_penalty=(
                    record.cut.artificial_penalty
                    if record.cut.artificial_penalty > 0.0
                    else None
                ),
                time_limit_seconds=remaining,
                numerical_profile=record.cut.numerical_profile,
            )[0]
        except PerspectiveTimeLimit:
            failure_reason = "time_limit"
            break
        except (PerspectiveUserLimit, PerspectiveSolverFailure) as exc:
            failure_reason = (
                f"leaf_{record.leaf_id}_solver_failure:"
                f"{type(exc).__name__}"
            )
            break

        selection = reference_bundle.selection
        selected = reference_bundle.selected_cut
        fallback_used = bool(
            selection.secondary_objective_fallback
            or selection.fallback_recovery_attempted
            or selection.fallback_recovery_succeeded
        )
        required_values = (
            selection.reference_first_support_upper_bound,
            selection.reference_first_support_solver_gap,
            selection.certified_reference_support,
            selection.stationarity_residual,
            selection.cone_residual,
            selection.raw_anchor_support,
        )
        if (
            selected is None
            or not selection.success
            or selection.selection_order != "reference_dual_feasible"
            or fallback_used
            or any(value is None for value in required_values)
        ):
            failure_reason = (
                f"leaf_{record.leaf_id}_uncertified_optimal_selection:"
                f"{selection.failure_reason or 'missing_certificate'}"
                f"[status={selection.reference_first_solver_status},"
                f"gap={selection.reference_first_objective_gap},"
                f"primal_residual="
                f"{selection.reference_first_primal_residual},"
                f"dual_residual={selection.reference_first_dual_residual}]"
            )
            break
        assert selection.certified_reference_support is not None
        assert selection.reference_first_support_upper_bound is not None
        assert selection.stationarity_residual is not None
        assert selection.cone_residual is not None
        assert selection.raw_anchor_support is not None
        certified_support = selected.value(challenger)
        source_weak_duality_residual = max(
            0.0,
            selection.raw_anchor_support
            - reference_bundle.baseline_cut.primal_objective,
        )
        upper_bound = max(
            certified_support,
            selection.reference_first_support_upper_bound,
        )
        certificates.append(
            MatpowerOptimalLeafSeparationCertificate(
                leaf_id=record.leaf_id,
                active_at_challenger=True,
                optimized_at_challenger=True,
                selected_cut=selected,
                selection=selection,
                certified_support=certified_support,
                support_upper_bound=upper_bound,
                support_optimality_gap=max(
                    0.0,
                    upper_bound - certified_support,
                ),
                stationarity_residual=float(
                    selection.stationarity_residual
                ),
                cone_residual=float(selection.cone_residual),
                source_weak_duality_residual=(
                    source_weak_duality_residual
                ),
                fallback_or_recovery_used=False,
            )
        )
        selected_cuts.append(selected)

    if failure_reason is not None:
        return _failure_result(
            start=start,
            scenario=scenario,
            challenger=challenger,
            taps=taps,
            active_leaf_ids=active_leaf_ids,
            certificates=tuple(certificates),
            production_cglp=production_cglp,
            production_support=production_support,
            current_master_envelope=envelope,
            reason=failure_reason,
        )

    node_cuts = tuple(
        ScenarioNodeCut(
            leaf_id=f"{scenario}_leaf_{record.leaf_id}",
            coefficients=cut.coefficients,
            constant=cut.constant,
        )
        for record, cut in zip(bundle.cuts, selected_cuts)
    )
    try:
        cglp = solve_matpower_local_cglp(
            scenario=scenario,
            y_current=challenger,
            node_cuts=node_cuts,
            node_regions=regions,
        )
    except ValueError as exc:
        return _failure_result(
            start=start,
            scenario=scenario,
            challenger=challenger,
            taps=taps,
            active_leaf_ids=active_leaf_ids,
            certificates=tuple(certificates),
            production_cglp=production_cglp,
            production_support=production_support,
            current_master_envelope=envelope,
            reason=f"cglp_failure:{exc}",
        )

    active_certificates = tuple(
        certificate
        for certificate in certificates
        if certificate.active_at_challenger
    )
    certified_leaf_minimum = min(
        float(certificate.certified_support)
        for certificate in active_certificates
        if certificate.certified_support is not None
    )
    upper_bound = min(
        float(certificate.support_upper_bound)
        for certificate in active_certificates
        if certificate.support_upper_bound is not None
    )
    optimized_support = cglp.scenario_cut.value(challenger)
    # The production CGLP row is itself a certified feasible member of the
    # same family.  Retaining it alongside the newly optimized row is part of
    # the ablation and gives the strongest available certified lower bound.
    lower_bound = max(production_support, optimized_support)
    identity_residual = abs(
        optimized_support - certified_leaf_minimum
    )
    bound_order_residual = max(0.0, lower_bound - upper_bound)
    absolute_gap = max(0.0, upper_bound - lower_bound)
    lift_lower = lower_bound - production_support
    lift_upper = upper_bound - production_support
    post_envelope_lower = max(envelope, lower_bound)
    master_lift_lower = lower_bound - envelope
    master_lift_upper = upper_bound - envelope
    scale = max(1.0, abs(lower_bound), abs(upper_bound))
    relative_gap = absolute_gap / scale
    max_stationarity = max(
        certificate.stationarity_residual
        for certificate in active_certificates
    )
    max_cone = max(
        certificate.cone_residual
        for certificate in active_certificates
    )
    max_weak_duality = max(
        certificate.source_weak_duality_residual
        for certificate in active_certificates
    )
    fallback_count = sum(
        certificate.fallback_or_recovery_used
        for certificate in certificates
    )
    residual_limit = max(1e-7, 10.0 * feasibility_tolerance)
    optimality_limit = max(
        optimality_absolute_tolerance,
        optimality_relative_tolerance * scale,
    )
    global_validity = bool(
        fallback_count == 0
        and max_stationarity <= residual_limit
        and max_cone <= residual_limit
        and max_weak_duality <= residual_limit
        and cglp.max_certificate_residual <= residual_limit
    )
    equivalence_residual_limit = max(
        optimality_absolute_tolerance,
        10.0 * feasibility_tolerance * scale,
    )
    equivalence_applies = bool(
        identity_residual <= equivalence_residual_limit
        and bound_order_residual <= equivalence_residual_limit
    )
    status = (
        "PASS"
        if global_validity
        and equivalence_applies
        and absolute_gap <= optimality_limit
        else "PARTIAL_NUMERICAL_BLOCKER"
    )
    reason = None
    if status != "PASS":
        if not global_validity:
            reason = "numerical_validity_certificate_failed"
        elif not equivalence_applies:
            reason = "extreme_point_cglp_identity_failed"
        else:
            reason = "optimality_gap_above_registered_tolerance"
    return MatpowerOptimalCutSeparationResult(
        status=status,
        scenario=scenario,
        y_challenger=challenger,
        source_tap_vector=taps,
        production_cglp=production_cglp,
        cglp=cglp,
        leaf_certificates=tuple(certificates),
        active_leaf_ids=active_leaf_ids,
        production_support=production_support,
        optimized_cglp_support=optimized_support,
        certified_support_lower_bound=lower_bound,
        support_upper_bound=upper_bound,
        certified_lift_lower_bound=lift_lower,
        certified_lift_upper_bound=lift_upper,
        current_master_envelope=envelope,
        post_separation_envelope_lower_bound=post_envelope_lower,
        certified_master_lift_lower_bound=master_lift_lower,
        certified_master_lift_upper_bound=master_lift_upper,
        master_envelope_non_decrease=(
            post_envelope_lower + optimality_absolute_tolerance
            >= envelope
        ),
        absolute_optimality_gap=absolute_gap,
        relative_optimality_gap=relative_gap,
        extreme_point_identity_residual=identity_residual,
        max_stationarity_residual=max_stationarity,
        max_cone_residual=max_cone,
        max_source_weak_duality_residual=max_weak_duality,
        max_cglp_residual=cglp.max_certificate_residual,
        globally_valid_all_y=global_validity,
        joint_layered_equivalence_applies=equivalence_applies,
        fallback_or_recovery_count=fallback_count,
        wall_seconds=time.perf_counter() - start,
        failure_reason=reason,
    )


def _pure_product_simplex_point(values, block_sizes):
    point = tuple(float(value) for value in values)
    sizes = tuple(int(size) for size in block_sizes)
    if not sizes or len(point) != sum(sizes):
        raise ValueError(
            "challenger width must match product-simplex blocks"
        )
    offset = 0
    for size in sizes:
        block = point[offset : offset + size]
        one_count = sum(abs(value - 1.0) <= 1e-9 for value in block)
        zero_count = sum(abs(value) <= 1e-9 for value in block)
        if one_count != 1 or zero_count != size - 1:
            raise ValueError(
                "certified layered separation requires a pure "
                "product-simplex challenger"
            )
        offset += size
    return point


def _failure_result(
    *,
    start,
    scenario,
    challenger,
    taps,
    active_leaf_ids,
    reason,
    certificates=(),
    production_cglp=None,
    production_support=None,
    current_master_envelope=None,
):
    fallback_count = sum(
        certificate.fallback_or_recovery_used
        for certificate in certificates
    )
    return MatpowerOptimalCutSeparationResult(
        status="PARTIAL_NUMERICAL_BLOCKER",
        scenario=scenario,
        y_challenger=tuple(challenger),
        source_tap_vector=tuple(taps),
        production_cglp=production_cglp,
        cglp=None,
        leaf_certificates=tuple(certificates),
        active_leaf_ids=tuple(active_leaf_ids),
        production_support=production_support,
        optimized_cglp_support=None,
        certified_support_lower_bound=None,
        support_upper_bound=None,
        certified_lift_lower_bound=None,
        certified_lift_upper_bound=None,
        current_master_envelope=current_master_envelope,
        post_separation_envelope_lower_bound=(
            current_master_envelope
        ),
        certified_master_lift_lower_bound=None,
        certified_master_lift_upper_bound=None,
        master_envelope_non_decrease=True,
        absolute_optimality_gap=None,
        relative_optimality_gap=None,
        extreme_point_identity_residual=None,
        max_stationarity_residual=max(
            (
                certificate.stationarity_residual
                for certificate in certificates
            ),
            default=float("inf"),
        ),
        max_cone_residual=max(
            (
                certificate.cone_residual
                for certificate in certificates
            ),
            default=float("inf"),
        ),
        max_source_weak_duality_residual=max(
            (
                certificate.source_weak_duality_residual
                for certificate in certificates
            ),
            default=float("inf"),
        ),
        max_cglp_residual=float("inf"),
        globally_valid_all_y=False,
        joint_layered_equivalence_applies=False,
        fallback_or_recovery_count=fallback_count,
        wall_seconds=time.perf_counter() - start,
        failure_reason=reason,
    )


def _finite_value(value, label):
    if isinstance(value, bool):
        raise ValueError(f"{label} must be finite")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{label} must be finite") from exc
    if not math.isfinite(result):
        raise ValueError(f"{label} must be finite")
    return result
