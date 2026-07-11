from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

from .socp_diagnostics import build_case54_socp_diagnostics


Bounds = dict[str, tuple[float, float]]


@dataclass(frozen=True)
class SpatialBranchPoint:
    branch_id: int
    c_value: float
    s_value: float
    theta_value: float


@dataclass(frozen=True)
class SpatialBranchDecision:
    branch_id: int
    variable: str
    split_value: float
    angle_residual: float
    c_margin: float
    s_margin: float


@dataclass(frozen=True)
class SpatialBranchingProbe:
    status: str
    point_count: int
    decision: SpatialBranchDecision | None
    left_bounds: Bounds
    right_bounds: Bounds


def _angle_residual(point: SpatialBranchPoint) -> float:
    if abs(point.c_value) < 1e-10:
        return 0.0
    raw = point.theta_value - math.atan2(point.s_value, point.c_value)
    return abs(math.atan2(math.sin(raw), math.cos(raw)))


def _margin(value: float, bounds: tuple[float, float]) -> float:
    lo, hi = bounds
    return min(value - lo, hi - value)


def _default_bounds(variable: str) -> tuple[float, float]:
    return (0.0, 1.0) if variable.startswith("cij_") else (-0.5, 0.5)


def select_spatial_branch(
    points: tuple[SpatialBranchPoint, ...],
    bounds: Bounds,
    angle_tolerance: float,
) -> SpatialBranchDecision | None:
    candidates = tuple(
        (point, _angle_residual(point))
        for point in points
        if _angle_residual(point) > angle_tolerance
    )
    if not candidates:
        return None

    point, residual = max(candidates, key=lambda item: (item[1], -item[0].branch_id))
    c_name = f"cij_{point.branch_id}"
    s_name = f"sij_{point.branch_id}"
    c_bounds = bounds.get(c_name, _default_bounds(c_name))
    s_bounds = bounds.get(s_name, _default_bounds(s_name))
    c_margin = _margin(point.c_value, c_bounds)
    s_margin = _margin(point.s_value, s_bounds)
    if c_margin >= s_margin:
        return SpatialBranchDecision(
            point.branch_id,
            c_name,
            0.5 * (c_bounds[0] + c_bounds[1]),
            float(residual),
            float(c_margin),
            float(s_margin),
        )
    return SpatialBranchDecision(
        point.branch_id,
        s_name,
        0.5 * (s_bounds[0] + s_bounds[1]),
        float(residual),
        float(c_margin),
        float(s_margin),
    )


def split_spatial_bounds(
    bounds: Bounds,
    decision: SpatialBranchDecision,
) -> tuple[Bounds, Bounds]:
    old_lo, old_hi = bounds.get(decision.variable, _default_bounds(decision.variable))
    split = decision.split_value
    left = dict(bounds)
    right = dict(bounds)
    left[decision.variable] = (old_lo, min(old_hi, split))
    right[decision.variable] = (max(old_lo, split), old_hi)
    return left, right


def build_case54_spatial_branching_probe(data_dir: str | Path) -> SpatialBranchingProbe:
    diagnostics = build_case54_socp_diagnostics(data_dir)
    points: list[SpatialBranchPoint] = []
    bounds: Bounds = {}
    for idx, row in enumerate(diagnostics.rows[:5], start=1):
        offset = 0.01 * idx
        points.append(
            SpatialBranchPoint(
                branch_id=idx,
                c_value=row.cij,
                s_value=row.sij,
                theta_value=row.atan_angle + offset,
            )
        )
        bounds[f"cij_{idx}"] = (row.cij - 0.25, row.cij + 0.25)
        bounds[f"sij_{idx}"] = (row.sij - 0.35, row.sij + 0.35)
    decision = select_spatial_branch(tuple(points), bounds, 1e-4)
    if decision is None:
        return SpatialBranchingProbe("FAIL", len(points), None, {}, {})
    left, right = split_spatial_bounds(bounds, decision)
    status = "PASS" if (
        left[decision.variable][0] <= decision.split_value <= left[decision.variable][1]
        and right[decision.variable][0] <= decision.split_value <= right[decision.variable][1]
    ) else "FAIL"
    return SpatialBranchingProbe(status, len(points), decision, left, right)


def render_spatial_branching_report(probe: SpatialBranchingProbe) -> str:
    decision = probe.decision
    lines = [
        "# Spatial Branching Probe",
        "",
        f"Status: {probe.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `kocuk_spatial_branch_rule_kernel`",
        "- limitation: `not a solver-backed branch-and-cut proof`",
        "",
        "## Decision",
        "",
        f"- point_count: `{probe.point_count}`",
    ]
    if decision is None:
        lines.append("- decision: `None`")
    else:
        lines.extend([
            f"- branch_id: `{decision.branch_id}`",
            f"- variable: `{decision.variable}`",
            f"- split_value: `{decision.split_value:.10f}`",
            f"- angle_residual: `{decision.angle_residual:.3e}`",
            f"- c_margin: `{decision.c_margin:.3e}`",
            f"- s_margin: `{decision.s_margin:.3e}`",
        ])
    lines.extend([
        "",
        "## Interpretation",
        "",
        "This probe exercises the Kocuk-style spatial branching kernel: choose",
        "the largest arctangent residual, then split the wider interior margin",
        "between `c_ij` and `s_ij`. It is not a solver-backed branch-and-cut",
        "proof because no SOCP node relaxation or lower-bound dual cut is solved.",
    ])
    return "\n".join(lines) + "\n"
