from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

from .at_envelopes import ATPlane, compute_at_planes
from .spatial_tree import SpatialTreeLeaf, build_case54_spatial_tree_coverage_probe


Point2D = tuple[float, float]
Bounds2D = tuple[tuple[float, float], tuple[float, float]]


@dataclass(frozen=True)
class ATEnvelopeAnalyticProbe:
    status: str
    leaf_count: int
    branch_box_count: int
    plane_count: int
    candidate_count: int
    max_candidates_per_plane: int
    max_upper_violation: float
    max_lower_violation: float


def _branch_ids(leaf: SpatialTreeLeaf) -> tuple[str, ...]:
    return tuple(
        sorted(
            name.removeprefix("cij_")
            for name in leaf.bounds
            if name.startswith("cij_")
            and f"sij_{name.removeprefix('cij_')}" in leaf.bounds
        )
    )


def _add_if_inside(
    points: set[Point2D],
    c_value: float,
    s_value: float,
    bounds: Bounds2D,
) -> None:
    (c_lo, c_hi), (s_lo, s_hi) = bounds
    if c_lo - 1e-10 <= c_value <= c_hi + 1e-10 and s_lo - 1e-10 <= s_value <= s_hi + 1e-10:
        points.add((round(float(c_value), 12), round(float(s_value), 12)))


def _edge_s_candidates(
    points: set[Point2D],
    plane: ATPlane,
    bounds: Bounds2D,
) -> None:
    (c_lo, c_hi), _s_bounds = bounds
    if plane.beta <= 1e-14:
        return
    for c_value in (c_lo, c_hi):
        root_sq = c_value / plane.beta - c_value * c_value
        if root_sq < -1e-12:
            continue
        root = math.sqrt(max(0.0, root_sq))
        _add_if_inside(points, c_value, root, bounds)
        _add_if_inside(points, c_value, -root, bounds)


def _edge_c_candidates(
    points: set[Point2D],
    plane: ATPlane,
    bounds: Bounds2D,
) -> None:
    _c_bounds, (s_lo, s_hi) = bounds
    if abs(plane.alpha) <= 1e-14:
        return
    for s_value in (s_lo, s_hi):
        root_sq = -s_value / plane.alpha - s_value * s_value
        if root_sq < -1e-12:
            continue
        _add_if_inside(points, math.sqrt(max(0.0, root_sq)), s_value, bounds)


def _interior_candidate(
    points: set[Point2D],
    plane: ATPlane,
    bounds: Bounds2D,
) -> None:
    denom = plane.alpha * plane.alpha + plane.beta * plane.beta
    if denom <= 1e-14:
        return
    _add_if_inside(points, plane.beta / denom, -plane.alpha / denom, bounds)


def _candidate_points(plane: ATPlane, bounds: Bounds2D) -> tuple[Point2D, ...]:
    (c_lo, c_hi), (s_lo, s_hi) = bounds
    points: set[Point2D] = set()
    for c_value in (c_lo, c_hi):
        for s_value in (s_lo, s_hi):
            _add_if_inside(points, c_value, s_value, bounds)
    _edge_s_candidates(points, plane, bounds)
    _edge_c_candidates(points, plane, bounds)
    _interior_candidate(points, plane, bounds)
    return tuple(sorted(points))


def _atan_gap(plane: ATPlane, point: Point2D) -> float:
    c_value, s_value = point
    return math.atan2(s_value, c_value) - plane.value(c_value, s_value)


def build_case54_at_envelope_analytic_probe(
    data_dir: str | Path,
    *,
    tolerance: float = 1e-9,
) -> ATEnvelopeAnalyticProbe:
    tree = build_case54_spatial_tree_coverage_probe(data_dir)
    branch_boxes = 0
    plane_count = 0
    candidate_count = 0
    max_candidates = 0
    max_upper = 0.0
    max_lower = 0.0
    for leaf in tree.leaves:
        for branch_id in _branch_ids(leaf):
            branch_boxes += 1
            bounds = (
                leaf.bounds[f"cij_{branch_id}"],
                leaf.bounds[f"sij_{branch_id}"],
            )
            for plane in compute_at_planes(*bounds):
                plane_count += 1
                candidates = _candidate_points(plane, bounds)
                candidate_count += len(candidates)
                max_candidates = max(max_candidates, len(candidates))
                for point in candidates:
                    gap = _atan_gap(plane, point)
                    if plane.is_upper:
                        max_upper = max(max_upper, gap)
                    else:
                        max_lower = max(max_lower, -gap)
    status = "PASS" if max_upper <= tolerance and max_lower <= tolerance else "FAIL"
    return ATEnvelopeAnalyticProbe(
        status=status,
        leaf_count=len(tree.leaves),
        branch_box_count=branch_boxes,
        plane_count=plane_count,
        candidate_count=candidate_count,
        max_candidates_per_plane=max_candidates,
        max_upper_violation=max(0.0, max_upper),
        max_lower_violation=max(0.0, max_lower),
    )


def render_at_envelope_analytic_report(probe: ATEnvelopeAnalyticProbe) -> str:
    lines = [
        "# AT Envelope Analytic Candidate Audit",
        "",
        f"Status: {probe.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `analytic_arctangent_envelope_candidates`",
        "- limitation: `not a solver-backed AT/EC node cut`",
        "",
        "## Certificate",
        "",
        f"- leaf_count: `{probe.leaf_count}`",
        f"- branch_box_count: `{probe.branch_box_count}`",
        f"- plane_count: `{probe.plane_count}`",
        f"- candidate_count: `{probe.candidate_count}`",
        f"- max_candidates_per_plane: `{probe.max_candidates_per_plane}`",
        f"- max_upper_violation: `{probe.max_upper_violation:.3e}`",
        f"- max_lower_violation: `{probe.max_lower_violation:.3e}`",
        "",
        "## Interpretation",
        "",
        "For each local AT plane, this audit checks corners, edge stationary",
        "points, and the optional interior stationary point of atan2(s,c) minus",
        "the affine plane. PASS strengthens the AT evidence beyond sampled grids,",
        "but this is still not a solver-backed AT/EC node cut.",
    ]
    return "\n".join(lines) + "\n"
