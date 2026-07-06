from __future__ import annotations

import cmath
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from .case54 import load_case54
from .case54_ac import Case54ACConfig, Case54ACResult, optimize_case54_tap


@dataclass(frozen=True)
class LiftedBranchDiagnostic:
    from_node: int
    to_node: int
    cii: float
    cjj: float
    cij: float
    sij: float
    theta_diff: float
    atan_angle: float
    soc_slack: float
    soc_violation: float
    rank_gap: float
    angle_residual: float


@dataclass(frozen=True)
class SOCPDiagnosticSummary:
    status: str
    branch_count: int
    max_soc_violation: float
    max_rank_gap: float
    max_angle_residual: float
    worst_soc_branch: tuple[int, int] | None
    worst_angle_branch: tuple[int, int] | None


@dataclass(frozen=True)
class Case54SOCPDiagnostics:
    status: str
    selected_tap: int | None
    power_flow_status: str
    summary: SOCPDiagnosticSummary
    rows: tuple[LiftedBranchDiagnostic, ...]


def _wrap_angle(value: float) -> float:
    return math.atan2(math.sin(value), math.cos(value))


def lifted_branch_diagnostics(
    node_order: Sequence[int],
    voltages: Sequence[complex],
    branches: Sequence[tuple[int, int]],
) -> tuple[LiftedBranchDiagnostic, ...]:
    if len(node_order) != len(voltages):
        raise ValueError("node_order and voltages must have the same length")
    pos = {node_id: idx for idx, node_id in enumerate(node_order)}
    rows: list[LiftedBranchDiagnostic] = []
    for from_node, to_node in branches:
        if from_node not in pos or to_node not in pos:
            raise ValueError(f"branch {from_node}->{to_node} references missing node")
        vi = voltages[pos[from_node]]
        vj = voltages[pos[to_node]]
        prod = vi * vj.conjugate()
        cii = abs(vi) ** 2
        cjj = abs(vj) ** 2
        cij = prod.real
        sij = prod.imag
        theta_diff = _wrap_angle(cmath.phase(vi) - cmath.phase(vj))
        atan_angle = math.atan2(sij, cij)
        soc_slack = cii * cjj - (cij * cij + sij * sij)
        angle_residual = abs(_wrap_angle(theta_diff - atan_angle))
        rows.append(
            LiftedBranchDiagnostic(
                from_node=int(from_node),
                to_node=int(to_node),
                cii=float(cii),
                cjj=float(cjj),
                cij=float(cij),
                sij=float(sij),
                theta_diff=float(theta_diff),
                atan_angle=float(atan_angle),
                soc_slack=float(soc_slack),
                soc_violation=float(max(0.0, -soc_slack)),
                rank_gap=float(abs(soc_slack)),
                angle_residual=float(angle_residual),
            )
        )
    return tuple(rows)


def summarize_socp_diagnostics(
    rows: Sequence[LiftedBranchDiagnostic],
    *,
    tolerance: float = 1e-8,
) -> SOCPDiagnosticSummary:
    if not rows:
        return SOCPDiagnosticSummary("FAIL", 0, float("inf"), float("inf"), float("inf"), None, None)
    worst_soc = max(rows, key=lambda row: row.soc_violation)
    worst_rank = max(rows, key=lambda row: row.rank_gap)
    worst_angle = max(rows, key=lambda row: row.angle_residual)
    status = "PASS" if (
        worst_soc.soc_violation <= tolerance
        and worst_angle.angle_residual <= tolerance
    ) else "FAIL"
    return SOCPDiagnosticSummary(
        status=status,
        branch_count=len(rows),
        max_soc_violation=float(worst_soc.soc_violation),
        max_rank_gap=float(worst_rank.rank_gap),
        max_angle_residual=float(worst_angle.angle_residual),
        worst_soc_branch=(worst_soc.from_node, worst_soc.to_node),
        worst_angle_branch=(worst_angle.from_node, worst_angle.to_node),
    )


def _selected_case54_candidate(
    candidates: Sequence[Case54ACResult],
    selected_tap: int | None,
) -> Case54ACResult:
    if selected_tap is not None:
        for item in candidates:
            if item.tap == selected_tap:
                return item
    return min(candidates, key=lambda item: (item.max_residual, item.tap))


def build_case54_socp_diagnostics(data_dir: str | Path) -> Case54SOCPDiagnostics:
    case = load_case54(data_dir)
    result = optimize_case54_tap(case, Case54ACConfig.smoke())
    candidate = _selected_case54_candidate(result.candidates, result.best_tap)
    branches = tuple((item.from_node, item.to_node) for item in case.branches)
    rows = lifted_branch_diagnostics(candidate.node_order, candidate.voltages, branches)
    summary = summarize_socp_diagnostics(rows)
    status = "PASS" if result.status == "optimal" and summary.status == "PASS" else "FAIL"
    return Case54SOCPDiagnostics(
        status=status,
        selected_tap=result.best_tap,
        power_flow_status=candidate.status,
        summary=summary,
        rows=rows,
    )


def render_socp_diagnostics_report(diagnostics: Case54SOCPDiagnostics) -> str:
    summary = diagnostics.summary
    lines = [
        "# SOCP Diagnostics",
        "",
        f"Status: {diagnostics.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `case54_ac_solution_to_bim_socp_lift`",
        "- limitation: `not a SOCP lower-bound proof`",
        "",
        "## Summary",
        "",
        f"- selected_tap: `{diagnostics.selected_tap}`",
        f"- power_flow_status: `{diagnostics.power_flow_status}`",
        f"- lifted_status: `{summary.status}`",
        f"- branch_count: `{summary.branch_count}`",
        f"- max_soc_violation: `{summary.max_soc_violation:.3e}`",
        f"- max_rank_gap: `{summary.max_rank_gap:.3e}`",
        f"- max_angle_residual: `{summary.max_angle_residual:.3e}`",
        f"- worst_soc_branch: `{summary.worst_soc_branch}`",
        f"- worst_angle_branch: `{summary.worst_angle_branch}`",
        "",
        "## Interpretation",
        "",
        "The selected near-AC 54-node voltage state is lifted into BIM variables",
        "`c_ii`, `c_ij`, and `s_ij`. The diagnostic checks edge-SOC tightness",
        "and arctangent consistency branch by branch. This is not a SOCP",
        "lower-bound proof; it is a numerical guardrail before porting a solver",
        "backed BIM/SOCP relaxation and strong branch-and-cut cuts.",
        "",
        "## Sample Rows",
        "",
        "| branch | soc_slack | soc_violation | angle_residual |",
        "| --- | ---: | ---: | ---: |",
    ]
    for row in diagnostics.rows[:10]:
        lines.append(
            f"| {row.from_node}->{row.to_node} | {row.soc_slack:.3e} | "
            f"{row.soc_violation:.3e} | {row.angle_residual:.3e} |"
        )
    return "\n".join(lines) + "\n"
