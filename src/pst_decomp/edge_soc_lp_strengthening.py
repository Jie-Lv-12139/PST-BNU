from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .edge_soc import EdgeSOCCut, edge_soc_residual, separate_edge_soc_point
from .edge_soc_loop import EdgePoint, run_sampled_edge_soc_cut_loop
from .edge_soc_lp import Bounds4D, _case54_edge_boxes, enumerate_lp_vertices
from .edge_soc_vertex import edge_soc_box_vertices


@dataclass(frozen=True)
class EdgeSOCLPStrengtheningStep:
    iteration: int
    cut_count: int
    lp_vertex_count: int
    violating_vertex_count: int
    max_residual: float


@dataclass(frozen=True)
class EdgeSOCLPStrengtheningResult:
    status: str
    box_count: int
    initial_cut_count: int
    added_cut_count: int
    final_cut_count: int
    initial_max_residual: float
    final_max_residual: float
    final_lp_vertex_count: int
    final_violating_vertex_count: int
    steps: tuple[EdgeSOCLPStrengtheningStep, ...]


def _original_vertices(boxes: tuple[Bounds4D, ...]) -> tuple[EdgePoint, ...]:
    vertices: tuple[EdgePoint, ...] = ()
    for bounds in boxes:
        vertices = vertices + edge_soc_box_vertices(*bounds)
    return vertices


def _lp_vertices(
    boxes: tuple[Bounds4D, ...],
    cuts: tuple[EdgeSOCCut, ...],
    tolerance: float,
) -> tuple[EdgePoint, ...]:
    vertices: tuple[EdgePoint, ...] = ()
    for bounds in boxes:
        vertices = vertices + enumerate_lp_vertices(
            bounds,
            cuts,
            tolerance=tolerance,
        )
    return vertices


def _step(
    iteration: int,
    cuts: tuple[EdgeSOCCut, ...],
    vertices: tuple[EdgePoint, ...],
    tolerance: float,
) -> EdgeSOCLPStrengtheningStep:
    residuals = tuple(edge_soc_residual(*point) for point in vertices)
    violating = sum(1 for value in residuals if value > tolerance)
    return EdgeSOCLPStrengtheningStep(
        iteration=iteration,
        cut_count=len(cuts),
        lp_vertex_count=len(vertices),
        violating_vertex_count=violating,
        max_residual=max(residuals, default=0.0),
    )


def _worst_point(vertices: tuple[EdgePoint, ...]) -> tuple[EdgePoint | None, float]:
    if not vertices:
        return None, 0.0
    point = max(vertices, key=lambda item: edge_soc_residual(*item))
    return point, edge_soc_residual(*point)


def run_edge_soc_lp_strengthening(
    boxes: tuple[Bounds4D, ...],
    *,
    max_iterations: int = 4,
    tolerance: float = 1e-8,
) -> EdgeSOCLPStrengtheningResult:
    initial_loop = run_sampled_edge_soc_cut_loop(_original_vertices(boxes))
    cuts = initial_loop.cuts
    steps: tuple[EdgeSOCLPStrengtheningStep, ...] = ()
    vertices = _lp_vertices(boxes, cuts, tolerance)
    initial = _step(0, cuts, vertices, tolerance)
    steps = steps + (initial,)

    for iteration in range(1, max_iterations + 1):
        point, residual = _worst_point(vertices)
        if point is None or residual <= tolerance:
            break
        cut = separate_edge_soc_point(*point, tolerance=tolerance)
        if cut is None:
            break
        cuts = cuts + (cut,)
        vertices = _lp_vertices(boxes, cuts, tolerance)
        steps = steps + (_step(iteration, cuts, vertices, tolerance),)

    final = steps[-1]
    added = len(cuts) - initial_loop.cut_count
    if final.max_residual <= tolerance:
        status = "PASS"
    elif final.max_residual < initial.max_residual:
        status = "IMPROVED"
    else:
        status = "LIMIT"
    return EdgeSOCLPStrengtheningResult(
        status=status,
        box_count=len(boxes),
        initial_cut_count=initial_loop.cut_count,
        added_cut_count=added,
        final_cut_count=len(cuts),
        initial_max_residual=initial.max_residual,
        final_max_residual=final.max_residual,
        final_lp_vertex_count=final.lp_vertex_count,
        final_violating_vertex_count=final.violating_vertex_count,
        steps=steps,
    )


def run_case54_edge_soc_lp_strengthening(
    data_dir: str | Path,
    *,
    max_iterations: int = 4,
    tolerance: float = 1e-8,
) -> EdgeSOCLPStrengtheningResult:
    return run_edge_soc_lp_strengthening(
        _case54_edge_boxes(data_dir),
        max_iterations=max_iterations,
        tolerance=tolerance,
    )


def render_edge_soc_lp_strengthening_report(
    result: EdgeSOCLPStrengtheningResult,
) -> str:
    lines = [
        "# Edge SOC LP Strengthening",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `finite_lp_vertex_edge_soc_strengthening`",
        "- limitation: `not a complete SOCP branch-and-cut proof`",
        "",
        "## Summary",
        "",
        f"- box_count: `{result.box_count}`",
        f"- initial_cut_count: `{result.initial_cut_count}`",
        f"- added_cut_count: `{result.added_cut_count}`",
        f"- final_cut_count: `{result.final_cut_count}`",
        f"- initial_max_residual: `{result.initial_max_residual:.3e}`",
        f"- final_max_residual: `{result.final_max_residual:.3e}`",
        f"- final_lp_vertex_count: `{result.final_lp_vertex_count}`",
        f"- final_violating_vertex_count: `{result.final_violating_vertex_count}`",
        "",
        "## Trace",
        "",
        "| iteration | cuts | lp_vertices | violating | max_residual |",
        "| ---: | ---: | ---: | ---: | ---: |",
    ]
    for step in result.steps:
        lines.append(
            f"| {step.iteration} | {step.cut_count} | {step.lp_vertex_count} | "
            f"{step.violating_vertex_count} | {step.max_residual:.3e} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "This finite loop separates the worst current LP-relaxation vertex",
            "with an Edge-SOC cut and then re-enumerates LP vertices. IMPROVED",
            "means the maximum finite LP-vertex residual decreases under the",
            "iteration budget. It is not a complete SOCP branch-and-cut proof.",
        ]
    )
    return "\n".join(lines) + "\n"
