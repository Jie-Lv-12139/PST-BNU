from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .bim_socp_siting_sizing_lower_bound import (
    run_case54_bim_socp_siting_sizing_lower_bound,
)


@dataclass(frozen=True)
class BIMSOCPSitingSizingLowerBoundStressRow:
    load_scale: float
    status: str
    candidate_count: int
    pass_count: int
    min_candidate_gap: float
    best_ac_master_objective: float
    best_socp_master_objective: float
    max_power_balance_residual: float
    max_soc_violation: float


@dataclass(frozen=True)
class BIMSOCPSitingSizingLowerBoundStressResult:
    status: str
    scenario_count: int
    pass_count: int
    min_candidate_gap: float
    max_power_balance_residual: float
    max_soc_violation: float
    rows: tuple[BIMSOCPSitingSizingLowerBoundStressRow, ...]


def _row(
    data_dir: str | Path,
    *,
    site_limit: int,
    load_scale: float,
) -> BIMSOCPSitingSizingLowerBoundStressRow:
    result = run_case54_bim_socp_siting_sizing_lower_bound(
        data_dir,
        site_limit=site_limit,
        load_scale=load_scale,
    )
    return BIMSOCPSitingSizingLowerBoundStressRow(
        load_scale=load_scale,
        status=result.status,
        candidate_count=result.candidate_count,
        pass_count=result.pass_count,
        min_candidate_gap=result.min_candidate_gap,
        best_ac_master_objective=result.best_ac_master_objective,
        best_socp_master_objective=result.best_socp_master_objective,
        max_power_balance_residual=result.max_power_balance_residual,
        max_soc_violation=result.max_soc_violation,
    )


def run_case54_bim_socp_siting_sizing_lower_bound_stress(
    data_dir: str | Path,
    *,
    site_limit: int = 2,
    load_scales: tuple[float, ...] = (0.04, 0.05, 0.06),
    tolerance: float = 1e-7,
) -> BIMSOCPSitingSizingLowerBoundStressResult:
    rows = tuple(
        _row(data_dir, site_limit=site_limit, load_scale=load_scale)
        for load_scale in load_scales
    )
    pass_count = sum(1 for row in rows if row.status == "PASS")
    min_gap = min((row.min_candidate_gap for row in rows), default=float("inf"))
    max_balance = max(
        (row.max_power_balance_residual for row in rows),
        default=float("inf"),
    )
    max_soc = max((row.max_soc_violation for row in rows), default=float("inf"))
    status = (
        "PASS"
        if rows
        and pass_count == len(rows)
        and min_gap >= -tolerance
        and max_balance <= 1e-8
        and max_soc <= 1e-8
        else "FAIL"
    )
    return BIMSOCPSitingSizingLowerBoundStressResult(
        status=status,
        scenario_count=len(rows),
        pass_count=pass_count,
        min_candidate_gap=min_gap,
        max_power_balance_residual=max_balance,
        max_soc_violation=max_soc,
        rows=rows,
    )


def render_bim_socp_siting_sizing_lower_bound_stress_report(
    result: BIMSOCPSitingSizingLowerBoundStressResult,
) -> str:
    lines = [
        "# BIM SOCP Siting Sizing Lower Bound Stress",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `case54_bim_socp_siting_sizing_lower_bound_stress`",
        "- limitation: `not a broad external-case siting/sizing MISOCP proof`",
        "",
        "## Summary",
        "",
        f"- scenario_count: `{result.scenario_count}`",
        f"- pass_count: `{result.pass_count}`",
        f"- min_candidate_gap: `{result.min_candidate_gap:.6e}`",
        f"- max_power_balance_residual: `{result.max_power_balance_residual:.6e}`",
        f"- max_soc_violation: `{result.max_soc_violation:.6e}`",
        "",
        "## Stress Table",
        "",
        "| load_scale | status | candidates | pass | min_gap | best_ac_master | best_socp_master | balance | soc |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in result.rows:
        lines.append(
            f"| {row.load_scale:.3f} | {row.status} | {row.candidate_count} | "
            f"{row.pass_count} | {row.min_candidate_gap:.6e} | "
            f"{row.best_ac_master_objective:.6e} | "
            f"{row.best_socp_master_objective:.6e} | "
            f"{row.max_power_balance_residual:.3e} | "
            f"{row.max_soc_violation:.3e} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "This stress sweep reruns the 54-node finite PST site, size, and tap",
            "lower-bound audit across load scales. PASS means every scenario",
            "keeps the BIM/SOCP voltage-square optimum below the matching",
            "near-AC lifted candidate objective on the scoped domain. It is not",
            "a broad external-case siting/sizing MISOCP proof.",
        ]
    )
    return "\n".join(lines) + "\n"
