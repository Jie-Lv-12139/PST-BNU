#!/usr/bin/env python3
"""Run one frozen IEEE-14 Method-M v2 core-budget treatment."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import platform
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

from pst_decomp.case14_congestion_protocol import build_case14_study
from pst_decomp.case14_extended_comparison import load_extended_study
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_method_m_core_scaling_short_v2_preregistration.json"
)
SOURCE_MANIFEST = (
    ROOT
    / "experiments"
    / "case14_method_m_core_scaling_short_v2_source_manifest.json"
)
OUTPUT_STEM = "case14_method_m_core_scaling_short_v2"


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--core-budget", type=int, required=True)
    return parser.parse_args()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(*args: str) -> str:
    return subprocess.run(
        ("git", *args),
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _safe(value):
    if isinstance(value, dict):
        return {str(key): _safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_safe(item) for item in value]
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    return value


def _validate_sources(registration: dict) -> dict:
    if registration.get("status") != "FROZEN_BEFORE_V2_CORE_SCALING_EXECUTION":
        raise ValueError("v2 core-scaling preregistration is inactive")
    frozen = registration["frozen_case"]
    for path_key, sha_key in (
        ("network_path", "network_sha256"),
        ("scenario_path", "scenario_sha256"),
        (
            "extended_comparison_preregistration_path",
            "extended_comparison_preregistration_sha256",
        ),
    ):
        path = ROOT / frozen[path_key]
        if _sha256(path) != frozen[sha_key]:
            raise ValueError(f"frozen v2 input drifted: {path_key}")
    manifest = json.loads(SOURCE_MANIFEST.read_text(encoding="utf-8"))
    if manifest.get("status") != "FROZEN_BEFORE_V2_CORE_SCALING_EXECUTION":
        raise ValueError("v2 core-scaling source manifest is inactive")
    for source in manifest["files"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"v2 core-scaling source drifted: {source['path']}")
    return manifest


def _render(record: dict, digest: str, benchmark_report: str) -> str:
    row = record["method_m"]
    audit = record["independent_original_ac"]
    return "\n".join((
        f"# IEEE-14 Method-M v2 Core Scaling: {record['core_budget']} core(s)",
        "",
        f"Status: **{record['status']}**",
        f"Core budget: `{record['core_budget']}`",
        f"Effective scenario workers: `{row['scenario_parallel_workers_effective']}`",
        f"Effective perspective-OBBT workers: `{row['perspective_obbt_workers_effective']}`",
        f"AC threads per scenario worker: `{row['ac_solver_threads_per_worker']}`",
        f"Termination: `{row['termination_reason']}`",
        f"Master iterations: `{row['master_iterations']}`",
        f"Unique taps: `{row['unique_tap_vectors_evaluated']}`",
        f"Wall time: `{row['wall_seconds']} s`",
        f"Iterations per second: `{record['throughput']['iterations_per_wall_second']}`",
        f"Gap: `{row['gap_percent']}%`",
        f"Kocuk attempts/recovered/exhausted: `{row['kocuk_solver_attempt_count']}` / `{row['kocuk_solver_recovered_solve_count']}` / `{row['kocuk_solver_exhausted_recovery_count']}`",
        f"Independent AC: `{audit['status']}`; residual `{audit['max_power_balance_residual_mva']}` MVA",
        "",
        "This is end-to-end resource scaling with one active scenario. The",
        "master-oracle dependency remains sequential, while perspective OBBT and",
        "intra-solver threads scale. Fixed-wall pOBBT can yield different certified",
        "cut counts across treatments, so this is not a pure kernel benchmark.",
        "",
        f"JSON SHA-256: `{digest}`",
        "",
        benchmark_report,
    ))


def main() -> int:
    args = _arguments()
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    _validate_sources(registration)
    core_budget = int(args.core_budget)
    treatments = registration["treatments"]
    if core_budget not in tuple(int(value) for value in treatments["core_budgets"]):
        raise ValueError("core budget is outside the preregistered v2 treatments")
    output = (
        ROOT
        / "results"
        / "experiments"
        / f"{OUTPUT_STEM}_core{core_budget}.json"
    )
    report = output.with_suffix(".md")
    if output.exists() or report.exists():
        raise FileExistsError("refusing to overwrite v2 core-scaling evidence")

    _extended, scenario_study, scenario_set = load_extended_study()
    frozen = registration["frozen_case"]
    base_study = build_case14_study(tuple(frozen["pst_branch_indices"]))
    fixed = registration["fixed_algorithm"]
    benchmark = run_pglib_publication_benchmark(
        base_study,
        methods=("M",),
        load_scenario_set=scenario_set,
        total_variation_radius=0.0,
        require_branching_certificate=bool(fixed["require_branching_certificate"]),
        max_spatial_nodes=int(fixed["max_spatial_nodes"]),
        comparison_core_budget=core_budget,
        luo_max_iterations=int(fixed["max_iterations"]),
        luo_max_wall_seconds=float(fixed["max_wall_seconds"]),
        luo_relative_gap_tolerance=float(fixed["relative_gap_tolerance"]),
        oracle_ac_time_limit_seconds=float(fixed["oracle_ac_time_limit_seconds"]),
        obbt_solver_name=str(fixed["ordinary_obbt_solver"]),
        obbt_solver_threads=core_budget,
        perspective_obbt_wall_fraction=float(
            fixed["perspective_obbt_wall_fraction"]
        ),
        perspective_anchor_interaction_order=int(
            fixed["perspective_anchor_interaction_order"]
        ),
        fractional_reanchor_interaction_order=int(
            fixed["fractional_reanchor_interaction_order"]
        ),
        spatial_continuation_wall_fraction=float(
            fixed["spatial_continuation_wall_fraction"]
        ),
        partition_reference_max_rounds=int(
            fixed["partition_reference_max_rounds"]
        ),
        partition_transfer_mode=str(fixed["partition_transfer_mode"]),
        use_leaf_parametric_cuts=bool(fixed["use_leaf_parametric_cuts"]),
        leaf_parametric_wall_fraction=float(
            fixed["leaf_parametric_wall_fraction"]
        ),
        leaf_artificial_penalty=float(fixed["leaf_artificial_penalty"]),
        luo_initial_tap_policy=str(fixed["initial_tap_policy"]),
        require_nonzero_truth=False,
        run_configuration={
            "claim_scope": registration["scope"],
            "core_scaling_preregistration_sha256": _sha256(PREREGISTRATION),
            "core_scaling_source_manifest_sha256": _sha256(SOURCE_MANIFEST),
            "only_treatment_variable": "comparison_core_budget",
            "post_run_independent_ac_enters_master": "false",
            "cartesian_truth_opened_by_m": "false",
            "prior_m_state_opened_by_m": "false",
            "v1_state_reused_by_v2": "false",
        },
    )
    row, = benchmark.rows

    audit_config = registration["independent_original_ac_audit"]
    independent = solve_fixed_tap_acopf(
        scenario_study,
        row.tap_vector,
        time_limit_seconds=float(audit_config["time_limit_seconds_per_selected_tap"]),
        relative_gap_tolerance=float(audit_config["relative_gap_tolerance"]),
        solve_options=MatpowerACOPFSolveOptions(
            feasibility_focus=bool(audit_config["feasibility_focus"]),
            threads=int(audit_config["threads"]),
        ),
    )
    iterations = int(row.master_iterations)
    unique_taps = int(row.unique_tap_vectors_evaluated)
    wall = float(row.wall_seconds)
    tolerance = float(
        registration["validity_gates"]["ac_balance_and_limit_tolerance"]
    )
    checks = {
        "case_and_domain_identity": (
            benchmark.case == "pglib_opf_case14_ieee"
            and benchmark.pst_count == 4
            and benchmark.pst_branch_indices == tuple(frozen["pst_branch_indices"])
            and all(domain == tuple(range(-6, 7)) for domain in benchmark.tap_domains)
            and benchmark.pst_on_cycle
            and benchmark.direct_tap_cost == 0.0
        ),
        "declared_and_derived_resources": (
            row.declared_core_budget == core_budget
            and row.primary_solver_threads == core_budget
            and row.ac_solver_threads_per_worker == core_budget
            and row.scenario_parallel_workers_effective == 1
            and row.perspective_obbt_workers_effective == core_budget
        ),
        "strict_luo": row.strict_luo_status == "PASS",
        "integrated_kocuk_luo": row.integrated_kocuk_luo_status == "PASS",
        "factorized_nonenumeration": (
            row.selector_binary_count == 52
            and row.cartesian_tap_vector_count == 28561
            and not row.active_path_materialized_tap_vectors
            and not row.active_path_uses_exhaustive_truth
        ),
        "no_worker_failure": row.scenario_parallel_worker_failure_count == 0,
        "no_exhausted_kocuk_recovery": (
            row.kocuk_solver_exhausted_recovery_count == 0
        ),
        "finite_ordered_interval": (
            math.isfinite(row.lower_bound)
            and math.isfinite(row.upper_bound)
            and row.lower_bound <= row.upper_bound
            and math.isfinite(row.gap_percent)
        ),
        "independent_original_ac_physical": (
            independent.status
            in {"OPTIMAL", "TIME_LIMIT_WITH_SOLUTION", "SUBOPTIMAL_WITH_SOLUTION"}
            and bool(independent.vm)
            and independent.max_power_balance_residual_mva <= tolerance
            and independent.max_limit_violation <= tolerance
        ),
    }
    record = {
        "schema_version": "case14_method_m_core_scaling_short_v2_treatment",
        "status": "PASS_VALID_TREATMENT" if all(checks.values()) else "PARTIAL_INVALID_TREATMENT",
        "finished_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "core_budget": core_budget,
        "execution_order_index": tuple(treatments["execution_order"]).index(core_budget),
        "preregistration": {
            "path": str(PREREGISTRATION.relative_to(ROOT)),
            "sha256": _sha256(PREREGISTRATION),
        },
        "source_manifest": {
            "path": str(SOURCE_MANIFEST.relative_to(ROOT)),
            "sha256": _sha256(SOURCE_MANIFEST),
        },
        "frozen_case": frozen,
        "parallelism_model": registration["parallelism_model"],
        "fixed_algorithm": fixed,
        "method_m": row.to_record(),
        "independent_original_ac": asdict(independent),
        "throughput": {
            "iterations_per_wall_second": iterations / wall if wall > 0.0 else None,
            "unique_taps_per_wall_second": unique_taps / wall if wall > 0.0 else None,
            "oracles_per_wall_second": row.scenario_oracle_calls / wall if wall > 0.0 else None,
            "wall_seconds_per_completed_iteration": wall / iterations if iterations else None,
            "completed_preregistered_iteration_target": (
                iterations == int(fixed["max_iterations"])
                and row.termination_reason == "iteration_limit"
            ),
        },
        "checks": checks,
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "logical_cpu_count": os.cpu_count(),
            "git_commit": _git("rev-parse", "HEAD"),
            "git_branch": _git("branch", "--show-current"),
            "tracked_worktree_dirty": bool(
                _git("status", "--porcelain", "--untracked-files=no")
            ),
        },
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(_safe(record), indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha256(output)
    report.write_text(
        _render(record, digest, render_pglib_publication_benchmark_report(benchmark)),
        encoding="utf-8",
    )
    print(json.dumps({
        "status": record["status"],
        "core_budget": core_budget,
        "termination_reason": row.termination_reason,
        "master_iterations": iterations,
        "unique_taps": unique_taps,
        "wall_seconds": wall,
        "gap_percent": row.gap_percent,
        "kocuk_solver_attempt_count": row.kocuk_solver_attempt_count,
        "kocuk_solver_recovered_solve_count": (
            row.kocuk_solver_recovered_solve_count
        ),
        "kocuk_solver_exhausted_recovery_count": (
            row.kocuk_solver_exhausted_recovery_count
        ),
        "independent_ac_status": independent.status,
        "output": str(output.relative_to(ROOT)),
        "sha256": digest,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if all(checks.values()) else 2


if __name__ == "__main__":
    raise SystemExit(main())
