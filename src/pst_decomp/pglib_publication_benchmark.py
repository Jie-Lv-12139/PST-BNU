from __future__ import annotations

import json
import math
import time
from collections.abc import Mapping
from dataclasses import asdict, dataclass, replace
from typing import Sequence

from .matpower_acopf import (
    MatpowerACOPFResult,
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from .matpower_direct_disjunction import (
    MatpowerDirectDisjunctionResult,
    solve_matpower_direct_disjunction,
)
from .matpower_luo import (
    PARTITION_TRANSFER_MODES,
    MatpowerLuoResult,
    solve_matpower_luo_decomposition,
)
from .matpower_luo_support import (
    ambiguity_support_indices,
    normalise_total_variation_radius,
)
from .matpower_network import MatpowerPSTCase, cycle_branch_indices
from .matpower_perspective import (
    MatpowerPerspectiveOBBTPool,
    build_matpower_perspective_obbt_pool,
)
from .matpower_perspective_solver import normalise_perspective_time_limit
from .matpower_uncertainty import (
    MatpowerLoadScenarioSet,
    resolve_matpower_load_scenarios,
)
from .parametric_obbt import ParametricOBBTCut
from .pglib_robust_ac_audit import (
    PGLibRobustACAudit,
    render_pglib_robust_ac_audit,
    run_pglib_robust_ac_audit,
)
from .pglib_truth_audit import (
    PGLibACTruthAudit,
    pglib_truth_audit_comparator_values,
    render_pglib_ac_truth_audit,
    run_pglib_ac_truth_audit,
)
from .pglib_truth_reference import (
    PrecomputedPGLibTruthAudit,
    validate_precomputed_pglib_truth_audit,
)
COMPARATOR_METHODS = ("B0", "B1", "B2", "B3", "B4", "B5", "M")
LUO_INITIAL_TAP_POLICIES = (
    "master_selected_only",
    "zero_tap_then_master",
)


def _json_safe(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_json_safe(item) for item in value)
    return value


def _finite_text(value: float | None, format_spec: str) -> str:
    if value is None or not math.isfinite(value):
        return "NA"
    return format(value, format_spec)


@dataclass(frozen=True)
class PrecomputedZeroTapAC:
    network_name: str
    dataset_version: str
    source_sha256: str
    ac_result: MatpowerACOPFResult


@dataclass(frozen=True)
class _CertifiedTruthPoint:
    tap_vector: tuple[int, ...]
    objective: float


@dataclass(frozen=True)
class _PublicationScenarioConfiguration:
    declared_multipliers: tuple[float, ...]
    declared_scenario_names: tuple[str, ...]
    declared_nominal: tuple[float, ...]
    total_variation_radius: float
    active_indices: tuple[int, ...]
    active_nominal: tuple[float, ...]
    active_studies: tuple[MatpowerPSTCase, ...]
    definition_kind: str
    scenario_set_fingerprint: str | None
    load_scenario_set: MatpowerLoadScenarioSet | None

    @property
    def active_multipliers(self) -> tuple[float, ...]:
        return tuple(
            self.declared_multipliers[index] for index in self.active_indices
        )

    @property
    def active_scenario_names(self) -> tuple[str, ...]:
        return tuple(
            self.declared_scenario_names[index]
            for index in self.active_indices
        )

    @property
    def is_deterministic_default(self) -> bool:
        return (
            self.definition_kind == "uniform_scalar"
            and self.load_scenario_set is None
            and self.declared_multipliers == (1.0,)
            and self.declared_nominal == (1.0,)
            and self.total_variation_radius == 0.0
        )


@dataclass(frozen=True)
class _ComparisonResourceProfile:
    declared_core_budget: int | None
    active_scenario_count: int
    direct_misocp_threads: int
    direct_ac_workers: int
    direct_ac_backend: str
    direct_ac_threads_per_worker: int
    luo_workers: int
    luo_backend: str
    luo_ac_threads_per_worker: int

    @property
    def direct_maximum_concurrent_threads(self) -> int:
        return max(
            self.direct_misocp_threads,
            min(self.direct_ac_workers, self.active_scenario_count)
            * self.direct_ac_threads_per_worker,
        )

    @property
    def luo_maximum_concurrent_ac_threads(self) -> int:
        return (
            min(self.luo_workers, self.active_scenario_count)
            * self.luo_ac_threads_per_worker
        )


@dataclass(frozen=True)
class _DirectPoolBundle:
    scenario_pools: tuple[MatpowerPerspectiveOBBTPool | None, ...]
    active_indices: tuple[int, ...]
    wall_seconds: float
    skipped_time_limit_count: int = 0

    @property
    def cut_groups(self) -> tuple[tuple[ParametricOBBTCut, ...], ...]:
        return tuple(
            tuple(pool.cuts) if pool is not None else ()
            for pool in self.scenario_pools
        )

    @property
    def active_pools(self) -> tuple[MatpowerPerspectiveOBBTPool, ...]:
        return tuple(
            pool
            for index, pool in enumerate(self.scenario_pools)
            if index in self.active_indices and pool is not None
        )

    @property
    def anchor_count(self) -> int:
        return sum(pool.anchor_count for pool in self.active_pools)

    @property
    def solver_failure_count(self) -> int:
        return sum(pool.solver_failure_count for pool in self.active_pools)

    @property
    def time_limit_count(self) -> int:
        return self.skipped_time_limit_count + sum(
            int(pool.time_limit_reached) for pool in self.active_pools
        )

    @property
    def workers_requested(self) -> int:
        return max(
            (getattr(pool, "workers_requested", 1) for pool in self.active_pools),
            default=1,
        )

    @property
    def workers_effective(self) -> int:
        return max(
            (getattr(pool, "workers_effective", 1) for pool in self.active_pools),
            default=1,
        )

@dataclass(frozen=True)
class PGLibLeafParametricFailure:
    scenario_name: str
    tap_vector: tuple[int, ...]
    leaf_id: int
    reason: str
    fixed_node_status: str
    primal_objective: float
    dual_objective_gap: float
    dual_relative_gap: float
    artificial_slack: float
    selected_closure_gap: float
    solver_status: str
    numerical_profile: str


@dataclass(frozen=True)
class PGLibPublicationComparatorRow:
    method: str
    status: str
    tap_vector: tuple[int, ...]
    tap_cost: float
    objective: float
    lower_bound: float
    upper_bound: float
    gap_percent: float
    ac_balance_residual: float
    max_limit_violation: float
    master_iterations: int
    scenario_oracle_calls: int
    unique_tap_vectors_evaluated: int
    model_solve_count: int
    spatial_nodes: int
    main_loop_spatial_nodes: int
    certificate_spatial_nodes: int
    root_only_oracles: int
    branching_oracles: int
    leaves: int
    obbt_problems: int
    cuts_by_family: tuple[tuple[str, int], ...]
    wall_seconds: float
    strict_luo_status: str
    integrated_kocuk_luo_status: str
    active_path_uses_exhaustive_truth: bool
    selector_encoding: str
    selector_binary_count: int
    cartesian_tap_vector_count: int
    active_path_materialized_tap_vectors: bool
    perspective_local_copy_count: int
    perspective_anchor_count: int
    termination_reason: str
    repeated_master_point_count: int
    master_model_build_count: int = 0
    master_logical_solve_count: int = 0
    master_reoptimization_count: int = 0
    perspective_obbt_workers_requested: int = 1
    perspective_obbt_workers_effective: int = 1
    declared_core_budget: int | None = None
    primary_solver_threads: int = 1
    parallel_stage: str = "not_applicable"
    scenario_parallel_workers_requested: int = 1
    scenario_parallel_workers_effective: int = 1
    scenario_parallel_backend: str = "sequential"
    ac_solver_threads_per_worker: int = 1
    scenario_oracle_batch_wall_seconds: float = 0.0
    scenario_oracle_work_seconds: float = 0.0
    scenario_oracle_concurrency_ratio: float = 1.0
    scenario_parallel_worker_failure_count: int = 0
    dual_backed_leaves: int = 0
    certified_infeasible_leaves: int = 0
    missing_dual_leaves: int = 0
    root_first_cglp_cuts: int = 0
    spatial_refinement_cglp_cuts: int = 0
    root_snapshot_oracles: int = 0
    root_phase_work_seconds: float = 0.0
    branch_phase_work_seconds: float = 0.0
    spatial_continuation_wall_fraction: float | None = None
    continuation_budget_oracles: int = 0
    leaf_parametric_max_dual_objective_gap: float | None = None
    leaf_parametric_max_dual_relative_gap: float | None = None
    leaf_parametric_failures: tuple[PGLibLeafParametricFailure, ...] = ()
    leaf_local_parametric_obbt_work_seconds: float = 0.0
    leaf_feasibility_cut_max_dual_objective_gap: float | None = None
    leaf_feasibility_cut_max_dual_relative_gap: float | None = None
    leaf_feasibility_cut_min_anchor_margin: float | None = None
    root_feasibility_cut_enabled: bool = False
    root_feasibility_cut_attempts: int = 0
    root_feasibility_cuts: int = 0
    root_feasibility_cut_fallback_no_goods: int = 0
    root_feasibility_cut_solver_failures: int = 0
    root_feasibility_cut_certificate_failures: int = 0
    root_feasibility_cut_time_limits: int = 0
    root_feasibility_cut_work_seconds: float = 0.0
    root_feasibility_cut_max_dual_objective_gap: float | None = None
    root_feasibility_cut_max_dual_relative_gap: float | None = None
    root_feasibility_cut_min_anchor_margin: float | None = None
    root_feasibility_cut_max_wall_seconds: float = 5.0
    root_feasibility_cut_records: tuple[object, ...] = ()
    root_feasibility_cut_attempt_records: tuple[dict[str, object], ...] = ()
    root_feasibility_cut_failure_reasons: tuple[str, ...] = ()
    root_conflict_cut_enabled: bool = False
    root_conflict_cut_attempts: int = 0
    root_conflict_cuts: int = 0
    root_conflict_cut_fallback_no_goods: int = 0
    root_conflict_cut_work_seconds: float = 0.0
    root_conflict_certified_completions: int = 0
    root_conflict_excluded_pure_selectors: int = 0
    root_conflict_completion_max_wall_seconds: float = 12.0
    root_conflict_total_max_wall_seconds: float = 180.0
    root_conflict_dropped_device_indices: tuple[int, ...] = ()
    root_conflict_target_certified_completions: int = 6
    root_conflict_anchor_first: bool = True
    root_conflict_cut_records: tuple[object, ...] = ()
    root_conflict_cut_attempt_records: tuple[dict[str, object], ...] = ()
    partition_transfer_mode: str = "not_applicable"
    partition_reference_distinct_taps: int = 0
    full_oracle_and_reference_distinct_taps: int = 0
    full_oracle_and_reference_tap_fraction: float = 0.0
    branching_certificate_status: str = "NOT_APPLICABLE"
    branching_certificate_solved_nodes: int = 0
    kocuk_solver_attempt_count: int = 0
    kocuk_solver_recovered_solve_count: int = 0
    kocuk_solver_exhausted_recovery_count: int = 0

    @property
    def cuts_by_family_dict(self) -> dict[str, int]:
        return dict(self.cuts_by_family)

    def to_record(self) -> dict[str, object]:
        record = asdict(self)
        record["tap_vector"] = list(self.tap_vector)
        record["cuts_by_family"] = self.cuts_by_family_dict
        return _json_safe(record)

@dataclass(frozen=True)
class PGLibPublicationBenchmarkResult:
    status: str
    case: str
    dataset_version: str
    source_sha256: str
    source_repository: str
    source_license: str
    pst_count: int
    pst_branch_indices: tuple[int, ...]
    pst_endpoints: tuple[tuple[int, int], ...]
    pst_on_cycle: bool
    tap_domains: tuple[tuple[int, ...], ...]
    tap_steps_deg: tuple[float, ...]
    direct_tap_cost: float
    placement_rule: str
    placement_information_scope: str
    placement_scores: tuple[tuple[int, float], ...]
    truth_tap_vector: tuple[int, ...] | None
    truth_objective: float | None
    rows: tuple[PGLibPublicationComparatorRow, ...]
    run_configuration: tuple[tuple[str, object], ...] = ()
    truth_tap_audit: PGLibACTruthAudit | PGLibRobustACAudit | None = None
    zero_tap_scenario_audit: PGLibRobustACAudit | None = None

    @property
    def pst_branch_index(self) -> int:
        return self.pst_branch_indices[0]

    @property
    def pst_from_bus(self) -> int:
        return self.pst_endpoints[0][0]

    @property
    def pst_to_bus(self) -> int:
        return self.pst_endpoints[0][1]

    @property
    def tap_values(self) -> tuple[int, ...]:
        return self.tap_domains[0]

    @property
    def tap_step_deg(self) -> float:
        return self.tap_steps_deg[0]

    @property
    def run_configuration_dict(self) -> dict[str, object]:
        return dict(self.run_configuration)

    def to_record(self) -> dict[str, object]:
        record = {
            "status": self.status,
            "case": self.case,
            "dataset_version": self.dataset_version,
            "source_sha256": self.source_sha256,
            "source_repository": self.source_repository,
            "source_license": self.source_license,
            "pst_count": self.pst_count,
            "pst_branch_indices": list(self.pst_branch_indices),
            "pst_endpoints": [list(value) for value in self.pst_endpoints],
            "pst_on_cycle": self.pst_on_cycle,
            "tap_domains": [list(value) for value in self.tap_domains],
            "tap_steps_deg": list(self.tap_steps_deg),
            "direct_tap_cost": self.direct_tap_cost,
            "placement_rule": self.placement_rule,
            "placement_information_scope": self.placement_information_scope,
            "placement_scores": [
                {"branch_index": index, "loading_ratio": score}
                for index, score in self.placement_scores
            ],
            "truth_tap_vector": (
                list(self.truth_tap_vector)
                if self.truth_tap_vector is not None
                else None
            ),
            "truth_objective": self.truth_objective,
            "rows": [row.to_record() for row in self.rows],
        }
        if self.run_configuration:
            record["run_configuration"] = self.run_configuration_dict
        if self.truth_tap_audit is not None:
            record["truth_tap_audit"] = self.truth_tap_audit.to_record()
        if self.zero_tap_scenario_audit is not None:
            record["zero_tap_scenario_audit"] = (
                self.zero_tap_scenario_audit.to_record()
            )
        if self.pst_count == 1:
            record.update({
                "pst_branch_index": self.pst_branch_index,
                "pst_from_bus": self.pst_from_bus,
                "pst_to_bus": self.pst_to_bus,
                "tap_values": list(self.tap_values),
                "tap_step_deg": self.tap_step_deg,
            })
        return _json_safe(record)

    def to_json(self) -> str:
        return json.dumps(
            self.to_record(),
            allow_nan=False,
            indent=2,
            sort_keys=True,
        ) + "\n"


def _comparison_resource_profile(
    *,
    active_scenario_count: int,
    comparison_core_budget: int | None,
    scenario_parallel_workers: int,
    scenario_parallel_backend: str,
    ac_solver_threads_per_worker: int,
    scenario_worker_max_tasks_per_child: int | None = None,
) -> _ComparisonResourceProfile:
    if (
        isinstance(active_scenario_count, bool)
        or not isinstance(active_scenario_count, int)
        or active_scenario_count <= 0
    ):
        raise ValueError("active scenario count must be a positive integer")
    recycle_limit = (
        None
        if scenario_worker_max_tasks_per_child is None
        else _positive_integer(
            scenario_worker_max_tasks_per_child,
            label="scenario worker max tasks per child",
        )
    )
    if comparison_core_budget is None:
        workers = _positive_integer(
            scenario_parallel_workers,
            label="scenario parallel workers",
        )
        threads = _positive_integer(
            ac_solver_threads_per_worker,
            label="AC solver threads per worker",
        )
        requested_backend = (
            "spawn_process"
            if recycle_limit is not None and scenario_parallel_backend == "auto"
            else scenario_parallel_backend
        )
        backend = _resource_backend(
            requested_backend,
            workers,
        )
        if recycle_limit is not None and backend != "spawn_process":
            raise ValueError(
                "scenario worker recycling requires spawn_process backend"
            )
        return _ComparisonResourceProfile(
            declared_core_budget=None,
            active_scenario_count=active_scenario_count,
            direct_misocp_threads=1,
            direct_ac_workers=1,
            direct_ac_backend="sequential",
            direct_ac_threads_per_worker=1,
            luo_workers=workers,
            luo_backend=backend,
            luo_ac_threads_per_worker=threads,
        )

    core_budget = _positive_integer(
        comparison_core_budget,
        label="comparison core budget",
    )
    if (
        scenario_parallel_workers != 1
        or scenario_parallel_backend != "auto"
        or ac_solver_threads_per_worker != 1
    ):
        raise ValueError(
            "comparison core budget cannot be combined with explicit Luo "
            "worker/backend/thread overrides"
        )
    workers = min(core_budget, active_scenario_count)
    threads_per_worker = max(1, core_budget // workers)
    backend = (
        "spawn_process"
        if workers > 1 or recycle_limit is not None
        else "sequential"
    )
    return _ComparisonResourceProfile(
        declared_core_budget=core_budget,
        active_scenario_count=active_scenario_count,
        direct_misocp_threads=core_budget,
        direct_ac_workers=workers,
        direct_ac_backend=backend,
        direct_ac_threads_per_worker=threads_per_worker,
        luo_workers=workers,
        luo_backend=backend,
        luo_ac_threads_per_worker=threads_per_worker,
    )


def _positive_integer(value, *, label):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{label} must be a positive integer")
    return value


def _resource_backend(value, workers):
    if value not in {"auto", "sequential", "spawn_process"}:
        raise ValueError(
            "scenario parallel backend must be auto, sequential, or spawn_process"
        )
    if workers == 1:
        return "spawn_process" if value == "spawn_process" else "sequential"
    if value == "sequential":
        raise ValueError(
            "sequential scenario backend requires exactly one worker"
        )
    return "spawn_process"


def run_pglib_publication_benchmark(
    study: MatpowerPSTCase,
    *,
    methods: Sequence[str] = COMPARATOR_METHODS,
    scenario_load_multipliers: Sequence[float] = (1.0,),
    nominal_probabilities: Sequence[float] | None = None,
    load_scenario_set: MatpowerLoadScenarioSet | None = None,
    total_variation_radius: float = 0.0,
    require_branching_certificate: bool = False,
    max_spatial_nodes: int | None = 31,
    perspective_core_weight: float = 0.9,
    perspective_anchor_interaction_order: int = 1,
    fractional_reanchor_interaction_order: int | None = None,
    fractional_reanchor_max_rounds: int = 1,
    parametric_obbt_variable_names: Sequence[str] | None = None,
    direct_use_pobbt: bool = True,
    direct_time_limit_seconds: float = 300.0,
    direct_ac_time_limit_seconds: float = 60.0,
    direct_solver_log_path: str | None = None,
    direct_best_bound_stop: float | None = None,
    direct_numeric_focus: int | None = None,
    direct_relative_gap_tolerance: float = 1e-6,
    direct_pobbt_time_limit_seconds: float | None = None,
    baseline_ac_time_limit_seconds: float = 300.0,
    truth_ac_time_limit_seconds: float = 300.0,
    truth_ac_parallel_workers: int = 1,
    truth_ac_parallel_backend: str = "auto",
    truth_ac_solver_threads_per_worker: int = 1,
    truth_global_gap_tolerance: float = 1e-6,
    record_truth_tap_audit: bool = False,
    comparison_core_budget: int | None = None,
    luo_max_wall_seconds: float | None = 1800.0,
    luo_max_iterations: int | None = None,
    luo_relative_gap_tolerance: float = 1e-6,
    oracle_ac_time_limit_seconds: float = 300.0,
    scenario_parallel_workers: int = 1,
    scenario_parallel_backend: str = "auto",
    scenario_worker_max_tasks_per_child: int | None = None,
    ac_solver_threads_per_worker: int = 1,
    obbt_solver_name: str = "CLARABEL",
    obbt_solver_threads: int = 1,
    perspective_obbt_wall_fraction: float = 0.5,
    spatial_continuation_wall_fraction: float | None = 0.25,
    branching_certificate_wall_fraction: float = 0.0,
    perspective_prepass_max_rounds: int = 0,
    perspective_prepass_wall_fraction: float = 0.25,
    partition_reference_max_rounds: int = 0,
    partition_transfer_mode: str = "full",
    use_root_perspective_feasibility_cuts: bool = False,
    root_feasibility_cut_max_wall_seconds: float = 5.0,
    use_root_conflict_cuts: bool = False,
    root_conflict_completion_max_wall_seconds: float = 12.0,
    root_conflict_total_max_wall_seconds: float = 180.0,
    root_conflict_dropped_device_indices: Sequence[int] = (0,),
    root_conflict_min_certified_completions: int = 2,
    root_conflict_target_certified_completions: int | None = None,
    use_leaf_parametric_cuts: bool = False,
    leaf_parametric_wall_fraction: float = 0.4,
    leaf_artificial_penalty: float = 1e6,
    leaf_local_parametric_obbt_max_targets: int = 0,
    leaf_local_parametric_obbt_wall_fraction: float = 0.4,
    luo_initial_tap_policy: str = "master_selected_only",
    placement_evidence=None,
    precomputed_zero_tap_ac: PrecomputedZeroTapAC | None = None,
    precomputed_truth_audit: PrecomputedPGLibTruthAudit | None = None,
    require_nonzero_truth: bool = True,
    run_configuration: Mapping[str, object] | None = None,
) -> PGLibPublicationBenchmarkResult:
    selected_methods = _normalise_methods(methods)
    if (
        isinstance(luo_relative_gap_tolerance, bool)
        or not isinstance(luo_relative_gap_tolerance, (int, float))
        or not math.isfinite(float(luo_relative_gap_tolerance))
        or not 0.0 < float(luo_relative_gap_tolerance) <= 1.0
    ):
        raise ValueError("Luo relative gap tolerance must be in (0, 1]")
    luo_gap_tolerance = float(luo_relative_gap_tolerance)
    if (
        luo_max_iterations is not None
        and (
            isinstance(luo_max_iterations, bool)
            or not isinstance(luo_max_iterations, int)
            or luo_max_iterations <= 0
        )
    ):
        raise ValueError("Luo max iterations must be a positive integer or None")
    if (
        isinstance(direct_relative_gap_tolerance, bool)
        or not isinstance(direct_relative_gap_tolerance, (int, float))
        or not math.isfinite(float(direct_relative_gap_tolerance))
        or not 0.0 <= float(direct_relative_gap_tolerance) <= 1.0
    ):
        raise ValueError("direct relative gap tolerance must be in [0, 1]")
    direct_gap_tolerance = float(direct_relative_gap_tolerance)
    if luo_initial_tap_policy not in LUO_INITIAL_TAP_POLICIES:
        raise ValueError(
            "Luo initial tap policy must be master_selected_only or "
            "zero_tap_then_master"
        )
    if (
        isinstance(partition_reference_max_rounds, bool)
        or not isinstance(partition_reference_max_rounds, int)
        or partition_reference_max_rounds < 0
    ):
        raise ValueError(
            "partition reference max rounds must be a nonnegative integer"
        )
    if (
        isinstance(fractional_reanchor_max_rounds, bool)
        or not isinstance(fractional_reanchor_max_rounds, int)
        or fractional_reanchor_max_rounds <= 0
    ):
        raise ValueError(
            "fractional reanchor max rounds must be a positive integer"
        )
    if partition_reference_max_rounds and not use_leaf_parametric_cuts:
        raise ValueError(
            "partition reference cuts require leaf-parametric cuts"
        )
    if partition_transfer_mode not in PARTITION_TRANSFER_MODES:
        raise ValueError(
            "partition transfer mode must be baseline, pareto, fractional, "
            "or full"
        )
    if (
        partition_transfer_mode in {"pareto", "fractional"}
        and not partition_reference_max_rounds
    ):
        raise ValueError(
            "nondefault partition transfer mode requires partition reference "
            "rounds"
        )
    if (
        partition_reference_max_rounds
        and partition_transfer_mode in {"fractional", "full"}
        and fractional_reanchor_max_rounds > partition_reference_max_rounds
    ):
        raise ValueError(
            "fractional reanchor max rounds cannot exceed partition "
            "reference max rounds"
        )
    scenario_configuration = _normalise_publication_scenarios(
        study,
        scenario_load_multipliers=scenario_load_multipliers,
        nominal_probabilities=nominal_probabilities,
        load_scenario_set=load_scenario_set,
        total_variation_radius=total_variation_radius,
    )
    resource_profile = _comparison_resource_profile(
        active_scenario_count=len(scenario_configuration.active_indices),
        comparison_core_budget=comparison_core_budget,
        scenario_parallel_workers=scenario_parallel_workers,
        scenario_parallel_backend=scenario_parallel_backend,
        ac_solver_threads_per_worker=ac_solver_threads_per_worker,
        scenario_worker_max_tasks_per_child=(
            scenario_worker_max_tasks_per_child
        ),
    )
    reuses_zero_for_m = (
        "M" in selected_methods
        and luo_initial_tap_policy == "zero_tap_then_master"
        and precomputed_zero_tap_ac is not None
    )
    uses_deterministic_reference = (
        "B0" in selected_methods and precomputed_zero_tap_ac is not None
    ) or reuses_zero_for_m or (
        "B1" in selected_methods
        and precomputed_truth_audit is not None
        and isinstance(
            getattr(precomputed_truth_audit, "audit", None),
            PGLibACTruthAudit,
        )
    )
    if (
        not scenario_configuration.is_deterministic_default
        and uses_deterministic_reference
    ):
        raise ValueError(
            "precomputed deterministic AC evidence cannot be reused by a "
            "nondefault scenario comparator"
        )
    if (
        "B1" in selected_methods
        and precomputed_truth_audit is not None
        and (
            truth_ac_time_limit_seconds != 300.0
            or truth_ac_parallel_workers != 1
            or truth_ac_parallel_backend != "auto"
            or truth_ac_solver_threads_per_worker != 1
            or truth_global_gap_tolerance != 1e-6
        )
    ):
        raise ValueError(
            "precomputed B1 truth cannot be combined with live truth-audit "
            "budget or tolerance overrides"
        )
    direct_pobbt_limit = normalise_perspective_time_limit(
        direct_pobbt_time_limit_seconds
    )
    effective_direct_ac_limit = float(direct_ac_time_limit_seconds)
    effective_baseline_ac_limit = float(baseline_ac_time_limit_seconds)
    if (
        not scenario_configuration.is_deterministic_default
        and "B0" in selected_methods
        and (
            not math.isfinite(effective_baseline_ac_limit)
            or effective_baseline_ac_limit <= 0.0
        )
    ):
        raise ValueError("robust B0 AC time limit must be finite and positive")
    configuration = dict(_normalise_run_configuration(run_configuration))
    if reuses_zero_for_m:
        configuration.update({
            "m_initial_ac_incumbent_source": (
                "validated_precomputed_zero_tap_ac"
            ),
            "m_initial_ac_incumbent_reuse_scope": (
                "upper_bound_only_full_luo_oracle_still_solved"
            ),
            "m_initial_ac_incumbent_objective": float(
                precomputed_zero_tap_ac.ac_result.objective
            ),
        })
    if not scenario_configuration.is_deterministic_default:
        configuration.update(
            _scenario_run_configuration(scenario_configuration)
        )
    if "B2" in selected_methods:
        configuration["direct_time_limit_seconds"] = float(
            direct_time_limit_seconds
        )
        configuration["direct_ac_time_limit_seconds"] = effective_direct_ac_limit
        configuration["direct_relative_gap_tolerance"] = direct_gap_tolerance
        configuration.update({
            "direct_misocp_solver_threads": (
                resource_profile.direct_misocp_threads
            ),
            "direct_ac_parallel_workers": resource_profile.direct_ac_workers,
            "direct_ac_parallel_backend": resource_profile.direct_ac_backend,
            "direct_ac_solver_threads_per_worker": (
                resource_profile.direct_ac_threads_per_worker
            ),
            "direct_maximum_concurrent_solver_threads": (
                resource_profile.direct_maximum_concurrent_threads
            ),
        })
        if direct_solver_log_path is not None:
            configuration["direct_solver_log_path"] = (
                direct_solver_log_path
            )
        if direct_best_bound_stop is not None:
            configuration["direct_best_bound_stop"] = float(
                direct_best_bound_stop
            )
        if direct_numeric_focus is not None:
            configuration["direct_numeric_focus"] = int(
                direct_numeric_focus
            )
    if (
        "B0" in selected_methods
        and not scenario_configuration.is_deterministic_default
    ):
        configuration["baseline_ac_time_limit_seconds"] = (
            effective_baseline_ac_limit
        )
        configuration["baseline_ac_time_limit_scope"] = "shared_total"
    if (
        "B1" in selected_methods
        and not scenario_configuration.is_deterministic_default
    ):
        configuration["truth_ac_time_limit_seconds"] = float(
            truth_ac_time_limit_seconds
        )
        configuration["truth_ac_time_limit_scope"] = "per_tap_scenario"
        configuration["truth_ac_parallel_workers"] = truth_ac_parallel_workers
        configuration["truth_ac_parallel_backend"] = (
            truth_ac_parallel_backend
        )
        configuration["truth_ac_solver_threads_per_worker"] = (
            truth_ac_solver_threads_per_worker
        )
        configuration["truth_global_gap_tolerance"] = float(
            truth_global_gap_tolerance
        )
        configuration["truth_tap_separation_tolerance"] = 1e-6
        configuration["record_truth_tap_audit"] = str(
            record_truth_tap_audit
        ).lower()
    if direct_pobbt_limit is not None:
        configuration["direct_pobbt_time_limit_seconds"] = direct_pobbt_limit
    if any(
        method in {"B2", "B3", "B4", "B5", "M"}
        for method in selected_methods
    ):
        configuration["perspective_anchor_interaction_order"] = (
            perspective_anchor_interaction_order
        )
    if any(method in {"B3", "B4", "B5", "M"} for method in selected_methods):
        configuration.update({
            "scenario_parallel_workers": resource_profile.luo_workers,
            "scenario_parallel_backend": resource_profile.luo_backend,
            "ac_solver_threads_per_worker": (
                resource_profile.luo_ac_threads_per_worker
            ),
            "maximum_concurrent_ac_solver_threads": (
                resource_profile.luo_maximum_concurrent_ac_threads
            ),
            "scenario_parallel_policy": "all_active_scenarios_declared_order",
            "scenario_parallel_stage_policy": (
                "scenario_preprocessing_and_fixed_tap_oracles"
            ),
            "luo_initial_tap_policy": luo_initial_tap_policy,
            "obbt_solver_name": obbt_solver_name,
            "obbt_solver_threads": obbt_solver_threads,
        })
        if scenario_worker_max_tasks_per_child is not None:
            configuration["scenario_worker_max_tasks_per_child"] = (
                scenario_worker_max_tasks_per_child
            )
        if luo_gap_tolerance != 1e-6:
            configuration["luo_relative_gap_tolerance"] = (
                luo_gap_tolerance
            )
        if luo_max_iterations is not None:
            configuration["luo_max_iterations"] = luo_max_iterations
    if "M" in selected_methods:
        configuration.update({
            "m_root_first_schedule": (
                "b5_equivalent_root_cut_then_same_tree_continuation"
            ),
            "spatial_continuation_wall_fraction": (
                spatial_continuation_wall_fraction
            ),
            "branching_certificate_wall_fraction": (
                branching_certificate_wall_fraction
            ),
            "fractional_reanchor_interaction_order": (
                fractional_reanchor_interaction_order
            ),
            "fractional_reanchor_max_rounds": (
                fractional_reanchor_max_rounds
            ),
        })
    if perspective_prepass_max_rounds:
        configuration.update({
            "perspective_prepass_max_rounds": perspective_prepass_max_rounds,
            "perspective_prepass_wall_fraction": (
                perspective_prepass_wall_fraction
            ),
        })
    if partition_reference_max_rounds:
        configuration["partition_reference_max_rounds"] = (
            partition_reference_max_rounds
        )
    if partition_reference_max_rounds or partition_transfer_mode == "baseline":
        configuration["partition_transfer_mode"] = partition_transfer_mode
    if use_leaf_parametric_cuts:
        configuration.update({
            "use_leaf_parametric_cuts": "true",
            "leaf_parametric_wall_fraction": (
                leaf_parametric_wall_fraction
            ),
            "leaf_artificial_penalty": leaf_artificial_penalty,
            "leaf_local_parametric_obbt_max_targets": (
                leaf_local_parametric_obbt_max_targets
            ),
            "leaf_local_parametric_obbt_wall_fraction": (
                leaf_local_parametric_obbt_wall_fraction
            ),
        })
    if resource_profile.declared_core_budget is not None:
        configuration.update({
            "comparison_core_budget": resource_profile.declared_core_budget,
            "comparison_resource_policy": (
                "stagewise_concurrency_not_above_declared_core_budget"
            ),
        })
    normalized_run_configuration = _normalise_run_configuration(configuration)
    zero_tap_vector = _validate_zero_tap_cost(study)
    zero: MatpowerACOPFResult | None = None
    zero_scenario_audit: PGLibRobustACAudit | None = None
    zero_wall = 0.0
    if "B0" in selected_methods:
        if not scenario_configuration.is_deterministic_default:
            zero_scenario_audit = run_pglib_robust_ac_audit(
                scenario_configuration.active_studies,
                tap_vectors=(zero_tap_vector,),
                scenario_names=scenario_configuration.active_scenario_names,
                scenario_load_multipliers=(
                    scenario_configuration.active_multipliers
                ),
                nominal_probabilities=scenario_configuration.active_nominal,
                total_variation_radius=(
                    scenario_configuration.total_variation_radius
                ),
                audit_kind="BASELINE",
                ac_time_limit_seconds=effective_baseline_ac_limit,
                budget_policy="SHARED_TOTAL",
            )
        elif precomputed_zero_tap_ac is None:
            zero, zero_wall = _timed_ac(study, zero_tap_vector)
        else:
            zero = _validated_precomputed_zero_tap_ac(
                study,
                precomputed_zero_tap_ac,
                zero_tap_vector,
            )
            zero_wall = zero.runtime_seconds
    elif reuses_zero_for_m:
        zero = _validated_precomputed_zero_tap_ac(
            study,
            precomputed_zero_tap_ac,
            zero_tap_vector,
        )
        zero_wall = zero.runtime_seconds
    truth_audit: PGLibACTruthAudit | PGLibRobustACAudit | None = None
    truth: MatpowerACOPFResult | _CertifiedTruthPoint | None = None
    if "B1" in selected_methods:
        if precomputed_truth_audit is not None:
            truth_audit = validate_precomputed_pglib_truth_audit(
                study,
                precomputed_truth_audit,
                scenario_names=(
                    scenario_configuration.active_scenario_names
                ),
                scenario_load_multipliers=(
                    scenario_configuration.active_multipliers
                ),
                nominal_probabilities=(
                    scenario_configuration.active_nominal
                ),
                total_variation_radius=(
                    scenario_configuration.total_variation_radius
                ),
            )
        elif not scenario_configuration.is_deterministic_default:
            truth_audit = run_pglib_robust_ac_audit(
                scenario_configuration.active_studies,
                tap_vectors=tuple(study.tap_vectors()),
                scenario_names=scenario_configuration.active_scenario_names,
                scenario_load_multipliers=(
                    scenario_configuration.active_multipliers
                ),
                nominal_probabilities=scenario_configuration.active_nominal,
                total_variation_radius=(
                    scenario_configuration.total_variation_radius
                ),
                audit_kind="TRUTH",
                ac_time_limit_seconds=truth_ac_time_limit_seconds,
                budget_policy="PER_TAP_SCENARIO",
                global_gap_tolerance=truth_global_gap_tolerance,
                parallel_workers=truth_ac_parallel_workers,
                parallel_backend=truth_ac_parallel_backend,
                solver_threads_per_worker=(
                    truth_ac_solver_threads_per_worker
                ),
            )
        else:
            truth_audit = run_pglib_ac_truth_audit(
                study,
                time_limit_seconds=truth_ac_time_limit_seconds,
                global_gap_tolerance=truth_global_gap_tolerance,
                solve_ac=solve_fixed_tap_acopf,
                solve_options=MatpowerACOPFSolveOptions(
                    threads=resource_profile.luo_ac_threads_per_worker,
                ),
            )
            if not record_truth_tap_audit and truth_ac_time_limit_seconds == 300.0 \
                    and truth_global_gap_tolerance == 1e-6:
                truth_audit = replace(
                    truth_audit,
                    termination_reason="NOT_APPLICABLE",
                )
        if truth_audit.certified_truth_tap_vector is not None:
            if isinstance(truth_audit, PGLibRobustACAudit):
                if (
                    truth_audit.certified_truth_objective is None
                    or not math.isfinite(
                        truth_audit.certified_truth_objective
                    )
                ):
                    raise RuntimeError(
                        "certified robust truth requires a finite objective"
                    )
                truth = _CertifiedTruthPoint(
                    tap_vector=truth_audit.certified_truth_tap_vector,
                    objective=float(truth_audit.certified_truth_objective),
                )
            else:
                truth = next(
                    result
                    for result in truth_audit.results
                    if tuple(result.tap_vector)
                    == truth_audit.certified_truth_tap_vector
                )
    direct_pool_bundle = _DirectPoolBundle(
        scenario_pools=tuple(
            None for _ in scenario_configuration.declared_multipliers
        ),
        active_indices=scenario_configuration.active_indices,
        wall_seconds=0.0,
    )
    if "B2" in selected_methods and direct_use_pobbt:
        direct_pool_bundle = _build_direct_pool_bundle(
            scenario_configuration,
            core_weight=perspective_core_weight,
            anchor_interaction_order=(
                perspective_anchor_interaction_order
            ),
            variable_names=parametric_obbt_variable_names,
            max_wall_seconds=direct_pobbt_limit,
            parallel_workers=resource_profile.direct_misocp_threads,
        )
    rows = tuple(
        _run_method(
            method,
            study,
            zero,
            zero_wall,
            truth,
            truth_audit,
            direct_pool_bundle,
            require_branching_certificate,
            max_spatial_nodes,
            perspective_core_weight,
            parametric_obbt_variable_names,
            direct_time_limit_seconds,
            effective_direct_ac_limit,
            luo_max_wall_seconds,
            luo_max_iterations,
            oracle_ac_time_limit_seconds,
            resource_profile.luo_workers,
            resource_profile.luo_backend,
            resource_profile.luo_ac_threads_per_worker,
            obbt_solver_name,
            obbt_solver_threads,
            resource_profile.direct_misocp_threads,
            resource_profile.direct_ac_workers,
            resource_profile.direct_ac_backend,
            resource_profile.direct_ac_threads_per_worker,
            resource_profile.declared_core_budget,
            direct_pool_bundle.wall_seconds,
            perspective_obbt_wall_fraction,
            spatial_continuation_wall_fraction,
            scenario_configuration.declared_multipliers,
            scenario_configuration.declared_nominal,
            scenario_configuration.total_variation_radius,
            zero_scenario_audit,
            scenario_configuration.load_scenario_set,
            luo_initial_tap_policy,
            perspective_prepass_max_rounds,
            perspective_prepass_wall_fraction,
            partition_reference_max_rounds,
            partition_transfer_mode,
            use_root_perspective_feasibility_cuts,
            use_leaf_parametric_cuts,
            leaf_parametric_wall_fraction,
            leaf_artificial_penalty,
            leaf_local_parametric_obbt_max_targets,
            leaf_local_parametric_obbt_wall_fraction,
            truth_ac_solver_threads=(
                resource_profile.luo_ac_threads_per_worker
                if precomputed_truth_audit is None
                else 1
            ),
            perspective_anchor_interaction_order=(
                perspective_anchor_interaction_order
            ),
            fractional_reanchor_interaction_order=(
                fractional_reanchor_interaction_order
            ),
            fractional_reanchor_max_rounds=(
                fractional_reanchor_max_rounds
            ),
            luo_relative_gap_tolerance=luo_gap_tolerance,
            direct_relative_gap_tolerance=direct_gap_tolerance,
            direct_solver_log_path=direct_solver_log_path,
            direct_best_bound_stop=direct_best_bound_stop,
            direct_numeric_focus=direct_numeric_focus,
            branching_certificate_wall_fraction=(
                branching_certificate_wall_fraction
            ),
            scenario_worker_max_tasks_per_child=(
                scenario_worker_max_tasks_per_child
            ),
            root_feasibility_cut_max_wall_seconds=(
                root_feasibility_cut_max_wall_seconds
            ),
            use_root_conflict_cuts=use_root_conflict_cuts,
            root_conflict_completion_max_wall_seconds=(
                root_conflict_completion_max_wall_seconds
            ),
            root_conflict_total_max_wall_seconds=(
                root_conflict_total_max_wall_seconds
            ),
            root_conflict_dropped_device_indices=(
                root_conflict_dropped_device_indices
            ),
            root_conflict_min_certified_completions=(
                root_conflict_min_certified_completions
            ),
            root_conflict_target_certified_completions=(
                root_conflict_target_certified_completions
            ),
        )
        for method in selected_methods
    )
    placement_rule, information_scope, placement_scores = _placement_fields(
        placement_evidence
    )
    cycle_indices = frozenset(cycle_branch_indices(study.network))
    return PGLibPublicationBenchmarkResult(
        status=_benchmark_status(rows, truth, require_nonzero_truth),
        case=study.network.name,
        dataset_version=study.network.dataset_version,
        source_sha256=study.network.source_sha256,
        source_repository=study.network.source_repository,
        source_license=study.network.source_license,
        pst_count=len(study.pst_devices),
        pst_branch_indices=tuple(device.branch_index for device in study.pst_devices),
        pst_endpoints=tuple(
            (
                study.network.branches[device.branch_index].from_bus,
                study.network.branches[device.branch_index].to_bus,
            )
            for device in study.pst_devices
        ),
        pst_on_cycle=all(device.branch_index in cycle_indices for device in study.pst_devices),
        tap_domains=tuple(device.tap_values for device in study.pst_devices),
        tap_steps_deg=tuple(device.step_deg for device in study.pst_devices),
        direct_tap_cost=0.0,
        placement_rule=placement_rule,
        placement_information_scope=information_scope,
        placement_scores=placement_scores,
        truth_tap_vector=(truth.tap_vector if truth is not None else None),
        truth_objective=(truth.objective if truth is not None else None),
        rows=rows,
        run_configuration=normalized_run_configuration,
        truth_tap_audit=(truth_audit if record_truth_tap_audit else None),
        zero_tap_scenario_audit=zero_scenario_audit,
    )


def _normalise_methods(methods: Sequence[str]) -> tuple[str, ...]:
    selected = tuple(str(method) for method in methods)
    if not selected or len(frozenset(selected)) != len(selected):
        raise ValueError("benchmark methods must be nonempty and unique")
    unknown = tuple(method for method in selected if method not in COMPARATOR_METHODS)
    if unknown:
        raise ValueError(f"unknown publication comparator: {unknown}")
    return selected


def _normalise_publication_scenarios(
    study: MatpowerPSTCase,
    *,
    scenario_load_multipliers: Sequence[float],
    nominal_probabilities: Sequence[float] | None,
    load_scenario_set: MatpowerLoadScenarioSet | None,
    total_variation_radius: float,
) -> _PublicationScenarioConfiguration:
    resolved = resolve_matpower_load_scenarios(
        study,
        scenario_load_multipliers=scenario_load_multipliers,
        nominal_probabilities=nominal_probabilities,
        load_scenario_set=load_scenario_set,
    )
    multipliers = resolved.aggregate_load_multipliers
    nominal = resolved.nominal_probabilities
    radius = normalise_total_variation_radius(total_variation_radius)
    active_indices = ambiguity_support_indices(nominal, radius)
    active_mass = sum(nominal[index] for index in active_indices)
    active_nominal = tuple(
        nominal[index] / active_mass for index in active_indices
    )
    active_studies = tuple(resolved.studies[index] for index in active_indices)
    return _PublicationScenarioConfiguration(
        declared_multipliers=multipliers,
        declared_scenario_names=resolved.scenario_names,
        declared_nominal=nominal,
        total_variation_radius=radius,
        active_indices=active_indices,
        active_nominal=active_nominal,
        active_studies=active_studies,
        definition_kind=resolved.definition_kind,
        scenario_set_fingerprint=resolved.scenario_set_fingerprint,
        load_scenario_set=resolved.scenario_set,
    )


def _scenario_run_configuration(
    configuration: _PublicationScenarioConfiguration,
) -> dict[str, object]:
    record = {
        "scenario_count_declared": len(configuration.declared_multipliers),
        "scenario_count_active": len(configuration.active_indices),
        "scenario_definition_kind": configuration.definition_kind,
        "scenario_names_json": json.dumps(
            configuration.declared_scenario_names,
            separators=(",", ":"),
        ),
        "scenario_load_multipliers_json": json.dumps(
            configuration.declared_multipliers,
            separators=(",", ":"),
        ),
        "nominal_probabilities_json": json.dumps(
            configuration.declared_nominal,
            separators=(",", ":"),
        ),
        "total_variation_radius": configuration.total_variation_radius,
        "total_variation_radius_convention": "l1_probability_distance",
    }
    scenario_set = configuration.load_scenario_set
    if scenario_set is not None:
        record.update({
            "scenario_set_fingerprint": scenario_set.fingerprint,
            "scenario_role": scenario_set.role,
            "scenario_generator_name": scenario_set.generator_name,
            "scenario_generator_configuration_json": json.dumps(
                dict(scenario_set.generator_configuration),
                sort_keys=True,
                separators=(",", ":"),
            ),
            "scenario_factor_hashes_json": json.dumps(
                tuple(
                    scenario.factor_sha256
                    for scenario in scenario_set.scenarios
                ),
                separators=(",", ":"),
            ),
            "scenario_power_factor_convention": (
                "same_bus_multiplier_for_pd_and_qd"
            ),
        })
    return record


def _build_direct_pool_bundle(
    configuration: _PublicationScenarioConfiguration,
    *,
    core_weight: float,
    anchor_interaction_order: int,
    variable_names: Sequence[str] | None,
    max_wall_seconds: float | None,
    parallel_workers: int,
) -> _DirectPoolBundle:
    pools: list[MatpowerPerspectiveOBBTPool | None] = [
        None for _ in configuration.declared_multipliers
    ]
    start = time.perf_counter()
    active_count = len(configuration.active_indices)
    deadline = start + max_wall_seconds if max_wall_seconds is not None else None
    skipped = 0
    for position, (scenario_index, scenario_study) in enumerate(
        zip(configuration.active_indices, configuration.active_studies)
    ):
        scenario_budget = None
        if max_wall_seconds is not None:
            if active_count == 1:
                scenario_budget = max_wall_seconds
            else:
                remaining = deadline - time.perf_counter()
                if remaining <= 0.0:
                    skipped = active_count - position
                    break
                scenario_budget = remaining / (active_count - position)
        pools[scenario_index] = build_matpower_perspective_obbt_pool(
            scenario_study,
            core_weight=core_weight,
            anchor_interaction_order=anchor_interaction_order,
            variable_names=variable_names,
            max_wall_seconds=scenario_budget,
            parallel_workers=parallel_workers,
        )
    return _DirectPoolBundle(
        scenario_pools=tuple(pools),
        active_indices=configuration.active_indices,
        wall_seconds=time.perf_counter() - start,
        skipped_time_limit_count=skipped,
    )


def _normalise_run_configuration(
    configuration: Mapping[str, object] | None,
) -> tuple[tuple[str, object], ...]:
    if configuration is None:
        return ()
    if not isinstance(configuration, Mapping):
        raise ValueError("run configuration must be a mapping")
    items: list[tuple[str, object]] = []
    for key, value in configuration.items():
        if not isinstance(key, str) or not key:
            raise ValueError("run configuration keys must be nonempty strings")
        if isinstance(value, bool) or not isinstance(value, (str, int, float, type(None))):
            raise ValueError("run configuration values must be JSON scalar values")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("run configuration numeric values must be finite")
        items.append((key, value))
    return tuple(sorted(items))


def _validate_zero_tap_cost(study: MatpowerPSTCase) -> tuple[int, ...]:
    if any(0 not in device.tap_values for device in study.pst_devices):
        raise ValueError("publication benchmark requires zero in every PST tap domain")
    zero_tap_vector = tuple(0 for _ in study.pst_devices)
    if study.tap_cost(zero_tap_vector) != 0.0:
        raise ValueError("publication benchmark requires exactly zero PST tap cost")
    return zero_tap_vector


def _validated_precomputed_zero_tap_ac(
    study: MatpowerPSTCase,
    precomputed: PrecomputedZeroTapAC,
    target_tap_vector: tuple[int, ...],
) -> MatpowerACOPFResult:
    if not isinstance(precomputed, PrecomputedZeroTapAC):
        raise ValueError(
            "precomputed zero-tap AC requires a PrecomputedZeroTapAC provenance "
            "wrapper; raw MatpowerACOPFResult reuse is unsupported"
        )
    network = study.network
    expected_provenance = (
        network.name,
        network.dataset_version,
        network.source_sha256,
    )
    actual_provenance = (
        precomputed.network_name,
        precomputed.dataset_version,
        precomputed.source_sha256,
    )
    if actual_provenance != expected_provenance:
        raise ValueError(
            "precomputed zero-tap AC provenance does not match the study network"
        )
    result = precomputed.ac_result
    if not isinstance(result, MatpowerACOPFResult):
        raise ValueError("precomputed zero-tap AC wrapper has the wrong result type")
    if not result.tap_vector or any(tap != 0 for tap in result.tap_vector):
        raise ValueError("precomputed AC result must be a zero-tap incumbent")
    if result.status not in {
        "OPTIMAL",
        "TIME_LIMIT_WITH_SOLUTION",
        "SUBOPTIMAL_WITH_SOLUTION",
    }:
        raise ValueError("precomputed zero-tap AC result has no reusable incumbent")
    if (
        not math.isfinite(result.relative_gap)
        or not math.isfinite(result.runtime_seconds)
        or result.relative_gap < 0.0
        or result.runtime_seconds < 0.0
    ):
        raise ValueError("precomputed zero-tap AC gap and runtime must be finite")
    audits = (
        result.max_power_balance_residual_mva,
        result.max_limit_violation,
    )
    if any(not math.isfinite(value) or value < 0.0 or value > 1e-6 for value in audits):
        raise ValueError("precomputed zero-tap AC result failed its physical audit")
    expected_lengths = (
        (len(result.pg_mw), len(study.network.generators)),
        (len(result.qg_mvar), len(study.network.generators)),
        (len(result.vm), len(study.network.buses)),
        (len(result.va_deg), len(study.network.buses)),
        (len(result.branch_from_mva), len(study.network.branches)),
        (len(result.branch_to_mva), len(study.network.branches)),
    )
    if any(actual != expected for actual, expected in expected_lengths):
        raise ValueError("precomputed zero-tap AC result does not match the study dimensions")
    return replace(result, tap_vector=target_tap_vector)


def _timed_ac(study, tap_vector):
    start = time.perf_counter()
    result = solve_fixed_tap_acopf(study, tap_vector)
    return result, time.perf_counter() - start


def _run_method(
    method,
    study,
    zero,
    zero_wall,
    truth,
    truth_audit,
    direct_pool_bundle,
    require_certificate,
    max_spatial_nodes,
    core_weight,
    variable_names,
    direct_time_limit_seconds=300.0,
    direct_ac_time_limit_seconds=60.0,
    luo_max_wall_seconds=1800.0,
    luo_max_iterations=None,
    oracle_ac_time_limit_seconds=300.0,
    scenario_parallel_workers=1,
    scenario_parallel_backend="auto",
    ac_solver_threads_per_worker=1,
    obbt_solver_name="CLARABEL",
    obbt_solver_threads=1,
    direct_misocp_solver_threads=1,
    direct_ac_parallel_workers=1,
    direct_ac_parallel_backend="auto",
    direct_ac_solver_threads_per_worker=1,
    declared_core_budget=None,
    direct_pool_wall_seconds=0.0,
    perspective_obbt_wall_fraction=0.5,
    spatial_continuation_wall_fraction=0.25,
    scenario_load_multipliers=(1.0,),
    nominal_probabilities=(1.0,),
    total_variation_radius=0.0,
    zero_scenario_audit=None,
    load_scenario_set=None,
    luo_initial_tap_policy="master_selected_only",
    perspective_prepass_max_rounds=0,
    perspective_prepass_wall_fraction=0.25,
    partition_reference_max_rounds=0,
    partition_transfer_mode="full",
    use_root_perspective_feasibility_cuts=False,
    use_leaf_parametric_cuts=False,
    leaf_parametric_wall_fraction=0.4,
    leaf_artificial_penalty=1e6,
    leaf_local_parametric_obbt_max_targets=0,
    leaf_local_parametric_obbt_wall_fraction=0.4,
    truth_ac_solver_threads=1,
    perspective_anchor_interaction_order=1,
    fractional_reanchor_interaction_order=None,
    fractional_reanchor_max_rounds=1,
    luo_relative_gap_tolerance=1e-6,
    direct_relative_gap_tolerance=1e-6,
    direct_solver_log_path=None,
    direct_best_bound_stop=None,
    direct_numeric_focus=None,
    branching_certificate_wall_fraction=0.0,
    scenario_worker_max_tasks_per_child=None,
    root_feasibility_cut_max_wall_seconds=5.0,
    use_root_conflict_cuts=False,
    root_conflict_completion_max_wall_seconds=12.0,
    root_conflict_total_max_wall_seconds=180.0,
    root_conflict_dropped_device_indices=(0,),
    root_conflict_min_certified_completions=2,
    root_conflict_target_certified_completions=None,
):
    if method == "B0":
        if zero_scenario_audit is not None:
            return _robust_ac_row(
                "B0",
                zero_scenario_audit,
                exhaustive=False,
                cartesian_tap_vector_count=study.tap_vector_count,
            )
        if zero is None:
            raise RuntimeError("B0 requires a zero-tap AC result")
        return _ac_row(
            "B0",
            zero,
            zero_wall,
            exhaustive=False,
            oracle_calls=1,
            cartesian_tap_vector_count=study.tap_vector_count,
        )
    if method == "B1":
        if truth_audit is None:
            raise RuntimeError("B1 requires an external exhaustive AC audit")
        if isinstance(truth_audit, PGLibRobustACAudit):
            return _robust_ac_row(
                "B1",
                truth_audit,
                exhaustive=True,
                cartesian_tap_vector_count=study.tap_vector_count,
            )
        best, values = pglib_truth_audit_comparator_values(truth_audit)
        return replace(
            _ac_row(
                "B1", best, truth_audit.wall_seconds, exhaustive=True,
                oracle_calls=len(truth_audit.tap_rows),
                cartesian_tap_vector_count=study.tap_vector_count,
            ),
            primary_solver_threads=truth_ac_solver_threads,
            parallel_stage="sequential_fixed_tap_truth_audit",
            ac_solver_threads_per_worker=truth_ac_solver_threads,
            **values,
        )
    if method == "B2":
        bundle = direct_pool_bundle or _DirectPoolBundle(
            scenario_pools=tuple(None for _ in scenario_load_multipliers),
            active_indices=tuple(range(len(scenario_load_multipliers))),
            wall_seconds=direct_pool_wall_seconds,
        )
        direct_kwargs = {
            "time_limit_seconds": direct_time_limit_seconds,
            "ac_time_limit_seconds": direct_ac_time_limit_seconds,
            "relative_gap_tolerance": direct_relative_gap_tolerance,
            "misocp_solver_threads": direct_misocp_solver_threads,
            "ac_parallel_workers": direct_ac_parallel_workers,
            "ac_parallel_backend": direct_ac_parallel_backend,
            "ac_solver_threads_per_worker": (
                direct_ac_solver_threads_per_worker
            ),
        }
        if direct_solver_log_path is not None:
            direct_kwargs["solver_log_path"] = direct_solver_log_path
        if direct_best_bound_stop is not None:
            direct_kwargs["best_bound_stop"] = direct_best_bound_stop
        if direct_numeric_focus is not None:
            direct_kwargs["numeric_focus"] = direct_numeric_focus
        if _is_deterministic_scenario_arguments(
            scenario_load_multipliers,
            nominal_probabilities,
            total_variation_radius,
        ) and load_scenario_set is None:
            direct_kwargs["parametric_obbt_cuts"] = bundle.cut_groups[0]
        else:
            direct_kwargs.update({
                "total_variation_radius": total_variation_radius,
                "scenario_parametric_obbt_cuts": bundle.cut_groups,
            })
            if load_scenario_set is None:
                direct_kwargs.update({
                    "scenario_load_multipliers": tuple(
                        scenario_load_multipliers
                    ),
                    "nominal_probabilities": tuple(nominal_probabilities),
                })
            else:
                direct_kwargs["load_scenario_set"] = load_scenario_set
        direct = solve_matpower_direct_disjunction(study, **direct_kwargs)
        row = _direct_row(
            direct,
            perspective_anchor_count=bundle.anchor_count,
            perspective_obbt_solver_failure_count=bundle.solver_failure_count,
            perspective_obbt_time_limit_count=bundle.time_limit_count,
            perspective_preprocessing_wall_seconds=direct_pool_wall_seconds,
            perspective_obbt_workers_requested=bundle.workers_requested,
            perspective_obbt_workers_effective=bundle.workers_effective,
        )
        return (
            replace(row, declared_core_budget=declared_core_budget)
            if declared_core_budget is not None else row
        )
    luo_kwargs = {
        "method": method,
        "relative_gap_tolerance": (
            1e-3 if method == "B3" else luo_relative_gap_tolerance
        ),
        "max_spatial_nodes": max_spatial_nodes,
        "perspective_core_weight": core_weight,
        "perspective_anchor_interaction_order": (
            perspective_anchor_interaction_order
        ),
        "fractional_reanchor_interaction_order": (
            fractional_reanchor_interaction_order
            if method == "M" else None
        ),
        "fractional_reanchor_max_rounds": (
            fractional_reanchor_max_rounds if method == "M" else 1
        ),
        "parametric_obbt_variable_names": variable_names,
        "require_branching_certificate": (
            require_certificate if method in {"B4", "M"} else False
        ),
        "max_wall_seconds": luo_max_wall_seconds,
        "oracle_ac_time_limit_seconds": oracle_ac_time_limit_seconds,
        "scenario_parallel_workers": scenario_parallel_workers,
        "scenario_parallel_backend": scenario_parallel_backend,
        "scenario_worker_max_tasks_per_child": (
            scenario_worker_max_tasks_per_child
        ),
        "ac_solver_threads_per_worker": ac_solver_threads_per_worker,
        "obbt_solver_name": obbt_solver_name,
        "obbt_solver_threads": obbt_solver_threads,
        "perspective_obbt_wall_fraction": perspective_obbt_wall_fraction,
        "spatial_continuation_wall_fraction": (
            spatial_continuation_wall_fraction
        ),
        "branching_certificate_wall_fraction": (
            branching_certificate_wall_fraction
        ),
        "initial_tap_vector": (
            tuple(0 for _ in study.pst_devices)
            if luo_initial_tap_policy == "zero_tap_then_master"
            else None
        ),
        "initial_ac_incumbent": (
            zero
            if method == "M"
            and luo_initial_tap_policy == "zero_tap_then_master"
            else None
        ),
        "perspective_prepass_max_rounds": perspective_prepass_max_rounds,
        "perspective_prepass_wall_fraction": (
            perspective_prepass_wall_fraction
        ),
        "partition_reference_max_rounds": (
            partition_reference_max_rounds if method == "M" else 0
        ),
        "partition_transfer_mode": (
            partition_transfer_mode if method == "M" else "full"
        ),
        "use_root_perspective_feasibility_cuts": (
            use_root_perspective_feasibility_cuts
            and method in {"B5", "M"}
        ),
        "root_feasibility_cut_max_wall_seconds": (
            root_feasibility_cut_max_wall_seconds
        ),
        "use_root_conflict_cuts": (
            use_root_conflict_cuts and method in {"B5", "M"}
        ),
        "root_conflict_completion_max_wall_seconds": (
            root_conflict_completion_max_wall_seconds
        ),
        "root_conflict_total_max_wall_seconds": (
            root_conflict_total_max_wall_seconds
        ),
        "root_conflict_dropped_device_indices": tuple(
            root_conflict_dropped_device_indices
        ),
        "root_conflict_min_certified_completions": (
            root_conflict_min_certified_completions
        ),
        "root_conflict_target_certified_completions": (
            root_conflict_target_certified_completions
        ),
        "use_leaf_parametric_cuts": (
            use_leaf_parametric_cuts and method in {"B5", "M"}
        ),
        "leaf_parametric_wall_fraction": leaf_parametric_wall_fraction,
        "leaf_artificial_penalty": leaf_artificial_penalty,
        "leaf_local_parametric_obbt_max_targets": (
            leaf_local_parametric_obbt_max_targets
        ),
        "leaf_local_parametric_obbt_wall_fraction": (
            leaf_local_parametric_obbt_wall_fraction
        ),
    }
    if luo_max_iterations is not None:
        luo_kwargs["max_iterations"] = luo_max_iterations
    if not _is_deterministic_scenario_arguments(
        scenario_load_multipliers,
        nominal_probabilities,
        total_variation_radius,
    ) or load_scenario_set is not None:
        luo_kwargs["total_variation_radius"] = total_variation_radius
        if load_scenario_set is None:
            luo_kwargs.update({
                "scenario_load_multipliers": tuple(
                    scenario_load_multipliers
                ),
                "nominal_probabilities": tuple(nominal_probabilities),
            })
        else:
            luo_kwargs["load_scenario_set"] = load_scenario_set
    luo = solve_matpower_luo_decomposition(study, **luo_kwargs)
    row = _luo_row(luo)
    return (
        replace(row, declared_core_budget=declared_core_budget)
        if declared_core_budget is not None else row
    )


def _is_deterministic_scenario_arguments(
    scenario_load_multipliers,
    nominal_probabilities,
    total_variation_radius,
) -> bool:
    return (
        tuple(scenario_load_multipliers) == (1.0,)
        and tuple(nominal_probabilities) == (1.0,)
        and total_variation_radius == 0.0
    )


def _ac_row(
    method,
    result: MatpowerACOPFResult,
    wall,
    *,
    exhaustive,
    oracle_calls,
    cartesian_tap_vector_count,
):
    gap = max(0.0, result.objective - result.lower_bound) / max(abs(result.objective), 1.0)
    status = "PASS" if (
        result.status in {"OPTIMAL", "TIME_LIMIT_WITH_SOLUTION"}
        and result.max_power_balance_residual_mva <= 1e-6
        and result.max_limit_violation <= 1e-6
    ) else "PARTIAL"
    return PGLibPublicationComparatorRow(
        method=method,
        status=status,
        tap_vector=result.tap_vector,
        tap_cost=0.0,
        objective=result.objective,
        lower_bound=result.lower_bound,
        upper_bound=result.objective,
        gap_percent=100.0 * gap,
        ac_balance_residual=result.max_power_balance_residual_mva,
        max_limit_violation=result.max_limit_violation,
        master_iterations=0,
        scenario_oracle_calls=oracle_calls,
        unique_tap_vectors_evaluated=oracle_calls,
        model_solve_count=oracle_calls,
        spatial_nodes=0,
        main_loop_spatial_nodes=0,
        certificate_spatial_nodes=0,
        root_only_oracles=0,
        branching_oracles=0,
        leaves=0,
        obbt_problems=0,
        cuts_by_family=(),
        wall_seconds=wall,
        strict_luo_status="NOT_APPLICABLE",
        integrated_kocuk_luo_status="NOT_APPLICABLE",
        active_path_uses_exhaustive_truth=exhaustive,
        selector_encoding=(
            "EXHAUSTIVE_CARTESIAN_AUDIT" if exhaustive else "NOT_APPLICABLE"
        ),
        selector_binary_count=0,
        cartesian_tap_vector_count=cartesian_tap_vector_count,
        active_path_materialized_tap_vectors=exhaustive,
        perspective_local_copy_count=0,
        perspective_anchor_count=0,
        termination_reason="NOT_APPLICABLE",
        repeated_master_point_count=0,
    )


def _robust_ac_row(
    method: str,
    audit: PGLibRobustACAudit,
    *,
    exhaustive: bool,
    cartesian_tap_vector_count: int,
) -> PGLibPublicationComparatorRow:
    selected_tap = (
        audit.best_feasible_tap_vector
        or audit.tap_rows[0].tap_vector
    )
    selected_row = next(
        row for row in audit.tap_rows if row.tap_vector == selected_tap
    )
    return PGLibPublicationComparatorRow(
        method=method,
        status=audit.status,
        tap_vector=selected_tap,
        tap_cost=0.0,
        objective=audit.upper_bound,
        lower_bound=audit.lower_bound,
        upper_bound=audit.upper_bound,
        gap_percent=audit.gap_percent,
        ac_balance_residual=selected_row.ac_balance_residual,
        max_limit_violation=selected_row.max_limit_violation,
        master_iterations=0,
        scenario_oracle_calls=audit.ac_oracle_calls,
        unique_tap_vectors_evaluated=len(audit.tap_rows),
        model_solve_count=audit.ac_oracle_calls,
        spatial_nodes=0,
        main_loop_spatial_nodes=0,
        certificate_spatial_nodes=0,
        root_only_oracles=0,
        branching_oracles=0,
        leaves=0,
        obbt_problems=0,
        cuts_by_family=(),
        wall_seconds=audit.wall_seconds,
        strict_luo_status="NOT_APPLICABLE",
        integrated_kocuk_luo_status="NOT_APPLICABLE",
        active_path_uses_exhaustive_truth=exhaustive,
        selector_encoding=(
            "EXHAUSTIVE_CARTESIAN_AUDIT" if exhaustive else "NOT_APPLICABLE"
        ),
        selector_binary_count=0,
        cartesian_tap_vector_count=cartesian_tap_vector_count,
        active_path_materialized_tap_vectors=exhaustive,
        perspective_local_copy_count=0,
        perspective_anchor_count=0,
        termination_reason=audit.termination_reason,
        repeated_master_point_count=0,
        primary_solver_threads=audit.solver_threads_per_worker,
        parallel_stage=(
            "tap_scenario_ac_truth_audit"
            if exhaustive else "scenario_ac_baseline"
        ),
        scenario_parallel_workers_requested=(
            audit.parallel_workers_requested
        ),
        scenario_parallel_workers_effective=(
            audit.parallel_workers_effective
        ),
        scenario_parallel_backend=audit.parallel_backend,
        ac_solver_threads_per_worker=audit.solver_threads_per_worker,
        scenario_oracle_batch_wall_seconds=audit.wall_seconds,
        scenario_oracle_work_seconds=audit.work_seconds,
        scenario_oracle_concurrency_ratio=(
            audit.work_seconds / audit.wall_seconds
            if audit.wall_seconds > 0.0 else 1.0
        ),
        scenario_parallel_worker_failure_count=0,
    )


def _direct_row(
    result: MatpowerDirectDisjunctionResult,
    *,
    perspective_anchor_count: int,
    perspective_obbt_solver_failure_count: int = 0,
    perspective_obbt_time_limit_count: int = 0,
    perspective_preprocessing_wall_seconds: float = 0.0,
    perspective_obbt_workers_requested: int = 1,
    perspective_obbt_workers_effective: int = 1,
):
    ac_results = tuple(
        getattr(result, "ac_results", (result.ac_result,))
    )
    scenario_count = int(getattr(result, "scenario_count", len(ac_results)))
    return PGLibPublicationComparatorRow(
        method="B2",
        status=(
            "PARTIAL"
            if perspective_obbt_solver_failure_count
            or perspective_obbt_time_limit_count
            else result.status
        ),
        tap_vector=result.selected_tap_vector,
        tap_cost=0.0,
        objective=result.ac_upper_bound,
        lower_bound=result.lower_bound,
        upper_bound=result.ac_upper_bound,
        gap_percent=100.0 * result.relative_gap,
        ac_balance_residual=max(
            ac.max_power_balance_residual_mva for ac in ac_results
        ),
        max_limit_violation=max(ac.max_limit_violation for ac in ac_results),
        master_iterations=0,
        scenario_oracle_calls=result.ac_oracle_calls,
        unique_tap_vectors_evaluated=1,
        model_solve_count=result.model_solve_count,
        spatial_nodes=0,
        main_loop_spatial_nodes=0,
        certificate_spatial_nodes=0,
        root_only_oracles=0,
        branching_oracles=0,
        leaves=0,
        obbt_problems=0,
        cuts_by_family=(
            ("parametric_obbt", result.parametric_obbt_cut_count),
        ) + (
            ((
                "perspective_obbt_solver_failure",
                perspective_obbt_solver_failure_count,
            ),)
            if perspective_obbt_solver_failure_count
            else ()
        ) + (
            (("perspective_obbt_time_limit", perspective_obbt_time_limit_count),)
            if perspective_obbt_time_limit_count
            else ()
        ),
        wall_seconds=(
            perspective_preprocessing_wall_seconds + result.runtime_seconds
        ),
        strict_luo_status="NOT_APPLICABLE",
        integrated_kocuk_luo_status="NOT_APPLICABLE",
        active_path_uses_exhaustive_truth=result.active_path_uses_exhaustive_truth,
        selector_encoding=result.selector_encoding,
        selector_binary_count=result.selector_binary_count,
        cartesian_tap_vector_count=result.cartesian_tap_vector_count,
        active_path_materialized_tap_vectors=(
            result.active_path_materialized_tap_vectors
        ),
        perspective_local_copy_count=(
            4 * result.selector_binary_count * scenario_count
        ),
        perspective_anchor_count=perspective_anchor_count,
        termination_reason=result.solver_status,
        repeated_master_point_count=0,
        perspective_obbt_workers_requested=(
            perspective_obbt_workers_requested
        ),
        perspective_obbt_workers_effective=(
            perspective_obbt_workers_effective
        ),
        primary_solver_threads=getattr(result, "misocp_solver_threads", 1),
        parallel_stage="selected_tap_ac_recovery",
        scenario_parallel_workers_requested=getattr(
            result,
            "ac_parallel_workers_requested",
            1,
        ),
        scenario_parallel_workers_effective=getattr(
            result,
            "ac_parallel_workers_effective",
            1,
        ),
        scenario_parallel_backend=getattr(
            result,
            "ac_parallel_backend",
            "sequential",
        ),
        ac_solver_threads_per_worker=getattr(
            result,
            "ac_solver_threads_per_worker",
            1,
        ),
        scenario_oracle_batch_wall_seconds=getattr(
            result,
            "ac_recovery_batch_wall_seconds",
            0.0,
        ),
        scenario_oracle_work_seconds=getattr(
            result,
            "ac_recovery_work_seconds",
            0.0,
        ),
        scenario_oracle_concurrency_ratio=getattr(
            result,
            "ac_recovery_concurrency_ratio",
            1.0,
        ),
        scenario_parallel_worker_failure_count=getattr(
            result,
            "ac_parallel_worker_failure_count",
            0,
        ),
    )


def _luo_row(result: MatpowerLuoResult):
    best = tuple(
        oracle for oracle in result.oracles
        if oracle.tap_vector == result.best_tap_vector
    )
    prepass_oracle_calls = getattr(
        result,
        "perspective_prepass_oracle_call_count",
        0,
    )
    leaf_failures = _leaf_parametric_failures(result)
    return PGLibPublicationComparatorRow(
        method=result.method,
        status=(
            "PARTIAL"
            if getattr(result, "leaf_parametric_solver_failure_count", 0)
            or getattr(result, "leaf_parametric_certificate_failure_count", 0)
            or getattr(result, "leaf_parametric_time_limit_count", 0)
            or getattr(
                result,
                "leaf_parametric_refinement_solver_failure_count",
                0,
            )
            or getattr(
                result,
                "leaf_feasibility_cut_solver_failure_count",
                0,
            )
            or getattr(
                result,
                "leaf_feasibility_cut_certificate_failure_count",
                0,
            )
            or getattr(
                result,
                "leaf_feasibility_cut_time_limit_count",
                0,
            )
            or getattr(
                result,
                "leaf_feasibility_cut_refinement_solver_failure_count",
                0,
            )
            or getattr(result, "partition_reference_failure_count", 0)
            or getattr(result, "scenario_parallel_worker_failure_count", 0)
            or getattr(
                result,
                "kocuk_solver_exhausted_recovery_count",
                0,
            )
            else result.status
        ),
        tap_vector=result.best_tap_vector or (),
        tap_cost=result.tap_cost_total,
        objective=result.upper_bound,
        lower_bound=result.lower_bound,
        upper_bound=result.upper_bound,
        gap_percent=100.0 * result.relative_gap,
        ac_balance_residual=max((row.ac_balance_residual for row in best), default=float("inf")),
        max_limit_violation=max((row.ac_limit_violation for row in best), default=float("inf")),
        master_iterations=result.master_iteration_count,
        scenario_oracle_calls=len(result.oracles) + prepass_oracle_calls,
        unique_tap_vectors_evaluated=len(set(result.evaluated_tap_vectors)),
        model_solve_count=(
            result.master_iteration_count
            + len(result.oracles)
            + prepass_oracle_calls
            + getattr(result, "leaf_parametric_attempted_leaf_count", 0)
            + getattr(result, "leaf_parametric_refinement_solve_count", 0)
            + getattr(
                result,
                "leaf_local_parametric_obbt_attempted_problem_count",
                0,
            )
            + getattr(result, "leaf_feasibility_cut_attempted_count", 0)
            + getattr(
                result,
                "leaf_feasibility_cut_refinement_solve_count",
                0,
            )
            + getattr(
                result,
                "leaf_hard_recourse_strengthening_attempted_count",
                0,
            )
            + getattr(
                result,
                "leaf_hard_recourse_strengthening_refinement_solve_count",
                0,
            )
            + getattr(result, "partition_reference_leaf_solve_count", 0)
            + getattr(result, "root_feasibility_cut_attempted_count", 0)
            + sum(
                attempt.attempted_completion_count
                for attempt in getattr(
                    result,
                    "root_conflict_cut_attempts",
                    (),
                )
            )
        ),
        spatial_nodes=result.spatial_node_count,
        main_loop_spatial_nodes=result.main_loop_spatial_nodes,
        certificate_spatial_nodes=result.certificate_spatial_nodes,
        root_only_oracles=result.root_only_oracle_count,
        branching_oracles=result.branching_oracle_count,
        leaves=getattr(
            result,
            "frontier_leaf_count",
            sum(oracle.leaf_count for oracle in result.oracles),
        ),
        obbt_problems=result.obbt_problem_count,
        kocuk_solver_attempt_count=getattr(
            result, "kocuk_solver_attempt_count", 0
        ),
        kocuk_solver_recovered_solve_count=getattr(
            result, "kocuk_solver_recovered_solve_count", 0
        ),
        kocuk_solver_exhausted_recovery_count=getattr(
            result, "kocuk_solver_exhausted_recovery_count", 0
        ),
        cuts_by_family=(
            ("cglp", result.cglp_cut_count),
            ("main_loop_cglp", result.main_loop_cglp_cut_count),
            ("certificate_cglp", result.certificate_cglp_cut_count),
            (
                "root_first_cglp",
                getattr(result, "root_first_cglp_cut_count", 0),
            ),
            (
                "spatial_refinement_cglp",
                getattr(result, "spatial_refinement_cglp_cut_count", 0),
            ),
            ("perspective_master", result.perspective_master_cut_count),
            (
                "selected_perspective_master",
                getattr(result, "selected_perspective_master_cut_count", 0),
            ),
            (
                "selected_perspective_oracle",
                getattr(result, "selected_perspective_oracle_cut_count", 0),
            ),
            (
                "perspective_prepass_master",
                getattr(result, "perspective_prepass_master_cut_count", 0),
            ),
            (
                "perspective_prepass_oracle",
                getattr(result, "perspective_prepass_oracle_cut_count", 0),
            ),
            (
                "partition_reference_round",
                getattr(result, "partition_reference_round_count", 0),
            ),
            (
                "partition_reference_master",
                getattr(result, "partition_reference_master_cut_count", 0),
            ),
            (
                "partition_baseline_master",
                getattr(result, "partition_baseline_master_cut_count", 0),
            ),
            (
                "partition_pareto_master",
                getattr(result, "partition_pareto_master_cut_count", 0),
            ),
            (
                "partition_fractional_reanchor_master",
                getattr(
                    result,
                    "partition_fractional_reanchor_master_cut_count",
                    0,
                ),
            ),
            (
                "partition_fractional_reanchor_round",
                getattr(
                    result,
                    "partition_fractional_reanchor_round_count",
                    0,
                ),
            ),
            (
                "partition_reference_leaf_solve",
                getattr(result, "partition_reference_leaf_solve_count", 0),
            ),
            (
                "partition_reference_distinct_tap",
                getattr(result, "partition_reference_distinct_tap_count", 0),
            ),
            (
                "full_oracle_and_reference_distinct_tap",
                getattr(
                    result,
                    "full_oracle_and_reference_distinct_tap_count",
                    len(set(result.evaluated_tap_vectors)),
                ),
            ),
            (
                "partition_reference_selection_failure",
                getattr(
                    result,
                    "partition_reference_selection_failure_count",
                    0,
                ),
            ),
            (
                "partition_reference_failure",
                getattr(result, "partition_reference_failure_count", 0),
            ),
            (
                "partition_reference_selection_fallback",
                getattr(
                    result,
                    "partition_reference_selection_fallback_count",
                    0,
                ),
            ),
            (
                "leaf_parametric_master",
                getattr(result, "leaf_parametric_master_cut_count", 0),
            ),
            (
                "leaf_parametric_oracle",
                getattr(result, "leaf_parametric_attempted_leaf_count", 0),
            ),
            (
                "leaf_parametric_artificial",
                getattr(result, "leaf_parametric_artificial_leaf_count", 0),
            ),
            (
                "leaf_parametric_dual_rows",
                getattr(
                    result,
                    "leaf_parametric_softened_dual_row_count",
                    0,
                ),
            ),
            (
                "leaf_parametric_refinement_solve",
                getattr(result, "leaf_parametric_refinement_solve_count", 0),
            ),
            (
                "leaf_parametric_refined_leaf",
                getattr(result, "leaf_parametric_refined_leaf_count", 0),
            ),
            (
                "leaf_parametric_refinement_solver_failure",
                getattr(
                    result,
                    "leaf_parametric_refinement_solver_failure_count",
                    0,
                ),
            ),
            (
                "leaf_local_parametric_obbt_candidate",
                getattr(
                    result,
                    "leaf_local_parametric_obbt_candidate_count",
                    0,
                ),
            ),
            (
                "leaf_local_parametric_obbt_attempt",
                getattr(
                    result,
                    "leaf_local_parametric_obbt_attempted_problem_count",
                    0,
                ),
            ),
            (
                "leaf_local_parametric_obbt_cut",
                getattr(result, "leaf_local_parametric_obbt_cut_count", 0),
            ),
            (
                "leaf_feasibility_cut_attempt",
                getattr(result, "leaf_feasibility_cut_attempted_count", 0),
            ),
            (
                "leaf_feasibility_cut_required",
                getattr(result, "leaf_feasibility_cut_required_count", 0),
            ),
            (
                "leaf_feasibility_cut",
                getattr(result, "leaf_feasibility_cut_count", 0),
            ),
            (
                "leaf_feasibility_cut_refinement_solve",
                getattr(
                    result,
                    "leaf_feasibility_cut_refinement_solve_count",
                    0,
                ),
            ),
            (
                "leaf_hard_recourse_strengthening_attempt",
                getattr(
                    result,
                    "leaf_hard_recourse_strengthening_attempted_count",
                    0,
                ),
            ),
            (
                "leaf_hard_recourse_strengthening_cut",
                getattr(
                    result,
                    "leaf_hard_recourse_strengthening_cut_count",
                    0,
                ),
            ),
            (
                "leaf_hard_recourse_strengthening_refinement_solve",
                getattr(
                    result,
                    "leaf_hard_recourse_strengthening_refinement_solve_count",
                    0,
                ),
            ),
            ("parametric_obbt", result.parametric_obbt_cut_count),
            ("cycle", result.cycle_cut_count),
        ) + (
            ((
                "leaf_hard_recourse_strengthening_solver_failure",
                getattr(
                    result,
                    "leaf_hard_recourse_strengthening_solver_failure_count",
                    0,
                ),
            ),)
            if getattr(
                result,
                "leaf_hard_recourse_strengthening_solver_failure_count",
                0,
            )
            else ()
        ) + (
            ((
                "leaf_hard_recourse_strengthening_certificate_failure",
                getattr(
                    result,
                    "leaf_hard_recourse_strengthening_certificate_failure_count",
                    0,
                ),
            ),)
            if getattr(
                result,
                "leaf_hard_recourse_strengthening_certificate_failure_count",
                0,
            )
            else ()
        ) + (
            ((
                "leaf_hard_recourse_strengthening_time_limit",
                getattr(
                    result,
                    "leaf_hard_recourse_strengthening_time_limit_count",
                    0,
                ),
            ),)
            if getattr(
                result,
                "leaf_hard_recourse_strengthening_time_limit_count",
                0,
            )
            else ()
        ) + (
            ((
                "leaf_hard_recourse_strengthening_refinement_solver_failure",
                getattr(
                    result,
                    "leaf_hard_recourse_strengthening_refinement_solver_failure_count",
                    0,
                ),
            ),)
            if getattr(
                result,
                "leaf_hard_recourse_strengthening_refinement_solver_failure_count",
                0,
            )
            else ()
        ) + (
            (
                (
                    "root_feasibility_cut_attempt",
                    getattr(result, "root_feasibility_cut_attempted_count", 0),
                ),
                (
                    "root_feasibility_cut",
                    getattr(result, "root_feasibility_cut_count", 0),
                ),
                (
                    "root_feasibility_cut_fallback_no_good",
                    getattr(
                        result,
                        "root_feasibility_cut_fallback_no_good_count",
                        0,
                    ),
                ),
            )
            if getattr(result, "root_feasibility_cut_enabled", False)
            else ()
        ) + (
            (
                (
                    "root_conflict_cut_attempt",
                    getattr(result, "root_conflict_cut_attempted_count", 0),
                ),
                (
                    "root_conflict_cut",
                    getattr(result, "root_conflict_cut_count", 0),
                ),
                (
                    "root_conflict_certified_completion",
                    getattr(
                        result,
                        "root_conflict_certified_completion_count",
                        0,
                    ),
                ),
                (
                    "root_conflict_cut_fallback_no_good",
                    getattr(
                        result,
                        "root_conflict_cut_fallback_no_good_count",
                        0,
                    ),
                ),
            )
            if getattr(result, "root_conflict_cut_enabled", False)
            else ()
        ) + (
            (("feasibility_no_good", result.feasibility_no_good_cut_count),)
            if result.feasibility_no_good_cut_count
            else ()
        ) + (
            (("obbt_solver_failure", result.obbt_solver_failure_count),)
            if result.obbt_solver_failure_count
            else ()
        ) + (
            ((
                "selected_perspective_solver_recovered_cut",
                getattr(
                    result,
                    "selected_perspective_solver_recovered_cut_count",
                    0,
                ),
            ),)
            if getattr(
                result,
                "selected_perspective_solver_recovered_cut_count",
                0,
            )
            else ()
        ) + (
            ((
                "selected_perspective_solver_failure",
                getattr(
                    result,
                    "selected_perspective_solver_failure_count",
                    0,
                ),
            ),)
            if getattr(result, "selected_perspective_solver_failure_count", 0)
            else ()
        ) + (
            ((
                "selected_perspective_time_limit",
                getattr(result, "selected_perspective_time_limit_count", 0),
            ),)
            if getattr(result, "selected_perspective_time_limit_count", 0)
            else ()
        ) + (
            ((
                "perspective_prepass_solver_failure",
                getattr(
                    result,
                    "perspective_prepass_solver_failure_count",
                    0,
                ),
            ),)
            if getattr(result, "perspective_prepass_solver_failure_count", 0)
            else ()
        ) + (
            ((
                "perspective_prepass_time_limit",
                getattr(result, "perspective_prepass_time_limit_count", 0),
            ),)
            if getattr(result, "perspective_prepass_time_limit_count", 0)
            else ()
        ) + (
            ((
                "leaf_parametric_solver_failure",
                getattr(result, "leaf_parametric_solver_failure_count", 0),
            ),)
            if getattr(result, "leaf_parametric_solver_failure_count", 0)
            else ()
        ) + (
            ((
                "leaf_parametric_certificate_failure",
                getattr(
                    result,
                    "leaf_parametric_certificate_failure_count",
                    0,
                ),
            ),)
            if getattr(
                result,
                "leaf_parametric_certificate_failure_count",
                0,
            )
            else ()
        ) + (
            ((
                "leaf_parametric_time_limit",
                getattr(result, "leaf_parametric_time_limit_count", 0),
            ),)
            if getattr(result, "leaf_parametric_time_limit_count", 0)
            else ()
        ) + (
            ((
                "leaf_local_parametric_obbt_solver_failure",
                getattr(
                    result,
                    "leaf_local_parametric_obbt_solver_failure_count",
                    0,
                ),
            ),)
            if getattr(
                result,
                "leaf_local_parametric_obbt_solver_failure_count",
                0,
            )
            else ()
        ) + (
            ((
                "leaf_local_parametric_obbt_rejected",
                getattr(
                    result,
                    "leaf_local_parametric_obbt_rejected_cut_count",
                    0,
                ),
            ),)
            if getattr(
                result,
                "leaf_local_parametric_obbt_rejected_cut_count",
                0,
            )
            else ()
        ) + (
            ((
                "leaf_local_parametric_obbt_time_limit",
                getattr(
                    result,
                    "leaf_local_parametric_obbt_time_limit_count",
                    0,
                ),
            ),)
            if getattr(
                result,
                "leaf_local_parametric_obbt_time_limit_count",
                0,
            )
            else ()
        ) + (
            ((
                "leaf_feasibility_cut_solver_failure",
                getattr(
                    result,
                    "leaf_feasibility_cut_solver_failure_count",
                    0,
                ),
            ),)
            if getattr(
                result,
                "leaf_feasibility_cut_solver_failure_count",
                0,
            )
            else ()
        ) + (
            ((
                "leaf_feasibility_cut_certificate_failure",
                getattr(
                    result,
                    "leaf_feasibility_cut_certificate_failure_count",
                    0,
                ),
            ),)
            if getattr(
                result,
                "leaf_feasibility_cut_certificate_failure_count",
                0,
            )
            else ()
        ) + (
            ((
                "leaf_feasibility_cut_time_limit",
                getattr(
                    result,
                    "leaf_feasibility_cut_time_limit_count",
                    0,
                ),
            ),)
            if getattr(result, "leaf_feasibility_cut_time_limit_count", 0)
            else ()
        ) + (
            ((
                "leaf_feasibility_cut_refinement_solver_failure",
                getattr(
                    result,
                    "leaf_feasibility_cut_refinement_solver_failure_count",
                    0,
                ),
            ),)
            if getattr(
                result,
                "leaf_feasibility_cut_refinement_solver_failure_count",
                0,
            )
            else ()
        ) + (
            ((
                "perspective_obbt_solver_failure",
                result.perspective_obbt_solver_failure_count,
            ),)
            if result.perspective_obbt_solver_failure_count
            else ()
        ) + (
            ((
                "perspective_obbt_time_limit",
                result.perspective_obbt_time_limit_count,
            ),)
            if result.perspective_obbt_time_limit_count
            else ()
        ),
        wall_seconds=result.wall_seconds,
        strict_luo_status=result.strict_luo_status,
        integrated_kocuk_luo_status=result.integrated_kocuk_luo_status,
        active_path_uses_exhaustive_truth=result.active_path_uses_exhaustive_truth,
        selector_encoding=result.selector_encoding,
        selector_binary_count=result.selector_binary_count,
        cartesian_tap_vector_count=result.cartesian_tap_vector_count,
        active_path_materialized_tap_vectors=(
            result.active_path_materialized_tap_vectors
        ),
        perspective_local_copy_count=result.perspective_local_copy_count,
        perspective_anchor_count=result.perspective_anchor_count,
        termination_reason=result.termination_reason,
        repeated_master_point_count=result.repeated_master_point_count,
        master_model_build_count=getattr(
            result,
            "master_model_build_count",
            0,
        ),
        master_logical_solve_count=getattr(
            result,
            "master_logical_solve_count",
            0,
        ),
        master_reoptimization_count=getattr(
            result,
            "master_reoptimization_count",
            0,
        ),
        perspective_obbt_workers_requested=getattr(
            result,
            "perspective_obbt_workers_requested",
            1,
        ),
        perspective_obbt_workers_effective=getattr(
            result,
            "perspective_obbt_workers_effective",
            1,
        ),
        primary_solver_threads=getattr(
            result,
            "ac_solver_threads_per_worker",
            1,
        ),
        parallel_stage="scenario_preprocessing_and_fixed_tap_oracles",
        scenario_parallel_workers_requested=getattr(
            result,
            "scenario_parallel_workers_requested",
            1,
        ),
        scenario_parallel_workers_effective=getattr(
            result,
            "scenario_parallel_workers_effective",
            1,
        ),
        scenario_parallel_backend=getattr(
            result,
            "scenario_parallel_backend",
            "sequential",
        ),
        ac_solver_threads_per_worker=getattr(
            result,
            "ac_solver_threads_per_worker",
            1,
        ),
        scenario_oracle_batch_wall_seconds=getattr(
            result,
            "scenario_oracle_batch_wall_seconds",
            0.0,
        ),
        scenario_oracle_work_seconds=getattr(
            result,
            "scenario_oracle_work_seconds",
            0.0,
        ),
        scenario_oracle_concurrency_ratio=getattr(
            result,
            "scenario_oracle_concurrency_ratio",
            1.0,
        ),
        dual_backed_leaves=getattr(
            result,
            "dual_backed_leaf_count",
            sum(oracle.leaf_count for oracle in result.oracles),
        ),
        certified_infeasible_leaves=getattr(
            result,
            "certified_infeasible_leaf_count",
            0,
        ),
        missing_dual_leaves=getattr(result, "missing_dual_leaf_count", 0),
        scenario_parallel_worker_failure_count=getattr(
            result,
            "scenario_parallel_worker_failure_count",
            0,
        ),
        root_first_cglp_cuts=getattr(
            result, "root_first_cglp_cut_count", 0
        ),
        spatial_refinement_cglp_cuts=getattr(
            result, "spatial_refinement_cglp_cut_count", 0
        ),
        root_snapshot_oracles=getattr(
            result, "root_snapshot_oracle_count", 0
        ),
        root_phase_work_seconds=getattr(
            result, "root_phase_work_seconds", 0.0
        ),
        branch_phase_work_seconds=getattr(
            result, "branch_phase_work_seconds", 0.0
        ),
        spatial_continuation_wall_fraction=getattr(
            result, "spatial_continuation_wall_fraction", None
        ),
        continuation_budget_oracles=getattr(
            result, "continuation_budget_oracle_count", 0
        ),
        leaf_parametric_max_dual_objective_gap=getattr(
            result, "leaf_parametric_max_dual_objective_gap", None
        ),
        leaf_parametric_max_dual_relative_gap=getattr(
            result, "leaf_parametric_max_dual_relative_gap", None
        ),
        leaf_parametric_failures=leaf_failures,
        leaf_local_parametric_obbt_work_seconds=getattr(
            result,
            "leaf_local_parametric_obbt_work_seconds",
            0.0,
        ),
        leaf_feasibility_cut_max_dual_objective_gap=getattr(
            result,
            "leaf_feasibility_cut_max_dual_objective_gap",
            None,
        ),
        leaf_feasibility_cut_max_dual_relative_gap=getattr(
            result,
            "leaf_feasibility_cut_max_dual_relative_gap",
            None,
        ),
        leaf_feasibility_cut_min_anchor_margin=getattr(
            result,
            "leaf_feasibility_cut_min_anchor_margin",
            None,
        ),
        root_feasibility_cut_enabled=getattr(
            result,
            "root_feasibility_cut_enabled",
            False,
        ),
        root_feasibility_cut_attempts=getattr(
            result,
            "root_feasibility_cut_attempted_count",
            0,
        ),
        root_feasibility_cuts=getattr(
            result,
            "root_feasibility_cut_count",
            0,
        ),
        root_feasibility_cut_fallback_no_goods=getattr(
            result,
            "root_feasibility_cut_fallback_no_good_count",
            0,
        ),
        root_feasibility_cut_solver_failures=getattr(
            result,
            "root_feasibility_cut_solver_failure_count",
            0,
        ),
        root_feasibility_cut_certificate_failures=getattr(
            result,
            "root_feasibility_cut_certificate_failure_count",
            0,
        ),
        root_feasibility_cut_time_limits=getattr(
            result,
            "root_feasibility_cut_time_limit_count",
            0,
        ),
        root_feasibility_cut_work_seconds=getattr(
            result,
            "root_feasibility_cut_work_seconds",
            0.0,
        ),
        root_feasibility_cut_max_dual_objective_gap=getattr(
            result,
            "root_feasibility_cut_max_dual_objective_gap",
            None,
        ),
        root_feasibility_cut_max_dual_relative_gap=getattr(
            result,
            "root_feasibility_cut_max_dual_relative_gap",
            None,
        ),
        root_feasibility_cut_min_anchor_margin=getattr(
            result,
            "root_feasibility_cut_min_anchor_margin",
            None,
        ),
        root_feasibility_cut_max_wall_seconds=getattr(
            result,
            "root_feasibility_cut_max_wall_seconds",
            5.0,
        ),
        root_feasibility_cut_records=tuple(
            getattr(result, "root_feasibility_cuts", ())
        ),
        root_feasibility_cut_attempt_records=tuple(
            {
                "scenario_name": attempt.scenario_name,
                "tap_vector": tuple(attempt.tap_vector),
                "root_solver_status": attempt.root_solver_status,
                "status": attempt.status,
                "failure_reason": attempt.failure_reason,
                "wall_seconds": attempt.wall_seconds,
                "numerical_profile": attempt.numerical_profile,
                "primal_slack": attempt.primal_slack,
                "dual_objective": attempt.dual_objective,
                "dual_objective_gap": attempt.dual_objective_gap,
                "dual_relative_gap": attempt.dual_relative_gap,
                "anchor_value": attempt.anchor_value,
            }
            for attempt in getattr(
                result,
                "root_feasibility_cut_attempts",
                (),
            )
        ),
        root_feasibility_cut_failure_reasons=tuple(
            attempt.failure_reason
            for attempt in getattr(
                result,
                "root_feasibility_cut_attempts",
                (),
            )
            if attempt.failure_reason is not None
        ),
        root_conflict_cut_enabled=getattr(
            result,
            "root_conflict_cut_enabled",
            False,
        ),
        root_conflict_cut_attempts=getattr(
            result,
            "root_conflict_cut_attempted_count",
            0,
        ),
        root_conflict_cuts=getattr(
            result,
            "root_conflict_cut_count",
            0,
        ),
        root_conflict_cut_fallback_no_goods=getattr(
            result,
            "root_conflict_cut_fallback_no_good_count",
            0,
        ),
        root_conflict_cut_work_seconds=getattr(
            result,
            "root_conflict_cut_work_seconds",
            0.0,
        ),
        root_conflict_certified_completions=getattr(
            result,
            "root_conflict_certified_completion_count",
            0,
        ),
        root_conflict_excluded_pure_selectors=getattr(
            result,
            "root_conflict_excluded_pure_selector_count",
            0,
        ),
        root_conflict_completion_max_wall_seconds=getattr(
            result,
            "root_conflict_completion_max_wall_seconds",
            12.0,
        ),
        root_conflict_total_max_wall_seconds=getattr(
            result,
            "root_conflict_total_max_wall_seconds",
            180.0,
        ),
        root_conflict_dropped_device_indices=tuple(
            getattr(result, "root_conflict_dropped_device_indices", ())
        ),
        root_conflict_target_certified_completions=getattr(
            result,
            "root_conflict_target_certified_completions",
            6,
        ),
        root_conflict_anchor_first=getattr(
            result,
            "root_conflict_anchor_first",
            True,
        ),
        root_conflict_cut_records=tuple(
            getattr(result, "root_conflict_cuts", ())
        ),
        root_conflict_cut_attempt_records=tuple(
            {
                "status": attempt.status,
                "failure_reason": attempt.failure_reason,
                "scenario_name": attempt.scenario_name,
                "anchor_tap_vector": tuple(attempt.anchor_tap_vector),
                "dropped_device_index": attempt.dropped_device_index,
                "fixed_device_indices": tuple(attempt.fixed_device_indices),
                "required_completion_count": (
                    attempt.required_completion_count
                ),
                "attempted_completion_count": (
                    attempt.attempted_completion_count
                ),
                "certified_infeasible_completion_count": (
                    attempt.certified_infeasible_completion_count
                ),
                "wall_seconds": attempt.wall_seconds,
                "completion_certificates": tuple(
                    {
                        "tap_vector": tuple(certificate.tap_vector),
                        "status": certificate.status,
                        "solver_status": certificate.solver_status,
                        "lower_bound": certificate.lower_bound,
                        "wall_seconds": certificate.wall_seconds,
                        "time_limit_reached": (
                            certificate.time_limit_reached
                        ),
                        "obbt_problem_count": (
                            certificate.obbt_problem_count
                        ),
                        "cycle_cut_count": (
                            certificate.cycle_mccormick_cut_count
                            + certificate.cycle_discretized_mccormick_cut_count
                            + certificate.cycle_sdp_cut_count
                        ),
                        "edge_minor_cut_count": (
                            certificate.edge_minor_cut_count
                        ),
                        "angle_envelope_count": (
                            certificate.angle_envelope_count
                        ),
                    }
                    for certificate in attempt.completion_certificates
                ),
            }
            for attempt in getattr(
                result,
                "root_conflict_cut_attempts",
                (),
            )
        ),
        partition_transfer_mode=getattr(
            result,
            "partition_transfer_mode",
            "not_applicable",
        ),
        partition_reference_distinct_taps=getattr(
            result,
            "partition_reference_distinct_tap_count",
            0,
        ),
        full_oracle_and_reference_distinct_taps=getattr(
            result,
            "full_oracle_and_reference_distinct_tap_count",
            len(set(result.evaluated_tap_vectors)),
        ),
        full_oracle_and_reference_tap_fraction=getattr(
            result,
            "full_oracle_and_reference_tap_fraction",
            len(set(result.evaluated_tap_vectors))
            / result.cartesian_tap_vector_count,
        ),
        branching_certificate_status=getattr(
            result,
            "branching_certificate_status",
            "NOT_APPLICABLE",
        ),
        branching_certificate_solved_nodes=getattr(
            result,
            "branching_certificate_solved_nodes",
            0,
        ),
    )


def _leaf_parametric_failures(result) -> tuple[PGLibLeafParametricFailure, ...]:
    records = []
    for oracle in result.oracles:
        bundle = getattr(oracle, "leaf_parametric_bundle", None)
        if bundle is None:
            continue
        for failure in bundle.failures:
            records.append(PGLibLeafParametricFailure(
                scenario_name=oracle.scenario_name,
                tap_vector=tuple(oracle.tap_vector),
                leaf_id=failure.leaf_id,
                reason=failure.reason,
                fixed_node_status=failure.fixed_node_status,
                primal_objective=failure.primal_objective,
                dual_objective_gap=failure.dual_objective_gap,
                dual_relative_gap=failure.dual_relative_gap,
                artificial_slack=failure.artificial_slack,
                selected_closure_gap=failure.selected_closure_gap,
                solver_status=failure.solver_status,
                numerical_profile=failure.numerical_profile,
            ))
    return tuple(records)


def _benchmark_status(rows, truth, require_nonzero_truth):
    algorithms = tuple(
        row for row in rows if row.method in {"B3", "B4", "B5", "M"}
    )
    has_external_truth_row = any(row.method == "B1" for row in rows)
    if truth is None or not has_external_truth_row or not algorithms:
        return "PARTIAL"
    correct = all(
        row.tap_vector == truth.tap_vector
        and abs(row.objective - truth.objective) / max(abs(truth.objective), 1.0) <= 1e-6
        for row in algorithms
    )
    return "PASS" if (
        rows
        and all(row.status == "PASS" for row in rows)
        and correct
        and (not require_nonzero_truth or any(tap != 0 for tap in truth.tap_vector))
    ) else "PARTIAL"


def _placement_fields(evidence):
    if evidence is None:
        return "predeclared_external", "no_discrete_optimum_used", ()
    return (
        evidence.rule,
        evidence.information_scope,
        tuple((score.branch_index, score.loading_ratio) for score in evidence.scores),
    )


def render_pglib_publication_benchmark_report(
    result: PGLibPublicationBenchmarkResult,
) -> str:
    rows_by_method = {row.method: row for row in result.rows}
    has_obbt_failures = any(
        row.cuts_by_family_dict.get("obbt_solver_failure", 0)
        + row.cuts_by_family_dict.get("perspective_obbt_solver_failure", 0)
        for row in result.rows
    )
    has_pobbt_time_limits = any(
        row.cuts_by_family_dict.get("perspective_obbt_time_limit", 0)
        for row in result.rows
    )
    feasibility_no_good_count = sum(
        row.cuts_by_family_dict.get("feasibility_no_good", 0)
        for row in result.rows
    )
    comparator_header = (
        "| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | "
        "Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | "
        "Certificate nodes | OBBT | OBBT failures | pOBBT | Time (s) |"
        if has_obbt_failures
        else "| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | "
        "Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | "
        "Certificate nodes | OBBT | pOBBT | Time (s) |"
    )
    comparator_rule = (
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | "
        "---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
        if has_obbt_failures
        else "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | "
        "---: | ---: | ---: | ---: | ---: | ---: | ---: |"
    )
    if has_pobbt_time_limits:
        comparator_header = comparator_header.replace(
            "| pOBBT | Time (s) |",
            "| pOBBT limited | pOBBT | Time (s) |",
        )
        comparator_rule += " ---: |"
    lines = [
        f"# {result.case} PST Comparator Gate",
        "",
        f"Status: {result.status}",
        "Trans readiness: PARTIAL",
        "",
        "## Immutable Input",
        "",
        f"- dataset: `PGLib-OPF {result.dataset_version}`",
        f"- SHA-256: `{result.source_sha256}`",
        f"- PST branches: `{result.pst_branch_indices}`",
        f"- PST on cycle: `{result.pst_on_cycle}`",
        f"- tap domains: `{result.tap_domains}`",
        f"- direct tap cost: `{result.direct_tap_cost}`",
        f"- placement rule: `{result.placement_rule}`",
        f"- placement information: `{result.placement_information_scope}`",
        "",
        "## Comparator Results",
        "",
        comparator_header,
        comparator_rule,
    ]
    if result.run_configuration:
        comparator_index = lines.index("## Comparator Results")
        configuration_lines = [
            "## Run Configuration",
            "",
            *(
                f"- {key}: `{value}`"
                for key, value in result.run_configuration
            ),
            "",
        ]
        lines = (
            lines[:comparator_index]
            + configuration_lines
            + lines[comparator_index:]
        )
    for row in result.rows:
        prefix = (
            f"| {row.method} | {row.status} | {row.tap_vector} | "
            f"{_finite_text(row.upper_bound, '.6f')} | "
            f"{_finite_text(row.lower_bound, '.6f')} | "
            f"{_finite_text(row.gap_percent, '.6f')} | "
            f"{_finite_text(row.ac_balance_residual, '.3e')} | "
            f"{_finite_text(row.max_limit_violation, '.3e')} | "
            f"{row.master_iterations} | "
            f"{row.unique_tap_vectors_evaluated} | {row.root_only_oracles} | "
            f"{row.branching_oracles} | {row.main_loop_spatial_nodes} | "
            f"{row.certificate_spatial_nodes} | {row.obbt_problems} | "
        )
        failure_count = (
            row.cuts_by_family_dict.get("obbt_solver_failure", 0)
            + row.cuts_by_family_dict.get("perspective_obbt_solver_failure", 0)
        )
        failure_cell = (
            f"{failure_count} | "
            if has_obbt_failures
            else ""
        )
        time_limit_cell = (
            f"{row.cuts_by_family_dict.get('perspective_obbt_time_limit', 0)} | "
            if has_pobbt_time_limits
            else ""
        )
        lines.append(
            prefix
            + failure_cell
            + time_limit_cell
            + f"{row.cuts_by_family_dict.get('parametric_obbt', 0)} | "
            f"{row.wall_seconds:.3f} |"
        )
    if result.zero_tap_scenario_audit is not None:
        lines.extend((
            "",
            *render_pglib_robust_ac_audit(
                result.zero_tap_scenario_audit,
                heading="## Robust B0 Zero-Tap Audit",
            ),
        ))
    if result.truth_tap_audit is not None:
        truth_lines = (
            render_pglib_robust_ac_audit(
                result.truth_tap_audit,
                heading="## Robust B1 Tap Truth Audit",
            )
            if isinstance(result.truth_tap_audit, PGLibRobustACAudit)
            else render_pglib_ac_truth_audit(result.truth_tap_audit)
        )
        lines.extend(("", *truth_lines))
    lines.extend((
        "",
        "## Factorization Evidence",
        "",
        "| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |",
        "| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |",
    ))
    lines.extend(
        f"| {row.method} | {row.selector_encoding} | {row.selector_binary_count} | "
        f"{row.cartesian_tap_vector_count} | "
        f"{row.active_path_materialized_tap_vectors} | "
        f"{row.perspective_local_copy_count} | {row.perspective_anchor_count} | "
        f"{row.termination_reason} | {row.repeated_master_point_count} |"
        for row in result.rows
    )
    resource_rows = tuple(
        row for row in result.rows
        if row.method in {"B2", "B3", "B4", "B5", "M"}
    )
    if resource_rows:
        lines.extend((
            "",
            "## Solver Resources",
            "",
            "| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |",
            "| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ))
        lines.extend(
            f"| {row.method} | "
            f"{row.declared_core_budget if row.declared_core_budget is not None else 'NA'} | "
            f"{row.primary_solver_threads} | {row.parallel_stage} | "
            f"{row.scenario_parallel_backend} | "
            f"{row.scenario_parallel_workers_requested} | "
            f"{row.scenario_parallel_workers_effective} | "
            f"{row.ac_solver_threads_per_worker} | "
            f"{row.scenario_oracle_batch_wall_seconds:.3f} | "
            f"{row.scenario_oracle_work_seconds:.3f} | "
            f"{row.scenario_oracle_concurrency_ratio:.3f} | "
            f"{row.scenario_parallel_worker_failure_count} |"
            for row in resource_rows
        )
    feasibility_rows = tuple(
        row
        for row in result.rows
        if row.cuts_by_family_dict.get("leaf_feasibility_cut_attempt", 0)
    )
    if feasibility_rows:
        lines.extend((
            "",
            "## Leaf Feasibility Regions",
            "",
            "| Method | Attempts | Required | Accepted | Max absolute dual gap | Max relative dual gap | Min anchor margin |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ))
        lines.extend(
            f"| {row.method} | "
            f"{row.cuts_by_family_dict.get('leaf_feasibility_cut_attempt', 0)} | "
            f"{row.cuts_by_family_dict.get('leaf_feasibility_cut_required', 0)} | "
            f"{row.cuts_by_family_dict.get('leaf_feasibility_cut', 0)} | "
            f"{_finite_text(row.leaf_feasibility_cut_max_dual_objective_gap, '.3e')} | "
            f"{_finite_text(row.leaf_feasibility_cut_max_dual_relative_gap, '.3e')} | "
            f"{_finite_text(row.leaf_feasibility_cut_min_anchor_margin, '.3e')} |"
            for row in feasibility_rows
        )
    leaf_failures = tuple(
        (row.method, failure)
        for row in result.rows
        for failure in row.leaf_parametric_failures
    )
    if leaf_failures:
        lines.extend((
            "",
            "## Leaf Certificate Failures",
            "",
            "| Method | Scenario | Tap | Leaf | Reason | Fixed status | Dual status | Profile | Primal | Absolute gap | Relative gap | Artificial slack | Closure gap |",
            "| --- | --- | ---: | ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
        ))
        lines.extend(
            f"| {method} | {failure.scenario_name} | {failure.tap_vector} | "
            f"{failure.leaf_id} | {failure.reason} | "
            f"{failure.fixed_node_status} | {failure.solver_status} | "
            f"{failure.numerical_profile} | "
            f"{_finite_text(failure.primal_objective, '.9g')} | "
            f"{_finite_text(failure.dual_objective_gap, '.3e')} | "
            f"{_finite_text(failure.dual_relative_gap, '.3e')} | "
            f"{_finite_text(failure.artificial_slack, '.3e')} | "
            f"{_finite_text(failure.selected_closure_gap, '.3e')} |"
            for method, failure in leaf_failures
        )
    lines.extend(("", "## Interpretation", ""))
    if (
        "B1" in rows_by_method
        and result.truth_tap_vector is not None
        and result.truth_objective is not None
    ):
        lines.append(
            f"The external B1 audit selects tap `{result.truth_tap_vector}` "
            f"with objective `{result.truth_objective:.9f}`."
        )
    b2_description = (
        "B2 is one factorized per-PST one-hot MISOCP and recovers the same "
        "selected tap in each active AC scenario."
        if "scenario_count_declared" in result.run_configuration_dict
        else "B2 is one factorized per-PST one-hot MISOCP and recovers AC only "
        "for its selected tap."
    )
    if "B1" in rows_by_method and "B2" in rows_by_method:
        lines.append(
            "B1 is the only row that materializes the Cartesian tap product. "
            + b2_description
        )
    elif "B1" in rows_by_method:
        lines.append(
            "B1 is the only row that materializes the Cartesian tap product."
        )
    elif "B2" in rows_by_method:
        lines.append(b2_description)
    if "B5" in rows_by_method and "M" in rows_by_method:
        lines.append(
            "B5 retains M's perspective and pOBBT strengthening but prohibits "
            "child spatial nodes; M permits the solver-backed Kocuk spatial tree "
            "in the active Luo loop."
        )
    elif "B5" in rows_by_method:
        lines.append(
            "B5 retains perspective and pOBBT strengthening but prohibits child "
            "spatial nodes."
        )
    elif "M" in rows_by_method:
        lines.append(
            "M permits the solver-backed Kocuk spatial tree in the active Luo loop."
        )
    if "M" in rows_by_method:
        lines.append(
            f"This run records `{rows_by_method['M'].branching_oracles}` M branching "
            "oracles; zero means the case supplies no spatial-branching benefit "
            "evidence."
        )
    if any(row.method in {"B3", "B4", "B5", "M"} for row in resource_rows):
        lines.append(
            "Scenario parallelism changes only the execution schedule: every "
            "active scenario oracle is solved, and cuts are aggregated in the "
            "declared scenario order."
        )
    if "B2" in rows_by_method:
        lines.append(
            "B2 caps its extensive-form MISOCP threads and its selected-tap AC "
            "recovery under the recorded stagewise resource profile."
        )
    if has_pobbt_time_limits:
        lines.append(
            "A pOBBT wall limit retains every certified cut completed before "
            "expiry and skips the remaining strengthening problems; the resulting "
            "relaxation stays valid but the row is reported as PARTIAL."
        )
    if feasibility_no_good_count:
        lines.append(
            f"This run installs `{feasibility_no_good_count}` exact no-good "
            "feasibility cuts for first-stage tap vectors with a global AC "
            "infeasibility proof; no time-limited vector is excluded."
        )
    lines.extend((
        "Certificate work is reported separately and is disabled in performance comparisons.",
        "This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.",
    ))
    return "\n".join(lines) + "\n"
