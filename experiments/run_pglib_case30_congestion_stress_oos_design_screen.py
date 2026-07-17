#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import math
import multiprocessing
import statistics
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

from scipy.stats import t as student_t

from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_congestion_stress import (
    CongestionStressDistributionConfig,
    build_congestion_stress_distribution_batches,
)
from pst_decomp.matpower_network import PSTDevice
from pst_decomp.pglib_small_case_matrix import build_named_publication_study


REFERENCE = Path(
    "results/experiments/pglib_case30_pst2_comparators_pilot.json"
)
PHYSICAL_SCREEN = Path(
    "results/experiments/"
    "pglib_case30_pst2_congestion_stress_ac_screen-s1710.json"
)
NOMINAL_TRAINING = Path(
    "results/experiments/"
    "pglib_case30_pst2_congestion_stress_m_training-"
    "rho0p0-main1950-certreserve500-s1710.json"
)
ROBUST_TRAINING = Path(
    "results/experiments/"
    "pglib_case30_pst2_congestion_stress_m_training-"
    "rho0p2-main2300-certreserve300-final-ac-recovery-s1710.json"
)
SOURCE_SHA256 = {
    PHYSICAL_SCREEN: (
        "51969a513cfdacd1fbf8aa0f8e0b6475a3e32664cbd76cda11c153b1710a1650"
    ),
    NOMINAL_TRAINING: (
        "0381b9a6f66341aee5306342319e95fbe34f7fb85a3348ac125617de03da3197"
    ),
    ROBUST_TRAINING: (
        "a1cbde86cc5e8ccd8791f3d36d914fd83b2fff5671d499c15e2d2ec74eda4d1d"
    ),
}
DEFAULT_OUTPUT = Path(
    "results/experiments/"
    "pglib_case30_pst2_congestion_stress_oos_design_screen-"
    "cal12x20-s2026071811.json"
)
PHYSICAL_TOLERANCE = 1e-6


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Screen the fixed case30 rho=0 and rho=0.2 policies on an "
            "independent congestion-stress design split."
        )
    )
    parser.add_argument("--batch-count", type=int, default=12)
    parser.add_argument("--scenarios-per-batch", type=int, default=20)
    parser.add_argument("--seed", type=int, default=2026071811)
    parser.add_argument("--jitter-weight", type=float, default=0.05)
    parser.add_argument("--time-limit-seconds", type=float, default=10.0)
    parser.add_argument(
        "--retry-time-limit-seconds",
        type=float,
        default=30.0,
    )
    parser.add_argument(
        "--paired-objective-consistency-threshold",
        type=float,
        default=1.0,
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--resume", action="store_true")
    return parser.parse_args()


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
        error = None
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
    physical = (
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
        "worker_error": error,
    }


def _finite_or_none(value):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _empirical_cvar(values, level=0.95):
    ordered = tuple(sorted(float(value) for value in values))
    if not ordered:
        return None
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


def _paired_interval(differences, confidence_level=0.95):
    values = tuple(float(value) for value in differences)
    if not values:
        return None
    mean = statistics.fmean(values)
    if len(values) == 1:
        return {
            "batch_count": 1,
            "mean_candidate_minus_baseline": mean,
            "confidence_level": confidence_level,
            "confidence_interval_lower": None,
            "confidence_interval_upper": None,
            "paired_standardized_effect_dz": None,
        }
    deviation = statistics.stdev(values)
    critical = float(
        student_t.ppf(
            1.0 - (1.0 - confidence_level) / 2.0,
            len(values) - 1,
        )
    )
    half_width = critical * deviation / math.sqrt(len(values))
    effect = (
        mean / deviation
        if deviation > 1e-15
        else (0.0 if abs(mean) <= 1e-15 else None)
    )
    return {
        "batch_count": len(values),
        "mean_candidate_minus_baseline": mean,
        "confidence_level": confidence_level,
        "confidence_interval_lower": mean - half_width,
        "confidence_interval_upper": mean + half_width,
        "paired_standardized_effect_dz": effect,
    }


def _load_source(path, expected_sha256):
    raw = path.read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    if actual != expected_sha256:
        raise ValueError(f"source artifact hash mismatch: {path}")
    return json.loads(raw), actual


def _source_taps():
    screen, screen_hash = _load_source(
        PHYSICAL_SCREEN,
        SOURCE_SHA256[PHYSICAL_SCREEN],
    )
    nominal, nominal_hash = _load_source(
        NOMINAL_TRAINING,
        SOURCE_SHA256[NOMINAL_TRAINING],
    )
    robust, robust_hash = _load_source(
        ROBUST_TRAINING,
        SOURCE_SHA256[ROBUST_TRAINING],
    )
    radius_taps = {
        float(row["radius"]): tuple(row["best_tap_vector"])
        for row in screen["radius_rows"]
    }
    nominal_tap = tuple(nominal["result"]["best_tap_vector"])
    robust_tap = tuple(robust["result"]["best_tap_vector"])
    if (
        nominal.get("pilot_closure_gate") != "PASS"
        or robust.get("pilot_closure_gate") != "PASS"
        or nominal_tap != radius_taps[0.0]
        or robust_tap != radius_taps[0.2]
        or nominal_tap == robust_tap
        or not any(robust_tap)
    ):
        raise ValueError("source artifacts do not close the two candidate policies")
    return nominal_tap, robust_tap, {
        str(PHYSICAL_SCREEN): screen_hash,
        str(NOMINAL_TRAINING): nominal_hash,
        str(ROBUST_TRAINING): robust_hash,
    }


def _task_key(task):
    return int(task[0]), int(task[1]), tuple(task[3])


def _row_key(row):
    return (
        int(row["batch_index"]),
        int(row["scenario_index"]),
        tuple(row["tap_vector"]),
    )


def _run_tasks(tasks, workers):
    if not tasks:
        return ()
    with ProcessPoolExecutor(
        max_workers=min(workers, len(tasks)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        return tuple(pool.map(_solve_task, tasks))


def _paired_quality_keys(rows, tap_vectors, threshold):
    by_key = {_row_key(row): row for row in rows}
    flagged = set()
    maximum_difference = 0.0
    for batch_index, scenario_index, _tap in by_key:
        costs = tuple(
            by_key[(batch_index, scenario_index, tap)]["objective"]
            for tap in tap_vectors
        )
        if any(value is None for value in costs):
            flagged.add((batch_index, scenario_index))
            continue
        difference = abs(float(costs[1]) - float(costs[0]))
        maximum_difference = max(maximum_difference, difference)
        if difference > threshold:
            flagged.add((batch_index, scenario_index))
    return frozenset(flagged), maximum_difference


def _prefer_lower_physical_row(current, candidate):
    if candidate["physical_status"] != "PASS":
        return current
    if current["physical_status"] != "PASS":
        return candidate
    return (
        candidate
        if candidate["objective"] < current["objective"]
        else current
    )


def _load_resume_rows(
    path,
    *,
    tasks,
    batches,
    config,
    source_hashes,
    nominal_tap,
    robust_tap,
):
    if not path.is_file():
        raise ValueError(f"resume artifact is missing: {path}")
    record = json.loads(path.read_text(encoding="utf-8"))
    expected = {
        "source_artifact_sha256": source_hashes,
        "generator_configuration": config.to_record(),
        "batch_fingerprints": [batch.fingerprint for batch in batches],
        "baseline_policy": {
            "name": "saa_rho0",
            "tap_vector": list(nominal_tap),
        },
        "candidate_policy": {
            "name": "dro_rho0p2",
            "tap_vector": list(robust_tap),
        },
    }
    for key, value in expected.items():
        if record.get(key) != value:
            raise ValueError(f"resume artifact identity mismatch: {key}")
    rows = tuple(record.get("ac_rows", ()))
    if len(rows) != len(tasks) or tuple(map(_row_key, rows)) != tuple(
        map(_task_key, tasks)
    ):
        raise ValueError("resume artifact AC rows do not cover the ordered requests")
    expected_factors = {
        (batch_index, scenario_index): scenario.factor_sha256
        for batch_index, batch in enumerate(batches)
        for scenario_index, scenario in enumerate(batch.scenarios)
    }
    if any(
        row["scenario_factor_sha256"]
        != expected_factors[(row["batch_index"], row["scenario_index"])]
        for row in rows
    ):
        raise ValueError("resume artifact scenario factors do not match")
    return record, rows


def main() -> int:
    args = _parse_args()
    if isinstance(args.batch_count, bool) or args.batch_count <= 0:
        raise ValueError("batch count must be positive")
    if isinstance(args.workers, bool) or args.workers <= 0:
        raise ValueError("worker count must be positive")
    if not math.isfinite(args.time_limit_seconds) or args.time_limit_seconds <= 0:
        raise ValueError("AC time limit must be positive")
    if (
        not math.isfinite(args.retry_time_limit_seconds)
        or args.retry_time_limit_seconds <= args.time_limit_seconds
    ):
        raise ValueError("retry AC time limit must exceed the first limit")
    if (
        not math.isfinite(args.paired_objective_consistency_threshold)
        or args.paired_objective_consistency_threshold <= 0.0
    ):
        raise ValueError("paired objective consistency threshold must be positive")
    nominal_tap, robust_tap, source_hashes = _source_taps()
    named = build_named_publication_study(
        "case30",
        pst_count=2,
        tap_values=(-1, 0, 1),
        placement_reference_artifact=REFERENCE,
    )
    study = replace(
        named.study,
        pst_devices=tuple(
            PSTDevice(device.branch_index, device.tap_values, 1.75)
            for device in named.study.pst_devices
        ),
    )
    config = CongestionStressDistributionConfig(
        scenario_count=args.scenarios_per_batch,
        seed=args.seed,
        jitter_weight=args.jitter_weight,
    )
    batches = build_congestion_stress_distribution_batches(
        study,
        role="CALIBRATION",
        config=config,
        batch_count=args.batch_count,
    )
    tap_vectors = (nominal_tap, robust_tap)
    tasks = tuple(
        (
            batch_index,
            scenario_index,
            scenario,
            tap_vector,
            args.time_limit_seconds,
        )
        for batch_index, batch in enumerate(batches)
        for scenario_index, scenario in enumerate(batch.scenarios)
        for tap_vector in tap_vectors
    )
    prior_record = None
    start = time.perf_counter()
    if args.resume:
        prior_record, first_rows = _load_resume_rows(
            args.output,
            tasks=tasks,
            batches=batches,
            config=config,
            source_hashes=source_hashes,
            nominal_tap=nominal_tap,
            robust_tap=robust_tap,
        )
        new_first_rows = ()
    else:
        first_rows = _run_tasks(tasks, args.workers)
        new_first_rows = first_rows
    retry_tasks = tuple(
        (*task[:-1], args.retry_time_limit_seconds)
        for task, row in zip(tasks, first_rows)
        if row["physical_status"] != "PASS"
    )
    retry_rows = _run_tasks(retry_tasks, args.workers)
    retry_by_key = {
        (
            int(row["batch_index"]),
            int(row["scenario_index"]),
            tuple(row["tap_vector"]),
        ): row
        for row in retry_rows
    }
    rows = tuple(
        retry_by_key.get(
            (
                int(row["batch_index"]),
                int(row["scenario_index"]),
                tuple(row["tap_vector"]),
            ),
            row,
        )
        for row in first_rows
    )
    quality_keys_before, max_pair_difference_before = _paired_quality_keys(
        rows,
        tap_vectors,
        args.paired_objective_consistency_threshold,
    )
    quality_tasks = tuple(
        (*task[:-1], args.retry_time_limit_seconds)
        for task in tasks
        if (task[0], task[1]) in quality_keys_before
    )
    quality_rows = _run_tasks(quality_tasks, args.workers)
    quality_by_key = {_row_key(row): row for row in quality_rows}
    rows = tuple(
        _prefer_lower_physical_row(row, quality_by_key[_row_key(row)])
        if _row_key(row) in quality_by_key else row
        for row in rows
    )
    quality_keys_after, max_pair_difference_after = _paired_quality_keys(
        rows,
        tap_vectors,
        args.paired_objective_consistency_threshold,
    )
    attempt_rows = new_first_rows + retry_rows + quality_rows
    new_wall_seconds = time.perf_counter() - start
    prior_wall_seconds = (
        float(prior_record["wall_seconds"])
        if prior_record is not None else 0.0
    )
    wall_seconds = prior_wall_seconds + new_wall_seconds
    physical_complete = all(row["physical_status"] == "PASS" for row in rows)
    batch_rows = []
    if physical_complete:
        for batch_index in range(args.batch_count):
            costs = {
                tap: tuple(
                    row["objective"]
                    for row in rows
                    if row["batch_index"] == batch_index
                    and tuple(row["tap_vector"]) == tap
                )
                for tap in tap_vectors
            }
            baseline_mean = statistics.fmean(costs[nominal_tap])
            candidate_mean = statistics.fmean(costs[robust_tap])
            baseline_cvar = _empirical_cvar(costs[nominal_tap])
            candidate_cvar = _empirical_cvar(costs[robust_tap])
            batch_rows.append({
                "batch_index": batch_index,
                "batch_fingerprint": batches[batch_index].fingerprint,
                "baseline_mean_cost": baseline_mean,
                "candidate_mean_cost": candidate_mean,
                "candidate_minus_baseline_mean_cost": (
                    candidate_mean - baseline_mean
                ),
                "baseline_conditional_cvar_0p95": baseline_cvar,
                "candidate_conditional_cvar_0p95": candidate_cvar,
                "candidate_minus_baseline_conditional_cvar_0p95": (
                    candidate_cvar - baseline_cvar
                ),
            })
    mean_interval = _paired_interval(
        row["candidate_minus_baseline_mean_cost"] for row in batch_rows
    )
    cvar_interval = _paired_interval(
        row["candidate_minus_baseline_conditional_cvar_0p95"]
        for row in batch_rows
    )
    baseline_pooled = statistics.fmean(
        row["objective"]
        for row in rows
        if row["physical_status"] == "PASS"
        and tuple(row["tap_vector"]) == nominal_tap
    ) if physical_complete else None
    candidate_pooled = statistics.fmean(
        row["objective"]
        for row in rows
        if row["physical_status"] == "PASS"
        and tuple(row["tap_vector"]) == robust_tap
    ) if physical_complete else None
    mean_increase_fraction = (
        (candidate_pooled - baseline_pooled) / baseline_pooled
        if physical_complete else None
    )
    positive = bool(
        physical_complete
        and not quality_keys_after
        and args.batch_count >= 8
        and mean_increase_fraction <= 0.02
        and cvar_interval["mean_candidate_minus_baseline"] < 0.0
        and cvar_interval["confidence_interval_upper"] < 0.0
    )
    prior_attempts = (
        list(prior_record.get("attempts", ()))
        if prior_record is not None else []
    )
    new_attempt_specs = tuple(
        (kind, limit, stage_rows)
        for kind, limit, stage_rows in (
            ("initial", args.time_limit_seconds, new_first_rows),
            ("physical_retry", args.retry_time_limit_seconds, retry_rows),
            (
                "paired_quality_retry",
                args.retry_time_limit_seconds,
                quality_rows,
            ),
        )
        if stage_rows
    )
    attempts = prior_attempts + [
        {
            "attempt_index": len(prior_attempts) + index + 1,
            "attempt_kind": kind,
            "time_limit_seconds_per_solve": limit,
            "ac_oracle_calls": len(stage_rows),
            "physical_pass_count": sum(
                row["physical_status"] == "PASS" for row in stage_rows
            ),
        }
        for index, (kind, limit, stage_rows) in enumerate(new_attempt_specs)
    ]
    record = {
        "status": "PARTIAL",
        "go_gate": (
            "PASS_FOR_FORMAL_PROTOCOL_REDESIGN"
            if positive else "NO_GO"
        ),
        "formal_g4_authorized": False,
        "evidence_scope": (
            "INDEPENDENT_DESIGN_SPLIT_FIRST_FEASIBLE_AC_INCUMBENT_SCREEN_"
            "NOT_GLOBAL_AC_OR_FORMAL_TEST_EVIDENCE"
        ),
        "decision_rule": (
            "candidate mean increase <= 2% and paired 95% upper CI of "
            "candidate-minus-SAA batch CVaR is below zero"
        ),
        "old_dual_baseline_gate_diagnosis": (
            "strict improvement over a deterministic policy with the same tap "
            "is impossible and must be replaced by identity/noninferiority"
        ),
        "case_name": study.network.name,
        "dataset_version": study.network.dataset_version,
        "source_sha256": study.network.source_sha256,
        "pst_branch_indices": [
            device.branch_index for device in study.pst_devices
        ],
        "pst_step_degrees": [device.step_deg for device in study.pst_devices],
        "tap_domains": [list(device.tap_values) for device in study.pst_devices],
        "tap_cost": 0.0,
        "pst_on_cycle": True,
        "baseline_policy": {
            "name": "saa_rho0",
            "tap_vector": list(nominal_tap),
        },
        "candidate_policy": {
            "name": "dro_rho0p2",
            "tap_vector": list(robust_tap),
        },
        "source_artifact_sha256": source_hashes,
        "generator_configuration": config.to_record(),
        "batch_count": args.batch_count,
        "scenarios_per_batch": args.scenarios_per_batch,
        "batch_fingerprints": [batch.fingerprint for batch in batches],
        "ordered_factor_hashes": [
            scenario.factor_sha256
            for batch in batches
            for scenario in batch.scenarios
        ],
        "parallel_workers": args.workers,
        "ac_solver_threads_per_worker": 1,
        "ac_time_limit_seconds_per_solve": args.time_limit_seconds,
        "retry_ac_time_limit_seconds_per_solve": (
            args.retry_time_limit_seconds
        ),
        "ac_solution_limit": None,
        "ac_oracle_calls": (
            int(prior_record.get("ac_oracle_calls", 0))
            if prior_record is not None else 0
        ) + len(attempt_rows),
        "retry_ac_oracle_calls": (
            int(prior_record.get("retry_ac_oracle_calls", 0))
            if prior_record is not None else 0
        ) + len(retry_rows),
        "paired_quality_retry_ac_oracle_calls": (
            int(prior_record.get("paired_quality_retry_ac_oracle_calls", 0))
            if prior_record is not None else 0
        ) + len(quality_rows),
        "paired_objective_consistency_threshold": (
            args.paired_objective_consistency_threshold
        ),
        "paired_quality_flagged_scenario_count_before_retry": len(
            quality_keys_before
        ),
        "paired_quality_flagged_scenario_count_after_retry": len(
            quality_keys_after
        ),
        "maximum_paired_objective_difference_before_retry": (
            max_pair_difference_before
        ),
        "maximum_paired_objective_difference_after_retry": (
            max_pair_difference_after
        ),
        "attempts": attempts,
        "resume_used": args.resume,
        "wall_seconds": wall_seconds,
        "solver_work_seconds": sum(
            row["runtime_seconds"] or 0.0 for row in attempt_rows
        ) + (
            float(prior_record.get("solver_work_seconds", 0.0))
            if prior_record is not None else 0.0
        ),
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in attempt_rows
        ) + (
            int(prior_record.get("worker_failure_count", 0))
            if prior_record is not None else 0
        ),
        "physical_complete": physical_complete,
        "global_cost_certification_complete": all(
            row["globally_cost_certified"] for row in rows
        ),
        "globally_cost_certified_row_count": sum(
            row["globally_cost_certified"] for row in rows
        ),
        "maximum_power_balance_residual_mva": max(
            (
                row["max_power_balance_residual_mva"] or 0.0
                for row in rows
            ),
            default=None,
        ),
        "maximum_limit_violation": max(
            (row["max_limit_violation"] or 0.0 for row in rows),
            default=None,
        ),
        "baseline_pooled_mean_cost": baseline_pooled,
        "candidate_pooled_mean_cost": candidate_pooled,
        "candidate_mean_cost_increase_fraction": mean_increase_fraction,
        "maximum_mean_cost_increase_fraction": 0.02,
        "paired_mean_cost_comparison": mean_interval,
        "paired_conditional_cvar_0p95_comparison": cvar_interval,
        "batch_rows": batch_rows,
        "ac_rows": list(rows),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix(args.output.suffix + ".tmp")
    temporary.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    temporary.replace(args.output)
    print(json.dumps({
        "output": str(args.output),
        "go_gate": record["go_gate"],
        "physical_complete": physical_complete,
        "cvar_ci_upper": (
            None
            if cvar_interval is None
            else cvar_interval["confidence_interval_upper"]
        ),
        "mean_cost_increase_fraction": mean_increase_fraction,
        "wall_seconds": wall_seconds,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
