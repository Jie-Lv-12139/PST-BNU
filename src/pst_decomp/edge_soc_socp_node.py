from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cvxpy as cp

from .edge_soc_conic_gap import _edge_soc_raw_residual
from .edge_soc_conic_sweep import _local_objective
from .edge_soc_loop import EdgePoint, run_sampled_edge_soc_cut_loop
from .edge_soc_lp import Bounds4D, _case54_edge_boxes, enumerate_lp_vertices
from .edge_soc_lp_strengthening import _original_vertices
from .edge_soc_node_bound import DiagnosticObjective


SOLVED_STATUSES = {"optimal", "optimal_inaccurate"}


@dataclass(frozen=True)
class EdgeSOCSOCPNodeRow:
    box_index: int
    solver_status: str
    objective_coefficients: DiagnosticObjective
    objective_value: float
    solver_gap: float
    soc_residual: float
    point: EdgePoint


@dataclass(frozen=True)
class EdgeSOCSOCPNodeAudit:
    status: str
    solver_name: str
    box_count: int
    solved_box_count: int
    conic_support_lower_bound: float
    max_solver_gap: float
    best_box_index: int
    best_objective_value: float
    best_soc_residual: float
    rows: tuple[EdgeSOCSOCPNodeRow, ...]


def _objective_expression(
    variables,
    coefficients: DiagnosticObjective,
):
    return sum(coef * variable for coef, variable in zip(coefficients, variables))


def _bounded_soc_constraints(
    variables,
    bounds: Bounds4D,
):
    cii, cjj, cij, sij = variables
    constraints = []
    for variable, (lower, upper) in zip(variables, bounds):
        constraints.extend([variable >= lower, variable <= upper])
    constraints.append(
        cp.SOC(
            0.5 * (cii + cjj),
            cp.hstack([0.5 * (cii - cjj), cij, sij]),
        )
    )
    return constraints


def _solve_socp_box(
    box_index: int,
    bounds: Bounds4D,
    coefficients: DiagnosticObjective,
    support_lower_bound: float,
    solver_name: str,
) -> EdgeSOCSOCPNodeRow:
    variables = tuple(cp.Variable(name=name) for name in ("cii", "cjj", "cij", "sij"))
    problem = cp.Problem(
        cp.Minimize(_objective_expression(variables, coefficients)),
        _bounded_soc_constraints(variables, bounds),
    )
    value = problem.solve(solver=solver_name)
    point = tuple(
        float(variable.value) if variable.value is not None else float("nan")
        for variable in variables
    )
    objective_value = float(value) if value is not None else float("inf")
    solved = problem.status in SOLVED_STATUSES
    solver_gap = abs(objective_value - support_lower_bound) if solved else float("inf")
    residual = _edge_soc_raw_residual(point) if solved else float("inf")
    return EdgeSOCSOCPNodeRow(
        box_index=box_index,
        solver_status=problem.status,
        objective_coefficients=coefficients,
        objective_value=objective_value,
        solver_gap=solver_gap,
        soc_residual=residual,
        point=point,
    )


def _local_coefficients(
    boxes: tuple[Bounds4D, ...],
    tolerance: float,
) -> tuple[DiagnosticObjective, ...]:
    initial_cuts = run_sampled_edge_soc_cut_loop(_original_vertices(boxes)).cuts
    objectives: tuple[DiagnosticObjective, ...] = ()
    for bounds in boxes:
        vertices = enumerate_lp_vertices(bounds, initial_cuts, tolerance=tolerance)
        objectives = objectives + (_local_objective(vertices, tolerance),)
    return objectives


def run_edge_soc_socp_node_audit(
    boxes: tuple[Bounds4D, ...],
    *,
    solver_name: str = "CLARABEL",
    support_lower_bound: float = 0.0,
    gap_tolerance: float = 1e-6,
    residual_tolerance: float = 1e-6,
    vertex_tolerance: float = 1e-8,
) -> EdgeSOCSOCPNodeAudit:
    coefficients = _local_coefficients(boxes, vertex_tolerance)
    rows = tuple(
        _solve_socp_box(idx, bounds, coeffs, support_lower_bound, solver_name)
        for idx, (bounds, coeffs) in enumerate(zip(boxes, coefficients))
    )
    solved_rows = tuple(row for row in rows if row.solver_status in SOLVED_STATUSES)
    best = min(
        solved_rows,
        key=lambda row: row.solver_gap,
        default=EdgeSOCSOCPNodeRow(
            -1,
            "missing",
            (0.0, 0.0, 0.0, 0.0),
            float("inf"),
            float("inf"),
            float("inf"),
            (float("nan"), float("nan"), float("nan"), float("nan")),
        ),
    )
    max_gap = max((row.solver_gap for row in rows), default=0.0)
    max_abs_residual = max(
        (abs(row.soc_residual) for row in solved_rows),
        default=float("inf"),
    )
    status = (
        "PASS"
        if len(solved_rows) == len(rows)
        and max_gap <= gap_tolerance
        and max_abs_residual <= residual_tolerance
        else "FAIL"
    )
    return EdgeSOCSOCPNodeAudit(
        status=status,
        solver_name=solver_name,
        box_count=len(rows),
        solved_box_count=len(solved_rows),
        conic_support_lower_bound=support_lower_bound,
        max_solver_gap=max_gap,
        best_box_index=best.box_index,
        best_objective_value=best.objective_value,
        best_soc_residual=best.soc_residual,
        rows=rows,
    )


def run_case54_edge_soc_socp_node_audit(
    data_dir: str | Path,
    *,
    solver_name: str = "CLARABEL",
    gap_tolerance: float = 1e-6,
) -> EdgeSOCSOCPNodeAudit:
    return run_edge_soc_socp_node_audit(
        _case54_edge_boxes(data_dir),
        solver_name=solver_name,
        gap_tolerance=gap_tolerance,
    )


def _point_text(point: EdgePoint) -> str:
    return "(" + ", ".join(f"{value:.6f}" for value in point) + ")"


def _coefficients_text(coefficients: DiagnosticObjective) -> str:
    return "(" + ", ".join(f"{value:.6f}" for value in coefficients) + ")"


def render_edge_soc_socp_node_report(result: EdgeSOCSOCPNodeAudit) -> str:
    lines = [
        "# Edge SOC SOCP Node Audit",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `edge_soc_socp_node_solver`",
        "- limitation: `not a full network SOCP solve`",
        "",
        "## Summary",
        "",
        f"- solver_name: `{result.solver_name}`",
        f"- box_count: `{result.box_count}`",
        f"- solved_box_count: `{result.solved_box_count}`",
        f"- conic_support_lower_bound: `{result.conic_support_lower_bound:.6e}`",
        f"- max_solver_gap: `{result.max_solver_gap:.6e}`",
        f"- best_box_index: `{result.best_box_index}`",
        f"- best_objective_value: `{result.best_objective_value:.6e}`",
        f"- best_soc_residual: `{result.best_soc_residual:.6e}`",
        "",
        "## Per-Box Trace",
        "",
        "| box | status | objective | gap | soc_residual | coefficients | point |",
        "| ---: | --- | ---: | ---: | ---: | --- | --- |",
    ]
    for row in result.rows:
        lines.append(
            f"| {row.box_index} | {row.solver_status} | "
            f"{row.objective_value:.3e} | {row.solver_gap:.3e} | "
            f"{row.soc_residual:.3e} | "
            f"`{_coefficients_text(row.objective_coefficients)}` | "
            f"`{_point_text(row.point)}` |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "Each row solves a local four-variable Edge-SOC relaxation over one",
            "case54 leaf-edge box. The objective is a local support direction",
            "derived from the initial LP vertex gap, so the analytic Edge-SOC",
            "support lower bound is zero. PASS means Clarabel recovers that",
            "local conic bound on every box; it does not prove a full network",
            "SOCP node relaxation or callback-integrated branch-and-cut loop.",
        ]
    )
    return "\n".join(lines) + "\n"
