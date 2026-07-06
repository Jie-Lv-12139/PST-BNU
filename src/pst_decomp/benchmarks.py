from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter

from .case54 import Case54Data
from .case54_ac import Case54ACConfig, solve_case54_fixed_tap
from .pst_siting import (
    PSTSizeOption,
    Site,
    default_case54_candidate_sites,
    default_case54_size_options,
    optimize_siting_sizing,
)


@dataclass(frozen=True)
class BenchmarkResult:
    scenario: str
    site_count: int
    size_count: int
    candidate_count: int
    converged_count: int
    capacity_violation_count: int
    status: str
    best_objective: float
    best_site: Site | None
    best_size_name: str | None
    best_tap: int | None
    elapsed_seconds: float
    note: str


def _run_timed(callable_obj):
    start = perf_counter()
    value = callable_obj()
    return value, perf_counter() - start


def _baseline_row(case: Case54Data) -> BenchmarkResult:
    flow, elapsed = _run_timed(
        lambda: solve_case54_fixed_tap(
            case,
            Case54ACConfig.smoke(tap_values=(0,)),
            tap=0,
        )
    )
    return BenchmarkResult(
        scenario="no_pst_baseline",
        site_count=0,
        size_count=0,
        candidate_count=1,
        converged_count=1 if flow.status == "converged" else 0,
        capacity_violation_count=0,
        status=flow.status,
        best_objective=flow.objective,
        best_site=None,
        best_size_name=None,
        best_tap=0,
        elapsed_seconds=elapsed,
        note="single AC solve with zero phase shift",
    )


def _siting_row(
    case: Case54Data,
    scenario: str,
    sites: tuple[Site, ...],
    sizes: tuple[PSTSizeOption, ...],
    note: str,
) -> BenchmarkResult:
    result, elapsed = _run_timed(lambda: optimize_siting_sizing(case, sites, sizes))
    converged = sum(1 for item in result.candidates if item.status == "converged")
    capacity = sum(
        1 for item in result.candidates if item.status == "capacity_violation"
    )
    return BenchmarkResult(
        scenario=scenario,
        site_count=len(sites),
        size_count=len(sizes),
        candidate_count=len(result.candidates),
        converged_count=converged,
        capacity_violation_count=capacity,
        status=result.status,
        best_objective=result.objective,
        best_site=result.best_site,
        best_size_name=result.best_size_name,
        best_tap=result.best_tap,
        elapsed_seconds=elapsed,
        note=note,
    )


def run_case54_benchmark_suite(
    case: Case54Data,
    site_limits: tuple[int, ...] = (1, 3, 6),
    sizes: tuple[PSTSizeOption, ...] | None = None,
) -> tuple[BenchmarkResult, ...]:
    size_domain = sizes if sizes is not None else default_case54_size_options()
    max_limit = max(site_limits) if site_limits else 1
    ablation_limit = min(3, max_limit)
    ablation_sites = default_case54_candidate_sites(case, limit=ablation_limit)
    fixed_site = (default_case54_candidate_sites(case, limit=1)[0],)
    first_size = (size_domain[0],)
    rows = [
        _baseline_row(case),
        _siting_row(
            case,
            "fixed_site_tap",
            fixed_site,
            first_size,
            "fixed site and first size option",
        ),
        _siting_row(
            case,
            "site_ablation",
            ablation_sites,
            first_size,
            "site choice enabled; size fixed",
        ),
        _siting_row(
            case,
            "siting_sizing",
            ablation_sites,
            size_domain,
            "site, size, and tap all enabled",
        ),
    ]
    for limit in site_limits:
        sites = default_case54_candidate_sites(case, limit=limit)
        rows.append(
            _siting_row(
                case,
                f"scale_sites_{limit}",
                sites,
                size_domain,
                f"candidate site limit {limit}",
            )
        )
    return tuple(rows)


def render_benchmark_report(rows: tuple[BenchmarkResult, ...]) -> str:
    scale_counts = [
        row.candidate_count
        for row in rows
        if row.scenario.startswith("scale_sites_")
    ]
    scale_ok = all(
        left <= right for left, right in zip(scale_counts, scale_counts[1:])
    )
    finite = all(row.best_objective != float("inf") for row in rows)
    has_baseline = any(row.scenario == "no_pst_baseline" for row in rows)
    status = "PASS" if scale_ok and finite and has_baseline else "FAIL"
    lines = [
        "# Case54 PST Benchmark",
        "",
        f"Status: {status}",
        "",
        "## Benchmark Table",
        "",
        "| scenario | sites | sizes | candidates | converged | capacity | objective | seconds |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        lines.append(
            f"| {row.scenario} | {row.site_count} | {row.size_count} | "
            f"{row.candidate_count} | {row.converged_count} | "
            f"{row.capacity_violation_count} | {row.best_objective:.10f} | "
            f"{row.elapsed_seconds:.6f} |"
        )
    lines.extend([
        "",
        "## Interpretation",
        "",
        "This benchmark records no-PST, fixed-site, site-ablation,",
        "site-and-size, and site-domain scaling rows. Wall-clock times are",
        "single-run diagnostics, not a statistically rigorous performance claim.",
    ])
    return "\n".join(lines) + "\n"
