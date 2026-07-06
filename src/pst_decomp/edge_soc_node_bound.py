from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .edge_soc import EdgeSOCCut, edge_soc_residual, separate_edge_soc_point
from .edge_soc_loop import EdgePoint, run_sampled_edge_soc_cut_loop
from .edge_soc_lp import Bounds4D, _case54_edge_boxes, enumerate_lp_vertices
from .edge_soc_lp_batch import _batch_cuts
from .edge_soc_lp_strengthening import _original_vertices


DiagnosticObjective = tuple[float, float, float, float]


@dataclass(frozen=True)
class EdgeSOCNodeBoundSummary:
    label: str
    cut_count: int
    vertex_count: int
    minimum_value: float
    minimizer: EdgePoint


@dataclass(frozen=True)
class EdgeSOCNodeBoundResult:
    status: str
    box_count: int
    objective_coefficients: DiagnosticObjective
    initial: EdgeSOCNodeBoundSummary
    strengthened: EdgeSOCNodeBoundSummary
    bound_improvement: float


def _objective(point: EdgePoint, coefficients: DiagnosticObjective) -> float:
    return float(sum(coef * value for coef, value in zip(coefficients, point)))


def _all_vertices(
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


def _summary(
    label: str,
    cuts: tuple[EdgeSOCCut, ...],
    vertices: tuple[EdgePoint, ...],
    coefficients: DiagnosticObjective,
) -> EdgeSOCNodeBoundSummary:
    if not vertices:
        raise ValueError(f"{label} LP relaxation has no finite vertices")
    minimizer = min(vertices, key=lambda point: _objective(point, coefficients))
    return EdgeSOCNodeBoundSummary(
        label=label,
        cut_count=len(cuts),
        vertex_count=len(vertices),
        minimum_value=_objective(minimizer, coefficients),
        minimizer=minimizer,
    )


def _diagnostic_objective(
    vertices: tuple[EdgePoint, ...],
    tolerance: float,
) -> DiagnosticObjective:
    if not vertices:
        raise ValueError("cannot build objective without LP vertices")
    worst = max(vertices, key=lambda point: edge_soc_residual(*point))
    cut = separate_edge_soc_point(*worst, tolerance=tolerance)
    if cut is None:
        raise ValueError("cannot build objective from SOC-feasible vertices")
    return (-cut.coef_cii, -cut.coef_cjj, -cut.coef_cij, -cut.coef_sij)


def _batch_strengthened_cuts(
    boxes: tuple[Bounds4D, ...],
    initial_cuts: tuple[EdgeSOCCut, ...],
    max_batch_iterations: int,
    tolerance: float,
) -> tuple[EdgeSOCCut, ...]:
    cuts = initial_cuts
    for _iteration in range(max_batch_iterations):
        additions = _batch_cuts(boxes, cuts, tolerance)
        if not additions:
            break
        cuts = cuts + additions
    return cuts


def run_edge_soc_node_bound_audit(
    boxes: tuple[Bounds4D, ...],
    *,
    max_batch_iterations: int = 4,
    tolerance: float = 1e-8,
) -> EdgeSOCNodeBoundResult:
    initial_loop = run_sampled_edge_soc_cut_loop(_original_vertices(boxes))
    initial_cuts = initial_loop.cuts
    strengthened_cuts = _batch_strengthened_cuts(
        boxes,
        initial_cuts,
        max_batch_iterations,
        tolerance,
    )
    initial_vertices = _all_vertices(boxes, initial_cuts, tolerance)
    coefficients = _diagnostic_objective(initial_vertices, tolerance)
    strengthened_vertices = _all_vertices(boxes, strengthened_cuts, tolerance)
    initial = _summary("initial", initial_cuts, initial_vertices, coefficients)
    strengthened = _summary(
        "strengthened",
        strengthened_cuts,
        strengthened_vertices,
        coefficients,
    )
    improvement = strengthened.minimum_value - initial.minimum_value
    if improvement > tolerance:
        status = "PASS"
    elif improvement >= -tolerance:
        status = "ANALYZED"
    else:
        status = "FAIL"
    return EdgeSOCNodeBoundResult(
        status=status,
        box_count=len(boxes),
        objective_coefficients=coefficients,
        initial=initial,
        strengthened=strengthened,
        bound_improvement=improvement,
    )


def run_case54_edge_soc_node_bound_audit(
    data_dir: str | Path,
    *,
    max_batch_iterations: int = 4,
    tolerance: float = 1e-8,
) -> EdgeSOCNodeBoundResult:
    return run_edge_soc_node_bound_audit(
        _case54_edge_boxes(data_dir),
        max_batch_iterations=max_batch_iterations,
        tolerance=tolerance,
    )


def _point_text(point: EdgePoint) -> str:
    return "(" + ", ".join(f"{value:.6f}" for value in point) + ")"


def render_edge_soc_node_bound_report(result: EdgeSOCNodeBoundResult) -> str:
    coeffs = ", ".join(f"{value:.3f}" for value in result.objective_coefficients)
    lines = [
        "# Edge SOC Node Bound Audit",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `finite_lp_edge_soc_node_bound`",
        "- limitation: `not a full SOCP node lower-bound proof`",
        "",
        "## Objective",
        "",
        f"- coefficients_cii_cjj_cij_sij: `({coeffs})`",
        "- sense: `minimize`",
        "",
        "## Summary",
        "",
        f"- box_count: `{result.box_count}`",
        f"- initial_cut_count: `{result.initial.cut_count}`",
        f"- strengthened_cut_count: `{result.strengthened.cut_count}`",
        f"- initial_vertex_count: `{result.initial.vertex_count}`",
        f"- strengthened_vertex_count: `{result.strengthened.vertex_count}`",
        f"- initial_minimum: `{result.initial.minimum_value:.6e}`",
        f"- strengthened_minimum: `{result.strengthened.minimum_value:.6e}`",
        f"- bound_improvement: `{result.bound_improvement:.6e}`",
        f"- initial_minimizer: `{_point_text(result.initial.minimizer)}`",
        f"- strengthened_minimizer: `{_point_text(result.strengthened.minimizer)}`",
        "",
        "## Interpretation",
        "",
            "This audit derives a diagnostic linear objective from the initial",
            "worst LP vertex, then minimizes it over finite LP vertices induced",
            "by box bounds and Edge-SOC cuts. PASS means the batch-strengthened",
            "cut set raises this LP lower-bound surrogate. It does not replace",
            "a solver-backed SOCP node lower-bound proof.",
    ]
    return "\n".join(lines) + "\n"
