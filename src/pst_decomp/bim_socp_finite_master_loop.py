from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .bim_socp_siting_sizing_lower_bound import (
    run_case54_bim_socp_siting_sizing_lower_bound,
)
from .pst_siting import Site


@dataclass(frozen=True)
class BIMSOCFiniteMasterTraceRow:
    iteration: int
    site: Site
    size_name: str
    tap: int
    lower_bound: float
    ac_objective: float
    incumbent_objective: float
    cut_type: str


@dataclass(frozen=True)
class BIMSOCFiniteMasterLoopResult:
    status: str
    candidate_count: int
    evaluated_count: int
    pruned_count: int
    best_site: Site | None
    best_size_name: str | None
    best_tap: int | None
    best_objective: float
    exhaustive_objective: float
    optimality_gap: float
    initial_lower_bound: float
    initial_master_gap: float
    trace: tuple[BIMSOCFiniteMasterTraceRow, ...]


def run_case54_bim_socp_finite_master_loop(
    data_dir: str | Path,
    *,
    site_limit: int = 2,
    load_scale: float = 0.05,
    tolerance: float = 1e-7,
) -> BIMSOCFiniteMasterLoopResult:
    audit = run_case54_bim_socp_siting_sizing_lower_bound(
        data_dir,
        site_limit=site_limit,
        load_scale=load_scale,
    )
    rows = tuple(
        sorted(
            audit.rows,
            key=lambda row: (
                row.socp_master_objective,
                row.site,
                row.size_name,
                row.tap,
            ),
        )
    )
    incumbent = float("inf")
    best_site: Site | None = None
    best_size_name: str | None = None
    best_tap: int | None = None
    trace: list[BIMSOCFiniteMasterTraceRow] = []
    pruned_count = 0

    for row in rows:
        if row.socp_master_objective >= incumbent - tolerance:
            pruned_count = len(rows) - len(trace)
            break
        if row.ac_master_objective < incumbent:
            incumbent = row.ac_master_objective
            best_site = row.site
            best_size_name = row.size_name
            best_tap = row.tap
            cut_type = "incumbent"
        else:
            cut_type = "lower_bound"
        trace.append(
            BIMSOCFiniteMasterTraceRow(
                iteration=len(trace) + 1,
                site=row.site,
                size_name=row.size_name,
                tap=row.tap,
                lower_bound=row.socp_master_objective,
                ac_objective=row.ac_master_objective,
                incumbent_objective=incumbent,
                cut_type=cut_type,
            )
        )

    exhaustive = audit.best_ac_master_objective
    gap = abs(incumbent - exhaustive)
    initial_lb = min((row.socp_master_objective for row in rows), default=float("inf"))
    initial_gap = exhaustive - initial_lb
    status = (
        "PASS"
        if audit.status == "PASS"
        and trace
        and gap <= tolerance
        and len(trace) + pruned_count == len(rows)
        else "FAIL"
    )
    return BIMSOCFiniteMasterLoopResult(
        status=status,
        candidate_count=len(rows),
        evaluated_count=len(trace),
        pruned_count=pruned_count,
        best_site=best_site,
        best_size_name=best_size_name,
        best_tap=best_tap,
        best_objective=incumbent,
        exhaustive_objective=exhaustive,
        optimality_gap=gap,
        initial_lower_bound=initial_lb,
        initial_master_gap=initial_gap,
        trace=tuple(trace),
    )


def render_bim_socp_finite_master_loop_report(
    result: BIMSOCFiniteMasterLoopResult,
) -> str:
    lines = [
        "# BIM SOCP Finite Master Loop",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `case54_bim_socp_lower_bound_master_loop`",
        "- limitation: `valid but weak lower-bound loop; not a full MISOCP branch-and-cut proof`",
        "",
        "## Summary",
        "",
        f"- candidate_count: `{result.candidate_count}`",
        f"- evaluated_count: `{result.evaluated_count}`",
        f"- pruned_count: `{result.pruned_count}`",
        f"- best_site: `{result.best_site}`",
        f"- best_size_name: `{result.best_size_name}`",
        f"- best_tap: `{result.best_tap}`",
        f"- best_objective: `{result.best_objective:.6e}`",
        f"- exhaustive_objective: `{result.exhaustive_objective:.6e}`",
        f"- optimality_gap: `{result.optimality_gap:.6e}`",
        f"- initial_lower_bound: `{result.initial_lower_bound:.6e}`",
        f"- initial_master_gap: `{result.initial_master_gap:.6e}`",
        "",
        "## Trace",
        "",
        "| iter | site | size | tap | lower_bound | ac_objective | incumbent | cut |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in result.trace:
        lines.append(
            f"| {row.iteration} | {row.site} | {row.size_name} | {row.tap} | "
            f"{row.lower_bound:.6e} | {row.ac_objective:.6e} | "
            f"{row.incumbent_objective:.6e} | {row.cut_type} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "This audit replays a finite master loop ordered by solver-backed",
            "BIM/SOCP lower bounds. Each selected candidate is evaluated with",
            "the near-AC lifted objective to update an incumbent. On this",
            "small 54-node domain the lower bounds are valid but weak, so the",
            "loop proves finite-domain closure without pruning candidates.",
        ]
    )
    return "\n".join(lines) + "\n"
