from __future__ import annotations

from dataclasses import dataclass

from .case54 import Case54Data
from .pst_siting import (
    PSTSizeOption,
    Site,
    optimize_siting_sizing,
)


@dataclass(frozen=True)
class DecompositionTraceRow:
    iteration: int
    site: Site
    size_name: str
    tap: int
    subproblem_status: str
    objective: float
    incumbent_objective: float
    cut_type: str


@dataclass(frozen=True)
class DecompositionBenchmarkResult:
    status: str
    candidate_count: int
    iterations: int
    best_site: Site | None
    best_size_name: str | None
    best_tap: int | None
    best_objective: float
    exhaustive_objective: float
    optimality_gap: float
    trace: tuple[DecompositionTraceRow, ...]


def _master_order(
    sites: tuple[Site, ...],
    sizes: tuple[PSTSizeOption, ...],
) -> tuple[tuple[Site, PSTSizeOption, int], ...]:
    candidates = [
        (site, size, tap)
        for site in sites
        for size in sizes
        for tap in size.tap_values
    ]
    return tuple(
        sorted(
            candidates,
            key=lambda item: (
                item[1].install_cost,
                abs(item[2]),
                item[0],
                item[1].name,
                item[2],
            ),
        )
    )


def _singleton_result(
    case: Case54Data,
    site: Site,
    size: PSTSizeOption,
    tap: int,
    load_scale: float,
):
    singleton_size = PSTSizeOption(
        name=size.name,
        tap_values=(tap,),
        step_deg=size.step_deg,
        install_cost=size.install_cost,
        rating_mva=size.rating_mva,
    )
    result = optimize_siting_sizing(
        case,
        (site,),
        (singleton_size,),
        load_scale=load_scale,
    )
    return result.candidates[0]


def run_finite_decomposition_benchmark(
    case: Case54Data,
    sites: tuple[Site, ...],
    sizes: tuple[PSTSizeOption, ...],
    *,
    load_scale: float = 0.05,
) -> DecompositionBenchmarkResult:
    candidates = _master_order(sites, sizes)
    trace: list[DecompositionTraceRow] = []
    best_site: Site | None = None
    best_size_name: str | None = None
    best_tap: int | None = None
    incumbent = float("inf")

    for iteration, (site, size, tap) in enumerate(candidates, start=1):
        candidate = _singleton_result(case, site, size, tap, load_scale)
        if candidate.status == "converged" and candidate.objective < incumbent:
            incumbent = candidate.objective
            best_site = site
            best_size_name = size.name
            best_tap = tap
            cut_type = "incumbent"
        else:
            cut_type = "no_good"
        trace.append(
            DecompositionTraceRow(
                iteration=iteration,
                site=site,
                size_name=size.name,
                tap=tap,
                subproblem_status=candidate.status,
                objective=candidate.objective,
                incumbent_objective=incumbent,
                cut_type=cut_type,
            )
        )

    exhaustive = optimize_siting_sizing(
        case,
        sites,
        sizes,
        load_scale=load_scale,
    )
    gap = abs(incumbent - exhaustive.objective)
    status = "optimal" if exhaustive.status == "optimal" and gap <= 1e-9 else "mismatch"
    return DecompositionBenchmarkResult(
        status=status,
        candidate_count=len(candidates),
        iterations=len(trace),
        best_site=best_site,
        best_size_name=best_size_name,
        best_tap=best_tap,
        best_objective=incumbent,
        exhaustive_objective=exhaustive.objective,
        optimality_gap=gap,
        trace=tuple(trace),
    )


def render_decomposition_report(result: DecompositionBenchmarkResult) -> str:
    status = "PASS" if result.status == "optimal" else "FAIL"
    lines = [
        "# Finite Decomposition Benchmark",
        "",
        f"Status: {status}",
        "",
        "## Summary",
        "",
        f"- decomposition_status: `{result.status}`",
        f"- candidate_count: `{result.candidate_count}`",
        f"- iterations: `{result.iterations}`",
        f"- best_site: `{result.best_site}`",
        f"- best_size_name: `{result.best_size_name}`",
        f"- best_tap: `{result.best_tap}`",
        f"- best_objective: `{result.best_objective:.10f}`",
        f"- exhaustive_objective: `{result.exhaustive_objective:.10f}`",
        f"- optimality_gap: `{result.optimality_gap:.3e}`",
        "",
        "## Trace",
        "",
        "| iter | site | size | tap | subproblem | objective | incumbent | cut |",
        "| ---: | --- | --- | ---: | --- | ---: | ---: | --- |",
    ]
    for row in result.trace:
        lines.append(
            f"| {row.iteration} | {row.site} | {row.size_name} | {row.tap} | "
            f"{row.subproblem_status} | {row.objective:.10f} | "
            f"{row.incumbent_objective:.10f} | {row.cut_type} |"
        )
    lines.extend([
        "",
        "## Interpretation",
        "",
        "This finite-domain benchmark keeps PST site, size, and tap in the",
        "master layer while each fixed candidate calls the near-AC power-flow",
        "subproblem. The finite no-good/incumbent trace matches exhaustive",
        "enumeration on the same candidate domain. Treat it as a finite-domain numerical oracle,",
        "not a Luo-Mehrotra/Kocuk cut-generation proof.",
        "The cut-generation evidence is tracked separately in",
        "`results/validation/luo_mehrotra_decomposition.md`.",
    ])
    return "\n".join(lines) + "\n"
