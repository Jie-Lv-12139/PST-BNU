from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .bim_socp_finite_master_loop import run_case54_bim_socp_finite_master_loop
from .pst_siting import Site


@dataclass(frozen=True)
class BIMSOCFiniteMasterLoopDomainScalingRow:
    site_limit: int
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
class BIMSOCFiniteMasterLoopDomainScalingResult:
    status: str
    site_limit_count: int
    pass_count: int
    total_candidate_count: int
    total_evaluated_count: int
    total_pruned_count: int
    max_optimality_gap: float
    min_initial_master_gap: float
    rows: tuple[BIMSOCFiniteMasterLoopDomainScalingRow, ...]


def _row(
    data_dir: str | Path,
    site_limit: int,
) -> BIMSOCFiniteMasterLoopDomainScalingRow:
    loop = run_case54_bim_socp_finite_master_loop(
        data_dir,
        site_limit=site_limit,
    )
    return BIMSOCFiniteMasterLoopDomainScalingRow(
        site_limit=site_limit,
        status=loop.status,
        candidate_count=loop.candidate_count,
        evaluated_count=loop.evaluated_count,
        pruned_count=loop.pruned_count,
        best_site=loop.best_site,
        best_size_name=loop.best_size_name,
        best_tap=loop.best_tap,
        optimality_gap=loop.optimality_gap,
        initial_master_gap=loop.initial_master_gap,
    )


def run_case54_bim_socp_finite_master_loop_domain_scaling(
    data_dir: str | Path,
    *,
    site_limits: tuple[int, ...] = (2, 3, 6),
    tolerance: float = 1e-7,
) -> BIMSOCFiniteMasterLoopDomainScalingResult:
    rows = tuple(_row(data_dir, site_limit) for site_limit in site_limits)
    pass_count = sum(1 for row in rows if row.status == "PASS")
    max_gap = max((row.optimality_gap for row in rows), default=float("inf"))
    min_initial_gap = min(
        (row.initial_master_gap for row in rows),
        default=float("inf"),
    )
    status = (
        "PASS"
        if rows and pass_count == len(rows) and max_gap <= tolerance
        else "FAIL"
    )
    return BIMSOCFiniteMasterLoopDomainScalingResult(
        status=status,
        site_limit_count=len(rows),
        pass_count=pass_count,
        total_candidate_count=sum(row.candidate_count for row in rows),
        total_evaluated_count=sum(row.evaluated_count for row in rows),
        total_pruned_count=sum(row.pruned_count for row in rows),
        max_optimality_gap=max_gap,
        min_initial_master_gap=min_initial_gap,
        rows=rows,
    )


def render_bim_socp_finite_master_loop_domain_scaling_report(
    result: BIMSOCFiniteMasterLoopDomainScalingResult,
) -> str:
    lines = [
        "# BIM SOCP Finite Master Loop Domain Scaling",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `case54_bim_socp_lower_bound_master_loop_domain_scaling`",
        "- limitation: `expanded finite-domain closure evidence with weak lower-bound pruning`",
        "",
        "## Summary",
        "",
        f"- site_limit_count: `{result.site_limit_count}`",
        f"- pass_count: `{result.pass_count}`",
        f"- total_candidate_count: `{result.total_candidate_count}`",
        f"- total_evaluated_count: `{result.total_evaluated_count}`",
        f"- total_pruned_count: `{result.total_pruned_count}`",
        f"- max_optimality_gap: `{result.max_optimality_gap:.6e}`",
        f"- min_initial_master_gap: `{result.min_initial_master_gap:.6e}`",
        "",
        "## Scaling Table",
        "",
        "| site_limit | status | candidates | evaluated | pruned | best_site | size | tap | gap | initial_gap |",
        "| ---: | --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: |",
    ]
    for row in result.rows:
        lines.append(
            f"| {row.site_limit} | {row.status} | {row.candidate_count} | "
            f"{row.evaluated_count} | {row.pruned_count} | {row.best_site} | "
            f"{row.best_size_name} | {row.best_tap} | "
            f"{row.optimality_gap:.3e} | {row.initial_master_gap:.3e} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "This audit expands the BIM/SOCP lower-bound finite master loop",
            "across the same site-limit scale used by the 54-node benchmark.",
            "PASS means every expanded finite domain closes to the exhaustive",
            "near-AC surrogate optimum. The current lower bounds remain weak,",
            "so the evidence supports expanded finite-domain closure but not",
            "effective branch-and-cut pruning.",
        ]
    )
    return "\n".join(lines) + "\n"
