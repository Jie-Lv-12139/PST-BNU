#!/usr/bin/env python3
"""Finalize the immutable Jabr B&B core-scaling JSON after renderer failure."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MATRIX = ROOT / "results/experiments/jabr_nesta_table_v_bnb_core_scaling_matrix_v1.json"
REPORT = MATRIX.with_suffix(".md")
PREREGISTRATION = (
    ROOT / "experiments/jabr_nesta_table_v_bnb_core_scaling_v1_preregistration.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _method_label(method: str) -> str:
    return "Method M MISOCP" if method.startswith("METHOD_M") else "Exact AC-MIQCP"


def _validate(matrix: dict) -> None:
    if matrix.get("status") != "PASS_COMPLETE_13_CASE_CORE_SCALING_MATRIX":
        raise ValueError("matrix is not a complete passing computation")
    if int(matrix.get("case_count", -1)) != 13:
        raise ValueError("matrix does not contain all 13 Table-V cases")
    if len(matrix.get("rows", ())) != 78:
        raise ValueError("matrix must contain 13 cases x 2 methods x 3 cores")
    if matrix["preregistration"]["sha256"] != _sha256(PREREGISTRATION):
        raise ValueError("matrix preregistration hash drifted")
    seen = []
    for output in matrix["case_outputs"]:
        path = ROOT / output["path"]
        if not path.exists() or _sha256(path) != output["sha256"]:
            raise ValueError(f"case output drifted: {output['case_key']}")
        case = json.loads(path.read_text(encoding="utf-8"))
        if case["status"] != "PASS_VALID_CORE_SCALING_CASE":
            raise ValueError(f"case did not pass: {output['case_key']}")
        if not all(bool(value) for value in case["checks"].values()):
            raise ValueError(f"case check failed: {output['case_key']}")
        seen.append(output["case_key"])
    if seen != matrix["case_order"]:
        raise ValueError("case output order drifted")


def _render(matrix: dict, matrix_digest: str) -> str:
    lines = [
        "# Jabr Table-V B&B core-scaling matrix v1",
        "",
        f"Status: **{matrix['status']}**",
        f"Cases: {matrix['case_count']}; immutable matrix wall time: {matrix['matrix_wall_seconds']} s",
        "",
        "Finalization note: the frozen matrix runner completed and wrote the JSON, then its Markdown formatter raised `TypeError: str.format() got multiple values for keyword argument 'method'`. This finalizer verified every case hash and check before creating only this Markdown file; no solver result or JSON field was rewritten.",
        "",
        "## Aggregate",
        "",
        "| Method | Cores | Same terminal | Same selector | Global terminal | Geomean speedup* | Faster/slower |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in matrix["aggregate"]:
        speedup = row["geometric_mean_speedup_on_same_terminal_class"]
        lines.append(
            f"| {_method_label(row['method'])} | {row['core_budget']} | "
            f"{row['same_terminal_class_case_count']}/{row['case_count']} | "
            f"{row['same_selector_case_count']}/{row['case_count']} | "
            f"{row['global_terminal_case_count']}/{row['case_count']} | "
            f"{'--' if speedup is None else f'{speedup:.4g}x'} | "
            f"{row['faster_than_core1_case_count']}/{row['slower_than_core1_case_count']} |"
        )
    lines.extend((
        "",
        "## Full factual table",
        "",
        "| Case | Method | Cores | Terminal | Status-comparable | Same selector | Time (s) | Speedup* | Nodes | Gap (%) | AC objective |",
        "|---|---|---:|---|---|---|---:|---:|---:|---:|---:|",
    ))
    for row in matrix["rows"]:
        speedup = row["speedup_vs_core1_if_comparable"]
        gap = row["relative_gap"]
        lines.append(
            f"| {row['case_key'].removeprefix('nesta_')} | "
            f"{'M-MISOCP' if row['method'].startswith('METHOD_M') else 'AC-MIQCP'} | "
            f"{row['core_budget']} | {row['terminal_class']} | "
            f"{row['same_terminal_class_as_core1']} | {row['same_selector_as_core1']} | "
            f"{row['wall_seconds']:.6g} | "
            f"{'--' if speedup is None else f'{speedup:.4g}x'} | "
            f"{row['node_count']} | {'--' if gap is None else f'{100.0 * gap:.6g}'} | "
            f"{row['independent_original_ac_objective']} |"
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
            f"| {case_key.removeprefix('nesta_')} | "
            f"{row['frozen_single_core_full_flow_seconds']:.6g} | "
            f"{row['frozen_single_core_misocp_kernel_seconds']:.6g} | "
            f"{100.0 * row['kernel_wall_fraction']:.4g} | "
            f"{row['perfect_kernel_scaling_upper_bound_speedup_core4']:.4g}x | "
            f"{row['perfect_kernel_scaling_upper_bound_speedup_core8']:.4g}x |"
        )
    lines.extend((
        "",
        "## Evidence-bounded interpretation",
        "",
        "- Method-M MISOCP has 4-core and 8-core geometric-mean kernel speedups of 1.149x and 1.134x on same-terminal rows. The strongest individual signal is case39_epri: 46.12 s at one core, 5.70 s at four cores, and 12.89 s at eight cores; more cores are not monotonically better.",
        "- Exact AC-MIQCP has 4-core and 8-core geometric-mean kernel speedups of 1.185x and 1.252x. On hard 60-second rows, wall time is fixed by the limit, so the meaningful output is the bound/gap and independently AC-verified incumbent, not nominal speedup.",
        "- Method M changes selector or terminal class on several multicore rows. Those outcomes are retained. In particular, case14_ieee and case30_ieee are globally terminal at one core but numerically partial at four/eight cores under the same cut pool, so no multicore robustness claim is supported.",
        "- The frozen full-flow phase shares show why kernel parallelism usually cannot accelerate the whole decomposition much: most cases spend their wall time in root/cut generation, fixed-partition work, and especially independent original-AC verification. case39_epri is the exception where the MISOCP kernel is material and four cores help substantially.",
        "- One run per treatment on one host is exploratory scaling evidence, not a statistical performance study. The defensible paper claim remains certificate coverage and incumbent robustness; multicore speed is a secondary, case-dependent engineering result.",
        "",
        "*Speedup is descriptive and shown only against core 1 when the terminal class matches. The Amdahl rows are upper-bound diagnostics based on frozen single-core phase shares, not measured end-to-end multicore runs.",
        "",
        f"Immutable JSON SHA-256: {matrix_digest}",
        "",
    ))
    return "\n".join(lines)


def main() -> int:
    if REPORT.exists():
        raise FileExistsError("refusing to overwrite finalized matrix Markdown")
    matrix = json.loads(MATRIX.read_text(encoding="utf-8"))
    _validate(matrix)
    before = _sha256(MATRIX)
    REPORT.write_text(_render(matrix, before), encoding="utf-8")
    after = _sha256(MATRIX)
    if after != before:
        raise RuntimeError("immutable matrix changed during finalization")
    print(json.dumps({
        "status": "PASS_READ_ONLY_MATRIX_FINALIZATION",
        "matrix": str(MATRIX),
        "matrix_sha256": before,
        "report": str(REPORT),
        "report_sha256": _sha256(REPORT),
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
