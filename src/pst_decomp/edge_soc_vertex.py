from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .edge_soc import edge_soc_residual
from .edge_soc_loop import EdgePoint, EdgeSOCCutLoopResult, run_sampled_edge_soc_cut_loop
from .spatial_tree import SpatialTreeLeaf, build_case54_spatial_tree_coverage_probe


@dataclass(frozen=True)
class EdgeSOCVertexCoverageProbe:
    status: str
    box_count: int
    vertex_count: int
    initial_violating_count: int
    final_uncut_vertex_count: int
    cut_count: int
    max_vertex_residual: float
    loop_result: EdgeSOCCutLoopResult


def edge_soc_box_vertices(
    cii_bounds: tuple[float, float],
    cjj_bounds: tuple[float, float],
    cij_bounds: tuple[float, float],
    sij_bounds: tuple[float, float],
) -> tuple[EdgePoint, ...]:
    return tuple(
        (cii, cjj, cij, sij)
        for cii in cii_bounds
        for cjj in cjj_bounds
        for cij in cij_bounds
        for sij in sij_bounds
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


def _case54_vertex_points(data_dir: str | Path) -> tuple[int, tuple[EdgePoint, ...]]:
    tree = build_case54_spatial_tree_coverage_probe(data_dir)
    voltage_sq_bounds = (0.81, 1.21)
    box_count = 0
    vertices: tuple[EdgePoint, ...] = ()
    for leaf in tree.leaves:
        for branch_id in _branch_ids(leaf):
            box_count += 1
            vertices = vertices + edge_soc_box_vertices(
                voltage_sq_bounds,
                voltage_sq_bounds,
                leaf.bounds[f"cij_{branch_id}"],
                leaf.bounds[f"sij_{branch_id}"],
            )
    return box_count, vertices


def build_case54_edge_soc_vertex_coverage_probe(
    data_dir: str | Path,
) -> EdgeSOCVertexCoverageProbe:
    box_count, vertices = _case54_vertex_points(data_dir)
    residuals = tuple(edge_soc_residual(*point) for point in vertices)
    loop = run_sampled_edge_soc_cut_loop(vertices)
    initial_violating = sum(1 for value in residuals if value > 1e-10)
    status = "PASS" if loop.final_uncut_violating_count == 0 else "LIMIT"
    return EdgeSOCVertexCoverageProbe(
        status,
        box_count,
        len(vertices),
        initial_violating,
        loop.final_uncut_violating_count,
        loop.cut_count,
        max(residuals, default=0.0),
        loop,
    )


def render_edge_soc_vertex_coverage_report(probe: EdgeSOCVertexCoverageProbe) -> str:
    lines = [
        "# Edge SOC Vertex Coverage",
        "",
        f"Status: {probe.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `finite_edge_soc_leaf_box_vertices`",
        "- limitation: `not a solver-backed SOCP proof`",
        "",
        "## Certificate",
        "",
        f"- box_count: `{probe.box_count}`",
        f"- vertex_count: `{probe.vertex_count}`",
        f"- initial_violating_count: `{probe.initial_violating_count}`",
        f"- final_uncut_vertex_count: `{probe.final_uncut_vertex_count}`",
        f"- cut_count: `{probe.cut_count}`",
        f"- max_vertex_residual: `{probe.max_vertex_residual:.3e}`",
        "",
        "## Interpretation",
        "",
        "Each certified leaf-edge lifted box contributes all endpoint vertices.",
        "The current Edge-SOC cut loop is run on this finite vertex cloud.",
        "PASS means no SOC-violating vertex remains uncut. This is not a",
        "solver-backed SOCP proof or a full node lower-bound certificate.",
    ]
    return "\n".join(lines) + "\n"

