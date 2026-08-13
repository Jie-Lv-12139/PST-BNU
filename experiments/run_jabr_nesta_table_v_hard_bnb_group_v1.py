#!/usr/bin/env python3
"""Run one preregistered long-wall Jabr Table-V B&B core group."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import platform
import subprocess
import time
from dataclasses import asdict
from pathlib import Path

from pst_decomp.jabr_joint_miqcp import solve_jabr_joint_miqcp
from pst_decomp.jabr_joint_root import (
    solve_jabr_joint_misocp,
    solve_jabr_joint_root_cycle_sdp_loop,
)
from pst_decomp.jabr_public_case import (
    audit_miqcp_state_against_original_ac,
    audit_relaxation_state_against_original_ac,
    configuration_from_selector_tap,
    configuration_record,
    load_jabr_inputs,
    solve_jabr_configuration_original_ac,
)


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = (
    ROOT / "experiments/jabr_nesta_table_v_hard_bnb_campaign_v1_preregistration.json"
)
RESULTS = ROOT / "results/experiments"
METHOD_M = "METHOD_M_JOINT_KOCUK_MISOCP_BNB_KERNEL"
EXACT_MIQCP = "EXACT_JOINT_AC_MIQCP_BNB_KERNEL"
AC_SOLVED = {
    "OPTIMAL",
    "TIME_LIMIT_WITH_SOLUTION",
    "SUBOPTIMAL_WITH_SOLUTION",
    "BOUND_TARGET_REACHED_WITH_SOLUTION",
}


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--group-id", required=True)
    parser.add_argument("--output")
    return parser.parse_args()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _canonical_sha256(value) -> str:
    payload = json.dumps(
        _safe(value), sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _safe(value):
    if isinstance(value, dict):
        return {str(key): _safe(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_safe(item) for item in value]
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    return value


def _git(*args: str) -> str:
    return subprocess.run(
        ("git", *args),
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _group(registration: dict, group_id: str) -> dict:
    matches = [row for row in registration["group_order"] if row["group_id"] == group_id]
    if len(matches) != 1:
        raise ValueError(f"unknown or duplicate frozen group: {group_id}")
    return matches[0]


def _validate_registration(registration: dict) -> None:
    if registration.get("status") != "FROZEN_BEFORE_FORMAL_EXECUTION":
        raise ValueError("hard B&B campaign preregistration is not frozen")
    for relative, expected in registration["source_hashes"].items():
        if _sha256(ROOT / relative) != expected:
            raise ValueError(f"frozen source drifted: {relative}")
    for row in registration["frozen_inputs"]:
        if _sha256(ROOT / row["path"]) != row["sha256"]:
            raise ValueError(f"frozen input drifted: {row['path']}")
    required = int(registration["validity_gates"]["required_logical_cpus"])
    if (os.cpu_count() or 0) < required:
        raise RuntimeError(f"host exposes fewer than {required} logical CPUs")


def _selector(result, method: str) -> tuple[int, ...]:
    raw = (
        result.selected_selector_tap
        if method == METHOD_M
        else result.selector_tap
    )
    return tuple(int(value) for value in raw)


def _lower_bound(result, method: str) -> float:
    return float(
        result.certified_best_bound if method == METHOD_M else result.lower_bound
    )


def _wall_seconds(result, method: str) -> float:
    return float(result.wall_seconds if method == METHOD_M else result.runtime_seconds)


def _terminal_class(result, method: str) -> str:
    if method == METHOD_M:
        return (
            "GLOBAL_TERMINAL"
            if result.status in {"PASS_OPTIMAL_MISOCP", "PASS_MISOCP_INFEASIBLE"}
            else "PARTIAL_OR_LIMIT"
        )
    return (
        "GLOBAL_TERMINAL"
        if result.status in {"OPTIMAL", "INFEASIBLE"}
        else "PARTIAL_OR_LIMIT"
    )


def _result_record(result, method: str) -> dict:
    record = asdict(result)
    if method == EXACT_MIQCP and result.configuration is not None:
        record["configuration"] = configuration_record(result.configuration)
    return record


def _physical_original_ac(result, gates: dict) -> bool:
    return bool(
        result.status in AC_SOLVED
        and math.isfinite(float(result.objective))
        and result.max_power_balance_residual_mva
        <= float(gates["original_ac_max_balance_residual_mva"])
        and result.max_limit_violation
        <= float(gates["original_ac_max_limit_violation"])
    )


def _run_kernel(network, controls, cuts, method: str, core: int, budget: float):
    if method == METHOD_M:
        return solve_jabr_joint_misocp(
            network,
            controls,
            time_limit_seconds=budget,
            relative_gap_tolerance=1e-5,
            threads=core,
            cycle_sdp_cuts=cuts,
            mip_focus="balanced",
            initial_selector_tap=None,
        )
    if method == EXACT_MIQCP:
        return solve_jabr_joint_miqcp(
            network,
            controls,
            time_limit_seconds=budget,
            relative_gap_tolerance=1e-5,
            threads=core,
            fixed_selector_tap=None,
        )
    raise ValueError(f"unknown method: {method}")


def _unique_selectors(results: list[tuple[int, object]], method: str):
    return tuple(sorted({_selector(result, method) for _core, result in results if _selector(result, method)}))


def _audit_selectors(network, controls, selectors, registration: dict) -> dict:
    audits = {}
    gates = registration["validity_gates"]
    for selector in selectors:
        configuration = configuration_from_selector_tap(selector, network, controls)
        study, result = solve_jabr_configuration_original_ac(
            network,
            controls,
            configuration,
            time_limit_seconds=float(
                registration["budgets"]["independent_original_ac_seconds_per_selector"]
            ),
            relative_gap_tolerance=1e-8,
            threads=int(registration["budgets"]["independent_original_ac_threads"]),
            warm_start_state=None,
        )
        key = ",".join(str(value) for value in selector)
        audits[key] = {
            "selector_tap": selector,
            "configuration": configuration_record(configuration),
            "study": study,
            "result_object": result,
            "original_ac": asdict(result),
            "physical": _physical_original_ac(result, gates),
        }
        print(json.dumps({
            "event": "independent_ac_finished",
            "selector_tap": selector,
            "status": result.status,
            "objective": _safe(result.objective),
            "balance_residual_mva": _safe(result.max_power_balance_residual_mva),
            "max_limit_violation": _safe(result.max_limit_violation),
            "runtime_seconds": result.runtime_seconds,
        }, sort_keys=True), flush=True)
    return audits


def _state_comparison(result, method: str, audit: dict) -> dict | None:
    if not audit["physical"]:
        return None
    flows = result.branch_flows_mw_mvar
    voltages = (
        result.voltage_magnitude_pu if method == METHOD_M else result.vm
    )
    if (
        not voltages
        or len(flows) != len(audit["study"].network.branches)
        or any(len(row) != 4 for row in flows)
    ):
        return None
    if method == METHOD_M:
        return audit_relaxation_state_against_original_ac(
            audit["study"], voltages, flows, audit["result_object"]
        )
    return audit_miqcp_state_against_original_ac(
        audit["study"], voltages, flows, audit["result_object"]
    )


def _certificate_metrics(lower_bound: float, audit: dict | None) -> dict:
    if audit is None or not audit["physical"] or not math.isfinite(lower_bound):
        return {
            "certified_gap_to_independent_ac": None,
            "lower_bound_leq_independent_ac": None,
        }
    ac_objective = float(audit["result_object"].objective)
    return {
        "certified_gap_to_independent_ac": max(0.0, ac_objective - lower_bound)
        / max(abs(ac_objective), 1.0),
        "lower_bound_leq_independent_ac": lower_bound <= ac_objective + 1e-4,
    }


def _comparison_rows(results, method: str, audits: dict) -> list[dict]:
    by_core = {core: result for core, result in results}
    baseline = by_core[1]
    baseline_class = _terminal_class(baseline, method)
    baseline_selector = _selector(baseline, method)
    baseline_wall = _wall_seconds(baseline, method)
    rows = []
    for core in (1, 4, 8):
        result = by_core[core]
        selector = _selector(result, method)
        audit = audits.get(",".join(str(value) for value in selector)) if selector else None
        lower = _lower_bound(result, method)
        terminal = _terminal_class(result, method)
        state_comparison = _state_comparison(result, method, audit) if audit else None
        row = {
            "method": method,
            "core_budget": core,
            "status": result.status,
            "terminal_class": terminal,
            "same_terminal_class_as_core1": terminal == baseline_class,
            "same_selector_as_core1": selector == baseline_selector,
            "wall_seconds": _wall_seconds(result, method),
            "speedup_vs_core1_if_comparable": (
                baseline_wall / _wall_seconds(result, method)
                if terminal == baseline_class and _wall_seconds(result, method) > 0.0
                else None
            ),
            "node_count": result.node_count,
            "node_throughput_per_second": (
                result.node_count / _wall_seconds(result, method)
                if math.isfinite(float(result.node_count))
                and _wall_seconds(result, method) > 0.0
                else None
            ),
            "objective": result.objective,
            "certified_lower_bound": lower,
            "native_relative_gap": result.relative_gap,
            "selector_tap": selector,
            "independent_original_ac_physical": (
                None if audit is None else audit["physical"]
            ),
            "independent_original_ac_objective": (
                None if audit is None else audit["result_object"].objective
            ),
            "independent_original_ac_balance_residual_mva": (
                None
                if audit is None
                else audit["result_object"].max_power_balance_residual_mva
            ),
            "independent_original_ac_max_limit_violation": (
                None if audit is None else audit["result_object"].max_limit_violation
            ),
            "state_vs_independent_original_ac": state_comparison,
            **_certificate_metrics(lower, audit),
        }
        rows.append(row)
    baseline_lower = rows[0]["certified_lower_bound"]
    baseline_gap = rows[0]["certified_gap_to_independent_ac"]
    for row in rows:
        row["lower_bound_improvement_vs_core1"] = (
            row["certified_lower_bound"] - baseline_lower
            if math.isfinite(float(row["certified_lower_bound"]))
            and math.isfinite(float(baseline_lower))
            else None
        )
        row["certified_gap_reduction_vs_core1"] = (
            baseline_gap - row["certified_gap_to_independent_ac"]
            if baseline_gap is not None
            and row["certified_gap_to_independent_ac"] is not None
            else None
        )
    return rows


def _render(record: dict, digest: str) -> str:
    lines = [
        f"# {record['group_id']} long-wall B&B core group v1",
        "",
        f"Status: **{record['status']}**",
        f"Case: `{record['case_key']}`; method: `{record['method']}`",
        f"Total group wall: {record['total_group_wall_seconds']:.6g} s",
        "",
        "| Cores | Status | Kernel time (s) | Nodes | Native gap (%) | Certified AC gap (%) | Lower bound | AC objective | AC physical | Same selector |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for row in record["comparisons"]:
        native_gap = row["native_relative_gap"]
        certified_gap = row["certified_gap_to_independent_ac"]
        lines.append(
            "| {core} | {status} | {wall:.6g} | {nodes} | {native} | {certified} | {lower} | {ac} | {physical} | {same} |".format(
                core=row["core_budget"],
                status=row["status"],
                wall=row["wall_seconds"],
                nodes=row["node_count"],
                native=("--" if native_gap is None else f"{100.0 * native_gap:.6g}"),
                certified=("--" if certified_gap is None else f"{100.0 * certified_gap:.6g}"),
                lower=row["certified_lower_bound"],
                ac=row["independent_original_ac_objective"],
                physical=row["independent_original_ac_physical"],
                same=row["same_selector_as_core1"],
            )
        )
    lines.extend((
        "",
        "Kernel timing excludes the shared Method-M root (when applicable) and all independent original-AC audits.",
        "One run per treatment is factual evidence, not a statistical timing claim. Different selectors and adverse/nonmonotone scaling are retained.",
        "",
        f"JSON SHA-256: {digest}",
        "",
    ))
    return "\n".join(lines)


def main() -> int:
    args = _arguments()
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    _validate_registration(registration)
    group = _group(registration, str(args.group_id))
    output = (
        Path(args.output).resolve()
        if args.output
        else RESULTS / f"jabr_nesta_table_v_hard_bnb_campaign_v1_{group['group_id']}.json"
    )
    markdown = output.with_suffix(".md")
    if output.exists() or markdown.exists():
        raise FileExistsError("refusing to overwrite formal hard B&B group evidence")

    frozen = {row["role"]: row for row in registration["frozen_inputs"]}
    network_path = ROOT / f"data/nesta/v0.7.0/{group['case_key']}.m"
    network, controls = load_jabr_inputs(
        network_path,
        ROOT / frozen["jabr_controls"]["path"],
        ROOT / frozen["jabr_manifest"]["path"],
        case_key=group["case_key"],
    )
    method = group["method"]
    started_utc = dt.datetime.now(dt.timezone.utc).isoformat()
    started = time.perf_counter()
    root_result = None
    cuts = ()
    if method == METHOD_M:
        print(json.dumps({
            "event": "shared_root_started",
            "group_id": group["group_id"],
            "case_key": group["case_key"],
        }, sort_keys=True), flush=True)
        root_result, cuts = solve_jabr_joint_root_cycle_sdp_loop(
            network,
            controls,
            time_limit_seconds=float(registration["budgets"]["cycle_sdp_root_seconds"]),
            max_cut_rounds=8,
            cut_tolerance=1e-7,
        )
        print(json.dumps({
            "event": "shared_root_finished",
            "status": root_result.status,
            "wall_seconds": root_result.wall_seconds,
            "cut_count": len(cuts),
        }, sort_keys=True), flush=True)

    results = []
    kernel_budget = float(registration["budgets"]["kernel_seconds_per_core"])
    for core in group["execution_order"]:
        core = int(core)
        print(json.dumps({
            "event": "kernel_started",
            "group_id": group["group_id"],
            "method": method,
            "core_budget": core,
            "time_limit_seconds": kernel_budget,
        }, sort_keys=True), flush=True)
        result = _run_kernel(network, controls, cuts, method, core, kernel_budget)
        results.append((core, result))
        print(json.dumps({
            "event": "kernel_finished",
            "group_id": group["group_id"],
            "method": method,
            "core_budget": core,
            "status": result.status,
            "wall_seconds": _wall_seconds(result, method),
            "objective": _safe(result.objective),
            "certified_lower_bound": _safe(_lower_bound(result, method)),
            "relative_gap": _safe(result.relative_gap),
            "node_count": _safe(result.node_count),
            "selector_tap": _selector(result, method),
        }, sort_keys=True), flush=True)

    selectors = _unique_selectors(results, method)
    audits = _audit_selectors(network, controls, selectors, registration)
    comparisons = _comparison_rows(results, method, audits)
    gates = registration["validity_gates"]
    checks = {
        "all_three_core_treatments_present": sorted(core for core, _ in results) == [1, 4, 8],
        "shared_method_m_root_certified_or_not_applicable": (
            method != METHOD_M
            or (root_result is not None and root_result.status == "PASS_CERTIFIED_JOINT_ROOT")
        ),
        "all_returned_selectors_independently_ac_physical": all(
            audit["physical"] for audit in audits.values()
        ),
        "all_finite_bounds_below_verified_ac": all(
            row["lower_bound_leq_independent_ac"] is not False
            for row in comparisons
        ),
        "truth_firewall_intact": all(
            value is False
            for key, value in registration["truth_firewall"].items()
            if key != "independent_ac_runs_after_complete_core_group"
        ) and registration["truth_firewall"]["independent_ac_runs_after_complete_core_group"],
        "kernel_budget_frozen": kernel_budget == 900.0,
        "required_logical_cpus_available": (os.cpu_count() or 0)
        >= int(gates["required_logical_cpus"]),
    }
    public_audits = {
        key: {
            name: value
            for name, value in audit.items()
            if name not in {"study", "result_object"}
        }
        for key, audit in audits.items()
    }
    record = {
        "schema_version": "jabr_nesta_table_v_hard_bnb_group_v1",
        "status": (
            "PASS_VALID_HARD_BNB_GROUP"
            if all(checks.values())
            else "PARTIAL_HARD_BNB_GROUP"
        ),
        "group_id": group["group_id"],
        "case_key": group["case_key"],
        "method": method,
        "execution_order": group["execution_order"],
        "started_at_utc": started_utc,
        "finished_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "model_dimensions": {
            "buses": len(network.buses),
            "branches": len(network.branches),
            "generators": len(network.generators),
        },
        "input_hashes": {
            "network": _sha256(network_path),
            "controls": frozen["jabr_controls"]["sha256"],
            "jabr_manifest": frozen["jabr_manifest"]["sha256"],
            "preregistration": _sha256(PREREGISTRATION),
        },
        "shared_method_m_root": (
            None
            if root_result is None
            else {
                "result": asdict(root_result),
                "cut_count": len(cuts),
                "cut_pool_sha256": _canonical_sha256([asdict(cut) for cut in cuts]),
            }
        ),
        "treatments": [
            {
                "method": method,
                "core_budget": core,
                "gurobi_threads_requested": core,
                "time_limit_seconds": kernel_budget,
                "result": _result_record(result, method),
            }
            for core, result in results
        ],
        "unique_returned_selector_count": len(selectors),
        "independent_original_ac_by_selector": public_audits,
        "comparisons": comparisons,
        "checks": checks,
        "information_firewall": registration["truth_firewall"],
        "total_group_wall_seconds": time.perf_counter() - started,
        "environment": {
            "python": platform.python_version(),
            "python_executable": os.path.realpath(os.sys.executable),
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
    markdown.write_text(_render(_safe(record), digest), encoding="utf-8")
    print(json.dumps({
        "event": "group_finished",
        "group_id": group["group_id"],
        "status": record["status"],
        "output": str(output),
        "sha256": digest,
        "total_group_wall_seconds": record["total_group_wall_seconds"],
    }, indent=2, sort_keys=True), flush=True)
    return 0 if record["status"].startswith("PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
