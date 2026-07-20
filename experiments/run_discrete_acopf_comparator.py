from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import hashlib
import json
import math
import os
import platform
import shlex
import subprocess
import sys
import time
from pathlib import Path

import gurobipy as gp

from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_discrete_acopf import (
    MatpowerDiscreteACOPFWarmStart,
    solve_discrete_tap_acopf,
)
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice, cycle_branch_indices


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    args = _parser().parse_args()
    case_path = (ROOT / args.case_path).resolve()
    output_json = (ROOT / args.output_json).resolve()
    output_md = output_json.with_suffix(".md")
    branches = _parse_int_tuple(args.pst_branches)
    tap_values = _parse_int_tuple(args.tap_values)
    warm_taps = (
        None if args.warm_start_tap is None else _parse_int_tuple(args.warm_start_tap)
    )
    expected_taps = (
        None if args.expected_tap is None else _parse_int_tuple(args.expected_tap)
    )

    network = load_pglib_case(case_path)
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(
            PSTDevice(branch, tap_values, args.step_deg) for branch in branches
        ),
    )
    if warm_taps is not None:
        study.validate_tap_vector(warm_taps)
    if expected_taps is not None:
        study.validate_tap_vector(expected_taps)

    started_at = _utc_now()
    process_started = time.perf_counter()
    warm_result = None
    warm_start = None
    if warm_taps is not None:
        warm_result = solve_fixed_tap_acopf(
            study,
            warm_taps,
            time_limit_seconds=args.warm_start_time_limit,
            relative_gap_tolerance=args.gap_tolerance,
            solve_options=MatpowerACOPFSolveOptions(threads=args.threads),
        )
        if not math.isfinite(warm_result.objective):
            raise RuntimeError(
                f"fixed-tap warm start has no incumbent: {warm_result.status}"
            )
        if (
            warm_result.max_power_balance_residual_mva > args.physical_tolerance
            or warm_result.max_limit_violation > args.physical_tolerance
        ):
            raise RuntimeError("fixed-tap warm start failed the AC physical audit")
        warm_start = MatpowerDiscreteACOPFWarmStart(
            tap_vector=warm_result.tap_vector,
            acopf=MatpowerACOPFWarmStart(
                pg_mw=warm_result.pg_mw,
                qg_mvar=warm_result.qg_mvar,
                vm=warm_result.vm,
                va_deg=warm_result.va_deg,
            ),
        )

    result = solve_discrete_tap_acopf(
        study,
        time_limit_seconds=args.time_limit,
        relative_gap_tolerance=args.gap_tolerance,
        solve_options=MatpowerACOPFSolveOptions(
            bound_focus=not args.no_bound_focus,
            threads=args.threads,
        ),
        warm_start=warm_start,
    )
    process_wall_seconds = time.perf_counter() - process_started
    finished_at = _utc_now()

    checks = _checks(
        study,
        result,
        expected_taps=expected_taps,
        expected_objective=args.expected_objective,
        expected_objective_tolerance=args.expected_objective_tolerance,
        requested_gap=args.gap_tolerance,
        physical_tolerance=args.physical_tolerance,
    )
    overall_pass = all(
        checks[name]
        for name in (
            "global_solver_certificate",
            "physical_ac_audit",
            "nonzero_selected_tap",
            "zero_tap_cost",
            "no_cartesian_materialization",
            "expected_tap_match",
            "expected_objective_match",
        )
    )
    record = {
        "schema_version": "direct_discrete_acopf_comparator_v1",
        "claim_status": (
            "PASS_GLOBAL_DISCRETE_AC_COMPARATOR"
            if overall_pass
            else "PARTIAL_GLOBAL_DISCRETE_AC_COMPARATOR"
        ),
        "scope": (
            "independent exact one-stage discrete-PST nonconvex ACOPF comparator; "
            "not a source of Kocuk-Luo cuts and not a replacement for the frozen "
            "Clarabel leaf-dual architecture"
        ),
        "started_at_utc": started_at,
        "finished_at_utc": finished_at,
        "process_wall_seconds": process_wall_seconds,
        "command": " ".join(shlex.quote(value) for value in sys.argv),
        "configuration": {
            "case_path": str(case_path.relative_to(ROOT)),
            "pst_branch_indices": branches,
            "pst_tap_values": tap_values,
            "pst_step_deg": args.step_deg,
            "tap_cost": 0.0,
            "time_limit_seconds": args.time_limit,
            "warm_start_time_limit_seconds": args.warm_start_time_limit,
            "relative_gap_tolerance": args.gap_tolerance,
            "physical_tolerance": args.physical_tolerance,
            "threads": args.threads,
            "gurobi_seed": 0,
            "bound_focus": not args.no_bound_focus,
            "warm_start_tap": warm_taps,
            "expected_tap": expected_taps,
            "expected_objective": args.expected_objective,
            "expected_objective_tolerance": args.expected_objective_tolerance,
        },
        "network": {
            "name": network.name,
            "dataset_version": network.dataset_version,
            "source_path": network.source_path,
            "source_sha256": network.source_sha256,
            "bus_count": len(network.buses),
            "branch_count": len(network.branches),
            "cycle_rank": network.cycle_rank,
            "cycle_branch_indices": cycle_branch_indices(network),
            "pst_branches_on_cycles": all(
                branch in frozenset(cycle_branch_indices(network))
                for branch in branches
            ),
        },
        "environment": _environment(),
        "warm_start_fixed_tap_result": (
            None if warm_result is None else dataclasses.asdict(warm_result)
        ),
        "direct_comparator_result": dataclasses.asdict(result),
        "checks": checks,
    }
    clean_record = _json_safe(record)
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(
        json.dumps(clean_record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = hashlib.sha256(output_json.read_bytes()).hexdigest()
    output_md.write_text(
        _render_report(clean_record, digest, output_json.relative_to(ROOT)),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "claim_status": record["claim_status"],
                "tap_vector": result.tap_vector,
                "objective": _finite_or_none(result.objective),
                "lower_bound": _finite_or_none(result.lower_bound),
                "relative_gap": _finite_or_none(result.relative_gap),
                "runtime_seconds": result.runtime_seconds,
                "node_count": result.node_count,
                "json": str(output_json),
                "sha256": digest,
            },
            allow_nan=False,
        )
    )


def _checks(
    study,
    result,
    *,
    expected_taps,
    expected_objective,
    expected_objective_tolerance,
    requested_gap,
    physical_tolerance,
):
    has_solution = math.isfinite(result.objective) and bool(result.tap_vector)
    bound_ordered = (
        has_solution
        and math.isfinite(result.lower_bound)
        and result.lower_bound <= result.objective + 1e-5
    )
    global_certificate = (
        result.status == "OPTIMAL"
        and bound_ordered
        and result.relative_gap <= requested_gap * 1.01 + 1e-12
    )
    physical = (
        has_solution
        and result.max_power_balance_residual_mva <= physical_tolerance
        and result.max_limit_violation <= physical_tolerance
    )
    expected_tap_match = (
        True if expected_taps is None else result.tap_vector == expected_taps
    )
    expected_objective_match = (
        True
        if expected_objective is None
        else has_solution
        and abs(result.objective - expected_objective)
        <= expected_objective_tolerance
    )
    return {
        "global_solver_certificate": global_certificate,
        "solver_status_optimal": result.status == "OPTIMAL",
        "valid_lower_bound_order": bound_ordered,
        "physical_ac_audit": physical,
        "nonzero_selected_tap": has_solution and any(tap != 0 for tap in result.tap_vector),
        "zero_tap_cost": has_solution and study.tap_cost(result.tap_vector) == 0.0,
        "no_cartesian_materialization": not result.cartesian_vectors_materialized,
        "expected_tap_match": expected_tap_match,
        "expected_objective_match": expected_objective_match,
    }


def _render_report(record, digest, relative_json_path) -> str:
    result = record["direct_comparator_result"]
    checks = record["checks"]
    configuration = record["configuration"]
    return "\n".join(
        (
            "# Direct Discrete-PST Global ACOPF Comparator",
            "",
            f"- Claim status: **{record['claim_status']}**",
            f"- Case: `{record['network']['name']}`",
            f"- PST cycle branches: `{tuple(configuration['pst_branch_indices'])}`",
            f"- Tap domain per PST: `{tuple(configuration['pst_tap_values'])}`",
            "- Tap cost: `0.0`",
            f"- Formulation: `{result['formulation']}`",
            f"- Solver status: `{result['status']}`",
            f"- Selected tap: `{tuple(result['tap_vector'])}`",
            f"- Objective: `{result['objective']}`",
            f"- Solver lower bound: `{result['lower_bound']}`",
            f"- Relative global gap: `{result['relative_gap']}`",
            f"- Gurobi runtime: `{result['runtime_seconds']}` s",
            f"- Nodes: `{result['node_count']}`",
            f"- Binary selectors: `{result['binary_variable_count']}`",
            f"- Cartesian tap count (not materialized): `{result['cartesian_tap_count']}`",
            f"- Maximum power-balance residual: `{result['max_power_balance_residual_mva']}` MVA",
            f"- Maximum limit violation: `{result['max_limit_violation']}`",
            "",
            "## Checks",
            "",
            *(f"- {name}: **{'PASS' if value else 'FAIL'}**" for name, value in checks.items()),
            "",
            "## Scope",
            "",
            record["scope"],
            "",
            f"Source JSON: `{relative_json_path}`",
            f"Source JSON SHA-256: `{digest}`",
            "",
        )
    )


def _environment():
    return {
        "git_commit": _git_output("rev-parse", "HEAD"),
        "tracked_worktree_dirty": bool(
            _git_output("status", "--porcelain", "--untracked-files=no")
        ),
        "python": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": _processor_name(),
        "gurobi_version": gp.gurobi.version(),
        "gurobi_license_id": os.environ.get("GRB_LICENSEID"),
    }


def _processor_name():
    try:
        value = subprocess.run(
            ("sysctl", "-n", "machdep.cpu.brand_string"),
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        value = platform.processor()
    return value or "UNKNOWN"


def _git_output(*arguments):
    return subprocess.run(
        ("git", *arguments),
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _parse_int_tuple(value):
    try:
        values = tuple(int(part.strip()) for part in value.split(","))
    except (AttributeError, ValueError) as exc:
        raise argparse.ArgumentTypeError("expected a comma-separated integer tuple") from exc
    if not values:
        raise argparse.ArgumentTypeError("integer tuple must be nonempty")
    return values


def _json_safe(value):
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_safe(item) for item in value]
    if isinstance(value, float):
        return _finite_or_none(value)
    return value


def _finite_or_none(value):
    return float(value) if math.isfinite(float(value)) else None


def _utc_now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _parser():
    parser = argparse.ArgumentParser(
        description="Run the independent direct discrete-PST nonconvex AC comparator."
    )
    parser.add_argument("--case-path", required=True)
    parser.add_argument("--pst-branches", required=True)
    parser.add_argument("--tap-values", required=True)
    parser.add_argument("--step-deg", type=float, default=1.0)
    parser.add_argument("--time-limit", type=float, default=900.0)
    parser.add_argument("--warm-start-time-limit", type=float, default=60.0)
    parser.add_argument("--gap-tolerance", type=float, default=1e-7)
    parser.add_argument("--physical-tolerance", type=float, default=1e-6)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--warm-start-tap")
    parser.add_argument("--expected-tap")
    parser.add_argument("--expected-objective", type=float)
    parser.add_argument("--expected-objective-tolerance", type=float, default=1e-5)
    parser.add_argument("--no-bound-focus", action="store_true")
    parser.add_argument("--output-json", required=True)
    return parser


if __name__ == "__main__":
    main()
