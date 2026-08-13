#!/usr/bin/env python3
"""Run one frozen Jabr Table-V B&B core-scaling case."""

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
    configuration_from_selector_tap,
    configuration_record,
    load_jabr_inputs,
    solve_jabr_configuration_original_ac,
)


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = (
    ROOT / "experiments/jabr_nesta_table_v_bnb_core_scaling_v1_preregistration.json"
)
RESULTS = ROOT / "results/experiments"
AC_SOLVED = {
    "OPTIMAL",
    "TIME_LIMIT_WITH_SOLUTION",
    "SUBOPTIMAL_WITH_SOLUTION",
    "BOUND_TARGET_REACHED_WITH_SOLUTION",
}


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--case-key", required=True)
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


def _validate_registration(registration: dict) -> None:
    if registration.get("status") != "FROZEN_BEFORE_FORMAL_EXECUTION":
        raise ValueError("core-scaling preregistration is not frozen")
    frozen = registration["frozen_inputs"]
    for path_key, digest_key in (
        ("controls_path", "controls_sha256"),
        ("jabr_manifest_path", "jabr_manifest_sha256"),
        ("base_method_m_preregistration_path", "base_method_m_preregistration_sha256"),
    ):
        path = ROOT / frozen[path_key]
        if _sha256(path) != frozen[digest_key]:
            raise ValueError(f"frozen input drifted: {path_key}")
    if not registration["source_hashes"]:
        raise ValueError("source hashes were not frozen before execution")
    for relative, digest in registration["source_hashes"].items():
        if _sha256(ROOT / relative) != digest:
            raise ValueError(f"frozen source drifted: {relative}")
    required = int(registration["validity_gates"]["required_logical_cpus"])
    if (os.cpu_count() or 0) < required:
        raise RuntimeError(f"host exposes fewer than {required} logical CPUs")


def _selector_counts(configuration) -> dict:
    return {
        "generators_off": sum(1 - value for value in configuration.generator_on),
        "capacitors_connected": sum(
            abs(value) > 1e-9 for value in configuration.capacitor_mvar_at_1pu
        ),
        "inductors_connected": sum(
            abs(value) > 1e-9 for value in configuration.inductor_mvar_at_1pu
        ),
    }


def _method_m_treatment(network, controls, cuts, core: int, registration: dict) -> dict:
    budget = float(registration["budgets"]["method_m_misocp_seconds_per_core"])
    result = solve_jabr_joint_misocp(
        network,
        controls,
        time_limit_seconds=budget,
        relative_gap_tolerance=float(
            registration["fixed_models"]["relative_gap_tolerance"]
        ),
        threads=core,
        cycle_sdp_cuts=cuts,
    )
    return {
        "method": "METHOD_M_JOINT_KOCUK_MISOCP_BNB_KERNEL",
        "core_budget": core,
        "gurobi_threads_requested": core,
        "time_limit_seconds": budget,
        "result": asdict(result),
        "node_throughput_per_second": (
            result.node_count / result.wall_seconds
            if math.isfinite(result.node_count) and result.wall_seconds > 0.0
            else None
        ),
    }


def _miqcp_treatment(network, controls, core: int, registration: dict) -> dict:
    budget = float(registration["budgets"]["exact_miqcp_seconds_per_core"])
    result = solve_jabr_joint_miqcp(
        network,
        controls,
        time_limit_seconds=budget,
        relative_gap_tolerance=float(
            registration["fixed_models"]["relative_gap_tolerance"]
        ),
        threads=core,
    )
    return {
        "method": "EXACT_JOINT_AC_MIQCP_BNB_KERNEL",
        "core_budget": core,
        "gurobi_threads_requested": core,
        "time_limit_seconds": budget,
        "result": {
            **asdict(result),
            "configuration": (
                None
                if result.configuration is None
                else configuration_record(result.configuration)
            ),
        },
        "node_throughput_per_second": (
            result.node_count / result.runtime_seconds
            if math.isfinite(result.node_count) and result.runtime_seconds > 0.0
            else None
        ),
    }


def _returned_selectors(treatments: list[dict]) -> tuple[tuple[int, ...], ...]:
    selectors = set()
    for row in treatments:
        result = row["result"]
        raw = (
            result.get("selected_selector_tap")
            if row["method"].startswith("METHOD_M")
            else result.get("selector_tap")
        )
        if raw:
            selectors.add(tuple(int(value) for value in raw))
    return tuple(sorted(selectors))


def _audit_selectors(
    network,
    controls,
    selectors: tuple[tuple[int, ...], ...],
    registration: dict,
) -> dict[str, dict]:
    records = {}
    for selector in selectors:
        configuration = configuration_from_selector_tap(selector, network, controls)
        _study, result = solve_jabr_configuration_original_ac(
            network,
            controls,
            configuration,
            time_limit_seconds=float(
                registration["budgets"][
                    "independent_original_ac_seconds_per_unique_selector"
                ]
            ),
            relative_gap_tolerance=1e-8,
            threads=int(
                registration["budgets"]["independent_original_ac_threads"]
            ),
            warm_start_state=None,
        )
        records[",".join(str(value) for value in selector)] = {
            "selector_tap": selector,
            "configuration": configuration_record(configuration),
            "counts": _selector_counts(configuration),
            "original_ac": asdict(result),
        }
    return records


def _terminal_class(method: str, result: dict) -> str:
    if method.startswith("METHOD_M"):
        status = str(result["status"])
        if status in {"PASS_OPTIMAL_MISOCP", "PASS_MISOCP_INFEASIBLE"}:
            return "GLOBAL_TERMINAL"
        return "PARTIAL_OR_LIMIT"
    status = str(result["status"])
    if status in {"OPTIMAL", "INFEASIBLE"}:
        return "GLOBAL_TERMINAL"
    return "PARTIAL_OR_LIMIT"


def _physical_ac(record: dict, registration: dict) -> bool:
    result = record["original_ac"]
    gates = registration["validity_gates"]
    return bool(
        result["status"] in AC_SOLVED
        and result["max_power_balance_residual_mva"]
        <= float(gates["original_ac_max_balance_residual_mva"])
        and result["max_limit_violation"]
        <= float(gates["original_ac_max_limit_violation"])
    )


def _comparisons(
    treatments: list[dict],
    audits: dict[str, dict],
    registration: dict,
) -> list[dict]:
    by_method: dict[str, dict[int, dict]] = {}
    for row in treatments:
        by_method.setdefault(row["method"], {})[int(row["core_budget"])] = row
    comparisons = []
    for method, rows in by_method.items():
        baseline = rows[1]
        baseline_result = baseline["result"]
        baseline_time = float(
            baseline_result["wall_seconds"]
            if method.startswith("METHOD_M")
            else baseline_result["runtime_seconds"]
        )
        baseline_selector = (
            baseline_result.get("selected_selector_tap")
            if method.startswith("METHOD_M")
            else baseline_result.get("selector_tap")
        ) or []
        for core in (1, 4, 8):
            row = rows[core]
            result = row["result"]
            wall = float(
                result["wall_seconds"]
                if method.startswith("METHOD_M")
                else result["runtime_seconds"]
            )
            selector = (
                result.get("selected_selector_tap")
                if method.startswith("METHOD_M")
                else result.get("selector_tap")
            ) or []
            same_terminal = _terminal_class(method, result) == _terminal_class(
                method, baseline_result
            )
            key = ",".join(str(value) for value in selector)
            audit = audits.get(key)
            comparisons.append({
                "method": method,
                "core_budget": core,
                "terminal_class": _terminal_class(method, result),
                "same_terminal_class_as_core1": same_terminal,
                "same_selector_as_core1": list(selector) == list(baseline_selector),
                "wall_seconds": wall,
                "speedup_vs_core1_if_comparable": (
                    baseline_time / wall if same_terminal and wall > 0.0 else None
                ),
                "node_count": result.get("node_count"),
                "node_throughput_per_second": row["node_throughput_per_second"],
                "objective": result.get("objective"),
                "certified_lower_bound": (
                    result.get("certified_best_bound")
                    if method.startswith("METHOD_M")
                    else result.get("lower_bound")
                ),
                "relative_gap": result.get("relative_gap"),
                "selector_tap": selector,
                "independent_original_ac_physical": (
                    None
                    if audit is None
                    else _physical_ac(audit, registration)
                ),
                "independent_original_ac_objective": (
                    None if audit is None else audit["original_ac"]["objective"]
                ),
            })
    return comparisons


def _render(record: dict, digest: str) -> str:
    lines = [
        f"# {record['case_key']} Jabr Table-V B&B core scaling v1",
        "",
        f"Status: **{record['status']}**",
        f"Shared cycle-SDP cuts: {record['shared_method_m_root']['cut_count']}",
        f"Shared root time: {record['shared_method_m_root']['wall_seconds']} s",
        "",
        "| Method | Cores | Status | Time (s) | Nodes | Gap (%) | Speedup* | Same selector | AC physical |",
        "|---|---:|---|---:|---:|---:|---:|---|---|",
    ]
    treatments = {
        (row["method"], row["core_budget"]): row for row in record["treatments"]
    }
    for row in record["comparisons"]:
        treatment = treatments[(row["method"], row["core_budget"])]
        result = treatment["result"]
        status = result["status"]
        gap = row["relative_gap"]
        lines.append(
            "| {method} | {core} | {status} | {wall:.6g} | {nodes} | {gap} | {speedup} | {same} | {ac} |".format(
                method=("Method M MISOCP" if row["method"].startswith("METHOD_M") else "Exact AC-MIQCP"),
                core=row["core_budget"],
                status=status,
                wall=row["wall_seconds"],
                nodes=row["node_count"],
                gap=("--" if gap is None else f"{100.0 * gap:.6g}"),
                speedup=(
                    "--"
                    if row["speedup_vs_core1_if_comparable"] is None
                    else f"{row['speedup_vs_core1_if_comparable']:.4g}x"
                ),
                same=row["same_selector_as_core1"],
                ac=row["independent_original_ac_physical"],
            )
        )
    lines.extend((
        "",
        "*Speedup is shown only for the same terminal-class comparison. Different selectors and partial terminations are retained, not repaired.",
        "The common root/cut-generation time and independent AC audits are outside both B&B kernel timings.",
        "",
        f"JSON SHA-256: {digest}",
        "",
    ))
    return "\n".join(lines)


def main() -> int:
    args = _arguments()
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    _validate_registration(registration)
    case_key = str(args.case_key)
    if case_key not in registration["case_order"]:
        raise ValueError("case is outside the frozen Table-V order")
    label = case_key.removeprefix("nesta_")
    output = (
        Path(args.output).resolve()
        if args.output
        else RESULTS / f"jabr_nesta_table_v_bnb_core_scaling_v1_{label}.json"
    )
    markdown = output.with_suffix(".md")
    if output.exists() or markdown.exists():
        raise FileExistsError("refusing to overwrite formal core-scaling evidence")

    network_path = ROOT / f"data/nesta/v0.7.0/{case_key}.m"
    controls_path = ROOT / registration["frozen_inputs"]["controls_path"]
    manifest_path = ROOT / registration["frozen_inputs"]["jabr_manifest_path"]
    network, controls = load_jabr_inputs(
        network_path,
        controls_path,
        manifest_path,
        case_key=case_key,
    )
    started = time.perf_counter()
    root_result, cuts = solve_jabr_joint_root_cycle_sdp_loop(
        network,
        controls,
        time_limit_seconds=float(
            registration["budgets"]["cycle_sdp_root_seconds_per_case"]
        ),
        max_cut_rounds=8,
        cut_tolerance=1e-7,
    )
    case_index = registration["case_order"].index(case_key)
    order = tuple(
        int(value)
        for value in registration["execution_order_cycle"][case_index % 3]
    )
    treatments: list[dict] = []
    for core in order:
        treatments.append(_method_m_treatment(network, controls, cuts, core, registration))
    for core in order:
        treatments.append(_miqcp_treatment(network, controls, core, registration))
    selectors = _returned_selectors(treatments)
    audits = _audit_selectors(network, controls, selectors, registration)

    gates = registration["validity_gates"]
    bound_order_ok = True
    for row in treatments:
        result = row["result"]
        objective = result.get("objective")
        lower = (
            result.get("certified_best_bound")
            if row["method"].startswith("METHOD_M")
            else result.get("lower_bound")
        )
        if (
            objective is not None
            and lower is not None
            and math.isfinite(float(objective))
            and math.isfinite(float(lower))
            and float(lower) > float(objective) + float(gates["bound_order_tolerance"])
        ):
            bound_order_ok = False
    checks = {
        "shared_root_certified": root_result.status == "PASS_CERTIFIED_JOINT_ROOT",
        "all_six_treatments_present": len(treatments) == 6,
        "all_core_budgets_present_per_method": all(
            sorted(
                row["core_budget"]
                for row in treatments
                if row["method"] == method
            ) == [1, 4, 8]
            for method in {
                "METHOD_M_JOINT_KOCUK_MISOCP_BNB_KERNEL",
                "EXACT_JOINT_AC_MIQCP_BNB_KERNEL",
            }
        ),
        "bound_order_valid": bound_order_ok,
        "all_returned_selectors_independently_ac_physical": all(
            _physical_ac(record, registration) for record in audits.values()
        ),
        "truth_firewall_intact": all(
            value is False
            for key, value in registration["truth_firewall"].items()
            if key != "independent_ac_runs_after_both_kernels"
        ) and registration["truth_firewall"]["independent_ac_runs_after_both_kernels"],
    }
    record = {
        "schema_version": "jabr_nesta_table_v_bnb_core_scaling_case_v1",
        "status": (
            "PASS_VALID_CORE_SCALING_CASE"
            if all(checks.values())
            else "PARTIAL_CORE_SCALING_CASE"
        ),
        "case_key": case_key,
        "finished_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "execution_order": order,
        "model_dimensions": {
            "buses": len(network.buses),
            "branches": len(network.branches),
            "generators": len(network.generators),
        },
        "input_hashes": {
            "network": _sha256(network_path),
            "controls": _sha256(controls_path),
            "jabr_manifest": _sha256(manifest_path),
            "preregistration": _sha256(PREREGISTRATION),
        },
        "shared_method_m_root": {
            "result": asdict(root_result),
            "cut_count": len(cuts),
            "cut_pool_sha256": _canonical_sha256([asdict(cut) for cut in cuts]),
            "wall_seconds": root_result.wall_seconds,
        },
        "treatments": treatments,
        "unique_returned_selector_count": len(selectors),
        "independent_original_ac_by_selector": audits,
        "comparisons": _comparisons(treatments, audits, registration),
        "checks": checks,
        "information_firewall": registration["truth_firewall"],
        "total_case_wall_seconds": time.perf_counter() - started,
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
    markdown.write_text(_render(record, digest), encoding="utf-8")
    print(json.dumps({
        "event": "case_finished",
        "case_key": case_key,
        "status": record["status"],
        "output": str(output),
        "sha256": digest,
        "case_wall_seconds": record["total_case_wall_seconds"],
    }, indent=2, sort_keys=True), flush=True)
    return 0 if record["status"].startswith("PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
