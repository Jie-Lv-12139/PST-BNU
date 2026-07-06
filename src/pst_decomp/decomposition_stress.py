from __future__ import annotations

from dataclasses import dataclass

from .case54 import Case54Data
from .decomposition_benchmark import run_finite_decomposition_benchmark
from .pst_siting import (
    PSTSizeOption,
    Site,
    default_case54_candidate_sites,
    default_case54_size_options,
)


@dataclass(frozen=True)
class DecompositionStressRow:
    load_scale: float
    status: str
    candidate_count: int
    iterations: int
    best_site: Site | None
    best_size_name: str | None
    best_tap: int | None
    best_objective: float
    exhaustive_objective: float
    optimality_gap: float


@dataclass(frozen=True)
class DecompositionStressReport:
    status: str
    scale_count: int
    optimal_count: int
    max_gap: float
    rows: tuple[DecompositionStressRow, ...]


def _stress_row(
    case: Case54Data,
    sites: tuple[Site, ...],
    sizes: tuple[PSTSizeOption, ...],
    load_scale: float,
) -> DecompositionStressRow:
    result = run_finite_decomposition_benchmark(
        case,
        sites,
        sizes,
        load_scale=load_scale,
    )
    return DecompositionStressRow(
        load_scale=load_scale,
        status=result.status,
        candidate_count=result.candidate_count,
        iterations=result.iterations,
        best_site=result.best_site,
        best_size_name=result.best_size_name,
        best_tap=result.best_tap,
        best_objective=result.best_objective,
        exhaustive_objective=result.exhaustive_objective,
        optimality_gap=result.optimality_gap,
    )


def run_decomposition_load_stress_sweep(
    case: Case54Data,
    *,
    sites: tuple[Site, ...] | None = None,
    sizes: tuple[PSTSizeOption, ...] | None = None,
    load_scales: tuple[float, ...] = (0.03, 0.05, 0.07),
) -> DecompositionStressReport:
    site_domain = sites if sites is not None else default_case54_candidate_sites(case, 3)
    size_domain = sizes if sizes is not None else default_case54_size_options()
    rows = tuple(
        _stress_row(case, site_domain, size_domain, load_scale)
        for load_scale in load_scales
    )
    optimal_count = sum(1 for row in rows if row.status == "optimal")
    max_gap = max((row.optimality_gap for row in rows), default=float("inf"))
    status = "PASS" if rows and optimal_count == len(rows) and max_gap <= 1e-9 else "FAIL"
    return DecompositionStressReport(
        status=status,
        scale_count=len(rows),
        optimal_count=optimal_count,
        max_gap=max_gap,
        rows=rows,
    )


def render_decomposition_stress_report(report: DecompositionStressReport) -> str:
    lines = [
        "# Decomposition Load Stress",
        "",
        f"Status: {report.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `decomposition_load_stress`",
        "- limitation: `not a solver-backed conic lower-bound proof`",
        "",
        "## Summary",
        "",
        f"- scale_count: `{report.scale_count}`",
        f"- optimal_count: `{report.optimal_count}`",
        f"- max_gap: `{report.max_gap:.3e}`",
        "",
        "## Stress Table",
        "",
        "| load_scale | status | candidates | iterations | best_site | size | tap | best | exhaustive | gap |",
        "| ---: | --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for row in report.rows:
        lines.append(
            f"| {row.load_scale:.3f} | {row.status} | "
            f"{row.candidate_count} | {row.iterations} | {row.best_site} | "
            f"{row.best_size_name} | {row.best_tap} | "
            f"{row.best_objective:.10f} | {row.exhaustive_objective:.10f} | "
            f"{row.optimality_gap:.3e} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "This sweep reruns the finite master/subproblem trace across load",
            "scales and compares each run with exhaustive enumeration on the",
            "same site, size, and tap domain. PASS means every traced incumbent",
            "matches the exhaustive oracle. This is not a solver-backed conic",
            "lower-bound proof or a broad external-case benchmark.",
        ]
    )
    return "\n".join(lines) + "\n"
