from __future__ import annotations
import itertools
import multiprocessing
import math
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from math import inf
from typing import Literal, Sequence
from .luo_mehrotra_decomposition import (
    ScenarioCut,
    ScenarioNodeCut,
    aggregate_scenario_cuts,
    solve_worst_case_distribution,
)
from .matpower_acopf import (
    MatpowerACOPFResult,
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    build_unsolved_matpower_acopf_result,
    solve_fixed_tap_acopf,
)
from .matpower_cglp import (
    fixed_product_selector_region,
    product_selector_complement_region,
    solve_matpower_local_cglp,
)
from .matpower_conflict_cuts import (
    MatpowerHammingOneRootConflictAttempt,
    solve_matpower_hamming_one_root_conflict_cut,
)
from .matpower_kocuk import (
    CERTIFIED_INFEASIBLE_STATUSES,
    MatpowerKocukNodeResult,
    SOLVED_STATUSES,
    build_matpower_root_bounds,
    solve_matpower_kocuk_node,
)
from .matpower_leaf_parametric import (
    MatpowerLeafParametricBundle,
    solve_matpower_leaf_parametric_bundle,
    solve_matpower_leaf_parametric_cglp,
    solve_matpower_leaf_partition_reference_pool,
    solve_matpower_leaf_source_reference_pool,
)
from .matpower_network import MatpowerPSTCase
from .matpower_luo_master import (
    DEFAULT_MAX_WALL_SECONDS,
    FactorizedMasterWorkspace,
    MatpowerMasterCut,
    MatpowerMasterFeasibilityCut,
    MatpowerMasterSolution,
    master_lb_improved as _master_lb_improved,
    normalise_iteration_limit as _normalise_iteration_limit,
    normalise_wall_limit as _normalise_wall_limit,
    perspective_structure_counts as _perspective_structure_counts,
    solve_factorized_master,
)
from .matpower_luo_support import (
    ambiguity_support_indices as _ambiguity_support_indices,
    integrated_kocuk_luo_status as _integrated_status,
    network_independent_cost_floor as _network_independent_cost_floor,
    normalise_total_variation_radius as _normalise_tv_radius,
    relative_optimality_gap as _relative_gap,
    scale_matpower_loads as _scale_loads,
    strict_luo_status as _strict_luo_status,
)
from .matpower_perspective import (
    MatpowerPerspectiveFeasibilityCut,
    MatpowerPerspectiveOBBTPool,
    MatpowerPerspectiveRecourseCut,
    MatpowerPerspectiveRootFloor,
    PERSPECTIVE_SOLVER_RECOVERY_PROFILES,
    build_matpower_perspective_obbt_pool,
    build_matpower_perspective_root_floor,
    solve_matpower_perspective_feasibility_cut,
    solve_matpower_perspective_recourse_cut,
)
from .matpower_perspective_solver import (
    PerspectiveSolverFailure,
    PerspectiveTimeLimit,
    PerspectiveUserLimit,
)
from .matpower_spatial_bnb import solve_matpower_fixed_tap_spatial_bnb
from .matpower_uncertainty import (
    MatpowerLoadScenarioSet,
    resolve_matpower_load_scenarios,
)
from .parametric_obbt import ParametricOBBTCut
Method = Literal["B3", "B4", "B5", "M"]
ScenarioParallelBackend = Literal["auto", "sequential", "spawn_process"]
PartitionTransferMode = Literal["baseline", "pareto", "fractional", "full"]
PARTITION_TRANSFER_MODES: tuple[PartitionTransferMode, ...] = (
    "baseline",
    "pareto",
    "fractional",
    "full",
)
SELECTED_PERSPECTIVE_CUT_MAX_WALL_SECONDS = 10.0
ROOT_FEASIBILITY_CUT_MAX_WALL_SECONDS = 5.0
ROOT_FEASIBILITY_DUAL_ABSOLUTE_GAP_TOLERANCE = 1e-4
ROOT_FEASIBILITY_DUAL_RELATIVE_GAP_TOLERANCE = 1e-6
ROOT_FEASIBILITY_ANCHOR_MARGIN_TOLERANCE = 1e-7
ROOT_CONFLICT_COMPLETION_MAX_WALL_SECONDS = 12.0
ROOT_CONFLICT_TOTAL_MAX_WALL_SECONDS = 180.0
ROOT_CONFLICT_TARGET_CERTIFIED_COMPLETIONS = 6
LEAF_CGLP_SELECTED_ABSOLUTE_TOLERANCE = 1e-4
LEAF_CGLP_SELECTED_RELATIVE_TOLERANCE = 2e-6
FINAL_MASTER_AC_RECOVERY_MAX_RESERVE_FRACTION = 0.25
@dataclass(frozen=True)
class MatpowerLuoOracle:
    scenario_name: str
    load_multiplier: float
    tap_vector: tuple[int, ...]
    method: str
    lower_bound: float
    upper_bound: float
    spatial_status: str
    spatial_nodes: int
    spatial_branch_count: int
    leaf_count: int
    coverage_status: str
    raw_dual_row_count: int
    missing_dual_row_count: int
    max_dual_objective_gap: float
    obbt_problem_count: int
    cycle_cut_count: int
    edge_minor_cut_count: int
    angle_envelope_count: int
    parametric_obbt_cut_count: int
    ac_balance_residual: float
    ac_limit_violation: float
    leaf_nodes: tuple[MatpowerKocukNodeResult, ...]
    obbt_solver_failure_count: int = 0
    obbt_model_build_count: int = 0
    obbt_native_reoptimization_count: int = 0
    ac_status: str = "UNKNOWN"
    wall_seconds: float = 0.0
    worker_error: str | None = None
    frontier_leaf_count: int = 0
    certified_infeasible_leaf_count: int = 0
    missing_dual_leaf_count: int = 0
    root_node: MatpowerKocukNodeResult | None = None
    root_obbt_problem_count: int = 0
    root_cycle_cut_count: int = 0
    root_obbt_solver_failure_count: int = 0
    root_obbt_model_build_count: int = 0
    root_obbt_native_reoptimization_count: int = 0
    root_phase_wall_seconds: float = 0.0
    branch_phase_wall_seconds: float = 0.0
    continuation_wall_fraction: float | None = None
    continuation_budget_reached: bool = False
    selected_perspective_cut: MatpowerPerspectiveRecourseCut | None = None
    selected_perspective_cut_status: str = "NOT_ATTEMPTED"
    selected_perspective_cut_wall_seconds: float = 0.0
    leaf_parametric_bundle: MatpowerLeafParametricBundle | None = None
    leaf_parametric_status: str = "NOT_ATTEMPTED"
    leaf_parametric_wall_seconds: float = 0.0
    cycle_sdp_solver_error_count: int = 0
    cycle_sdp_skipped_cycle_count: int = 0
    root_cycle_sdp_solver_error_count: int = 0
    root_cycle_sdp_skipped_cycle_count: int = 0
    root_cycle_sdp_cuts: tuple[object, ...] = ()
    kocuk_solver_attempt_count: int = 0
    kocuk_solver_recovered_solve_count: int = 0
    kocuk_solver_exhausted_recovery_count: int = 0
@dataclass(frozen=True)
class MatpowerLuoIteration:
    iteration: int
    selected_tap_vector: tuple[int, ...]
    master_lower_bound: float
    incumbent_upper_bound: float
    relative_gap: float
    scenario_lower_bounds: tuple[float, ...]
    scenario_upper_bounds: tuple[float, ...]
    lower_cut_probabilities: tuple[float, ...]
    upper_bound_probabilities: tuple[float, ...]
    generated_cut_source: str
    scenario_oracle_batch_wall_seconds: float = 0.0
    scenario_oracle_work_seconds: float = 0.0
    scenario_parallel_workers_effective: int = 1


@dataclass(frozen=True)
class MatpowerRootFeasibilityCutAttempt:
    scenario_name: str
    tap_vector: tuple[int, ...]
    root_solver_status: str
    status: str
    failure_reason: str | None
    wall_seconds: float
    numerical_profile: str | None = None
    primal_slack: float = float("inf")
    dual_objective: float = float("-inf")
    dual_objective_gap: float = float("inf")
    dual_relative_gap: float = float("inf")
    anchor_value: float = float("-inf")
    cut: MatpowerMasterFeasibilityCut | None = None


@dataclass(frozen=True)
class MatpowerLuoResult:
    status: str
    method: str
    strict_luo_status: str
    integrated_kocuk_luo_status: str
    best_tap_vector: tuple[int, ...] | None
    lower_bound: float
    upper_bound: float
    absolute_gap: float
    relative_gap: float
    final_master: MatpowerMasterSolution
    master_iteration_count: int
    cglp_cut_count: int
    perspective_master_cut_count: int
    perspective_local_copy_count: int
    perspective_anchor_count: int
    parametric_obbt_cut_count: int
    raw_dual_row_count: int
    missing_dual_row_count: int
    max_cglp_certificate_residual: float
    spatial_node_count: int
    cycle_cut_count: int
    obbt_problem_count: int
    branching_certificate_status: str
    branching_certificate_solved_nodes: int
    main_loop_cglp_cut_count: int
    certificate_cglp_cut_count: int
    main_loop_spatial_nodes: int
    certificate_spatial_nodes: int
    root_only_oracle_count: int
    branching_oracle_count: int
    certificate_runtime_seconds: float
    scenario_count: int
    final_worst_case_probabilities: tuple[float, ...]
    evaluated_tap_vectors: tuple[tuple[int, ...], ...]
    oracle_policy: str
    initial_tap_vector: tuple[int, ...] | None
    selector_encoding: str
    selector_binary_count: int
    cartesian_tap_vector_count: int
    active_path_materialized_tap_vectors: bool
    active_path_uses_exhaustive_truth: bool
    termination_reason: str
    repeated_master_point_count: int
    tap_cost_total: float
    wall_seconds: float
    cuts: tuple[MatpowerMasterCut, ...]
    iterations: tuple[MatpowerLuoIteration, ...]
    oracles: tuple[MatpowerLuoOracle, ...]
    perspective_anchor_interaction_order: int = 1
    master_model_build_count: int = 0
    master_logical_solve_count: int = 0
    master_reoptimization_count: int = 0
    obbt_solver_failure_count: int = 0
    obbt_solver_name: str = "CLARABEL"
    obbt_solver_threads: int = 1
    obbt_model_build_count: int = 0
    obbt_native_reoptimization_count: int = 0
    kocuk_solver_attempt_count: int = 0
    kocuk_solver_recovered_solve_count: int = 0
    kocuk_solver_exhausted_recovery_count: int = 0
    main_oracle_relative_gap_tolerance: float = 1e-7
    perspective_obbt_solver_failure_count: int = 0
    perspective_obbt_time_limit_count: int = 0
    perspective_obbt_model_build_count: int = 0
    perspective_obbt_reoptimization_count: int = 0
    perspective_obbt_solver_recovery_attempt_count: int = 0
    perspective_obbt_solver_recovered_cut_count: int = 0
    perspective_obbt_solver_recovery_failure_count: int = 0
    perspective_obbt_workers_requested: int = 1
    perspective_obbt_workers_effective: int = 1
    feasibility_no_good_cut_count: int = 0
    root_feasibility_cut_enabled: bool = False
    root_feasibility_cut_attempted_count: int = 0
    root_feasibility_cut_count: int = 0
    root_feasibility_cut_fallback_no_good_count: int = 0
    root_feasibility_cut_solver_failure_count: int = 0
    root_feasibility_cut_certificate_failure_count: int = 0
    root_feasibility_cut_time_limit_count: int = 0
    root_feasibility_cut_work_seconds: float = 0.0
    root_feasibility_cut_max_dual_objective_gap: float = 0.0
    root_feasibility_cut_max_dual_relative_gap: float = 0.0
    root_feasibility_cut_min_anchor_margin: float = float("inf")
    root_feasibility_cut_max_wall_seconds: float = (
        ROOT_FEASIBILITY_CUT_MAX_WALL_SECONDS
    )
    root_feasibility_cuts: tuple[MatpowerMasterFeasibilityCut, ...] = ()
    root_feasibility_cut_attempts: tuple[
        MatpowerRootFeasibilityCutAttempt, ...
    ] = ()
    root_conflict_cut_enabled: bool = False
    root_conflict_cut_attempted_count: int = 0
    root_conflict_cut_count: int = 0
    root_conflict_cut_fallback_no_good_count: int = 0
    root_conflict_cut_work_seconds: float = 0.0
    root_conflict_certified_completion_count: int = 0
    root_conflict_excluded_pure_selector_count: int = 0
    root_conflict_completion_max_wall_seconds: float = (
        ROOT_CONFLICT_COMPLETION_MAX_WALL_SECONDS
    )
    root_conflict_total_max_wall_seconds: float = (
        ROOT_CONFLICT_TOTAL_MAX_WALL_SECONDS
    )
    root_conflict_dropped_device_indices: tuple[int, ...] = ()
    root_conflict_target_certified_completions: int = (
        ROOT_CONFLICT_TARGET_CERTIFIED_COMPLETIONS
    )
    root_conflict_anchor_first: bool = True
    root_conflict_cuts: tuple[MatpowerMasterFeasibilityCut, ...] = ()
    root_conflict_cut_attempts: tuple[
        MatpowerHammingOneRootConflictAttempt, ...
    ] = ()
    scenario_definition_kind: str = "uniform_scalar"
    scenario_set_fingerprint: str | None = None
    scenario_parallel_workers_requested: int = 1
    scenario_parallel_workers_effective: int = 1
    scenario_parallel_backend: str = "sequential"
    ac_solver_threads_per_worker: int = 1
    scenario_oracle_batch_wall_seconds: float = 0.0
    scenario_oracle_work_seconds: float = 0.0
    scenario_oracle_concurrency_ratio: float = 1.0
    scenario_parallel_worker_failure_count: int = 0
    frontier_leaf_count: int = 0
    dual_backed_leaf_count: int = 0
    certified_infeasible_leaf_count: int = 0
    missing_dual_leaf_count: int = 0
    root_first_cglp_cut_count: int = 0
    spatial_refinement_cglp_cut_count: int = 0
    raw_cglp_fallback_master_cut_count: int = 0
    raw_cglp_fallback_scenario_count: int = 0
    root_snapshot_oracle_count: int = 0
    root_phase_work_seconds: float = 0.0
    branch_phase_work_seconds: float = 0.0
    spatial_continuation_wall_fraction: float | None = None
    branching_certificate_wall_fraction: float = 0.0
    continuation_budget_oracle_count: int = 0
    selected_perspective_master_cut_count: int = 0
    selected_perspective_oracle_cut_count: int = 0
    selected_perspective_solver_recovered_cut_count: int = 0
    selected_perspective_solver_failure_count: int = 0
    selected_perspective_time_limit_count: int = 0
    selected_perspective_work_seconds: float = 0.0
    perspective_prepass_round_count: int = 0
    perspective_prepass_master_cut_count: int = 0
    perspective_prepass_oracle_cut_count: int = 0
    perspective_prepass_oracle_call_count: int = 0
    perspective_prepass_solver_failure_count: int = 0
    perspective_prepass_time_limit_count: int = 0
    perspective_prepass_batch_wall_seconds: float = 0.0
    perspective_prepass_work_seconds: float = 0.0
    perspective_prepass_tap_vectors: tuple[tuple[int, ...], ...] = ()
    partition_reference_round_count: int = 0
    partition_transfer_mode: str = "not_applicable"
    partition_reference_master_cut_count: int = 0
    partition_baseline_master_cut_count: int = 0
    partition_pareto_master_cut_count: int = 0
    partition_fractional_reanchor_master_cut_count: int = 0
    partition_reference_leaf_solve_count: int = 0
    partition_reference_failure_count: int = 0
    partition_reference_selection_failure_count: int = 0
    partition_reference_selection_fallback_count: int = 0
    partition_reference_selection_recovery_attempted_count: int = 0
    partition_reference_selection_recovered_count: int = 0
    partition_reference_selection_recovery_failure_count: int = 0
    partition_reference_failure_reasons: tuple[str, ...] = ()
    partition_reference_selection_failure_reasons: tuple[str, ...] = ()
    partition_reference_selection_fallback_reasons: tuple[str, ...] = ()
    partition_reference_wall_seconds: float = 0.0
    partition_fractional_scenario_workers_effective: int = 1
    partition_reanchor_model_build_count: int = 0
    partition_reanchor_reoptimization_count: int = 0
    partition_reanchor_solver_recovery_attempt_count: int = 0
    partition_reanchor_solver_recovered_cut_count: int = 0
    partition_reanchor_solver_recovery_failure_count: int = 0
    partition_reanchor_refinement_solve_count: int = 0
    partition_reanchor_refined_cut_count: int = 0
    partition_fractional_reanchor_interaction_order: int = 1
    partition_fractional_reanchor_round_count: int = 0
    partition_fractional_reanchor_max_rounds: int = 1
    partition_reference_tap_vectors: tuple[tuple[int, ...], ...] = ()
    partition_reference_distinct_tap_count: int = 0
    full_oracle_and_reference_distinct_tap_count: int = 0
    full_oracle_and_reference_tap_fraction: float = 0.0
    leaf_parametric_master_cut_count: int = 0
    leaf_parametric_oracle_count: int = 0
    leaf_parametric_frontier_leaf_count: int = 0
    leaf_parametric_attempted_leaf_count: int = 0
    leaf_parametric_artificial_leaf_count: int = 0
    leaf_parametric_softened_dual_row_count: int = 0
    leaf_parametric_solver_failure_count: int = 0
    leaf_parametric_certificate_failure_count: int = 0
    leaf_parametric_time_limit_count: int = 0
    leaf_parametric_work_seconds: float = 0.0
    leaf_parametric_max_dual_objective_gap: float = float("inf")
    leaf_parametric_max_dual_relative_gap: float = float("inf")
    leaf_parametric_refinement_solve_count: int = 0
    leaf_parametric_refined_leaf_count: int = 0
    leaf_parametric_refinement_solver_failure_count: int = 0
    leaf_parametric_solver_recovery_solve_count: int = 0
    leaf_parametric_solver_recovery_failed_attempt_count: int = 0
    leaf_parametric_solver_recovered_leaf_count: int = 0
    leaf_local_parametric_obbt_candidate_count: int = 0
    leaf_local_parametric_obbt_attempted_problem_count: int = 0
    leaf_local_parametric_obbt_cut_count: int = 0
    leaf_local_parametric_obbt_solver_failure_count: int = 0
    leaf_local_parametric_obbt_rejected_cut_count: int = 0
    leaf_local_parametric_obbt_time_limit_count: int = 0
    leaf_local_parametric_obbt_work_seconds: float = 0.0
    leaf_feasibility_cut_attempted_count: int = 0
    leaf_feasibility_cut_required_count: int = 0
    leaf_feasibility_cut_count: int = 0
    leaf_feasibility_cut_solver_failure_count: int = 0
    leaf_feasibility_cut_certificate_failure_count: int = 0
    leaf_feasibility_cut_time_limit_count: int = 0
    leaf_feasibility_cut_refinement_solve_count: int = 0
    leaf_feasibility_cut_refinement_solver_failure_count: int = 0
    leaf_feasibility_cut_max_dual_objective_gap: float = 0.0
    leaf_feasibility_cut_max_dual_relative_gap: float = 0.0
    leaf_feasibility_cut_min_anchor_margin: float = float("inf")
    leaf_hard_recourse_strengthening_attempted_count: int = 0
    leaf_hard_recourse_strengthening_cut_count: int = 0
    leaf_hard_recourse_strengthening_solver_failure_count: int = 0
    leaf_hard_recourse_strengthening_certificate_failure_count: int = 0
    leaf_hard_recourse_strengthening_time_limit_count: int = 0
    leaf_hard_recourse_strengthening_refinement_solve_count: int = 0
    leaf_hard_recourse_strengthening_refinement_solver_failure_count: int = 0
    cycle_sdp_solver_error_count: int = 0
    cycle_sdp_skipped_cycle_count: int = 0
    cut_backing_missing_dual_leaf_count: int = 0
    branching_certificate_ac_objective_ceiling_count: int = 0
    branching_certificate_ac_warm_start_count: int = 0
    final_master_ac_recovery_status: str = "NOT_ATTEMPTED"
    final_master_ac_recovery_reason: str = "NOT_APPLICABLE"
    final_master_ac_recovery_tap_vector: tuple[int, ...] | None = None
    final_master_ac_recovery_requested_scenario_indices: tuple[int, ...] = ()
    final_master_ac_recovery_improved_scenario_indices: tuple[int, ...] = ()
    final_master_ac_recovery_scenario_statuses: tuple[str, ...] = ()
    final_master_ac_recovery_scenario_upper_bounds: tuple[float, ...] = ()
    final_master_ac_recovery_batch_wall_seconds: float = 0.0
    final_master_ac_recovery_work_seconds: float = 0.0
    initial_ac_incumbent_used: bool = False
    initial_ac_incumbent_upper_bound: float | None = None


@dataclass(frozen=True)
class _ScenarioContext:
    name: str
    load_multiplier: float
    study: MatpowerPSTCase
    floor: float
    perspective: MatpowerPerspectiveRootFloor | None
    pobbt: MatpowerPerspectiveOBBTPool | None


@dataclass(frozen=True)
class _ScenarioPreparationTask:
    index: int
    name: str
    multiplier: float
    study: MatpowerPSTCase
    scenario_study: MatpowerPSTCase | None
    method: Method
    core_weight: float
    anchor_interaction_order: int


@dataclass(frozen=True)
class _PreparedScenario:
    index: int
    name: str
    multiplier: float
    study: MatpowerPSTCase
    root_bounds: dict[str, tuple[float, float]]
    perspective: MatpowerPerspectiveRootFloor | None


@dataclass(frozen=True)
class _ScenarioPobbtTask:
    prepared: _PreparedScenario
    core_weight: float
    anchor_interaction_order: int
    variable_names: tuple[str, ...] | None
    max_wall_seconds: float | None
    wall_deadline: float | None
    parallel_workers: int = 1


@dataclass(frozen=True)
class _ScenarioOracleTask:
    context: _ScenarioContext
    tap_vector: tuple[int, ...]
    method: Method
    max_spatial_nodes: int | None
    oracle_ac_time_limit_seconds: float
    max_wall_seconds: float | None
    wall_deadline: float | None
    ac_solver_threads: int
    branching_certificate: bool
    obbt_solver_name: str = "CLARABEL"
    obbt_solver_threads: int = 1
    main_oracle_relative_gap_tolerance: float = 1e-7
    continuation_wall_fraction: float | None = None
    perspective_only: bool = False
    use_leaf_parametric_cuts: bool = False
    leaf_parametric_wall_fraction: float = 0.4
    leaf_artificial_penalty: float = 1e6
    leaf_local_parametric_obbt_max_targets: int = 0
    leaf_local_parametric_obbt_wall_fraction: float = 0.4
    branching_certificate_ac_objective_ceiling: float | None = None
    branching_certificate_ac_warm_start: MatpowerACOPFWarmStart | None = None


@dataclass(frozen=True)
class _ScenarioOracleBatch:
    oracles: tuple[MatpowerLuoOracle, ...]
    wall_seconds: float
    work_seconds: float
    effective_workers: int
    worker_failure_count: int


@dataclass(frozen=True)
class _ScenarioACRecoveryTask:
    context: _ScenarioContext
    tap_vector: tuple[int, ...]
    oracle_ac_time_limit_seconds: float
    wall_deadline: float | None
    ac_solver_threads: int
    warm_start: MatpowerACOPFWarmStart | None
    improve_upper_bound: bool = False


@dataclass(frozen=True)
class _ScenarioACRecoveryResult:
    scenario_name: str
    ac_result: MatpowerACOPFResult
    wall_seconds: float


@dataclass(frozen=True)
class _ScenarioACRecoveryBatch:
    results: tuple[_ScenarioACRecoveryResult, ...]
    wall_seconds: float
    work_seconds: float
    effective_workers: int


@dataclass(frozen=True)
class _ScenarioFractionalReanchorTask:
    context: _ScenarioContext
    oracle: MatpowerLuoOracle
    references: tuple[tuple[str, tuple[float, ...]], ...]
    artificial_penalty: float
    wall_deadline: float | None


@dataclass(frozen=True)
class _ScenarioFractionalReanchorBatch:
    pools: tuple[object, ...]
    wall_seconds: float
    work_seconds: float
    effective_workers: int


@dataclass(frozen=True)
class _AggregatedLuoCutBundle:
    cut: MatpowerMasterCut
    probabilities: tuple[float, ...]
    backing_oracles: tuple[MatpowerLuoOracle, ...]


@dataclass(frozen=True)
class _PartitionReferenceRound:
    status: str
    cuts: tuple[MatpowerMasterCut, ...]
    leaf_solve_count: int
    selection_failure_count: int
    wall_seconds: float
    selection_fallback_count: int = 0
    selection_recovery_attempted_count: int = 0
    selection_recovered_count: int = 0
    selection_recovery_failure_count: int = 0
    failure_reasons: tuple[str, ...] = ()
    selection_failure_reasons: tuple[str, ...] = ()
    selection_fallback_reasons: tuple[str, ...] = ()
    reanchor_model_build_count: int = 0
    reanchor_reoptimization_count: int = 0
    reanchor_solver_recovery_attempt_count: int = 0
    reanchor_solver_recovered_cut_count: int = 0
    reanchor_solver_recovery_failure_count: int = 0
    reanchor_refinement_solve_count: int = 0
    reanchor_refined_cut_count: int = 0
    scenario_workers_effective: int = 1


class _ScenarioOracleExecutor:
    def __init__(
        self,
        *,
        workers: int,
        backend: ScenarioParallelBackend,
        ac_solver_threads_per_worker: int,
        obbt_solver_name: str = "CLARABEL",
        obbt_solver_threads: int = 1,
        main_oracle_relative_gap_tolerance: float = 1e-7,
        max_tasks_per_child: int | None = None,
    ) -> None:
        self.workers = _normalise_parallel_worker_count(workers)
        self.max_tasks_per_child = _normalise_worker_recycle_limit(
            max_tasks_per_child
        )
        requested_backend = (
            "spawn_process"
            if self.max_tasks_per_child is not None and backend == "auto"
            else backend
        )
        self.backend = _normalise_parallel_backend(
            requested_backend,
            self.workers,
        )
        if self.max_tasks_per_child is not None and self.backend != "spawn_process":
            raise ValueError(
                "scenario worker recycling requires spawn_process backend"
            )
        self.ac_solver_threads_per_worker = _normalise_parallel_worker_count(
            ac_solver_threads_per_worker,
            label="AC solver threads per worker",
        )
        self.obbt_solver_name = _normalise_obbt_solver_name(obbt_solver_name)
        self.obbt_solver_threads = _normalise_parallel_worker_count(
            obbt_solver_threads,
            label="OBBT solver threads",
        )
        self.main_oracle_relative_gap_tolerance = _normalise_gap_tolerance(
            main_oracle_relative_gap_tolerance,
            label="main oracle relative gap tolerance",
        )
        self._pool: ProcessPoolExecutor | None = None
        self._pool_workers = 0

    def close(self) -> None:
        if self._pool is not None:
            self._pool.shutdown(wait=True, cancel_futures=False)
            self._pool = None
            self._pool_workers = 0

    def solve_batch(
        self,
        contexts: Sequence[_ScenarioContext],
        tap_vector: tuple[int, ...],
        method: Method,
        max_spatial_nodes: int | None,
        oracle_ac_time_limit_seconds: float,
        *,
        max_wall_seconds: float | None,
        continuation_wall_fraction: float | None = None,
        branching_certificate: bool = False,
        perspective_only: bool = False,
        use_leaf_parametric_cuts: bool = False,
        leaf_parametric_wall_fraction: float = 0.4,
        leaf_artificial_penalty: float = 1e6,
        leaf_local_parametric_obbt_max_targets: int = 0,
        leaf_local_parametric_obbt_wall_fraction: float = 0.4,
        branching_certificate_ac_objective_ceilings: (
            Sequence[float | None] | None
        ) = None,
        branching_certificate_ac_warm_starts: (
            Sequence[MatpowerACOPFWarmStart | None] | None
        ) = None,
    ) -> _ScenarioOracleBatch:
        ordered_contexts = tuple(contexts)
        ordered_certificate_ceilings = (
            tuple(None for _ in ordered_contexts)
            if branching_certificate_ac_objective_ceilings is None
            else tuple(branching_certificate_ac_objective_ceilings)
        )
        ordered_certificate_warm_starts = (
            tuple(None for _ in ordered_contexts)
            if branching_certificate_ac_warm_starts is None
            else tuple(branching_certificate_ac_warm_starts)
        )
        if not ordered_contexts:
            raise ValueError("scenario oracle batch must be nonempty")
        if perspective_only and branching_certificate:
            raise ValueError(
                "perspective-only batch cannot be a branching certificate"
            )
        if len(ordered_certificate_ceilings) != len(ordered_contexts):
            raise ValueError(
                "branching-certificate AC ceiling width mismatch"
            )
        if len(ordered_certificate_warm_starts) != len(ordered_contexts):
            raise ValueError(
                "branching-certificate AC warm-start width mismatch"
            )
        if not branching_certificate and any(
            ceiling is not None for ceiling in ordered_certificate_ceilings
        ):
            raise ValueError(
                "AC objective ceilings are reserved for branching certificates"
            )
        if not branching_certificate and any(
            warm_start is not None
            for warm_start in ordered_certificate_warm_starts
        ):
            raise ValueError(
                "AC warm starts are reserved for branching certificates"
            )
        if any(
            ceiling is not None
            and not math.isfinite(ceiling)
            for ceiling in ordered_certificate_ceilings
        ):
            raise ValueError(
                "branching-certificate AC ceilings must be finite"
            )
        if any(
            warm_start is not None
            and not isinstance(warm_start, MatpowerACOPFWarmStart)
            for warm_start in ordered_certificate_warm_starts
        ):
            raise ValueError(
                "branching-certificate AC warm starts have the wrong type"
            )
        effective_workers = min(self.workers, len(ordered_contexts))
        effective_backend = self.backend
        start = time.perf_counter()
        deadline = (
            start + max_wall_seconds
            if max_wall_seconds is not None else None
        )
        results: list[MatpowerLuoOracle] = []
        for wave_start in range(0, len(ordered_contexts), effective_workers):
            wave = ordered_contexts[
                wave_start:wave_start + effective_workers
            ]
            wave_certificate_ceilings = ordered_certificate_ceilings[
                wave_start:wave_start + effective_workers
            ]
            wave_certificate_warm_starts = ordered_certificate_warm_starts[
                wave_start:wave_start + effective_workers
            ]
            wave_start_time = time.perf_counter()
            remaining = (
                deadline - wave_start_time
                if deadline is not None else None
            )
            remaining_waves = math.ceil(
                (len(ordered_contexts) - wave_start) / effective_workers
            )
            task_wall_seconds = (
                max(0.0, remaining) / remaining_waves
                if remaining is not None else None
            )
            if task_wall_seconds is not None and task_wall_seconds <= 0.0:
                results.extend(
                    _incomplete_scenario_oracle(
                        context,
                        tap_vector,
                        method,
                        status="WALL_TIME_LIMIT",
                    )
                    for context in ordered_contexts[wave_start:]
                )
                break
            tasks = tuple(
                _ScenarioOracleTask(
                    context=context,
                    tap_vector=tap_vector,
                    method=method,
                    max_spatial_nodes=max_spatial_nodes,
                    oracle_ac_time_limit_seconds=(
                        oracle_ac_time_limit_seconds
                    ),
                    max_wall_seconds=task_wall_seconds,
                    wall_deadline=(
                        wave_start_time + task_wall_seconds
                        if task_wall_seconds is not None else None
                    ),
                    ac_solver_threads=self.ac_solver_threads_per_worker,
                    obbt_solver_name=self.obbt_solver_name,
                    obbt_solver_threads=self.obbt_solver_threads,
                    main_oracle_relative_gap_tolerance=(
                        self.main_oracle_relative_gap_tolerance
                    ),
                    continuation_wall_fraction=(
                        continuation_wall_fraction
                    ),
                    branching_certificate=branching_certificate,
                    perspective_only=perspective_only,
                    use_leaf_parametric_cuts=use_leaf_parametric_cuts,
                    leaf_parametric_wall_fraction=(
                        leaf_parametric_wall_fraction
                    ),
                    leaf_artificial_penalty=leaf_artificial_penalty,
                    leaf_local_parametric_obbt_max_targets=(
                        leaf_local_parametric_obbt_max_targets
                    ),
                    leaf_local_parametric_obbt_wall_fraction=(
                        leaf_local_parametric_obbt_wall_fraction
                    ),
                    branching_certificate_ac_objective_ceiling=(
                        certificate_ceiling
                    ),
                    branching_certificate_ac_warm_start=(
                        certificate_warm_start
                    ),
                )
                for context, certificate_ceiling, certificate_warm_start in zip(
                    wave,
                    wave_certificate_ceilings,
                    wave_certificate_warm_starts,
                )
            )
            if effective_backend == "sequential":
                results.extend(
                    _execute_scenario_oracle_task(task) for task in tasks
                )
            else:
                pool = self._process_pool(effective_workers)
                try:
                    futures = tuple(
                        pool.submit(_execute_scenario_oracle_task, task)
                        for task in tasks
                    )
                    results.extend(future.result() for future in futures)
                except BaseException:
                    self.close()
                    raise
        wall_seconds = time.perf_counter() - start
        oracles = tuple(results)
        if len(oracles) != len(ordered_contexts):
            raise RuntimeError("scenario oracle batch returned the wrong width")
        return _ScenarioOracleBatch(
            oracles=oracles,
            wall_seconds=wall_seconds,
            work_seconds=sum(oracle.wall_seconds for oracle in oracles),
            effective_workers=effective_workers,
            worker_failure_count=sum(
                oracle.worker_error is not None for oracle in oracles
            ),
        )

    def solve_ac_recovery_batch(
        self,
        contexts: Sequence[_ScenarioContext],
        tap_vector: tuple[int, ...],
        oracle_ac_time_limit_seconds: float,
        *,
        max_wall_seconds: float,
        warm_starts: Sequence[MatpowerACOPFWarmStart | None],
        improve_upper_bounds: Sequence[bool] | None = None,
    ) -> _ScenarioACRecoveryBatch:
        ordered_contexts = tuple(contexts)
        ordered_warm_starts = tuple(warm_starts)
        ordered_improve_upper_bounds = (
            tuple(False for _ in ordered_contexts)
            if improve_upper_bounds is None
            else tuple(improve_upper_bounds)
        )
        if not ordered_contexts:
            raise ValueError("scenario AC recovery batch must be nonempty")
        if len(ordered_warm_starts) != len(ordered_contexts):
            raise ValueError("scenario AC recovery warm-start width mismatch")
        if len(ordered_improve_upper_bounds) != len(ordered_contexts):
            raise ValueError("scenario AC recovery quality-flag width mismatch")
        effective_workers = min(self.workers, len(ordered_contexts))
        effective_backend = self.backend
        start = time.perf_counter()
        deadline = start + max_wall_seconds
        results: list[_ScenarioACRecoveryResult] = []
        for wave_start in range(0, len(ordered_contexts), effective_workers):
            wave_contexts = ordered_contexts[
                wave_start:wave_start + effective_workers
            ]
            wave_warm_starts = ordered_warm_starts[
                wave_start:wave_start + effective_workers
            ]
            wave_improve_upper_bounds = ordered_improve_upper_bounds[
                wave_start:wave_start + effective_workers
            ]
            wave_start_time = time.perf_counter()
            remaining = deadline - wave_start_time
            remaining_waves = math.ceil(
                (len(ordered_contexts) - wave_start) / effective_workers
            )
            task_wall_seconds = max(0.0, remaining) / remaining_waves
            if task_wall_seconds <= 0.0:
                results.extend(
                    _ScenarioACRecoveryResult(
                        context.name,
                        build_unsolved_matpower_acopf_result(
                            context.study,
                            tap_vector,
                        ),
                        0.0,
                    )
                    for context in ordered_contexts[wave_start:]
                )
                break
            tasks = tuple(
                _ScenarioACRecoveryTask(
                    context=context,
                    tap_vector=tap_vector,
                    oracle_ac_time_limit_seconds=(
                        oracle_ac_time_limit_seconds
                    ),
                    wall_deadline=wave_start_time + task_wall_seconds,
                    ac_solver_threads=self.ac_solver_threads_per_worker,
                    warm_start=warm_start,
                    improve_upper_bound=improve_upper_bound,
                )
                for context, warm_start, improve_upper_bound in zip(
                    wave_contexts,
                    wave_warm_starts,
                    wave_improve_upper_bounds,
                )
            )
            if effective_backend == "sequential":
                results.extend(
                    _execute_scenario_ac_recovery_task(task)
                    for task in tasks
                )
            else:
                pool = self._process_pool(effective_workers)
                try:
                    futures = tuple(
                        pool.submit(_execute_scenario_ac_recovery_task, task)
                        for task in tasks
                    )
                    results.extend(future.result() for future in futures)
                except BaseException:
                    self.close()
                    raise
        wall_seconds = time.perf_counter() - start
        recovered = tuple(results)
        if len(recovered) != len(ordered_contexts):
            raise RuntimeError("scenario AC recovery batch returned the wrong width")
        return _ScenarioACRecoveryBatch(
            results=recovered,
            wall_seconds=wall_seconds,
            work_seconds=sum(result.wall_seconds for result in recovered),
            effective_workers=effective_workers,
        )

    def solve_fractional_reanchor_batch(
        self,
        contexts: Sequence[_ScenarioContext],
        oracles: Sequence[MatpowerLuoOracle],
        references: Sequence[tuple[str, Sequence[float]]],
        *,
        artificial_penalty: float,
        max_wall_seconds: float | None,
    ) -> _ScenarioFractionalReanchorBatch:
        ordered_contexts = tuple(contexts)
        ordered_oracles = tuple(oracles)
        ordered_references = tuple(
            (reference_id, tuple(float(value) for value in point))
            for reference_id, point in references
        )
        if not ordered_contexts or len(ordered_contexts) != len(ordered_oracles):
            raise ValueError("fractional re-anchor scenario width mismatch")
        effective_workers = min(self.workers, len(ordered_contexts))
        effective_backend = self.backend
        start = time.perf_counter()
        deadline = (
            start + max_wall_seconds
            if max_wall_seconds is not None else None
        )
        pools: list[object] = []
        for wave_start in range(0, len(ordered_contexts), effective_workers):
            wave_contexts = ordered_contexts[
                wave_start:wave_start + effective_workers
            ]
            wave_oracles = ordered_oracles[
                wave_start:wave_start + effective_workers
            ]
            wave_start_time = time.perf_counter()
            remaining = (
                deadline - wave_start_time if deadline is not None else None
            )
            remaining_waves = math.ceil(
                (len(ordered_contexts) - wave_start) / effective_workers
            )
            wave_wall_seconds = (
                max(0.0, remaining) / remaining_waves
                if remaining is not None else None
            )
            wave_deadline = (
                wave_start_time + wave_wall_seconds
                if wave_wall_seconds is not None else None
            )
            tasks = tuple(
                _ScenarioFractionalReanchorTask(
                    context=context,
                    oracle=oracle,
                    references=ordered_references,
                    artificial_penalty=artificial_penalty,
                    wall_deadline=wave_deadline,
                )
                for context, oracle in zip(wave_contexts, wave_oracles)
            )
            if effective_backend == "sequential":
                pools.extend(
                    _execute_scenario_fractional_reanchor_task(task)
                    for task in tasks
                )
            else:
                pool = self._process_pool(effective_workers)
                try:
                    futures = tuple(
                        pool.submit(
                            _execute_scenario_fractional_reanchor_task,
                            task,
                        )
                        for task in tasks
                    )
                    pools.extend(future.result() for future in futures)
                except BaseException:
                    self.close()
                    raise
        wall_seconds = time.perf_counter() - start
        if len(pools) != len(ordered_contexts):
            raise RuntimeError("fractional re-anchor batch returned wrong width")
        return _ScenarioFractionalReanchorBatch(
            pools=tuple(pools),
            wall_seconds=wall_seconds,
            work_seconds=sum(float(pool.wall_seconds) for pool in pools),
            effective_workers=effective_workers,
        )

    def _process_pool(self, effective_workers: int) -> ProcessPoolExecutor:
        if self.backend != "spawn_process":
            raise RuntimeError("parallel scenario execution requires spawn_process")
        if self._pool is not None and effective_workers > self._pool_workers:
            self.close()
        if self._pool is None:
            self._pool = ProcessPoolExecutor(
                max_workers=effective_workers,
                mp_context=multiprocessing.get_context("spawn"),
                max_tasks_per_child=self.max_tasks_per_child,
            )
            self._pool_workers = effective_workers
        return self._pool


def solve_matpower_luo_decomposition(
    study: MatpowerPSTCase,
    *,
    method: Method = "M",
    scenario_load_multipliers: Sequence[float] = (1.0,),
    nominal_probabilities: Sequence[float] | None = None,
    load_scenario_set: MatpowerLoadScenarioSet | None = None,
    total_variation_radius: float = 0.0,
    relative_gap_tolerance: float = 1e-4,
    max_iterations: int | None = None,
    max_wall_seconds: float | None = DEFAULT_MAX_WALL_SECONDS,
    oracle_ac_time_limit_seconds: float = 300.0,
    scenario_parallel_workers: int = 1,
    scenario_parallel_backend: ScenarioParallelBackend = "auto",
    scenario_worker_max_tasks_per_child: int | None = None,
    ac_solver_threads_per_worker: int = 1,
    obbt_solver_name: str = "CLARABEL",
    obbt_solver_threads: int = 1,
    main_oracle_relative_gap_tolerance: float | None = None,
    perspective_obbt_wall_fraction: float = 0.5,
    spatial_continuation_wall_fraction: float | None = 0.25,
    perspective_prepass_max_rounds: int = 0,
    perspective_prepass_wall_fraction: float = 0.25,
    partition_reference_max_rounds: int = 0,
    partition_transfer_mode: PartitionTransferMode = "full",
    use_root_perspective_feasibility_cuts: bool = False,
    root_feasibility_cut_max_wall_seconds: float = (
        ROOT_FEASIBILITY_CUT_MAX_WALL_SECONDS
    ),
    use_root_conflict_cuts: bool = False,
    root_conflict_completion_max_wall_seconds: float = (
        ROOT_CONFLICT_COMPLETION_MAX_WALL_SECONDS
    ),
    root_conflict_total_max_wall_seconds: float = (
        ROOT_CONFLICT_TOTAL_MAX_WALL_SECONDS
    ),
    root_conflict_dropped_device_indices: Sequence[int] = (0,),
    root_conflict_min_certified_completions: int = 2,
    root_conflict_target_certified_completions: int | None = None,
    use_leaf_parametric_cuts: bool = False,
    leaf_parametric_wall_fraction: float = 0.4,
    leaf_artificial_penalty: float = 1e6,
    leaf_local_parametric_obbt_max_targets: int = 0,
    leaf_local_parametric_obbt_wall_fraction: float = 0.4,
    max_spatial_nodes: int | None = 255,
    perspective_core_weight: float = 0.9,
    perspective_anchor_interaction_order: int = 1,
    fractional_reanchor_interaction_order: int | None = None,
    fractional_reanchor_max_rounds: int = 1,
    parametric_obbt_variable_names: Sequence[str] | None = None,
    require_branching_certificate: bool = True,
    branching_certificate_wall_fraction: float = 0.0,
    initial_tap_vector: Sequence[int] | None = None,
    initial_ac_incumbent: MatpowerACOPFResult | None = None,
) -> MatpowerLuoResult:
    start = time.perf_counter()
    if method not in {"B3", "B4", "B5", "M"}:
        raise ValueError("method must be B3, B4, B5, or M")
    iteration_limit = _normalise_iteration_limit(max_iterations)
    relative_gap_tolerance = _normalise_gap_tolerance(
        relative_gap_tolerance,
        label="relative gap tolerance",
    )
    main_oracle_gap_tolerance = (
        max(1e-7, relative_gap_tolerance)
        if main_oracle_relative_gap_tolerance is None
        else _normalise_gap_tolerance(
            main_oracle_relative_gap_tolerance,
            label="main oracle relative gap tolerance",
        )
    )
    wall_limit = _normalise_wall_limit(max_wall_seconds)
    oracle_ac_limit = _normalise_oracle_ac_limit(oracle_ac_time_limit_seconds)
    root_feasibility_cut_wall_limit = (
        _normalise_root_feasibility_cut_wall_limit(
            root_feasibility_cut_max_wall_seconds
        )
    )
    root_conflict_completion_wall_limit = (
        _normalise_root_feasibility_cut_wall_limit(
            root_conflict_completion_max_wall_seconds
        )
    )
    root_conflict_total_wall_limit = (
        _normalise_root_feasibility_cut_wall_limit(
            root_conflict_total_max_wall_seconds
        )
    )
    root_conflict_device_indices: tuple[int, ...] = ()
    root_conflict_minimum = 2
    root_conflict_target = ROOT_CONFLICT_TARGET_CERTIFIED_COMPLETIONS
    if use_root_conflict_cuts:
        root_conflict_device_indices = _normalise_root_conflict_device_indices(
            study,
            root_conflict_dropped_device_indices,
        )
        root_conflict_minimum = _normalise_root_conflict_minimum(
            study,
            root_conflict_min_certified_completions,
            root_conflict_device_indices,
        )
        root_conflict_target = _normalise_root_conflict_target(
            study,
            root_conflict_target_certified_completions,
            root_conflict_minimum,
            root_conflict_device_indices,
        )
    pobbt_wall_fraction = _normalise_pobbt_wall_fraction(
        perspective_obbt_wall_fraction
    )
    anchor_interaction_order = _normalise_perspective_anchor_interaction_order(
        study.selector_layout,
        perspective_anchor_interaction_order,
    )
    fractional_reanchor_order = _normalise_fractional_reanchor_interaction_order(
        study.selector_layout,
        fractional_reanchor_interaction_order,
        default_order=anchor_interaction_order,
    )
    fractional_reanchor_round_limit = _normalise_fractional_reanchor_rounds(
        fractional_reanchor_max_rounds
    )
    continuation_wall_fraction = _normalise_continuation_wall_fraction(
        spatial_continuation_wall_fraction
    )
    certificate_wall_fraction = (
        _normalise_branching_certificate_wall_fraction(
            branching_certificate_wall_fraction
        )
    )
    prepass_round_limit = _normalise_perspective_prepass_rounds(
        perspective_prepass_max_rounds
    )
    prepass_wall_fraction = _normalise_perspective_prepass_wall_fraction(
        perspective_prepass_wall_fraction
    )
    partition_round_limit = _normalise_partition_reference_rounds(
        partition_reference_max_rounds
    )
    transfer_mode = _normalise_partition_transfer_mode(
        partition_transfer_mode
    )
    if (
        partition_round_limit
        and transfer_mode in {"fractional", "full"}
        and fractional_reanchor_round_limit > partition_round_limit
    ):
        raise ValueError(
            "fractional reanchor max rounds cannot exceed partition "
            "reference max rounds"
        )
    if prepass_round_limit and method not in {"B5", "M"}:
        raise ValueError("perspective prepass requires method B5 or M")
    if partition_round_limit and method != "M":
        raise ValueError("partition reference cuts require method M")
    if use_root_perspective_feasibility_cuts and method not in {"B5", "M"}:
        raise ValueError(
            "root perspective feasibility cuts require method B5 or M"
        )
    if use_root_conflict_cuts and method not in {"B5", "M"}:
        raise ValueError("root conflict cuts require method B5 or M")
    if (
        transfer_mode in {"pareto", "fractional"}
        and not partition_round_limit
    ):
        raise ValueError(
            "nondefault partition transfer mode requires partition reference "
            "rounds"
        )
    leaf_parametric_fraction = _normalise_leaf_parametric_wall_fraction(
        leaf_parametric_wall_fraction
    )
    leaf_penalty = _normalise_leaf_artificial_penalty(
        leaf_artificial_penalty
    )
    leaf_local_pobbt_target_limit = (
        _normalise_leaf_local_parametric_obbt_target_limit(
            leaf_local_parametric_obbt_max_targets
        )
    )
    leaf_local_pobbt_wall_fraction = (
        _normalise_leaf_local_parametric_obbt_wall_fraction(
            leaf_local_parametric_obbt_wall_fraction
        )
    )
    if use_leaf_parametric_cuts and method not in {"B5", "M"}:
        raise ValueError("leaf-parametric cuts require method B5 or M")
    if partition_round_limit and not use_leaf_parametric_cuts:
        raise ValueError(
            "partition reference cuts require leaf-parametric cuts"
        )
    scenario_executor = _ScenarioOracleExecutor(
        workers=scenario_parallel_workers,
        backend=scenario_parallel_backend,
        ac_solver_threads_per_worker=ac_solver_threads_per_worker,
        obbt_solver_name=obbt_solver_name,
        obbt_solver_threads=obbt_solver_threads,
        main_oracle_relative_gap_tolerance=main_oracle_gap_tolerance,
        max_tasks_per_child=scenario_worker_max_tasks_per_child,
    )
    main_wall_limit = wall_limit
    if (
        wall_limit is not None
        and require_branching_certificate
        and method in {"B4", "M"}
    ):
        main_wall_limit = wall_limit * (1.0 - certificate_wall_fraction)
    deadline = start + main_wall_limit if main_wall_limit is not None else None
    layout = study.selector_layout
    zero_tap = tuple(0 for _ in study.pst_devices)
    if study.tap_cost(zero_tap) != 0.0:
        raise ValueError("PST tap cost must be exactly zero")
    initial_tap = (
        None
        if initial_tap_vector is None
        else study.validate_tap_vector(initial_tap_vector)
    )
    if initial_tap is not None and study.tap_cost(initial_tap) != 0.0:
        raise ValueError("initial PST tap cost must be exactly zero")
    resolved_scenarios = resolve_matpower_load_scenarios(
        study,
        scenario_load_multipliers=scenario_load_multipliers,
        nominal_probabilities=nominal_probabilities,
        load_scenario_set=load_scenario_set,
    )
    declared_multipliers = resolved_scenarios.aggregate_load_multipliers
    declared_nominal = resolved_scenarios.nominal_probabilities
    total_variation_radius = _normalise_tv_radius(total_variation_radius)
    validated_initial_ac_incumbent = _validate_initial_ac_incumbent(
        study,
        initial_tap,
        initial_ac_incumbent,
        deterministic_original_case=(
            load_scenario_set is None
            and declared_multipliers == (1.0,)
            and declared_nominal == (1.0,)
            and total_variation_radius == 0.0
        ),
    )
    scenario_indices = _ambiguity_support_indices(
        declared_nominal,
        total_variation_radius,
    )
    multipliers = tuple(declared_multipliers[index] for index in scenario_indices)
    active_nominal = tuple(declared_nominal[index] for index in scenario_indices)
    active_nominal_mass = sum(active_nominal)
    nominal = tuple(value / active_nominal_mass for value in active_nominal)
    contexts = _build_scenario_contexts(
        study,
        method,
        multipliers,
        perspective_core_weight,
        parametric_obbt_variable_names,
        deadline=deadline,
        perspective_obbt_wall_fraction=pobbt_wall_fraction,
        perspective_anchor_interaction_order=anchor_interaction_order,
        scenario_indices=scenario_indices,
        scenario_studies=tuple(
            resolved_scenarios.studies[index]
            for index in scenario_indices
        ),
        scenario_names=tuple(
            resolved_scenarios.scenario_names[index]
            for index in scenario_indices
        ),
        scenario_executor=scenario_executor,
    )
    scenario_oracle_batch_wall_seconds = 0.0
    scenario_oracle_work_seconds = 0.0
    scenario_parallel_workers_effective = min(
        scenario_executor.workers,
        len(contexts),
    )
    scenario_parallel_worker_failure_count = 0
    perspective_local_copy_count, perspective_anchor_count = _perspective_structure_counts(
        contexts
    )
    global_floor, perspective_cuts = _initial_master_cuts(
        study,
        contexts,
        nominal,
        total_variation_radius,
    )
    cuts = list(perspective_cuts)
    oracles: list[MatpowerLuoOracle] = []
    cglp_backing_oracles: list[MatpowerLuoOracle] = []
    iterations: list[MatpowerLuoIteration] = []
    evaluated: list[tuple[int, ...]] = []
    incumbent_tap = (
        validated_initial_ac_incumbent.tap_vector
        if validated_initial_ac_incumbent is not None else None
    )
    incumbent_upper = (
        validated_initial_ac_incumbent.objective
        if validated_initial_ac_incumbent is not None else inf
    )
    incumbent_probabilities = (
        (1.0,) if validated_initial_ac_incumbent is not None else ()
    )
    repeated_master_point_count = 0
    selected_lower_bounds: dict[tuple[int, ...], float] = {}
    excluded_tap_vectors: list[tuple[int, ...]] = []
    master_feasibility_cuts: list[MatpowerMasterFeasibilityCut] = []
    root_feasibility_cuts: list[MatpowerMasterFeasibilityCut] = []
    root_feasibility_attempts: list[MatpowerRootFeasibilityCutAttempt] = []
    root_feasibility_fallback_no_good_count = 0
    root_conflict_cuts: list[MatpowerMasterFeasibilityCut] = []
    root_conflict_attempts: list[
        MatpowerHammingOneRootConflictAttempt
    ] = []
    root_conflict_fallback_no_good_count = 0
    perspective_prepass_oracles: list[MatpowerLuoOracle] = []
    perspective_prepass_taps: list[tuple[int, ...]] = []
    perspective_prepass_deadline: float | None = None
    perspective_prepass_batch_wall_seconds = 0.0
    perspective_prepass_work_seconds = 0.0
    partition_oracle_sets: list[tuple[MatpowerLuoOracle, ...]] = []
    partition_reference_keys: set[
        tuple[tuple[tuple[int, ...], ...], tuple[int, ...]]
    ] = set()
    partition_fractional_preconditioned_signatures: set[
        tuple[tuple[int, ...], ...]
    ] = set()
    partition_reference_taps: list[tuple[int, ...]] = []
    partition_reference_cuts: list[MatpowerMasterCut] = []
    partition_reference_leaf_solves = 0
    partition_reference_failures = 0
    partition_reference_selection_failures = 0
    partition_reference_selection_fallbacks = 0
    partition_reference_selection_recovery_attempts = 0
    partition_reference_selection_recovered = 0
    partition_reference_selection_recovery_failures = 0
    partition_reference_failure_reasons: list[str] = []
    partition_reference_selection_failure_reasons: list[str] = []
    partition_reference_selection_fallback_reasons: list[str] = []
    partition_reference_wall_seconds = 0.0
    partition_fractional_scenario_workers_effective = 1
    partition_reanchor_model_builds = 0
    partition_reanchor_reoptimizations = 0
    partition_reanchor_solver_recovery_attempts = 0
    partition_reanchor_solver_recovered_cuts = 0
    partition_reanchor_solver_recovery_failures = 0
    partition_reanchor_refinement_solves = 0
    partition_reanchor_refined_cuts = 0
    termination_reason = ""
    master_workspace = FactorizedMasterWorkspace(study, global_floor)
    master = solve_factorized_master(
        study,
        cuts,
        global_floor,
        feasibility_cuts=master_feasibility_cuts,
        excluded_tap_vectors=excluded_tap_vectors,
        workspace=master_workspace,
    )
    pending_initial_tap = initial_tap
    while True:
        if master.status != "optimal":
            termination_reason = "master_infeasible"
            break
        initial_iteration = pending_initial_tap is not None
        if (
            not initial_iteration
            and len(perspective_prepass_taps) < prepass_round_limit
        ):
            if perspective_prepass_deadline is None:
                now = time.perf_counter()
                perspective_prepass_deadline = (
                    now
                    + prepass_wall_fraction
                    * max(0.0, deadline - now)
                    if deadline is not None
                    else now
                    + SELECTED_PERSPECTIVE_CUT_MAX_WALL_SECONDS
                    * (prepass_round_limit - len(perspective_prepass_taps))
                )
            while len(perspective_prepass_taps) < prepass_round_limit:
                prepass_tap = master.selected_tap_vector
                if (
                    prepass_tap in evaluated
                    or prepass_tap in perspective_prepass_taps
                ):
                    break
                now = time.perf_counter()
                prepass_residual = perspective_prepass_deadline - now
                if deadline is not None:
                    prepass_residual = min(prepass_residual, deadline - now)
                if prepass_residual <= 0.0:
                    break
                prepass_batch = scenario_executor.solve_batch(
                    contexts,
                    prepass_tap,
                    method,
                    None,
                    oracle_ac_limit,
                    max_wall_seconds=prepass_residual,
                    perspective_only=True,
                )
                perspective_prepass_oracles += prepass_batch.oracles
                perspective_prepass_batch_wall_seconds += (
                    prepass_batch.wall_seconds
                )
                perspective_prepass_work_seconds += prepass_batch.work_seconds
                scenario_oracle_batch_wall_seconds += prepass_batch.wall_seconds
                scenario_oracle_work_seconds += prepass_batch.work_seconds
                scenario_parallel_workers_effective = max(
                    scenario_parallel_workers_effective,
                    prepass_batch.effective_workers,
                )
                scenario_parallel_worker_failure_count += (
                    prepass_batch.worker_failure_count
                )
                prepass_bundle = _build_aggregated_selected_perspective_cut(
                    oracles=prepass_batch.oracles,
                    layout=layout,
                    selected_tap=prepass_tap,
                    nominal=nominal,
                    total_variation_radius=total_variation_radius,
                    source="luo_perspective_prepass_dual_cut",
                )
                if prepass_bundle is None:
                    break
                cuts += (prepass_bundle[0],)
                perspective_prepass_taps += (prepass_tap,)
                previous_master = master
                master = solve_factorized_master(
                    study,
                    cuts,
                    global_floor,
                    feasibility_cuts=master_feasibility_cuts,
                    excluded_tap_vectors=excluded_tap_vectors,
                    workspace=master_workspace,
                )
                if master.status != "optimal":
                    break
                if (
                    master.selected_tap_vector == prepass_tap
                    and not _master_lb_improved(
                        master.lower_bound,
                        previous_master.lower_bound,
                    )
                ):
                    break
            if master.status != "optimal":
                termination_reason = "master_infeasible"
                break
        if (
            not initial_iteration
            and partition_round_limit
            and transfer_mode != "baseline"
            and partition_oracle_sets
            and (
                iteration_limit is None
                or len(iterations) < iteration_limit
            )
        ):
            source_oracles = partition_oracle_sets[-1]
            source_signature = tuple(
                oracle.tap_vector for oracle in source_oracles
            )
            while len(partition_reference_taps) < partition_round_limit:
                reference_tap = master.selected_tap_vector
                reference_key = (source_signature, reference_tap)
                if reference_key in partition_reference_keys:
                    break
                if deadline is not None and time.perf_counter() >= deadline:
                    break
                partition_round = _build_partition_reference_round(
                    contexts=contexts,
                    oracles=source_oracles,
                    reference_tap=reference_tap,
                    nominal=nominal,
                    total_variation_radius=total_variation_radius,
                    artificial_penalty=leaf_penalty,
                    deadline=deadline,
                    include_source_reference=(
                        transfer_mode in {"pareto", "full"}
                    ),
                )
                partition_reference_keys.add(reference_key)
                partition_reference_taps += (reference_tap,)
                partition_reference_leaf_solves += (
                    partition_round.leaf_solve_count
                )
                partition_reference_failures += (
                    partition_round.status != "PASS"
                )
                partition_reference_selection_failures += (
                    partition_round.selection_failure_count
                )
                partition_reference_selection_fallbacks += (
                    partition_round.selection_fallback_count
                )
                partition_reference_selection_recovery_attempts += (
                    partition_round.selection_recovery_attempted_count
                )
                partition_reference_selection_recovered += (
                    partition_round.selection_recovered_count
                )
                partition_reference_selection_recovery_failures += (
                    partition_round.selection_recovery_failure_count
                )
                partition_reference_failure_reasons += (
                    partition_round.failure_reasons
                )
                partition_reference_selection_failure_reasons += (
                    partition_round.selection_failure_reasons
                )
                partition_reference_selection_fallback_reasons += (
                    partition_round.selection_fallback_reasons
                )
                partition_reference_wall_seconds += (
                    partition_round.wall_seconds
                )
                partition_reanchor_model_builds += (
                    partition_round.reanchor_model_build_count
                )
                partition_reanchor_reoptimizations += (
                    partition_round.reanchor_reoptimization_count
                )
                partition_reanchor_solver_recovery_attempts += (
                    partition_round.reanchor_solver_recovery_attempt_count
                )
                partition_reanchor_solver_recovered_cuts += (
                    partition_round.reanchor_solver_recovered_cut_count
                )
                partition_reanchor_solver_recovery_failures += (
                    partition_round.reanchor_solver_recovery_failure_count
                )
                partition_reanchor_refinement_solves += (
                    partition_round.reanchor_refinement_solve_count
                )
                partition_reanchor_refined_cuts += (
                    partition_round.reanchor_refined_cut_count
                )
                if not partition_round.cuts:
                    break
                previous_master = master
                cuts += partition_round.cuts
                partition_reference_cuts += partition_round.cuts
                master = solve_factorized_master(
                    study,
                    cuts,
                    global_floor,
                    feasibility_cuts=master_feasibility_cuts,
                    excluded_tap_vectors=excluded_tap_vectors,
                    workspace=master_workspace,
                )
                if master.status != "optimal":
                    break
                if (
                    master.selected_tap_vector == reference_tap
                    and not _master_lb_improved(
                        master.lower_bound,
                        previous_master.lower_bound,
                    )
                ):
                    break
                # Spend at most one pure reference on each Kocuk partition.
                # Further rounds require a new full oracle and a new dual face.
                break
            if master.status != "optimal":
                termination_reason = "master_infeasible"
                break
        if not initial_iteration:
            current_gap = _relative_gap(incumbent_upper, master.lower_bound)
            if incumbent_tap is not None and current_gap <= relative_gap_tolerance:
                termination_reason = "gap_tolerance"
                break
        oracle_wall_seconds = None
        if deadline is not None:
            oracle_wall_seconds = deadline - time.perf_counter()
            if oracle_wall_seconds <= 0.0:
                termination_reason = "wall_time_limit"
                break
        if iteration_limit is not None and len(iterations) >= iteration_limit:
            termination_reason = "iteration_limit"
            break

        selected_tap = (
            pending_initial_tap
            if initial_iteration else master.selected_tap_vector
        )
        pending_initial_tap = None
        if not initial_iteration:
            previous_lower = selected_lower_bounds.get(selected_tap)
            if previous_lower is not None:
                repeated_master_point_count += 1
                if not _master_lb_improved(master.lower_bound, previous_lower):
                    termination_reason = "repeated_master_point_no_progress"
                    break
            selected_lower_bounds[selected_tap] = master.lower_bound
        iteration = len(iterations) + 1
        oracle_batch = scenario_executor.solve_batch(
            contexts,
            selected_tap,
            method,
            1 if method == "B5" else max_spatial_nodes,
            oracle_ac_limit,
            max_wall_seconds=oracle_wall_seconds,
            continuation_wall_fraction=(
                continuation_wall_fraction if method == "M" else None
            ),
            use_leaf_parametric_cuts=use_leaf_parametric_cuts,
            leaf_parametric_wall_fraction=leaf_parametric_fraction,
            leaf_artificial_penalty=leaf_penalty,
            leaf_local_parametric_obbt_max_targets=(
                leaf_local_pobbt_target_limit
            ),
            leaf_local_parametric_obbt_wall_fraction=(
                leaf_local_pobbt_wall_fraction
            ),
        )
        scenario_oracles = oracle_batch.oracles
        scenario_oracle_batch_wall_seconds += oracle_batch.wall_seconds
        scenario_oracle_work_seconds += oracle_batch.work_seconds
        scenario_parallel_workers_effective = max(
            scenario_parallel_workers_effective,
            oracle_batch.effective_workers,
        )
        scenario_parallel_worker_failure_count += (
            oracle_batch.worker_failure_count
        )
        oracles += scenario_oracles
        scenario_upper = tuple(oracle.upper_bound for oracle in scenario_oracles)
        evaluated += (selected_tap,)
        if any(oracle.ac_status == "INFEASIBLE" for oracle in scenario_oracles):
            accepted_feasibility_cuts: list[
                MatpowerMasterFeasibilityCut
            ] = []
            if use_root_perspective_feasibility_cuts:
                for context, oracle in zip(contexts, scenario_oracles):
                    if (
                        oracle.ac_status != "INFEASIBLE"
                        or oracle.root_node is None
                        or oracle.root_node.solver_status
                        not in CERTIFIED_INFEASIBLE_STATUSES
                        or context.perspective is None
                    ):
                        continue
                    remaining = (
                        None
                        if deadline is None
                        else deadline - time.perf_counter()
                    )
                    attempt = _solve_root_perspective_feasibility_cut(
                        context,
                        oracle,
                        selected_tap,
                        remaining_wall_seconds=remaining,
                        max_wall_seconds=root_feasibility_cut_wall_limit,
                    )
                    root_feasibility_attempts.append(attempt)
                    if attempt.cut is not None:
                        accepted_feasibility_cuts.append(attempt.cut)
                        root_feasibility_cuts.append(attempt.cut)
            if use_root_conflict_cuts and not accepted_feasibility_cuts:
                remaining = (
                    None
                    if deadline is None
                    else deadline - time.perf_counter()
                )
                conflict_budget = (
                    root_conflict_total_wall_limit
                    if remaining is None
                    else min(root_conflict_total_wall_limit, remaining)
                )
                conflict_deadline = (
                    time.perf_counter() + conflict_budget
                    if conflict_budget > 0.0
                    else time.perf_counter()
                )
                for context, oracle in zip(contexts, scenario_oracles):
                    if (
                        accepted_feasibility_cuts
                        or oracle.ac_status != "INFEASIBLE"
                        or oracle.root_node is None
                        or oracle.root_node.solver_status
                        not in CERTIFIED_INFEASIBLE_STATUSES
                    ):
                        continue
                    for dropped_device_index in root_conflict_device_indices:
                        remaining_conflict = (
                            conflict_deadline - time.perf_counter()
                        )
                        if remaining_conflict <= 0.0:
                            break
                        attempt = (
                            solve_matpower_hamming_one_root_conflict_cut(
                                context.study,
                                selected_tap,
                                scenario_name=context.name,
                                dropped_device_index=dropped_device_index,
                                completion_wall_seconds=min(
                                    root_conflict_completion_wall_limit,
                                    remaining_conflict,
                                ),
                                total_wall_seconds=remaining_conflict,
                                stop_on_first_noncertificate=False,
                                allow_certified_subset=True,
                                minimum_certified_completion_count=(
                                    root_conflict_minimum
                                ),
                                target_certified_completion_count=(
                                    root_conflict_target
                                ),
                                anchor_first=True,
                                certificate_solver_kwargs={
                                    "use_kocuk_callback_policy": True,
                                    "solver_name": "CLARABEL",
                                    "obbt_solver_name": (
                                        scenario_executor.obbt_solver_name
                                    ),
                                    "obbt_solver_threads": (
                                        scenario_executor.obbt_solver_threads
                                    ),
                                },
                            )
                        )
                        root_conflict_attempts.append(attempt)
                        if attempt.cut is not None:
                            accepted_feasibility_cuts.append(attempt.cut)
                            root_conflict_cuts.append(attempt.cut)
                            break
            if accepted_feasibility_cuts:
                master_feasibility_cuts.extend(accepted_feasibility_cuts)
                generated_feasibility_source = (
                    "luo_hamming_one_root_conflict_cut"
                    if accepted_feasibility_cuts[0] in root_conflict_cuts
                    else "luo_root_perspective_feasibility_cut"
                )
            else:
                excluded_tap_vectors += (selected_tap,)
                if use_root_perspective_feasibility_cuts:
                    root_feasibility_fallback_no_good_count += 1
                if use_root_conflict_cuts:
                    root_conflict_fallback_no_good_count += 1
                generated_feasibility_source = (
                    "luo_ac_infeasibility_no_good"
                )
            updated_master = solve_factorized_master(
                study,
                cuts,
                global_floor,
                feasibility_cuts=master_feasibility_cuts,
                excluded_tap_vectors=excluded_tap_vectors,
                workspace=master_workspace,
            )
            iterations += (
                MatpowerLuoIteration(
                    iteration=iteration,
                    selected_tap_vector=selected_tap,
                    master_lower_bound=updated_master.lower_bound,
                    incumbent_upper_bound=incumbent_upper,
                    relative_gap=_relative_gap(
                        incumbent_upper,
                        updated_master.lower_bound,
                    ),
                    scenario_lower_bounds=tuple(
                        oracle.lower_bound for oracle in scenario_oracles
                    ),
                    scenario_upper_bounds=scenario_upper,
                    lower_cut_probabilities=(),
                    upper_bound_probabilities=(),
                    generated_cut_source=generated_feasibility_source,
                    scenario_oracle_batch_wall_seconds=(
                        oracle_batch.wall_seconds
                    ),
                    scenario_oracle_work_seconds=oracle_batch.work_seconds,
                    scenario_parallel_workers_effective=(
                        oracle_batch.effective_workers
                    ),
                ),
            )
            master = updated_master
            if master.status != "optimal":
                termination_reason = "master_infeasible"
                break
            if deadline is not None and time.perf_counter() >= deadline:
                termination_reason = "wall_time_limit"
                break
            if iteration_limit is not None and len(iterations) >= iteration_limit:
                termination_reason = "iteration_limit"
                break
            continue
        fractional_preconditioner_cuts: tuple[MatpowerMasterCut, ...] = ()
        if (
            partition_round_limit
            and transfer_mode != "baseline"
            and all(
                _oracle_has_complete_leaf_parametric_bundle(oracle)
                for oracle in scenario_oracles
            )
        ):
            partition_oracle_sets += (scenario_oracles,)
            source_signature = tuple(
                oracle.tap_vector for oracle in scenario_oracles
            )
            if (
                transfer_mode in {"fractional", "full"}
                and source_signature
                not in partition_fractional_preconditioned_signatures
                and len(partition_fractional_preconditioned_signatures)
                < fractional_reanchor_round_limit
            ):
                fractional_round = _build_partition_fractional_preconditioner(
                    contexts=contexts,
                    oracles=scenario_oracles,
                    nominal=nominal,
                    total_variation_radius=total_variation_radius,
                    artificial_penalty=leaf_penalty,
                    deadline=deadline,
                    max_interaction_order=(
                        fractional_reanchor_order
                    ),
                    scenario_executor=scenario_executor,
                )
                partition_fractional_preconditioned_signatures.add(
                    source_signature
                )
                partition_reference_leaf_solves += (
                    fractional_round.leaf_solve_count
                )
                partition_reference_failures += (
                    fractional_round.status != "PASS"
                )
                partition_reference_selection_failures += (
                    fractional_round.selection_failure_count
                )
                partition_reference_selection_fallbacks += (
                    fractional_round.selection_fallback_count
                )
                partition_reference_selection_recovery_attempts += (
                    fractional_round.selection_recovery_attempted_count
                )
                partition_reference_selection_recovered += (
                    fractional_round.selection_recovered_count
                )
                partition_reference_selection_recovery_failures += (
                    fractional_round.selection_recovery_failure_count
                )
                partition_reference_failure_reasons += (
                    fractional_round.failure_reasons
                )
                partition_reference_selection_failure_reasons += (
                    fractional_round.selection_failure_reasons
                )
                partition_reference_selection_fallback_reasons += (
                    fractional_round.selection_fallback_reasons
                )
                partition_reference_wall_seconds += (
                    fractional_round.wall_seconds
                )
                partition_fractional_scenario_workers_effective = max(
                    partition_fractional_scenario_workers_effective,
                    fractional_round.scenario_workers_effective,
                )
                partition_reanchor_model_builds += (
                    fractional_round.reanchor_model_build_count
                )
                partition_reanchor_reoptimizations += (
                    fractional_round.reanchor_reoptimization_count
                )
                partition_reanchor_solver_recovery_attempts += (
                    fractional_round.reanchor_solver_recovery_attempt_count
                )
                partition_reanchor_solver_recovered_cuts += (
                    fractional_round.reanchor_solver_recovered_cut_count
                )
                partition_reanchor_solver_recovery_failures += (
                    fractional_round.reanchor_solver_recovery_failure_count
                )
                partition_reanchor_refinement_solves += (
                    fractional_round.reanchor_refinement_solve_count
                )
                partition_reanchor_refined_cuts += (
                    fractional_round.reanchor_refined_cut_count
                )
                fractional_preconditioner_cuts = fractional_round.cuts
        finite_upper = all(math.isfinite(value) for value in scenario_upper)
        upper_probabilities: tuple[float, ...] = ()
        if finite_upper:
            upper_probabilities = solve_worst_case_distribution(
                scenario_upper,
                nominal=nominal,
                total_variation_radius=total_variation_radius,
            )
            candidate_upper = sum(
                probability * value
                for probability, value in zip(upper_probabilities, scenario_upper)
            )
            if candidate_upper < incumbent_upper:
                incumbent_upper = candidate_upper
                incumbent_tap = selected_tap
                incumbent_probabilities = upper_probabilities
        selected_perspective_bundle = (
            _build_aggregated_selected_perspective_cut(
                oracles=scenario_oracles,
                layout=layout,
                selected_tap=selected_tap,
                nominal=nominal,
                total_variation_radius=total_variation_radius,
            )
        )
        root_oracles: tuple[MatpowerLuoOracle, ...] = ()
        if method == "M":
            root_views = tuple(
                _root_only_oracle_view(oracle)
                for oracle in scenario_oracles
            )
            if all(view is not None for view in root_views):
                root_oracles = tuple(
                    view for view in root_views if view is not None
                )
        generated_bundles: tuple[_AggregatedLuoCutBundle, ...] = ()
        if root_oracles:
            root_bundle = _build_aggregated_luo_cut(
                oracles=root_oracles,
                contexts=contexts,
                layout=layout,
                selected_tap=selected_tap,
                nominal=nominal,
                total_variation_radius=total_variation_radius,
                source="luo_bnu_cglp_m_root_first",
            )
            if root_bundle is not None:
                generated_bundles += (root_bundle,)
        final_bundle = _build_aggregated_luo_cut(
            oracles=scenario_oracles,
            contexts=contexts,
            layout=layout,
            selected_tap=selected_tap,
            nominal=nominal,
            total_variation_radius=total_variation_radius,
            source=(
                "luo_bnu_cglp_m_leaf_parametric_refinement"
                if method == "M"
                and all(
                    _oracle_has_complete_leaf_parametric_bundle(oracle)
                    for oracle in scenario_oracles
                )
                else "luo_bnu_cglp_m_spatial_refinement"
                if method == "M" and root_oracles
                else f"luo_bnu_cglp_{method.lower()}"
            ),
        )
        refinement_is_distinct = (
            method != "M"
            or not root_oracles
            or not generated_bundles
            or any(
                oracle.spatial_branch_count > 0
                for oracle in scenario_oracles
            )
        )
        if final_bundle is not None and refinement_is_distinct:
            generated_bundles += (final_bundle,)
        if (
            not generated_bundles
            and selected_perspective_bundle is None
            and not fractional_preconditioner_cuts
        ):
            termination_reason = (
                "wall_time_limit"
                if deadline is not None
                and time.perf_counter() >= deadline
                else "oracle_incomplete"
            )
            break
        selected_perspective_cuts = (
            (selected_perspective_bundle[0],)
            if selected_perspective_bundle is not None
            else ()
        )
        new_cuts = (
            selected_perspective_cuts
            + tuple(bundle.cut for bundle in generated_bundles)
            + fractional_preconditioner_cuts
        )
        cuts += new_cuts
        partition_reference_cuts += fractional_preconditioner_cuts
        for bundle in generated_bundles:
            cglp_backing_oracles += bundle.backing_oracles
        if generated_bundles:
            lower_probabilities = generated_bundles[-1].probabilities
            lower_bound_oracles = generated_bundles[-1].backing_oracles
        elif selected_perspective_bundle is not None:
            assert selected_perspective_bundle is not None
            lower_probabilities = selected_perspective_bundle[1]
            lower_bound_oracles = scenario_oracles
        else:
            lower_probabilities = ()
            lower_bound_oracles = scenario_oracles

        updated_master = solve_factorized_master(
            study,
            cuts,
            global_floor,
            feasibility_cuts=master_feasibility_cuts,
            excluded_tap_vectors=excluded_tap_vectors,
            workspace=master_workspace,
        )
        gap = _relative_gap(incumbent_upper, updated_master.lower_bound)
        iterations += (
            MatpowerLuoIteration(
                iteration=iteration,
                selected_tap_vector=selected_tap,
                master_lower_bound=updated_master.lower_bound,
                incumbent_upper_bound=incumbent_upper,
                relative_gap=gap,
                scenario_lower_bounds=tuple(
                    oracle.lower_bound for oracle in lower_bound_oracles
                ),
                scenario_upper_bounds=scenario_upper,
                lower_cut_probabilities=lower_probabilities,
                upper_bound_probabilities=upper_probabilities,
                generated_cut_source="+".join(
                    cut.source for cut in new_cuts
                ),
                scenario_oracle_batch_wall_seconds=oracle_batch.wall_seconds,
                scenario_oracle_work_seconds=oracle_batch.work_seconds,
                scenario_parallel_workers_effective=(
                    oracle_batch.effective_workers
                ),
            ),
        )
        master = updated_master
        if master.status != "optimal":
            termination_reason = "master_infeasible"
            break
        if gap <= relative_gap_tolerance:
            termination_reason = "gap_tolerance"
            break
        if deadline is not None and time.perf_counter() >= deadline:
            termination_reason = "wall_time_limit"
            break
        if iteration_limit is not None and len(iterations) >= iteration_limit:
            termination_reason = "iteration_limit"
            break
    final_master_ac_recovery_status = "NOT_NEEDED"
    final_master_ac_recovery_reason = "NOT_APPLICABLE"
    final_master_ac_recovery_tap = None
    final_master_ac_recovery_requested_indices: tuple[int, ...] = ()
    final_master_ac_recovery_improved_indices: tuple[int, ...] = ()
    final_master_ac_recovery_statuses: tuple[str, ...] = ()
    final_master_ac_recovery_upper_bounds: tuple[float, ...] = ()
    final_master_ac_recovery_batch_wall_seconds = 0.0
    final_master_ac_recovery_work_seconds = 0.0
    final_master_ac_recovery_warm_starts: dict[
        int,
        MatpowerACOPFWarmStart,
    ] = {}
    recovery_tap = (
        master.selected_tap_vector
        if master.status == "optimal" else None
    )
    recovery_indices = (
        _latest_scenario_oracle_indices(contexts, recovery_tap, oracles)
        if recovery_tap is not None
        and recovery_tap != incumbent_tap
        and recovery_tap in evaluated
        else ()
    )
    recovery_requests = (
        _final_master_ac_recovery_requests(
            recovery_indices,
            oracles,
            relative_gap_tolerance,
        )
        if len(recovery_indices) == len(contexts)
        else ()
    )
    if recovery_requests:
        final_master_ac_recovery_tap = recovery_tap
        final_master_ac_recovery_requested_indices = tuple(
            scenario_index for scenario_index, _mode in recovery_requests
        )
        recovery_modes = tuple(
            mode for _scenario_index, mode in recovery_requests
        )
        final_master_ac_recovery_reason = (
            recovery_modes[0]
            if len(set(recovery_modes)) == 1
            else "MIXED_MISSING_AND_LOW_QUALITY_UPPER_BOUNDS"
        )
        requested_contexts = tuple(
            contexts[scenario_index]
            for scenario_index in final_master_ac_recovery_requested_indices
        )
        requested_oracle_indices = tuple(
            recovery_indices[scenario_index]
            for scenario_index in final_master_ac_recovery_requested_indices
        )
        improve_upper_bounds = tuple(
            mode == "LOW_QUALITY_FINITE_UPPER_BOUND"
            for mode in recovery_modes
        )
        remaining_outer_wall = (
            wall_limit - (time.perf_counter() - start)
            if wall_limit is not None else 0.0
        )
        recovery_wall_seconds = min(
            oracle_ac_limit,
            FINAL_MASTER_AC_RECOVERY_MAX_RESERVE_FRACTION
            * max(0.0, remaining_outer_wall),
        )
        if recovery_wall_seconds <= 0.0:
            final_master_ac_recovery_status = "WALL_TIME_LIMIT"
        else:
            warm_starts = tuple(
                _kocuk_ac_warm_start(
                    oracles[index].root_node,
                    context.study,
                )
                if oracles[index].root_node is not None else None
                for context, index in zip(
                    requested_contexts,
                    requested_oracle_indices,
                )
            )
            recovery_batch = scenario_executor.solve_ac_recovery_batch(
                requested_contexts,
                recovery_tap,
                oracle_ac_limit,
                max_wall_seconds=recovery_wall_seconds,
                warm_starts=warm_starts,
                improve_upper_bounds=improve_upper_bounds,
            )
            final_master_ac_recovery_batch_wall_seconds = (
                recovery_batch.wall_seconds
            )
            final_master_ac_recovery_work_seconds = (
                recovery_batch.work_seconds
            )
            scenario_oracle_batch_wall_seconds += recovery_batch.wall_seconds
            scenario_oracle_work_seconds += recovery_batch.work_seconds
            scenario_parallel_workers_effective = max(
                scenario_parallel_workers_effective,
                recovery_batch.effective_workers,
            )
            final_master_ac_recovery_statuses = tuple(
                result.ac_result.status for result in recovery_batch.results
            )
            prior_requested_upper_bounds = tuple(
                oracles[index].upper_bound
                for index in requested_oracle_indices
            )
            oracles = _merge_final_master_ac_recovery(
                oracles,
                requested_oracle_indices,
                recovery_batch.results,
            )
            final_master_ac_recovery_improved_indices = tuple(
                scenario_index
                for scenario_index, oracle_index, prior_upper in zip(
                    final_master_ac_recovery_requested_indices,
                    requested_oracle_indices,
                    prior_requested_upper_bounds,
                )
                if oracles[oracle_index].upper_bound < prior_upper
            )
            for scenario_index, recovery_result in zip(
                final_master_ac_recovery_requested_indices,
                recovery_batch.results,
            ):
                if (
                    scenario_index
                    not in final_master_ac_recovery_improved_indices
                ):
                    continue
                warm_start = _ac_result_warm_start(recovery_result.ac_result)
                if warm_start is not None:
                    final_master_ac_recovery_warm_starts[
                        scenario_index
                    ] = warm_start
            final_master_ac_recovery_upper_bounds = tuple(
                oracles[index].upper_bound for index in recovery_indices
            )
            physical_recovery = all(
                _oracle_has_physical_ac_upper_bound(oracles[index])
                for index in recovery_indices
            )
            requests_resolved = all(
                _oracle_has_physical_ac_upper_bound(
                    oracles[recovery_indices[scenario_index]]
                )
                and (
                    mode == "MISSING_UPPER_BOUND"
                    or _oracle_ac_upper_relative_gap(
                        oracles[recovery_indices[scenario_index]]
                    ) <= relative_gap_tolerance
                )
                for scenario_index, mode in recovery_requests
            )
            final_master_ac_recovery_status = (
                "PASS" if requests_resolved else "PARTIAL"
            )
            if physical_recovery:
                recovery_probabilities = solve_worst_case_distribution(
                    final_master_ac_recovery_upper_bounds,
                    nominal=nominal,
                    total_variation_radius=total_variation_radius,
                )
                recovery_upper = sum(
                    probability * value
                    for probability, value in zip(
                        recovery_probabilities,
                        final_master_ac_recovery_upper_bounds,
                    )
                )
                if recovery_upper < incumbent_upper:
                    incumbent_upper = recovery_upper
                    incumbent_tap = recovery_tap
                    incumbent_probabilities = recovery_probabilities
    main_loop_oracles = oracles
    main_loop_cglp_cut_count = sum(cut.source.startswith("luo_bnu_cglp") for cut in cuts)
    branching_certificate_status = "NOT_APPLICABLE"
    branching_certificate_solved_nodes = 0
    branching_certificate_ac_objective_ceiling_count = 0
    branching_certificate_ac_warm_start_count = 0
    certificate_runtime_seconds = 0.0
    if (
        require_branching_certificate
        and method in {"B4", "M"}
        and incumbent_tap is not None and master.status == "optimal"
        and (wall_limit is None or time.perf_counter() - start < wall_limit)
    ):
        certificate_start = time.perf_counter()
        certificate_wall_seconds = (
            wall_limit - (certificate_start - start)
            if wall_limit is not None
            else None
        )
        certificate_incumbent_indices = _latest_scenario_oracle_indices(
            contexts,
            incumbent_tap,
            oracles,
        )
        certificate_ac_warm_starts = tuple(
            (
                final_master_ac_recovery_warm_starts.get(scenario_index)
                if incumbent_tap == recovery_tap else None
            )
            for scenario_index in range(len(contexts))
        )
        certificate_ac_objective_ceilings = (
            tuple(
                (
                    _branching_certificate_ac_objective_ceiling(
                        oracles[index]
                    )
                    if warm_start is not None else None
                )
                for index, warm_start in zip(
                    certificate_incumbent_indices,
                    certificate_ac_warm_starts,
                )
            )
            if len(certificate_incumbent_indices) == len(contexts)
            else tuple(None for _ in contexts)
        )
        branching_certificate_ac_objective_ceiling_count = sum(
            ceiling is not None
            for ceiling in certificate_ac_objective_ceilings
        )
        branching_certificate_ac_warm_start_count = sum(
            warm_start is not None
            for warm_start in certificate_ac_warm_starts
        )
        if certificate_wall_seconds is None or certificate_wall_seconds > 0.0:
            certificate_batch = scenario_executor.solve_batch(
                contexts,
                incumbent_tap,
                method,
                max_spatial_nodes,
                oracle_ac_limit,
                max_wall_seconds=certificate_wall_seconds,
                branching_certificate=True,
                use_leaf_parametric_cuts=use_leaf_parametric_cuts,
                leaf_parametric_wall_fraction=leaf_parametric_fraction,
                leaf_artificial_penalty=leaf_penalty,
                leaf_local_parametric_obbt_max_targets=(
                    leaf_local_pobbt_target_limit
                ),
                leaf_local_parametric_obbt_wall_fraction=(
                    leaf_local_pobbt_wall_fraction
                ),
                branching_certificate_ac_objective_ceilings=(
                    certificate_ac_objective_ceilings
                ),
                branching_certificate_ac_warm_starts=(
                    certificate_ac_warm_starts
                ),
            )
            certificate_oracles = certificate_batch.oracles
            scenario_oracle_batch_wall_seconds += certificate_batch.wall_seconds
            scenario_oracle_work_seconds += certificate_batch.work_seconds
            scenario_parallel_workers_effective = max(
                scenario_parallel_workers_effective,
                certificate_batch.effective_workers,
            )
            scenario_parallel_worker_failure_count += (
                certificate_batch.worker_failure_count
            )
        else:
            certificate_oracles = ()
        certificate_source = (
            f"luo_bnu_cglp_{method.lower()}_"
            + (
                "leaf_parametric_branching_certificate"
                if certificate_oracles
                and all(
                    _oracle_has_complete_leaf_parametric_bundle(oracle)
                    for oracle in certificate_oracles
                )
                else "spatial_branching_certificate"
            )
        )
        certificate_bundle = (
            _build_aggregated_luo_cut(
                oracles=certificate_oracles,
                contexts=contexts,
                layout=layout,
                selected_tap=incumbent_tap,
                nominal=nominal,
                total_variation_radius=total_variation_radius,
                source=certificate_source,
            )
            if certificate_oracles else None
        )
        certificate_ready = certificate_bundle is not None
        if certificate_ready:
            cuts += (certificate_bundle.cut,)
            cglp_backing_oracles += certificate_bundle.backing_oracles
        oracles += certificate_oracles
        branching_certificate_solved_nodes = min(
            (oracle.spatial_nodes for oracle in certificate_oracles),
            default=0,
        )
        branching_certificate_status = (
            "PASS"
            if certificate_ready
            and all(
                oracle.spatial_status == "PASS"
                and oracle.spatial_nodes >= 3
                and oracle.spatial_branch_count >= 1
                and oracle.coverage_status == "PASS"
                for oracle in certificate_oracles
            )
            else "PARTIAL"
        )
        certificate_runtime_seconds = time.perf_counter() - certificate_start
    elif (
        require_branching_certificate
        and method in {"B4", "M"}
        and incumbent_tap is not None
        and wall_limit is not None
    ):
        branching_certificate_status = "PARTIAL"
    assert all(len(cut.coefficients) == layout.width for cut in cuts)
    assert all(
        len(cut.coefficients) == layout.width
        for cut in master_feasibility_cuts
    )
    final_master = solve_factorized_master(
        study,
        cuts,
        global_floor,
        feasibility_cuts=master_feasibility_cuts,
        excluded_tap_vectors=excluded_tap_vectors,
        workspace=master_workspace,
    )
    if final_master.status != "optimal":
        termination_reason = "master_infeasible"
    bounds_certified = incumbent_tap is not None and final_master.status == "optimal"
    lower_bound = final_master.lower_bound
    absolute_gap = max(0.0, incumbent_upper - lower_bound) if bounds_certified else inf
    relative_gap = _relative_gap(incumbent_upper, lower_bound) if bounds_certified else inf
    recourse_oracles = tuple(
        oracle
        for oracle in cglp_backing_oracles
        if oracle.ac_status != "INFEASIBLE"
    )
    cut_backing_missing_dual_leaf_count = sum(
        _uncovered_missing_dual_leaf_count(oracle)
        for oracle in recourse_oracles
    )
    strict_luo = _strict_luo_status(cuts, recourse_oracles, final_master)
    integrated = _integrated_status(
        method,
        strict_luo,
        recourse_oracles,
        branching_certificate_status,
        require_branching_certificate,
    )
    success = (
        incumbent_tap is not None
        and termination_reason != "master_infeasible"
        and relative_gap <= relative_gap_tolerance
        and strict_luo == "PASS"
        and (method == "B3" or integrated == "PASS")
        and partition_reference_failures == 0
    )
    cglp_cuts = tuple(cut for cut in cuts if cut.source.startswith("luo_bnu_cglp"))
    certificate_oracles = oracles[len(main_loop_oracles):]
    base_oracle_policy = (
        "initial_tap_then_perspective_prepass_then_master_selected"
        if initial_tap is not None and prepass_round_limit
        else "perspective_prepass_then_master_selected"
        if prepass_round_limit
        else "initial_tap_then_master_selected"
        if initial_tap is not None
        else "master_selected_tap_only"
    )
    oracle_policy = (
        f"{base_oracle_policy}_with_inherited_partition_"
        f"reference_screening_{transfer_mode}"
        if partition_round_limit and transfer_mode != "baseline"
        else base_oracle_policy
    )
    scenario_executor.close()
    return MatpowerLuoResult(
        status="PASS" if success else "PARTIAL",
        method=method,
        strict_luo_status=strict_luo,
        integrated_kocuk_luo_status=integrated,
        best_tap_vector=incumbent_tap,
        lower_bound=lower_bound,
        upper_bound=incumbent_upper,
        absolute_gap=absolute_gap,
        relative_gap=relative_gap,
        final_master=final_master,
        master_iteration_count=len(iterations),
        cglp_cut_count=len(cglp_cuts),
        perspective_master_cut_count=len(perspective_cuts),
        perspective_local_copy_count=perspective_local_copy_count,
        perspective_anchor_count=perspective_anchor_count,
        perspective_anchor_interaction_order=anchor_interaction_order,
        parametric_obbt_cut_count=sum(
            len(context.pobbt.cuts) if context.pobbt is not None else 0
            for context in contexts
        ),
        raw_dual_row_count=sum(cut.raw_dual_row_count for cut in cglp_cuts),
        missing_dual_row_count=sum(cut.missing_dual_row_count for cut in cglp_cuts),
        max_cglp_certificate_residual=max(
            (cut.max_cglp_certificate_residual for cut in cglp_cuts),
            default=inf,
        ),
        spatial_node_count=sum(oracle.spatial_nodes for oracle in oracles),
        cycle_cut_count=sum(oracle.cycle_cut_count for oracle in oracles),
        obbt_problem_count=sum(oracle.obbt_problem_count for oracle in oracles),
        obbt_solver_failure_count=sum(
            oracle.obbt_solver_failure_count for oracle in oracles
        ),
        obbt_solver_name=getattr(
            scenario_executor,
            "obbt_solver_name",
            _normalise_obbt_solver_name(obbt_solver_name),
        ),
        obbt_solver_threads=getattr(
            scenario_executor,
            "obbt_solver_threads",
            obbt_solver_threads,
        ),
        obbt_model_build_count=sum(
            oracle.obbt_model_build_count for oracle in oracles
        ),
        obbt_native_reoptimization_count=sum(
            oracle.obbt_native_reoptimization_count for oracle in oracles
        ),
        kocuk_solver_attempt_count=sum(
            oracle.kocuk_solver_attempt_count for oracle in oracles
        ),
        kocuk_solver_recovered_solve_count=sum(
            oracle.kocuk_solver_recovered_solve_count for oracle in oracles
        ),
        kocuk_solver_exhausted_recovery_count=sum(
            oracle.kocuk_solver_exhausted_recovery_count
            for oracle in oracles
        ),
        main_oracle_relative_gap_tolerance=(
            getattr(
                scenario_executor,
                "main_oracle_relative_gap_tolerance",
                main_oracle_gap_tolerance,
            )
        ),
        cycle_sdp_solver_error_count=sum(
            oracle.cycle_sdp_solver_error_count for oracle in oracles
        ),
        cycle_sdp_skipped_cycle_count=sum(
            oracle.cycle_sdp_skipped_cycle_count for oracle in oracles
        ),
        cut_backing_missing_dual_leaf_count=(
            cut_backing_missing_dual_leaf_count
        ),
        branching_certificate_ac_objective_ceiling_count=(
            branching_certificate_ac_objective_ceiling_count
        ),
        branching_certificate_ac_warm_start_count=(
            branching_certificate_ac_warm_start_count
        ),
        final_master_ac_recovery_status=(
            final_master_ac_recovery_status
        ),
        final_master_ac_recovery_reason=(
            final_master_ac_recovery_reason
        ),
        final_master_ac_recovery_tap_vector=(
            final_master_ac_recovery_tap
        ),
        final_master_ac_recovery_requested_scenario_indices=(
            final_master_ac_recovery_requested_indices
        ),
        final_master_ac_recovery_improved_scenario_indices=(
            final_master_ac_recovery_improved_indices
        ),
        final_master_ac_recovery_scenario_statuses=(
            final_master_ac_recovery_statuses
        ),
        final_master_ac_recovery_scenario_upper_bounds=(
            final_master_ac_recovery_upper_bounds
        ),
        final_master_ac_recovery_batch_wall_seconds=(
            final_master_ac_recovery_batch_wall_seconds
        ),
        final_master_ac_recovery_work_seconds=(
            final_master_ac_recovery_work_seconds
        ),
        branching_certificate_status=branching_certificate_status,
        branching_certificate_solved_nodes=branching_certificate_solved_nodes,
        main_loop_cglp_cut_count=main_loop_cglp_cut_count,
        certificate_cglp_cut_count=len(cglp_cuts) - main_loop_cglp_cut_count,
        main_loop_spatial_nodes=sum(
            oracle.spatial_nodes for oracle in main_loop_oracles
        ),
        certificate_spatial_nodes=sum(
            oracle.spatial_nodes for oracle in certificate_oracles
        ),
        root_only_oracle_count=sum(
            oracle.spatial_nodes == 1 and oracle.spatial_branch_count == 0
            for oracle in oracles
        ),
        branching_oracle_count=sum(
            oracle.spatial_nodes > 1 or oracle.spatial_branch_count > 0
            for oracle in oracles
        ),
        certificate_runtime_seconds=certificate_runtime_seconds,
        scenario_count=len(contexts),
        final_worst_case_probabilities=incumbent_probabilities,
        evaluated_tap_vectors=tuple(evaluated),
        oracle_policy=oracle_policy,
        initial_tap_vector=initial_tap,
        selector_encoding="factorized_per_pst_one_hot",
        selector_binary_count=layout.width,
        cartesian_tap_vector_count=layout.cartesian_point_count,
        active_path_materialized_tap_vectors=False,
        active_path_uses_exhaustive_truth=False,
        termination_reason=termination_reason,
        repeated_master_point_count=repeated_master_point_count,
        tap_cost_total=0.0,
        wall_seconds=time.perf_counter() - start,
        cuts=tuple(cuts),
        iterations=tuple(iterations),
        oracles=tuple(oracles),
        master_model_build_count=master_workspace.model_build_count,
        master_logical_solve_count=master_workspace.logical_solve_count,
        master_reoptimization_count=master_workspace.reoptimization_count,
        perspective_obbt_solver_failure_count=sum(
            context.pobbt.solver_failure_count
            if context.pobbt is not None else 0
            for context in contexts
        ),
        perspective_obbt_time_limit_count=sum(
            bool(context.pobbt.time_limit_reached)
            if context.pobbt is not None else False
            for context in contexts
        ),
        perspective_obbt_model_build_count=sum(
            getattr(context.pobbt, "model_build_count", 0)
            if context.pobbt is not None else 0
            for context in contexts
        ),
        perspective_obbt_reoptimization_count=sum(
            getattr(context.pobbt, "reoptimization_count", 0)
            if context.pobbt is not None else 0
            for context in contexts
        ),
        perspective_obbt_solver_recovery_attempt_count=sum(
            getattr(context.pobbt, "solver_recovery_attempt_count", 0)
            if context.pobbt is not None else 0
            for context in contexts
        ),
        perspective_obbt_solver_recovered_cut_count=sum(
            getattr(context.pobbt, "solver_recovered_cut_count", 0)
            if context.pobbt is not None else 0
            for context in contexts
        ),
        perspective_obbt_solver_recovery_failure_count=sum(
            getattr(context.pobbt, "solver_recovery_failure_count", 0)
            if context.pobbt is not None else 0
            for context in contexts
        ),
        perspective_obbt_workers_requested=sum(
            getattr(context.pobbt, "workers_requested", 1)
            if context.pobbt is not None else 0
            for context in contexts
        ),
        perspective_obbt_workers_effective=sum(
            getattr(context.pobbt, "workers_effective", 1)
            if context.pobbt is not None else 0
            for context in contexts
        ),
        feasibility_no_good_cut_count=len(excluded_tap_vectors),
        root_feasibility_cut_enabled=(
            use_root_perspective_feasibility_cuts
        ),
        root_feasibility_cut_attempted_count=len(
            root_feasibility_attempts
        ),
        root_feasibility_cut_count=len(root_feasibility_cuts),
        root_feasibility_cut_fallback_no_good_count=(
            root_feasibility_fallback_no_good_count
        ),
        root_feasibility_cut_solver_failure_count=sum(
            attempt.status == "SOLVER_FAILURE"
            for attempt in root_feasibility_attempts
        ),
        root_feasibility_cut_certificate_failure_count=sum(
            attempt.status == "CERTIFICATE_FAILURE"
            for attempt in root_feasibility_attempts
        ),
        root_feasibility_cut_time_limit_count=sum(
            attempt.status in {"TIME_LIMIT", "WALL_TIME_LIMIT"}
            for attempt in root_feasibility_attempts
        ),
        root_feasibility_cut_work_seconds=sum(
            attempt.wall_seconds for attempt in root_feasibility_attempts
        ),
        root_feasibility_cut_max_dual_objective_gap=max(
            (cut.dual_objective_gap for cut in root_feasibility_cuts),
            default=0.0,
        ),
        root_feasibility_cut_max_dual_relative_gap=max(
            (cut.dual_relative_gap for cut in root_feasibility_cuts),
            default=0.0,
        ),
        root_feasibility_cut_min_anchor_margin=min(
            (cut.anchor_margin for cut in root_feasibility_cuts),
            default=float("inf"),
        ),
        root_feasibility_cut_max_wall_seconds=(
            root_feasibility_cut_wall_limit
        ),
        root_feasibility_cuts=tuple(root_feasibility_cuts),
        root_feasibility_cut_attempts=tuple(root_feasibility_attempts),
        root_conflict_cut_enabled=use_root_conflict_cuts,
        root_conflict_cut_attempted_count=len(root_conflict_attempts),
        root_conflict_cut_count=len(root_conflict_cuts),
        root_conflict_cut_fallback_no_good_count=(
            root_conflict_fallback_no_good_count
        ),
        root_conflict_cut_work_seconds=sum(
            attempt.wall_seconds for attempt in root_conflict_attempts
        ),
        root_conflict_certified_completion_count=sum(
            attempt.certified_infeasible_completion_count
            for attempt in root_conflict_attempts
        ),
        root_conflict_excluded_pure_selector_count=sum(
            cut.excluded_pure_selector_count for cut in root_conflict_cuts
        ),
        root_conflict_completion_max_wall_seconds=(
            root_conflict_completion_wall_limit
        ),
        root_conflict_total_max_wall_seconds=(
            root_conflict_total_wall_limit
        ),
        root_conflict_dropped_device_indices=(
            root_conflict_device_indices
        ),
        root_conflict_target_certified_completions=(
            root_conflict_target
        ),
        root_conflict_anchor_first=True,
        root_conflict_cuts=tuple(root_conflict_cuts),
        root_conflict_cut_attempts=tuple(root_conflict_attempts),
        scenario_definition_kind=resolved_scenarios.definition_kind,
        scenario_set_fingerprint=(
            resolved_scenarios.scenario_set_fingerprint
        ),
        scenario_parallel_workers_requested=scenario_executor.workers,
        scenario_parallel_workers_effective=(
            scenario_parallel_workers_effective
        ),
        scenario_parallel_backend=scenario_executor.backend,
        ac_solver_threads_per_worker=(
            scenario_executor.ac_solver_threads_per_worker
        ),
        scenario_oracle_batch_wall_seconds=(
            scenario_oracle_batch_wall_seconds
        ),
        scenario_oracle_work_seconds=scenario_oracle_work_seconds,
        scenario_oracle_concurrency_ratio=(
            scenario_oracle_work_seconds
            / scenario_oracle_batch_wall_seconds
            if scenario_oracle_batch_wall_seconds > 0.0
            else 1.0
        ),
        scenario_parallel_worker_failure_count=(
            scenario_parallel_worker_failure_count
        ),
        frontier_leaf_count=sum(oracle.frontier_leaf_count for oracle in oracles),
        dual_backed_leaf_count=sum(oracle.leaf_count for oracle in oracles),
        certified_infeasible_leaf_count=sum(
            oracle.certified_infeasible_leaf_count for oracle in oracles
        ),
        missing_dual_leaf_count=sum(
            oracle.missing_dual_leaf_count for oracle in oracles
        ),
        root_first_cglp_cut_count=sum(
            cut.source == "luo_bnu_cglp_m_root_first"
            for cut in cglp_cuts
        ),
        spatial_refinement_cglp_cut_count=sum(
            cut.source
            in {
                "luo_bnu_cglp_m_spatial_refinement",
                "luo_bnu_cglp_m_leaf_parametric_refinement",
                "luo_bnu_cglp_m_leaf_parametric_raw_fallback_refinement",
            }
            for cut in cglp_cuts
        ),
        raw_cglp_fallback_master_cut_count=sum(
            "raw_fallback" in cut.source for cut in cglp_cuts
        ),
        raw_cglp_fallback_scenario_count=sum(
            oracle.leaf_parametric_status
            == "NOT_APPLICABLE_RAW_CGLP_FALLBACK"
            for oracle in cglp_backing_oracles
        ),
        root_snapshot_oracle_count=sum(
            oracle.root_node is not None for oracle in oracles
        ),
        root_phase_work_seconds=sum(
            oracle.root_phase_wall_seconds for oracle in oracles
        ),
        branch_phase_work_seconds=sum(
            oracle.branch_phase_wall_seconds for oracle in oracles
        ),
        spatial_continuation_wall_fraction=(
            continuation_wall_fraction if method == "M" else None
        ),
        branching_certificate_wall_fraction=certificate_wall_fraction,
        continuation_budget_oracle_count=sum(
            oracle.continuation_budget_reached for oracle in oracles
        ),
        selected_perspective_master_cut_count=sum(
            cut.source == "luo_selected_perspective_dual_cut"
            for cut in cuts
        ),
        selected_perspective_oracle_cut_count=sum(
            oracle.selected_perspective_cut is not None
            for oracle in oracles
        ),
        selected_perspective_solver_recovered_cut_count=sum(
            oracle.selected_perspective_cut is not None
            and oracle.selected_perspective_cut.numerical_profile != "default"
            for oracle in oracles
        ),
        selected_perspective_solver_failure_count=sum(
            oracle.selected_perspective_cut_status
            in {"SOLVER_FAILURE", "CERTIFICATE_FAILURE"}
            for oracle in oracles
        ),
        selected_perspective_time_limit_count=sum(
            oracle.selected_perspective_cut_status
            in {"TIME_LIMIT", "WALL_TIME_LIMIT"}
            for oracle in oracles
        ),
        selected_perspective_work_seconds=sum(
            oracle.selected_perspective_cut_wall_seconds
            for oracle in oracles
        ),
        perspective_prepass_round_count=len(perspective_prepass_taps),
        perspective_prepass_master_cut_count=sum(
            cut.source == "luo_perspective_prepass_dual_cut"
            for cut in cuts
        ),
        perspective_prepass_oracle_cut_count=sum(
            oracle.selected_perspective_cut is not None
            for oracle in perspective_prepass_oracles
        ),
        perspective_prepass_oracle_call_count=len(
            perspective_prepass_oracles
        ),
        perspective_prepass_solver_failure_count=sum(
            oracle.selected_perspective_cut_status
            in {"SOLVER_FAILURE", "CERTIFICATE_FAILURE"}
            for oracle in perspective_prepass_oracles
        ),
        perspective_prepass_time_limit_count=sum(
            oracle.selected_perspective_cut_status
            in {"TIME_LIMIT", "WALL_TIME_LIMIT"}
            for oracle in perspective_prepass_oracles
        ),
        perspective_prepass_batch_wall_seconds=(
            perspective_prepass_batch_wall_seconds
        ),
        perspective_prepass_work_seconds=perspective_prepass_work_seconds,
        perspective_prepass_tap_vectors=tuple(perspective_prepass_taps),
        partition_reference_round_count=len(partition_reference_taps),
        partition_transfer_mode=(
            transfer_mode
            if partition_round_limit or transfer_mode == "baseline"
            else "not_applicable"
        ),
        partition_reference_master_cut_count=len(partition_reference_cuts),
        partition_baseline_master_cut_count=sum(
            cut.source == "luo_bnu_cglp_m_partition_reference_baseline"
            for cut in partition_reference_cuts
        ),
        partition_pareto_master_cut_count=sum(
            "partition_source_anchor" in cut.source
            or "partition_dual_feasible_" in cut.source
            for cut in partition_reference_cuts
        ),
        partition_fractional_reanchor_master_cut_count=sum(
            "reanchored_baseline" in cut.source
            and (
                "partition_core" in cut.source
                or "partition_block_face" in cut.source
            )
            for cut in partition_reference_cuts
        ),
        partition_reference_leaf_solve_count=(
            partition_reference_leaf_solves
        ),
        partition_reference_failure_count=partition_reference_failures,
        partition_reference_selection_failure_count=(
            partition_reference_selection_failures
        ),
        partition_reference_selection_fallback_count=(
            partition_reference_selection_fallbacks
        ),
        partition_reference_selection_recovery_attempted_count=(
            partition_reference_selection_recovery_attempts
        ),
        partition_reference_selection_recovered_count=(
            partition_reference_selection_recovered
        ),
        partition_reference_selection_recovery_failure_count=(
            partition_reference_selection_recovery_failures
        ),
        partition_reference_failure_reasons=(
            tuple(partition_reference_failure_reasons)
        ),
        partition_reference_selection_failure_reasons=(
            tuple(partition_reference_selection_failure_reasons)
        ),
        partition_reference_selection_fallback_reasons=(
            tuple(partition_reference_selection_fallback_reasons)
        ),
        partition_reference_wall_seconds=(
            partition_reference_wall_seconds
        ),
        partition_fractional_scenario_workers_effective=(
            partition_fractional_scenario_workers_effective
        ),
        partition_reanchor_model_build_count=(
            partition_reanchor_model_builds
        ),
        partition_reanchor_reoptimization_count=(
            partition_reanchor_reoptimizations
        ),
        partition_reanchor_solver_recovery_attempt_count=(
            partition_reanchor_solver_recovery_attempts
        ),
        partition_reanchor_solver_recovered_cut_count=(
            partition_reanchor_solver_recovered_cuts
        ),
        partition_reanchor_solver_recovery_failure_count=(
            partition_reanchor_solver_recovery_failures
        ),
        partition_reanchor_refinement_solve_count=(
            partition_reanchor_refinement_solves
        ),
        partition_reanchor_refined_cut_count=(
            partition_reanchor_refined_cuts
        ),
        partition_fractional_reanchor_interaction_order=(
            fractional_reanchor_order
        ),
        partition_fractional_reanchor_round_count=len(
            partition_fractional_preconditioned_signatures
        ),
        partition_fractional_reanchor_max_rounds=(
            fractional_reanchor_round_limit
        ),
        partition_reference_tap_vectors=tuple(partition_reference_taps),
        partition_reference_distinct_tap_count=len(
            frozenset(partition_reference_taps)
        ),
        full_oracle_and_reference_distinct_tap_count=len(
            frozenset(evaluated) | frozenset(partition_reference_taps)
        ),
        full_oracle_and_reference_tap_fraction=(
            len(frozenset(evaluated) | frozenset(partition_reference_taps))
            / math.prod(layout.block_sizes)
        ),
        leaf_parametric_master_cut_count=sum(
            "leaf_parametric" in cut.source for cut in cglp_cuts
        ),
        leaf_parametric_oracle_count=sum(
            oracle.leaf_parametric_bundle is not None for oracle in oracles
        ),
        leaf_parametric_frontier_leaf_count=sum(
            oracle.leaf_parametric_bundle.frontier_leaf_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_parametric_attempted_leaf_count=sum(
            oracle.leaf_parametric_bundle.attempted_leaf_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_parametric_artificial_leaf_count=sum(
            oracle.leaf_parametric_bundle.artificial_leaf_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_parametric_softened_dual_row_count=sum(
            oracle.leaf_parametric_bundle.softened_dual_row_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_parametric_solver_failure_count=sum(
            oracle.leaf_parametric_bundle.solver_failure_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_parametric_certificate_failure_count=sum(
            oracle.leaf_parametric_bundle.certificate_failure_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_parametric_time_limit_count=sum(
            oracle.leaf_parametric_status == "TIME_LIMIT"
            for oracle in oracles
        ),
        leaf_parametric_work_seconds=sum(
            oracle.leaf_parametric_wall_seconds for oracle in oracles
        ),
        leaf_parametric_max_dual_objective_gap=max(
            (
                oracle.leaf_parametric_bundle.max_dual_objective_gap
                for oracle in oracles
                if oracle.leaf_parametric_bundle is not None
            ),
            default=inf,
        ),
        leaf_parametric_max_dual_relative_gap=max(
            (
                oracle.leaf_parametric_bundle.max_dual_relative_gap
                for oracle in oracles
                if oracle.leaf_parametric_bundle is not None
            ),
            default=inf,
        ),
        leaf_parametric_refinement_solve_count=sum(
            oracle.leaf_parametric_bundle.refinement_solve_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_parametric_refined_leaf_count=sum(
            oracle.leaf_parametric_bundle.refined_leaf_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_parametric_refinement_solver_failure_count=sum(
            oracle.leaf_parametric_bundle.refinement_solver_failure_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_parametric_solver_recovery_solve_count=sum(
            oracle.leaf_parametric_bundle.solver_recovery_solve_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_parametric_solver_recovery_failed_attempt_count=sum(
            oracle.leaf_parametric_bundle.solver_recovery_failed_attempt_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_parametric_solver_recovered_leaf_count=sum(
            oracle.leaf_parametric_bundle.solver_recovered_leaf_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_local_parametric_obbt_candidate_count=sum(
            oracle.leaf_parametric_bundle.local_parametric_obbt_candidate_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_local_parametric_obbt_attempted_problem_count=sum(
            oracle.leaf_parametric_bundle.local_parametric_obbt_attempted_problem_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_local_parametric_obbt_cut_count=sum(
            oracle.leaf_parametric_bundle.local_parametric_obbt_cut_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_local_parametric_obbt_solver_failure_count=sum(
            oracle.leaf_parametric_bundle.local_parametric_obbt_solver_failure_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_local_parametric_obbt_rejected_cut_count=sum(
            oracle.leaf_parametric_bundle.local_parametric_obbt_rejected_cut_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_local_parametric_obbt_time_limit_count=sum(
            oracle.leaf_parametric_bundle.local_parametric_obbt_time_limit_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_local_parametric_obbt_work_seconds=sum(
            oracle.leaf_parametric_bundle.local_parametric_obbt_wall_seconds
            if oracle.leaf_parametric_bundle is not None else 0.0
            for oracle in oracles
        ),
        leaf_feasibility_cut_attempted_count=sum(
            oracle.leaf_parametric_bundle.feasibility_cut_attempted_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_feasibility_cut_required_count=sum(
            oracle.leaf_parametric_bundle.feasibility_cut_required_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_feasibility_cut_count=sum(
            oracle.leaf_parametric_bundle.feasibility_cut_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_feasibility_cut_solver_failure_count=sum(
            oracle.leaf_parametric_bundle.feasibility_cut_solver_failure_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_feasibility_cut_certificate_failure_count=sum(
            oracle.leaf_parametric_bundle.feasibility_cut_certificate_failure_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_feasibility_cut_time_limit_count=sum(
            oracle.leaf_parametric_bundle.feasibility_cut_time_limit_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_feasibility_cut_refinement_solve_count=sum(
            oracle.leaf_parametric_bundle.feasibility_cut_refinement_solve_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_feasibility_cut_refinement_solver_failure_count=sum(
            oracle.leaf_parametric_bundle.feasibility_cut_refinement_solver_failure_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_feasibility_cut_max_dual_objective_gap=max(
            (
                oracle.leaf_parametric_bundle.max_feasibility_dual_objective_gap
                for oracle in oracles
                if oracle.leaf_parametric_bundle is not None
            ),
            default=0.0,
        ),
        leaf_feasibility_cut_max_dual_relative_gap=max(
            (
                oracle.leaf_parametric_bundle.max_feasibility_dual_relative_gap
                for oracle in oracles
                if oracle.leaf_parametric_bundle is not None
            ),
            default=0.0,
        ),
        leaf_feasibility_cut_min_anchor_margin=min(
            (
                oracle.leaf_parametric_bundle.min_feasibility_anchor_margin
                for oracle in oracles
                if oracle.leaf_parametric_bundle is not None
                and oracle.leaf_parametric_bundle.feasibility_cut_count > 0
            ),
            default=float("inf"),
        ),
        leaf_hard_recourse_strengthening_attempted_count=sum(
            oracle.leaf_parametric_bundle.hard_recourse_strengthening_attempted_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_hard_recourse_strengthening_cut_count=sum(
            oracle.leaf_parametric_bundle.hard_recourse_strengthening_cut_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_hard_recourse_strengthening_solver_failure_count=sum(
            oracle.leaf_parametric_bundle.hard_recourse_strengthening_solver_failure_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_hard_recourse_strengthening_certificate_failure_count=sum(
            oracle.leaf_parametric_bundle.hard_recourse_strengthening_certificate_failure_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_hard_recourse_strengthening_time_limit_count=sum(
            oracle.leaf_parametric_bundle.hard_recourse_strengthening_time_limit_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_hard_recourse_strengthening_refinement_solve_count=sum(
            oracle.leaf_parametric_bundle.hard_recourse_strengthening_refinement_solve_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        leaf_hard_recourse_strengthening_refinement_solver_failure_count=sum(
            oracle.leaf_parametric_bundle.hard_recourse_strengthening_refinement_solver_failure_count
            if oracle.leaf_parametric_bundle is not None else 0
            for oracle in oracles
        ),
        initial_ac_incumbent_used=(
            validated_initial_ac_incumbent is not None
        ),
        initial_ac_incumbent_upper_bound=(
            validated_initial_ac_incumbent.objective
            if validated_initial_ac_incumbent is not None else None
        ),
    )
def _normalise_parallel_worker_count(value, *, label="scenario parallel workers"):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{label} must be a positive integer")
    return value


def _normalise_gap_tolerance(value, *, label):
    if isinstance(value, bool):
        raise ValueError(f"{label} must be finite and nonnegative")
    try:
        tolerance = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            f"{label} must be finite and nonnegative"
        ) from exc
    if not math.isfinite(tolerance) or tolerance < 0.0:
        raise ValueError(f"{label} must be finite and nonnegative")
    return tolerance


def _normalise_obbt_solver_name(value):
    if value == "GUROBI_REUSE":
        return "GUROBI_NATIVE"
    if value not in {"CLARABEL", "GUROBI_NATIVE"}:
        raise ValueError(
            "OBBT solver must be CLARABEL or GUROBI_NATIVE"
        )
    return value


def _normalise_parallel_backend(value, workers):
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


def _normalise_worker_recycle_limit(value):
    if value is None:
        return None
    return _normalise_parallel_worker_count(
        value,
        label="scenario worker max tasks per child",
    )


def _execute_scenario_oracle_task(task):
    max_wall_seconds = task.max_wall_seconds
    if task.wall_deadline is not None:
        max_wall_seconds = max(
            0.0,
            task.wall_deadline - time.perf_counter(),
        )
        if max_wall_seconds <= 0.0:
            return _incomplete_scenario_oracle(
                task.context,
                task.tap_vector,
                task.method,
                status="WALL_TIME_LIMIT",
            )
    if task.perspective_only:
        return _solve_perspective_only_oracle(
            task.context,
            task.tap_vector,
            task.method,
            max_wall_seconds=max_wall_seconds,
        )
    if task.branching_certificate:
        return _solve_branching_certificate_oracle(
            task.context,
            task.tap_vector,
            task.method,
            task.max_spatial_nodes,
            task.oracle_ac_time_limit_seconds,
            max_wall_seconds=max_wall_seconds,
            ac_solver_threads=task.ac_solver_threads,
            obbt_solver_name=task.obbt_solver_name,
            obbt_solver_threads=task.obbt_solver_threads,
            relative_gap_tolerance=(
                task.main_oracle_relative_gap_tolerance
            ),
            use_leaf_parametric_cuts=task.use_leaf_parametric_cuts,
            leaf_parametric_wall_fraction=(
                task.leaf_parametric_wall_fraction
            ),
            leaf_artificial_penalty=task.leaf_artificial_penalty,
            leaf_local_parametric_obbt_max_targets=(
                task.leaf_local_parametric_obbt_max_targets
            ),
            leaf_local_parametric_obbt_wall_fraction=(
                task.leaf_local_parametric_obbt_wall_fraction
            ),
            ac_objective_ceiling=(
                task.branching_certificate_ac_objective_ceiling
            ),
            ac_warm_start=(
                task.branching_certificate_ac_warm_start
            ),
        )
    return _solve_oracle(
        task.context,
        task.tap_vector,
        task.method,
        task.max_spatial_nodes,
        task.oracle_ac_time_limit_seconds,
        max_wall_seconds=max_wall_seconds,
        ac_solver_threads=task.ac_solver_threads,
        obbt_solver_name=task.obbt_solver_name,
        obbt_solver_threads=task.obbt_solver_threads,
        relative_gap_tolerance=(
            task.main_oracle_relative_gap_tolerance
        ),
        continuation_wall_fraction=task.continuation_wall_fraction,
        use_leaf_parametric_cuts=task.use_leaf_parametric_cuts,
        leaf_parametric_wall_fraction=task.leaf_parametric_wall_fraction,
        leaf_artificial_penalty=task.leaf_artificial_penalty,
        leaf_local_parametric_obbt_max_targets=(
            task.leaf_local_parametric_obbt_max_targets
        ),
        leaf_local_parametric_obbt_wall_fraction=(
            task.leaf_local_parametric_obbt_wall_fraction
        ),
    )


def _execute_scenario_ac_recovery_task(task):
    start = time.perf_counter()
    remaining = (
        task.wall_deadline - start
        if task.wall_deadline is not None else None
    )
    if remaining is not None and remaining <= 0.0:
        ac_result = build_unsolved_matpower_acopf_result(
            task.context.study,
            task.tap_vector,
        )
    else:
        ac_result = solve_fixed_tap_acopf(
            task.context.study,
            task.tap_vector,
            time_limit_seconds=min(
                task.oracle_ac_time_limit_seconds,
                remaining
                if remaining is not None
                else task.oracle_ac_time_limit_seconds,
            ),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                solution_limit=None if task.improve_upper_bound else 1,
                threads=task.ac_solver_threads,
            ),
            warm_start=task.warm_start,
        )
    return _ScenarioACRecoveryResult(
        scenario_name=task.context.name,
        ac_result=ac_result,
        wall_seconds=time.perf_counter() - start,
    )


def _execute_scenario_fractional_reanchor_task(task):
    remaining = (
        max(0.0, task.wall_deadline - time.perf_counter())
        if task.wall_deadline is not None else None
    )
    bundle = task.oracle.leaf_parametric_bundle
    if bundle is None:
        raise ValueError("fractional re-anchor task requires a leaf bundle")
    return solve_matpower_leaf_partition_reference_pool(
        task.context.study,
        bundle,
        task.references,
        scenario=task.context.name,
        parametric_obbt_cuts=(
            task.context.pobbt.cuts if task.context.pobbt is not None else ()
        ),
        artificial_penalty=task.artificial_penalty,
        select_optimal_face=False,
        max_wall_seconds=remaining,
    )


def _incomplete_scenario_oracle(
    context,
    tap_vector,
    method,
    *,
    status,
    worker_error=None,
):
    return MatpowerLuoOracle(
        scenario_name=context.name,
        load_multiplier=context.load_multiplier,
        tap_vector=tuple(tap_vector),
        method=method,
        lower_bound=-inf,
        upper_bound=inf,
        spatial_status=status,
        spatial_nodes=0,
        spatial_branch_count=0,
        leaf_count=0,
        coverage_status="PARTIAL",
        raw_dual_row_count=0,
        missing_dual_row_count=0,
        max_dual_objective_gap=inf,
        obbt_problem_count=0,
        cycle_cut_count=0,
        edge_minor_cut_count=0,
        angle_envelope_count=0,
        parametric_obbt_cut_count=0,
        ac_balance_residual=inf,
        ac_limit_violation=inf,
        leaf_nodes=(),
        ac_status=status,
        wall_seconds=0.0,
        worker_error=worker_error,
    )


def _normalise_oracle_ac_limit(value):
    if value is None:
        raise ValueError("oracle AC time limit must be finite and positive")
    try:
        return _normalise_wall_limit(value)
    except ValueError as exc:
        raise ValueError("oracle AC time limit must be finite and positive") from exc


def _normalise_root_feasibility_cut_wall_limit(value):
    if value is None:
        raise ValueError(
            "root feasibility cut wall limit must be finite and positive"
        )
    try:
        return _normalise_wall_limit(value)
    except ValueError as exc:
        raise ValueError(
            "root feasibility cut wall limit must be finite and positive"
        ) from exc


def _normalise_root_conflict_device_indices(study, values):
    try:
        indices = tuple(values)
    except TypeError as exc:
        raise ValueError(
            "root conflict dropped device indices must be a sequence"
        ) from exc
    if not indices:
        raise ValueError("root conflict dropped device indices must be nonempty")
    if any(isinstance(index, bool) or not isinstance(index, int) for index in indices):
        raise ValueError("root conflict dropped device indices must be integers")
    if len(frozenset(indices)) != len(indices):
        raise ValueError("root conflict dropped device indices must be unique")
    for index in indices:
        study.selector_layout.block_slice(index)
    return indices


def _normalise_root_conflict_minimum(study, value, device_indices):
    if isinstance(value, bool) or not isinstance(value, int) or value < 2:
        raise ValueError(
            "root conflict minimum certified completions must be an integer at least two"
        )
    if value > min(
        study.selector_layout.block_sizes[index] for index in device_indices
    ):
        raise ValueError(
            "root conflict minimum exceeds a selected selector block size"
        )
    return value


def _normalise_root_conflict_target(
    study,
    value,
    minimum,
    device_indices,
):
    maximum = min(
        study.selector_layout.block_sizes[index] for index in device_indices
    )
    if value is None:
        return max(minimum, min(ROOT_CONFLICT_TARGET_CERTIFIED_COMPLETIONS, maximum))
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(
            "root conflict target certified completions must be an integer "
            "at least the configured minimum"
        )
    if value > maximum:
        raise ValueError(
            "root conflict target exceeds a selected selector block size"
        )
    return value


def _normalise_pobbt_wall_fraction(value):
    if isinstance(value, bool):
        raise ValueError("pOBBT wall fraction must be finite and between zero and one")
    try:
        fraction = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "pOBBT wall fraction must be finite and between zero and one"
        ) from exc
    if not math.isfinite(fraction) or not 0.0 < fraction < 1.0:
        raise ValueError("pOBBT wall fraction must be finite and between zero and one")
    return fraction


def _normalise_perspective_anchor_interaction_order(layout, value):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(
            "perspective anchor interaction order must be a positive integer"
        )
    nontrivial_block_count = sum(size > 1 for size in layout.block_sizes)
    if value > max(1, nontrivial_block_count):
        raise ValueError(
            "perspective anchor interaction order exceeds nontrivial selector blocks"
        )
    return value


def _normalise_fractional_reanchor_interaction_order(
    layout,
    value,
    *,
    default_order,
):
    nontrivial_block_count = sum(size > 1 for size in layout.block_sizes)
    maximum = max(1, nontrivial_block_count - 1)
    resolved = min(int(default_order), maximum) if value is None else value
    if (
        isinstance(resolved, bool)
        or not isinstance(resolved, int)
        or resolved <= 0
    ):
        raise ValueError(
            "fractional reanchor interaction order must be a positive integer"
        )
    if resolved > maximum:
        raise ValueError(
            "fractional reanchor interaction order must leave a fractional selector block"
        )
    return resolved


def _normalise_fractional_reanchor_rounds(value):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(
            "fractional reanchor max rounds must be a positive integer"
        )
    return value


def _normalise_continuation_wall_fraction(value):
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError(
            "spatial continuation wall fraction must be finite in (0, 1]"
        )
    try:
        fraction = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "spatial continuation wall fraction must be finite in (0, 1]"
        ) from exc
    if not math.isfinite(fraction) or not 0.0 < fraction <= 1.0:
        raise ValueError(
            "spatial continuation wall fraction must be finite in (0, 1]"
        )
    return fraction


def _normalise_branching_certificate_wall_fraction(value):
    if isinstance(value, bool):
        raise ValueError(
            "branching certificate wall fraction must be finite in [0, 1)"
        )
    try:
        fraction = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "branching certificate wall fraction must be finite in [0, 1)"
        ) from exc
    if not math.isfinite(fraction) or not 0.0 <= fraction < 1.0:
        raise ValueError(
            "branching certificate wall fraction must be finite in [0, 1)"
        )
    return fraction


def _normalise_perspective_prepass_rounds(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(
            "perspective prepass max rounds must be a nonnegative integer"
        )
    return value


def _normalise_partition_reference_rounds(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(
            "partition reference max rounds must be a nonnegative integer"
        )
    return value


def _normalise_partition_transfer_mode(value):
    if value not in PARTITION_TRANSFER_MODES:
        raise ValueError(
            "partition transfer mode must be baseline, pareto, fractional, "
            "or full"
        )
    return value


def _normalise_perspective_prepass_wall_fraction(value):
    if isinstance(value, bool):
        raise ValueError(
            "perspective prepass wall fraction must be finite in (0, 1)"
        )
    try:
        fraction = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "perspective prepass wall fraction must be finite in (0, 1)"
        ) from exc
    if not math.isfinite(fraction) or not 0.0 < fraction < 1.0:
        raise ValueError(
            "perspective prepass wall fraction must be finite in (0, 1)"
        )
    return fraction


def _normalise_leaf_parametric_wall_fraction(value):
    if isinstance(value, bool):
        raise ValueError(
            "leaf-parametric wall fraction must be finite in (0, 1)"
        )
    try:
        fraction = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "leaf-parametric wall fraction must be finite in (0, 1)"
        ) from exc
    if not math.isfinite(fraction) or not 0.0 < fraction < 1.0:
        raise ValueError(
            "leaf-parametric wall fraction must be finite in (0, 1)"
        )
    return fraction


def _normalise_leaf_local_parametric_obbt_target_limit(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(
            "leaf-local parametric OBBT target limit must be a nonnegative integer"
        )
    return value


def _normalise_leaf_local_parametric_obbt_wall_fraction(value):
    if isinstance(value, bool):
        raise ValueError(
            "leaf-local parametric OBBT wall fraction must be finite in [0, 1)"
        )
    try:
        fraction = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "leaf-local parametric OBBT wall fraction must be finite in [0, 1)"
        ) from exc
    if not math.isfinite(fraction) or not 0.0 <= fraction < 1.0:
        raise ValueError(
            "leaf-local parametric OBBT wall fraction must be finite in [0, 1)"
        )
    return fraction


def _normalise_leaf_artificial_penalty(value):
    if isinstance(value, bool):
        raise ValueError(
            "leaf artificial penalty must be finite and positive"
        )
    try:
        penalty = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "leaf artificial penalty must be finite and positive"
        ) from exc
    if not math.isfinite(penalty) or penalty <= 0.0:
        raise ValueError(
            "leaf artificial penalty must be finite and positive"
        )
    return penalty


def _build_scenario_contexts(
    study,
    method,
    multipliers,
    core_weight,
    variable_names,
    *,
    deadline,
    perspective_obbt_wall_fraction,
    perspective_anchor_interaction_order=1,
    scenario_indices=None,
    scenario_studies=None,
    scenario_names=None,
    scenario_executor=None,
):
    indices = (
        tuple(range(len(multipliers)))
        if scenario_indices is None else tuple(scenario_indices)
    )
    if len(indices) != len(multipliers) or len(frozenset(indices)) != len(indices):
        raise ValueError("scenario indices must be unique and match multipliers")
    studies = None if scenario_studies is None else tuple(scenario_studies)
    names = None if scenario_names is None else tuple(scenario_names)
    if studies is not None and len(studies) != len(multipliers):
        raise ValueError("scenario studies must match multipliers")
    if names is not None and (
        len(names) != len(multipliers)
        or any(not isinstance(name, str) or not name for name in names)
        or len(frozenset(names)) != len(names)
    ):
        raise ValueError("scenario names must be nonempty, unique, and matched")
    preparation_tasks = tuple(
        _ScenarioPreparationTask(
            index=index,
            name=(
                f"load_{index}_{multiplier:.6g}"
                if names is None else names[position]
            ),
            multiplier=multiplier,
            study=study,
            scenario_study=(
                None if studies is None else studies[position]
            ),
            method=method,
            core_weight=core_weight,
            anchor_interaction_order=perspective_anchor_interaction_order,
        )
        for position, (index, multiplier) in enumerate(
            zip(indices, multipliers)
        )
    )
    prepared = _execute_context_tasks_in_order(
        preparation_tasks,
        _prepare_scenario,
        scenario_executor,
    )
    pobbt_deadline = None
    if method in {"B5", "M"} and deadline is not None:
        current_time = time.perf_counter()
        pobbt_deadline = current_time + max(0.0, deadline - current_time) * (
            perspective_obbt_wall_fraction
        )
    pobbt_pools = (
        _build_scenario_pobbt_pools(
            prepared,
            core_weight=core_weight,
            anchor_interaction_order=perspective_anchor_interaction_order,
            variable_names=variable_names,
            deadline=pobbt_deadline,
            scenario_executor=scenario_executor,
        )
        if method in {"B5", "M"}
        else tuple(None for _ in prepared)
    )
    return tuple(
        _ScenarioContext(
            name=item.name,
            load_multiplier=item.multiplier,
            study=item.study,
            floor=(
                item.perspective.floor_value
                if item.perspective is not None
                else _network_independent_cost_floor(item.study)
            ),
            perspective=item.perspective,
            pobbt=pobbt,
        )
        for item, pobbt in zip(prepared, pobbt_pools)
    )


def _prepare_scenario(task: _ScenarioPreparationTask) -> _PreparedScenario:
    scenario_study = (
        _scale_loads(task.study, task.multiplier)
        if task.scenario_study is None else task.scenario_study
    )
    root_bounds = build_matpower_root_bounds(scenario_study)
    perspective = (
        build_matpower_perspective_root_floor(
            scenario_study,
            bounds=root_bounds,
            core_weight=task.core_weight,
            anchor_interaction_order=task.anchor_interaction_order,
        )
        if task.method in {"B5", "M"} else None
    )
    return _PreparedScenario(
        index=task.index,
        name=task.name,
        multiplier=task.multiplier,
        study=scenario_study,
        root_bounds=root_bounds,
        perspective=perspective,
    )


def _build_scenario_pobbt_pools(
    prepared,
    *,
    core_weight,
    anchor_interaction_order,
    variable_names,
    deadline,
    scenario_executor,
):
    ordered = tuple(prepared)
    if not ordered:
        return ()
    workers = (
        1
        if scenario_executor is None
        else min(scenario_executor.workers, len(ordered))
    )
    stage_core_budget = (
        1
        if scenario_executor is None
        else (
            scenario_executor.workers
            * scenario_executor.ac_solver_threads_per_worker
        )
    )
    pools = []
    for wave_start in range(0, len(ordered), workers):
        wave = ordered[wave_start:wave_start + workers]
        task_wall_seconds = None
        wave_deadline = None
        if deadline is not None:
            now = time.perf_counter()
            remaining_waves = math.ceil(
                (len(ordered) - wave_start) / workers
            )
            task_wall_seconds = max(
                1e-9,
                (deadline - now) / remaining_waves,
            )
            if workers > 1:
                wave_deadline = now + task_wall_seconds
        tasks = tuple(
            _ScenarioPobbtTask(
                prepared=item,
                core_weight=core_weight,
                anchor_interaction_order=anchor_interaction_order,
                variable_names=(
                    None if variable_names is None else tuple(variable_names)
                ),
                max_wall_seconds=(
                    task_wall_seconds if workers == 1 else None
                ),
                wall_deadline=wave_deadline,
                parallel_workers=max(1, stage_core_budget // len(wave)),
            )
            for item in wave
        )
        pools.extend(
            _execute_context_tasks_in_order(
                tasks,
                _prepare_scenario_pobbt,
                scenario_executor,
            )
        )
    return tuple(pools)


def _prepare_scenario_pobbt(task: _ScenarioPobbtTask):
    max_wall_seconds = (
        max(1e-9, task.wall_deadline - time.perf_counter())
        if task.wall_deadline is not None else None
    )
    if task.max_wall_seconds is not None:
        max_wall_seconds = task.max_wall_seconds
    return build_matpower_perspective_obbt_pool(
        task.prepared.study,
        bounds=task.prepared.root_bounds,
        core_weight=task.core_weight,
        anchor_interaction_order=task.anchor_interaction_order,
        variable_names=task.variable_names,
        max_wall_seconds=max_wall_seconds,
        parallel_workers=task.parallel_workers,
    )


def _execute_context_tasks_in_order(tasks, function, scenario_executor):
    ordered = tuple(tasks)
    if not ordered:
        return ()
    workers = (
        1
        if scenario_executor is None
        else min(scenario_executor.workers, len(ordered))
    )
    if workers == 1:
        return tuple(function(task) for task in ordered)
    pool = scenario_executor._process_pool(workers)
    try:
        futures = tuple(pool.submit(function, task) for task in ordered)
        return tuple(future.result() for future in futures)
    except BaseException:
        scenario_executor.close()
        raise


def _initial_master_cuts(study, contexts, nominal, radius):
    if not contexts or contexts[0].perspective is None:
        return min(context.floor for context in contexts), ()
    layout = study.selector_layout
    perspectives = tuple(context.perspective for context in contexts)
    assert all(perspective is not None for perspective in perspectives)
    cut_counts = {len(perspective.cuts) for perspective in perspectives}
    assert len(cut_counts) == 1
    cut_count = next(iter(cut_counts))
    cuts: list[MatpowerMasterCut] = []
    for cut_index in range(cut_count):
        perspective_rows = tuple(
            perspective.cuts[cut_index]
            for perspective in perspectives
        )
        anchor = perspective_rows[0].anchor
        assert len(anchor) == layout.width
        assert all(row.anchor == anchor for row in perspective_rows)
        scenario_cuts = tuple(
            ScenarioCut(
                scenario=context.name,
                coefficients=row.coefficients,
                constant=row.constant,
                leaf_count=1,
                cglp_objective=row.primal_objective,
                node_ids=(f"perspective_anchor_{cut_index}",),
            )
            for context, row in zip(contexts, perspective_rows)
        )
        values = tuple(cut.value(anchor) for cut in scenario_cuts)
        probabilities = solve_worst_case_distribution(
            values,
            nominal=nominal,
            total_variation_radius=radius,
        )
        aggregate = aggregate_scenario_cuts(
            probabilities=probabilities,
            scenario_cuts=scenario_cuts,
        )
        cuts.append(
            MatpowerMasterCut(
                coefficients=aggregate.coefficients,
                constant=aggregate.constant,
                source="perspective_root_dual_cut",
                selected_tap_vector=None,
                scenario_names=aggregate.scenario_names,
                probabilities=aggregate.probabilities,
                cglp_certificate_count=0,
                max_cglp_certificate_residual=0.0,
                raw_dual_row_count=0,
                missing_dual_row_count=0,
            )
        )
    assert all(len(cut.coefficients) == layout.width for cut in cuts)
    return min(context.floor for context in contexts), tuple(cuts)


def _build_aggregated_luo_cut(
    *,
    oracles,
    contexts,
    layout,
    selected_tap,
    nominal,
    total_variation_radius,
    source,
):
    supported = tuple(
        _build_supported_scenario_cglp_cut(
            oracle,
            layout,
            selected_tap,
            context.floor,
        )
        for context, oracle in zip(contexts, oracles)
    )
    if not supported or any(item is None for item in supported):
        return None
    resolved = tuple(item for item in supported if item is not None)
    scenario_cglp = tuple(item[0] for item in resolved)
    backing_oracles = tuple(item[1] for item in resolved)
    raw_fallback_used = any(item[2] for item in resolved)
    resolved_source = (
        _raw_cglp_fallback_source(source)
        if raw_fallback_used else source
    )
    y_current = layout.encode(selected_tap)
    lower_values = tuple(
        cglp.scenario_cut.value(y_current) for cglp in scenario_cglp
    )
    lower_probabilities = solve_worst_case_distribution(
        lower_values,
        nominal=nominal,
        total_variation_radius=total_variation_radius,
    )
    aggregated = aggregate_scenario_cuts(
        probabilities=lower_probabilities,
        scenario_cuts=tuple(item.scenario_cut for item in scenario_cglp),
    )
    return _AggregatedLuoCutBundle(
        cut=MatpowerMasterCut(
            coefficients=aggregated.coefficients,
            constant=aggregated.constant,
            source=resolved_source,
            selected_tap_vector=selected_tap,
            scenario_names=aggregated.scenario_names,
            probabilities=aggregated.probabilities,
            cglp_certificate_count=sum(
                len(item.certificates) for item in scenario_cglp
            ),
            max_cglp_certificate_residual=max(
                (item.max_certificate_residual for item in scenario_cglp),
                default=inf,
            ),
            raw_dual_row_count=sum(
                _oracle_cglp_raw_dual_row_count(oracle)
                for oracle in backing_oracles
            ),
            missing_dual_row_count=sum(
                oracle.missing_dual_row_count for oracle in backing_oracles
            ),
        ),
        probabilities=lower_probabilities,
        backing_oracles=backing_oracles,
    )


def _build_supported_scenario_cglp_cut(
    oracle,
    layout,
    tap_vector,
    floor,
):
    if not _oracle_supports_cglp(oracle):
        return None
    y_current = layout.encode(tap_vector)
    leaf_status = getattr(oracle, "leaf_parametric_status", None)
    incomplete_optional_bundle = (
        not _oracle_has_complete_leaf_parametric_bundle(oracle)
        and (
            getattr(oracle, "leaf_parametric_bundle", None) is not None
            or leaf_status
            not in {
                None,
                "NOT_ATTEMPTED",
                "NOT_APPLICABLE_ROOT_VIEW",
                "NOT_APPLICABLE_RAW_CGLP_FALLBACK",
                "INFEASIBLE",
            }
        )
    )
    if incomplete_optional_bundle:
        raw_oracle = _raw_cglp_oracle_view(oracle)
        if raw_oracle is None:
            return None
        raw_cglp = _build_scenario_cglp_cut(
            raw_oracle,
            layout,
            tap_vector,
            floor,
        )
        if not _scenario_cglp_supports_master(
            raw_cglp,
            raw_oracle,
            y_current,
        ):
            return None
        return raw_cglp, raw_oracle, True
    cglp = _build_scenario_cglp_cut(oracle, layout, tap_vector, floor)
    if _scenario_cglp_supports_master(cglp, oracle, y_current):
        return cglp, oracle, False
    if not _oracle_has_complete_leaf_parametric_bundle(oracle):
        return None
    raw_oracle = _raw_cglp_oracle_view(oracle)
    if raw_oracle is None:
        return None
    raw_cglp = _build_scenario_cglp_cut(
        raw_oracle,
        layout,
        tap_vector,
        floor,
    )
    if not _scenario_cglp_supports_master(raw_cglp, raw_oracle, y_current):
        return None
    return raw_cglp, raw_oracle, True


def _raw_cglp_oracle_view(oracle):
    candidate = replace(
        oracle,
        leaf_parametric_bundle=None,
        leaf_parametric_status="NOT_APPLICABLE_RAW_CGLP_FALLBACK",
        leaf_parametric_wall_seconds=0.0,
    )
    return candidate if _oracle_supports_cglp(candidate) else None


def _raw_cglp_fallback_source(source: str) -> str:
    if source == "luo_bnu_cglp_m_leaf_parametric_refinement":
        return "luo_bnu_cglp_m_leaf_parametric_raw_fallback_refinement"
    if source.endswith("leaf_parametric_branching_certificate"):
        return source.replace(
            "leaf_parametric_branching_certificate",
            "leaf_parametric_raw_fallback_branching_certificate",
        )
    return f"{source}_raw_fallback"


def _oracle_cglp_raw_dual_row_count(oracle) -> int:
    if _oracle_has_complete_leaf_parametric_bundle(oracle):
        return oracle.leaf_parametric_bundle.softened_dual_row_count
    return oracle.raw_dual_row_count


def _build_partition_fractional_preconditioner(
    *,
    contexts,
    oracles,
    nominal,
    total_variation_radius,
    artificial_penalty,
    deadline,
    max_interaction_order=1,
    scenario_executor=None,
):
    """Build bounded-order fractional cuts before another pure reference."""
    start = time.perf_counter()
    if not contexts or len(contexts) != len(oracles):
        return _PartitionReferenceRound(
            status="PARTIAL",
            cuts=(),
            leaf_solve_count=0,
            selection_failure_count=0,
            wall_seconds=time.perf_counter() - start,
            failure_reasons=("scenario_oracle_width_mismatch",),
        )
    layout = contexts[0].study.selector_layout
    references = (
        (
            (
                "product_simplex_core",
                _product_simplex_core(layout.block_sizes),
            ),
        )
        + _product_simplex_block_face_references(
            layout.block_sizes,
            max_interaction_order=max_interaction_order,
        )
    )
    if any(
        context.study.selector_layout.block_sizes != layout.block_sizes
        or oracle.scenario_name != context.name
        or not _oracle_has_complete_leaf_parametric_bundle(oracle)
        for context, oracle in zip(contexts, oracles)
    ):
        return _PartitionReferenceRound(
            status="PARTIAL",
            cuts=(),
            leaf_solve_count=0,
            selection_failure_count=0,
            wall_seconds=time.perf_counter() - start,
            failure_reasons=("incomplete_fractional_source_bundle",),
        )

    pools = []
    scenario_workers_effective = 1
    leaf_solve_count = 0
    reanchor_model_build_count = 0
    reanchor_reoptimization_count = 0
    reanchor_solver_recovery_attempt_count = 0
    reanchor_solver_recovered_cut_count = 0
    reanchor_solver_recovery_failure_count = 0
    reanchor_refinement_solve_count = 0
    reanchor_refined_cut_count = 0
    remaining = (
        deadline - time.perf_counter() if deadline is not None else None
    )
    if remaining is not None and remaining <= 0.0:
        return _PartitionReferenceRound(
            status="TIME_LIMIT",
            cuts=(),
            leaf_solve_count=0,
            selection_failure_count=0,
            wall_seconds=time.perf_counter() - start,
            failure_reasons=("fractional_reanchor_time_limit",),
        )
    use_parallel = (
        scenario_executor is not None
        and min(scenario_executor.workers, len(contexts)) > 1
    )
    try:
        if use_parallel:
            batch = scenario_executor.solve_fractional_reanchor_batch(
                contexts,
                oracles,
                references,
                artificial_penalty=artificial_penalty,
                max_wall_seconds=remaining,
            )
            pools = list(batch.pools)
            scenario_workers_effective = batch.effective_workers
        else:
            for index, (context, oracle) in enumerate(zip(contexts, oracles)):
                scenario_remaining = (
                    deadline - time.perf_counter()
                    if deadline is not None else None
                )
                if scenario_remaining is not None and scenario_remaining <= 0.0:
                    break
                scenario_wall = (
                    scenario_remaining / (len(contexts) - index)
                    if scenario_remaining is not None else None
                )
                pools.append(
                    solve_matpower_leaf_partition_reference_pool(
                        context.study,
                        oracle.leaf_parametric_bundle,
                        references,
                        scenario=context.name,
                        parametric_obbt_cuts=(
                            context.pobbt.cuts
                            if context.pobbt is not None else ()
                        ),
                        artificial_penalty=artificial_penalty,
                        select_optimal_face=False,
                        max_wall_seconds=scenario_wall,
                    )
                )
    except ValueError as exc:
        return _PartitionReferenceRound(
            status="PARTIAL",
            cuts=(),
            leaf_solve_count=0,
            selection_failure_count=0,
            wall_seconds=time.perf_counter() - start,
            failure_reasons=(f"fractional_reanchor_value_error:{exc}",),
            scenario_workers_effective=scenario_workers_effective,
        )
    if len(pools) != len(contexts):
        return _PartitionReferenceRound(
            status="TIME_LIMIT",
            cuts=(),
            leaf_solve_count=0,
            selection_failure_count=0,
            wall_seconds=time.perf_counter() - start,
            failure_reasons=("fractional_reanchor_time_limit",),
            scenario_workers_effective=scenario_workers_effective,
        )

    for context, pool in zip(contexts, pools):
        leaf_solve_count += pool.attempted_leaf_solve_count
        reanchor_model_build_count += getattr(pool, "model_build_count", 0)
        reanchor_reoptimization_count += getattr(
            pool,
            "reoptimization_count",
            0,
        )
        reanchor_solver_recovery_attempt_count += getattr(
            pool,
            "solver_recovery_attempt_count",
            0,
        )
        reanchor_solver_recovered_cut_count += getattr(
            pool,
            "solver_recovered_cut_count",
            0,
        )
        reanchor_solver_recovery_failure_count += getattr(
            pool,
            "solver_recovery_failure_count",
            0,
        )
        reanchor_refinement_solve_count += getattr(
            pool,
            "refinement_solve_count",
            0,
        )
        reanchor_refined_cut_count += getattr(
            pool,
            "refined_cut_count",
            0,
        )
        if (
            pool.status != "PASS"
            or len(pool.rows) != len(references)
            or any(row.status != "PASS" or row.cglp is None for row in pool.rows)
        ):
            pool_failure = next(
                (
                    row.failure_reason or "CGLP_FAILURE"
                    for row in pool.rows
                    if row.status != "PASS" or row.cglp is None
                ),
                "missing_reference_row",
            )
            return _PartitionReferenceRound(
                status=pool.status,
                cuts=(),
                leaf_solve_count=leaf_solve_count,
                selection_failure_count=0,
                wall_seconds=time.perf_counter() - start,
                failure_reasons=(
                    "fractional_reanchor_"
                    f"{pool.status}:{context.name}:{pool_failure}",
                ),
                reanchor_model_build_count=reanchor_model_build_count,
                reanchor_reoptimization_count=(
                    reanchor_reoptimization_count
                ),
                reanchor_solver_recovery_attempt_count=(
                    reanchor_solver_recovery_attempt_count
                ),
                reanchor_solver_recovered_cut_count=(
                    reanchor_solver_recovered_cut_count
                ),
                reanchor_solver_recovery_failure_count=(
                    reanchor_solver_recovery_failure_count
                ),
                reanchor_refinement_solve_count=reanchor_refinement_solve_count,
                reanchor_refined_cut_count=reanchor_refined_cut_count,
                scenario_workers_effective=scenario_workers_effective,
            )

    cuts: list[MatpowerMasterCut] = []
    for row_index, (reference_id, point) in enumerate(references):
        cut = _aggregate_partition_reference_cglps(
            cglps=tuple(pool.rows[row_index].cglp for pool in pools),
            raw_row_counts=tuple(
                len(pool.rows[row_index].leaf_baseline_cuts)
                for pool in pools
            ),
            y_reference=point,
            reference_tap=None,
            nominal=nominal,
            total_variation_radius=total_variation_radius,
            source=_fractional_reanchor_cut_source(reference_id),
        )
        if cut is None:
            return _PartitionReferenceRound(
                status="PARTIAL",
                cuts=tuple(cuts),
                leaf_solve_count=leaf_solve_count,
                selection_failure_count=0,
                wall_seconds=time.perf_counter() - start,
                failure_reasons=(
                    f"fractional_reanchor_cglp_failure:{reference_id}",
                ),
                reanchor_model_build_count=reanchor_model_build_count,
                reanchor_reoptimization_count=(
                    reanchor_reoptimization_count
                ),
                reanchor_solver_recovery_attempt_count=(
                    reanchor_solver_recovery_attempt_count
                ),
                reanchor_solver_recovered_cut_count=(
                    reanchor_solver_recovered_cut_count
                ),
                reanchor_solver_recovery_failure_count=(
                    reanchor_solver_recovery_failure_count
                ),
                reanchor_refinement_solve_count=reanchor_refinement_solve_count,
                reanchor_refined_cut_count=reanchor_refined_cut_count,
                scenario_workers_effective=scenario_workers_effective,
            )
        cuts.append(cut)
    return _PartitionReferenceRound(
        status="PASS",
        cuts=tuple(cuts),
        leaf_solve_count=leaf_solve_count,
        selection_failure_count=0,
        wall_seconds=time.perf_counter() - start,
        reanchor_model_build_count=reanchor_model_build_count,
        reanchor_reoptimization_count=reanchor_reoptimization_count,
        reanchor_solver_recovery_attempt_count=(
            reanchor_solver_recovery_attempt_count
        ),
        reanchor_solver_recovered_cut_count=(
            reanchor_solver_recovered_cut_count
        ),
        reanchor_solver_recovery_failure_count=(
            reanchor_solver_recovery_failure_count
        ),
        reanchor_refinement_solve_count=reanchor_refinement_solve_count,
        reanchor_refined_cut_count=reanchor_refined_cut_count,
        scenario_workers_effective=scenario_workers_effective,
    )


def _build_partition_reference_round(
    *,
    contexts,
    oracles,
    reference_tap,
    nominal,
    total_variation_radius,
    artificial_penalty,
    deadline,
    include_source_reference=True,
):
    """Separate the current master point over inherited Kocuk leaves."""
    start = time.perf_counter()
    if not contexts or len(contexts) != len(oracles):
        return _PartitionReferenceRound(
            status="PARTIAL",
            cuts=(),
            leaf_solve_count=0,
            selection_failure_count=0,
            wall_seconds=time.perf_counter() - start,
            failure_reasons=("scenario_oracle_width_mismatch",),
        )
    layout = contexts[0].study.selector_layout
    try:
        normalized_tap = contexts[0].study.validate_tap_vector(reference_tap)
    except ValueError:
        return _PartitionReferenceRound(
            status="PARTIAL",
            cuts=(),
            leaf_solve_count=0,
            selection_failure_count=0,
            wall_seconds=time.perf_counter() - start,
            failure_reasons=("invalid_reference_tap",),
        )
    if any(
        context.study.selector_layout.block_sizes != layout.block_sizes
        or oracle.scenario_name != context.name
        or not _oracle_has_complete_leaf_parametric_bundle(oracle)
        for context, oracle in zip(contexts, oracles)
    ):
        return _PartitionReferenceRound(
            status="PARTIAL",
            cuts=(),
            leaf_solve_count=0,
            selection_failure_count=0,
            wall_seconds=time.perf_counter() - start,
            failure_reasons=("incomplete_source_partition_bundle",),
        )

    y_reference = tuple(float(value) for value in layout.encode(normalized_tap))
    y_core = _product_simplex_core(layout.block_sizes)
    reanchored_pools = ()
    source_pools = ()
    leaf_solve_count = 0
    selection_failure_count = 0
    selection_fallback_count = 0
    selection_recovery_attempted_count = 0
    selection_recovered_count = 0
    selection_recovery_failure_count = 0
    reanchor_model_build_count = 0
    reanchor_reoptimization_count = 0
    reanchor_solver_recovery_attempt_count = 0
    reanchor_solver_recovered_cut_count = 0
    reanchor_solver_recovery_failure_count = 0
    reanchor_refinement_solve_count = 0
    reanchor_refined_cut_count = 0
    failure_reasons: tuple[str, ...] = ()
    selection_failure_reasons: tuple[str, ...] = ()
    selection_fallback_reasons: tuple[str, ...] = ()
    for index, (context, oracle) in enumerate(zip(contexts, oracles)):
        remaining = (
            deadline - time.perf_counter() if deadline is not None else None
        )
        if remaining is not None and remaining <= 0.0:
            return _PartitionReferenceRound(
                status="TIME_LIMIT",
                cuts=(),
                leaf_solve_count=leaf_solve_count,
                selection_failure_count=selection_failure_count,
                wall_seconds=time.perf_counter() - start,
                selection_fallback_count=selection_fallback_count,
                selection_recovery_attempted_count=(
                    selection_recovery_attempted_count
                ),
                selection_recovered_count=selection_recovered_count,
                selection_recovery_failure_count=(
                    selection_recovery_failure_count
                ),
                failure_reasons=failure_reasons + ("round_time_limit",),
                selection_failure_reasons=selection_failure_reasons,
                selection_fallback_reasons=selection_fallback_reasons,
                reanchor_model_build_count=reanchor_model_build_count,
                reanchor_reoptimization_count=(
                    reanchor_reoptimization_count
                ),
                reanchor_solver_recovery_attempt_count=(
                    reanchor_solver_recovery_attempt_count
                ),
                reanchor_solver_recovered_cut_count=(
                    reanchor_solver_recovered_cut_count
                ),
                reanchor_solver_recovery_failure_count=(
                    reanchor_solver_recovery_failure_count
                ),
                reanchor_refinement_solve_count=reanchor_refinement_solve_count,
                reanchor_refined_cut_count=reanchor_refined_cut_count,
            )
        scenario_wall = (
            remaining / (len(contexts) - index)
            if remaining is not None else None
        )
        try:
            reanchored_pool = solve_matpower_leaf_partition_reference_pool(
                context.study,
                oracle.leaf_parametric_bundle,
                (("current_master", y_reference),),
                scenario=context.name,
                parametric_obbt_cuts=(
                    context.pobbt.cuts if context.pobbt is not None else ()
                ),
                artificial_penalty=artificial_penalty,
                select_optimal_face=False,
                max_wall_seconds=scenario_wall,
            )
        except ValueError as exc:
            return _PartitionReferenceRound(
                status="PARTIAL",
                cuts=(),
                leaf_solve_count=leaf_solve_count,
                selection_failure_count=selection_failure_count,
                wall_seconds=time.perf_counter() - start,
                selection_fallback_count=selection_fallback_count,
                selection_recovery_attempted_count=(
                    selection_recovery_attempted_count
                ),
                selection_recovered_count=selection_recovered_count,
                selection_recovery_failure_count=(
                    selection_recovery_failure_count
                ),
                failure_reasons=failure_reasons + (
                    f"reanchor_value_error:{exc}",
                ),
                selection_failure_reasons=selection_failure_reasons,
                selection_fallback_reasons=selection_fallback_reasons,
                reanchor_model_build_count=reanchor_model_build_count,
                reanchor_reoptimization_count=(
                    reanchor_reoptimization_count
                ),
                reanchor_solver_recovery_attempt_count=(
                    reanchor_solver_recovery_attempt_count
                ),
                reanchor_solver_recovered_cut_count=(
                    reanchor_solver_recovered_cut_count
                ),
                reanchor_solver_recovery_failure_count=(
                    reanchor_solver_recovery_failure_count
                ),
                reanchor_refinement_solve_count=reanchor_refinement_solve_count,
                reanchor_refined_cut_count=reanchor_refined_cut_count,
            )
        reanchored_pools += (reanchored_pool,)
        leaf_solve_count += reanchored_pool.attempted_leaf_solve_count
        reanchor_model_build_count += getattr(
            reanchored_pool,
            "model_build_count",
            0,
        )
        reanchor_reoptimization_count += (
            getattr(reanchored_pool, "reoptimization_count", 0)
        )
        reanchor_solver_recovery_attempt_count += getattr(
            reanchored_pool,
            "solver_recovery_attempt_count",
            0,
        )
        reanchor_solver_recovered_cut_count += getattr(
            reanchored_pool,
            "solver_recovered_cut_count",
            0,
        )
        reanchor_solver_recovery_failure_count += getattr(
            reanchored_pool,
            "solver_recovery_failure_count",
            0,
        )
        reanchor_refinement_solve_count += getattr(
            reanchored_pool,
            "refinement_solve_count",
            0,
        )
        reanchor_refined_cut_count += getattr(
            reanchored_pool,
            "refined_cut_count",
            0,
        )
        if (
            reanchored_pool.status != "PASS"
            or len(reanchored_pool.rows) != 1
            or reanchored_pool.rows[0].status != "PASS"
            or reanchored_pool.rows[0].cglp is None
        ):
            return _PartitionReferenceRound(
                status=reanchored_pool.status,
                cuts=(),
                leaf_solve_count=leaf_solve_count,
                selection_failure_count=selection_failure_count,
                wall_seconds=time.perf_counter() - start,
                selection_fallback_count=selection_fallback_count,
                selection_recovery_attempted_count=(
                    selection_recovery_attempted_count
                ),
                selection_recovered_count=selection_recovered_count,
                selection_recovery_failure_count=(
                    selection_recovery_failure_count
                ),
                failure_reasons=failure_reasons + (
                    "reanchor_"
                    f"{reanchored_pool.status}:"
                    f"{reanchored_pool.rows[0].failure_reason if reanchored_pool.rows else 'missing_row'}",
                ),
                selection_failure_reasons=selection_failure_reasons,
                selection_fallback_reasons=selection_fallback_reasons,
                reanchor_model_build_count=reanchor_model_build_count,
                reanchor_reoptimization_count=(
                    reanchor_reoptimization_count
                ),
                reanchor_solver_recovery_attempt_count=(
                    reanchor_solver_recovery_attempt_count
                ),
                reanchor_solver_recovered_cut_count=(
                    reanchor_solver_recovered_cut_count
                ),
                reanchor_solver_recovery_failure_count=(
                    reanchor_solver_recovery_failure_count
                ),
                reanchor_refinement_solve_count=reanchor_refinement_solve_count,
                reanchor_refined_cut_count=reanchor_refined_cut_count,
            )

        if include_source_reference:
            remaining = (
                deadline - time.perf_counter()
                if deadline is not None else None
            )
            if remaining is not None and remaining <= 0.0:
                source_pools += (None,)
                selection_failure_count += len(
                    oracle.leaf_parametric_bundle.cuts
                )
                selection_failure_reasons += ("source_reference_time_limit",)
                continue
            scenario_wall = (
                remaining / (len(contexts) - index)
                if remaining is not None else None
            )
            try:
                source_pool = solve_matpower_leaf_source_reference_pool(
                    context.study,
                    oracle.tap_vector,
                    oracle.leaf_parametric_bundle,
                    (
                        ("current_master", y_reference),
                        ("product_simplex_core", y_core),
                    ),
                    y_separation=None,
                    separation_references=(
                        ("current_master", y_reference),
                        ("product_simplex_core", y_core),
                    ),
                    scenario=context.name,
                    parametric_obbt_cuts=(
                        context.pobbt.cuts if context.pobbt is not None else ()
                    ),
                    max_wall_seconds=scenario_wall,
                )
            except ValueError as exc:
                source_pool = None
                failure_reasons += (f"source_reference_value_error:{exc}",)
            source_pools += (source_pool,)
            if source_pool is None:
                selection_failure_count += len(
                    oracle.leaf_parametric_bundle.cuts
                )
                selection_failure_reasons += (
                    "source_reference_pool_unavailable",
                )
                continue
            leaf_solve_count += source_pool.source_anchor_leaf_solve_count
            selection_failure_count += source_pool.selection_failure_count
            selection_fallback_count += int(
                getattr(source_pool, "selection_fallback_count", 0)
            )
            selection_recovery_attempted_count += int(
                getattr(source_pool, "selection_recovery_attempted_count", 0)
            )
            selection_recovered_count += int(
                getattr(source_pool, "selection_recovered_count", 0)
            )
            selection_recovery_failure_count += int(
                getattr(source_pool, "selection_recovery_failure_count", 0)
            )
            selection_failure_reasons += tuple(
                reason
                for row in source_pool.rows
                for reason in getattr(row, "selection_failure_reasons", ())
            )
            selection_fallback_reasons += tuple(
                reason
                for row in source_pool.rows
                for reason in getattr(row, "selection_fallback_reasons", ())
            )

    baseline_cglps = tuple(pool.rows[0].cglp for pool in reanchored_pools)
    baseline_cut = _aggregate_partition_reference_cglps(
        cglps=baseline_cglps,
        raw_row_counts=tuple(
            len(pool.rows[0].leaf_baseline_cuts)
            for pool in reanchored_pools
        ),
        y_reference=y_reference,
        reference_tap=normalized_tap,
        nominal=nominal,
        total_variation_radius=total_variation_radius,
        source="luo_bnu_cglp_m_partition_reference_baseline",
    )
    if baseline_cut is None:
        return _PartitionReferenceRound(
            status="PARTIAL",
            cuts=(),
            leaf_solve_count=leaf_solve_count,
            selection_failure_count=selection_failure_count,
            wall_seconds=time.perf_counter() - start,
            selection_fallback_count=selection_fallback_count,
            selection_recovery_attempted_count=(
                selection_recovery_attempted_count
            ),
            selection_recovered_count=selection_recovered_count,
            selection_recovery_failure_count=(
                selection_recovery_failure_count
            ),
            failure_reasons=failure_reasons + ("baseline_cglp_failure",),
            selection_failure_reasons=selection_failure_reasons,
            selection_fallback_reasons=selection_fallback_reasons,
            reanchor_model_build_count=reanchor_model_build_count,
            reanchor_reoptimization_count=reanchor_reoptimization_count,
            reanchor_solver_recovery_attempt_count=(
                reanchor_solver_recovery_attempt_count
            ),
            reanchor_solver_recovered_cut_count=(
                reanchor_solver_recovered_cut_count
            ),
            reanchor_solver_recovery_failure_count=(
                reanchor_solver_recovery_failure_count
            ),
            reanchor_refinement_solve_count=reanchor_refinement_solve_count,
            reanchor_refined_cut_count=reanchor_refined_cut_count,
        )

    cuts = (baseline_cut,)
    family_sources = (
        (
            "current_master",
            "luo_bnu_cglp_m_partition_dual_feasible_current_reference",
            y_reference,
        ),
        (
            "product_simplex_core",
            "luo_bnu_cglp_m_partition_dual_feasible_core_reference",
            y_core,
        ),
    ) if include_source_reference else ()
    complete_family_count = 0
    for reference_id, source, separation_point in family_sources:
        rows = tuple(
            next(
                (
                    row
                    for row in pool.rows
                    if row.reference_id == reference_id
                ),
                None,
            )
            if pool is not None else None
            for pool in source_pools
        )
        if (
            len(rows) != len(contexts)
            or any(row is None or row.status != "PASS" for row in rows)
        ):
            failure_reasons += (
                f"incomplete_reference_family:{reference_id}",
            )
            continue
        resolved_rows = tuple(row for row in rows if row is not None)
        selected_cut = _aggregate_partition_reference_cglps(
            cglps=tuple(row.cglp for row in resolved_rows),
            raw_row_counts=tuple(
                row.selected_row_count for row in resolved_rows
            ),
            y_reference=separation_point,
            reference_tap=None,
            nominal=nominal,
            total_variation_radius=total_variation_radius,
            source=source,
        )
        if selected_cut is not None:
            cuts += (selected_cut,)
            complete_family_count += 1
        else:
            failure_reasons += (f"incomplete_reference_family:{reference_id}",)
    return _PartitionReferenceRound(
        status=(
            "PASS"
            if complete_family_count == len(family_sources)
            and selection_failure_count == 0
            and selection_fallback_count == 0
            else "PARTIAL"
        ),
        cuts=cuts,
        leaf_solve_count=leaf_solve_count,
        selection_failure_count=selection_failure_count,
        wall_seconds=time.perf_counter() - start,
        selection_fallback_count=selection_fallback_count,
        selection_recovery_attempted_count=selection_recovery_attempted_count,
        selection_recovered_count=selection_recovered_count,
        selection_recovery_failure_count=selection_recovery_failure_count,
        failure_reasons=failure_reasons,
        selection_failure_reasons=selection_failure_reasons,
        selection_fallback_reasons=selection_fallback_reasons,
        reanchor_model_build_count=reanchor_model_build_count,
        reanchor_reoptimization_count=reanchor_reoptimization_count,
        reanchor_solver_recovery_attempt_count=(
            reanchor_solver_recovery_attempt_count
        ),
        reanchor_solver_recovered_cut_count=(
            reanchor_solver_recovered_cut_count
        ),
        reanchor_solver_recovery_failure_count=(
            reanchor_solver_recovery_failure_count
        ),
        reanchor_refinement_solve_count=reanchor_refinement_solve_count,
        reanchor_refined_cut_count=reanchor_refined_cut_count,
    )


def _aggregate_partition_reference_cglps(
    *,
    cglps,
    raw_row_counts,
    y_reference,
    reference_tap,
    nominal,
    total_variation_radius,
    source,
):
    if (
        not cglps
        or len(cglps) != len(raw_row_counts)
        or len(cglps) != len(nominal)
        or any(cglp is None for cglp in cglps)
    ):
        return None
    resolved = tuple(cglp for cglp in cglps if cglp is not None)
    if any(
        not cglp.certificates
        or not math.isfinite(cglp.max_certificate_residual)
        or cglp.max_certificate_residual > 1e-7
        or len(cglp.scenario_cut.coefficients) != len(y_reference)
        or not math.isfinite(cglp.scenario_cut.constant)
        or any(
            not math.isfinite(coefficient)
            for coefficient in cglp.scenario_cut.coefficients
        )
        or not math.isfinite(cglp.scenario_cut.value(y_reference))
        for cglp in resolved
    ):
        return None
    values = tuple(
        cglp.scenario_cut.value(y_reference) for cglp in resolved
    )
    probabilities = solve_worst_case_distribution(
        values,
        nominal=nominal,
        total_variation_radius=total_variation_radius,
    )
    aggregate = aggregate_scenario_cuts(
        probabilities=probabilities,
        scenario_cuts=tuple(cglp.scenario_cut for cglp in resolved),
    )
    raw_row_count = sum(int(count) for count in raw_row_counts)
    return MatpowerMasterCut(
        coefficients=aggregate.coefficients,
        constant=aggregate.constant,
        source=source,
        selected_tap_vector=reference_tap,
        scenario_names=aggregate.scenario_names,
        probabilities=aggregate.probabilities,
        cglp_certificate_count=sum(
            len(cglp.certificates) for cglp in resolved
        ),
        max_cglp_certificate_residual=max(
            cglp.max_certificate_residual for cglp in resolved
        ),
        raw_dual_row_count=raw_row_count,
        missing_dual_row_count=0,
    )


def _product_simplex_core(block_sizes):
    sizes = tuple(int(size) for size in block_sizes)
    if not sizes or any(size <= 0 for size in sizes):
        raise ValueError("product-simplex block sizes must be positive")
    return tuple(
        1.0 / size
        for size in sizes
        for _index in range(size)
    )


def _product_simplex_block_face_references(
    block_sizes,
    *,
    max_interaction_order=1,
):
    sizes = tuple(int(size) for size in block_sizes)
    if (
        isinstance(max_interaction_order, bool)
        or not isinstance(max_interaction_order, int)
        or max_interaction_order <= 0
    ):
        raise ValueError("block-face interaction order must be positive")
    nontrivial_indices = tuple(
        index for index, size in enumerate(sizes) if size > 1
    )
    if max_interaction_order > max(1, len(nontrivial_indices) - 1):
        raise ValueError(
            "block-face interaction order must leave a fractional selector block"
        )
    core = list(_product_simplex_core(sizes))
    if len(nontrivial_indices) <= 1:
        return ()
    references: list[tuple[str, tuple[float, ...]]] = []
    offsets = tuple(
        sum(sizes[:block_index]) for block_index in range(len(sizes))
    )
    for order in range(1, max_interaction_order + 1):
        for block_indices in itertools.combinations(nontrivial_indices, order):
            level_ranges = tuple(range(sizes[index]) for index in block_indices)
            for selected_levels in itertools.product(*level_ranges):
                point = list(core)
                labels = []
                for block_index, level_index in zip(
                    block_indices,
                    selected_levels,
                ):
                    offset = offsets[block_index]
                    size = sizes[block_index]
                    point[offset : offset + size] = tuple(
                        1.0 if index == level_index else 0.0
                        for index in range(size)
                    )
                    labels.append(f"block_{block_index}_level_{level_index}")
                reference_id = (
                    labels[0]
                    if len(labels) == 1
                    else "blocks_" + "__".join(labels)
                )
                references.append((reference_id, tuple(point)))
    return tuple(references)


def _fractional_reanchor_cut_source(reference_id):
    if reference_id == "product_simplex_core":
        return "luo_bnu_cglp_m_partition_core_reanchored_baseline"
    return (
        "luo_bnu_cglp_m_partition_block_face_reanchored_baseline_"
        f"{reference_id}"
    )


def _build_aggregated_selected_perspective_cut(
    *,
    oracles,
    layout,
    selected_tap,
    nominal,
    total_variation_radius,
    source="luo_selected_perspective_dual_cut",
):
    cuts = tuple(oracle.selected_perspective_cut for oracle in oracles)
    if not cuts or any(cut is None for cut in cuts):
        return None
    y_current = layout.encode(selected_tap)
    scenario_cuts: tuple[ScenarioCut, ...] = ()
    for oracle, cut in zip(oracles, cuts):
        assert cut is not None
        value = cut.value(y_current)
        tolerance = 1e-5 * max(1.0, abs(value), abs(oracle.lower_bound))
        if (
            cut.solver_status not in SOLVED_STATUSES
            or tuple(cut.anchor) != tuple(float(value) for value in y_current)
            or len(cut.coefficients) != layout.width
            or not math.isfinite(value)
            or not math.isfinite(cut.constant)
            or any(not math.isfinite(coefficient) for coefficient in cut.coefficients)
            or not math.isfinite(cut.dual_objective_gap)
            or cut.dual_objective_gap > 1e-4
            or value > oracle.lower_bound + tolerance
        ):
            return None
        scenario_cuts += (
            ScenarioCut(
                scenario=oracle.scenario_name,
                coefficients=cut.coefficients,
                constant=cut.constant,
                leaf_count=1,
                cglp_objective=value,
                node_ids=(
                    f"{oracle.scenario_name}_selected_perspective_root",
                ),
            ),
        )
    values = tuple(cut.value(y_current) for cut in scenario_cuts)
    probabilities = solve_worst_case_distribution(
        values,
        nominal=nominal,
        total_variation_radius=total_variation_radius,
    )
    aggregate = aggregate_scenario_cuts(
        probabilities=probabilities,
        scenario_cuts=scenario_cuts,
    )
    return (
        MatpowerMasterCut(
            coefficients=aggregate.coefficients,
            constant=aggregate.constant,
            source=source,
            selected_tap_vector=selected_tap,
            scenario_names=aggregate.scenario_names,
            probabilities=aggregate.probabilities,
            cglp_certificate_count=0,
            max_cglp_certificate_residual=0.0,
            raw_dual_row_count=0,
            missing_dual_row_count=0,
        ),
        probabilities,
    )


def _latest_scenario_oracle_indices(contexts, tap_vector, oracles):
    indices = []
    for context in contexts:
        index = next(
            (
                candidate
                for candidate in range(len(oracles) - 1, -1, -1)
                if oracles[candidate].scenario_name == context.name
                and oracles[candidate].tap_vector == tap_vector
            ),
            None,
        )
        if index is None:
            return ()
        indices.append(index)
    return tuple(indices)


def _final_master_ac_recovery_requests(
    indices,
    oracles,
    relative_gap_tolerance,
):
    requests = []
    for scenario_index, oracle_index in enumerate(indices):
        oracle = oracles[oracle_index]
        if not _oracle_has_physical_ac_upper_bound(oracle):
            requests.append((scenario_index, "MISSING_UPPER_BOUND"))
        elif (
            math.isfinite(oracle.lower_bound)
            and _oracle_ac_upper_relative_gap(oracle)
            > relative_gap_tolerance
        ):
            requests.append((scenario_index, "LOW_QUALITY_FINITE_UPPER_BOUND"))
    return tuple(requests)


def _oracle_ac_upper_relative_gap(oracle):
    if not (
        math.isfinite(oracle.lower_bound)
        and math.isfinite(oracle.upper_bound)
    ):
        return inf
    return max(0.0, oracle.upper_bound - oracle.lower_bound) / max(
        1.0,
        abs(oracle.upper_bound),
    )


def _branching_certificate_ac_objective_ceiling(oracle):
    if not _oracle_has_physical_ac_upper_bound(oracle):
        return None
    margin = max(
        1e-6,
        1e-8 * max(1.0, abs(oracle.upper_bound)),
    )
    return oracle.upper_bound + margin


def _ac_result_warm_start(ac_result):
    if not _ac_result_is_physical_upper_bound(ac_result):
        return None
    return MatpowerACOPFWarmStart(
        pg_mw=tuple(ac_result.pg_mw),
        qg_mvar=tuple(ac_result.qg_mvar),
        vm=tuple(ac_result.vm),
        va_deg=tuple(ac_result.va_deg),
    )


def _merge_final_master_ac_recovery(oracles, indices, recovery_results):
    if len(indices) != len(recovery_results):
        raise ValueError("final-master AC recovery width mismatch")
    merged = list(oracles)
    for index, recovery in zip(indices, recovery_results):
        ac = recovery.ac_result
        if not _ac_result_is_physical_upper_bound(ac):
            continue
        if ac.objective >= merged[index].upper_bound:
            continue
        merged[index] = replace(
            merged[index],
            upper_bound=ac.objective,
            ac_status=ac.status,
            ac_balance_residual=ac.max_power_balance_residual_mva,
            ac_limit_violation=ac.max_limit_violation,
        )
    return tuple(merged)


def _ac_result_is_physical_upper_bound(ac_result):
    return (
        math.isfinite(ac_result.objective)
        and ac_result.max_power_balance_residual_mva <= 1e-6
        and ac_result.max_limit_violation <= 1e-6
    )


def _validate_initial_ac_incumbent(
    study,
    initial_tap,
    result,
    *,
    deterministic_original_case,
):
    if result is None:
        return None
    if not isinstance(result, MatpowerACOPFResult):
        raise ValueError("initial AC incumbent must be a MatpowerACOPFResult")
    if initial_tap is None or result.tap_vector != initial_tap:
        raise ValueError("initial AC incumbent must match the declared initial tap")
    if not deterministic_original_case:
        raise ValueError(
            "initial AC incumbent reuse requires the deterministic original case"
        )
    if result.status not in {
        "OPTIMAL",
        "TIME_LIMIT_WITH_SOLUTION",
        "SUBOPTIMAL_WITH_SOLUTION",
    }:
        raise ValueError("initial AC incumbent has no reusable feasible solution")
    if not _ac_result_is_physical_upper_bound(result) or any(
        value < 0.0
        for value in (
            result.max_power_balance_residual_mva,
            result.max_limit_violation,
        )
    ):
        raise ValueError("initial AC incumbent failed its physical audit")
    network = study.network
    expected_lengths = (
        (len(result.pg_mw), len(network.generators)),
        (len(result.qg_mvar), len(network.generators)),
        (len(result.vm), len(network.buses)),
        (len(result.va_deg), len(network.buses)),
        (len(result.branch_from_mva), len(network.branches)),
        (len(result.branch_to_mva), len(network.branches)),
    )
    if any(actual != expected for actual, expected in expected_lengths):
        raise ValueError("initial AC incumbent does not match the study dimensions")
    return result


def _oracle_has_physical_ac_upper_bound(oracle):
    return (
        math.isfinite(oracle.upper_bound)
        and oracle.ac_balance_residual <= 1e-6
        and oracle.ac_limit_violation <= 1e-6
    )


def _kocuk_ac_warm_start(node, study) -> MatpowerACOPFWarmStart | None:
    if node.solver_status not in SOLVED_STATUSES:
        return None
    network = getattr(study, "network", None)
    if network is None:
        return None
    pg = tuple(getattr(node, "pg_mw", ()))
    qg = tuple(getattr(node, "qg_mvar", ()))
    v_sq = tuple(getattr(node, "v_sq", ()))
    theta = tuple(getattr(node, "theta_values", ()))
    if (
        len(pg) != len(network.generators)
        or len(qg) != len(network.generators)
        or len(v_sq) != len(network.buses)
        or len(theta) != len(network.buses)
        or any(not math.isfinite(value) or value <= 0.0 for value in v_sq)
    ):
        return None
    return MatpowerACOPFWarmStart(
        pg_mw=pg,
        qg_mvar=qg,
        vm=tuple(math.sqrt(value) for value in v_sq),
        va_deg=tuple(math.degrees(value) for value in theta),
    )


def _solve_selected_perspective_cut(
    context,
    tap_vector,
    pobbt_cuts,
    *,
    remaining_wall_seconds,
):
    if (
        remaining_wall_seconds is not None
        and remaining_wall_seconds <= 0.0
    ):
        return None, "WALL_TIME_LIMIT", 0.0
    cut_limit = (
        SELECTED_PERSPECTIVE_CUT_MAX_WALL_SECONDS
        if remaining_wall_seconds is None
        else min(
            SELECTED_PERSPECTIVE_CUT_MAX_WALL_SECONDS,
            remaining_wall_seconds,
        )
    )
    y = context.study.selector_layout.encode(tap_vector)
    bounds = build_matpower_root_bounds(context.study)
    cut_start = time.perf_counter()
    deadline = cut_start + cut_limit
    last_status = "SOLVER_FAILURE"
    for numerical_profile in PERSPECTIVE_SOLVER_RECOVERY_PROFILES:
        remaining = deadline - time.perf_counter()
        if remaining <= 0.0:
            return None, "TIME_LIMIT", time.perf_counter() - cut_start
        try:
            cut = solve_matpower_perspective_recourse_cut(
                context.study,
                y,
                bounds=bounds,
                parametric_obbt_cuts=pobbt_cuts,
                time_limit_seconds=remaining,
                numerical_profile=numerical_profile,
            )
        except PerspectiveTimeLimit:
            return None, "TIME_LIMIT", time.perf_counter() - cut_start
        except PerspectiveSolverFailure:
            last_status = "SOLVER_FAILURE"
            continue
        value = cut.value(y)
        tolerance = 1e-6 * max(
            1.0,
            abs(cut.primal_objective),
            abs(value),
        )
        if (
            cut.solver_status in SOLVED_STATUSES
            and math.isfinite(value)
            and math.isfinite(cut.dual_objective_gap)
            and cut.dual_objective_gap <= 1e-4
            and value <= cut.primal_objective + tolerance
        ):
            return cut, "PASS", time.perf_counter() - cut_start
        last_status = "CERTIFICATE_FAILURE"
    return None, last_status, time.perf_counter() - cut_start


def _solve_root_perspective_feasibility_cut(
    context,
    oracle,
    tap_vector,
    *,
    remaining_wall_seconds,
    max_wall_seconds,
) -> MatpowerRootFeasibilityCutAttempt:
    """Build a globally valid selector cut from an infeasible root SOCP."""

    start = time.perf_counter()
    root_status = (
        oracle.root_node.solver_status
        if oracle.root_node is not None else "MISSING"
    )
    tap = context.study.validate_tap_vector(tap_vector)
    if (
        remaining_wall_seconds is not None
        and remaining_wall_seconds <= 0.0
    ):
        return MatpowerRootFeasibilityCutAttempt(
            scenario_name=context.name,
            tap_vector=tap,
            root_solver_status=root_status,
            status="WALL_TIME_LIMIT",
            failure_reason="main_loop_wall_time_limit",
            wall_seconds=0.0,
        )
    cut_limit = (
        max_wall_seconds
        if remaining_wall_seconds is None
        else min(
            max_wall_seconds,
            remaining_wall_seconds,
        )
    )
    deadline = start + cut_limit
    y = context.study.selector_layout.encode(tap)
    pobbt_cuts: tuple[ParametricOBBTCut, ...] = (
        context.pobbt.cuts if context.pobbt is not None else ()
    )
    last_status = "SOLVER_FAILURE"
    last_reason = "solver_failure"
    last_candidate: MatpowerPerspectiveFeasibilityCut | None = None
    for numerical_profile in PERSPECTIVE_SOLVER_RECOVERY_PROFILES:
        remaining = deadline - time.perf_counter()
        if remaining <= 0.0:
            return _root_feasibility_attempt_from_candidate(
                context,
                tap,
                root_status,
                "TIME_LIMIT",
                "root_feasibility_cut_wall_time_limit",
                start,
                last_candidate,
                y,
            )
        try:
            candidate = solve_matpower_perspective_feasibility_cut(
                context.study,
                y,
                bounds=build_matpower_root_bounds(context.study),
                parametric_obbt_cuts=pobbt_cuts,
                # SDP support rows are globally PSD-valid. Root McCormick rows
                # may depend on fixed-tap OBBT bounds and are not transferred.
                cycle_sdp_cuts=oracle.root_cycle_sdp_cuts,
                time_limit_seconds=remaining,
                numerical_profile=numerical_profile,
            )
        except PerspectiveTimeLimit:
            return _root_feasibility_attempt_from_candidate(
                context,
                tap,
                root_status,
                "TIME_LIMIT",
                "perspective_solver_time_limit",
                start,
                last_candidate,
                y,
            )
        except PerspectiveUserLimit:
            last_status = "SOLVER_FAILURE"
            last_reason = "perspective_solver_user_limit"
            continue
        except PerspectiveSolverFailure:
            last_status = "SOLVER_FAILURE"
            last_reason = "perspective_solver_failure"
            continue
        last_candidate = candidate
        failure_reason = _root_feasibility_cut_failure_reason(
            context.study,
            root_status,
            candidate,
            y,
        )
        if failure_reason is None:
            anchor_value = candidate.value(y)
            master_cut = MatpowerMasterFeasibilityCut(
                coefficients=tuple(candidate.coefficients),
                constant=float(candidate.constant),
                source="luo_root_perspective_feasibility_cut",
                selected_tap_vector=tap,
                scenario_name=context.name,
                primal_slack=float(candidate.primal_slack),
                dual_objective=float(candidate.dual_objective),
                dual_objective_gap=float(candidate.dual_objective_gap),
                dual_relative_gap=float(candidate.dual_relative_gap),
                anchor_margin=float(anchor_value),
                numerical_profile=candidate.numerical_profile,
            )
            return MatpowerRootFeasibilityCutAttempt(
                scenario_name=context.name,
                tap_vector=tap,
                root_solver_status=root_status,
                status="PASS",
                failure_reason=None,
                wall_seconds=time.perf_counter() - start,
                numerical_profile=candidate.numerical_profile,
                primal_slack=float(candidate.primal_slack),
                dual_objective=float(candidate.dual_objective),
                dual_objective_gap=float(candidate.dual_objective_gap),
                dual_relative_gap=float(candidate.dual_relative_gap),
                anchor_value=float(anchor_value),
                cut=master_cut,
            )
        last_status = "CERTIFICATE_FAILURE"
        last_reason = failure_reason
    return _root_feasibility_attempt_from_candidate(
        context,
        tap,
        root_status,
        last_status,
        last_reason,
        start,
        last_candidate,
        y,
    )


def _root_feasibility_attempt_from_candidate(
    context,
    tap_vector,
    root_status,
    status,
    failure_reason,
    start,
    candidate,
    y,
) -> MatpowerRootFeasibilityCutAttempt:
    return MatpowerRootFeasibilityCutAttempt(
        scenario_name=context.name,
        tap_vector=tap_vector,
        root_solver_status=root_status,
        status=status,
        failure_reason=failure_reason,
        wall_seconds=time.perf_counter() - start,
        numerical_profile=(
            candidate.numerical_profile if candidate is not None else None
        ),
        primal_slack=(
            float(candidate.primal_slack)
            if candidate is not None else float("inf")
        ),
        dual_objective=(
            float(candidate.dual_objective)
            if candidate is not None else float("-inf")
        ),
        dual_objective_gap=(
            float(candidate.dual_objective_gap)
            if candidate is not None else float("inf")
        ),
        dual_relative_gap=(
            float(candidate.dual_relative_gap)
            if candidate is not None else float("inf")
        ),
        anchor_value=(
            float(candidate.value(y))
            if candidate is not None else float("-inf")
        ),
    )


def _root_feasibility_cut_failure_reason(
    study,
    root_solver_status,
    cut,
    anchor,
) -> str | None:
    if root_solver_status not in CERTIFIED_INFEASIBLE_STATUSES:
        return "root_not_certified_infeasible"
    if cut.solver_status not in SOLVED_STATUSES:
        return "solver_status"
    if len(cut.coefficients) != study.selector_layout.width:
        return "selector_width"
    if tuple(cut.anchor) != tuple(float(value) for value in anchor):
        return "anchor_mismatch"
    anchor_value = cut.value(anchor)
    if (
        not math.isfinite(cut.constant)
        or any(not math.isfinite(value) for value in cut.coefficients)
        or not math.isfinite(cut.primal_slack)
        or not math.isfinite(cut.dual_objective)
        or not math.isfinite(cut.dual_objective_gap)
        or not math.isfinite(cut.dual_relative_gap)
        or not math.isfinite(anchor_value)
    ):
        return "nonfinite_certificate"
    if not (
        cut.dual_objective_gap
        <= ROOT_FEASIBILITY_DUAL_ABSOLUTE_GAP_TOLERANCE
        or cut.dual_relative_gap
        <= ROOT_FEASIBILITY_DUAL_RELATIVE_GAP_TOLERANCE
    ):
        return "dual_objective_gap"
    if anchor_value > cut.primal_slack + 1e-6 * max(
        1.0,
        abs(cut.primal_slack),
    ):
        return "anchor_dual_dominance"
    if anchor_value <= ROOT_FEASIBILITY_ANCHOR_MARGIN_TOLERANCE:
        return "anchor_not_excluded"
    return None


def _solve_perspective_only_oracle(
    context,
    tap_vector,
    method,
    *,
    max_wall_seconds,
):
    start = time.perf_counter()
    pobbt_cuts: tuple[ParametricOBBTCut, ...] = (
        context.pobbt.cuts if context.pobbt is not None else ()
    )
    cut, status, cut_wall = _solve_selected_perspective_cut(
        context,
        tap_vector,
        pobbt_cuts,
        remaining_wall_seconds=max_wall_seconds,
    )
    oracle = _incomplete_scenario_oracle(
        context,
        tap_vector,
        method,
        status=f"PERSPECTIVE_PREPASS_{status}",
    )
    return replace(
        oracle,
        lower_bound=(cut.primal_objective if cut is not None else -inf),
        selected_perspective_cut=cut,
        selected_perspective_cut_status=status,
        selected_perspective_cut_wall_seconds=cut_wall,
        wall_seconds=time.perf_counter() - start,
        ac_status="NOT_ATTEMPTED",
    )


def _solve_oracle(
    context,
    tap_vector,
    method,
    max_spatial_nodes,
    oracle_ac_time_limit_seconds,
    *,
    max_wall_seconds=None,
    ac_solver_threads=1,
    obbt_solver_name="CLARABEL",
    obbt_solver_threads=1,
    relative_gap_tolerance=1e-7,
    continuation_wall_fraction=None,
    use_leaf_parametric_cuts=False,
    leaf_parametric_wall_fraction=0.4,
    leaf_artificial_penalty=1e6,
    leaf_local_parametric_obbt_max_targets=0,
    leaf_local_parametric_obbt_wall_fraction=0.4,
):
    oracle_start = time.perf_counter()
    ac_solve_options = MatpowerACOPFSolveOptions(
        feasibility_focus=True,
        solution_limit=1,
        threads=ac_solver_threads,
    )
    pobbt_cuts: tuple[ParametricOBBTCut, ...] = (
        context.pobbt.cuts if context.pobbt is not None else ()
    )
    root = build_matpower_root_bounds(context.study)
    selected_cut = None
    selected_cut_status = "NOT_AVAILABLE"
    selected_cut_wall = 0.0
    spatial_wall_seconds = max_wall_seconds
    if context.perspective is not None:
        selected_cut, selected_cut_status, selected_cut_wall = (
            _solve_selected_perspective_cut(
                context,
                tap_vector,
                pobbt_cuts,
                remaining_wall_seconds=max_wall_seconds,
            )
        )
        if max_wall_seconds is not None:
            spatial_wall_seconds = max(
                1e-9,
                max_wall_seconds - (time.perf_counter() - oracle_start),
            )
    if use_leaf_parametric_cuts and spatial_wall_seconds is not None:
        spatial_wall_seconds = max(
            1e-9,
            (1.0 - leaf_parametric_wall_fraction) * spatial_wall_seconds,
        )
    if method == "B3":
        node_budget = (
            min(5.0, 0.2 * spatial_wall_seconds)
            if spatial_wall_seconds is not None
            else None
        )
        node = solve_matpower_kocuk_node(
            context.study,
            tap_vector,
            root,
            use_edge_minor_cuts=False,
            use_angle_envelopes=False,
            time_limit_seconds=node_budget,
        )
        remaining = (
            max_wall_seconds - (time.perf_counter() - oracle_start)
            if max_wall_seconds is not None
            else None
        )
        ac = (
            build_unsolved_matpower_acopf_result(
                context.study,
                tap_vector,
                status="INFEASIBLE",
            )
            if node.solver_status in CERTIFIED_INFEASIBLE_STATUSES
            else build_unsolved_matpower_acopf_result(context.study, tap_vector)
            if remaining is not None and remaining <= 0.0
            else solve_fixed_tap_acopf(
                context.study,
                tap_vector,
                time_limit_seconds=min(
                    oracle_ac_time_limit_seconds,
                    remaining if remaining is not None else oracle_ac_time_limit_seconds,
                ),
                solve_options=ac_solve_options,
                warm_start=_kocuk_ac_warm_start(node, context.study),
            )
        )
        leaf_nodes = _dual_backed_nodes((node,))
        frontier_leaf_count, infeasible_leaf_count, missing_dual_leaf_count = (
            _frontier_certificate_counts((node,), leaf_nodes)
        )
        if ac.status == "INFEASIBLE":
            selected_cut = None
            selected_cut_status = "INFEASIBLE"
        return _oracle_record(
            context,
            tap_vector,
            method,
            node.lower_bound,
            ac.objective,
            "ROOT_SOCP",
            1,
            "PASS",
            leaf_nodes,
            0,
            0,
            0,
            0,
            0,
            0,
            ac.status,
            ac.max_power_balance_residual_mva,
            ac.max_limit_violation,
            wall_seconds=time.perf_counter() - oracle_start,
            frontier_leaf_count=frontier_leaf_count,
            certified_infeasible_leaf_count=infeasible_leaf_count,
            missing_dual_leaf_count=missing_dual_leaf_count,
            selected_perspective_cut=selected_cut,
            selected_perspective_cut_status=selected_cut_status,
            selected_perspective_cut_wall_seconds=selected_cut_wall,
        )
    spatial = solve_matpower_fixed_tap_spatial_bnb(
        context.study,
        tap_vector,
        root_bounds=root,
        relative_gap_tolerance=relative_gap_tolerance,
        max_nodes=max_spatial_nodes,
        use_kocuk_callback_policy=True,
        ac_time_limit_seconds=oracle_ac_time_limit_seconds,
        max_wall_seconds=spatial_wall_seconds,
        obbt_solver_name=obbt_solver_name,
        obbt_solver_threads=obbt_solver_threads,
        parametric_obbt_cuts=pobbt_cuts,
        ac_solve_options=ac_solve_options,
        continuation_wall_fraction=(
            continuation_wall_fraction if method == "M" else None
        ),
    )
    frontier_nodes = tuple(leaf.node for leaf in spatial.leaves)
    dual_leaf_nodes = _dual_backed_nodes(frontier_nodes)
    frontier_leaf_count, infeasible_leaf_count, missing_dual_leaf_count = (
        _frontier_certificate_counts(frontier_nodes, dual_leaf_nodes)
    )
    leaf_bundle = None
    leaf_status = "NOT_ATTEMPTED"
    leaf_wall = 0.0
    if use_leaf_parametric_cuts and spatial.ac_result.status != "INFEASIBLE":
        remaining = (
            None
            if max_wall_seconds is None
            else max_wall_seconds - (time.perf_counter() - oracle_start)
        )
        if remaining is not None and remaining <= 0.0:
            leaf_status = "TIME_LIMIT"
        else:
            leaf_bundle = solve_matpower_leaf_parametric_bundle(
                context.study,
                tap_vector,
                spatial.leaves,
                parametric_obbt_cuts=pobbt_cuts,
                artificial_penalty=leaf_artificial_penalty,
                max_wall_seconds=remaining,
                local_parametric_obbt_max_targets=(
                    leaf_local_parametric_obbt_max_targets
                ),
                local_parametric_obbt_wall_fraction=(
                    leaf_local_parametric_obbt_wall_fraction
                ),
            )
            leaf_status = leaf_bundle.status
            leaf_wall = leaf_bundle.wall_seconds
    if spatial.ac_result.status == "INFEASIBLE":
        selected_cut = None
        selected_cut_status = "INFEASIBLE"
        leaf_status = "INFEASIBLE"
    root_leaf = next(
        (leaf for leaf in spatial.leaves if leaf.depth == 0),
        None,
    )
    return _oracle_record(
        context,
        tap_vector,
        method,
        spatial.lower_bound,
        spatial.upper_bound,
        spatial.status,
        spatial.solved_nodes,
        spatial.coverage.status,
        dual_leaf_nodes,
        spatial.obbt_problem_count,
        spatial.cycle_cut_count,
        spatial.edge_minor_cut_count,
        spatial.angle_envelope_count,
        spatial.parametric_obbt_cut_count,
        len(spatial.traces),
        spatial.ac_result.status,
        spatial.ac_result.max_power_balance_residual_mva,
        spatial.ac_result.max_limit_violation,
        obbt_solver_failure_count=spatial.obbt_solver_failure_count,
        obbt_model_build_count=getattr(
            spatial, "obbt_model_build_count", 0
        ),
        obbt_native_reoptimization_count=getattr(
            spatial, "obbt_native_reoptimization_count", 0
        ),
        cycle_sdp_solver_error_count=getattr(
            spatial, "cycle_sdp_solver_error_count", 0
        ),
        cycle_sdp_skipped_cycle_count=getattr(
            spatial, "cycle_sdp_skipped_cycle_count", 0
        ),
        wall_seconds=time.perf_counter() - oracle_start,
        frontier_leaf_count=frontier_leaf_count,
        certified_infeasible_leaf_count=infeasible_leaf_count,
        missing_dual_leaf_count=missing_dual_leaf_count,
        root_node=getattr(spatial, "root_node", None),
        root_obbt_problem_count=getattr(
            spatial, "root_obbt_problem_count", 0
        ),
        root_cycle_cut_count=getattr(spatial, "root_cycle_cut_count", 0),
        root_obbt_solver_failure_count=(
            getattr(spatial, "root_obbt_solver_failure_count", 0)
        ),
        root_obbt_model_build_count=getattr(
            spatial, "root_obbt_model_build_count", 0
        ),
        root_obbt_native_reoptimization_count=getattr(
            spatial, "root_obbt_native_reoptimization_count", 0
        ),
        kocuk_solver_attempt_count=getattr(
            spatial, "kocuk_solver_attempt_count", 0
        ),
        kocuk_solver_recovered_solve_count=getattr(
            spatial, "kocuk_solver_recovered_solve_count", 0
        ),
        kocuk_solver_exhausted_recovery_count=getattr(
            spatial, "kocuk_solver_exhausted_recovery_count", 0
        ),
        root_cycle_sdp_solver_error_count=getattr(
            spatial, "root_cycle_sdp_solver_error_count", 0
        ),
        root_cycle_sdp_skipped_cycle_count=getattr(
            spatial, "root_cycle_sdp_skipped_cycle_count", 0
        ),
        root_cycle_sdp_cuts=(
            () if root_leaf is None else root_leaf.cycle_sdp_cuts
        ),
        root_phase_wall_seconds=getattr(
            spatial, "root_phase_wall_seconds", 0.0
        ),
        branch_phase_wall_seconds=getattr(
            spatial, "branch_phase_wall_seconds", 0.0
        ),
        continuation_wall_fraction=getattr(
            spatial, "continuation_wall_fraction", None
        ),
        continuation_budget_reached=getattr(
            spatial, "continuation_budget_reached", False
        ),
        selected_perspective_cut=selected_cut,
        selected_perspective_cut_status=selected_cut_status,
        selected_perspective_cut_wall_seconds=selected_cut_wall,
        leaf_parametric_bundle=leaf_bundle,
        leaf_parametric_status=leaf_status,
        leaf_parametric_wall_seconds=leaf_wall,
    )
def _solve_branching_certificate_oracle(
    context,
    tap_vector,
    method,
    max_spatial_nodes,
    oracle_ac_time_limit_seconds,
    *,
    max_wall_seconds=None,
    ac_solver_threads=1,
    obbt_solver_name="CLARABEL",
    obbt_solver_threads=1,
    relative_gap_tolerance=1e-6,
    use_leaf_parametric_cuts=False,
    leaf_parametric_wall_fraction=0.4,
    leaf_artificial_penalty=1e6,
    leaf_local_parametric_obbt_max_targets=0,
    leaf_local_parametric_obbt_wall_fraction=0.4,
    ac_objective_ceiling=None,
    ac_warm_start=None,
):
    oracle_start = time.perf_counter()
    ac_solve_options = MatpowerACOPFSolveOptions(
        feasibility_focus=True,
        objective_ceiling=ac_objective_ceiling,
        solution_limit=1,
        threads=ac_solver_threads,
    )
    pobbt_cuts: tuple[ParametricOBBTCut, ...] = (
        context.pobbt.cuts if context.pobbt is not None else ()
    )
    spatial_wall_seconds = (
        max_wall_seconds
        if not use_leaf_parametric_cuts or max_wall_seconds is None
        else max(
            1e-9,
            (1.0 - leaf_parametric_wall_fraction) * max_wall_seconds,
        )
    )
    spatial = solve_matpower_fixed_tap_spatial_bnb(
        context.study,
        tap_vector,
        root_bounds=build_matpower_root_bounds(context.study),
        relative_gap_tolerance=relative_gap_tolerance,
        angle_tolerance=1e-12,
        max_nodes=max(3, max_spatial_nodes or 3),
        min_solved_nodes=3,
        use_kocuk_callback_policy=True,
        ac_time_limit_seconds=oracle_ac_time_limit_seconds,
        max_wall_seconds=spatial_wall_seconds,
        obbt_solver_name=obbt_solver_name,
        obbt_solver_threads=obbt_solver_threads,
        parametric_obbt_cuts=pobbt_cuts,
        ac_solve_options=ac_solve_options,
        ac_warm_start=ac_warm_start,
    )
    frontier_nodes = tuple(leaf.node for leaf in spatial.leaves)
    dual_leaf_nodes = _dual_backed_nodes(frontier_nodes)
    frontier_leaf_count, infeasible_leaf_count, missing_dual_leaf_count = (
        _frontier_certificate_counts(frontier_nodes, dual_leaf_nodes)
    )
    leaf_bundle = None
    leaf_status = "NOT_ATTEMPTED"
    leaf_wall = 0.0
    if use_leaf_parametric_cuts and spatial.ac_result.status != "INFEASIBLE":
        remaining = (
            None
            if max_wall_seconds is None
            else max_wall_seconds - (time.perf_counter() - oracle_start)
        )
        if remaining is not None and remaining <= 0.0:
            leaf_status = "TIME_LIMIT"
        else:
            leaf_bundle = solve_matpower_leaf_parametric_bundle(
                context.study,
                tap_vector,
                spatial.leaves,
                parametric_obbt_cuts=pobbt_cuts,
                artificial_penalty=leaf_artificial_penalty,
                max_wall_seconds=remaining,
                local_parametric_obbt_max_targets=(
                    leaf_local_parametric_obbt_max_targets
                ),
                local_parametric_obbt_wall_fraction=(
                    leaf_local_parametric_obbt_wall_fraction
                ),
            )
            leaf_status = leaf_bundle.status
            leaf_wall = leaf_bundle.wall_seconds
    elif spatial.ac_result.status == "INFEASIBLE":
        leaf_status = "INFEASIBLE"
    return _oracle_record(
        context,
        tap_vector,
        method,
        spatial.lower_bound,
        spatial.upper_bound,
        spatial.status,
        spatial.solved_nodes,
        spatial.coverage.status,
        dual_leaf_nodes,
        spatial.obbt_problem_count,
        spatial.cycle_cut_count,
        spatial.edge_minor_cut_count,
        spatial.angle_envelope_count,
        spatial.parametric_obbt_cut_count,
        len(spatial.traces),
        spatial.ac_result.status,
        spatial.ac_result.max_power_balance_residual_mva,
        spatial.ac_result.max_limit_violation,
        obbt_solver_failure_count=spatial.obbt_solver_failure_count,
        obbt_model_build_count=getattr(
            spatial, "obbt_model_build_count", 0
        ),
        obbt_native_reoptimization_count=getattr(
            spatial, "obbt_native_reoptimization_count", 0
        ),
        cycle_sdp_solver_error_count=getattr(
            spatial, "cycle_sdp_solver_error_count", 0
        ),
        cycle_sdp_skipped_cycle_count=getattr(
            spatial, "cycle_sdp_skipped_cycle_count", 0
        ),
        wall_seconds=time.perf_counter() - oracle_start,
        frontier_leaf_count=frontier_leaf_count,
        certified_infeasible_leaf_count=infeasible_leaf_count,
        missing_dual_leaf_count=missing_dual_leaf_count,
        root_node=getattr(spatial, "root_node", None),
        root_obbt_problem_count=getattr(
            spatial, "root_obbt_problem_count", 0
        ),
        root_cycle_cut_count=getattr(spatial, "root_cycle_cut_count", 0),
        root_obbt_solver_failure_count=(
            getattr(spatial, "root_obbt_solver_failure_count", 0)
        ),
        root_obbt_model_build_count=getattr(
            spatial, "root_obbt_model_build_count", 0
        ),
        root_obbt_native_reoptimization_count=getattr(
            spatial, "root_obbt_native_reoptimization_count", 0
        ),
        kocuk_solver_attempt_count=getattr(
            spatial, "kocuk_solver_attempt_count", 0
        ),
        kocuk_solver_recovered_solve_count=getattr(
            spatial, "kocuk_solver_recovered_solve_count", 0
        ),
        kocuk_solver_exhausted_recovery_count=getattr(
            spatial, "kocuk_solver_exhausted_recovery_count", 0
        ),
        root_cycle_sdp_solver_error_count=getattr(
            spatial, "root_cycle_sdp_solver_error_count", 0
        ),
        root_cycle_sdp_skipped_cycle_count=getattr(
            spatial, "root_cycle_sdp_skipped_cycle_count", 0
        ),
        root_phase_wall_seconds=getattr(
            spatial, "root_phase_wall_seconds", 0.0
        ),
        branch_phase_wall_seconds=getattr(
            spatial, "branch_phase_wall_seconds", 0.0
        ),
        leaf_parametric_bundle=leaf_bundle,
        leaf_parametric_status=leaf_status,
        leaf_parametric_wall_seconds=leaf_wall,
    )
def _oracle_record(
    context,
    tap_vector,
    method,
    lower,
    upper,
    status,
    nodes,
    coverage,
    leaf_nodes,
    obbt_count,
    cycle_count,
    edge_count,
    angle_count,
    pobbt_count,
    spatial_branch_count,
    ac_status,
    ac_balance_residual,
    ac_limit_violation,
    obbt_solver_failure_count=0,
    obbt_model_build_count=0,
    obbt_native_reoptimization_count=0,
    wall_seconds=0.0,
    worker_error=None,
    frontier_leaf_count=None,
    certified_infeasible_leaf_count=0,
    missing_dual_leaf_count=None,
    root_node=None,
    root_obbt_problem_count=0,
    root_cycle_cut_count=0,
    root_obbt_solver_failure_count=0,
    root_obbt_model_build_count=0,
    root_obbt_native_reoptimization_count=0,
    root_phase_wall_seconds=0.0,
    branch_phase_wall_seconds=0.0,
    continuation_wall_fraction=None,
    continuation_budget_reached=False,
    cycle_sdp_solver_error_count=0,
    cycle_sdp_skipped_cycle_count=0,
    root_cycle_sdp_solver_error_count=0,
    root_cycle_sdp_skipped_cycle_count=0,
    root_cycle_sdp_cuts=(),
    selected_perspective_cut=None,
    selected_perspective_cut_status="NOT_ATTEMPTED",
    selected_perspective_cut_wall_seconds=0.0,
    leaf_parametric_bundle=None,
    leaf_parametric_status="NOT_ATTEMPTED",
    leaf_parametric_wall_seconds=0.0,
    kocuk_solver_attempt_count=0,
    kocuk_solver_recovered_solve_count=0,
    kocuk_solver_exhausted_recovery_count=0,
):
    resolved_frontier_leaf_count = (
        len(leaf_nodes)
        if frontier_leaf_count is None
        else int(frontier_leaf_count)
    )
    resolved_missing_dual_leaf_count = (
        resolved_frontier_leaf_count
        - len(leaf_nodes)
        - int(certified_infeasible_leaf_count)
        if missing_dual_leaf_count is None
        else int(missing_dual_leaf_count)
    )
    if (
        resolved_frontier_leaf_count < 0
        or certified_infeasible_leaf_count < 0
        or resolved_missing_dual_leaf_count < 0
        or len(leaf_nodes)
        + int(certified_infeasible_leaf_count)
        + resolved_missing_dual_leaf_count
        != resolved_frontier_leaf_count
    ):
        raise ValueError("scenario oracle leaf certificate counts are inconsistent")
    return MatpowerLuoOracle(
        scenario_name=context.name,
        load_multiplier=context.load_multiplier,
        tap_vector=tuple(tap_vector),
        method=method,
        lower_bound=lower,
        upper_bound=upper,
        spatial_status=status,
        spatial_nodes=nodes,
        spatial_branch_count=spatial_branch_count,
        leaf_count=len(leaf_nodes),
        coverage_status=coverage,
        raw_dual_row_count=sum(node.constraint_inventory_count for node in leaf_nodes),
        missing_dual_row_count=sum(node.missing_dual_constraint_count for node in leaf_nodes),
        max_dual_objective_gap=max((node.dual_objective_gap for node in leaf_nodes), default=inf),
        obbt_problem_count=obbt_count,
        cycle_cut_count=cycle_count,
        edge_minor_cut_count=edge_count,
        angle_envelope_count=angle_count,
        parametric_obbt_cut_count=pobbt_count,
        ac_balance_residual=ac_balance_residual,
        ac_limit_violation=ac_limit_violation,
        leaf_nodes=leaf_nodes,
        obbt_solver_failure_count=obbt_solver_failure_count,
        obbt_model_build_count=obbt_model_build_count,
        obbt_native_reoptimization_count=obbt_native_reoptimization_count,
        ac_status=ac_status,
        wall_seconds=wall_seconds,
        worker_error=worker_error,
        frontier_leaf_count=resolved_frontier_leaf_count,
        certified_infeasible_leaf_count=int(certified_infeasible_leaf_count),
        missing_dual_leaf_count=resolved_missing_dual_leaf_count,
        root_node=root_node,
        root_obbt_problem_count=root_obbt_problem_count,
        root_cycle_cut_count=root_cycle_cut_count,
        root_obbt_solver_failure_count=root_obbt_solver_failure_count,
        root_obbt_model_build_count=root_obbt_model_build_count,
        root_obbt_native_reoptimization_count=(
            root_obbt_native_reoptimization_count
        ),
        cycle_sdp_solver_error_count=cycle_sdp_solver_error_count,
        cycle_sdp_skipped_cycle_count=cycle_sdp_skipped_cycle_count,
        root_cycle_sdp_solver_error_count=root_cycle_sdp_solver_error_count,
        root_cycle_sdp_skipped_cycle_count=root_cycle_sdp_skipped_cycle_count,
        root_cycle_sdp_cuts=tuple(root_cycle_sdp_cuts),
        root_phase_wall_seconds=root_phase_wall_seconds,
        branch_phase_wall_seconds=branch_phase_wall_seconds,
        continuation_wall_fraction=continuation_wall_fraction,
        continuation_budget_reached=continuation_budget_reached,
        selected_perspective_cut=selected_perspective_cut,
        selected_perspective_cut_status=selected_perspective_cut_status,
        selected_perspective_cut_wall_seconds=(
            selected_perspective_cut_wall_seconds
        ),
        leaf_parametric_bundle=leaf_parametric_bundle,
        leaf_parametric_status=leaf_parametric_status,
        leaf_parametric_wall_seconds=leaf_parametric_wall_seconds,
        kocuk_solver_attempt_count=kocuk_solver_attempt_count,
        kocuk_solver_recovered_solve_count=(
            kocuk_solver_recovered_solve_count
        ),
        kocuk_solver_exhausted_recovery_count=(
            kocuk_solver_exhausted_recovery_count
        ),
    )


def _root_only_oracle_view(
    oracle: MatpowerLuoOracle,
) -> MatpowerLuoOracle | None:
    node = oracle.root_node
    if node is None:
        return None
    dual_nodes = _dual_backed_nodes((node,))
    frontier_count, infeasible_count, missing_count = (
        _frontier_certificate_counts((node,), dual_nodes)
    )
    return replace(
        oracle,
        lower_bound=node.lower_bound,
        spatial_status="ROOT_FIRST_SOCP",
        spatial_nodes=1,
        spatial_branch_count=0,
        leaf_count=len(dual_nodes),
        coverage_status="PASS",
        raw_dual_row_count=sum(
            leaf.constraint_inventory_count for leaf in dual_nodes
        ),
        missing_dual_row_count=sum(
            leaf.missing_dual_constraint_count for leaf in dual_nodes
        ),
        max_dual_objective_gap=max(
            (leaf.dual_objective_gap for leaf in dual_nodes),
            default=inf,
        ),
        obbt_problem_count=oracle.root_obbt_problem_count,
        cycle_cut_count=oracle.root_cycle_cut_count,
        edge_minor_cut_count=node.edge_minor_cut_count,
        angle_envelope_count=node.angle_envelope_count,
        parametric_obbt_cut_count=node.parametric_obbt_cut_count,
        leaf_nodes=dual_nodes,
        obbt_solver_failure_count=oracle.root_obbt_solver_failure_count,
        obbt_model_build_count=oracle.root_obbt_model_build_count,
        obbt_native_reoptimization_count=(
            oracle.root_obbt_native_reoptimization_count
        ),
        cycle_sdp_solver_error_count=oracle.root_cycle_sdp_solver_error_count,
        cycle_sdp_skipped_cycle_count=oracle.root_cycle_sdp_skipped_cycle_count,
        wall_seconds=oracle.root_phase_wall_seconds,
        frontier_leaf_count=frontier_count,
        certified_infeasible_leaf_count=infeasible_count,
        missing_dual_leaf_count=missing_count,
        branch_phase_wall_seconds=0.0,
        continuation_budget_reached=False,
        leaf_parametric_bundle=None,
        leaf_parametric_status="NOT_APPLICABLE_ROOT_VIEW",
        leaf_parametric_wall_seconds=0.0,
    )


def _dual_backed_nodes(nodes):
    return tuple(
        node
        for node in nodes
        if node.solver_status in SOLVED_STATUSES
        and node.dual_available
        and node.constraint_inventory_count > 0
        and node.missing_dual_constraint_count == 0
        and math.isfinite(node.dual_objective_value)
        and math.isfinite(node.dual_objective_gap)
    )


def _frontier_certificate_counts(nodes, dual_nodes):
    frontier = tuple(nodes)
    dual_backed = tuple(dual_nodes)
    certified_infeasible = sum(
        node.solver_status in CERTIFIED_INFEASIBLE_STATUSES
        for node in frontier
    )
    missing_dual = len(frontier) - len(dual_backed) - certified_infeasible
    if missing_dual < 0:
        raise ValueError("scenario oracle frontier certificate counts are inconsistent")
    return len(frontier), certified_infeasible, missing_dual


def _oracle_supports_cglp(oracle) -> bool:
    if _oracle_has_complete_leaf_parametric_bundle(oracle):
        return (
            oracle.coverage_status == "PASS"
            and oracle.frontier_leaf_count > 0
            and math.isfinite(oracle.lower_bound)
        )
    return (
        oracle.coverage_status == "PASS"
        and oracle.frontier_leaf_count > 0
        and oracle.missing_dual_leaf_count == 0
        and oracle.leaf_count + oracle.certified_infeasible_leaf_count
        == oracle.frontier_leaf_count
        and oracle.raw_dual_row_count > 0
        and oracle.missing_dual_row_count == 0
        and math.isfinite(oracle.lower_bound)
        and math.isfinite(oracle.max_dual_objective_gap)
    )


def _oracle_has_complete_leaf_parametric_bundle(oracle) -> bool:
    bundle = getattr(oracle, "leaf_parametric_bundle", None)
    return (
        bundle is not None
        and getattr(oracle, "leaf_parametric_status", None) == "PASS"
        and bundle.complete
        and bundle.frontier_leaf_count == oracle.frontier_leaf_count
        and len(bundle.cuts) == oracle.frontier_leaf_count
        and math.isfinite(bundle.max_dual_objective_gap)
        and math.isfinite(bundle.max_dual_relative_gap)
        and bundle.dual_audit_pass
        and math.isfinite(bundle.max_selected_closure_gap)
    )


def _uncovered_missing_dual_leaf_count(oracle) -> int:
    """Count raw-dual gaps only when no complete parametric bundle covers them."""
    if _oracle_has_complete_leaf_parametric_bundle(oracle):
        return 0
    return int(oracle.missing_dual_leaf_count)


def _scenario_cglp_supports_master(cglp, oracle, y_current) -> bool:
    cut = cglp.scenario_cut
    leaf_parametric = _oracle_has_complete_leaf_parametric_bundle(oracle)
    if leaf_parametric:
        expected_region_count = oracle.frontier_leaf_count
        expected_node_ids = tuple(
            f"{oracle.scenario_name}_leaf_{record.leaf_id}"
            for record in oracle.leaf_parametric_bundle.cuts
        )
    else:
        expected_region_count = oracle.leaf_count + 1
        expected_leaf_ids = tuple(
            f"{oracle.scenario_name}_leaf_{index}"
            for index in range(oracle.leaf_count)
        )
        complement_ids = {
            f"{oracle.scenario_name}_unvisited_tap_floor",
            f"{oracle.scenario_name}_unvisited_tap_perspective",
        }
        if (
            cut.node_ids[:-1] != expected_leaf_ids
            or cut.node_ids[-1] not in complement_ids
        ):
            return False
    certificate_node_ids = tuple(
        certificate.node_id for certificate in cglp.certificates
    )
    if (
        not cglp.certificates
        or len(cglp.certificates) != expected_region_count
        or cut.leaf_count != expected_region_count
        or len(cut.node_ids) != expected_region_count
        or cut.scenario != oracle.scenario_name
        or (leaf_parametric and cut.node_ids != expected_node_ids)
        or certificate_node_ids != cut.node_ids
        or len(cut.coefficients) != len(y_current)
        or not math.isfinite(cut.constant)
        or not math.isfinite(cut.cglp_objective)
        or any(not math.isfinite(value) for value in cut.coefficients)
        or not math.isfinite(cglp.max_certificate_residual)
        or cglp.max_certificate_residual > 1e-7
        or any(
            not math.isfinite(certificate.max_residual)
            or certificate.max_residual > 1e-7
            or any(
                not math.isfinite(value)
                for value in (
                    certificate.sigma_multipliers
                    + certificate.gamma_multipliers
                )
            )
            for certificate in cglp.certificates
        )
    ):
        return False
    cut_value = cut.value(y_current)
    tolerance = 1e-7 * max(1.0, abs(oracle.lower_bound), abs(cut_value))
    valid = (
        math.isfinite(cut_value)
        and abs(cut.cglp_objective - cut_value) <= tolerance
        and cut_value <= oracle.lower_bound + tolerance
    )
    if not valid or not leaf_parametric:
        return valid
    closure_tolerance = max(
        LEAF_CGLP_SELECTED_ABSOLUTE_TOLERANCE,
        LEAF_CGLP_SELECTED_RELATIVE_TOLERANCE
        * max(1.0, abs(oracle.lower_bound), abs(cut_value)),
    )
    return oracle.lower_bound - cut_value <= closure_tolerance


def _selected_perspective_complement_node_cut(oracle, layout, tap_vector):
    cut = oracle.selected_perspective_cut
    if (
        cut is None
        or oracle.selected_perspective_cut_status != "PASS"
        or len(cut.coefficients) != layout.width
        or not math.isfinite(oracle.lower_bound)
    ):
        return None
    y_current = layout.encode(tap_vector)
    value = cut.value(y_current)
    tolerance = 1e-5 * max(1.0, abs(value), abs(oracle.lower_bound))
    if (
        cut.solver_status not in SOLVED_STATUSES
        or tuple(cut.anchor) != tuple(float(item) for item in y_current)
        or not math.isfinite(value)
        or not math.isfinite(cut.constant)
        or any(not math.isfinite(item) for item in cut.coefficients)
        or not math.isfinite(cut.dual_objective_gap)
        or cut.dual_objective_gap > 1e-4
        or value > oracle.lower_bound + tolerance
    ):
        return None
    return ScenarioNodeCut(
        leaf_id=f"{oracle.scenario_name}_unvisited_tap_perspective",
        coefficients=cut.coefficients,
        constant=cut.constant,
    )


def _build_scenario_cglp_cut(oracle, layout, tap_vector, floor):
    if _oracle_has_complete_leaf_parametric_bundle(oracle):
        return solve_matpower_leaf_parametric_cglp(
            scenario=oracle.scenario_name,
            y_current=layout.encode(tap_vector),
            block_sizes=layout.block_sizes,
            bundle=oracle.leaf_parametric_bundle,
        )
    zero = tuple(0.0 for _ in range(layout.width))
    complement = _selected_perspective_complement_node_cut(
        oracle,
        layout,
        tap_vector,
    )
    if complement is None:
        complement = ScenarioNodeCut(
            leaf_id=f"{oracle.scenario_name}_unvisited_tap_floor",
            coefficients=zero,
            constant=floor,
        )
    node_cuts = tuple(
        ScenarioNodeCut(
            leaf_id=f"{oracle.scenario_name}_leaf_{index}",
            coefficients=zero,
            constant=node.dual_objective_value - node.dual_objective_gap - 1e-5,
        )
        for index, node in enumerate(oracle.leaf_nodes)
    ) + (complement,)
    selected_indices = layout.selected_indices(tap_vector)
    regions = tuple(
        fixed_product_selector_region(layout.block_sizes, selected_indices)
        for _node in oracle.leaf_nodes
    ) + (
        product_selector_complement_region(
            layout.block_sizes,
            selected_indices,
        ),
    )
    return solve_matpower_local_cglp(
        scenario=oracle.scenario_name,
        y_current=layout.encode(tap_vector),
        node_cuts=node_cuts,
        node_regions=regions,
    )
