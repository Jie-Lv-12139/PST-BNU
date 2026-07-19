from __future__ import annotations

import json
import itertools
import math
from dataclasses import asdict, dataclass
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


@dataclass(frozen=True)
class MatpowerMatchedCutFamilyTransferEntry:
    target_tap_vector: tuple[int, ...]
    base_master_value: float
    partition_baseline_value: float
    pareto_envelope_value: float
    fractional_envelope_value: float
    full_envelope_value: float
    partition_baseline_lift: float
    pareto_lift: float
    fractional_lift: float
    full_lift: float
    truth_objective: float
    max_truth_violation: float
    touched_by_full_method: bool


@dataclass(frozen=True)
class MatpowerMatchedCutFamilyTransferMatrix:
    status: str
    algorithm_status: str
    termination_reason: str
    strict_luo_status: str
    integrated_kocuk_luo_status: str
    branching_certificate_required: bool
    branching_certificate_status: str
    branching_certificate_solved_nodes: int
    branching_certificate_runtime_seconds: float
    selected_tap_ac_checks_required: bool
    selected_tap_ac_status: str
    selected_tap_ac_balance_residual: float | None
    selected_tap_ac_limit_violation: float | None
    unvisited_strength_status: str
    pareto_contribution_status: str
    hybrid_status: str
    reference_family: str
    case: str
    dataset_version: str
    source_sha256: str
    pst_branch_indices: tuple[int, ...]
    tap_domains: tuple[tuple[int, ...], ...]
    tap_cost: float
    source_tap_vector: tuple[int, ...]
    best_tap_vector: tuple[int, ...]
    truth_best_tap_vector: tuple[int, ...]
    truth_best_objective: float
    lower_bound: float
    upper_bound: float
    relative_gap: float
    matches_independent_truth: bool
    entries: tuple[MatpowerMatchedCutFamilyTransferEntry, ...]
    base_cut_count: int
    partition_baseline_cut_count: int
    pareto_cut_count: int
    fractional_cut_count: int
    unvisited_target_count: int
    pareto_positive_unvisited_count: int
    fractional_positive_unvisited_count: int
    full_positive_unvisited_count: int
    max_truth_violation: float
    full_oracle_distinct_tap_count: int
    full_oracle_fraction: float
    evaluated_tap_vectors: tuple[tuple[int, ...], ...]
    partition_reference_tap_vectors: tuple[tuple[int, ...], ...]
    iteration_tap_vectors: tuple[tuple[int, ...], ...]
    iteration_lower_bounds: tuple[float, ...]
    iteration_upper_bounds: tuple[float, ...]
    partition_reference_round_count: int
    partition_reference_distinct_tap_count: int
    full_oracle_and_reference_distinct_tap_count: int
    full_oracle_and_reference_tap_fraction: float
    perspective_anchor_interaction_order: int
    fractional_reanchor_interaction_order: int
    perspective_anchor_count: int
    parametric_obbt_cut_count: int
    perspective_obbt_solver_failure_count: int
    perspective_obbt_time_limit_count: int
    wall_seconds: float
    max_combined_touch_fraction: float | None
    require_nonzero_truth_best: bool
    partition_reference_failure_count: int
    partition_reference_selection_failure_count: int
    partition_reference_selection_fallback_count: int
    partition_reference_failure_reasons: tuple[str, ...]
    partition_reference_selection_failure_reasons: tuple[str, ...]
    partition_reference_selection_fallback_reasons: tuple[str, ...]
    active_path_materialized_tap_vectors: bool
    active_path_uses_exhaustive_truth: bool

    def to_record(self) -> dict[str, object]:
        return {
            **asdict(self),
            "source_tap_vector": list(self.source_tap_vector),
            "best_tap_vector": list(self.best_tap_vector),
            "truth_best_tap_vector": list(self.truth_best_tap_vector),
            "pst_branch_indices": list(self.pst_branch_indices),
            "tap_domains": [list(domain) for domain in self.tap_domains],
            "entries": [
                {
                    **asdict(entry),
                    "target_tap_vector": list(entry.target_tap_vector),
                }
                for entry in self.entries
            ],
        }

    def to_json(self) -> str:
        return json.dumps(
            self.to_record(),
            allow_nan=False,
            indent=2,
            sort_keys=True,
        ) + "\n"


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


def build_matpower_matched_cut_family_transfer_matrix(
    study: MatpowerPSTCase,
    full_result,
    target_tap_vectors: Sequence[Sequence[int]],
    *,
    truth_objectives: Sequence[tuple[Sequence[int], float]],
    validity_tolerance: float = 1e-4,
    strength_tolerance: float = 1e-6,
    max_combined_touch_fraction: float | None = None,
    require_nonzero_truth_best: bool = False,
    require_branching_certificate: bool = False,
    require_selected_tap_ac_checks: bool = False,
) -> MatpowerMatchedCutFamilyTransferMatrix:
    """Compare nested transfer families from one immutable full-method run."""
    targets = tuple(
        study.validate_tap_vector(target) for target in target_tap_vectors
    )
    if (
        not targets
        or len(frozenset(targets)) != len(targets)
        or len(targets) != study.tap_vector_count
    ):
        raise ValueError(
            "matched cut-family targets must equal the unique full B1 domain"
        )
    validity = float(validity_tolerance)
    strength = float(strength_tolerance)
    if (
        not math.isfinite(validity)
        or validity < 0.0
        or not math.isfinite(strength)
        or strength < 0.0
    ):
        raise ValueError("matched cut-family tolerances must be nonnegative")
    if max_combined_touch_fraction is None:
        touch_limit = None
    else:
        touch_limit = float(max_combined_touch_fraction)
        if not math.isfinite(touch_limit) or not 0.0 < touch_limit <= 1.0:
            raise ValueError(
                "matched cut-family touch fraction must be in (0, 1]"
            )
    if not isinstance(require_nonzero_truth_best, bool):
        raise ValueError("nonzero truth-best requirement must be boolean")
    if not isinstance(require_branching_certificate, bool):
        raise ValueError("branching-certificate requirement must be boolean")
    if not isinstance(require_selected_tap_ac_checks, bool):
        raise ValueError("selected-tap AC-check requirement must be boolean")
    truth = _truth_map(study, truth_objectives)
    if frozenset(truth) != frozenset(targets):
        raise ValueError("matched cut-family truth must cover the full domain")
    if getattr(full_result, "partition_transfer_mode", None) != "full":
        raise ValueError("matched cut-family matrix requires a full-mode result")
    width = study.selector_layout.width
    cuts = tuple(full_result.cuts)
    for cut in cuts:
        _validate_cut_width(cut, width)
    baseline_cuts = tuple(
        cut
        for cut in cuts
        if cut.source == "luo_bnu_cglp_m_partition_reference_baseline"
    )
    pareto_cuts = tuple(
        cut
        for cut in cuts
        if "partition_source_anchor" in cut.source
        or "partition_dual_feasible_" in cut.source
    )
    fractional_cuts = tuple(
        cut
        for cut in cuts
        if "reanchored_baseline" in cut.source
        and (
            "partition_core" in cut.source
            or "partition_block_face" in cut.source
        )
    )
    source_tap = (
        tuple(full_result.evaluated_tap_vectors[0])
        if full_result.evaluated_tap_vectors else ()
    )
    if not source_tap:
        raise ValueError("matched cut-family matrix requires a source oracle")
    transfer_ids = frozenset(
        id(cut) for cut in baseline_cuts + pareto_cuts + fractional_cuts
    )
    base_cuts = tuple(
        cut
        for cut in cuts
        if id(cut) not in transfer_ids
        and (
            cut.selected_tap_vector is None
            or tuple(cut.selected_tap_vector) == source_tap
        )
    )
    if not base_cuts:
        raise ValueError("matched cut-family matrix requires base master cuts")
    touched = frozenset(full_result.evaluated_tap_vectors) | frozenset(
        full_result.partition_reference_tap_vectors
    )
    entries = ()
    violations = ()
    for target in targets:
        y_target = study.selector_layout.encode(target)
        base_value = max(cut.value(y_target) for cut in base_cuts)
        baseline_value = max(
            (base_value,)
            + tuple(cut.value(y_target) for cut in baseline_cuts)
        )
        pareto_value = max(
            (base_value,)
            + tuple(cut.value(y_target) for cut in pareto_cuts)
        )
        fractional_value = max(
            (base_value,)
            + tuple(cut.value(y_target) for cut in fractional_cuts)
        )
        full_value = max(
            baseline_value,
            pareto_value,
            fractional_value,
        )
        truth_value = truth[target]
        violation = max(
            0.0,
            max(
                base_value,
                baseline_value,
                pareto_value,
                fractional_value,
                full_value,
            ) - truth_value,
        )
        violations += (violation,)
        entries += (MatpowerMatchedCutFamilyTransferEntry(
            target_tap_vector=target,
            base_master_value=base_value,
            partition_baseline_value=baseline_value,
            pareto_envelope_value=pareto_value,
            fractional_envelope_value=fractional_value,
            full_envelope_value=full_value,
            partition_baseline_lift=baseline_value - base_value,
            pareto_lift=pareto_value - base_value,
            fractional_lift=fractional_value - base_value,
            full_lift=full_value - base_value,
            truth_objective=truth_value,
            max_truth_violation=violation,
            touched_by_full_method=target in touched,
        ),)
    unvisited = tuple(entry for entry in entries if not entry.touched_by_full_method)
    pareto_positive = sum(entry.pareto_lift > strength for entry in unvisited)
    fractional_positive = sum(
        entry.fractional_lift > strength for entry in unvisited
    )
    full_positive = sum(entry.full_lift > strength for entry in unvisited)
    fractional_reanchor_order = int(
        getattr(
            full_result,
            "partition_fractional_reanchor_interaction_order",
            1,
        )
    )
    expected_fractional_cut_count = _factorized_fractional_reference_count(
        study.selector_layout.block_sizes,
        fractional_reanchor_order,
    )
    family_complete = (
        len(baseline_cuts) > 0
        and len(pareto_cuts) >= 1
        and len(fractional_cuts) == expected_fractional_cut_count
    )
    max_violation = max(violations, default=math.inf)
    truth_best_entry = min(entries, key=lambda entry: entry.truth_objective)
    truth_best_tap = truth_best_entry.target_tap_vector
    truth_best_objective = truth_best_entry.truth_objective
    best_tap = study.validate_tap_vector(full_result.best_tap_vector)
    matches_truth = (
        truth[best_tap] <= truth_best_objective + validity
        and abs(float(full_result.upper_bound) - truth_best_objective)
        <= validity
    )
    full_oracle_count = len(frozenset(full_result.evaluated_tap_vectors))
    full_oracle_fraction = full_oracle_count / len(targets)
    evaluated_taps = tuple(
        tuple(tap) for tap in full_result.evaluated_tap_vectors
    )
    reference_taps = tuple(
        tuple(tap) for tap in full_result.partition_reference_tap_vectors
    )
    result_iterations = tuple(getattr(full_result, "iterations", ()))
    iteration_taps = tuple(
        tuple(iteration.selected_tap_vector)
        for iteration in result_iterations
    )
    iteration_lower_bounds = tuple(
        float(iteration.master_lower_bound)
        for iteration in result_iterations
    )
    iteration_upper_bounds = tuple(
        float(iteration.incumbent_upper_bound)
        for iteration in result_iterations
    )
    reference_round_count = int(
        getattr(full_result, "partition_reference_round_count", 0)
    )
    reference_distinct_count = int(
        getattr(
            full_result,
            "partition_reference_distinct_tap_count",
            len(frozenset(full_result.partition_reference_tap_vectors)),
        )
    )
    combined_distinct_count = int(
        getattr(
            full_result,
            "full_oracle_and_reference_distinct_tap_count",
            len(touched),
        )
    )
    combined_tap_fraction = float(
        getattr(
            full_result,
            "full_oracle_and_reference_tap_fraction",
            combined_distinct_count / len(targets),
        )
    )
    anchor_interaction_order = int(
        getattr(full_result, "perspective_anchor_interaction_order", 1)
    )
    perspective_anchor_count = int(
        getattr(full_result, "perspective_anchor_count", 0)
    )
    parametric_obbt_cut_count = int(
        getattr(full_result, "parametric_obbt_cut_count", 0)
    )
    perspective_obbt_failures = int(
        getattr(full_result, "perspective_obbt_solver_failure_count", 0)
    )
    perspective_obbt_time_limits = int(
        getattr(full_result, "perspective_obbt_time_limit_count", 0)
    )
    touch_gate_passed = (
        touch_limit is None or combined_tap_fraction <= touch_limit + 1e-12
    )
    nonzero_gate_passed = (
        not require_nonzero_truth_best
        or any(value != 0 for value in truth_best_tap)
    )
    branching_status = str(
        getattr(full_result, "branching_certificate_status", "NOT_APPLICABLE")
    )
    branching_gate_passed = (
        not require_branching_certificate or branching_status == "PASS"
    )
    selected_ac_status, selected_ac_residual, selected_ac_violation = (
        _selected_tap_ac_audit(full_result, best_tap)
    )
    selected_ac_gate_passed = (
        not require_selected_tap_ac_checks or selected_ac_status == "PASS"
    )
    reference_failures = int(full_result.partition_reference_failure_count)
    selection_failures = int(
        full_result.partition_reference_selection_failure_count
    )
    selection_fallbacks = int(
        full_result.partition_reference_selection_fallback_count
    )
    reference_failure_reasons = tuple(
        getattr(full_result, "partition_reference_failure_reasons", ())
    )
    selection_failure_reasons = tuple(
        getattr(
            full_result,
            "partition_reference_selection_failure_reasons",
            (),
        )
    )
    selection_fallback_reasons = tuple(
        getattr(
            full_result,
            "partition_reference_selection_fallback_reasons",
            (),
        )
    )
    certificate_status = (
        "PASS"
        if getattr(full_result, "status", None) == "PASS"
        and getattr(full_result, "strict_luo_status", None) == "PASS"
        and getattr(full_result, "integrated_kocuk_luo_status", None) == "PASS"
        and family_complete
        and max_violation <= validity
        and matches_truth
        and reference_failures == 0
        and selection_failures == 0
        and selection_fallbacks == 0
        and perspective_obbt_failures == 0
        and perspective_obbt_time_limits == 0
        and touch_gate_passed
        and abs(study.tap_cost(source_tap)) <= validity
        and nonzero_gate_passed
        and branching_gate_passed
        and selected_ac_gate_passed
        and not full_result.active_path_materialized_tap_vectors
        and not full_result.active_path_uses_exhaustive_truth
        else "PARTIAL"
    )
    strength_status = (
        "PASS"
        if unvisited
        and fractional_positive == len(unvisited)
        and full_positive == len(unvisited)
        else "PARTIAL"
    )
    pareto_status = (
        "PASS"
        if pareto_positive > 0
        else "NO_MEASURABLE_UNVISITED_LIFT"
    )
    return MatpowerMatchedCutFamilyTransferMatrix(
        status=certificate_status,
        algorithm_status=full_result.status,
        termination_reason=full_result.termination_reason,
        strict_luo_status=full_result.strict_luo_status,
        integrated_kocuk_luo_status=(
            full_result.integrated_kocuk_luo_status
        ),
        branching_certificate_required=require_branching_certificate,
        branching_certificate_status=branching_status,
        branching_certificate_solved_nodes=int(
            getattr(full_result, "branching_certificate_solved_nodes", 0)
        ),
        branching_certificate_runtime_seconds=float(
            getattr(full_result, "certificate_runtime_seconds", 0.0)
        ),
        selected_tap_ac_checks_required=require_selected_tap_ac_checks,
        selected_tap_ac_status=selected_ac_status,
        selected_tap_ac_balance_residual=selected_ac_residual,
        selected_tap_ac_limit_violation=selected_ac_violation,
        unvisited_strength_status=strength_status,
        pareto_contribution_status=pareto_status,
        hybrid_status="NOT_RUN_THEORY_PURITY",
        reference_family="NATIVE_SOCP_DUAL_FEASIBLE_CURRENT_AND_CORE",
        case=study.network.name,
        dataset_version=study.network.dataset_version,
        source_sha256=study.network.source_sha256,
        pst_branch_indices=tuple(
            device.branch_index for device in study.pst_devices
        ),
        tap_domains=tuple(
            tuple(device.tap_values) for device in study.pst_devices
        ),
        tap_cost=study.tap_cost(source_tap),
        source_tap_vector=source_tap,
        best_tap_vector=best_tap,
        truth_best_tap_vector=truth_best_tap,
        truth_best_objective=truth_best_objective,
        lower_bound=float(full_result.lower_bound),
        upper_bound=float(full_result.upper_bound),
        relative_gap=float(full_result.relative_gap),
        matches_independent_truth=matches_truth,
        entries=entries,
        base_cut_count=len(base_cuts),
        partition_baseline_cut_count=len(baseline_cuts),
        pareto_cut_count=len(pareto_cuts),
        fractional_cut_count=len(fractional_cuts),
        unvisited_target_count=len(unvisited),
        pareto_positive_unvisited_count=pareto_positive,
        fractional_positive_unvisited_count=fractional_positive,
        full_positive_unvisited_count=full_positive,
        max_truth_violation=max_violation,
        full_oracle_distinct_tap_count=full_oracle_count,
        full_oracle_fraction=full_oracle_fraction,
        evaluated_tap_vectors=evaluated_taps,
        partition_reference_tap_vectors=reference_taps,
        iteration_tap_vectors=iteration_taps,
        iteration_lower_bounds=iteration_lower_bounds,
        iteration_upper_bounds=iteration_upper_bounds,
        partition_reference_round_count=reference_round_count,
        partition_reference_distinct_tap_count=reference_distinct_count,
        full_oracle_and_reference_distinct_tap_count=combined_distinct_count,
        full_oracle_and_reference_tap_fraction=combined_tap_fraction,
        perspective_anchor_interaction_order=anchor_interaction_order,
        fractional_reanchor_interaction_order=(
            fractional_reanchor_order
        ),
        perspective_anchor_count=perspective_anchor_count,
        parametric_obbt_cut_count=parametric_obbt_cut_count,
        perspective_obbt_solver_failure_count=perspective_obbt_failures,
        perspective_obbt_time_limit_count=perspective_obbt_time_limits,
        wall_seconds=float(getattr(full_result, "wall_seconds", 0.0)),
        max_combined_touch_fraction=touch_limit,
        require_nonzero_truth_best=require_nonzero_truth_best,
        partition_reference_failure_count=reference_failures,
        partition_reference_selection_failure_count=selection_failures,
        partition_reference_selection_fallback_count=selection_fallbacks,
        partition_reference_failure_reasons=reference_failure_reasons,
        partition_reference_selection_failure_reasons=(
            selection_failure_reasons
        ),
        partition_reference_selection_fallback_reasons=(
            selection_fallback_reasons
        ),
        active_path_materialized_tap_vectors=(
            full_result.active_path_materialized_tap_vectors
        ),
        active_path_uses_exhaustive_truth=(
            full_result.active_path_uses_exhaustive_truth
        ),
    )


def _selected_tap_ac_audit(full_result, best_tap):
    selected_oracles = tuple(
        oracle
        for oracle in getattr(full_result, "oracles", ())
        if tuple(getattr(oracle, "tap_vector", ())) == tuple(best_tap)
    )
    if not selected_oracles:
        return "NOT_AUDITED", None, None
    physical_oracles = tuple(
        oracle
        for oracle in selected_oracles
        if math.isfinite(float(getattr(oracle, "upper_bound", math.inf)))
        and float(getattr(oracle, "ac_balance_residual", math.inf)) <= 1e-6
        and float(getattr(oracle, "ac_limit_violation", math.inf)) <= 1e-6
    )
    required_scenarios = max(1, int(getattr(full_result, "scenario_count", 1)))
    physical_scenarios = frozenset(
        str(getattr(oracle, "scenario_name", "scenario_0"))
        for oracle in physical_oracles
    )
    reported_oracles = physical_oracles or selected_oracles
    residuals = tuple(
        float(getattr(oracle, "ac_balance_residual", math.inf))
        for oracle in reported_oracles
    )
    violations = tuple(
        float(getattr(oracle, "ac_limit_violation", math.inf))
        for oracle in reported_oracles
    )
    finite_residuals = tuple(value for value in residuals if math.isfinite(value))
    finite_violations = tuple(
        value for value in violations if math.isfinite(value)
    )
    return (
        "PASS" if len(physical_scenarios) >= required_scenarios else "PARTIAL",
        max(finite_residuals) if finite_residuals else None,
        max(finite_violations) if finite_violations else None,
    )


def render_matpower_matched_cut_family_transfer_matrix(
    matrix: MatpowerMatchedCutFamilyTransferMatrix,
) -> str:
    lines = [
        "# Matched PST Cut-Family Transfer Matrix",
        "",
        f"Certificate status: {matrix.status}",
        "Spatial branching certificate required/status/nodes: "
        f"`{matrix.branching_certificate_required}/"
        f"{matrix.branching_certificate_status}/"
        f"{matrix.branching_certificate_solved_nodes}`",
        "Selected-tap AC required/status/residual/violation: "
        f"`{matrix.selected_tap_ac_checks_required}/"
        f"{matrix.selected_tap_ac_status}/"
        f"{matrix.selected_tap_ac_balance_residual}/"
        f"{matrix.selected_tap_ac_limit_violation}`",
        f"Unvisited strength status: {matrix.unvisited_strength_status}",
        "Native dual-core contribution: "
        f"{matrix.pareto_contribution_status}",
        f"Hybrid: {matrix.hybrid_status}",
        f"Reference family: `{matrix.reference_family}`",
        f"Case: `{matrix.case}`",
        f"PST branches: `{matrix.pst_branch_indices}`",
        f"Source tap: `{matrix.source_tap_vector}`",
        f"Selected/truth tap: `{matrix.best_tap_vector}` / "
        f"`{matrix.truth_best_tap_vector}`",
        f"LB/UB/truth: `{matrix.lower_bound:.9f}` / "
        f"`{matrix.upper_bound:.9f}` / `{matrix.truth_best_objective:.9f}`",
        f"Full-oracle visits: `{matrix.full_oracle_distinct_tap_count}/"
        f"{len(matrix.entries)}` "
        f"(`{100.0 * matrix.full_oracle_fraction:.1f}%`)",
        "Full-oracle plus reference touches: "
        f"`{matrix.full_oracle_and_reference_distinct_tap_count}/"
        f"{len(matrix.entries)}` "
        f"(`{100.0 * matrix.full_oracle_and_reference_tap_fraction:.1f}%`)",
        "Reference rounds/distinct taps: "
        f"`{matrix.partition_reference_round_count}/"
        f"{matrix.partition_reference_distinct_tap_count}`",
        f"Oracle taps: `{matrix.evaluated_tap_vectors}`",
        f"Reference taps: `{matrix.partition_reference_tap_vectors}`",
        "Perspective anchor order/count; pOBBT cuts/failures/time limits: "
        f"`{matrix.perspective_anchor_interaction_order}/"
        f"{matrix.perspective_anchor_count}; "
        f"{matrix.parametric_obbt_cut_count}/"
        f"{matrix.perspective_obbt_solver_failure_count}/"
        f"{matrix.perspective_obbt_time_limit_count}`",
        "Fractional reanchor order/count: "
        f"`{matrix.fractional_reanchor_interaction_order}/"
        f"{matrix.fractional_cut_count}`",
        f"Algorithm wall time: `{matrix.wall_seconds:.3f}s`",
        "Scale/nonzero gates: "
        f"`{matrix.max_combined_touch_fraction}/"
        f"{matrix.require_nonzero_truth_best}`",
        "Reference failures/selection failures/fallbacks: "
        f"`{matrix.partition_reference_failure_count}/"
        f"{matrix.partition_reference_selection_failure_count}/"
        f"{matrix.partition_reference_selection_fallback_count}`",
        "Reference failure reasons: "
        f"`{matrix.partition_reference_failure_reasons}`",
        "Selection failure/fallback reasons: "
        f"`{matrix.partition_reference_selection_failure_reasons}` / "
        f"`{matrix.partition_reference_selection_fallback_reasons}`",
        f"Maximum truth violation: `{matrix.max_truth_violation:.3e}`",
        "",
        "| Target | Base | Partition baseline | Dual core | Fractional | Full | "
        "Partition lift | Dual-core lift | Fractional lift | Full lift | Truth | "
        "Touched |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for entry in matrix.entries:
        lines.append(
            f"| `{entry.target_tap_vector}` | {entry.base_master_value:.6f} | "
            f"{entry.partition_baseline_value:.6f} | "
            f"{entry.pareto_envelope_value:.6f} | "
            f"{entry.fractional_envelope_value:.6f} | "
            f"{entry.full_envelope_value:.6f} | "
            f"{entry.partition_baseline_lift:.6f} | "
            f"{entry.pareto_lift:.6f} | "
            f"{entry.fractional_lift:.6f} | {entry.full_lift:.6f} | "
            f"{entry.truth_objective:.6f} | {entry.touched_by_full_method} |"
        )
    lines.extend((
        "",
        f"Unvisited targets: `{matrix.unvisited_target_count}`; positive "
        "dual-core/"
        f"fractional/full lifts: `{matrix.pareto_positive_unvisited_count}/"
        f"{matrix.fractional_positive_unvisited_count}/"
        f"{matrix.full_positive_unvisited_count}`.",
        "",
    ))
    return "\n".join(lines)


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


def _factorized_fractional_reference_count(block_sizes, max_order):
    sizes = tuple(int(size) for size in block_sizes)
    order = int(max_order)
    nontrivial = tuple(index for index, size in enumerate(sizes) if size > 1)
    if len(nontrivial) <= 1:
        return 1
    if order <= 0 or order > max(1, len(nontrivial) - 1):
        raise ValueError("fractional reference interaction order is invalid")
    return 1 + sum(
        math.prod(sizes[index] for index in block_indices)
        for interaction_order in range(1, order + 1)
        for block_indices in itertools.combinations(
            nontrivial,
            interaction_order,
        )
    )


def _finite_max(*values):
    resolved = tuple(float(value) for value in values if value is not None)
    return max(resolved) if resolved else None
