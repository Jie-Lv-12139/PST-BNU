from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .bim_socp_feasibility import BIMSOCPFeasibilityResult, solve_case54_fixed_tap_bim_socp
from .case54 import load_case54
from .case54_ac import Case54ACConfig, optimize_case54_tap


@dataclass(frozen=True)
class BIMSOCPTapCandidate:
    tap: int
    subproblem_status: str
    solver_status: str
    subproblem_objective: float
    master_objective: float
    max_power_balance_residual: float
    max_soc_violation: float
    v_sq_min: float
    v_sq_max: float


@dataclass(frozen=True)
class BIMSOCPTapSweepResult:
    status: str
    tap_count: int
    solved_tap_count: int
    best_tap: int | None
    near_ac_best_tap: int | None
    best_master_objective: float
    max_power_balance_residual: float
    max_soc_violation: float
    candidates: tuple[BIMSOCPTapCandidate, ...]


def _candidate(
    result: BIMSOCPFeasibilityResult,
    tap_penalty: float,
) -> BIMSOCPTapCandidate:
    return BIMSOCPTapCandidate(
        tap=result.tap,
        subproblem_status=result.status,
        solver_status=result.solver_status,
        subproblem_objective=result.objective_value,
        master_objective=result.objective_value + tap_penalty * abs(result.tap),
        max_power_balance_residual=result.max_power_balance_residual,
        max_soc_violation=result.max_soc_violation,
        v_sq_min=result.v_sq_min,
        v_sq_max=result.v_sq_max,
    )


def _select_best(
    candidates: tuple[BIMSOCPTapCandidate, ...],
) -> BIMSOCPTapCandidate | None:
    feasible = tuple(item for item in candidates if item.subproblem_status == "PASS")
    if not feasible:
        return None
    return min(feasible, key=lambda item: (item.master_objective, abs(item.tap), item.tap))


def run_case54_bim_socp_tap_sweep(
    data_dir: str | Path,
    *,
    tap_penalty: float = 0.002,
    balance_tolerance: float = 1e-8,
    soc_tolerance: float = 1e-8,
) -> BIMSOCPTapSweepResult:
    case = load_case54(data_dir)
    config = Case54ACConfig.smoke()
    near_ac = optimize_case54_tap(case, config)
    candidates = tuple(
        _candidate(
            solve_case54_fixed_tap_bim_socp(
                data_dir,
                tap=tap,
                balance_tolerance=balance_tolerance,
                soc_tolerance=soc_tolerance,
            ),
            tap_penalty,
        )
        for tap in config.tap_values
    )
    best = _select_best(candidates)
    solved_count = sum(1 for item in candidates if item.subproblem_status == "PASS")
    max_balance = max(
        (item.max_power_balance_residual for item in candidates),
        default=float("inf"),
    )
    max_soc = max((item.max_soc_violation for item in candidates), default=float("inf"))
    best_tap = best.tap if best is not None else None
    status = (
        "PASS"
        if solved_count == len(candidates)
        and best_tap == near_ac.best_tap
        and max_balance <= balance_tolerance
        and max_soc <= soc_tolerance
        else "FAIL"
    )
    return BIMSOCPTapSweepResult(
        status=status,
        tap_count=len(candidates),
        solved_tap_count=solved_count,
        best_tap=best_tap,
        near_ac_best_tap=near_ac.best_tap,
        best_master_objective=best.master_objective if best is not None else float("inf"),
        max_power_balance_residual=max_balance,
        max_soc_violation=max_soc,
        candidates=candidates,
    )


def render_bim_socp_tap_sweep_report(result: BIMSOCPTapSweepResult) -> str:
    lines = [
        "# BIM SOCP Tap Sweep",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `case54_bim_socp_master_tap_sweep`",
        "- limitation: `not a complete mixed-integer OPF proof`",
        "",
        "## Summary",
        "",
        f"- tap_count: `{result.tap_count}`",
        f"- solved_tap_count: `{result.solved_tap_count}`",
        f"- best_tap: `{result.best_tap}`",
        f"- near_ac_best_tap: `{result.near_ac_best_tap}`",
        f"- best_master_objective: `{result.best_master_objective:.6e}`",
        f"- max_power_balance_residual: `{result.max_power_balance_residual:.6e}`",
        f"- max_soc_violation: `{result.max_soc_violation:.6e}`",
        "",
        "## Candidate Trace",
        "",
        "| tap | status | solver | subproblem_obj | master_obj | balance | soc |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for item in result.candidates:
        lines.append(
            f"| {item.tap} | {item.subproblem_status} | {item.solver_status} | "
            f"{item.subproblem_objective:.3e} | {item.master_objective:.3e} | "
            f"{item.max_power_balance_residual:.3e} | {item.max_soc_violation:.3e} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "This audit treats PST tap as a finite master decision and solves one",
            "BIM/SOCP feasibility subproblem per tap on the 54-node case. The",
            "ranking uses the convex voltage-square objective plus a small tap",
            "penalty, then checks agreement with the existing near-AC tap",
            "optimizer. PASS is a solver-backed master/subproblem bridge smoke;",
            "it is not a complete mixed-integer OPF proof.",
        ]
    )
    return "\n".join(lines) + "\n"
