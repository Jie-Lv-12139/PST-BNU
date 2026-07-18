from __future__ import annotations

import math
import multiprocessing
import statistics
import time
from concurrent.futures import ProcessPoolExecutor

from scipy.stats import t as student_t

from .matpower_acopf import MatpowerACOPFSolveOptions, solve_fixed_tap_acopf


PHYSICAL_TOLERANCE = 1e-6


def run_case30_stress_oos_batch(
    batch_index,
    batch,
    tap_vectors,
    *,
    initial_time_limit_seconds,
    retry_time_limit_seconds,
    terminal_time_limit_seconds,
    paired_objective_consistency_threshold,
    cvar_level,
    terminal_quality_max_rounds,
    workers,
    run_tasks=None,
):
    taps = tuple(tuple(int(value) for value in tap) for tap in tap_vectors)
    if len(taps) != 2 or taps[0] == taps[1]:
        raise ValueError("stress OOS batch requires two distinct policies")
    if len(batch.scenarios) < 2:
        raise ValueError("stress OOS batch requires at least two scenarios")
    task_runner = run_tasks or _run_tasks
    initial_tasks = _tasks_for_indices(
        batch_index,
        batch,
        taps,
        range(len(batch.scenarios)),
        initial_time_limit_seconds,
    )
    start = time.perf_counter()
    initial = tuple(task_runner(initial_tasks, workers))
    _validate_task_rows(initial_tasks, initial)
    rows = initial
    attempts = [
        _attempt_record("initial", initial_time_limit_seconds, initial)
    ]

    physical_retry_tasks = tuple(
        (*task[:-1], retry_time_limit_seconds)
        for task, row in zip(initial_tasks, rows)
        if row["physical_status"] != "PASS"
    )
    if physical_retry_tasks:
        retry_rows = tuple(task_runner(physical_retry_tasks, workers))
        _validate_task_rows(physical_retry_tasks, retry_rows)
        rows = _merge_rows(rows, retry_rows)
        attempts.append(_attempt_record(
            "physical_retry",
            retry_time_limit_seconds,
            retry_rows,
        ))

    flagged_before_retry, maximum_pair_before = paired_quality_indices(
        rows,
        taps,
        paired_objective_consistency_threshold,
    )
    paired_retry_tasks = _tasks_for_indices(
        batch_index,
        batch,
        taps,
        flagged_before_retry,
        retry_time_limit_seconds,
    )
    if paired_retry_tasks:
        paired_retry_rows = tuple(task_runner(paired_retry_tasks, workers))
        _validate_task_rows(paired_retry_tasks, paired_retry_rows)
        rows = _merge_rows(rows, paired_retry_rows)
        attempts.append(_attempt_record(
            "paired_quality_retry",
            retry_time_limit_seconds,
            paired_retry_rows,
        ))

    terminal_validated: set[int] = set()
    terminal_round_count = 0
    for round_index in range(terminal_quality_max_rounds):
        tail_targets = tail_quality_indices(rows, taps, cvar_level)
        paired_targets, _ = paired_quality_indices(
            rows,
            taps,
            paired_objective_consistency_threshold,
        )
        targets = set(tail_targets).union(paired_targets)
        new_targets = tuple(sorted(targets - terminal_validated))
        if not new_targets:
            break
        terminal_tasks = _tasks_for_indices(
            batch_index,
            batch,
            taps,
            new_targets,
            terminal_time_limit_seconds,
        )
        terminal_rows = tuple(task_runner(terminal_tasks, workers))
        _validate_task_rows(terminal_tasks, terminal_rows)
        rows = _merge_rows(rows, terminal_rows)
        terminal_validated.update(new_targets)
        terminal_round_count = round_index + 1
        attempts.append(_attempt_record(
            f"terminal_tail_and_pair_quality_round_{round_index + 1}",
            terminal_time_limit_seconds,
            terminal_rows,
        ))

    final_tail_targets = tail_quality_indices(rows, taps, cvar_level)
    final_flagged, maximum_pair_after = paired_quality_indices(
        rows,
        taps,
        paired_objective_consistency_threshold,
    )
    terminal_targets = set(final_tail_targets).union(final_flagged)
    terminal_membership_closed = terminal_targets.issubset(terminal_validated)
    physical_complete = all(
        row["physical_status"] == "PASS" for row in rows
    )
    worker_failure_count = sum(
        row["worker_error"] is not None
        for attempt in attempts
        for row in attempt.pop("_rows")
    )
    elapsed = time.perf_counter() - start
    solver_work = sum(
        float(attempt["solver_work_seconds"])
        for attempt in attempts
    )
    return {
        "batch_index": int(batch_index),
        "batch_fingerprint": batch.fingerprint,
        "scenario_count": len(batch.scenarios),
        "physical_complete": physical_complete,
        "paired_quality_complete": not final_flagged,
        "terminal_quality_membership_closed": terminal_membership_closed,
        "quality_complete": bool(
            physical_complete
            and not final_flagged
            and terminal_membership_closed
            and worker_failure_count == 0
        ),
        "paired_quality_flagged_indices_before_retry": list(
            flagged_before_retry
        ),
        "paired_quality_flagged_indices_after_terminal": list(final_flagged),
        "tail_quality_scenario_indices": list(final_tail_targets),
        "terminal_validated_scenario_indices": sorted(terminal_validated),
        "terminal_quality_round_count": terminal_round_count,
        "maximum_paired_objective_difference_before_retry": (
            maximum_pair_before
        ),
        "maximum_paired_objective_difference_after_terminal": (
            maximum_pair_after
        ),
        "globally_cost_certified_row_count": sum(
            row["globally_cost_certified"] for row in rows
        ),
        "worker_failure_count": worker_failure_count,
        "ac_oracle_calls": sum(
            int(attempt["ac_oracle_calls"]) for attempt in attempts
        ),
        "batch_wall_seconds": elapsed,
        "solver_work_seconds": solver_work,
        "attempts": attempts,
        "ac_rows": list(rows),
    }


def summarize_case30_stress_oos(
    batch_records,
    *,
    baseline_tap_vector,
    candidate_tap_vector,
    cvar_level,
    confidence_level,
    maximum_mean_cost_increase_fraction,
    minimum_batch_count,
):
    batches = tuple(batch_records)
    baseline = tuple(baseline_tap_vector)
    candidate = tuple(candidate_tap_vector)
    if not batches:
        raise ValueError("stress OOS summary requires at least one batch")
    ordered_indices = tuple(int(row["batch_index"]) for row in batches)
    if ordered_indices != tuple(range(len(batches))):
        raise ValueError("stress OOS batches must be contiguous and ordered")
    physical_complete = all(row["physical_complete"] for row in batches)
    quality_complete = all(row["quality_complete"] for row in batches)
    batch_metrics = []
    if physical_complete:
        for batch in batches:
            rows = tuple(batch["ac_rows"])
            costs = {
                tap: tuple(
                    float(row["objective"])
                    for row in rows
                    if tuple(row["tap_vector"]) == tap
                )
                for tap in (baseline, candidate)
            }
            if any(
                len(values) != int(batch["scenario_count"])
                for values in costs.values()
            ):
                raise ValueError("stress OOS batch has incomplete policy rows")
            baseline_mean = statistics.fmean(costs[baseline])
            candidate_mean = statistics.fmean(costs[candidate])
            baseline_cvar = empirical_cvar(costs[baseline], cvar_level)
            candidate_cvar = empirical_cvar(costs[candidate], cvar_level)
            batch_metrics.append({
                "batch_index": int(batch["batch_index"]),
                "batch_fingerprint": batch["batch_fingerprint"],
                "baseline_mean_cost": baseline_mean,
                "candidate_mean_cost": candidate_mean,
                "candidate_minus_baseline_mean_cost": (
                    candidate_mean - baseline_mean
                ),
                "baseline_conditional_cvar": baseline_cvar,
                "candidate_conditional_cvar": candidate_cvar,
                "candidate_minus_baseline_conditional_cvar": (
                    candidate_cvar - baseline_cvar
                ),
            })
    baseline_pooled = (
        statistics.fmean(row["baseline_mean_cost"] for row in batch_metrics)
        if batch_metrics else None
    )
    candidate_pooled = (
        statistics.fmean(row["candidate_mean_cost"] for row in batch_metrics)
        if batch_metrics else None
    )
    mean_increase = (
        (candidate_pooled - baseline_pooled) / baseline_pooled
        if baseline_pooled is not None and baseline_pooled != 0.0
        else None
    )
    mean_interval = paired_interval(
        (
            row["candidate_minus_baseline_mean_cost"]
            for row in batch_metrics
        ),
        confidence_level,
    )
    cvar_interval = paired_interval(
        (
            row["candidate_minus_baseline_conditional_cvar"]
            for row in batch_metrics
        ),
        confidence_level,
    )
    batch_requirement_met = len(batches) >= minimum_batch_count
    decision_available = bool(
        physical_complete
        and quality_complete
        and batch_requirement_met
        and cvar_interval is not None
        and mean_increase is not None
    )
    positive = bool(
        decision_available
        and mean_increase <= maximum_mean_cost_increase_fraction
        and cvar_interval["mean_candidate_minus_baseline"] < 0.0
        and cvar_interval["confidence_interval_upper"] < 0.0
    )
    if positive:
        gate = "PASS"
    elif decision_available:
        gate = "NO_DRO_BENEFIT"
    else:
        gate = "PARTIAL"
    all_rows = tuple(
        row for batch in batches for row in batch["ac_rows"]
    )
    return {
        "status": gate,
        "decision_rule": (
            "candidate mean-cost increase at most the frozen cap and paired "
            "two-sided 95% upper confidence bound of candidate-minus-SAA "
            "batch CVaR_0.95 below zero"
        ),
        "evidence_scope": (
            "COMMON_RANDOM_NUMBER_PHYSICAL_AC_FEASIBLE_INCUMBENTS_WITH_"
            "SYMMETRIC_TAIL_QUALITY_CONTROL_NOT_GLOBAL_AC_OPTIMALITY"
        ),
        "batch_count": len(batches),
        "minimum_batch_count": minimum_batch_count,
        "batch_requirement_met": batch_requirement_met,
        "scenarios_per_batch": int(batches[0]["scenario_count"]),
        "physical_complete": physical_complete,
        "quality_complete": quality_complete,
        "global_cost_certification_complete": all(
            row["globally_cost_certified"] for row in all_rows
        ),
        "globally_cost_certified_row_count": sum(
            row["globally_cost_certified"] for row in all_rows
        ),
        "worker_failure_count": sum(
            int(batch["worker_failure_count"]) for batch in batches
        ),
        "ac_oracle_calls": sum(
            int(batch["ac_oracle_calls"]) for batch in batches
        ),
        "wall_seconds": sum(
            float(batch["batch_wall_seconds"]) for batch in batches
        ),
        "solver_work_seconds": sum(
            float(batch["solver_work_seconds"]) for batch in batches
        ),
        "maximum_power_balance_residual_mva": _finite_max(
            row["max_power_balance_residual_mva"] for row in all_rows
        ),
        "maximum_limit_violation": _finite_max(
            row["max_limit_violation"] for row in all_rows
        ),
        "maximum_paired_objective_difference": max(
            float(batch["maximum_paired_objective_difference_after_terminal"])
            for batch in batches
        ),
        "baseline_pooled_mean_cost": baseline_pooled,
        "candidate_pooled_mean_cost": candidate_pooled,
        "candidate_mean_cost_increase_fraction": mean_increase,
        "maximum_mean_cost_increase_fraction": (
            maximum_mean_cost_increase_fraction
        ),
        "paired_mean_cost_comparison": mean_interval,
        "paired_conditional_cvar_comparison": cvar_interval,
        "batch_metrics": batch_metrics,
    }


def paired_quality_indices(rows, tap_vectors, threshold):
    taps = tuple(tuple(value for value in tap) for tap in tap_vectors)
    by_key = {_row_key(row): row for row in rows}
    scenario_indices = sorted({key[1] for key in by_key})
    flagged = set()
    maximum = 0.0
    batch_indices = {key[0] for key in by_key}
    if len(batch_indices) != 1:
        raise ValueError("paired quality rows must belong to one batch")
    batch_index = next(iter(batch_indices))
    for scenario_index in scenario_indices:
        pair = tuple(
            by_key.get((batch_index, scenario_index, tap)) for tap in taps
        )
        if any(
            row is None
            or row["physical_status"] != "PASS"
            or row["objective"] is None
            for row in pair
        ):
            flagged.add(scenario_index)
            continue
        difference = abs(float(pair[1]["objective"]) - float(pair[0]["objective"]))
        maximum = max(maximum, difference)
        if difference > threshold:
            flagged.add(scenario_index)
    return tuple(sorted(flagged)), maximum


def tail_quality_indices(rows, tap_vectors, cvar_level):
    taps = tuple(tuple(value for value in tap) for tap in tap_vectors)
    by_tap = {
        tap: tuple(
            row for row in rows
            if tuple(row["tap_vector"]) == tap
            and row["physical_status"] == "PASS"
            and row["objective"] is not None
        )
        for tap in taps
    }
    counts = {len(values) for values in by_tap.values()}
    if len(counts) != 1 or not counts or next(iter(counts)) == 0:
        return ()
    count = next(iter(counts))
    tail_count = max(1, math.ceil((1.0 - cvar_level) * count - 1e-12))
    indices = set()
    for values in by_tap.values():
        ordered = sorted(
            values,
            key=lambda row: (-float(row["objective"]), int(row["scenario_index"])),
        )
        indices.update(int(row["scenario_index"]) for row in ordered[:tail_count])
    return tuple(sorted(indices))


def empirical_cvar(values, level):
    ordered = tuple(sorted(float(value) for value in values))
    if not ordered:
        raise ValueError("empirical CVaR requires observations")
    if not 0.0 < level < 1.0:
        raise ValueError("empirical CVaR level must lie in (0,1)")
    tail_mass = 1.0 - level
    point_mass = 1.0 / len(ordered)
    remaining = tail_mass
    weighted_sum = 0.0
    for value in reversed(ordered):
        weight = min(point_mass, remaining)
        weighted_sum += weight * value
        remaining -= weight
        if remaining <= 1e-15:
            break
    return weighted_sum / tail_mass


def paired_interval(values, confidence_level):
    observations = tuple(float(value) for value in values)
    if len(observations) < 2:
        return None
    mean = statistics.fmean(observations)
    deviation = statistics.stdev(observations)
    if deviation <= 1e-15:
        lower = upper = mean
        effect = 0.0 if abs(mean) <= 1e-15 else None
    else:
        critical = float(student_t.ppf(
            1.0 - (1.0 - confidence_level) / 2.0,
            len(observations) - 1,
        ))
        half_width = critical * deviation / math.sqrt(len(observations))
        lower = mean - half_width
        upper = mean + half_width
        effect = mean / deviation
    return {
        "batch_count": len(observations),
        "confidence_level": confidence_level,
        "mean_candidate_minus_baseline": mean,
        "confidence_interval_lower": lower,
        "confidence_interval_upper": upper,
        "paired_standardized_effect_dz": effect,
    }


def _tasks_for_indices(batch_index, batch, taps, indices, time_limit):
    return tuple(
        (
            int(batch_index),
            int(scenario_index),
            batch.scenarios[int(scenario_index)],
            tap,
            float(time_limit),
        )
        for scenario_index in sorted(set(indices))
        for tap in taps
    )


def _run_tasks(tasks, workers):
    if not tasks:
        return ()
    with ProcessPoolExecutor(
        max_workers=min(int(workers), len(tasks)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        return tuple(pool.map(_solve_task, tasks))


def _solve_task(task):
    batch_index, scenario_index, scenario, tap_vector, time_limit = task
    start = time.perf_counter()
    try:
        result = solve_fixed_tap_acopf(
            scenario.study,
            tap_vector,
            time_limit_seconds=time_limit,
            relative_gap_tolerance=1e-6,
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=1,
            ),
        )
    except Exception as exc:  # pragma: no cover - solver boundary
        return {
            "batch_index": batch_index,
            "scenario_index": scenario_index,
            "scenario_name": scenario.name,
            "scenario_factor_sha256": scenario.factor_sha256,
            "tap_vector": list(tap_vector),
            "solver_status": "WORKER_FAILURE",
            "objective": None,
            "lower_bound": None,
            "relative_gap": None,
            "max_power_balance_residual_mva": None,
            "max_limit_violation": None,
            "runtime_seconds": time.perf_counter() - start,
            "physical_status": "PARTIAL",
            "globally_cost_certified": False,
            "worker_error": f"{type(exc).__name__}: {exc}",
        }
    objective = _finite_or_none(result.objective)
    lower_bound = _finite_or_none(result.lower_bound)
    relative_gap = _finite_or_none(result.relative_gap)
    balance = _finite_or_none(result.max_power_balance_residual_mva)
    violation = _finite_or_none(result.max_limit_violation)
    physical = bool(
        objective is not None
        and balance is not None
        and violation is not None
        and balance <= PHYSICAL_TOLERANCE
        and violation <= PHYSICAL_TOLERANCE
    )
    certified = bool(
        physical
        and (
            result.status == "OPTIMAL"
            or (
                relative_gap is not None
                and relative_gap <= 1e-6
                and lower_bound is not None
                and max(0.0, objective - lower_bound)
                / max(abs(objective), 1e-12)
                <= 1e-6
            )
        )
    )
    return {
        "batch_index": batch_index,
        "scenario_index": scenario_index,
        "scenario_name": scenario.name,
        "scenario_factor_sha256": scenario.factor_sha256,
        "tap_vector": list(tap_vector),
        "solver_status": result.status,
        "objective": objective,
        "lower_bound": lower_bound,
        "relative_gap": relative_gap,
        "max_power_balance_residual_mva": balance,
        "max_limit_violation": violation,
        "runtime_seconds": _finite_or_none(result.runtime_seconds),
        "physical_status": "PASS" if physical else "PARTIAL",
        "globally_cost_certified": certified,
        "worker_error": None,
    }


def _validate_task_rows(tasks, rows):
    if len(tasks) != len(rows):
        raise ValueError("stress OOS task result count mismatch")
    for task, row in zip(tasks, rows):
        expected = (int(task[0]), int(task[1]), tuple(task[3]))
        if _row_key(row) != expected:
            raise ValueError("stress OOS task result order mismatch")
        if row["scenario_factor_sha256"] != task[2].factor_sha256:
            raise ValueError("stress OOS task factor hash mismatch")


def _merge_rows(current_rows, candidate_rows):
    candidates = {_row_key(row): row for row in candidate_rows}
    return tuple(
        _prefer_lower_physical(row, candidates[_row_key(row)])
        if _row_key(row) in candidates else row
        for row in current_rows
    )


def _prefer_lower_physical(current, candidate):
    if candidate["physical_status"] != "PASS":
        return current
    if current["physical_status"] != "PASS":
        return candidate
    return (
        candidate
        if float(candidate["objective"]) < float(current["objective"])
        else current
    )


def _attempt_record(kind, time_limit, rows):
    records = tuple(rows)
    return {
        "attempt_kind": kind,
        "time_limit_seconds_per_solve": float(time_limit),
        "ac_oracle_calls": len(records),
        "physical_pass_count": sum(
            row["physical_status"] == "PASS" for row in records
        ),
        "solver_work_seconds": sum(
            float(row["runtime_seconds"] or 0.0) for row in records
        ),
        "_rows": records,
    }


def _row_key(row):
    return (
        int(row["batch_index"]),
        int(row["scenario_index"]),
        tuple(row["tap_vector"]),
    )


def _finite_or_none(value):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _finite_max(values):
    finite = tuple(
        value
        for value in (_finite_or_none(item) for item in values)
        if value is not None
    )
    return max(finite, default=None)
