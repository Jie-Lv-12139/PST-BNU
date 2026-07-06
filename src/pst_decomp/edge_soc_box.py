from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .edge_soc import edge_soc_residual
from .edge_soc_loop import EdgePoint, EdgeSOCCutLoopResult, run_sampled_edge_soc_cut_loop
from .spatial_tree import SpatialTreeLeaf, build_case54_spatial_tree_coverage_probe


@dataclass(frozen=True)
class EdgeSOCBoxCutProbe:
    status: str
    box_count: int
    worst_point_count: int
    initial_violating_count: int
    final_uncut_worst_count: int
    cut_count: int
    max_box_residual: float
    loop_result: EdgeSOCCutLoopResult


def _largest_magnitude_endpoint(bounds: tuple[float, float]) -> float:
    lo, hi = bounds
    return lo if abs(lo) >= abs(hi) else hi


def edge_soc_box_worst_point(
    cii_bounds: tuple[float, float],
    cjj_bounds: tuple[float, float],
    cij_bounds: tuple[float, float],
    sij_bounds: tuple[float, float],
) -> EdgePoint:
    return (
        cii_bounds[0],
        cjj_bounds[0],
        _largest_magnitude_endpoint(cij_bounds),
        _largest_magnitude_endpoint(sij_bounds),
    )


def _branch_ids(leaf: SpatialTreeLeaf) -> tuple[str, ...]:
    return tuple(
        sorted(
            name.removeprefix("cij_")
            for name in leaf.bounds
            if name.startswith("cij_")
            and f"sij_{name.removeprefix('cij_')}" in leaf.bounds
        )
    )


def _case54_box_worst_points(data_dir: str | Path) -> tuple[EdgePoint, ...]:
    tree = build_case54_spatial_tree_coverage_probe(data_dir)
    voltage_sq_bounds = (0.81, 1.21)
    points: tuple[EdgePoint, ...] = ()
    for leaf in tree.leaves:
        for branch_id in _branch_ids(leaf):
            points = points + (
                edge_soc_box_worst_point(
                    voltage_sq_bounds,
                    voltage_sq_bounds,
                    leaf.bounds[f"cij_{branch_id}"],
                    leaf.bounds[f"sij_{branch_id}"],
                ),
            )
    return points


def build_case54_edge_soc_box_cut_probe(data_dir: str | Path) -> EdgeSOCBoxCutProbe:
    points = _case54_box_worst_points(data_dir)
    residuals = tuple(edge_soc_residual(*point) for point in points)
    loop = run_sampled_edge_soc_cut_loop(points)
    initial_violating = sum(1 for value in residuals if value > 1e-10)
    status = "PASS" if loop.final_uncut_violating_count == 0 else "LIMIT"
    return EdgeSOCBoxCutProbe(
        status,
        len(points),
        len(points),
        initial_violating,
        loop.final_uncut_violating_count,
        loop.cut_count,
        max(residuals, default=0.0),
        loop,
    )


def render_edge_soc_box_cut_report(probe: EdgeSOCBoxCutProbe) -> str:
    lines = [
        "# Edge SOC Box Cuts",
        "",
        f"Status: {probe.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `analytic_edge_soc_box_worst_points`",
        "- limitation: `not a solver-backed SOCP proof`",
        "",
        "## Certificate",
        "",
        f"- box_count: `{probe.box_count}`",
        f"- worst_point_count: `{probe.worst_point_count}`",
        f"- initial_violating_count: `{probe.initial_violating_count}`",
        f"- final_uncut_worst_count: `{probe.final_uncut_worst_count}`",
        f"- cut_count: `{probe.cut_count}`",
        f"- max_box_residual: `{probe.max_box_residual:.3e}`",
        "",
        "## Interpretation",
        "",
        "For positive voltage-square bounds, the Edge-SOC residual over a box",
        "is maximized by the lowest `cii/cjj` values and the largest-magnitude",
        "`cij/sij` endpoints. This report closes those analytic representative",
        "worst points with the current cut loop. It is not a solver-backed SOCP",
        "proof or a full node lower-bound relaxation.",
    ]
    return "\n".join(lines) + "\n"

