from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .bim_socp_finite_master_loop import run_case54_bim_socp_finite_master_loop
from .pst_siting import Site


@dataclass(frozen=True)
class BIMSOCFiniteMasterLoopStressRow:
    load_scale: float
    status: str
    candidate_count: int
    evaluated_count: int
    pruned_count: int
    best_site: Site | None
    best_size_name: str | None
    best_tap: int | None
    optimality_gap: float
    initial_master_gap: float


@dataclass(frozen=True)
class BIMSOCFiniteMasterLoopStressResult:
    status: str
    scenario_count: int
    pass_count: int
    total_evaluated_count: int
    total_pruned_count: int
    max_optimality_gap: float
    min_initial_master_gap: float
    rows: tuple[BIMSOCFiniteMasterLoopStressRow, ...]


def _row(
    data_dir: str | Path,
    *,
    site_limit: int,
    load_scale: float,
) -> BIMSOCFiniteMasterLoopStressRow:
    result = run_case54_bim_socp_finite_master_loop(
        data_dir,
        site_limit=site_limit,
        load_scale=load_scale,
    )
    return BIMSOCFiniteMasterLoopStressRow(
        load_scale=load_scale,
        status=result.status,
        candidate_count=result.candidate_count,
        evaluated_count=result.evaluated_count,
        pruned_count=result.pruned_count,
        best_site=result.best_site,
        best_size_name=result.best_size_name,
        best_tap=result.best_tap,
        optimality_gap=result.optimality_gap,
        initial_master_gap=result.initial_master_gap,
    )


def run_case54_bim_socp_finite_master_loop_stress(
    data_dir: str | Path,
    *,
    site_limit: int = 2,
    load_scales: tuple[float, ...] = (0.04, 0.05, 0.06),
    tolerance: float = 1e-7,
) -> BIMSOCFiniteMasterLoopStressResult:
    rows = tuple(
        _row(data_dir, site_limit=site_limit, load_scale=load_scale)
        for load_scale in load_scales
    )
    pass_count = sum(1 for row in rows if row.status == "PASS")
    max_gap = max((row.optimality_gap for row in rows), default=float("inf"))
    min_initial_gap = min(
        (row.initial_master_gap for row in rows),
        default=float("inf"),
    )
    total_evaluated = sum(row.evaluated_count for row in rows)
    total_pruned = sum(row.pruned_count for row in rows)
    status = (
        "PASS"
        if rows and pass_count == len(rows) and max_gap <= tolerance
        else "FAIL"
    )
    return BIMSOCFiniteMasterLoopStressResult(
        status=status,
        scenario_count=len(rows),
        pass_count=pass_count,
        total_evaluated_count=total_evaluated,
        total_pruned_count=total_pruned,
        max_optimality_gap=max_gap,
        min_initial_master_gap=min_initial_gap,
        rows=rows,
    )


def render_bim_socp_finite_master_loop_stress_report(
    result: BIMSOCFiniteMasterLoopStressResult,
) -> str:
    lines = [
        "# BIM SOCP Finite Master Loop Stress",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `case54_bim_socp_lower_bound_master_loop_stress`",
        "- limitation: `weak lower-bound pruning evidence; not a full MISOCP branch-and-cut proof`",
        "",
        "## Summary",
        "",
        f"- scenario_count: `{result.scenario_count}`",
        f"- pass_count: `{result.pass_count}`",
        f"- total_evaluated_count: `{result.total_evaluated_count}`",
        f"- total_pruned_count: `{result.total_pruned_count}`",
        f"- max_optimality_gap: `{result.max_optimality_gap:.6e}`",
        f"- min_initial_master_gap: `{result.min_initial_master_gap:.6e}`",
        "",
        "## Stress Table",
        "",
        "| load_scale | status | candidates | evaluated | pruned | best_site | size | tap | gap | initial_gap |",
        "| ---: | --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: |",
    ]
    for row in result.rows:
        lines.append(
            f"| {row.load_scale:.3f} | {row.status} | {row.candidate_count} | "
            f"{row.evaluated_count} | {row.pruned_count} | {row.best_site} | "
            f"{row.best_size_name} | {row.best_tap} | "
            f"{row.optimality_gap:.3e} | {row.initial_master_gap:.3e} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "This sweep reruns the BIM/SOCP lower-bound finite master loop across",
            "load scales. PASS means each scenario closes to the exhaustive",
            "near-AC surrogate optimum on the scoped finite domain. The current",
            "lower bounds are valid but weak, so this is weak lower-bound",
            "pruning evidence rather than a full MISOCP branch-and-cut proof.",
        ]
    )
    return "\n".join(lines) + "\n"
