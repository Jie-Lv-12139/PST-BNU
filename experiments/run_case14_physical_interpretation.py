from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import hashlib
import json
import math
import platform
import shlex
import subprocess
import sys
import time
from pathlib import Path

import gurobipy as gp

from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import (
    MatpowerPSTCase,
    PSTDevice,
    cycle_branch_indices,
)
from pst_decomp.matpower_physical_interpretation import (
    build_fixed_tap_physical_snapshot,
    compare_fixed_tap_physical_snapshots,
)


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    args = _parser().parse_args()
    case_path = (ROOT / args.case_path).resolve()
    output_json = (ROOT / args.output_json).resolve()
    output_md = output_json.with_suffix(".md")
    branches = _parse_int_tuple(args.pst_branches)
    tap_values = _parse_int_tuple(args.tap_values)
    baseline_tap = _parse_int_tuple(args.baseline_tap)
    selected_tap = _parse_int_tuple(args.selected_tap)

    network = load_pglib_case(case_path)
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(
            PSTDevice(branch, tap_values, args.step_deg) for branch in branches
        ),
    )
    study.validate_tap_vector(baseline_tap)
    study.validate_tap_vector(selected_tap)

    process_started = time.perf_counter()
    solve_options = MatpowerACOPFSolveOptions(threads=args.threads)
    baseline_result = solve_fixed_tap_acopf(
        study,
        baseline_tap,
        time_limit_seconds=args.time_limit,
        relative_gap_tolerance=args.gap_tolerance,
        solve_options=solve_options,
    )
    selected_result = solve_fixed_tap_acopf(
        study,
        selected_tap,
        time_limit_seconds=args.time_limit,
        relative_gap_tolerance=args.gap_tolerance,
        solve_options=solve_options,
    )
    process_wall_seconds = time.perf_counter() - process_started
    baseline = build_fixed_tap_physical_snapshot(study, baseline_result)
    selected = build_fixed_tap_physical_snapshot(study, selected_result)
    comparison = compare_fixed_tap_physical_snapshots(baseline, selected)

    checks = _checks(
        study,
        baseline_result,
        selected_result,
        baseline,
        selected,
        comparison,
        args,
    )
    status = (
        "PASS_PHYSICAL_INTERPRETATION"
        if all(checks.values())
        else "PARTIAL_PHYSICAL_INTERPRETATION"
    )
    record = {
        "schema_version": "case14_pst4_physical_interpretation_v1",
        "status": status,
        "claim_scope": (
            "fixed-tap original-AC postprocessing of the frozen primary tap; "
            "not a new tap search, lower-bound certificate, or master cut"
        ),
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "git_commit_used_for_run": _git("rev-parse", "HEAD"),
        "tracked_worktree_clean": not bool(
            _git("status", "--short", "--untracked-files=no")
        ),
        "command": " ".join(shlex.quote(value) for value in sys.argv),
        "configuration": {
            "case_path": str(case_path.relative_to(ROOT)),
            "pst_branch_indices": branches,
            "tap_values": tap_values,
            "step_deg": args.step_deg,
            "tap_cost": 0.0,
            "baseline_tap": baseline_tap,
            "selected_tap": selected_tap,
            "time_limit_seconds_per_tap": args.time_limit,
            "relative_gap_tolerance": args.gap_tolerance,
            "physical_tolerance": args.physical_tolerance,
            "objective_match_tolerance": args.objective_match_tolerance,
            "threads": args.threads,
            "gurobi_seed": 0,
        },
        "network": {
            "name": network.name,
            "dataset_version": network.dataset_version,
            "source_path": str(case_path.relative_to(ROOT)),
            "source_sha256": network.source_sha256,
            "bus_count": len(network.buses),
            "branch_count": len(network.branches),
            "cycle_rank": network.cycle_rank,
            "pst_branches_on_cycles": all(
                branch in frozenset(cycle_branch_indices(network))
                for branch in branches
            ),
        },
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "gurobi": list(gp.gurobi.version()),
            "declared_threads": args.threads,
        },
        "process_wall_seconds": process_wall_seconds,
        "baseline": dataclasses.asdict(baseline),
        "selected": dataclasses.asdict(selected),
        "comparison": dataclasses.asdict(comparison),
        "checks": checks,
        "interpretation": {
            "mechanism": (
                "The selected phase shifts reroute loop flow from branches 1-2 "
                "and 2-4 toward branches 1-5 and 2-3. With one generator "
                "dispatching, the lower required generation equals the lower "
                "network active loss."
            ),
            "boundary": (
                "The maximum branch loading rises but remains below its rating; "
                "the primary benefit is loss and generation-cost reduction, not "
                "peak-loading relief."
            ),
        },
    }
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = hashlib.sha256(output_json.read_bytes()).hexdigest()
    output_md.write_text(
        _render(record, digest, output_json.relative_to(ROOT)),
        encoding="utf-8",
    )
    print(json.dumps({
        "status": status,
        "objective_change": comparison.objective_change,
        "branch_active_loss_change_mw": (
            comparison.branch_active_loss_change_mw
        ),
        "maximum_loading_change": comparison.maximum_loading_change,
        "wall_seconds": process_wall_seconds,
        "json": str(output_json),
        "sha256": digest,
    }))


def _checks(
    study,
    baseline_result,
    selected_result,
    baseline,
    selected,
    comparison,
    args,
):
    return {
        "both_fixed_tap_solves_optimal": (
            baseline_result.status == "OPTIMAL"
            and selected_result.status == "OPTIMAL"
            and baseline_result.relative_gap <= args.gap_tolerance * 1.01
            and selected_result.relative_gap <= args.gap_tolerance * 1.01
        ),
        "frozen_objectives_reproduced": (
            abs(baseline.objective - args.expected_baseline_objective)
            <= args.objective_match_tolerance
            and abs(selected.objective - args.expected_selected_objective)
            <= args.objective_match_tolerance
        ),
        "original_ac_physics_pass": (
            max(
                baseline.max_power_balance_residual_mva,
                selected.max_power_balance_residual_mva,
            )
            <= args.physical_tolerance
            and max(
                baseline.max_limit_violation,
                selected.max_limit_violation,
            )
            <= args.physical_tolerance
        ),
        "generation_loss_identity_pass": (
            abs(
                baseline.generation_minus_load_mw
                - baseline.branch_active_loss_mw
            )
            <= args.physical_tolerance
            and abs(
                selected.generation_minus_load_mw
                - selected.branch_active_loss_mw
            )
            <= args.physical_tolerance
        ),
        "nonzero_zero_cost_selected_tap": (
            any(tap != 0 for tap in selected.tap_vector)
            and study.tap_cost(selected.tap_vector) == 0.0
        ),
        "all_psts_on_cycles": all(
            device.branch_index
            in frozenset(cycle_branch_indices(study.network))
            for device in study.pst_devices
        ),
        "single_dispatching_generator_in_both_points": (
            baseline.active_generator_count == 1
            and selected.active_generator_count == 1
        ),
        "objective_and_loss_both_decrease": (
            comparison.objective_change < 0.0
            and comparison.branch_active_loss_change_mw < 0.0
        ),
        "selected_peak_loading_remains_within_rating": (
            selected.maximum_loading_ratio <= 1.0 + args.physical_tolerance
        ),
    }


def _render(record, digest, relative_json_path) -> str:
    baseline = record["baseline"]
    selected = record["selected"]
    comparison = record["comparison"]
    lines = [
        "# Case14 Four-PST Physical Interpretation",
        "",
        f"Status: **{record['status']}**",
        "",
        "| Metric | Zero tap | Selected tap | Change |",
        "|---|---:|---:|---:|",
        f"| Objective | {baseline['objective']:.9f} | "
        f"{selected['objective']:.9f} | {comparison['objective_change']:.9f} |",
        f"| Branch active loss (MW) | {baseline['branch_active_loss_mw']:.9f} | "
        f"{selected['branch_active_loss_mw']:.9f} | "
        f"{comparison['branch_active_loss_change_mw']:.9f} |",
        f"| Maximum branch loading | {baseline['maximum_loading_ratio']:.4%} | "
        f"{selected['maximum_loading_ratio']:.4%} | "
        f"{comparison['maximum_loading_change']:.4%} |",
        "",
        "| PST branch | Zero shift | Selected shift | Zero from-P (MW) | "
        "Selected from-P (MW) | Change (MW) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for index, (zero_row, selected_row) in enumerate(zip(
        baseline["pst_branches"],
        selected["pst_branches"],
    )):
        lines.append(
            f"| {zero_row['from_bus']}-{zero_row['to_bus']} "
            f"(index {zero_row['branch_index']}) | "
            f"{zero_row['phase_shift_deg']:.1f} | "
            f"{selected_row['phase_shift_deg']:.1f} | "
            f"{zero_row['from_active_power_mw']:.6f} | "
            f"{selected_row['from_active_power_mw']:.6f} | "
            f"{comparison['pst_from_active_power_changes_mw'][index]:.6f} |"
        )
    lines.extend((
        "",
        "## Interpretation",
        "",
        record["interpretation"]["mechanism"],
        "",
        record["interpretation"]["boundary"],
        "",
        "## Checks",
        "",
        *(f"- {name}: **{'PASS' if value else 'FAIL'}**"
          for name, value in record["checks"].items()),
        "",
        f"Source JSON: `{relative_json_path}`",
        f"Source JSON SHA-256: `{digest}`",
        "",
    ))
    return "\n".join(lines)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--case-path",
        default="data/pglib/v23.07/pglib_opf_case14_ieee.m",
    )
    parser.add_argument("--pst-branches", default="1,2,0,3")
    parser.add_argument("--tap-values", default="-1,0,1")
    parser.add_argument("--step-deg", type=float, default=1.0)
    parser.add_argument("--baseline-tap", default="0,0,0,0")
    parser.add_argument("--selected-tap", default="-1,-1,1,1")
    parser.add_argument(
        "--expected-baseline-objective",
        type=float,
        default=2178.080428260151,
    )
    parser.add_argument(
        "--expected-selected-objective",
        type=float,
        default=2176.139429978297,
    )
    parser.add_argument("--time-limit", type=float, default=120.0)
    parser.add_argument("--gap-tolerance", type=float, default=1e-7)
    parser.add_argument("--physical-tolerance", type=float, default=1e-6)
    parser.add_argument("--objective-match-tolerance", type=float, default=1e-6)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument(
        "--output-json",
        default=(
            "results/experiments/"
            "pglib_case14_pst4_physical_interpretation_v1.json"
        ),
    )
    return parser


def _parse_int_tuple(value: str) -> tuple[int, ...]:
    try:
        result = tuple(int(item.strip()) for item in value.split(","))
    except (AttributeError, ValueError) as exc:
        raise ValueError("comma-separated integers required") from exc
    if not result:
        raise ValueError("comma-separated integers required")
    return result


def _git(*args: str) -> str:
    return subprocess.run(
        ("git", *args),
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


if __name__ == "__main__":
    main()
