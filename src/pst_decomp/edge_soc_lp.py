from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

from .edge_soc import EdgeSOCCut, edge_soc_residual
from .edge_soc_loop import EdgePoint, run_sampled_edge_soc_cut_loop
from .edge_soc_vertex import edge_soc_box_vertices
from .spatial_tree import SpatialTreeLeaf, build_case54_spatial_tree_coverage_probe


Bounds4D = tuple[tuple[float, float], tuple[float, float], tuple[float, float], tuple[float, float]]
LinearInequality = tuple[tuple[float, float, float, float], float]


@dataclass(frozen=True)
class EdgeSOCLPAuditProbe:
    status: str
    box_count: int
    original_vertex_count: int
    lp_vertex_count: int
    violating_lp_vertex_count: int
    cut_count: int
    max_original_vertex_residual: float
    max_lp_vertex_residual: float


def _solve_4x4(
    matrix: tuple[tuple[float, float, float, float], ...],
    rhs: tuple[float, float, float, float],
) -> EdgePoint | None:
    aug = [list(row) + [rhs[idx]] for idx, row in enumerate(matrix)]
    for col in range(4):
        pivot = max(range(col, 4), key=lambda row: abs(aug[row][col]))
        if abs(aug[pivot][col]) < 1e-10:
            return None
        aug[col], aug[pivot] = aug[pivot], aug[col]
        scale = aug[col][col]
        for item in range(col, 5):
            aug[col][item] /= scale
        for row in range(4):
            if row == col:
                continue
            factor = aug[row][col]
            for item in range(col, 5):
                aug[row][item] -= factor * aug[col][item]
    return tuple(_clean(aug[idx][4]) for idx in range(4))


def _clean(value: float) -> float:
    return 0.0 if abs(value) < 1e-9 else float(value)


def _constraints(
    bounds: Bounds4D,
    cuts: tuple[EdgeSOCCut, ...],
    tolerance: float,
) -> tuple[LinearInequality, ...]:
    constraints: list[LinearInequality] = []
    for idx, (lo, hi) in enumerate(bounds):
        upper = [0.0, 0.0, 0.0, 0.0]
        upper[idx] = 1.0
        constraints.append((tuple(upper), hi))
        lower = [0.0, 0.0, 0.0, 0.0]
        lower[idx] = -1.0
        constraints.append((tuple(lower), -lo))
    for cut in cuts:
        constraints.append(
            (
                (cut.coef_cii, cut.coef_cjj, cut.coef_cij, cut.coef_sij),
                cut.rhs + tolerance,
            )
        )
    return tuple(constraints)


def _is_feasible(
    point: EdgePoint,
    constraints: tuple[LinearInequality, ...],
    tolerance: float,
) -> bool:
    return all(
        sum(coef * value for coef, value in zip(row, point)) <= rhs + tolerance
        for row, rhs in constraints
    )


def enumerate_lp_vertices(
    bounds: Bounds4D,
    cuts: tuple[EdgeSOCCut, ...],
    *,
    tolerance: float = 1e-8,
) -> tuple[EdgePoint, ...]:
    constraints = _constraints(bounds, cuts, tolerance)
    vertices: list[EdgePoint] = []
    seen: set[tuple[float, float, float, float]] = set()
    for active in combinations(range(len(constraints)), 4):
        matrix = tuple(constraints[idx][0] for idx in active)
        rhs = tuple(constraints[idx][1] for idx in active)
        point = _solve_4x4(matrix, rhs)
        if point is None or not _is_feasible(point, constraints, tolerance):
            continue
        key = tuple(round(value, 9) for value in point)
        if key in seen:
            continue
        seen.add(key)
        vertices.append(tuple(float(value) for value in key))
    return tuple(sorted(vertices))


def _branch_ids(leaf: SpatialTreeLeaf) -> tuple[str, ...]:
    return tuple(
        sorted(
            name.removeprefix("cij_")
            for name in leaf.bounds
            if name.startswith("cij_")
            and f"sij_{name.removeprefix('cij_')}" in leaf.bounds
        )
    )


def _case54_edge_boxes(data_dir: str | Path) -> tuple[Bounds4D, ...]:
    tree = build_case54_spatial_tree_coverage_probe(data_dir)
    voltage_sq_bounds = (0.81, 1.21)
    boxes: tuple[Bounds4D, ...] = ()
    for leaf in tree.leaves:
        for branch_id in _branch_ids(leaf):
            boxes = boxes + (
                (
                    voltage_sq_bounds,
                    voltage_sq_bounds,
                    leaf.bounds[f"cij_{branch_id}"],
                    leaf.bounds[f"sij_{branch_id}"],
                ),
            )
    return boxes


def build_case54_edge_soc_lp_audit(
    data_dir: str | Path,
    *,
    tolerance: float = 1e-8,
) -> EdgeSOCLPAuditProbe:
    boxes = _case54_edge_boxes(data_dir)
    original_vertices: tuple[EdgePoint, ...] = ()
    for bounds in boxes:
        original_vertices = original_vertices + edge_soc_box_vertices(*bounds)
    loop = run_sampled_edge_soc_cut_loop(original_vertices)
    lp_vertices: tuple[EdgePoint, ...] = ()
    for bounds in boxes:
        lp_vertices = lp_vertices + enumerate_lp_vertices(
            bounds,
            loop.cuts,
            tolerance=tolerance,
        )
    original_residuals = tuple(edge_soc_residual(*point) for point in original_vertices)
    lp_residuals = tuple(edge_soc_residual(*point) for point in lp_vertices)
    violating = sum(1 for value in lp_residuals if value > tolerance)
    status = "PASS" if violating == 0 else "LIMIT"
    return EdgeSOCLPAuditProbe(
        status=status,
        box_count=len(boxes),
        original_vertex_count=len(original_vertices),
        lp_vertex_count=len(lp_vertices),
        violating_lp_vertex_count=violating,
        cut_count=loop.cut_count,
        max_original_vertex_residual=max(original_residuals, default=0.0),
        max_lp_vertex_residual=max(lp_residuals, default=0.0),
    )


def render_edge_soc_lp_audit_report(probe: EdgeSOCLPAuditProbe) -> str:
    lines = [
        "# Edge SOC LP Vertex Audit",
        "",
        f"Status: {probe.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `finite_lp_vertex_edge_soc_gap`",
        "- limitation: `not a full SOCP lower-bound proof`",
        "",
        "## Certificate",
        "",
        f"- box_count: `{probe.box_count}`",
        f"- original_vertex_count: `{probe.original_vertex_count}`",
        f"- lp_vertex_count: `{probe.lp_vertex_count}`",
        f"- violating_lp_vertex_count: `{probe.violating_lp_vertex_count}`",
        f"- cut_count: `{probe.cut_count}`",
        f"- max_original_vertex_residual: `{probe.max_original_vertex_residual:.3e}`",
        f"- max_lp_vertex_residual: `{probe.max_lp_vertex_residual:.3e}`",
        "",
        "## Interpretation",
        "",
        "The current Edge-SOC cut loop closes the original lifted box vertices,",
        "then this audit enumerates finite LP-relaxation vertices induced by",
        "the same box bounds and generated cuts. LIMIT means remaining LP",
        "vertices still have positive Edge-SOC residual. This quantifies the",
        "gap before a full solver-backed conic lower-bound proof.",
    ]
    return "\n".join(lines) + "\n"
