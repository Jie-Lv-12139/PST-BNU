from __future__ import annotations

from dataclasses import dataclass

from .case54 import Case54Data
from .pst_siting import (
    PSTSizeOption,
    Site,
    default_case54_candidate_sites,
    default_case54_size_options,
    optimize_siting_sizing,
)


@dataclass(frozen=True)
class SitingSizingStressRow:
    load_scale: float
    status: str
    best_site: Site | None
    best_size_name: str | None
    best_tap: int | None
    objective: float
    candidate_count: int
    converged_count: int
    capacity_violation_count: int
    min_capacity_margin_mva: float
    max_residual: float


@dataclass(frozen=True)
class SitingSizingStressReport:
    status: str
    scale_count: int
    optimal_count: int
    stable_choice_count: int
    rows: tuple[SitingSizingStressRow, ...]


def _stress_row(
    case: Case54Data,
    sites: tuple[Site, ...],
    sizes: tuple[PSTSizeOption, ...],
    load_scale: float,
) -> SitingSizingStressRow:
    result = optimize_siting_sizing(
        case,
        sites,
        sizes,
        load_scale=load_scale,
    )
    converged = tuple(item for item in result.candidates if item.status == "converged")
    capacity = tuple(
        item for item in result.candidates if item.status == "capacity_violation"
    )
    margins = tuple(item.capacity_margin_mva for item in result.candidates)
    residuals = tuple(item.max_residual for item in result.candidates)
    return SitingSizingStressRow(
        load_scale=load_scale,
        status=result.status,
        best_site=result.best_site,
        best_size_name=result.best_size_name,
        best_tap=result.best_tap,
        objective=result.objective,
        candidate_count=len(result.candidates),
        converged_count=len(converged),
        capacity_violation_count=len(capacity),
        min_capacity_margin_mva=min(margins, default=float("nan")),
        max_residual=max(residuals, default=0.0),
    )


def run_siting_sizing_stress_sweep(
    case: Case54Data,
    *,
    sites: tuple[Site, ...] | None = None,
    sizes: tuple[PSTSizeOption, ...] | None = None,
    load_scales: tuple[float, ...] = (0.03, 0.05, 0.07),
) -> SitingSizingStressReport:
    site_domain = sites if sites is not None else default_case54_candidate_sites(case, 3)
    size_domain = sizes if sizes is not None else default_case54_size_options()
    rows = tuple(
        _stress_row(case, site_domain, size_domain, load_scale)
        for load_scale in load_scales
    )
    optimal_count = sum(1 for row in rows if row.status == "optimal")
    choices = {
        (row.best_site, row.best_size_name, row.best_tap)
        for row in rows
        if row.status == "optimal"
    }
    status = "PASS" if rows and optimal_count == len(rows) else "FAIL"
    return SitingSizingStressReport(
        status=status,
        scale_count=len(rows),
        optimal_count=optimal_count,
        stable_choice_count=len(choices),
        rows=rows,
    )


def render_siting_sizing_stress_report(
    report: SitingSizingStressReport,
) -> str:
    lines = [
        "# PST Siting Sizing Load Stress",
        "",
        f"Status: {report.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `siting_sizing_load_stress`",
        "- limitation: `not a proof of global AC optimality`",
        "",
        "## Summary",
        "",
        f"- scale_count: `{report.scale_count}`",
        f"- optimal_count: `{report.optimal_count}`",
        f"- stable_choice_count: `{report.stable_choice_count}`",
        "",
        "## Stress Table",
        "",
        "| load_scale | status | best_site | size | tap | objective | candidates | converged | capacity | min_margin | max_residual |",
        "| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in report.rows:
        lines.append(
            f"| {row.load_scale:.3f} | {row.status} | {row.best_site} | "
            f"{row.best_size_name} | {row.best_tap} | {row.objective:.10f} | "
            f"{row.candidate_count} | {row.converged_count} | "
            f"{row.capacity_violation_count} | "
            f"{row.min_capacity_margin_mva:.8f} | {row.max_residual:.3e} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "This sweep reruns the finite PST site, size, and tap master",
            "under multiple load scales while each fixed candidate calls the",
            "near-AC power-flow subproblem. PASS means every scale has an",
            "optimal capacity-feasible candidate. This is not a proof of global",
            "AC optimality or a substitute for broader external-case evidence.",
        ]
    )
    return "\n".join(lines) + "\n"
