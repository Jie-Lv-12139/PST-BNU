from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .edge_soc_loop import EdgePoint
from .edge_soc_lp import Bounds4D, _case54_edge_boxes
from .edge_soc_node_bound import (
    DiagnosticObjective,
    _objective,
    run_edge_soc_node_bound_audit,
)


@dataclass(frozen=True)
class EdgeSOCConicGapResult:
    status: str
    box_count: int
    support_box_index: int
    objective_coefficients: DiagnosticObjective
    conic_support_lower_bound: float
    initial_lp_minimum: float
    strengthened_lp_minimum: float
    initial_gap: float
    strengthened_gap: float
    gap_reduction: float
    support_point: EdgePoint
    support_objective: float
    support_residual: float


def _support_multipliers(coefficients: DiagnosticObjective) -> EdgePoint:
    nb = coefficients[1] - coefficients[0]
    nc = -coefficients[2]
    ns = -coefficients[3]
    return (1.0 + nb, 1.0 - nb, nc, ns)


def _alpha_interval(
    bounds: Bounds4D,
    multipliers: EdgePoint,
) -> tuple[float, float] | None:
    lows = [0.0]
    highs: list[float] = []
    for (lo, hi), multiplier in zip(bounds, multipliers):
        if abs(multiplier) < 1e-12:
            if lo <= 0.0 <= hi:
                continue
            return None
        endpoint_a = lo / multiplier
        endpoint_b = hi / multiplier
        lows.append(min(endpoint_a, endpoint_b))
        highs.append(max(endpoint_a, endpoint_b))
    lower = max(lows)
    upper = min(highs) if highs else float("inf")
    if lower <= upper:
        return lower, upper
    return None


def _support_point(
    boxes: tuple[Bounds4D, ...],
    coefficients: DiagnosticObjective,
) -> tuple[int, EdgePoint]:
    multipliers = _support_multipliers(coefficients)
    for idx, bounds in enumerate(boxes):
        interval = _alpha_interval(bounds, multipliers)
        if interval is None:
            continue
        alpha = 0.5 * (interval[0] + interval[1])
        return idx, tuple(float(alpha * value) for value in multipliers)
    raise ValueError("no Edge-SOC support point lies in the supplied boxes")


def _edge_soc_raw_residual(point: EdgePoint) -> float:
    return float(point[2] * point[2] + point[3] * point[3] - point[0] * point[1])


def run_edge_soc_conic_gap_audit(
    boxes: tuple[Bounds4D, ...],
    *,
    max_batch_iterations: int = 4,
    gap_tolerance: float = 1e-6,
    support_tolerance: float = 1e-8,
) -> EdgeSOCConicGapResult:
    node_bound = run_edge_soc_node_bound_audit(
        boxes,
        max_batch_iterations=max_batch_iterations,
    )
    support_idx, point = _support_point(boxes, node_bound.objective_coefficients)
    support_objective = _objective(point, node_bound.objective_coefficients)
    support_residual = _edge_soc_raw_residual(point)
    conic_bound = 0.0
    initial_gap = max(0.0, conic_bound - node_bound.initial.minimum_value)
    strengthened_gap = max(
        0.0,
        conic_bound - node_bound.strengthened.minimum_value,
    )
    gap_reduction = initial_gap - strengthened_gap
    support_ok = (
        abs(support_objective) <= support_tolerance
        and abs(support_residual) <= support_tolerance
    )
    if support_ok and strengthened_gap <= gap_tolerance and gap_reduction > 0.0:
        status = "PASS"
    elif support_ok:
        status = "ANALYZED"
    else:
        status = "FAIL"
    return EdgeSOCConicGapResult(
        status=status,
        box_count=len(boxes),
        support_box_index=support_idx,
        objective_coefficients=node_bound.objective_coefficients,
        conic_support_lower_bound=conic_bound,
        initial_lp_minimum=node_bound.initial.minimum_value,
        strengthened_lp_minimum=node_bound.strengthened.minimum_value,
        initial_gap=initial_gap,
        strengthened_gap=strengthened_gap,
        gap_reduction=gap_reduction,
        support_point=point,
        support_objective=support_objective,
        support_residual=support_residual,
    )


def run_case54_edge_soc_conic_gap_audit(
    data_dir: str | Path,
    *,
    max_batch_iterations: int = 4,
    gap_tolerance: float = 1e-6,
) -> EdgeSOCConicGapResult:
    return run_edge_soc_conic_gap_audit(
        _case54_edge_boxes(data_dir),
        max_batch_iterations=max_batch_iterations,
        gap_tolerance=gap_tolerance,
    )


def _point_text(point: EdgePoint) -> str:
    return "(" + ", ".join(f"{value:.6f}" for value in point) + ")"


def render_edge_soc_conic_gap_report(result: EdgeSOCConicGapResult) -> str:
    coeffs = ", ".join(f"{value:.3f}" for value in result.objective_coefficients)
    lines = [
        "# Edge SOC Conic Support Gap",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `edge_soc_conic_support_gap`",
        "- limitation: `not a full network SOCP solve`",
        "",
        "## Summary",
        "",
        f"- box_count: `{result.box_count}`",
        f"- support_box_index: `{result.support_box_index}`",
        f"- coefficients_cii_cjj_cij_sij: `({coeffs})`",
        f"- conic_support_lower_bound: `{result.conic_support_lower_bound:.6e}`",
        f"- initial_lp_minimum: `{result.initial_lp_minimum:.6e}`",
        f"- strengthened_lp_minimum: `{result.strengthened_lp_minimum:.6e}`",
        f"- initial_gap: `{result.initial_gap:.6e}`",
        f"- strengthened_gap: `{result.strengthened_gap:.6e}`",
        f"- gap_reduction: `{result.gap_reduction:.6e}`",
        f"- support_objective: `{result.support_objective:.6e}`",
        f"- support_residual: `{result.support_residual:.6e}`",
        f"- support_point: `{_point_text(result.support_point)}`",
        "",
        "## Interpretation",
        "",
        "The diagnostic objective is the negative of an Edge-SOC support cut.",
        "All true Edge-SOC points therefore have objective at least zero, and",
        "the listed support point certifies this local conic lower bound is",
        "attainable inside a case54 leaf-edge box. PASS means the strengthened",
        "finite LP surrogate nearly reaches that local conic support bound.",
    ]
    return "\n".join(lines) + "\n"
