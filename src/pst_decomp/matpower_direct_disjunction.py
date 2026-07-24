from __future__ import annotations

import multiprocessing
import math
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from typing import Literal, Sequence

import cvxpy as cp
import numpy as np

from .luo_mehrotra_decomposition import solve_worst_case_distribution
from .matpower_acopf import (
    MatpowerACOPFSolveOptions,
    MatpowerACOPFResult,
    build_unsolved_matpower_acopf_result,
    solve_fixed_tap_acopf,
)
from .matpower_bounds import build_matpower_root_bounds
from .matpower_luo_support import (
    ambiguity_support_indices,
    normalise_total_variation_radius,
)
from .matpower_network import MatpowerPSTCase
from .matpower_perspective import (
    build_matpower_direct_disjunction_model,
    build_matpower_multiscenario_direct_disjunction_model,
)
from .parametric_obbt import ParametricOBBTCut
from .matpower_uncertainty import (
    MatpowerLoadScenarioSet,
    resolve_matpower_load_scenarios,
)


_ADMISSIBLE_INCUMBENT_STATUSES = frozenset({
    "optimal",
    "optimal_inaccurate",
    "user_limit",
})
DirectACParallelBackend = Literal["auto", "sequential", "spawn_process"]


@dataclass(frozen=True)
class MatpowerDirectDisjunctionResult:
    status: str
    solver_name: str
    solver_status: str
    selected_tap_vector: tuple[int, ...]
    selector_values: tuple[float, ...]
    selector_integrality_residual: float
    selector_encoding: str
    selector_binary_count: int
    cartesian_tap_vector_count: int
    active_path_materialized_tap_vectors: bool
    lower_bound: float
    misocp_objective: float
    ac_upper_bound: float
    relative_gap: float
    model_solve_count: int
    ac_oracle_calls: int
    scenario_count: int
    scenario_names: tuple[str, ...]
    scenario_load_multipliers: tuple[float, ...]
    nominal_probabilities: tuple[float, ...]
    total_variation_radius: float
    scenario_misocp_objectives: tuple[float, ...]
    final_worst_case_probabilities: tuple[float, ...]
    parametric_obbt_cut_count: int
    active_path_uses_exhaustive_truth: bool
    misocp_runtime_seconds: float
    runtime_seconds: float
    ac_result: MatpowerACOPFResult
    ac_results: tuple[MatpowerACOPFResult, ...]
    scenario_definition_kind: str = "uniform_scalar"
    scenario_set_fingerprint: str | None = None
    misocp_solver_threads: int = 1
    ac_parallel_workers_requested: int = 1
    ac_parallel_workers_effective: int = 1
    ac_parallel_backend: str = "sequential"
    ac_solver_threads_per_worker: int = 1
    ac_recovery_batch_wall_seconds: float = 0.0
    ac_recovery_work_seconds: float = 0.0
    ac_recovery_concurrency_ratio: float = 1.0
    ac_parallel_worker_failure_count: int = 0


@dataclass(frozen=True)
class _DirectACRecoveryTask:
    study: MatpowerPSTCase
    selected_tap: tuple[int, ...]
    relative_gap_tolerance: float
    wall_deadline: float
    solver_threads: int


@dataclass(frozen=True)
class _DirectACRecoveryRecord:
    result: MatpowerACOPFResult
    wall_seconds: float
    solver_called: bool
    worker_error: str | None = None


@dataclass(frozen=True)
class _DirectACRecoveryBatch:
    results: tuple[MatpowerACOPFResult, ...]
    oracle_calls: int
    wall_seconds: float
    work_seconds: float
    workers_requested: int
    workers_effective: int
    backend: str
    solver_threads_per_worker: int
    worker_failure_count: int


def solve_matpower_direct_disjunction(
    study: MatpowerPSTCase,
    *,
    ac_time_limit_seconds: float,
    time_limit_seconds: float = 300.0,
    solver_log_path: str | None = None,
    best_bound_stop: float | None = None,
    numeric_focus: int | None = None,
    misocp_solver_threads: int = 1,
    ac_parallel_workers: int = 1,
    ac_parallel_backend: DirectACParallelBackend = "auto",
    ac_solver_threads_per_worker: int = 1,
    relative_gap_tolerance: float = 1e-6,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    scenario_load_multipliers: Sequence[float] = (1.0,),
    nominal_probabilities: Sequence[float] | None = None,
    load_scenario_set: MatpowerLoadScenarioSet | None = None,
    total_variation_radius: float = 0.0,
    scenario_parametric_obbt_cuts: Sequence[
        Sequence[ParametricOBBTCut]
    ] | None = None,
) -> MatpowerDirectDisjunctionResult:
    misocp_time_limit = float(time_limit_seconds)
    if not math.isfinite(misocp_time_limit) or misocp_time_limit <= 0.0:
        raise ValueError("direct-disjunction time limit must be positive")
    effective_ac_time_limit = float(ac_time_limit_seconds)
    if (
        not math.isfinite(effective_ac_time_limit)
        or effective_ac_time_limit <= 0.0
    ):
        raise ValueError(
            "direct-disjunction AC recovery time limit must be positive"
        )
    if relative_gap_tolerance < 0.0:
        raise ValueError("direct-disjunction gap tolerance must be nonnegative")
    if solver_log_path is not None and (
        not isinstance(solver_log_path, str)
        or not solver_log_path.strip()
    ):
        raise ValueError(
            "direct-disjunction solver log path must be a nonempty string"
        )
    if best_bound_stop is not None and (
        isinstance(best_bound_stop, bool)
        or not isinstance(best_bound_stop, (int, float))
        or not math.isfinite(float(best_bound_stop))
    ):
        raise ValueError(
            "direct-disjunction best-bound stop must be finite"
        )
    if numeric_focus is not None and (
        isinstance(numeric_focus, bool)
        or not isinstance(numeric_focus, int)
        or numeric_focus not in range(4)
    ):
        raise ValueError(
            "direct-disjunction numeric focus must be an integer from 0 to 3"
        )
    misocp_threads = _normalise_positive_integer(
        misocp_solver_threads,
        label="direct-disjunction MISOCP solver threads",
    )
    ac_workers = _normalise_positive_integer(
        ac_parallel_workers,
        label="direct-disjunction AC parallel workers",
    )
    ac_threads = _normalise_positive_integer(
        ac_solver_threads_per_worker,
        label="direct-disjunction AC solver threads per worker",
    )
    ac_backend = _normalise_parallel_backend(
        ac_parallel_backend,
        ac_workers,
        label="direct-disjunction AC parallel backend",
    )
    if "GUROBI" not in cp.installed_solvers():
        raise ValueError("GUROBI is required for the direct finite-disjunction MISOCP")
    resolved_scenarios = resolve_matpower_load_scenarios(
        study,
        scenario_load_multipliers=scenario_load_multipliers,
        nominal_probabilities=nominal_probabilities,
        load_scenario_set=load_scenario_set,
    )
    declared_multipliers = resolved_scenarios.aggregate_load_multipliers
    declared_nominal = resolved_scenarios.nominal_probabilities
    radius = normalise_total_variation_radius(total_variation_radius)
    scenario_indices = ambiguity_support_indices(declared_nominal, radius)
    active_multipliers = tuple(
        declared_multipliers[index] for index in scenario_indices
    )
    active_nominal_mass = sum(declared_nominal[index] for index in scenario_indices)
    active_nominal = tuple(
        declared_nominal[index] / active_nominal_mass
        for index in scenario_indices
    )
    scenario_studies = tuple(
        resolved_scenarios.studies[index] for index in scenario_indices
    )
    cut_groups = _normalise_scenario_cut_groups(
        declared_scenario_count=len(declared_multipliers),
        active_scenario_indices=scenario_indices,
        legacy_cuts=tuple(parametric_obbt_cuts),
        scenario_cuts=scenario_parametric_obbt_cuts,
    )
    scenario_names = tuple(
        resolved_scenarios.scenario_names[index]
        for index in scenario_indices
    )
    start = time.perf_counter()
    model = (
        build_matpower_direct_disjunction_model(
            scenario_studies[0],
            bounds=build_matpower_root_bounds(scenario_studies[0]),
            parametric_obbt_cuts=cut_groups[0],
        )
        if len(scenario_studies) == 1
        else build_matpower_multiscenario_direct_disjunction_model(
            scenario_studies,
            nominal_probabilities=active_nominal,
            total_variation_radius=radius,
            bounds_by_scenario=tuple(
                build_matpower_root_bounds(scenario_study)
                for scenario_study in scenario_studies
            ),
            parametric_obbt_cuts_by_scenario=cut_groups,
        )
    )
    solve_start = time.perf_counter()
    solve_options = {
        "TimeLimit": misocp_time_limit,
        "MIPGap": float(relative_gap_tolerance),
        "FeasibilityTol": 1e-8,
        "IntFeasTol": 1e-8,
        "OptimalityTol": 1e-8,
        "MIQCPMethod": 1,
        "MIPFocus": 1,
        "Presolve": 2,
        "Threads": misocp_threads,
        "OutputFlag": 1 if solver_log_path is not None else 0,
    }
    if solver_log_path is not None:
        solve_options.update({
            "LogFile": solver_log_path,
            "LogToConsole": 0,
        })
    if best_bound_stop is not None:
        solve_options["BestBdStop"] = float(best_bound_stop)
    if numeric_focus is not None:
        solve_options["NumericFocus"] = numeric_focus
    model.problem.solve(
        solver="GUROBI",
        verbose=False,
        **solve_options,
    )
    solve_wall = time.perf_counter() - solve_start
    layout = study.selector_layout
    raw_selector = _incumbent_selector_value(model.problem, model.selector)
    selector = _selector_values(raw_selector, layout.width)
    selected_tap = layout.decode(selector)
    ac_batch = _recover_scenario_ac_batch(
        scenario_studies,
        selected_tap,
        total_time_limit_seconds=effective_ac_time_limit,
        relative_gap_tolerance=relative_gap_tolerance,
        parallel_workers=ac_workers,
        parallel_backend=ac_backend,
        solver_threads_per_worker=ac_threads,
    )
    scenario_misocp_objectives = _scenario_objective_values(model)
    return _build_result(
        model,
        layout,
        selector,
        selected_tap,
        ac_batch.results,
        ac_batch.oracle_calls,
        scenario_names,
        active_multipliers,
        active_nominal,
        radius,
        scenario_misocp_objectives,
        resolved_scenarios.definition_kind,
        resolved_scenarios.scenario_set_fingerprint,
        solve_wall,
        time.perf_counter() - start,
        misocp_threads,
        ac_batch,
    )


def _incumbent_selector_value(problem: cp.Problem, selector_variable):
    status = str(problem.status)
    if status not in _ADMISSIBLE_INCUMBENT_STATUSES:
        raise ValueError(
            "direct finite-disjunction MISOCP has no admissible incumbent; "
            f"solver status={status}"
        )
    try:
        objective = float(problem.value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "direct finite-disjunction MISOCP incumbent objective is invalid; "
            f"solver status={status}"
        ) from exc
    if not math.isfinite(objective):
        raise ValueError(
            "direct finite-disjunction MISOCP incumbent objective is nonfinite; "
            f"solver status={status}"
        )
    raw_selector = selector_variable.value
    if raw_selector is None:
        raise ValueError(
            "direct finite-disjunction MISOCP returned no incumbent selector; "
            f"solver status={status}"
        )
    return raw_selector


def _selector_values(raw_values, expected_width: int) -> tuple[float, ...]:
    if raw_values is None:
        raise ValueError("direct finite-disjunction MISOCP returned no selector")
    values = tuple(float(value) for value in np.asarray(raw_values).ravel())
    if len(values) != expected_width or any(not math.isfinite(value) for value in values):
        raise ValueError("direct finite-disjunction selector is invalid")
    return values


def _solver_lower_bound(problem: cp.Problem) -> float:
    if problem.value is None or not math.isfinite(float(problem.value)):
        raise ValueError(f"direct finite-disjunction MISOCP failed: {problem.status}")
    extra = problem.solver_stats.extra_stats
    candidate = getattr(extra, "ObjBound", problem.value)
    return float(min(float(candidate), float(problem.value)))


def _normalise_scenario_cut_groups(
    *,
    declared_scenario_count: int,
    active_scenario_indices: tuple[int, ...],
    legacy_cuts: tuple[ParametricOBBTCut, ...],
    scenario_cuts: Sequence[Sequence[ParametricOBBTCut]] | None,
) -> tuple[tuple[ParametricOBBTCut, ...], ...]:
    if scenario_cuts is not None and legacy_cuts:
        raise ValueError(
            "legacy and scenario-specific pOBBT cuts cannot be combined"
        )
    if scenario_cuts is None:
        if declared_scenario_count != 1 and legacy_cuts:
            raise ValueError(
                "multi-scenario direct pOBBT cuts must be scenario specific"
            )
        declared_groups = (
            (legacy_cuts,)
            if declared_scenario_count == 1
            else tuple(() for _ in range(declared_scenario_count))
        )
    else:
        declared_groups = tuple(tuple(group) for group in scenario_cuts)
        if len(declared_groups) != declared_scenario_count:
            raise ValueError(
                "scenario-specific pOBBT cuts must match the declared scenarios"
            )
    return tuple(declared_groups[index] for index in active_scenario_indices)


def _scenario_objective_values(model) -> tuple[float, ...]:
    expressions = getattr(model, "scenario_objectives", None)
    if expressions is None:
        return (float(model.problem.value),)
    try:
        values = tuple(float(expression.value) for expression in expressions)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "direct finite-disjunction scenario objectives are invalid"
        ) from exc
    if any(not math.isfinite(value) for value in values):
        raise ValueError(
            "direct finite-disjunction scenario objectives are nonfinite"
        )
    return values


def _normalise_positive_integer(value, *, label):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{label} must be a positive integer")
    return value


def _normalise_parallel_backend(value, workers, *, label):
    if value not in {"auto", "sequential", "spawn_process"}:
        raise ValueError(
            f"{label} must be auto, sequential, or spawn_process"
        )
    if workers == 1:
        return "sequential"
    if value == "sequential":
        raise ValueError(f"{label} sequential mode requires exactly one worker")
    return "spawn_process"


def _execute_direct_ac_recovery_task(task):
    task_start = time.perf_counter()
    remaining = task.wall_deadline - task_start
    if remaining <= 0.0:
        return _expired_direct_ac_record(task)
    result = solve_fixed_tap_acopf(
        task.study,
        task.selected_tap,
        time_limit_seconds=remaining,
        relative_gap_tolerance=task.relative_gap_tolerance,
        solve_options=MatpowerACOPFSolveOptions(threads=task.solver_threads),
    )
    return _DirectACRecoveryRecord(
        result=result,
        wall_seconds=time.perf_counter() - task_start,
        solver_called=True,
    )


def _expired_direct_ac_record(task):
    return _DirectACRecoveryRecord(
        result=build_unsolved_matpower_acopf_result(
            task.study,
            task.selected_tap,
        ),
        wall_seconds=0.0,
        solver_called=False,
    )


def _recover_scenario_ac_batch(
    scenario_studies: tuple[MatpowerPSTCase, ...],
    selected_tap: tuple[int, ...],
    *,
    total_time_limit_seconds: float,
    relative_gap_tolerance: float,
    parallel_workers: int,
    parallel_backend: DirectACParallelBackend,
    solver_threads_per_worker: int,
) -> _DirectACRecoveryBatch:
    studies = tuple(scenario_studies)
    if not studies:
        raise ValueError("direct-disjunction AC recovery requires scenarios")
    try:
        wall_limit = float(total_time_limit_seconds)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "direct-disjunction AC recovery time limit must be positive"
        ) from exc
    if not math.isfinite(wall_limit) or wall_limit <= 0.0:
        raise ValueError(
            "direct-disjunction AC recovery time limit must be positive"
        )
    workers = _normalise_positive_integer(
        parallel_workers,
        label="direct-disjunction AC parallel workers",
    )
    threads = _normalise_positive_integer(
        solver_threads_per_worker,
        label="direct-disjunction AC solver threads per worker",
    )
    backend = _normalise_parallel_backend(
        parallel_backend,
        workers,
        label="direct-disjunction AC parallel backend",
    )
    effective_workers = min(workers, len(studies))
    effective_backend = (
        "sequential" if effective_workers == 1 else backend
    )
    start = time.perf_counter()
    deadline = start + wall_limit
    records: list[_DirectACRecoveryRecord] = []
    pool: ProcessPoolExecutor | None = None
    try:
        for wave_start in range(0, len(studies), effective_workers):
            wave = studies[wave_start:wave_start + effective_workers]
            wave_start_time = time.perf_counter()
            remaining = deadline - wave_start_time
            remaining_waves = math.ceil(
                (len(studies) - wave_start) / effective_workers
            )
            task_wall_seconds = max(0.0, remaining) / remaining_waves
            if task_wall_seconds <= 0.0:
                records.extend(
                    _expired_direct_ac_record(
                        _DirectACRecoveryTask(
                            study=study,
                            selected_tap=selected_tap,
                            relative_gap_tolerance=relative_gap_tolerance,
                            wall_deadline=wave_start_time,
                            solver_threads=threads,
                        )
                    )
                    for study in studies[wave_start:]
                )
                break
            task_deadline = wave_start_time + task_wall_seconds
            tasks = tuple(
                _DirectACRecoveryTask(
                    study=study,
                    selected_tap=selected_tap,
                    relative_gap_tolerance=relative_gap_tolerance,
                    wall_deadline=task_deadline,
                    solver_threads=threads,
                )
                for study in wave
            )
            if effective_backend == "sequential":
                records.extend(
                    _execute_direct_ac_recovery_task(task)
                    for task in tasks
                )
            else:
                if pool is None:
                    pool = ProcessPoolExecutor(
                        max_workers=effective_workers,
                        mp_context=multiprocessing.get_context("spawn"),
                    )
                futures = tuple(
                    pool.submit(_execute_direct_ac_recovery_task, task)
                    for task in tasks
                )
                records.extend(future.result() for future in futures)
    finally:
        if pool is not None:
            pool.shutdown(wait=True, cancel_futures=False)
    wall_seconds = time.perf_counter() - start
    if len(records) != len(studies):
        raise RuntimeError("direct AC recovery returned the wrong scenario width")
    return _DirectACRecoveryBatch(
        results=tuple(record.result for record in records),
        oracle_calls=sum(record.solver_called for record in records),
        wall_seconds=wall_seconds,
        work_seconds=sum(record.wall_seconds for record in records),
        workers_requested=workers,
        workers_effective=effective_workers,
        backend=effective_backend,
        solver_threads_per_worker=threads,
        worker_failure_count=sum(
            record.worker_error is not None for record in records
        ),
    )


def _recover_scenario_ac_results(
    scenario_studies: tuple[MatpowerPSTCase, ...],
    selected_tap: tuple[int, ...],
    *,
    total_time_limit_seconds: float,
    relative_gap_tolerance: float,
    parallel_workers: int = 1,
    parallel_backend: DirectACParallelBackend = "auto",
    solver_threads_per_worker: int = 1,
) -> tuple[tuple[MatpowerACOPFResult, ...], int]:
    batch = _recover_scenario_ac_batch(
        scenario_studies,
        selected_tap,
        total_time_limit_seconds=total_time_limit_seconds,
        relative_gap_tolerance=relative_gap_tolerance,
        parallel_workers=parallel_workers,
        parallel_backend=parallel_backend,
        solver_threads_per_worker=solver_threads_per_worker,
    )
    return batch.results, batch.oracle_calls


def _build_result(
    model,
    layout,
    selector,
    selected_tap,
    ac_results,
    ac_oracle_calls,
    scenario_names,
    scenario_load_multipliers,
    nominal_probabilities,
    total_variation_radius,
    scenario_misocp_objectives,
    scenario_definition_kind,
    scenario_set_fingerprint,
    solve_wall,
    total_wall,
    misocp_solver_threads,
    ac_batch,
):
    objective = float(model.problem.value)
    lower_bound = _solver_lower_bound(model.problem)
    integrality = max(abs(value - round(value)) for value in selector)
    finite_ac = all(math.isfinite(ac.objective) for ac in ac_results)
    final_probabilities = (
        solve_worst_case_distribution(
            tuple(ac.objective for ac in ac_results),
            nominal=nominal_probabilities,
            total_variation_radius=total_variation_radius,
        )
        if finite_ac else ()
    )
    ac_upper_bound = (
        sum(
            probability * ac.objective
            for probability, ac in zip(final_probabilities, ac_results)
        )
        if final_probabilities else float("inf")
    )
    relative_gap = (
        max(0.0, ac_upper_bound - lower_bound)
        / max(abs(ac_upper_bound), 1.0)
        if math.isfinite(ac_upper_bound) else float("inf")
    )
    successful = (
        model.problem.status in {"optimal", "optimal_inaccurate"}
        and integrality <= 1e-7
        and all(ac.status == "OPTIMAL" for ac in ac_results)
        and lower_bound <= ac_upper_bound + 1e-6
        and all(
            ac.max_power_balance_residual_mva <= 1e-6
            and ac.max_limit_violation <= 1e-6
            for ac in ac_results
        )
    )
    return MatpowerDirectDisjunctionResult(
        status="PASS" if successful else "PARTIAL",
        solver_name="GUROBI",
        solver_status=str(model.problem.status),
        selected_tap_vector=tuple(selected_tap),
        selector_values=selector,
        selector_integrality_residual=integrality,
        selector_encoding="factorized_per_pst_one_hot",
        selector_binary_count=layout.width,
        cartesian_tap_vector_count=layout.cartesian_point_count,
        active_path_materialized_tap_vectors=False,
        lower_bound=lower_bound,
        misocp_objective=objective,
        ac_upper_bound=ac_upper_bound,
        relative_gap=relative_gap,
        model_solve_count=1,
        ac_oracle_calls=ac_oracle_calls,
        scenario_count=len(ac_results),
        scenario_names=tuple(scenario_names),
        scenario_load_multipliers=tuple(scenario_load_multipliers),
        nominal_probabilities=tuple(nominal_probabilities),
        total_variation_radius=total_variation_radius,
        scenario_misocp_objectives=tuple(scenario_misocp_objectives),
        final_worst_case_probabilities=final_probabilities,
        parametric_obbt_cut_count=model.parametric_obbt_cut_count,
        active_path_uses_exhaustive_truth=False,
        misocp_runtime_seconds=solve_wall,
        runtime_seconds=total_wall,
        ac_result=ac_results[0],
        ac_results=tuple(ac_results),
        scenario_definition_kind=scenario_definition_kind,
        scenario_set_fingerprint=scenario_set_fingerprint,
        misocp_solver_threads=misocp_solver_threads,
        ac_parallel_workers_requested=ac_batch.workers_requested,
        ac_parallel_workers_effective=ac_batch.workers_effective,
        ac_parallel_backend=ac_batch.backend,
        ac_solver_threads_per_worker=ac_batch.solver_threads_per_worker,
        ac_recovery_batch_wall_seconds=ac_batch.wall_seconds,
        ac_recovery_work_seconds=ac_batch.work_seconds,
        ac_recovery_concurrency_ratio=(
            ac_batch.work_seconds / ac_batch.wall_seconds
            if ac_batch.wall_seconds > 0.0 else 1.0
        ),
        ac_parallel_worker_failure_count=ac_batch.worker_failure_count,
    )
