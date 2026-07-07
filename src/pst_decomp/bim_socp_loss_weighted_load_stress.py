from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .bim_socp_loss_weighted_master_loop import (
    run_case54_bim_socp_loss_weighted_master_loop,
)
from .pst_siting import Site


@dataclass(frozen=True)
class BIMSOCPLossWeightedLoadStressRow:
    load_scale: float
    status: str
    candidate_count: int
    evaluated_count: int
    pruned_count: int
    best_site: Site | None
    best_size_name: str | None
    best_tap: int | None
    optimality_gap: float
    lower_bound_violation_count: int
    max_power_balance_residual: float
    max_soc_violation: float


@dataclass(frozen=True)
class BIMSOCPLossWeightedLoadStressResult:
    status: str
    loss_scale: float
    balance_tolerance: float
    soc_tolerance: float
    scenario_count: int
    pass_count: int
    total_candidate_count: int
    total_evaluated_count: int
    total_pruned_count: int
    max_optimality_gap: float
    total_lower_bound_violation_count: int
    max_power_balance_residual: float
    max_soc_violation: float
    rows: tuple[BIMSOCPLossWeightedLoadStressRow, ...]


def _row(
    data_dir: str | Path,
    load_scale: float,
    *,
    site_limit: int,
    loss_scale: float,
    balance_tolerance: float,
    soc_tolerance: float,
) -> BIMSOCPLossWeightedLoadStressRow:
    result = run_case54_bim_socp_loss_weighted_master_loop(
        data_dir,
        site_limit=site_limit,
        load_scale=load_scale,
        loss_scale=loss_scale,
        balance_tolerance=balance_tolerance,
        soc_tolerance=soc_tolerance,
    )
    return BIMSOCPLossWeightedLoadStressRow(
        load_scale=load_scale,
        status=result.status,
        candidate_count=result.candidate_count,
        evaluated_count=result.evaluated_count,
        pruned_count=result.pruned_count,
        best_site=result.best_site,
        best_size_name=result.best_size_name,
        best_tap=result.best_tap,
        optimality_gap=result.optimality_gap,
        lower_bound_violation_count=result.lower_bound_violation_count,
        max_power_balance_residual=result.max_power_balance_residual,
        max_soc_violation=result.max_soc_violation,
    )


def run_case54_bim_socp_loss_weighted_load_stress(
    data_dir: str | Path,
    *,
    load_scales: tuple[float, ...] = (0.04, 0.05, 0.06),
    site_limit: int = 6,
    loss_scale: float = 0.1,
    balance_tolerance: float = 2e-6,
    soc_tolerance: float = 1e-8,
) -> BIMSOCPLossWeightedLoadStressResult:
    rows = tuple(
        _row(
            data_dir,
            load_scale,
            site_limit=site_limit,
            loss_scale=loss_scale,
            balance_tolerance=balance_tolerance,
            soc_tolerance=soc_tolerance,
        )
        for load_scale in load_scales
    )
    pass_count = sum(1 for row in rows if row.status == "PASS")
    max_gap = max((row.optimality_gap for row in rows), default=float("inf"))
    max_balance = max(
        (row.max_power_balance_residual for row in rows),
        default=float("inf"),
    )
    max_soc = max((row.max_soc_violation for row in rows), default=float("inf"))
    total_violations = sum(row.lower_bound_violation_count for row in rows)
    status = (
        "PASS"
        if rows
        and pass_count == len(rows)
        and total_violations == 0
        and all(row.pruned_count > 0 for row in rows)
        and max_balance <= balance_tolerance
        and max_soc <= soc_tolerance
        else "FAIL"
    )
    return BIMSOCPLossWeightedLoadStressResult(
        status=status,
        loss_scale=loss_scale,
        balance_tolerance=balance_tolerance,
        soc_tolerance=soc_tolerance,
        scenario_count=len(rows),
        pass_count=pass_count,
        total_candidate_count=sum(row.candidate_count for row in rows),
        total_evaluated_count=sum(row.evaluated_count for row in rows),
        total_pruned_count=sum(row.pruned_count for row in rows),
        max_optimality_gap=max_gap,
        total_lower_bound_violation_count=total_violations,
        max_power_balance_residual=max_balance,
        max_soc_violation=max_soc,
        rows=rows,
    )


def render_bim_socp_loss_weighted_load_stress_report(
    result: BIMSOCPLossWeightedLoadStressResult,
) -> str:
    lines = [
        "# BIM SOCP Loss Weighted Load Stress",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `case54_bim_socp_loss_weighted_load_stress`",
        "- limitation: `loss-weighted pruning survives load stress under numerical stress tolerance`",
        "",
        "## Summary",
        "",
        f"- loss_scale: `{result.loss_scale:.6e}`",
        f"- balance_tolerance: `{result.balance_tolerance:.6e}`",
        f"- soc_tolerance: `{result.soc_tolerance:.6e}`",
        f"- scenario_count: `{result.scenario_count}`",
        f"- pass_count: `{result.pass_count}`",
        f"- total_candidate_count: `{result.total_candidate_count}`",
        f"- total_evaluated_count: `{result.total_evaluated_count}`",
        f"- total_pruned_count: `{result.total_pruned_count}`",
        f"- max_optimality_gap: `{result.max_optimality_gap:.6e}`",
        f"- total_lower_bound_violation_count: `{result.total_lower_bound_violation_count}`",
        f"- max_power_balance_residual: `{result.max_power_balance_residual:.6e}`",
        f"- max_soc_violation: `{result.max_soc_violation:.6e}`",
        "",
        "## Stress Table",
        "",
        "| load_scale | status | candidates | evaluated | pruned | best_site | size | tap | gap | max_balance | max_soc |",
        "| ---: | --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for row in result.rows:
        lines.append(
            f"| {row.load_scale:.3f} | {row.status} | {row.candidate_count} | "
            f"{row.evaluated_count} | {row.pruned_count} | {row.best_site} | "
            f"{row.best_size_name} | {row.best_tap} | "
            f"{row.optimality_gap:.3e} | {row.max_power_balance_residual:.3e} | "
            f"{row.max_soc_violation:.3e} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "This sweep reruns the loss-weighted finite master loop across",
            "load scales. PASS means the stronger lifted surrogate keeps",
            "the same finite optimum, preserves lower-bound validity, and",
            "continues to prune candidates under the recorded numerical",
            "stress tolerance. It is not a full AC or MISOCP proof.",
        ]
    )
    return "\n".join(lines) + "\n"
