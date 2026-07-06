from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from pathlib import Path

from .edge_soc import edge_soc_residual, separate_edge_soc_point
from .edge_soc_lp import _case54_edge_boxes
from .leaf_cut_pool import LinearCutDescriptor, build_case54_leaf_cut_pool


Point = tuple[float, ...]
LinearRow = tuple[tuple[float, ...], float]


@dataclass(frozen=True)
class LeafCutPoolLPAttachmentResult:
    status: str
    box_count: int
    edge_descriptor_count: int
    unattached_lp_vertex_count: int
    attached_lp_vertex_count: int
    objective_coefficients: tuple[float, float, float, float]
    conic_support_lower_bound: float
    unattached_minimum: float
    attached_minimum: float
    unattached_gap: float
    attached_gap: float
    bound_improvement: float
    max_attached_soc_residual: float
    attached_violating_vertex_count: int


def _clean(value: float) -> float:
    return 0.0 if abs(value) < 1e-9 else float(value)


def _solve_square(
    matrix: tuple[tuple[float, ...], ...],
    rhs: tuple[float, ...],
) -> Point | None:
    size = len(rhs)
    aug = [list(row) + [rhs[idx]] for idx, row in enumerate(matrix)]
    for col in range(size):
        pivot = max(range(col, size), key=lambda row: abs(aug[row][col]))
        if abs(aug[pivot][col]) < 1e-10:
            return None
        aug[col], aug[pivot] = aug[pivot], aug[col]
        scale = aug[col][col]
        for item in range(col, size + 1):
            aug[col][item] /= scale
        for row in range(size):
            if row == col:
                continue
            factor = aug[row][col]
            for item in range(col, size + 1):
                aug[row][item] -= factor * aug[col][item]
    return tuple(_clean(aug[idx][size]) for idx in range(size))


def _descriptor_row(
    variable_order: tuple[str, ...],
    cut: LinearCutDescriptor,
) -> LinearRow:
    if cut.sense != "<=":
        raise ValueError(f"unsupported cut sense: {cut.sense}")
    indexes = {name: idx for idx, name in enumerate(variable_order)}
    row = [0.0 for _name in variable_order]
    for name, coef in cut.coefficients:
        if name not in indexes:
            raise ValueError(f"cut variable {name} is not in LP variable order")
        row[indexes[name]] += coef
    return tuple(row), cut.rhs


def _constraints(
    variable_order: tuple[str, ...],
    bounds: tuple[tuple[float, float], ...],
    cuts: tuple[LinearCutDescriptor, ...],
    tolerance: float,
) -> tuple[LinearRow, ...]:
    if len(variable_order) != len(bounds):
        raise ValueError("variable_order and bounds must have the same length")
    rows: tuple[LinearRow, ...] = ()
    for idx, (lo, hi) in enumerate(bounds):
        if lo > hi:
            raise ValueError("LP bounds must be ordered")
        upper = [0.0 for _name in variable_order]
        upper[idx] = 1.0
        lower = [0.0 for _name in variable_order]
        lower[idx] = -1.0
        rows = rows + ((tuple(upper), hi), (tuple(lower), -lo))
    for cut in cuts:
        row, rhs = _descriptor_row(variable_order, cut)
        rows = rows + ((row, rhs),)
    return rows


def _is_feasible(
    point: Point,
    constraints: tuple[LinearRow, ...],
    tolerance: float,
) -> bool:
    return all(
        sum(coef * value for coef, value in zip(row, point)) <= rhs + tolerance
        for row, rhs in constraints
    )


def enumerate_descriptor_lp_vertices(
    variable_order: tuple[str, ...],
    bounds: tuple[tuple[float, float], ...],
    cuts: tuple[LinearCutDescriptor, ...],
    *,
    tolerance: float = 1e-8,
) -> tuple[Point, ...]:
    constraints = _constraints(variable_order, bounds, cuts, tolerance)
    vertices: list[Point] = []
    seen: set[Point] = set()
    dimension = len(variable_order)
    for active in combinations(range(len(constraints)), dimension):
        matrix = tuple(constraints[idx][0] for idx in active)
        rhs = tuple(constraints[idx][1] for idx in active)
        point = _solve_square(matrix, rhs)
        if point is None or not _is_feasible(point, constraints, tolerance):
            continue
        key = tuple(round(value, 9) for value in point)
        if key in seen:
            continue
        seen.add(key)
        vertices.append(tuple(float(value) for value in key))
    return tuple(sorted(vertices))


def _edge_descriptors(data_dir: str | Path) -> tuple[LinearCutDescriptor, ...]:
    pool = build_case54_leaf_cut_pool(data_dir)
    return tuple(cut for cut in pool.cuts if cut.kind == "EDGE_SOC_SUPPORT")


def _objective(point: Point, coefficients: tuple[float, float, float, float]) -> float:
    return float(sum(coef * value for coef, value in zip(coefficients, point)))


def _diagnostic_objective(
    vertices: tuple[Point, ...],
    tolerance: float,
) -> tuple[float, float, float, float]:
    if not vertices:
        raise ValueError("cannot build diagnostic objective without LP vertices")
    worst = max(vertices, key=lambda point: edge_soc_residual(*point))
    cut = separate_edge_soc_point(*worst, tolerance=tolerance)
    if cut is None:
        raise ValueError("cannot build objective from SOC-feasible vertices")
    return (-cut.coef_cii, -cut.coef_cjj, -cut.coef_cij, -cut.coef_sij)


def _vertices(
    boxes: tuple[tuple[tuple[float, float], ...], ...],
    cuts: tuple[LinearCutDescriptor, ...],
    tolerance: float,
) -> tuple[Point, ...]:
    variable_order = ("cii", "cjj", "cij", "sij")
    vertices: tuple[Point, ...] = ()
    for bounds in boxes:
        vertices = vertices + enumerate_descriptor_lp_vertices(
            variable_order,
            bounds,
            cuts,
            tolerance=tolerance,
        )
    return vertices


@lru_cache(maxsize=4)
def _run_cached(data_dir: str, tolerance: float, gap_tolerance: float) -> LeafCutPoolLPAttachmentResult:
    boxes = _case54_edge_boxes(Path(data_dir))
    cuts = _edge_descriptors(Path(data_dir))
    unattached_vertices = _vertices(boxes, (), tolerance)
    attached_vertices = _vertices(boxes, cuts, tolerance)
    coefficients = _diagnostic_objective(unattached_vertices, tolerance)
    unattached_min = min(_objective(point, coefficients) for point in unattached_vertices)
    attached_min = min(_objective(point, coefficients) for point in attached_vertices)
    conic_bound = 0.0
    unattached_gap = max(0.0, conic_bound - unattached_min)
    attached_gap = max(0.0, conic_bound - attached_min)
    residuals = tuple(edge_soc_residual(*point) for point in attached_vertices)
    improvement = attached_min - unattached_min
    status = (
        "PASS"
        if cuts and attached_gap <= gap_tolerance and improvement > tolerance
        else "FAIL"
    )
    return LeafCutPoolLPAttachmentResult(
        status=status,
        box_count=len(boxes),
        edge_descriptor_count=len(cuts),
        unattached_lp_vertex_count=len(unattached_vertices),
        attached_lp_vertex_count=len(attached_vertices),
        objective_coefficients=coefficients,
        conic_support_lower_bound=conic_bound,
        unattached_minimum=unattached_min,
        attached_minimum=attached_min,
        unattached_gap=unattached_gap,
        attached_gap=attached_gap,
        bound_improvement=improvement,
        max_attached_soc_residual=max(residuals, default=0.0),
        attached_violating_vertex_count=sum(value > tolerance for value in residuals),
    )


def run_case54_leaf_cut_pool_lp_attachment(
    data_dir: str | Path,
    *,
    tolerance: float = 1e-8,
    gap_tolerance: float = 1e-6,
) -> LeafCutPoolLPAttachmentResult:
    return _run_cached(str(Path(data_dir)), tolerance, gap_tolerance)


def render_leaf_cut_pool_lp_attachment_report(result: LeafCutPoolLPAttachmentResult) -> str:
    coeffs = ", ".join(f"{value:.6f}" for value in result.objective_coefficients)
    lines = [
        "# Leaf Cut Pool LP Attachment",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `leaf_cut_pool_lp_attachment`",
        "- limitation: `not a full residual closure or solver callback test`",
        "",
        "## Metrics",
        "",
        f"- box_count: `{result.box_count}`",
        f"- edge_descriptor_count: `{result.edge_descriptor_count}`",
        f"- unattached_lp_vertex_count: `{result.unattached_lp_vertex_count}`",
        f"- attached_lp_vertex_count: `{result.attached_lp_vertex_count}`",
        f"- objective_coefficients: `({coeffs})`",
        f"- conic_support_lower_bound: `{result.conic_support_lower_bound:.6e}`",
        f"- unattached_minimum: `{result.unattached_minimum:.6e}`",
        f"- attached_minimum: `{result.attached_minimum:.6e}`",
        f"- unattached_gap: `{result.unattached_gap:.6e}`",
        f"- attached_gap: `{result.attached_gap:.6e}`",
        f"- bound_improvement: `{result.bound_improvement:.6e}`",
        f"- max_attached_soc_residual: `{result.max_attached_soc_residual:.6e}`",
        f"- attached_violating_vertex_count: `{result.attached_violating_vertex_count}`",
        "",
        "## Interpretation",
        "",
        "The exported Edge-SOC descriptors are loaded as LP rows through the generic",
        "descriptor adapter. They close this diagnostic support-bound gap to numerical",
        "tolerance, but residual-violating LP vertices remain, so this is not a full",
        "node-relaxation or callback proof.",
    ]
    return "\n".join(lines) + "\n"
