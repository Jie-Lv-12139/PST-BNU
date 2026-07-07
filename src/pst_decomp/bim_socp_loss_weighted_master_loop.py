from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .bim_socp_lower_bound import _ac_voltage_objective
from .bim_socp_loss_weighted_socp import solve_loss_weighted_socp
from .case54 import Case54Data, load_case54
from .case54_ac import solve_case54_fixed_tap
from .pst_siting import (
    PSTSizeOption,
    Site,
    _candidate_config,
    default_case54_candidate_sites,
    default_case54_size_options,
)


@dataclass(frozen=True)
class BIMSOCPLossWeightedRow:
    site: Site
    size_name: str
    tap: int
    ac_status: str
    socp_status: str
    ac_master_objective: float
    socp_master_objective: float
    candidate_gap: float
    max_power_balance_residual: float
    max_soc_violation: float


@dataclass(frozen=True)
class BIMSOCPLossWeightedTraceRow:
    iteration: int
    site: Site
    size_name: str
    tap: int
    lower_bound: float
    ac_objective: float
    incumbent_objective: float
    cut_type: str


@dataclass(frozen=True)
class BIMSOCPLossWeightedMasterLoopResult:
    status: str
    loss_scale: float
    candidate_count: int
    evaluated_count: int
    pruned_count: int
    best_site: Site | None
    best_size_name: str | None
    best_tap: int | None
    best_objective: float
    exhaustive_objective: float
    optimality_gap: float
    min_candidate_gap: float
    lower_bound_violation_count: int
    max_power_balance_residual: float
    max_soc_violation: float
    trace: tuple[BIMSOCPLossWeightedTraceRow, ...]


def _row(
    data_dir: str | Path,
    case: Case54Data,
    site: Site,
    size: PSTSizeOption,
    tap: int,
    *,
    load_scale: float,
    loss_scale: float,
    tap_penalty: float,
    balance_tolerance: float,
    soc_tolerance: float,
) -> BIMSOCPLossWeightedRow:
    config = _candidate_config(site, size, load_scale=load_scale)
    ac_result = solve_case54_fixed_tap(case, config, tap)
    ac_surrogate = _ac_voltage_objective(ac_result.voltages) + loss_scale * max(
        0.0,
        ac_result.real_loss,
    )
    socp_status, socp_objective, max_balance, max_soc = solve_loss_weighted_socp(
        data_dir,
        config,
        tap,
        loss_scale=loss_scale,
        balance_tolerance=balance_tolerance,
        soc_tolerance=soc_tolerance,
    )
    ac_master = ac_surrogate + size.install_cost + tap_penalty * abs(tap)
    socp_master = socp_objective + size.install_cost + tap_penalty * abs(tap)
    return BIMSOCPLossWeightedRow(
        site=site,
        size_name=size.name,
        tap=tap,
        ac_status=ac_result.status,
        socp_status=socp_status,
        ac_master_objective=ac_master,
        socp_master_objective=socp_master,
        candidate_gap=ac_master - socp_master,
        max_power_balance_residual=max_balance,
        max_soc_violation=max_soc,
    )


def run_case54_bim_socp_loss_weighted_master_loop(
    data_dir: str | Path,
    *,
    site_limit: int = 6,
    load_scale: float = 0.05,
    loss_scale: float = 0.1,
    tap_penalty: float = 0.002,
    tolerance: float = 1e-7,
    balance_tolerance: float = 1e-8,
    soc_tolerance: float = 1e-8,
) -> BIMSOCPLossWeightedMasterLoopResult:
    case = load_case54(data_dir)
    rows = tuple(
        _row(
            data_dir,
            case,
            site,
            size,
            tap,
            load_scale=load_scale,
            loss_scale=loss_scale,
            tap_penalty=tap_penalty,
            balance_tolerance=balance_tolerance,
            soc_tolerance=soc_tolerance,
        )
        for site in default_case54_candidate_sites(case, limit=site_limit)
        for size in default_case54_size_options()
        for tap in size.tap_values
    )
    ordered = tuple(
        sorted(
            rows,
            key=lambda row: (
                row.socp_master_objective,
                row.site,
                row.size_name,
                row.tap,
            ),
        )
    )
    incumbent = float("inf")
    best_site: Site | None = None
    best_size_name: str | None = None
    best_tap: int | None = None
    trace: list[BIMSOCPLossWeightedTraceRow] = []
    pruned_count = 0

    for row in ordered:
        if row.socp_master_objective >= incumbent - tolerance:
            pruned_count = len(ordered) - len(trace)
            break
        cut_type = "lower_bound"
        if row.ac_master_objective < incumbent:
            incumbent = row.ac_master_objective
            best_site = row.site
            best_size_name = row.size_name
            best_tap = row.tap
            cut_type = "incumbent"
        trace.append(
            BIMSOCPLossWeightedTraceRow(
                len(trace) + 1,
                row.site,
                row.size_name,
                row.tap,
                row.socp_master_objective,
                row.ac_master_objective,
                incumbent,
                cut_type,
            )
        )

    exhaustive = min((row.ac_master_objective for row in rows), default=float("inf"))
    gap = abs(incumbent - exhaustive)
    min_candidate_gap = min((row.candidate_gap for row in rows), default=float("inf"))
    lower_bound_violations = sum(
        1 for row in rows if row.candidate_gap < -tolerance
    )
    max_balance = max(
        (row.max_power_balance_residual for row in rows),
        default=float("inf"),
    )
    max_soc = max((row.max_soc_violation for row in rows), default=float("inf"))
    status = (
        "PASS"
        if rows
        and all(row.ac_status == "converged" for row in rows)
        and all(row.socp_status == "PASS" for row in rows)
        and lower_bound_violations == 0
        and gap <= tolerance
        and pruned_count > 0
        and max_balance <= balance_tolerance
        and max_soc <= soc_tolerance
        else "FAIL"
    )
    return BIMSOCPLossWeightedMasterLoopResult(
        status,
        loss_scale,
        len(rows),
        len(trace),
        pruned_count,
        best_site,
        best_size_name,
        best_tap,
        incumbent,
        exhaustive,
        gap,
        min_candidate_gap,
        lower_bound_violations,
        max_balance,
        max_soc,
        tuple(trace),
    )


def render_bim_socp_loss_weighted_master_loop_report(
    result: BIMSOCPLossWeightedMasterLoopResult,
) -> str:
    lines = [
        "# BIM SOCP Loss Weighted Master Loop",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `case54_bim_socp_loss_weighted_master_loop`",
        "- limitation: `loss-weighted lifted surrogate; not a full AC or MISOCP proof`",
        "",
        "## Summary",
        "",
        f"- loss_scale: `{result.loss_scale:.6e}`",
        f"- candidate_count: `{result.candidate_count}`",
        f"- evaluated_count: `{result.evaluated_count}`",
        f"- pruned_count: `{result.pruned_count}`",
        f"- best_site: `{result.best_site}`",
        f"- best_size_name: `{result.best_size_name}`",
        f"- best_tap: `{result.best_tap}`",
        f"- best_objective: `{result.best_objective:.6e}`",
        f"- exhaustive_objective: `{result.exhaustive_objective:.6e}`",
        f"- optimality_gap: `{result.optimality_gap:.6e}`",
        f"- min_candidate_gap: `{result.min_candidate_gap:.6e}`",
        f"- lower_bound_violation_count: `{result.lower_bound_violation_count}`",
        f"- max_power_balance_residual: `{result.max_power_balance_residual:.6e}`",
        f"- max_soc_violation: `{result.max_soc_violation:.6e}`",
        "",
        "## Trace",
        "",
        "| iter | site | size | tap | lower_bound | ac_objective | incumbent | cut |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in result.trace:
        lines.append(
            f"| {row.iteration} | {row.site} | {row.size_name} | {row.tap} | "
            f"{row.lower_bound:.6e} | {row.ac_objective:.6e} | "
            f"{row.incumbent_objective:.6e} | {row.cut_type} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "This audit adds a scaled real-loss term to the lifted voltage-square",
            "surrogate used by the BIM/SOCP finite master loop. The stronger",
            "loss-weighted lifted surrogate remains bounded below by the SOCP",
            "relaxation on the scoped 54-node candidate domain and produces",
            "actual pruning. It is still not a full AC or MISOCP proof.",
        ]
    )
    return "\n".join(lines) + "\n"
