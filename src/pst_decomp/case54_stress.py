from __future__ import annotations

from dataclasses import dataclass

from .case54 import Case54Data
from .case54_ac import Case54ACConfig, optimize_case54_tap


@dataclass(frozen=True)
class Case54LoadStressRow:
    load_scale: float
    status: str
    best_tap: int | None
    objective: float
    converged_count: int
    candidate_count: int
    max_residual: float
    v_min: float
    v_max: float


@dataclass(frozen=True)
class Case54LoadStressReport:
    status: str
    scale_count: int
    optimal_count: int
    rows: tuple[Case54LoadStressRow, ...]


def _stress_row(case: Case54Data, load_scale: float) -> Case54LoadStressRow:
    result = optimize_case54_tap(
        case,
        Case54ACConfig.smoke(load_scale=load_scale),
    )
    converged = tuple(row for row in result.candidates if row.status == "converged")
    max_residual = max((row.max_residual for row in result.candidates), default=0.0)
    v_min = min((row.v_min for row in converged), default=float("nan"))
    v_max = max((row.v_max for row in converged), default=float("nan"))
    return Case54LoadStressRow(
        load_scale,
        result.status,
        result.best_tap,
        result.objective,
        len(converged),
        len(result.candidates),
        max_residual,
        v_min,
        v_max,
    )


def run_case54_load_stress_sweep(
    case: Case54Data,
    *,
    load_scales: tuple[float, ...] = (0.03, 0.05, 0.07),
) -> Case54LoadStressReport:
    rows = tuple(_stress_row(case, scale) for scale in load_scales)
    optimal_count = sum(1 for row in rows if row.status == "optimal")
    status = "PASS" if rows and optimal_count == len(rows) else "FAIL"
    return Case54LoadStressReport(status, len(rows), optimal_count, rows)


def render_case54_load_stress_report(report: Case54LoadStressReport) -> str:
    lines = [
        "# Case54 Load Stress",
        "",
        f"Status: {report.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `near_ac_load_stress`",
        "- limitation: `not an external-case benchmark`",
        "",
        "## Summary",
        "",
        f"- scale_count: `{report.scale_count}`",
        f"- optimal_count: `{report.optimal_count}`",
        "",
        "## Stress Table",
        "",
        "| load_scale | status | best_tap | objective | converged | candidates | max_residual | v_min | v_max |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in report.rows:
        tap = "" if row.best_tap is None else str(row.best_tap)
        lines.append(
            f"| {row.load_scale:.3f} | {row.status} | {tap} | "
            f"{row.objective:.10f} | {row.converged_count} | "
            f"{row.candidate_count} | {row.max_residual:.3e} | "
            f"{row.v_min:.6f} | {row.v_max:.6f} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "The 54-node near-AC tap optimizer is rerun under multiple load",
            "scales using the same finite tap domain. PASS means every stress",
            "scale has at least one converged candidate and an optimal tap. This",
            "is not an external-case benchmark or a proof of global AC optimality.",
        ]
    )
    return "\n".join(lines) + "\n"

