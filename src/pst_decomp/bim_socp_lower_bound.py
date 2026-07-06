from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .bim_socp_feasibility import solve_case54_fixed_tap_bim_socp
from .case54 import load_case54
from .case54_ac import Case54ACConfig, solve_case54_fixed_tap


@dataclass(frozen=True)
class BIMSOCPLowerBoundRow:
    tap: int
    ac_status: str
    socp_status: str
    ac_voltage_objective: float
    socp_objective: float
    fixed_tap_gap: float
    ac_master_objective: float
    socp_master_objective: float
    max_power_balance_residual: float
    max_soc_violation: float


@dataclass(frozen=True)
class BIMSOCPLowerBoundResult:
    status: str
    tap_count: int
    pass_count: int
    min_fixed_tap_gap: float
    best_ac_master_objective: float
    best_socp_master_objective: float
    max_power_balance_residual: float
    max_soc_violation: float
    rows: tuple[BIMSOCPLowerBoundRow, ...]


def _ac_voltage_objective(voltages: tuple[complex, ...]) -> float:
    return sum((abs(voltage) ** 2 - 1.0) ** 2 for voltage in voltages)


def _row(
    data_dir: str | Path,
    config: Case54ACConfig,
    tap: int,
    tap_penalty: float,
) -> BIMSOCPLowerBoundRow:
    case = load_case54(data_dir)
    ac_result = solve_case54_fixed_tap(case, config, tap)
    ac_objective = _ac_voltage_objective(ac_result.voltages)
    socp_result = solve_case54_fixed_tap_bim_socp(
        data_dir,
        tap=tap,
        config=config,
    )
    return BIMSOCPLowerBoundRow(
        tap=tap,
        ac_status=ac_result.status,
        socp_status=socp_result.status,
        ac_voltage_objective=ac_objective,
        socp_objective=socp_result.objective_value,
        fixed_tap_gap=ac_objective - socp_result.objective_value,
        ac_master_objective=ac_objective + tap_penalty * abs(tap),
        socp_master_objective=socp_result.objective_value + tap_penalty * abs(tap),
        max_power_balance_residual=socp_result.max_power_balance_residual,
        max_soc_violation=socp_result.max_soc_violation,
    )


def run_case54_bim_socp_lower_bound_audit(
    data_dir: str | Path,
    *,
    config: Case54ACConfig | None = None,
    tap_penalty: float | None = None,
    tolerance: float = 1e-7,
) -> BIMSOCPLowerBoundResult:
    active_config = config if config is not None else Case54ACConfig.smoke()
    active_penalty = (
        float(tap_penalty)
        if tap_penalty is not None
        else float(active_config.tap_weight)
    )
    rows = tuple(
        _row(data_dir, active_config, tap, active_penalty)
        for tap in active_config.tap_values
    )
    passing = tuple(
        row
        for row in rows
        if row.ac_status == "converged"
        and row.socp_status == "PASS"
        and row.fixed_tap_gap >= -tolerance
    )
    min_gap = min((row.fixed_tap_gap for row in rows), default=float("inf"))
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
    return BIMSOCPLowerBoundResult(
        status=status,
        tap_count=len(rows),
        pass_count=len(passing),
        min_fixed_tap_gap=min_gap,
        best_ac_master_objective=best_ac,
        best_socp_master_objective=best_socp,
        max_power_balance_residual=max_balance,
        max_soc_violation=max_soc,
        rows=rows,
    )


def render_bim_socp_lower_bound_report(result: BIMSOCPLowerBoundResult) -> str:
    lines = [
        "# BIM SOCP Voltage Lower Bound",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `case54_bim_socp_voltage_lower_bound`",
        "- limitation: `not a full OPF lower-bound or MISOCP proof`",
        "",
        "## Summary",
        "",
        f"- tap_count: `{result.tap_count}`",
        f"- pass_count: `{result.pass_count}`",
        f"- min_fixed_tap_gap: `{result.min_fixed_tap_gap:.6e}`",
        f"- best_ac_master_objective: `{result.best_ac_master_objective:.6e}`",
        f"- best_socp_master_objective: `{result.best_socp_master_objective:.6e}`",
        f"- max_power_balance_residual: `{result.max_power_balance_residual:.6e}`",
        f"- max_soc_violation: `{result.max_soc_violation:.6e}`",
        "",
        "## Tap Table",
        "",
        "| tap | ac_status | socp_status | ac_vsq_obj | socp_obj | gap | ac_master | socp_master |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in result.rows:
        lines.append(
            f"| {row.tap} | {row.ac_status} | {row.socp_status} | "
            f"{row.ac_voltage_objective:.6e} | {row.socp_objective:.6e} | "
            f"{row.fixed_tap_gap:.6e} | {row.ac_master_objective:.6e} | "
            f"{row.socp_master_objective:.6e} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "This audit uses the existing fixed-tap near-AC power-flow point as",
            "a lifted feasible reference for the voltage-square surrogate",
            "objective. PASS means the BIM/SOCP optimum is no larger than the",
            "near-AC lifted voltage objective for every smoke tap and at the",
            "finite master minimum after the same tap penalty. It is not a full",
            "OPF lower-bound or MISOCP proof.",
        ]
    )
    return "\n".join(lines) + "\n"
