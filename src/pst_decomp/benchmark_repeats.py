from __future__ import annotations

from dataclasses import dataclass
from statistics import mean

from .benchmarks import BenchmarkResult, run_case54_benchmark_suite
from .case54 import Case54Data
from .pst_siting import PSTSizeOption


@dataclass(frozen=True)
class BenchmarkTimingSummary:
    scenario: str
    run_count: int
    candidate_count: int
    mean_seconds: float
    min_seconds: float
    max_seconds: float
    objective_spread: float
    status: str


@dataclass(frozen=True)
class RepeatedBenchmarkReport:
    status: str
    repeat_count: int
    scenario_count: int
    unstable_objective_count: int
    summaries: tuple[BenchmarkTimingSummary, ...]


def _summarize(
    scenario: str,
    rows: tuple[BenchmarkResult, ...],
    repeat_count: int,
    tolerance: float,
) -> BenchmarkTimingSummary:
    seconds = tuple(row.elapsed_seconds for row in rows)
    objectives = tuple(row.best_objective for row in rows)
    candidate_counts = {row.candidate_count for row in rows}
    objective_spread = max(objectives) - min(objectives)
    stable = (
        len(rows) == repeat_count
        and len(candidate_counts) == 1
        and objective_spread <= tolerance
    )
    return BenchmarkTimingSummary(
        scenario,
        len(rows),
        rows[0].candidate_count if rows else 0,
        mean(seconds) if seconds else 0.0,
        min(seconds) if seconds else 0.0,
        max(seconds) if seconds else 0.0,
        objective_spread,
        "PASS" if stable else "FAIL",
    )


def run_repeated_case54_benchmarks(
    case: Case54Data,
    *,
    repeat_count: int = 3,
    site_limits: tuple[int, ...] = (1, 3),
    sizes: tuple[PSTSizeOption, ...] | None = None,
    tolerance: float = 1e-9,
) -> RepeatedBenchmarkReport:
    grouped: dict[str, tuple[BenchmarkResult, ...]] = {}
    for _ in range(repeat_count):
        for row in run_case54_benchmark_suite(case, site_limits=site_limits, sizes=sizes):
            grouped[row.scenario] = grouped.get(row.scenario, ()) + (row,)

    summaries = tuple(
        _summarize(name, grouped[name], repeat_count, tolerance)
        for name in sorted(grouped)
    )
    unstable = sum(1 for row in summaries if row.status != "PASS")
    status = "PASS" if repeat_count >= 2 and unstable == 0 else "FAIL"
    return RepeatedBenchmarkReport(
        status,
        repeat_count,
        len(summaries),
        unstable,
        summaries,
    )


def render_repeated_benchmark_report(report: RepeatedBenchmarkReport) -> str:
    lines = [
        "# Case54 Repeat Timing",
        "",
        f"Status: {report.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `repeat_timing`",
        "- limitation: `not a rigorous performance proof`",
        "",
        "## Summary",
        "",
        f"- repeat_count: `{report.repeat_count}`",
        f"- scenario_count: `{report.scenario_count}`",
        f"- unstable_objective_count: `{report.unstable_objective_count}`",
        "",
        "## Timing Table",
        "",
        "| scenario | runs | candidates | mean_seconds | min_seconds | max_seconds | objective_spread | status |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in report.summaries:
        lines.append(
            f"| {row.scenario} | {row.run_count} | {row.candidate_count} | "
            f"{row.mean_seconds:.6f} | {row.min_seconds:.6f} | "
            f"{row.max_seconds:.6f} | {row.objective_spread:.3e} | {row.status} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "The existing case54 benchmark suite is repeated to check timing",
            "variation and objective stability. PASS means repeated rows keep",
            "the same candidate counts and objectives within tolerance. This is",
            "not a rigorous performance proof or an external benchmark suite.",
        ]
    )
    return "\n".join(lines) + "\n"

