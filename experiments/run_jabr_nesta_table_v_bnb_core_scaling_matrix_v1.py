#!/usr/bin/env python3
"""Run and summarize the frozen 13-case Jabr B&B core-scaling matrix."""

from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = (
    ROOT / "experiments/jabr_nesta_table_v_bnb_core_scaling_v1_preregistration.json"
)
CASE_RUNNER = ROOT / "experiments/run_jabr_nesta_table_v_bnb_core_scaling_case_v1.py"
RESULTS = ROOT / "results/experiments"
OUTPUT = RESULTS / "jabr_nesta_table_v_bnb_core_scaling_matrix_v1.json"
MARKDOWN = OUTPUT.with_suffix(".md")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _case_output(case_key: str) -> Path:
    return RESULTS / (
        "jabr_nesta_table_v_bnb_core_scaling_v1_"
        + case_key.removeprefix("nesta_")
        + ".json"
    )


def _frozen_method_m_path(case_key: str) -> Path:
    return RESULTS / (
        "jabr_nesta_table_v_"
        + case_key.removeprefix("nesta_")
        + "_method_m_cycle_sdp_v4.json"
    )


def _amdahl_diagnostic(case_key: str) -> dict | None:
    path = _frozen_method_m_path(case_key)
    if not path.exists():
        return None
    record = json.loads(path.read_text(encoding="utf-8"))
    method = record["method_m"]
    full = float(method["wall_seconds"])
    kernel = sum(
        float(visit["misocp"].get("wall_seconds") or 0.0)
        for visit in method["visits"]
    )
    fraction = min(1.0, max(0.0, kernel / full)) if full > 0.0 else 0.0
    return {
        "frozen_path": str(path.relative_to(ROOT)),
        "frozen_sha256": _sha256(path),
        "frozen_single_core_full_flow_seconds": full,
        "frozen_single_core_misocp_kernel_seconds": kernel,
        "kernel_wall_fraction": fraction,
        "perfect_kernel_scaling_upper_bound_speedup_core4": (
            1.0 / ((1.0 - fraction) + fraction / 4.0)
        ),
        "perfect_kernel_scaling_upper_bound_speedup_core8": (
            1.0 / ((1.0 - fraction) + fraction / 8.0)
        ),
        "interpretation": "diagnostic upper bound from frozen phase shares, not a measured multicore full-flow speedup",
    }


def _compact_rows(records: list[dict]) -> list[dict]:
    rows = []
    for case in records:
        for comparison in case["comparisons"]:
            rows.append({
                "case_key": case["case_key"],
                **comparison,
            })
    return rows


def _geomean(values: list[float]) -> float | None:
    positive = [value for value in values if value > 0.0 and math.isfinite(value)]
    if not positive:
        return None
    return math.exp(sum(math.log(value) for value in positive) / len(positive))


def _aggregate(rows: list[dict], method: str, core: int) -> dict:
    selected = [
        row for row in rows
        if row["method"] == method and int(row["core_budget"]) == core
    ]
    comparable = [
        float(row["speedup_vs_core1_if_comparable"])
        for row in selected
        if row["speedup_vs_core1_if_comparable"] is not None
    ]
    return {
        "method": method,
        "core_budget": core,
        "case_count": len(selected),
        "same_terminal_class_case_count": sum(
            bool(row["same_terminal_class_as_core1"]) for row in selected
        ),
        "same_selector_case_count": sum(
            bool(row["same_selector_as_core1"]) for row in selected
        ),
        "global_terminal_case_count": sum(
            row["terminal_class"] == "GLOBAL_TERMINAL" for row in selected
        ),
        "geometric_mean_speedup_on_same_terminal_class": _geomean(comparable),
        "faster_than_core1_case_count": sum(value > 1.0 for value in comparable),
        "slower_than_core1_case_count": sum(value < 1.0 for value in comparable),
    }


def _render(matrix: dict, digest: str) -> str:
    lines = [
        "# Jabr Table-V B&B core-scaling matrix v1",
        "",
        f"Status: **{matrix['status']}**",
        f"Cases: {matrix['case_count']}; matrix wall time: {matrix['matrix_wall_seconds']} s",
        "",
        "## Aggregate",
        "",
        "| Method | Cores | Same terminal | Same selector | Global terminal | Geomean speedup* | Faster/slower |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in matrix["aggregate"]:
        lines.append(
            "| {method} | {core_budget} | {same_terminal_class_case_count}/{case_count} | "
            "{same_selector_case_count}/{case_count} | {global_terminal_case_count}/{case_count} | "
            "{speedup} | {faster_than_core1_case_count}/{slower_than_core1_case_count} |".format(
                **row,
                method=("Method M MISOCP" if row["method"].startswith("METHOD_M") else "Exact AC-MIQCP"),
                speedup=(
                    "--"
                    if row["geometric_mean_speedup_on_same_terminal_class"] is None
                    else f"{row['geometric_mean_speedup_on_same_terminal_class']:.4g}x"
                ),
            )
        )
    lines.extend((
        "",
        "## Full factual table",
        "",
        "| Case | Method | Cores | Terminal | Status-comparable | Same selector | Time (s) | Speedup* | Nodes | Gap (%) | AC objective |",
        "|---|---|---:|---|---|---|---:|---:|---:|---:|---:|",
    ))
    for row in matrix["rows"]:
        lines.append(
            "| {case} | {method} | {core} | {terminal} | {comparable} | {same} | {time:.6g} | {speedup} | {nodes} | {gap} | {ac} |".format(
                case=row["case_key"].removeprefix("nesta_"),
                method=("M-MISOCP" if row["method"].startswith("METHOD_M") else "AC-MIQCP"),
                core=row["core_budget"],
                terminal=row["terminal_class"],
                comparable=row["same_terminal_class_as_core1"],
                same=row["same_selector_as_core1"],
                time=row["wall_seconds"],
                speedup=(
                    "--"
                    if row["speedup_vs_core1_if_comparable"] is None
                    else f"{row['speedup_vs_core1_if_comparable']:.4g}x"
                ),
                nodes=row["node_count"],
                gap=(
                    "--"
                    if row["relative_gap"] is None
                    else f"{100.0 * row['relative_gap']:.6g}"
                ),
                ac=row["independent_original_ac_objective"],
            )
        )
    lines.extend((
        "",
        "## Frozen full-flow Amdahl diagnostic",
        "",
        "| Case | Frozen full flow (s) | MISOCP kernel (s) | Kernel share (%) | Perfect 4-core ceiling | Perfect 8-core ceiling |",
        "|---|---:|---:|---:|---:|---:|",
    ))
    for case_key in matrix["case_order"]:
        row = matrix["amdahl_diagnostics"].get(case_key)
        if row is None:
            continue
        lines.append(
            "| {case} | {full:.6g} | {kernel:.6g} | {share:.4g} | {s4:.4g}x | {s8:.4g}x |".format(
                case=case_key.removeprefix("nesta_"),
                full=row["frozen_single_core_full_flow_seconds"],
                kernel=row["frozen_single_core_misocp_kernel_seconds"],
                share=100.0 * row["kernel_wall_fraction"],
                s4=row["perfect_kernel_scaling_upper_bound_speedup_core4"],
                s8=row["perfect_kernel_scaling_upper_bound_speedup_core8"],
            )
        )
    lines.extend((
        "",
        "*Speedup is descriptive and only shown against core 1 when the terminal class matches. One run per treatment is insufficient for a statistical speed claim.",
        "The Amdahl rows are upper-bound diagnostics based on frozen single-core phase shares; they are not measured end-to-end multicore runs.",
        "",
        f"JSON SHA-256: {digest}",
        "",
    ))
    return "\n".join(lines)


def main() -> int:
    if OUTPUT.exists() or MARKDOWN.exists():
        raise FileExistsError("refusing to overwrite formal matrix evidence")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    for relative, expected in registration["source_hashes"].items():
        if _sha256(ROOT / relative) != expected:
            raise ValueError(f"frozen source drifted: {relative}")
    records = []
    started = time.perf_counter()
    for index, case_key in enumerate(registration["case_order"], start=1):
        output = _case_output(case_key)
        if output.exists():
            record = json.loads(output.read_text(encoding="utf-8"))
            source = "RESUMED_EXISTING_FORMAL_CASE_OUTPUT"
        else:
            command = (
                sys.executable,
                str(CASE_RUNNER),
                "--case-key",
                case_key,
                "--output",
                str(output),
            )
            print(json.dumps({
                "event": "case_started",
                "index": index,
                "case_count": len(registration["case_order"]),
                "case_key": case_key,
                "command": list(command),
            }, sort_keys=True), flush=True)
            completed = subprocess.run(command, cwd=ROOT, check=False, env=os.environ.copy())
            if not output.exists():
                raise RuntimeError(
                    f"case runner returned {completed.returncode} without output: {case_key}"
                )
            record = json.loads(output.read_text(encoding="utf-8"))
            source = "FRESH_FORMAL_EXECUTION"
        if record["input_hashes"]["preregistration"] != _sha256(PREREGISTRATION):
            raise ValueError(f"case output preregistration mismatch: {case_key}")
        records.append(record)
        print(json.dumps({
            "event": "case_collected",
            "case_key": case_key,
            "status": record["status"],
            "source": source,
            "output": str(output),
            "sha256": _sha256(output),
        }, sort_keys=True), flush=True)
    rows = _compact_rows(records)
    methods = (
        "METHOD_M_JOINT_KOCUK_MISOCP_BNB_KERNEL",
        "EXACT_JOINT_AC_MIQCP_BNB_KERNEL",
    )
    aggregate = [
        _aggregate(rows, method, core)
        for method in methods
        for core in (1, 4, 8)
    ]
    matrix = {
        "schema_version": "jabr_nesta_table_v_bnb_core_scaling_matrix_v1",
        "status": (
            "PASS_COMPLETE_13_CASE_CORE_SCALING_MATRIX"
            if all(record["status"].startswith("PASS") for record in records)
            else "PARTIAL_COMPLETE_MATRIX_WITH_INVALID_OR_UNVERIFIED_CASES"
        ),
        "preregistration": {
            "path": str(PREREGISTRATION.relative_to(ROOT)),
            "sha256": _sha256(PREREGISTRATION),
        },
        "case_runner": {
            "path": str(CASE_RUNNER.relative_to(ROOT)),
            "sha256": _sha256(CASE_RUNNER),
        },
        "case_order": registration["case_order"],
        "case_count": len(records),
        "rows": rows,
        "aggregate": aggregate,
        "amdahl_diagnostics": {
            case_key: _amdahl_diagnostic(case_key)
            for case_key in registration["case_order"]
        },
        "case_outputs": [
            {
                "case_key": record["case_key"],
                "status": record["status"],
                "path": str(_case_output(record["case_key"]).relative_to(ROOT)),
                "sha256": _sha256(_case_output(record["case_key"])),
            }
            for record in records
        ],
        "matrix_wall_seconds": time.perf_counter() - started,
        "claim_boundary": registration["analysis_rules"],
    }
    OUTPUT.write_text(
        json.dumps(matrix, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha256(OUTPUT)
    MARKDOWN.write_text(_render(matrix, digest), encoding="utf-8")
    print(json.dumps({
        "event": "matrix_finished",
        "status": matrix["status"],
        "output": str(OUTPUT),
        "sha256": digest,
        "matrix_wall_seconds": matrix["matrix_wall_seconds"],
    }, indent=2, sort_keys=True), flush=True)
    return 0 if matrix["status"].startswith("PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
