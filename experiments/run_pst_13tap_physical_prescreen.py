#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from pst_decomp.luo_mehrotra_decomposition import solve_worst_case_distribution
from pst_decomp.matpower_acopf import MatpowerACOPFSolveOptions, solve_fixed_tap_acopf
from pst_decomp.pst_13tap_physical import ROOT, build_preregistered_physical_bundle


OUTPUT = ROOT / "results" / "experiments" / "pst_13tap_physical_prescreen_v1.json"
GATE_OUTPUT = (
    ROOT / "results" / "experiments" / "pst_13tap_physical_go_gate_v1.json"
)


def _finite_or_none(value):
    number = float(value)
    return number if math.isfinite(number) else None


def _solve_task(task):
    scenario_index, scenario, tap_vector, time_limit, gap, tolerance = task
    start = time.perf_counter()
    try:
        result = solve_fixed_tap_acopf(
            scenario.study,
            tap_vector,
            time_limit_seconds=time_limit,
            relative_gap_tolerance=gap,
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=1,
            ),
        )
    except Exception as exc:  # pragma: no cover - solver process boundary
        return {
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
            "worker_error": f"{type(exc).__name__}: {exc}",
        }
    objective = _finite_or_none(result.objective)
    balance = _finite_or_none(result.max_power_balance_residual_mva)
    violation = _finite_or_none(result.max_limit_violation)
    physical = (
        objective is not None
        and balance is not None
        and violation is not None
        and balance <= tolerance
        and violation <= tolerance
    )
    return {
        "scenario_index": scenario_index,
        "scenario_name": scenario.name,
        "scenario_factor_sha256": scenario.factor_sha256,
        "tap_vector": list(tap_vector),
        "solver_status": result.status,
        "objective": objective,
        "lower_bound": _finite_or_none(result.lower_bound),
        "relative_gap": _finite_or_none(result.relative_gap),
        "max_power_balance_residual_mva": balance,
        "max_limit_violation": violation,
        "runtime_seconds": _finite_or_none(result.runtime_seconds),
        "physical_status": "PASS" if physical else "PARTIAL",
        "worker_error": None,
    }


def _tap_summary(rows, tap, probabilities, radius):
    selected = tuple(
        row for row in rows if tuple(row["tap_vector"]) == tuple(tap)
    )
    selected = tuple(sorted(selected, key=lambda row: row["scenario_index"]))
    complete = (
        len(selected) == len(probabilities)
        and all(row["physical_status"] == "PASS" for row in selected)
        and all(row["objective"] is not None for row in selected)
    )
    if not complete:
        return {
            "tap_vector": list(tap),
            "far": max(abs(value) for value in tap) >= 4,
            "all_scenarios_original_ac_pass": False,
            "robust_objective": None,
            "worst_case_probabilities": None,
            "scenario_objectives": [row["objective"] for row in selected],
        }
    values = tuple(float(row["objective"]) for row in selected)
    worst = solve_worst_case_distribution(
        values,
        nominal=probabilities,
        total_variation_radius=radius,
    )
    return {
        "tap_vector": list(tap),
        "far": max(abs(value) for value in tap) >= 4,
        "all_scenarios_original_ac_pass": True,
        "robust_objective": sum(p * value for p, value in zip(worst, values)),
        "worst_case_probabilities": list(worst),
        "scenario_objectives": list(values),
    }


def _render(record):
    return "\n".join((
        "# PST 13-Position Physical Prescreen",
        "",
        f"Status: `{record['status']}`",
        f"Go gate: `{record['go_gate']}`",
        f"Zero robust objective: `{record['zero_tap']['robust_objective']}`",
        f"Best far sentinel: `{record['best_far_sentinel']['tap_vector'] if record['best_far_sentinel'] else None}`",
        f"Best far robust objective: `{record['best_far_sentinel']['robust_objective'] if record['best_far_sentinel'] else None}`",
        f"Absolute improvement: `{record['best_far_absolute_improvement']}`",
        f"Relative improvement: `{record['best_far_relative_improvement']}`",
        "",
        "This bounded physical screen is a go/no-go artifact only. Its taps,",
        "objectives, bounds, AC points, and solver states are forbidden inputs to M.",
        "",
    ))


def main() -> int:
    if OUTPUT.exists() or GATE_OUTPUT.exists():
        raise FileExistsError("refusing to overwrite a physical prescreen artifact")
    bundle = build_preregistered_physical_bundle()
    registration = bundle.registration
    screen = registration["prescreen"]
    ambiguity = registration["scenarios"]["ambiguity_set"]
    zero = tuple(screen["zero_tap"])
    sentinels = tuple(tuple(tap) for tap in screen["sentinel_taps"])
    taps = (zero, *sentinels)
    tasks = tuple(
        (
            scenario_index,
            scenario,
            tap,
            float(screen["per_scenario_ac_time_limit_seconds"]),
            float(screen["relative_gap_tolerance"]),
            float(screen["physical_tolerance"]),
        )
        for scenario_index, scenario in enumerate(bundle.scenarios.scenarios)
        for tap in taps
    )
    start = time.perf_counter()
    with ProcessPoolExecutor(
        max_workers=int(screen["workers"]),
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        rows = tuple(pool.map(_solve_task, tasks))
    wall_seconds = time.perf_counter() - start
    summaries = tuple(
        _tap_summary(
            rows,
            tap,
            bundle.scenarios.nominal_probabilities,
            float(ambiguity["radius"]),
        )
        for tap in taps
    )
    zero_summary = summaries[0]
    physical_far = tuple(
        row for row in summaries[1:]
        if row["far"] and row["all_scenarios_original_ac_pass"]
    )
    best_far = (
        min(physical_far, key=lambda row: (row["robust_objective"], row["tap_vector"]))
        if physical_far else None
    )
    absolute_improvement = (
        zero_summary["robust_objective"] - best_far["robust_objective"]
        if zero_summary["robust_objective"] is not None and best_far is not None
        else None
    )
    relative_improvement = (
        absolute_improvement / abs(zero_summary["robust_objective"])
        if absolute_improvement is not None
        and zero_summary["robust_objective"] not in (None, 0.0)
        else None
    )
    go_config = screen["go_gate"]
    worker_failures = sum(row["worker_error"] is not None for row in rows)
    go = (
        zero_summary["all_scenarios_original_ac_pass"]
        and best_far is not None
        and absolute_improvement is not None
        and relative_improvement is not None
        and absolute_improvement
        >= float(go_config["robust_objective_improvement_absolute_minimum"])
        and relative_improvement
        >= float(go_config["robust_objective_improvement_relative_minimum"])
        and worker_failures == int(go_config["worker_failures"])
    )
    record = {
        "schema_version": "pst_13tap_physical_prescreen_v1",
        "status": "PASS_GO" if go else "PARTIAL_NO_GO",
        "claim_scope": "BOUNDED_PHYSICAL_GO_NO_GO_NOT_OPTIMIZATION_TRUTH",
        "go_gate": "GO" if go else "NO_GO",
        "preregistration_path": str(bundle.registration_path.relative_to(ROOT)),
        "preregistration_sha256": bundle.registration_sha256,
        "scenario_set": bundle.scenarios.to_record(),
        "tap_domain": list(bundle.study.pst_devices[0].tap_values),
        "tap_steps_deg": [device.step_deg for device in bundle.study.pst_devices],
        "direct_tap_cost": bundle.study.tap_cost(zero),
        "screen_taps": [list(tap) for tap in taps],
        "zero_tap": zero_summary,
        "sentinel_summaries": list(summaries[1:]),
        "best_far_sentinel": best_far,
        "best_far_absolute_improvement": absolute_improvement,
        "best_far_relative_improvement": relative_improvement,
        "ac_rows": list(rows),
        "ac_oracle_calls": len(rows),
        "worker_failures": worker_failures,
        "wall_seconds": wall_seconds,
        "solver_work_seconds": sum(row["runtime_seconds"] or 0.0 for row in rows),
        "information_release_to_m": "BOOLEAN_GO_NO_GO_AND_HASHES_ONLY",
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n"
    OUTPUT.write_text(raw, encoding="utf-8")
    OUTPUT.with_suffix(".md").write_text(_render(record), encoding="utf-8")
    gate = {
        "schema_version": "pst_13tap_physical_go_gate_v1",
        "authorization": "GO" if go else "NO_GO",
        "preregistration_sha256": bundle.registration_sha256,
        "scenario_set_fingerprint": bundle.scenarios.fingerprint,
        "prescreen_artifact_sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
    }
    GATE_OUTPUT.write_text(
        json.dumps(gate, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "gate_output": str(GATE_OUTPUT.relative_to(ROOT)),
        "go_gate": record["go_gate"],
        "zero_tap_pass": zero_summary["all_scenarios_original_ac_pass"],
        "absolute_improvement": absolute_improvement,
        "relative_improvement": relative_improvement,
        "wall_seconds": wall_seconds,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if go else 2


if __name__ == "__main__":
    raise SystemExit(main())
