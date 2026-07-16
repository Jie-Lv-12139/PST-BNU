from __future__ import annotations

import json
import math
import multiprocessing
import statistics
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, fields
from typing import Callable, Literal, Mapping, Sequence

from scipy.stats import t as student_t

from .matpower_acopf import (
    MatpowerACOPFResult,
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from .matpower_network import MatpowerPSTCase
from .matpower_uncertainty import (
    MatpowerLoadScenarioSet,
    validate_load_scenario_set,
)


EvaluationRole = Literal["CALIBRATION", "TEST"]
OOSParallelBackend = Literal["auto", "sequential", "spawn_process"]
ScenarioOutcome = Literal[
    "AC_FEASIBLE",
    "PROVEN_AC_INFEASIBLE",
    "UNRESOLVED",
]
PairedMetric = Literal[
    "ac_failure_rate",
    "proven_ac_infeasibility_rate",
    "unresolved_rate",
    "conditional_mean_cost",
    "conditional_cvar_cost",
]


@dataclass(frozen=True)
class FixedTapPolicy:
    name: str
    tap_vector: tuple[int, ...]
    source_method: str
    source_total_variation_radius: float | None = None
    training_scenario_set_fingerprint: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("fixed-tap policy name must be nonempty")
        if not isinstance(self.source_method, str) or not self.source_method:
            raise ValueError("fixed-tap policy source method must be nonempty")
        radius = self.source_total_variation_radius
        if radius is not None and (
            not math.isfinite(radius) or radius < 0.0
        ):
            raise ValueError("fixed-tap policy radius must be nonnegative")


@dataclass(frozen=True)
class OutOfSampleScenarioRow:
    batch_index: int
    batch_fingerprint: str
    scenario_index: int
    scenario_name: str
    scenario_factor_sha256: str
    policy_name: str
    tap_vector: tuple[int, ...]
    solver_status: str
    outcome: ScenarioOutcome
    objective: float | None
    lower_bound: float | None
    relative_gap: float | None
    cost_certified: bool
    max_power_balance_residual_mva: float | None
    max_limit_violation: float | None
    runtime_seconds: float | None


@dataclass(frozen=True)
class PolicyBatchMetrics:
    policy_name: str
    batch_index: int
    batch_fingerprint: str
    scenario_count: int
    feasible_count: int
    cost_certified_count: int
    cost_uncertified_feasible_count: int
    proven_ac_infeasible_count: int
    unresolved_count: int
    power_balance_violation_count: int
    limit_violation_count: int
    ac_failure_rate: float
    proven_ac_infeasibility_rate: float
    unresolved_rate: float
    power_balance_violation_rate: float
    voltage_thermal_violation_rate: float
    conditional_mean_cost: float | None
    conditional_worst_cost: float | None
    conditional_var_cost: float | None
    conditional_cvar_cost: float | None


@dataclass(frozen=True)
class PolicyOutOfSampleSummary:
    policy_name: str
    tap_vector: tuple[int, ...]
    source_method: str
    source_total_variation_radius: float | None
    training_scenario_set_fingerprint: str | None
    batch_count: int
    scenario_count: int
    feasible_count: int
    cost_certified_count: int
    cost_uncertified_feasible_count: int
    proven_ac_infeasible_count: int
    unresolved_count: int
    mean_batch_ac_failure_rate: float
    mean_batch_proven_ac_infeasibility_rate: float
    mean_batch_unresolved_rate: float
    mean_batch_power_balance_violation_rate: float
    mean_batch_voltage_thermal_violation_rate: float
    pooled_conditional_mean_cost: float | None
    mean_batch_conditional_worst_cost: float | None
    mean_batch_conditional_cvar_cost: float | None


@dataclass(frozen=True)
class OutOfSampleEvaluationResult:
    status: str
    evaluation_role: EvaluationRole
    common_random_numbers: bool
    minimum_batch_count: int
    batch_requirement_met: bool
    cost_certification_complete: bool
    uncertified_cost_row_count: int
    batch_fingerprints: tuple[str, ...]
    scenarios_per_batch: int
    cvar_level: float
    ac_time_limit_seconds_per_solve: float
    ac_relative_gap_tolerance: float
    power_balance_tolerance_mva: float
    limit_violation_tolerance: float
    ac_oracle_calls: int
    parallel_workers_requested: int
    parallel_workers_effective: int
    parallel_backend: str
    ac_solver_threads_per_worker: int
    evaluation_wall_seconds: float
    ac_solver_work_seconds: float
    ac_solver_concurrency_ratio: float
    parallel_worker_failure_count: int
    policies: tuple[FixedTapPolicy, ...]
    scenario_rows: tuple[OutOfSampleScenarioRow, ...]
    batch_metrics: tuple[PolicyBatchMetrics, ...]
    policy_summaries: tuple[PolicyOutOfSampleSummary, ...]

    @property
    def summaries_by_policy(self) -> dict[str, PolicyOutOfSampleSummary]:
        return {summary.policy_name: summary for summary in self.policy_summaries}

    def to_record(self) -> dict[str, object]:
        return {
            "status": self.status,
            "evaluation_role": self.evaluation_role,
            "common_random_numbers": self.common_random_numbers,
            "minimum_batch_count": self.minimum_batch_count,
            "batch_requirement_met": self.batch_requirement_met,
            "cost_certification_complete": self.cost_certification_complete,
            "uncertified_cost_row_count": self.uncertified_cost_row_count,
            "batch_fingerprints": list(self.batch_fingerprints),
            "scenarios_per_batch": self.scenarios_per_batch,
            "cvar_level": self.cvar_level,
            "ac_time_limit_seconds_per_solve": (
                self.ac_time_limit_seconds_per_solve
            ),
            "ac_relative_gap_tolerance": self.ac_relative_gap_tolerance,
            "power_balance_tolerance_mva": (
                self.power_balance_tolerance_mva
            ),
            "limit_violation_tolerance": self.limit_violation_tolerance,
            "ac_oracle_calls": self.ac_oracle_calls,
            "parallel_workers_requested": self.parallel_workers_requested,
            "parallel_workers_effective": self.parallel_workers_effective,
            "parallel_backend": self.parallel_backend,
            "ac_solver_threads_per_worker": (
                self.ac_solver_threads_per_worker
            ),
            "evaluation_wall_seconds": self.evaluation_wall_seconds,
            "ac_solver_work_seconds": self.ac_solver_work_seconds,
            "ac_solver_concurrency_ratio": self.ac_solver_concurrency_ratio,
            "parallel_worker_failure_count": (
                self.parallel_worker_failure_count
            ),
            "policies": [asdict(policy) for policy in self.policies],
            "scenario_rows": [asdict(row) for row in self.scenario_rows],
            "batch_metrics": [asdict(row) for row in self.batch_metrics],
            "policy_summaries": [
                asdict(summary) for summary in self.policy_summaries
            ],
        }

    def to_json(self) -> str:
        return json.dumps(
            self.to_record(),
            indent=2,
            sort_keys=True,
            allow_nan=False,
        ) + "\n"


@dataclass(frozen=True)
class OutOfSampleEvaluationCheckpoint:
    evaluation_role: EvaluationRole
    batch_fingerprints: tuple[str, ...]
    scenarios_per_batch: int
    cvar_level: float
    ac_time_limit_seconds_per_solve: float
    ac_relative_gap_tolerance: float
    power_balance_tolerance_mva: float
    limit_violation_tolerance: float
    parallel_workers_requested: int
    parallel_workers_effective: int
    parallel_backend: str
    ac_solver_threads_per_worker: int
    policies: tuple[FixedTapPolicy, ...]
    scenario_rows: tuple[OutOfSampleScenarioRow, ...]
    evaluation_wall_seconds: float
    ac_solver_work_seconds: float
    parallel_worker_failure_count: int

    def __post_init__(self) -> None:
        if self.evaluation_role not in {"CALIBRATION", "TEST"}:
            raise ValueError("OOS checkpoint role is invalid")
        if (
            not self.batch_fingerprints
            or len(frozenset(self.batch_fingerprints))
            != len(self.batch_fingerprints)
            or any(
                not isinstance(value, str) or not value
                for value in self.batch_fingerprints
            )
        ):
            raise ValueError("OOS checkpoint batch fingerprints are invalid")
        _positive_integer(
            self.scenarios_per_batch,
            label="OOS checkpoint scenarios per batch",
        )
        for value, label in (
            (self.cvar_level, "OOS checkpoint CVaR level"),
            (
                self.ac_time_limit_seconds_per_solve,
                "OOS checkpoint AC time limit",
            ),
            (
                self.power_balance_tolerance_mva,
                "OOS checkpoint balance tolerance",
            ),
            (
                self.limit_violation_tolerance,
                "OOS checkpoint limit tolerance",
            ),
        ):
            if not math.isfinite(value) or value <= 0.0:
                raise ValueError(f"{label} must be positive and finite")
        if not 0.0 < self.cvar_level < 1.0:
            raise ValueError("OOS checkpoint CVaR level must lie in (0,1)")
        if (
            not math.isfinite(self.ac_relative_gap_tolerance)
            or self.ac_relative_gap_tolerance < 0.0
        ):
            raise ValueError("OOS checkpoint AC gap tolerance is invalid")
        requested = _positive_integer(
            self.parallel_workers_requested,
            label="OOS checkpoint requested workers",
        )
        effective = _positive_integer(
            self.parallel_workers_effective,
            label="OOS checkpoint effective workers",
        )
        if effective > requested:
            raise ValueError("OOS checkpoint effective workers exceed requested")
        if self.parallel_backend not in {"sequential", "spawn_process"}:
            raise ValueError("OOS checkpoint backend is invalid")
        _positive_integer(
            self.ac_solver_threads_per_worker,
            label="OOS checkpoint solver threads",
        )
        if (
            not self.policies
            or len(frozenset(policy.name for policy in self.policies))
            != len(self.policies)
        ):
            raise ValueError("OOS checkpoint policies are invalid")
        for value, label in (
            (self.evaluation_wall_seconds, "OOS checkpoint wall time"),
            (self.ac_solver_work_seconds, "OOS checkpoint solver work"),
        ):
            if not math.isfinite(value) or value < 0.0:
                raise ValueError(f"{label} must be finite and nonnegative")
        if (
            isinstance(self.parallel_worker_failure_count, bool)
            or not isinstance(self.parallel_worker_failure_count, int)
            or self.parallel_worker_failure_count < 0
        ):
            raise ValueError("OOS checkpoint failure count is invalid")

    def to_record(self) -> dict[str, object]:
        return {
            **asdict(self),
            "batch_fingerprints": list(self.batch_fingerprints),
            "policies": [
                {**asdict(policy), "tap_vector": list(policy.tap_vector)}
                for policy in self.policies
            ],
            "scenario_rows": [
                {**asdict(row), "tap_vector": list(row.tap_vector)}
                for row in self.scenario_rows
            ],
        }

    @classmethod
    def from_record(
        cls,
        record: Mapping[str, object],
    ) -> OutOfSampleEvaluationCheckpoint:
        if (
            not isinstance(record, Mapping)
            or set(record) != {field.name for field in fields(cls)}
        ):
            raise ValueError("OOS checkpoint has an invalid schema")
        batch_fingerprints = record["batch_fingerprints"]
        policies = record["policies"]
        scenario_rows = record["scenario_rows"]
        if (
            not isinstance(batch_fingerprints, list)
            or not isinstance(policies, list)
            or not isinstance(scenario_rows, list)
        ):
            raise ValueError("OOS checkpoint arrays are invalid")
        values = dict(record)
        values["batch_fingerprints"] = tuple(batch_fingerprints)
        values["policies"] = tuple(
            _fixed_tap_policy_from_record(value) for value in policies
        )
        values["scenario_rows"] = tuple(
            _oos_scenario_row_from_record(value) for value in scenario_rows
        )
        try:
            return cls(**values)
        except TypeError as exc:
            raise ValueError("OOS checkpoint field types are invalid") from exc


@dataclass(frozen=True)
class PairedBatchComparison:
    metric: PairedMetric
    baseline_policy_name: str
    candidate_policy_name: str
    batch_count: int
    mean_candidate_minus_baseline: float
    confidence_level: float
    confidence_interval_lower: float
    confidence_interval_upper: float
    paired_standardized_effect_dz: float | None
    candidate_improves_when_difference_is_negative: bool = True


@dataclass(frozen=True)
class RadiusCalibrationCandidate:
    policy_name: str
    total_variation_radius: float
    mean_batch_ac_failure_rate: float
    mean_batch_conditional_cvar_cost: float | None
    pooled_conditional_mean_cost: float | None
    common_feasible_scenario_count: int
    common_feasible_baseline_mean_cost: float | None
    common_feasible_candidate_mean_cost: float | None
    common_feasible_mean_cost_cap: float | None
    eligible: bool
    rejection_reason: str | None


@dataclass(frozen=True)
class RadiusCalibrationDecision:
    status: str
    calibration_scenario_fingerprints: tuple[str, ...]
    baseline_policy_name: str
    selected_policy_name: str
    selected_total_variation_radius: float
    maximum_mean_cost_increase_fraction: float
    mean_cost_cap: float
    declared_risk_metric: str
    selected_risk_improves_over_radius_zero: bool
    candidates: tuple[RadiusCalibrationCandidate, ...]

    def to_json(self) -> str:
        return json.dumps(
            asdict(self),
            indent=2,
            sort_keys=True,
            allow_nan=False,
        ) + "\n"


@dataclass(frozen=True)
class DROBenefitAssessment:
    status: str
    baseline_policy_name: str
    dro_policy_name: str
    declared_metric: PairedMetric
    decision_rule: str
    paired_comparison: PairedBatchComparison | None

    def to_json(self) -> str:
        return json.dumps(
            asdict(self),
            indent=2,
            sort_keys=True,
            allow_nan=False,
        ) + "\n"


@dataclass(frozen=True)
class _OOSACRequest:
    batch_index: int
    batch: MatpowerLoadScenarioSet
    scenario_index: int
    policy: FixedTapPolicy


@dataclass(frozen=True)
class _OOSACTask:
    study: MatpowerPSTCase
    tap_vector: tuple[int, ...]
    time_limit_seconds: float
    relative_gap_tolerance: float
    solver_threads: int


@dataclass(frozen=True)
class _OOSACRecord:
    result: MatpowerACOPFResult
    wall_seconds: float
    worker_error: str | None = None


@dataclass(frozen=True)
class _OOSACBatch:
    records: tuple[_OOSACRecord, ...]
    wall_seconds: float
    work_seconds: float
    workers_requested: int
    workers_effective: int
    backend: str
    solver_threads_per_worker: int
    worker_failure_count: int


def evaluate_fixed_tap_policies(
    study: MatpowerPSTCase,
    policies: Sequence[FixedTapPolicy],
    scenario_batches: Sequence[MatpowerLoadScenarioSet],
    *,
    evaluation_role: EvaluationRole,
    ac_time_limit_seconds_per_solve: float,
    ac_relative_gap_tolerance: float = 1e-6,
    power_balance_tolerance_mva: float = 1e-6,
    limit_violation_tolerance: float = 1e-6,
    cvar_level: float = 0.95,
    minimum_batch_count: int = 20,
    parallel_workers: int = 1,
    parallel_backend: OOSParallelBackend = "auto",
    ac_solver_threads_per_worker: int = 1,
    solve_ac: Callable[..., MatpowerACOPFResult] = solve_fixed_tap_acopf,
    checkpoint: OutOfSampleEvaluationCheckpoint | None = None,
    progress_callback: Callable[
        [OutOfSampleEvaluationCheckpoint],
        None,
    ] | None = None,
) -> OutOfSampleEvaluationResult:
    normalized_policies = tuple(policies)
    batches = tuple(scenario_batches)
    _validate_evaluation_inputs(
        study,
        normalized_policies,
        batches,
        evaluation_role=evaluation_role,
        ac_time_limit_seconds_per_solve=ac_time_limit_seconds_per_solve,
        ac_relative_gap_tolerance=ac_relative_gap_tolerance,
        power_balance_tolerance_mva=power_balance_tolerance_mva,
        limit_violation_tolerance=limit_violation_tolerance,
        cvar_level=cvar_level,
        minimum_batch_count=minimum_batch_count,
    )

    requests = tuple(
        _OOSACRequest(
            batch_index=batch_index,
            batch=batch,
            scenario_index=scenario_index,
            policy=policy,
        )
        for batch_index, batch in enumerate(batches)
        for scenario_index, _scenario in enumerate(batch.scenarios)
        for policy in normalized_policies
    )
    batch_width = len(normalized_policies) * len(batches[0].scenarios)
    workers_requested = _positive_integer(
        parallel_workers,
        label="OOS AC parallel workers",
    )
    solver_threads = _positive_integer(
        ac_solver_threads_per_worker,
        label="OOS AC solver threads per worker",
    )
    normalized_backend = _normalise_parallel_backend(
        parallel_backend,
        workers_requested,
    )
    workers_effective = min(workers_requested, batch_width)
    effective_backend = (
        "sequential" if workers_effective == 1 else normalized_backend
    )
    _validate_oos_checkpoint(
        checkpoint,
        requests=requests,
        policies=normalized_policies,
        batches=batches,
        evaluation_role=evaluation_role,
        cvar_level=cvar_level,
        ac_time_limit_seconds_per_solve=ac_time_limit_seconds_per_solve,
        ac_relative_gap_tolerance=ac_relative_gap_tolerance,
        power_balance_tolerance_mva=power_balance_tolerance_mva,
        limit_violation_tolerance=limit_violation_tolerance,
        workers_requested=workers_requested,
        workers_effective=workers_effective,
        backend=effective_backend,
        solver_threads=solver_threads,
    )
    initial_rows = checkpoint.scenario_rows if checkpoint is not None else ()
    prior_wall_seconds = (
        checkpoint.evaluation_wall_seconds if checkpoint is not None else 0.0
    )
    prior_work_seconds = (
        checkpoint.ac_solver_work_seconds if checkpoint is not None else 0.0
    )
    prior_failure_count = (
        checkpoint.parallel_worker_failure_count
        if checkpoint is not None else 0
    )
    remaining_requests = requests[len(initial_rows):]

    def emit_progress(partial: _OOSACBatch) -> None:
        if progress_callback is None or len(partial.records) % batch_width != 0:
            return
        completed_rows = initial_rows + tuple(
            _scenario_row(
                request.batch_index,
                request.batch,
                request.scenario_index,
                request.policy,
                record.result,
                ac_relative_gap_tolerance,
                power_balance_tolerance_mva,
                limit_violation_tolerance,
            )
            for request, record in zip(
                remaining_requests[:len(partial.records)],
                partial.records,
            )
        )
        progress_callback(OutOfSampleEvaluationCheckpoint(
            evaluation_role=evaluation_role,
            batch_fingerprints=tuple(batch.fingerprint for batch in batches),
            scenarios_per_batch=len(batches[0].scenarios),
            cvar_level=cvar_level,
            ac_time_limit_seconds_per_solve=(
                ac_time_limit_seconds_per_solve
            ),
            ac_relative_gap_tolerance=ac_relative_gap_tolerance,
            power_balance_tolerance_mva=power_balance_tolerance_mva,
            limit_violation_tolerance=limit_violation_tolerance,
            parallel_workers_requested=workers_requested,
            parallel_workers_effective=workers_effective,
            parallel_backend=effective_backend,
            ac_solver_threads_per_worker=solver_threads,
            policies=normalized_policies,
            scenario_rows=completed_rows,
            evaluation_wall_seconds=(
                prior_wall_seconds + partial.wall_seconds
            ),
            ac_solver_work_seconds=(
                prior_work_seconds + partial.work_seconds
            ),
            parallel_worker_failure_count=(
                prior_failure_count + partial.worker_failure_count
            ),
        ))

    if remaining_requests:
        ac_batch = _solve_oos_ac_batch(
            remaining_requests,
            time_limit_seconds=ac_time_limit_seconds_per_solve,
            relative_gap_tolerance=ac_relative_gap_tolerance,
            parallel_workers=workers_effective,
            parallel_backend=effective_backend,
            solver_threads_per_worker=solver_threads,
            solve_ac=solve_ac,
            progress_interval=batch_width,
            progress_callback=emit_progress,
        )
    else:
        ac_batch = _OOSACBatch(
            records=(),
            wall_seconds=0.0,
            work_seconds=0.0,
            workers_requested=workers_requested,
            workers_effective=workers_effective,
            backend=effective_backend,
            solver_threads_per_worker=solver_threads,
            worker_failure_count=0,
        )
    scenario_rows = initial_rows + tuple(
        _scenario_row(
            request.batch_index,
            request.batch,
            request.scenario_index,
            request.policy,
            record.result,
            ac_relative_gap_tolerance,
            power_balance_tolerance_mva,
            limit_violation_tolerance,
        )
        for request, record in zip(remaining_requests, ac_batch.records)
    )
    evaluation_wall_seconds = prior_wall_seconds + ac_batch.wall_seconds
    ac_solver_work_seconds = prior_work_seconds + ac_batch.work_seconds
    worker_failure_count = prior_failure_count + ac_batch.worker_failure_count

    batch_metrics = tuple(
        _build_batch_metrics(
            policy.name,
            batch_index,
            batch.fingerprint,
            tuple(
                row for row in scenario_rows
                if row.policy_name == policy.name
                and row.batch_index == batch_index
            ),
            cvar_level,
            power_balance_tolerance_mva,
            limit_violation_tolerance,
        )
        for batch_index, batch in enumerate(batches)
        for policy in normalized_policies
    )
    summaries = tuple(
        _build_policy_summary(
            policy,
            tuple(
                row for row in scenario_rows
                if row.policy_name == policy.name
            ),
            tuple(
                metrics for metrics in batch_metrics
                if metrics.policy_name == policy.name
            ),
        )
        for policy in normalized_policies
    )
    batch_requirement_met = len(batches) >= minimum_batch_count
    unresolved_count = sum(summary.unresolved_count for summary in summaries)
    uncertified_cost_row_count = sum(
        summary.cost_uncertified_feasible_count for summary in summaries
    )
    cost_certification_complete = uncertified_cost_row_count == 0
    return OutOfSampleEvaluationResult(
        status=(
            "PASS"
            if (
                batch_requirement_met
                and unresolved_count == 0
                and cost_certification_complete
            )
            else "PARTIAL"
        ),
        evaluation_role=evaluation_role,
        common_random_numbers=True,
        minimum_batch_count=minimum_batch_count,
        batch_requirement_met=batch_requirement_met,
        cost_certification_complete=cost_certification_complete,
        uncertified_cost_row_count=uncertified_cost_row_count,
        batch_fingerprints=tuple(batch.fingerprint for batch in batches),
        scenarios_per_batch=len(batches[0].scenarios),
        cvar_level=cvar_level,
        ac_time_limit_seconds_per_solve=ac_time_limit_seconds_per_solve,
        ac_relative_gap_tolerance=ac_relative_gap_tolerance,
        power_balance_tolerance_mva=power_balance_tolerance_mva,
        limit_violation_tolerance=limit_violation_tolerance,
        ac_oracle_calls=len(scenario_rows),
        parallel_workers_requested=workers_requested,
        parallel_workers_effective=workers_effective,
        parallel_backend=effective_backend,
        ac_solver_threads_per_worker=solver_threads,
        evaluation_wall_seconds=evaluation_wall_seconds,
        ac_solver_work_seconds=ac_solver_work_seconds,
        ac_solver_concurrency_ratio=(
            ac_solver_work_seconds / evaluation_wall_seconds
            if evaluation_wall_seconds > 0.0 else 0.0
        ),
        parallel_worker_failure_count=worker_failure_count,
        policies=normalized_policies,
        scenario_rows=scenario_rows,
        batch_metrics=batch_metrics,
        policy_summaries=summaries,
    )


def compare_policies_by_paired_batches(
    evaluation: OutOfSampleEvaluationResult,
    *,
    baseline_policy_name: str,
    candidate_policy_name: str,
    metric: PairedMetric,
    confidence_level: float = 0.95,
) -> PairedBatchComparison:
    if not 0.5 < confidence_level < 1.0:
        raise ValueError("paired confidence level must lie in (0.5, 1)")
    if baseline_policy_name == candidate_policy_name:
        raise ValueError("paired comparison requires two different policies")
    baseline = _batch_metric_values(
        evaluation,
        baseline_policy_name,
        metric,
    )
    candidate = _batch_metric_values(
        evaluation,
        candidate_policy_name,
        metric,
    )
    if tuple(index for index, _ in baseline) != tuple(
        index for index, _ in candidate
    ):
        raise ValueError("paired policies do not share the same batches")
    differences = tuple(
        candidate_value - baseline_value
        for (_, baseline_value), (_, candidate_value) in zip(
            baseline,
            candidate,
        )
    )
    if len(differences) < 2:
        raise ValueError("paired confidence intervals require at least two batches")
    mean_difference = statistics.fmean(differences)
    standard_deviation = statistics.stdev(differences)
    if standard_deviation <= 1e-15:
        lower = upper = mean_difference
        effect = 0.0 if abs(mean_difference) <= 1e-15 else None
    else:
        alpha = 1.0 - confidence_level
        critical = float(student_t.ppf(1.0 - alpha / 2.0, len(differences) - 1))
        half_width = critical * standard_deviation / math.sqrt(len(differences))
        lower = mean_difference - half_width
        upper = mean_difference + half_width
        effect = mean_difference / standard_deviation
    return PairedBatchComparison(
        metric=metric,
        baseline_policy_name=baseline_policy_name,
        candidate_policy_name=candidate_policy_name,
        batch_count=len(differences),
        mean_candidate_minus_baseline=mean_difference,
        confidence_level=confidence_level,
        confidence_interval_lower=lower,
        confidence_interval_upper=upper,
        paired_standardized_effect_dz=effect,
    )


def select_total_variation_radius_on_calibration(
    evaluation: OutOfSampleEvaluationResult,
    *,
    policy_radii: Mapping[str, float],
    radius_zero_policy_name: str,
    maximum_mean_cost_increase_fraction: float,
    tolerance: float = 1e-12,
) -> RadiusCalibrationDecision:
    if evaluation.evaluation_role != "CALIBRATION":
        raise ValueError("TV radius selection requires CALIBRATION batches")
    if evaluation.status != "PASS" or not evaluation.cost_certification_complete:
        raise ValueError(
            "TV radius selection requires complete cost-certified calibration"
        )
    if (
        not math.isfinite(maximum_mean_cost_increase_fraction)
        or maximum_mean_cost_increase_fraction < 0.0
    ):
        raise ValueError("mean-cost increase fraction must be nonnegative")
    summaries = evaluation.summaries_by_policy
    normalized_radii = {
        str(name): float(radius) for name, radius in policy_radii.items()
    }
    if not normalized_radii or not set(normalized_radii).issubset(summaries):
        raise ValueError("radius map contains an unknown calibrated policy")
    if any(
        not math.isfinite(radius) or radius < 0.0
        for radius in normalized_radii.values()
    ) or len(frozenset(normalized_radii.values())) != len(normalized_radii):
        raise ValueError("calibrated TV radii must be finite, nonnegative, and unique")
    if normalized_radii.get(radius_zero_policy_name) != 0.0:
        raise ValueError("calibration baseline must be the radius-zero policy")
    baseline = summaries[radius_zero_policy_name]
    baseline_cost = baseline.pooled_conditional_mean_cost
    baseline_cvar = baseline.mean_batch_conditional_cvar_cost
    if baseline_cost is None or baseline_cvar is None:
        raise ValueError("radius-zero calibration policy has no feasible cost sample")
    mean_cost_cap = baseline_cost * (
        1.0 + maximum_mean_cost_increase_fraction
    )

    candidates: tuple[RadiusCalibrationCandidate, ...] = ()
    for policy_name, radius in sorted(
        normalized_radii.items(),
        key=lambda item: item[1],
    ):
        summary = summaries[policy_name]
        (
            common_count,
            common_baseline_cost,
            common_candidate_cost,
        ) = _common_feasible_costs(
            evaluation,
            radius_zero_policy_name,
            policy_name,
        )
        common_cost_cap = (
            common_baseline_cost
            * (1.0 + maximum_mean_cost_increase_fraction)
            if common_baseline_cost is not None else None
        )
        reason = None
        if summary.unresolved_count > 0:
            reason = "unresolved_ac_rows"
        elif summary.pooled_conditional_mean_cost is None:
            reason = "no_ac_feasible_cost_rows"
        elif summary.mean_batch_conditional_cvar_cost is None:
            reason = "undefined_batch_conditional_cvar"
        elif common_count == 0:
            reason = "no_common_ac_feasible_cost_rows"
        elif common_candidate_cost > common_cost_cap + tolerance:
            reason = "mean_cost_cap_exceeded"
        candidate = RadiusCalibrationCandidate(
            policy_name=policy_name,
            total_variation_radius=radius,
            mean_batch_ac_failure_rate=(
                summary.mean_batch_ac_failure_rate
            ),
            mean_batch_conditional_cvar_cost=(
                summary.mean_batch_conditional_cvar_cost
            ),
            pooled_conditional_mean_cost=(
                summary.pooled_conditional_mean_cost
            ),
            common_feasible_scenario_count=common_count,
            common_feasible_baseline_mean_cost=common_baseline_cost,
            common_feasible_candidate_mean_cost=common_candidate_cost,
            common_feasible_mean_cost_cap=common_cost_cap,
            eligible=reason is None,
            rejection_reason=reason,
        )
        candidates += (candidate,)
    eligible = tuple(candidate for candidate in candidates if candidate.eligible)
    if not eligible:
        raise ValueError("no TV-radius candidate satisfies the calibration contract")
    selected = min(
        eligible,
        key=lambda candidate: (
            candidate.mean_batch_ac_failure_rate,
            (
                candidate.mean_batch_conditional_cvar_cost
                if candidate.mean_batch_conditional_cvar_cost is not None
                else float("inf")
            ),
            candidate.total_variation_radius,
        ),
    )
    selected_cvar = selected.mean_batch_conditional_cvar_cost
    assert selected_cvar is not None
    risk_improves = (
        selected.mean_batch_ac_failure_rate
        < baseline.mean_batch_ac_failure_rate - tolerance
        or (
            abs(
                selected.mean_batch_ac_failure_rate
                - baseline.mean_batch_ac_failure_rate
            ) <= tolerance
            and selected_cvar < baseline_cvar - tolerance
        )
    )
    selected_nonzero_benefit = (
        selected.total_variation_radius > tolerance and risk_improves
    )
    return RadiusCalibrationDecision(
        status=(
            "SELECTED_NONZERO_RISK_IMPROVING"
            if selected_nonzero_benefit
            else "NO_CALIBRATED_DRO_BENEFIT"
        ),
        calibration_scenario_fingerprints=evaluation.batch_fingerprints,
        baseline_policy_name=radius_zero_policy_name,
        selected_policy_name=selected.policy_name,
        selected_total_variation_radius=selected.total_variation_radius,
        maximum_mean_cost_increase_fraction=(
            maximum_mean_cost_increase_fraction
        ),
        mean_cost_cap=mean_cost_cap,
        declared_risk_metric=(
            "lexicographic_ac_failure_rate_then_conditional_cvar_"
            f"{evaluation.cvar_level:.6g}"
        ),
        selected_risk_improves_over_radius_zero=risk_improves,
        candidates=candidates,
    )


def assess_dro_benefit_on_test(
    evaluation: OutOfSampleEvaluationResult,
    *,
    baseline_policy_name: str,
    dro_policy_name: str,
    confidence_level: float = 0.95,
    tolerance: float = 1e-12,
) -> DROBenefitAssessment:
    if evaluation.evaluation_role != "TEST":
        raise ValueError("DRO benefit assessment requires held-out TEST batches")
    summaries = evaluation.summaries_by_policy
    try:
        baseline = summaries[baseline_policy_name]
        dro = summaries[dro_policy_name]
    except KeyError as exc:
        raise ValueError("DRO benefit assessment names an unknown policy") from exc
    decision_rule = (
        "paired_upper_ci_below_zero; use ac_failure_rate unless both policies "
        "have zero failures in every batch, then use conditional_cvar_cost"
    )
    if (
        evaluation.status != "PASS"
        or not evaluation.batch_requirement_met
        or not evaluation.cost_certification_complete
        or baseline.unresolved_count > 0
        or dro.unresolved_count > 0
    ):
        return DROBenefitAssessment(
            status="PARTIAL",
            baseline_policy_name=baseline_policy_name,
            dro_policy_name=dro_policy_name,
            declared_metric="ac_failure_rate",
            decision_rule=decision_rule,
            paired_comparison=None,
        )
    zero_failure_fallback = (
        baseline.mean_batch_ac_failure_rate <= tolerance
        and dro.mean_batch_ac_failure_rate <= tolerance
    )
    metric: PairedMetric = (
        "conditional_cvar_cost"
        if zero_failure_fallback else "ac_failure_rate"
    )
    comparison = compare_policies_by_paired_batches(
        evaluation,
        baseline_policy_name=baseline_policy_name,
        candidate_policy_name=dro_policy_name,
        metric=metric,
        confidence_level=confidence_level,
    )
    benefit = (
        comparison.mean_candidate_minus_baseline < -tolerance
        and comparison.confidence_interval_upper < -tolerance
    )
    return DROBenefitAssessment(
        status="PASS" if benefit else "NO_DRO_BENEFIT",
        baseline_policy_name=baseline_policy_name,
        dro_policy_name=dro_policy_name,
        declared_metric=metric,
        decision_rule=decision_rule,
        paired_comparison=comparison,
    )


def _validate_evaluation_inputs(
    study,
    policies,
    batches,
    *,
    evaluation_role,
    ac_time_limit_seconds_per_solve,
    ac_relative_gap_tolerance,
    power_balance_tolerance_mva,
    limit_violation_tolerance,
    cvar_level,
    minimum_batch_count,
):
    if evaluation_role not in {"CALIBRATION", "TEST"}:
        raise ValueError("evaluation role must be CALIBRATION or TEST")
    if not policies or len(frozenset(policy.name for policy in policies)) != len(policies):
        raise ValueError("fixed-tap policies must be nonempty and uniquely named")
    for policy in policies:
        study.validate_tap_vector(policy.tap_vector)
    if not batches:
        raise ValueError("scenario batches must be nonempty")
    scenario_counts = {len(batch.scenarios) for batch in batches}
    if len(scenario_counts) != 1:
        raise ValueError("common-random-number batches must have equal size")
    fingerprints = tuple(batch.fingerprint for batch in batches)
    if len(frozenset(fingerprints)) != len(fingerprints):
        raise ValueError("scenario batches must have unique fingerprints")
    for batch in batches:
        if batch.role != evaluation_role:
            raise ValueError("scenario batch role does not match evaluation role")
        validate_load_scenario_set(study, batch)
    positive_values = (
        ac_time_limit_seconds_per_solve,
        power_balance_tolerance_mva,
        limit_violation_tolerance,
    )
    if any(not math.isfinite(value) or value <= 0.0 for value in positive_values):
        raise ValueError("AC evaluation limits and tolerances must be positive")
    if (
        not math.isfinite(ac_relative_gap_tolerance)
        or ac_relative_gap_tolerance < 0.0
    ):
        raise ValueError("AC evaluation gap tolerance must be nonnegative")
    if not 0.0 < cvar_level < 1.0:
        raise ValueError("CVaR level must lie in (0, 1)")
    if (
        isinstance(minimum_batch_count, bool)
        or not isinstance(minimum_batch_count, int)
        or minimum_batch_count <= 0
    ):
        raise ValueError("minimum batch count must be a positive integer")


def _validate_oos_checkpoint(
    checkpoint,
    *,
    requests,
    policies,
    batches,
    evaluation_role,
    cvar_level,
    ac_time_limit_seconds_per_solve,
    ac_relative_gap_tolerance,
    power_balance_tolerance_mva,
    limit_violation_tolerance,
    workers_requested,
    workers_effective,
    backend,
    solver_threads,
):
    if checkpoint is None:
        return
    expected_metadata = {
        "evaluation_role": evaluation_role,
        "batch_fingerprints": tuple(batch.fingerprint for batch in batches),
        "scenarios_per_batch": len(batches[0].scenarios),
        "cvar_level": cvar_level,
        "ac_time_limit_seconds_per_solve": (
            ac_time_limit_seconds_per_solve
        ),
        "ac_relative_gap_tolerance": ac_relative_gap_tolerance,
        "power_balance_tolerance_mva": power_balance_tolerance_mva,
        "limit_violation_tolerance": limit_violation_tolerance,
        "parallel_workers_requested": workers_requested,
        "parallel_workers_effective": workers_effective,
        "parallel_backend": backend,
        "ac_solver_threads_per_worker": solver_threads,
        "policies": tuple(policies),
    }
    for key, value in expected_metadata.items():
        if getattr(checkpoint, key) != value:
            raise ValueError(f"OOS checkpoint identity mismatch: {key}")
    rows = checkpoint.scenario_rows
    batch_width = len(policies) * len(batches[0].scenarios)
    if len(rows) > len(requests) or len(rows) % batch_width != 0:
        raise ValueError(
            "OOS checkpoint rows must cover a complete ordered batch prefix"
        )
    for request, row in zip(requests, rows):
        scenario = request.batch.scenarios[request.scenario_index]
        expected_identity = {
            "batch_index": request.batch_index,
            "batch_fingerprint": request.batch.fingerprint,
            "scenario_index": request.scenario_index,
            "scenario_name": scenario.name,
            "scenario_factor_sha256": scenario.factor_sha256,
            "policy_name": request.policy.name,
            "tap_vector": request.policy.tap_vector,
        }
        if any(
            getattr(row, key) != value
            for key, value in expected_identity.items()
        ):
            raise ValueError("OOS checkpoint row identity mismatch")
        _validate_cached_oos_row(
            row,
            relative_gap_tolerance=ac_relative_gap_tolerance,
            balance_tolerance=power_balance_tolerance_mva,
            limit_tolerance=limit_violation_tolerance,
        )


def _validate_cached_oos_row(
    row,
    *,
    relative_gap_tolerance,
    balance_tolerance,
    limit_tolerance,
):
    if not isinstance(row.solver_status, str) or not row.solver_status:
        raise ValueError("OOS checkpoint solver status is invalid")
    if row.outcome not in {
        "AC_FEASIBLE",
        "PROVEN_AC_INFEASIBLE",
        "UNRESOLVED",
    }:
        raise ValueError("OOS checkpoint outcome is invalid")
    if not isinstance(row.cost_certified, bool):
        raise ValueError("OOS checkpoint cost flag is invalid")
    optional_values = (
        row.objective,
        row.lower_bound,
        row.relative_gap,
        row.max_power_balance_residual_mva,
        row.max_limit_violation,
        row.runtime_seconds,
    )
    if any(
        value is not None
        and (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(float(value))
        )
        for value in optional_values
    ):
        raise ValueError("OOS checkpoint row contains a non-finite value")
    if any(
        value is not None and value < 0.0
        for value in (
            row.relative_gap,
            row.max_power_balance_residual_mva,
            row.max_limit_violation,
            row.runtime_seconds,
        )
    ):
        raise ValueError("OOS checkpoint row contains a negative audit value")
    expected_outcome = (
        "PROVEN_AC_INFEASIBLE"
        if row.solver_status == "INFEASIBLE"
        else "AC_FEASIBLE"
        if (
            row.objective is not None
            and row.max_power_balance_residual_mva is not None
            and row.max_limit_violation is not None
            and row.max_power_balance_residual_mva <= balance_tolerance
            and row.max_limit_violation <= limit_tolerance
        )
        else "UNRESOLVED"
    )
    if row.outcome != expected_outcome:
        raise ValueError("OOS checkpoint row outcome is inconsistent")
    expected_certification = _cost_is_certified(
        solver_status=row.solver_status,
        outcome=row.outcome,
        objective=row.objective,
        lower_bound=row.lower_bound,
        relative_gap=row.relative_gap,
        relative_gap_tolerance=relative_gap_tolerance,
    )
    if row.cost_certified is not expected_certification:
        raise ValueError("OOS checkpoint cost certification is inconsistent")


def _solve_oos_ac_batch(
    requests,
    *,
    time_limit_seconds,
    relative_gap_tolerance,
    parallel_workers,
    parallel_backend,
    solver_threads_per_worker,
    solve_ac,
    progress_interval=None,
    progress_callback=None,
):
    ordered_requests = tuple(requests)
    if not ordered_requests:
        raise ValueError("OOS AC batch requires at least one request")
    workers = _positive_integer(
        parallel_workers,
        label="OOS AC parallel workers",
    )
    threads = _positive_integer(
        solver_threads_per_worker,
        label="OOS AC solver threads per worker",
    )
    backend = _normalise_parallel_backend(parallel_backend, workers)
    effective_workers = min(workers, len(ordered_requests))
    effective_backend = "sequential" if effective_workers == 1 else backend
    custom_solver = solve_ac is not solve_fixed_tap_acopf
    if progress_callback is not None:
        progress_interval = _positive_integer(
            progress_interval,
            label="OOS progress interval",
        )
    elif progress_interval is not None:
        raise ValueError("OOS progress interval requires a callback")
    if custom_solver and effective_backend != "sequential":
        raise ValueError(
            "custom OOS AC solver injection supports sequential execution only"
        )
    if custom_solver and threads != 1:
        raise ValueError(
            "custom OOS AC solver injection requires one declared solver thread"
        )
    tasks = tuple(
        _OOSACTask(
            study=request.batch.scenarios[request.scenario_index].study,
            tap_vector=request.policy.tap_vector,
            time_limit_seconds=time_limit_seconds,
            relative_gap_tolerance=relative_gap_tolerance,
            solver_threads=threads,
        )
        for request in ordered_requests
    )
    start = time.perf_counter()
    records: list[_OOSACRecord] = []
    pool: ProcessPoolExecutor | None = None
    try:
        wave_start = 0
        while wave_start < len(tasks):
            wave_end = min(wave_start + effective_workers, len(tasks))
            if progress_interval is not None:
                next_boundary = (
                    wave_start // progress_interval + 1
                ) * progress_interval
                wave_end = min(wave_end, next_boundary)
            wave = tasks[wave_start:wave_end]
            if effective_backend == "sequential":
                records.extend(
                    _execute_custom_oos_ac_task(task, solve_ac)
                    if custom_solver else _execute_oos_ac_task(task)
                    for task in wave
                )
            else:
                if pool is None:
                    pool = ProcessPoolExecutor(
                        max_workers=effective_workers,
                        mp_context=multiprocessing.get_context("spawn"),
                    )
                futures = tuple(
                    pool.submit(_execute_oos_ac_task, task) for task in wave
                )
                records.extend(future.result() for future in futures)
            wave_start = wave_end
            if (
                progress_callback is not None
                and (
                    len(records) % progress_interval == 0
                    or len(records) == len(tasks)
                )
            ):
                progress_callback(_OOSACBatch(
                    records=tuple(records),
                    wall_seconds=time.perf_counter() - start,
                    work_seconds=sum(
                        record.wall_seconds for record in records
                    ),
                    workers_requested=workers,
                    workers_effective=effective_workers,
                    backend=effective_backend,
                    solver_threads_per_worker=threads,
                    worker_failure_count=sum(
                        record.worker_error is not None
                        for record in records
                    ),
                ))
    finally:
        if pool is not None:
            pool.shutdown(wait=True, cancel_futures=False)
    wall_seconds = time.perf_counter() - start
    if len(records) != len(tasks):
        raise RuntimeError("OOS AC batch returned the wrong request width")
    return _OOSACBatch(
        records=tuple(records),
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


def _execute_oos_ac_task(task):
    task_start = time.perf_counter()
    result = solve_fixed_tap_acopf(
        task.study,
        task.tap_vector,
        time_limit_seconds=task.time_limit_seconds,
        relative_gap_tolerance=task.relative_gap_tolerance,
        solve_options=MatpowerACOPFSolveOptions(threads=task.solver_threads),
    )
    return _OOSACRecord(
        result=result,
        wall_seconds=time.perf_counter() - task_start,
    )


def _execute_custom_oos_ac_task(task, solve_ac):
    task_start = time.perf_counter()
    result = solve_ac(
        task.study,
        task.tap_vector,
        time_limit_seconds=task.time_limit_seconds,
        relative_gap_tolerance=task.relative_gap_tolerance,
    )
    return _OOSACRecord(
        result=result,
        wall_seconds=time.perf_counter() - task_start,
    )


def _positive_integer(value, *, label):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{label} must be a positive integer")
    return value


def _normalise_parallel_backend(value, workers):
    if value not in {"auto", "sequential", "spawn_process"}:
        raise ValueError(
            "OOS AC parallel backend must be auto, sequential, or spawn_process"
        )
    if workers == 1:
        return "sequential"
    if value == "sequential":
        raise ValueError(
            "sequential OOS AC backend requires exactly one worker"
        )
    return "spawn_process"


def _fixed_tap_policy_from_record(value):
    expected = {field.name for field in fields(FixedTapPolicy)}
    if not isinstance(value, Mapping) or set(value) != expected:
        raise ValueError("OOS checkpoint policy schema is invalid")
    tap_vector = value["tap_vector"]
    if (
        not isinstance(tap_vector, list)
        or any(
            isinstance(tap, bool) or not isinstance(tap, int)
            for tap in tap_vector
        )
    ):
        raise ValueError("OOS checkpoint policy tap vector is invalid")
    values = dict(value)
    values["tap_vector"] = tuple(tap_vector)
    try:
        return FixedTapPolicy(**values)
    except TypeError as exc:
        raise ValueError("OOS checkpoint policy field types are invalid") from exc


def _oos_scenario_row_from_record(value):
    expected = {field.name for field in fields(OutOfSampleScenarioRow)}
    if not isinstance(value, Mapping) or set(value) != expected:
        raise ValueError("OOS checkpoint scenario-row schema is invalid")
    tap_vector = value["tap_vector"]
    if (
        not isinstance(tap_vector, list)
        or any(
            isinstance(tap, bool) or not isinstance(tap, int)
            for tap in tap_vector
        )
    ):
        raise ValueError("OOS checkpoint row tap vector is invalid")
    for key in ("batch_index", "scenario_index"):
        item = value[key]
        if isinstance(item, bool) or not isinstance(item, int) or item < 0:
            raise ValueError(f"OOS checkpoint row {key} is invalid")
    values = dict(value)
    values["tap_vector"] = tuple(tap_vector)
    try:
        return OutOfSampleScenarioRow(**values)
    except TypeError as exc:
        raise ValueError("OOS checkpoint row field types are invalid") from exc


def _scenario_row(
    batch_index,
    batch,
    scenario_index,
    policy,
    ac_result,
    relative_gap_tolerance,
    balance_tolerance,
    limit_tolerance,
):
    objective = _finite_or_none(ac_result.objective)
    lower_bound = _finite_or_none(getattr(ac_result, "lower_bound", None))
    relative_gap = _finite_nonnegative_or_none(
        getattr(ac_result, "relative_gap", None)
    )
    balance = _finite_or_none(ac_result.max_power_balance_residual_mva)
    violation = _finite_or_none(ac_result.max_limit_violation)
    if ac_result.status == "INFEASIBLE":
        outcome: ScenarioOutcome = "PROVEN_AC_INFEASIBLE"
    elif (
        objective is not None
        and balance is not None
        and violation is not None
        and balance <= balance_tolerance
        and violation <= limit_tolerance
    ):
        outcome = "AC_FEASIBLE"
    else:
        outcome = "UNRESOLVED"
    cost_certified = _cost_is_certified(
        solver_status=str(ac_result.status),
        outcome=outcome,
        objective=objective,
        lower_bound=lower_bound,
        relative_gap=relative_gap,
        relative_gap_tolerance=relative_gap_tolerance,
    )
    scenario = batch.scenarios[scenario_index]
    return OutOfSampleScenarioRow(
        batch_index=batch_index,
        batch_fingerprint=batch.fingerprint,
        scenario_index=scenario_index,
        scenario_name=scenario.name,
        scenario_factor_sha256=scenario.factor_sha256,
        policy_name=policy.name,
        tap_vector=policy.tap_vector,
        solver_status=str(ac_result.status),
        outcome=outcome,
        objective=objective if outcome == "AC_FEASIBLE" else None,
        lower_bound=lower_bound,
        relative_gap=relative_gap,
        cost_certified=cost_certified,
        max_power_balance_residual_mva=balance,
        max_limit_violation=violation,
        runtime_seconds=_finite_nonnegative_or_none(ac_result.runtime_seconds),
    )


def _build_batch_metrics(
    policy_name,
    batch_index,
    batch_fingerprint,
    rows,
    cvar_level,
    balance_tolerance,
    limit_tolerance,
):
    count = len(rows)
    feasible = sum(row.outcome == "AC_FEASIBLE" for row in rows)
    cost_certified = sum(
        row.outcome == "AC_FEASIBLE" and row.cost_certified for row in rows
    )
    cost_uncertified = feasible - cost_certified
    infeasible = sum(row.outcome == "PROVEN_AC_INFEASIBLE" for row in rows)
    unresolved = count - feasible - infeasible
    balance_violations = sum(
        row.max_power_balance_residual_mva is not None
        and row.max_power_balance_residual_mva > balance_tolerance
        for row in rows
    )
    limit_violations = sum(
        row.max_limit_violation is not None
        and row.max_limit_violation > limit_tolerance
        for row in rows
    )
    costs = tuple(
        row.objective
        for row in rows
        if row.objective is not None and row.cost_certified
    )
    var, cvar = _empirical_var_cvar(costs, cvar_level)
    return PolicyBatchMetrics(
        policy_name=policy_name,
        batch_index=batch_index,
        batch_fingerprint=batch_fingerprint,
        scenario_count=count,
        feasible_count=feasible,
        cost_certified_count=cost_certified,
        cost_uncertified_feasible_count=cost_uncertified,
        proven_ac_infeasible_count=infeasible,
        unresolved_count=unresolved,
        power_balance_violation_count=balance_violations,
        limit_violation_count=limit_violations,
        ac_failure_rate=(infeasible + unresolved) / count,
        proven_ac_infeasibility_rate=infeasible / count,
        unresolved_rate=unresolved / count,
        power_balance_violation_rate=balance_violations / count,
        voltage_thermal_violation_rate=limit_violations / count,
        conditional_mean_cost=statistics.fmean(costs) if costs else None,
        conditional_worst_cost=max(costs) if costs else None,
        conditional_var_cost=var,
        conditional_cvar_cost=cvar,
    )


def _build_policy_summary(policy, rows, batch_metrics):
    costs = tuple(
        row.objective
        for row in rows
        if row.objective is not None and row.cost_certified
    )
    return PolicyOutOfSampleSummary(
        policy_name=policy.name,
        tap_vector=policy.tap_vector,
        source_method=policy.source_method,
        source_total_variation_radius=policy.source_total_variation_radius,
        training_scenario_set_fingerprint=(
            policy.training_scenario_set_fingerprint
        ),
        batch_count=len(batch_metrics),
        scenario_count=len(rows),
        feasible_count=sum(row.outcome == "AC_FEASIBLE" for row in rows),
        cost_certified_count=sum(
            row.outcome == "AC_FEASIBLE" and row.cost_certified for row in rows
        ),
        cost_uncertified_feasible_count=sum(
            row.outcome == "AC_FEASIBLE" and not row.cost_certified
            for row in rows
        ),
        proven_ac_infeasible_count=sum(
            row.outcome == "PROVEN_AC_INFEASIBLE" for row in rows
        ),
        unresolved_count=sum(row.outcome == "UNRESOLVED" for row in rows),
        mean_batch_ac_failure_rate=statistics.fmean(
            metrics.ac_failure_rate for metrics in batch_metrics
        ),
        mean_batch_proven_ac_infeasibility_rate=statistics.fmean(
            metrics.proven_ac_infeasibility_rate for metrics in batch_metrics
        ),
        mean_batch_unresolved_rate=statistics.fmean(
            metrics.unresolved_rate for metrics in batch_metrics
        ),
        mean_batch_power_balance_violation_rate=statistics.fmean(
            metrics.power_balance_violation_rate for metrics in batch_metrics
        ),
        mean_batch_voltage_thermal_violation_rate=statistics.fmean(
            metrics.voltage_thermal_violation_rate for metrics in batch_metrics
        ),
        pooled_conditional_mean_cost=(
            statistics.fmean(costs) if costs else None
        ),
        mean_batch_conditional_worst_cost=_mean_optional(
            metrics.conditional_worst_cost for metrics in batch_metrics
        ),
        mean_batch_conditional_cvar_cost=_mean_optional(
            metrics.conditional_cvar_cost for metrics in batch_metrics
        ),
    )


def _batch_metric_values(evaluation, policy_name, metric):
    if policy_name not in evaluation.summaries_by_policy:
        raise ValueError(f"unknown policy in paired comparison: {policy_name}")
    values = ()
    for row in evaluation.batch_metrics:
        if row.policy_name != policy_name:
            continue
        value = getattr(row, metric)
        if value is None:
            raise ValueError(
                f"paired metric {metric} is undefined for {policy_name}"
            )
        values += ((row.batch_index, float(value)),)
    return values


def _common_feasible_costs(evaluation, baseline_policy_name, policy_name):
    baseline = {
        (row.batch_index, row.scenario_index): row.objective
        for row in evaluation.scenario_rows
        if row.policy_name == baseline_policy_name and row.objective is not None
    }
    candidate = {
        (row.batch_index, row.scenario_index): row.objective
        for row in evaluation.scenario_rows
        if row.policy_name == policy_name and row.objective is not None
    }
    common_keys = tuple(sorted(set(baseline) & set(candidate)))
    if not common_keys:
        return 0, None, None
    return (
        len(common_keys),
        statistics.fmean(baseline[key] for key in common_keys),
        statistics.fmean(candidate[key] for key in common_keys),
    )


def _empirical_var_cvar(values, level):
    if not values:
        return None, None
    ordered = tuple(sorted(float(value) for value in values))
    count = len(ordered)
    quantile_index = max(0, math.ceil(level * count) - 1)
    var = ordered[quantile_index]
    tail_mass = 1.0 - level
    point_mass = 1.0 / count
    remaining = tail_mass
    weighted_sum = 0.0
    for value in reversed(ordered):
        weight = min(point_mass, remaining)
        weighted_sum += weight * value
        remaining -= weight
        if remaining <= 1e-15:
            break
    return var, weighted_sum / tail_mass


def _mean_optional(values):
    items = tuple(values)
    if not items or any(value is None for value in items):
        return None
    return statistics.fmean(items)


def _finite_or_none(value):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _finite_nonnegative_or_none(value):
    number = _finite_or_none(value)
    return number if number is not None and number >= 0.0 else None


def _cost_is_certified(
    *,
    solver_status,
    outcome,
    objective,
    lower_bound,
    relative_gap,
    relative_gap_tolerance,
):
    if outcome != "AC_FEASIBLE" or objective is None:
        return False
    if solver_status == "OPTIMAL":
        return True
    if lower_bound is None or relative_gap is None:
        return False
    scale = max(abs(objective), 1.0)
    if lower_bound > objective + 1e-10 * scale:
        return False
    audited_gap = max(0.0, objective - lower_bound) / max(abs(objective), 1e-12)
    return (
        relative_gap <= relative_gap_tolerance + 1e-12
        and audited_gap <= relative_gap_tolerance + 1e-12
    )
