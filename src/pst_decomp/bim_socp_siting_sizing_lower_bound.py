from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .bim_socp_feasibility import solve_case54_fixed_tap_bim_socp
from .bim_socp_lower_bound import _ac_voltage_objective
from .case54 import load_case54
from .case54_ac import solve_case54_fixed_tap
from .pst_siting import (
    Site,
    _candidate_config,
    default_case54_candidate_sites,
    default_case54_size_options,
)


@dataclass(frozen=True)
class BIMSOCPSitingSizingLowerBoundRow:
    site: Site
    size_name: str
    tap: int
    ac_status: str
    socp_status: str
    ac_voltage_objective: float
    socp_objective: float
    candidate_gap: float
    ac_master_objective: float
    socp_master_objective: float
    max_power_balance_residual: float
    max_soc_violation: float


@dataclass(frozen=True)
class BIMSOCPSitingSizingLowerBoundResult:
    status: str
    candidate_count: int
    pass_count: int
    min_candidate_gap: float
    best_ac_master_objective: float
    best_socp_master_objective: float
    max_power_balance_residual: float
    max_soc_violation: float
    rows: tuple[BIMSOCPSitingSizingLowerBoundRow, ...]


def _row(
    data_dir: str | Path,
    site: Site,
    size,
    tap: int,
    *,
    load_scale: float,
    tap_penalty: float,
) -> BIMSOCPSitingSizingLowerBoundRow:
    case = load_case54(data_dir)
    config = _candidate_config(site, size, load_scale=load_scale)
    ac_result = solve_case54_fixed_tap(case, config, tap)
    ac_objective = _ac_voltage_objective(ac_result.voltages)
    socp_result = solve_case54_fixed_tap_bim_socp(
        data_dir,
        tap=tap,
        config=config,
    )
    ac_master = ac_objective + size.install_cost + tap_penalty * abs(tap)
    socp_master = socp_result.objective_value + size.install_cost + tap_penalty * abs(tap)
    return BIMSOCPSitingSizingLowerBoundRow(
        site=site,
        size_name=size.name,
        tap=tap,
        ac_status=ac_result.status,
        socp_status=socp_result.status,
        ac_voltage_objective=ac_objective,
        socp_objective=socp_result.objective_value,
        candidate_gap=ac_objective - socp_result.objective_value,
        ac_master_objective=ac_master,
        socp_master_objective=socp_master,
        max_power_balance_residual=socp_result.max_power_balance_residual,
        max_soc_violation=socp_result.max_soc_violation,
    )


def run_case54_bim_socp_siting_sizing_lower_bound(
    data_dir: str | Path,
    *,
    site_limit: int = 2,
    load_scale: float = 0.05,
    tap_penalty: float = 0.002,
    tolerance: float = 1e-7,
) -> BIMSOCPSitingSizingLowerBoundResult:
    case = load_case54(data_dir)
    sites = default_case54_candidate_sites(case, limit=site_limit)
    sizes = default_case54_size_options()
    rows: tuple[BIMSOCPSitingSizingLowerBoundRow, ...] = ()
    for site in sites:
        for size in sizes:
            for tap in size.tap_values:
                rows = rows + (
                    _row(
                        data_dir,
                        site,
                        size,
                        tap,
                        load_scale=load_scale,
                        tap_penalty=tap_penalty,
                    ),
                )
    passing = tuple(
        row
        for row in rows
        if row.ac_status == "converged"
        and row.socp_status == "PASS"
        and row.candidate_gap >= -tolerance
    )
    min_gap = min((row.candidate_gap for row in rows), default=float("inf"))
    best_ac = min((row.ac_master_objective for row in rows), default=float("inf"))
    best_socp = min((row.socp_master_objective for row in rows), default=float("inf"))
    max_balance = max(
        (row.max_power_balance_residual for row in rows),
        default=float("inf"),
    )
    max_soc = max((row.max_soc_violation for row in rows), default=float("inf"))
    status = (
        "PASS"
        if rows
        and len(passing) == len(rows)
        and best_socp <= best_ac + tolerance
        and max_balance <= 1e-8
        and max_soc <= 1e-8
        else "FAIL"
    )
    return BIMSOCPSitingSizingLowerBoundResult(
        status=status,
        candidate_count=len(rows),
        pass_count=len(passing),
        min_candidate_gap=min_gap,
        best_ac_master_objective=best_ac,
        best_socp_master_objective=best_socp,
        max_power_balance_residual=max_balance,
        max_soc_violation=max_soc,
        rows=rows,
    )


def render_bim_socp_siting_sizing_lower_bound_report(
    result: BIMSOCPSitingSizingLowerBoundResult,
) -> str:
    lines = [
        "# BIM SOCP Siting Sizing Lower Bound",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `case54_bim_socp_siting_sizing_lower_bound`",
        "- limitation: `not a full siting/sizing MISOCP proof`",
        "",
        "## Summary",
        "",
        f"- candidate_count: `{result.candidate_count}`",
        f"- pass_count: `{result.pass_count}`",
        f"- min_candidate_gap: `{result.min_candidate_gap:.6e}`",
        f"- best_ac_master_objective: `{result.best_ac_master_objective:.6e}`",
        f"- best_socp_master_objective: `{result.best_socp_master_objective:.6e}`",
        f"- max_power_balance_residual: `{result.max_power_balance_residual:.6e}`",
        f"- max_soc_violation: `{result.max_soc_violation:.6e}`",
        "",
        "## Candidate Table",
        "",
        "| site | size | tap | ac | socp | gap | ac_master | socp_master |",
        "| --- | --- | ---: | --- | --- | ---: | ---: | ---: |",
    ]
    for row in result.rows:
        lines.append(
            f"| {row.site} | {row.size_name} | {row.tap} | "
            f"{row.ac_status} | {row.socp_status} | {row.candidate_gap:.6e} | "
            f"{row.ac_master_objective:.6e} | {row.socp_master_objective:.6e} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "This audit extends the voltage-square lower-bound check from fixed",
            "tap to a finite 54-node PST site, size, and tap domain. PASS means",
            "every candidate's BIM/SOCP optimum is no larger than the matching",
            "near-AC lifted voltage objective, and the same relation holds for",
            "the best finite master objective after install and tap penalties.",
            "It is not a full siting/sizing MISOCP proof.",
        ]
    )
    return "\n".join(lines) + "\n"
