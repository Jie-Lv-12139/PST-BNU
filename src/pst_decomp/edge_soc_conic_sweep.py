from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .edge_soc import edge_soc_residual, separate_edge_soc_point
from .edge_soc_conic_gap import (
    _alpha_interval,
    _edge_soc_raw_residual,
    _support_multipliers,
)
from .edge_soc_loop import EdgePoint, run_sampled_edge_soc_cut_loop
from .edge_soc_lp import Bounds4D, _case54_edge_boxes, enumerate_lp_vertices
from .edge_soc_lp_batch import _batch_cuts
from .edge_soc_lp_strengthening import _original_vertices
from .edge_soc_node_bound import DiagnosticObjective, _objective


@dataclass(frozen=True)
class EdgeSOCConicSweepRow:
    box_index: int
    initial_vertex_count: int
    strengthened_vertex_count: int
    initial_minimum: float
    strengthened_minimum: float
    initial_gap: float
    strengthened_gap: float
    gap_reduction: float
    support_objective: float
    support_residual: float


@dataclass(frozen=True)
class EdgeSOCConicSweepResult:
    status: str
    box_count: int
    closed_box_count: int
    max_strengthened_gap: float
    min_gap_reduction: float
    rows: tuple[EdgeSOCConicSweepRow, ...]


def _batch_strengthened_cuts(
    boxes: tuple[Bounds4D, ...],
    max_batch_iterations: int,
    tolerance: float,
):
    initial = run_sampled_edge_soc_cut_loop(_original_vertices(boxes)).cuts
    cuts = initial
    for _iteration in range(max_batch_iterations):
        additions = _batch_cuts(boxes, cuts, tolerance)
        if not additions:
            break
        cuts = cuts + additions
    return initial, cuts


def _local_objective(vertices: tuple[EdgePoint, ...], tolerance: float):
    worst = max(vertices, key=lambda point: edge_soc_residual(*point))
    cut = separate_edge_soc_point(*worst, tolerance=tolerance)
    if cut is None:
        raise ValueError("local LP vertices do not expose an Edge-SOC support cut")
    return (-cut.coef_cii, -cut.coef_cjj, -cut.coef_cij, -cut.coef_sij)


def _support_point(
    bounds: Bounds4D,
    coefficients: DiagnosticObjective,
) -> EdgePoint:
    interval = _alpha_interval(bounds, _support_multipliers(coefficients))
    if interval is None:
        raise ValueError("local support ray does not intersect the source box")
    alpha = 0.5 * (interval[0] + interval[1])
    return tuple(float(alpha * item) for item in _support_multipliers(coefficients))


def _row(
    idx: int,
    bounds: Bounds4D,
    initial_cuts,
    strengthened_cuts,
    tolerance: float,
) -> EdgeSOCConicSweepRow:
    initial_vertices = enumerate_lp_vertices(bounds, initial_cuts, tolerance=tolerance)
    strengthened_vertices = enumerate_lp_vertices(
        bounds,
        strengthened_cuts,
        tolerance=tolerance,
    )
    coefficients = _local_objective(initial_vertices, tolerance)
    support = _support_point(bounds, coefficients)
    initial_minimum = min(_objective(point, coefficients) for point in initial_vertices)
    strengthened_minimum = min(
        _objective(point, coefficients)
        for point in strengthened_vertices
    )
    initial_gap = max(0.0, -initial_minimum)
    strengthened_gap = max(0.0, -strengthened_minimum)
    return EdgeSOCConicSweepRow(
        box_index=idx,
        initial_vertex_count=len(initial_vertices),
        strengthened_vertex_count=len(strengthened_vertices),
        initial_minimum=initial_minimum,
        strengthened_minimum=strengthened_minimum,
        initial_gap=initial_gap,
        strengthened_gap=strengthened_gap,
        gap_reduction=initial_gap - strengthened_gap,
        support_objective=_objective(support, coefficients),
        support_residual=_edge_soc_raw_residual(support),
    )


def run_edge_soc_conic_sweep(
    boxes: tuple[Bounds4D, ...],
    *,
    max_batch_iterations: int = 4,
    gap_tolerance: float = 1e-6,
    vertex_tolerance: float = 1e-8,
    support_tolerance: float = 1e-8,
) -> EdgeSOCConicSweepResult:
    initial_cuts, strengthened_cuts = _batch_strengthened_cuts(
        boxes,
        max_batch_iterations,
        vertex_tolerance,
    )
    rows = tuple(
        _row(idx, bounds, initial_cuts, strengthened_cuts, vertex_tolerance)
        for idx, bounds in enumerate(boxes)
    )
    closed = tuple(
        row for row in rows
        if row.strengthened_gap <= gap_tolerance
        and row.gap_reduction > 0.0
        and abs(row.support_objective) <= support_tolerance
        and abs(row.support_residual) <= support_tolerance
    )
    max_gap = max((row.strengthened_gap for row in rows), default=0.0)
    min_reduction = min((row.gap_reduction for row in rows), default=0.0)
    status = "PASS" if len(closed) == len(rows) else "LIMIT"
    return EdgeSOCConicSweepResult(
        status=status,
        box_count=len(rows),
        closed_box_count=len(closed),
        max_strengthened_gap=max_gap,
        min_gap_reduction=min_reduction,
        rows=rows,
    )


def run_case54_edge_soc_conic_sweep(
    data_dir: str | Path,
    *,
    max_batch_iterations: int = 4,
    gap_tolerance: float = 1e-6,
) -> EdgeSOCConicSweepResult:
    return run_edge_soc_conic_sweep(
        _case54_edge_boxes(data_dir),
        max_batch_iterations=max_batch_iterations,
        gap_tolerance=gap_tolerance,
    )


def render_edge_soc_conic_sweep_report(result: EdgeSOCConicSweepResult) -> str:
    lines = [
        "# Edge SOC Conic Support Sweep",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `edge_soc_conic_support_sweep`",
        "- limitation: `not a full network SOCP solve`",
        "",
        "## Summary",
        "",
        f"- box_count: `{result.box_count}`",
        f"- closed_box_count: `{result.closed_box_count}`",
        f"- max_strengthened_gap: `{result.max_strengthened_gap:.6e}`",
        f"- min_gap_reduction: `{result.min_gap_reduction:.6e}`",
        "",
        "## Per-Box Trace",
        "",
        "| box | init_vertices | strong_vertices | init_gap | strong_gap | gap_reduction |",
        "| ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in result.rows:
        lines.append(
            f"| {row.box_index} | {row.initial_vertex_count} | "
            f"{row.strengthened_vertex_count} | {row.initial_gap:.3e} | "
            f"{row.strengthened_gap:.3e} | {row.gap_reduction:.3e} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "Each row derives a local Edge-SOC support objective from that box's",
            "worst initial LP vertex, then compares the strengthened LP minimum",
            "with the analytic local conic support lower bound. PASS means every",
            "case54 leaf-edge box closes to the requested tolerance, without",
            "claiming a full network SOCP solve.",
        ]
    )
    return "\n".join(lines) + "\n"
