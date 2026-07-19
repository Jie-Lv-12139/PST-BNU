from __future__ import annotations

import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, replace
from typing import Literal, Sequence

from .luo_mehrotra_decomposition import solve_worst_case_distribution
from .matpower_acopf import (
    MatpowerACOPFResult,
    MatpowerACOPFSolveOptions,
    build_unsolved_matpower_acopf_result,
    solve_fixed_tap_acopf,
)
from .matpower_luo_support import (
    ambiguity_support_indices,
    normalise_load_multipliers,
    normalise_probabilities,
    normalise_total_variation_radius,
)
from .matpower_network import MatpowerPSTCase
from .pglib_truth_audit import (
    BOUND_CERTIFYING_STATUSES,
    FEASIBLE_INCUMBENT_STATUSES,
)


AuditKind = Literal["BASELINE", "TRUTH"]
BudgetPolicy = Literal["SHARED_TOTAL", "PER_TAP_SCENARIO"]
RobustACParallelBackend = Literal["auto", "sequential", "spawn_process"]


@dataclass(frozen=True)
class _RobustACParallelTask:
    study: MatpowerPSTCase
    tap_vector: tuple[int, ...]
    time_limit_seconds: float
    solver_threads: int


@dataclass(frozen=True)
class PGLibRobustACScenarioRow:
    scenario_name: str
    load_multiplier: float
    solver_status: str
    physical_status: str
    upper_bound: float
    lower_bound: float
    gap_percent: float
    runtime_seconds: float
    ac_balance_residual: float
    max_limit_violation: float

    def to_record(self) -> dict[str, object]:
        return {
            key: _finite_or_none(value) if isinstance(value, float) else value
            for key, value in asdict(self).items()
        }


@dataclass(frozen=True)
class PGLibRobustACTapRow:
    tap_vector: tuple[int, ...]
    solver_status: str
    physical_status: str
    upper_bound: float
    lower_bound: float
    gap_percent: float
    upper_worst_case_probabilities: tuple[float, ...]
    lower_worst_case_probabilities: tuple[float, ...]
    runtime_seconds: float
    ac_balance_residual: float
    max_limit_violation: float
    scenario_rows: tuple[PGLibRobustACScenarioRow, ...]

    @property
    def has_valid_domain_bound(self) -> bool:
        return self.solver_status == "ROBUST_INFEASIBLE" or math.isfinite(
            self.lower_bound
        )

    def to_record(self) -> dict[str, object]:
        return {
            "tap_vector": list(self.tap_vector),
            "solver_status": self.solver_status,
            "physical_status": self.physical_status,
            "upper_bound": _finite_or_none(self.upper_bound),
            "lower_bound": _finite_or_none(self.lower_bound),
            "gap_percent": _finite_or_none(self.gap_percent),
            "upper_worst_case_probabilities": list(
                self.upper_worst_case_probabilities
            ),
            "lower_worst_case_probabilities": list(
                self.lower_worst_case_probabilities
            ),
            "runtime_seconds": self.runtime_seconds,
            "ac_balance_residual": _finite_or_none(
                self.ac_balance_residual
            ),
            "max_limit_violation": _finite_or_none(self.max_limit_violation),
            "scenario_rows": [row.to_record() for row in self.scenario_rows],
        }


@dataclass(frozen=True)
class PGLibRobustACAudit:
    status: str
    audit_kind: AuditKind
    scenario_names: tuple[str, ...]
    scenario_load_multipliers: tuple[float, ...]
    nominal_probabilities: tuple[float, ...]
    total_variation_radius: float
    best_feasible_tap_vector: tuple[int, ...] | None
    certified_truth_tap_vector: tuple[int, ...] | None
    certified_truth_objective: float | None
    upper_bound: float
    lower_bound: float
    relative_gap: float
    gap_percent: float
    global_gap_tolerance: float
    physical_tolerance: float
    tap_separation_tolerance: float
    wall_seconds: float
    ac_oracle_calls: int
    budget_policy: BudgetPolicy
    termination_reason: str
    tap_rows: tuple[PGLibRobustACTapRow, ...]
    results_by_tap: tuple[tuple[MatpowerACOPFResult, ...], ...] = ()
    parallel_workers_requested: int = 1
    parallel_workers_effective: int = 1
    parallel_backend: str = "sequential"
    solver_threads_per_worker: int = 1
    work_seconds: float = 0.0

    @property
    def coverage_status(self) -> str:
        return (
            "COMPLETE"
            if all(row.has_valid_domain_bound for row in self.tap_rows)
            else "INCOMPLETE"
        )

    @property
    def objective_gap_closed(self) -> bool:
        return (
            self.best_feasible_tap_vector is not None
            and self.coverage_status == "COMPLETE"
            and self.relative_gap <= self.global_gap_tolerance
        )

    @property
    def surviving_tap_vectors(self) -> tuple[tuple[int, ...], ...]:
        if (
            self.best_feasible_tap_vector is None
            or not math.isfinite(self.upper_bound)
        ):
            return tuple(
                row.tap_vector
                for row in self.tap_rows
                if row.solver_status != "ROBUST_INFEASIBLE"
            )
        cutoff = self.upper_bound + self.tap_separation_tolerance
        return tuple(
            row.tap_vector
            for row in self.tap_rows
            if row.tap_vector == self.best_feasible_tap_vector
            or not row.has_valid_domain_bound
            or (
                row.solver_status != "ROBUST_INFEASIBLE"
                and row.lower_bound <= cutoff
            )
        )

    @property
    def eliminated_tap_vectors(self) -> tuple[tuple[int, ...], ...]:
        surviving = frozenset(self.surviving_tap_vectors)
        return tuple(
            row.tap_vector
            for row in self.tap_rows
            if row.tap_vector not in surviving
        )

    @property
    def tap_identity_certified(self) -> bool:
        return (
            self.audit_kind == "TRUTH"
            and self.best_feasible_tap_vector is not None
            and self.coverage_status == "COMPLETE"
            and self.surviving_tap_vectors == (
                self.best_feasible_tap_vector,
            )
        )

    @property
    def winner_dominance_margin(self) -> float | None:
        if (
            self.best_feasible_tap_vector is None
            or self.coverage_status != "COMPLETE"
        ):
            return None
        rival_bounds = tuple(
            row.lower_bound
            for row in self.tap_rows
            if row.tap_vector != self.best_feasible_tap_vector
            and row.solver_status != "ROBUST_INFEASIBLE"
        )
        return (
            min(rival_bounds) - self.upper_bound
            if rival_bounds else math.inf
        )

    def to_record(self) -> dict[str, object]:
        return {
            "status": self.status,
            "audit_kind": self.audit_kind,
            "scenario_names": list(self.scenario_names),
            "scenario_load_multipliers": list(
                self.scenario_load_multipliers
            ),
            "nominal_probabilities": list(self.nominal_probabilities),
            "total_variation_radius": self.total_variation_radius,
            "total_variation_radius_convention": "l1_probability_distance",
            "best_feasible_tap_vector": _tap_or_none(
                self.best_feasible_tap_vector
            ),
            "certified_truth_tap_vector": _tap_or_none(
                self.certified_truth_tap_vector
            ),
            "certified_truth_objective": _finite_or_none(
                self.certified_truth_objective
            ),
            "upper_bound": _finite_or_none(self.upper_bound),
            "lower_bound": _finite_or_none(self.lower_bound),
            "relative_gap": _finite_or_none(self.relative_gap),
            "gap_percent": _finite_or_none(self.gap_percent),
            "global_gap_tolerance": self.global_gap_tolerance,
            "physical_tolerance": self.physical_tolerance,
            "tap_separation_tolerance": self.tap_separation_tolerance,
            "coverage_status": self.coverage_status,
            "objective_gap_closed": self.objective_gap_closed,
            "tap_identity_certified": self.tap_identity_certified,
            "surviving_tap_vectors": [
                list(tap) for tap in self.surviving_tap_vectors
            ],
            "eliminated_tap_vectors": [
                list(tap) for tap in self.eliminated_tap_vectors
            ],
            "winner_dominance_margin": _finite_or_none(
                self.winner_dominance_margin
            ),
            "wall_seconds": self.wall_seconds,
            "ac_oracle_calls": self.ac_oracle_calls,
            "budget_policy": self.budget_policy,
            "parallel_workers_requested": self.parallel_workers_requested,
            "parallel_workers_effective": self.parallel_workers_effective,
            "parallel_backend": self.parallel_backend,
            "solver_threads_per_worker": self.solver_threads_per_worker,
            "work_seconds": self.work_seconds,
            "termination_reason": self.termination_reason,
            "tap_rows": [row.to_record() for row in self.tap_rows],
        }


def build_pglib_robust_ac_audit(
    results_by_tap: Sequence[Sequence[MatpowerACOPFResult]],
    *,
    scenario_names: Sequence[str],
    scenario_load_multipliers: Sequence[float],
    nominal_probabilities: Sequence[float],
    total_variation_radius: float,
    audit_kind: AuditKind,
    global_gap_tolerance: float = 1e-6,
    physical_tolerance: float = 1e-6,
    tap_separation_tolerance: float = 1e-6,
    budget_policy: BudgetPolicy = "PER_TAP_SCENARIO",
) -> PGLibRobustACAudit:
    groups = tuple(tuple(group) for group in results_by_tap)
    if not groups:
        raise ValueError("robust AC audit requires at least one tap")
    names = tuple(str(name) for name in scenario_names)
    if not names or any(not name for name in names):
        raise ValueError("robust AC audit scenario names must be nonempty")
    if len(frozenset(names)) != len(names):
        raise ValueError("robust AC audit scenario names must be unique")
    if any(len(group) != len(names) for group in groups):
        raise ValueError("robust AC audit scenario width mismatch")
    multipliers = normalise_load_multipliers(scenario_load_multipliers)
    if len(multipliers) != len(names):
        raise ValueError("robust AC audit multiplier width mismatch")
    probabilities = normalise_probabilities(nominal_probabilities, len(names))
    radius = normalise_total_variation_radius(total_variation_radius)
    if ambiguity_support_indices(probabilities, radius) != tuple(range(len(names))):
        raise ValueError("robust AC audit requires only active ambiguity support")
    _validate_audit_controls(
        audit_kind,
        budget_policy,
        global_gap_tolerance,
        physical_tolerance,
        tap_separation_tolerance,
        len(groups),
    )
    tap_vectors = tuple(_group_tap_vector(group) for group in groups)
    if len(frozenset(tap_vectors)) != len(tap_vectors):
        raise ValueError("robust AC audit tap vectors must be unique")

    tap_rows = tuple(
        _build_tap_row(
            tap_vector,
            group,
            names,
            multipliers,
            probabilities,
            radius,
            physical_tolerance,
        )
        for tap_vector, group in zip(tap_vectors, groups)
    )
    feasible_rows = tuple(
        row for row in tap_rows if row.physical_status == "PASS"
    )
    best = min(feasible_rows, key=lambda row: row.upper_bound, default=None)
    complete_coverage = all(row.has_valid_domain_bound for row in tap_rows)
    finite_domain_lowers = tuple(
        row.lower_bound
        for row in tap_rows
        if row.solver_status != "ROBUST_INFEASIBLE"
        and math.isfinite(row.lower_bound)
    )
    lower_bound = (
        min(finite_domain_lowers)
        if complete_coverage and finite_domain_lowers
        else math.inf
        if complete_coverage
        else -math.inf
    )
    upper_bound = best.upper_bound if best is not None else math.inf
    relative_gap = _relative_gap(upper_bound, lower_bound)
    audit = PGLibRobustACAudit(
        status="PARTIAL",
        audit_kind=audit_kind,
        scenario_names=names,
        scenario_load_multipliers=multipliers,
        nominal_probabilities=probabilities,
        total_variation_radius=radius,
        best_feasible_tap_vector=(best.tap_vector if best is not None else None),
        certified_truth_tap_vector=None,
        certified_truth_objective=None,
        upper_bound=float(upper_bound),
        lower_bound=float(lower_bound),
        relative_gap=float(relative_gap),
        gap_percent=100.0 * float(relative_gap),
        global_gap_tolerance=float(global_gap_tolerance),
        physical_tolerance=float(physical_tolerance),
        tap_separation_tolerance=float(tap_separation_tolerance),
        wall_seconds=sum(row.runtime_seconds for row in tap_rows),
        ac_oracle_calls=sum(len(group) for group in groups),
        budget_policy=budget_policy,
        termination_reason="global_gap_open",
        tap_rows=tap_rows,
        results_by_tap=groups,
    )
    return _finalize_audit(audit)


def run_pglib_robust_ac_audit(
    scenario_studies: Sequence[MatpowerPSTCase],
    *,
    tap_vectors: Sequence[Sequence[int]],
    scenario_names: Sequence[str],
    scenario_load_multipliers: Sequence[float],
    nominal_probabilities: Sequence[float],
    total_variation_radius: float,
    audit_kind: AuditKind,
    ac_time_limit_seconds: float,
    budget_policy: BudgetPolicy,
    global_gap_tolerance: float = 1e-6,
    physical_tolerance: float = 1e-6,
    tap_separation_tolerance: float = 1e-6,
    solve_ac=None,
    parallel_workers: int = 1,
    parallel_backend: RobustACParallelBackend = "auto",
    solver_threads_per_worker: int = 1,
) -> PGLibRobustACAudit:
    studies = tuple(scenario_studies)
    try:
        taps = tuple(tuple(tap) for tap in tap_vectors)
    except TypeError as exc:
        raise ValueError("robust AC tap vectors must be finite sequences") from exc
    if not studies or not taps:
        raise ValueError("robust AC runner requires scenarios and taps")
    names = tuple(str(name) for name in scenario_names)
    if (
        len(names) != len(studies)
        or any(not name for name in names)
        or len(frozenset(names)) != len(names)
    ):
        raise ValueError("robust AC runner scenario names are invalid")
    multipliers = normalise_load_multipliers(scenario_load_multipliers)
    if len(multipliers) != len(studies):
        raise ValueError("robust AC runner multiplier width mismatch")
    probabilities = normalise_probabilities(
        nominal_probabilities,
        len(studies),
    )
    radius = normalise_total_variation_radius(total_variation_radius)
    if ambiguity_support_indices(probabilities, radius) != tuple(
        range(len(studies))
    ):
        raise ValueError("robust AC runner requires only active ambiguity support")
    _validate_audit_controls(
        audit_kind,
        budget_policy,
        global_gap_tolerance,
        physical_tolerance,
        tap_separation_tolerance,
        len(taps),
    )
    if len(frozenset(taps)) != len(taps):
        raise ValueError("robust AC runner tap vectors must be unique")
    if any(
        study.pst_devices != studies[0].pst_devices
        for study in studies[1:]
    ):
        raise ValueError("robust AC scenarios must share the same PST devices")
    for tap in taps:
        studies[0].selector_layout.encode(tap)
    try:
        ac_limit = float(ac_time_limit_seconds)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("robust AC time limit must be finite and positive") from exc
    if not math.isfinite(ac_limit) or ac_limit <= 0.0:
        raise ValueError("robust AC time limit must be finite and positive")
    workers = _positive_integer(parallel_workers, "robust AC parallel workers")
    solver_threads = _positive_integer(
        solver_threads_per_worker,
        "robust AC solver threads per worker",
    )
    backend = _normalise_parallel_backend(parallel_backend, workers)
    if workers > 1 and budget_policy != "PER_TAP_SCENARIO":
        raise ValueError(
            "parallel robust AC requires per-tap-scenario budgeting"
        )
    if workers > 1 and solve_ac is not None:
        raise ValueError(
            "parallel robust AC does not accept an injected solver"
        )
    solver = solve_ac or solve_fixed_tap_acopf
    start = time.perf_counter()
    deadline = start + ac_limit if budget_policy == "SHARED_TOTAL" else None
    total_calls = len(taps) * len(studies)
    effective_workers = min(workers, total_calls)
    effective_backend = (
        "sequential" if effective_workers == 1 else backend
    )
    if effective_backend == "spawn_process":
        tasks = tuple(
            _RobustACParallelTask(
                study=study,
                tap_vector=tap,
                time_limit_seconds=ac_limit,
                solver_threads=solver_threads,
            )
            for tap in taps
            for study in studies
        )
        with ProcessPoolExecutor(
            max_workers=effective_workers,
            mp_context=multiprocessing.get_context("spawn"),
        ) as pool:
            flat_results = tuple(pool.map(_solve_parallel_ac_task, tasks))
        results = [
            flat_results[index:index + len(studies)]
            for index in range(0, len(flat_results), len(studies))
        ]
        oracle_calls = len(flat_results)
    else:
        completed_calls = 0
        oracle_calls = 0
        results = []
        for tap in taps:
            group: list[MatpowerACOPFResult] = []
            for study in studies:
                call_budget = ac_limit
                if deadline is not None:
                    remaining = deadline - time.perf_counter()
                    calls_left = total_calls - completed_calls
                    if remaining <= 0.0:
                        group.append(
                            build_unsolved_matpower_acopf_result(study, tap)
                        )
                        completed_calls += 1
                        continue
                    call_budget = remaining / calls_left
                group.append(
                    solver(study, tap, time_limit_seconds=call_budget)
                )
                oracle_calls += 1
                completed_calls += 1
            results.append(tuple(group))
    audit = build_pglib_robust_ac_audit(
        results,
        scenario_names=names,
        scenario_load_multipliers=multipliers,
        nominal_probabilities=probabilities,
        total_variation_radius=radius,
        audit_kind=audit_kind,
        global_gap_tolerance=global_gap_tolerance,
        physical_tolerance=physical_tolerance,
        tap_separation_tolerance=tap_separation_tolerance,
        budget_policy=budget_policy,
    )
    return replace(
        audit,
        wall_seconds=time.perf_counter() - start,
        ac_oracle_calls=oracle_calls,
        parallel_workers_requested=workers,
        parallel_workers_effective=effective_workers,
        parallel_backend=effective_backend,
        solver_threads_per_worker=solver_threads,
        work_seconds=sum(
            result.runtime_seconds
            for group in results
            for result in group
        ),
    )


def _solve_parallel_ac_task(
    task: _RobustACParallelTask,
) -> MatpowerACOPFResult:
    return solve_fixed_tap_acopf(
        task.study,
        task.tap_vector,
        time_limit_seconds=task.time_limit_seconds,
        solve_options=MatpowerACOPFSolveOptions(
            threads=task.solver_threads,
        ),
    )


def _positive_integer(value, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{label} must be a positive integer")
    return value


def _normalise_parallel_backend(value, workers: int) -> str:
    if value not in {"auto", "sequential", "spawn_process"}:
        raise ValueError(
            "robust AC parallel backend must be auto, sequential, or "
            "spawn_process"
        )
    if workers == 1:
        return "sequential"
    if value == "sequential":
        raise ValueError(
            "sequential robust AC backend requires exactly one worker"
        )
    return "spawn_process"


def render_pglib_robust_ac_audit(
    audit: PGLibRobustACAudit,
    *,
    heading: str,
) -> tuple[str, ...]:
    lines = (
        heading,
        "",
        f"- status: `{audit.status}`",
        f"- audit kind: `{audit.audit_kind}`",
        f"- scenarios: `{audit.scenario_names}`",
        f"- load multipliers: `{audit.scenario_load_multipliers}`",
        f"- nominal probabilities: `{audit.nominal_probabilities}`",
        f"- full-L1 radius: `{audit.total_variation_radius}`",
        f"- best feasible tap: `{audit.best_feasible_tap_vector}`",
        f"- certified truth tap: `{audit.certified_truth_tap_vector}`",
        f"- global LB: `{audit.lower_bound}`",
        f"- global UB: `{audit.upper_bound}`",
        f"- global gap (%): `{audit.gap_percent}`",
        f"- coverage: `{audit.coverage_status}`",
        f"- tap identity certified: `{audit.tap_identity_certified}`",
        f"- budget policy: `{audit.budget_policy}`",
        f"- AC oracle calls: `{audit.ac_oracle_calls}`",
        f"- termination: `{audit.termination_reason}`",
        "",
        "| Tap | Status | Physical | Robust UB | Robust LB | Gap (%) | AC residual | Limit violation | Time (s) |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    )
    rows = tuple(
        f"| {row.tap_vector} | {row.solver_status} | {row.physical_status} | "
        f"{_finite_text(row.upper_bound)} | {_finite_text(row.lower_bound)} | "
        f"{_finite_text(row.gap_percent)} | "
        f"{_finite_text(row.ac_balance_residual, '.3e')} | "
        f"{_finite_text(row.max_limit_violation, '.3e')} | "
        f"{row.runtime_seconds:.3f} |"
        for row in audit.tap_rows
    )
    return lines + rows


def _validate_audit_controls(
    audit_kind,
    budget_policy,
    global_gap_tolerance,
    physical_tolerance,
    tap_separation_tolerance,
    tap_count,
) -> None:
    if audit_kind not in {"BASELINE", "TRUTH"}:
        raise ValueError("unknown robust AC audit kind")
    if budget_policy not in {"SHARED_TOTAL", "PER_TAP_SCENARIO"}:
        raise ValueError("unknown robust AC budget policy")
    if audit_kind == "BASELINE" and tap_count != 1:
        raise ValueError("robust AC baseline requires exactly one tap")
    if budget_policy == "SHARED_TOTAL" and audit_kind != "BASELINE":
        raise ValueError("shared robust AC budget is reserved for one-tap baseline")
    tolerances = (
        global_gap_tolerance,
        physical_tolerance,
        tap_separation_tolerance,
    )
    if any(not math.isfinite(value) or value < 0.0 for value in tolerances):
        raise ValueError("robust AC audit tolerances must be nonnegative")


def _group_tap_vector(group) -> tuple[int, ...]:
    taps = tuple(tuple(result.tap_vector) for result in group)
    if not taps or len(frozenset(taps)) != 1:
        raise ValueError("robust AC scenario results must share one tap")
    tap = taps[0]
    if not tap or any(
        isinstance(value, bool) or not isinstance(value, int)
        for value in tap
    ):
        raise ValueError("robust AC tap vectors must contain integers")
    return tap


def _build_tap_row(
    tap_vector,
    results,
    scenario_names,
    multipliers,
    probabilities,
    radius,
    physical_tolerance,
) -> PGLibRobustACTapRow:
    scenario_rows = tuple(
        _scenario_row(result, name, multiplier, physical_tolerance)
        for result, name, multiplier in zip(
            results,
            scenario_names,
            multipliers,
        )
    )
    robust_infeasible = any(
        row.solver_status == "INFEASIBLE" for row in scenario_rows
    )
    complete_bounds = all(
        row.solver_status in BOUND_CERTIFYING_STATUSES
        and math.isfinite(row.lower_bound)
        for row in scenario_rows
    )
    physical_pass = all(row.physical_status == "PASS" for row in scenario_rows)
    upper_probabilities: tuple[float, ...] = ()
    lower_probabilities: tuple[float, ...] = ()
    upper_bound = math.inf
    lower_bound = math.inf if robust_infeasible else -math.inf
    if physical_pass:
        upper_probabilities, upper_bound = _worst_case_value(
            tuple(row.upper_bound for row in scenario_rows),
            probabilities,
            radius,
        )
    if complete_bounds and not robust_infeasible:
        lower_probabilities, lower_bound = _worst_case_value(
            tuple(row.lower_bound for row in scenario_rows),
            probabilities,
            radius,
        )
    solver_status = (
        "ROBUST_INFEASIBLE"
        if robust_infeasible
        else "COMPLETE"
        if complete_bounds
        else "INCOMPLETE"
    )
    physical_status = (
        "PASS"
        if physical_pass
        else "ROBUST_INFEASIBLE"
        if robust_infeasible
        else "INCOMPLETE"
    )
    return PGLibRobustACTapRow(
        tap_vector=tap_vector,
        solver_status=solver_status,
        physical_status=physical_status,
        upper_bound=float(upper_bound),
        lower_bound=float(lower_bound),
        gap_percent=100.0 * _relative_gap(upper_bound, lower_bound),
        upper_worst_case_probabilities=upper_probabilities,
        lower_worst_case_probabilities=lower_probabilities,
        runtime_seconds=sum(row.runtime_seconds for row in scenario_rows),
        ac_balance_residual=max(
            row.ac_balance_residual for row in scenario_rows
        ),
        max_limit_violation=max(
            row.max_limit_violation for row in scenario_rows
        ),
        scenario_rows=scenario_rows,
    )


def _scenario_row(result, name, multiplier, physical_tolerance):
    has_incumbent = (
        result.status in FEASIBLE_INCUMBENT_STATUSES
        and math.isfinite(result.objective)
    )
    physical_pass = (
        has_incumbent
        and math.isfinite(result.max_power_balance_residual_mva)
        and math.isfinite(result.max_limit_violation)
        and result.max_power_balance_residual_mva <= physical_tolerance
        and result.max_limit_violation <= physical_tolerance
    )
    physical_status = (
        "PASS"
        if physical_pass
        else "PHYSICAL_AUDIT_FAILED"
        if has_incumbent
        else "NO_FEASIBLE_INCUMBENT"
    )
    return PGLibRobustACScenarioRow(
        scenario_name=name,
        load_multiplier=multiplier,
        solver_status=str(result.status),
        physical_status=physical_status,
        upper_bound=float(result.objective),
        lower_bound=float(result.lower_bound),
        gap_percent=100.0 * _relative_gap(
            result.objective,
            result.lower_bound,
        ),
        runtime_seconds=float(result.runtime_seconds),
        ac_balance_residual=float(result.max_power_balance_residual_mva),
        max_limit_violation=float(result.max_limit_violation),
    )


def _worst_case_value(values, probabilities, radius):
    worst = solve_worst_case_distribution(
        values,
        nominal=probabilities,
        total_variation_radius=radius,
    )
    return worst, sum(
        probability * value
        for probability, value in zip(worst, values)
    )


def _finalize_audit(audit: PGLibRobustACAudit) -> PGLibRobustACAudit:
    best = audit.best_feasible_tap_vector
    if audit.audit_kind == "BASELINE":
        passed = best is not None
        robust_infeasible = (
            audit.tap_rows[0].solver_status == "ROBUST_INFEASIBLE"
        )
        return replace(
            audit,
            status="PASS" if passed else "PARTIAL",
            termination_reason=(
                "physical_baseline_feasible"
                if passed
                else "robust_infeasible"
                if robust_infeasible
                else "no_feasible_incumbent"
            ),
        )
    passed = audit.objective_gap_closed and audit.tap_identity_certified
    termination_reason = (
        "global_gap_tolerance"
        if passed
        else "incomplete_tap_coverage"
        if audit.coverage_status != "COMPLETE"
        else "no_feasible_incumbent"
        if best is None
        else "tap_identity_open"
        if audit.objective_gap_closed
        else "global_gap_open"
    )
    return replace(
        audit,
        status="PASS" if passed else "PARTIAL",
        certified_truth_tap_vector=(best if passed else None),
        certified_truth_objective=(audit.upper_bound if passed else None),
        termination_reason=termination_reason,
    )


def _relative_gap(upper_bound, lower_bound) -> float:
    if not math.isfinite(upper_bound) or not math.isfinite(lower_bound):
        return math.inf
    return max(0.0, upper_bound - lower_bound) / max(abs(upper_bound), 1.0)


def _tap_or_none(tap):
    return list(tap) if tap is not None else None


def _finite_or_none(value):
    return float(value) if value is not None and math.isfinite(value) else None


def _finite_text(value, format_spec: str = ".6f") -> str:
    return format(value, format_spec) if math.isfinite(value) else "NA"
