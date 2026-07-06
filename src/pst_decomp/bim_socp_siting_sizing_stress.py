from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .bim_socp_siting_sizing import run_case54_bim_socp_siting_sizing
from .pst_siting import Site


@dataclass(frozen=True)
class BIMSOCPSitingSizingStressRow:
    load_scale: float
    status: str
    candidate_count: int
    solved_candidate_count: int
    best_site: Site | None
    best_size_name: str | None
    best_tap: int | None
    near_ac_best_site: Site | None
    near_ac_best_size_name: str | None
    near_ac_best_tap: int | None
    max_power_balance_residual: float
    max_soc_violation: float


@dataclass(frozen=True)
class BIMSOCPSitingSizingStressResult:
    status: str
    scenario_count: int
    pass_count: int
    max_power_balance_residual: float
    max_soc_violation: float
    rows: tuple[BIMSOCPSitingSizingStressRow, ...]


def _stress_row(
    data_dir: str | Path,
    load_scale: float,
    *,
    site_limit: int,
) -> BIMSOCPSitingSizingStressRow:
    result = run_case54_bim_socp_siting_sizing(
        data_dir,
        site_limit=site_limit,
        load_scale=load_scale,
    )
    return BIMSOCPSitingSizingStressRow(
        load_scale=load_scale,
        status=result.status,
        candidate_count=result.candidate_count,
        solved_candidate_count=result.solved_candidate_count,
        best_site=result.best_site,
        best_size_name=result.best_size_name,
        best_tap=result.best_tap,
        near_ac_best_site=result.near_ac_best_site,
        near_ac_best_size_name=result.near_ac_best_size_name,
        near_ac_best_tap=result.near_ac_best_tap,
        max_power_balance_residual=result.max_power_balance_residual,
        max_soc_violation=result.max_soc_violation,
    )


def run_case54_bim_socp_siting_sizing_stress(
    data_dir: str | Path,
    *,
    site_limit: int = 2,
    load_scales: tuple[float, ...] = (0.04, 0.05, 0.06),
) -> BIMSOCPSitingSizingStressResult:
    rows = tuple(
        _stress_row(data_dir, load_scale, site_limit=site_limit)
        for load_scale in load_scales
    )
    pass_count = sum(1 for row in rows if row.status == "PASS")
    max_balance = max(
        (row.max_power_balance_residual for row in rows),
        default=float("inf"),
    )
    max_soc = max((row.max_soc_violation for row in rows), default=float("inf"))
    status = (
        "PASS"
        if rows
        and pass_count == len(rows)
        and max_balance <= 1e-8
        and max_soc <= 1e-8
        else "FAIL"
    )
    return BIMSOCPSitingSizingStressResult(
        status=status,
        scenario_count=len(rows),
        pass_count=pass_count,
        max_power_balance_residual=max_balance,
        max_soc_violation=max_soc,
        rows=rows,
    )


def render_bim_socp_siting_sizing_stress_report(
    result: BIMSOCPSitingSizingStressResult,
) -> str:
    lines = [
        "# BIM SOCP Siting Sizing Load Stress",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `case54_bim_socp_siting_sizing_load_stress`",
        "- limitation: `not a broad external-case MISOCP benchmark`",
        "",
        "## Summary",
        "",
        f"- scenario_count: `{result.scenario_count}`",
        f"- pass_count: `{result.pass_count}`",
        f"- max_power_balance_residual: `{result.max_power_balance_residual:.6e}`",
        f"- max_soc_violation: `{result.max_soc_violation:.6e}`",
        "",
        "## Stress Table",
        "",
        "| load_scale | status | best_site | size | tap | near_ac_site | near_ac_size | near_ac_tap | candidates | solved | balance | soc |",
        "| ---: | --- | --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in result.rows:
        lines.append(
            f"| {row.load_scale:.3f} | {row.status} | {row.best_site} | "
            f"{row.best_size_name} | {row.best_tap} | "
            f"{row.near_ac_best_site} | {row.near_ac_best_size_name} | "
            f"{row.near_ac_best_tap} | {row.candidate_count} | "
            f"{row.solved_candidate_count} | "
            f"{row.max_power_balance_residual:.3e} | "
            f"{row.max_soc_violation:.3e} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "This audit reruns the 54-node finite PST site, size, and tap",
            "master across multiple load scales. Each fixed candidate calls",
            "the solver-backed BIM/SOCP subproblem, and PASS means every",
            "scenario selects the same candidate as the near-AC finite",
            "optimizer on that domain. It is not a broad external-case",
            "MISOCP benchmark.",
        ]
    )
    return "\n".join(lines) + "\n"
