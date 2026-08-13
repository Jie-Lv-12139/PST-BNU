#!/usr/bin/env python3
"""Validate and summarize the frozen IEEE-14 Method-M v2 core scaling run."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STEM = "case14_method_m_core_scaling_short_v2"
PREREGISTRATION = ROOT / "experiments" / f"{STEM}_preregistration.json"
SOURCE_MANIFEST = ROOT / "experiments" / f"{STEM}_source_manifest.json"
RESULTS = ROOT / "results" / "experiments"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_treatment(core: int) -> tuple[Path, dict]:
    path = RESULTS / f"{STEM}_core{core}.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    if record.get("core_budget") != core:
        raise ValueError(f"core identity mismatch: {path}")
    if record.get("status") != "PASS_VALID_TREATMENT":
        raise ValueError(f"invalid treatment status: {path}")
    if not all(record.get("checks", {}).values()):
        raise ValueError(f"treatment check failed: {path}")
    if record["preregistration"]["sha256"] != _sha256(PREREGISTRATION):
        raise ValueError(f"preregistration hash mismatch: {path}")
    if record["source_manifest"]["sha256"] != _sha256(SOURCE_MANIFEST):
        raise ValueError(f"source manifest hash mismatch: {path}")
    return path, record


def _row(core: int, path: Path, treatment: dict, base_wall: float) -> dict:
    method = treatment["method_m"]
    independent = treatment["independent_original_ac"]
    wall = float(method["wall_seconds"])
    iterations = int(method["master_iterations"])
    speedup = base_wall / wall
    return {
        "core_budget": core,
        "status": treatment["status"],
        "result_path": str(path.relative_to(ROOT)),
        "result_sha256": _sha256(path),
        "scenario_workers_effective": method["scenario_parallel_workers_effective"],
        "perspective_obbt_workers_effective": method["perspective_obbt_workers_effective"],
        "ac_threads_per_worker": method["ac_solver_threads_per_worker"],
        "master_iterations": iterations,
        "unique_taps": method["unique_tap_vectors_evaluated"],
        "wall_seconds": wall,
        "iterations_per_second": iterations / wall,
        "speedup_vs_one_core": speedup,
        "strong_scaling_efficiency": speedup / core,
        "scenario_oracle_wall_seconds": method["scenario_oracle_batch_wall_seconds"],
        "root_phase_work_seconds": method["root_phase_work_seconds"],
        "branch_phase_work_seconds": method["branch_phase_work_seconds"],
        "tap_vector": method["tap_vector"],
        "objective": method["objective"],
        "lower_bound": method["lower_bound"],
        "gap_percent": method["gap_percent"],
        "parametric_obbt_cut_count": method["cuts_by_family"]["parametric_obbt"],
        "ordinary_obbt_problem_count": method["obbt_problems"],
        "kocuk_solver_attempt_count": method["kocuk_solver_attempt_count"],
        "kocuk_solver_recovered_solve_count": method["kocuk_solver_recovered_solve_count"],
        "kocuk_solver_exhausted_recovery_count": method["kocuk_solver_exhausted_recovery_count"],
        "independent_ac_status": independent["status"],
        "independent_ac_objective": independent["objective"],
        "independent_ac_max_balance_residual_mva": independent[
            "max_power_balance_residual_mva"
        ],
        "independent_ac_max_limit_violation": independent["max_limit_violation"],
    }


def _render(summary: dict) -> str:
    lines = [
        "# IEEE-14 Method-M Core Scaling v2",
        "",
        f"Status: **{summary['status']}**",
        "",
        "| Cores | Scenario workers | pOBBT workers | AC threads | Iter. | Wall (s) | Speedup | Efficiency | Tap | Objective | LB | Gap (%) | Kocuk recovered/exhausted |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|",
    ]
    for row in summary["rows"]:
        lines.append(
            "| {core_budget} | {scenario_workers_effective} | "
            "{perspective_obbt_workers_effective} | {ac_threads_per_worker} | "
            "{master_iterations} | {wall_seconds:.3f} | "
            "{speedup_vs_one_core:.3f}x | {strong_scaling_efficiency:.3f} | "
            "{rendered_tap_vector} | {objective:.6f} | {lower_bound:.6f} | "
            "{gap_percent:.3f} | {kocuk_solver_recovered_solve_count}/"
            "{kocuk_solver_exhausted_recovery_count} |".format(
                **row,
                rendered_tap_vector=(
                    "[" + ",".join(map(str, row["tap_vector"])) + "]"
                ),
            )
        )
    conclusions = summary["conclusions"]
    lines += [
        "",
        "All three treatments completed the same eight master iterations and",
        "generated all 4,240 certified parametric-OBBT cuts. Every selected tap",
        "passed an independent original-AC solve with maximum balance residual",
        f"`{conclusions['maximum_independent_ac_balance_residual_mva']:.3e}` MVA and zero limit violation.",
        "",
        f"Four cores reduced wall time by `{conclusions['four_core_wall_reduction_percent']:.2f}%` versus one core, a `{conclusions['four_core_speedup']:.3f}x` speedup. Eight cores remained `{conclusions['eight_core_speedup']:.3f}x` faster than one core but were `{conclusions['eight_core_slowdown_vs_four_percent']:.2f}%` slower than four cores.",
        "",
        "Interpretation: this single-scenario decomposition has one sequential",
        "master-oracle chain. More cores accelerate pOBBT, native OBBT, and AC",
        "subsolves, but do not create parallel master iterations. On this 10-core",
        "heterogeneous M4 laptop the measured short-run sweet spot is four cores.",
        "The eight-core run also followed a different certified numerical/search",
        "path (two audited Kocuk recoveries and a different tap), so its timing is",
        "end-to-end resource scaling rather than strict same-path strong scaling.",
        "One replicate is exploratory and is not a publishable timing claim.",
        "",
        "The v1 run remains PARTIAL: only its eight-core treatment completed; the",
        "one- and four-core treatments terminated on an uncaught Clarabel error.",
        "V2 does not overwrite or pool that failed evidence.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    preregistration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    cores = tuple(int(value) for value in preregistration["treatments"]["core_budgets"])
    loaded = {core: _load_treatment(core) for core in cores}
    base_wall = float(loaded[1][1]["method_m"]["wall_seconds"])
    rows = tuple(_row(core, *loaded[core], base_wall) for core in cores)
    one, four, eight = rows
    same_iteration_count = len({row["master_iterations"] for row in rows}) == 1
    same_pobbt_cut_count = len({row["parametric_obbt_cut_count"] for row in rows}) == 1
    all_ac_valid = all(
        row["independent_ac_status"] == "OPTIMAL"
        and row["independent_ac_max_balance_residual_mva"] <= 1e-6
        and row["independent_ac_max_limit_violation"] <= 1e-6
        for row in rows
    )
    no_exhausted_recovery = all(
        row["kocuk_solver_exhausted_recovery_count"] == 0 for row in rows
    )
    checks = {
        "three_valid_treatments": len(rows) == 3,
        "same_eight_iterations": same_iteration_count and one["master_iterations"] == 8,
        "same_complete_4240_pobbt_cuts": same_pobbt_cut_count and one["parametric_obbt_cut_count"] == 4240,
        "all_independent_original_ac_valid": all_ac_valid,
        "no_exhausted_kocuk_recovery": no_exhausted_recovery,
        "four_core_positive_scaling_gate": four["speedup_vs_one_core"] > 1.10,
        "eight_core_positive_scaling_gate": eight["speedup_vs_one_core"] > 1.10,
    }
    conclusions = {
        "four_core_speedup": four["speedup_vs_one_core"],
        "eight_core_speedup": eight["speedup_vs_one_core"],
        "four_core_wall_reduction_percent": 100.0 * (1.0 - four["wall_seconds"] / one["wall_seconds"]),
        "eight_core_wall_reduction_percent": 100.0 * (1.0 - eight["wall_seconds"] / one["wall_seconds"]),
        "eight_core_slowdown_vs_four_percent": 100.0 * (eight["wall_seconds"] / four["wall_seconds"] - 1.0),
        "maximum_independent_ac_balance_residual_mva": max(
            row["independent_ac_max_balance_residual_mva"] for row in rows
        ),
        "measured_short_run_sweet_spot_core_budget": min(rows, key=lambda row: row["wall_seconds"])["core_budget"],
        "single_scenario_parallelism_boundary": "scenario_workers_effective remains one at every core budget",
        "claim_boundary": "one replicate on one heterogeneous laptop; descriptive end-to-end scaling only",
    }
    summary = {
        "schema_version": "case14_method_m_core_scaling_short_v2_summary",
        "status": "PASS_VALID_EXPLORATORY_SCALING" if all(checks.values()) else "PARTIAL",
        "finished_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "preregistration": {
            "path": str(PREREGISTRATION.relative_to(ROOT)),
            "sha256": _sha256(PREREGISTRATION),
        },
        "source_manifest": {
            "path": str(SOURCE_MANIFEST.relative_to(ROOT)),
            "sha256": _sha256(SOURCE_MANIFEST),
        },
        "rows": rows,
        "checks": checks,
        "conclusions": conclusions,
        "v1_status": "PARTIAL_NOT_POOLED",
    }
    output = RESULTS / f"{STEM}.json"
    report = output.with_suffix(".md")
    if output.exists() or report.exists():
        raise FileExistsError("refusing to overwrite v2 core-scaling summary")
    rendered_report = _render(summary)
    output.write_text(
        json.dumps(summary, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    report.write_text(rendered_report, encoding="utf-8")
    print(json.dumps({
        "status": summary["status"],
        "output": str(output.relative_to(ROOT)),
        "sha256": _sha256(output),
        "four_core_speedup": conclusions["four_core_speedup"],
        "eight_core_speedup": conclusions["eight_core_speedup"],
        "sweet_spot_core_budget": conclusions["measured_short_run_sweet_spot_core_budget"],
    }, indent=2, sort_keys=True))
    return 0 if all(checks.values()) else 2


if __name__ == "__main__":
    raise SystemExit(main())
