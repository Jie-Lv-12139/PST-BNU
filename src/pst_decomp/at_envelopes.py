from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

from .spatial_tree import SpatialTreeLeaf, build_case54_spatial_tree_coverage_probe


@dataclass(frozen=True)
class ATPlane:
    alpha: float
    beta: float
    gamma: float
    is_upper: bool

    def value(self, c_value: float, s_value: float) -> float:
        return self.gamma + self.alpha * c_value + self.beta * s_value


@dataclass(frozen=True)
class ATEnvelopeCertificate:
    status: str
    plane_count: int
    sample_count: int
    max_upper_violation: float
    max_lower_violation: float


@dataclass(frozen=True)
class ATEnvelopeProbe:
    status: str
    leaf_count: int
    branch_box_count: int
    plane_count: int
    certificate: ATEnvelopeCertificate


def _solve_3x3(rows: tuple[tuple[float, float, float, float], ...]) -> tuple[float, float, float]:
    matrix = [[row[0], row[1], row[2], row[3]] for row in rows]
    for col in range(3):
        pivot = max(range(col, 3), key=lambda idx: abs(matrix[idx][col]))
        if abs(matrix[pivot][col]) < 1e-12:
            raise ValueError("degenerate AT plane points")
        matrix[col], matrix[pivot] = matrix[pivot], matrix[col]
        scale = matrix[col][col]
        for pos in range(col, 4):
            matrix[col][pos] /= scale
        for row in range(3):
            if row == col:
                continue
            factor = matrix[row][col]
            for pos in range(col, 4):
                matrix[row][pos] -= factor * matrix[col][pos]
    return matrix[0][3], matrix[1][3], matrix[2][3]


def _plane_from_points(
    first: tuple[float, float, float],
    second: tuple[float, float, float],
    third: tuple[float, float, float],
    *,
    is_upper: bool,
) -> ATPlane:
    gamma, alpha, beta = _solve_3x3((
        (1.0, first[0], first[1], first[2]),
        (1.0, second[0], second[1], second[2]),
        (1.0, third[0], third[1], third[2]),
    ))
    return ATPlane(alpha, beta, gamma, is_upper)


def _grid(lo: float, hi: float, samples: int) -> tuple[float, ...]:
    if samples <= 1:
        return (lo,)
    step = (hi - lo) / (samples - 1)
    return tuple(lo + idx * step for idx in range(samples))


def _shift_plane(
    plane: ATPlane,
    c_bounds: tuple[float, float],
    s_bounds: tuple[float, float],
    *,
    samples: int = 101,
    safety_margin: float = 1e-4,
) -> ATPlane:
    c_values = _grid(c_bounds[0], c_bounds[1], samples)
    s_values = _grid(s_bounds[0], s_bounds[1], samples)
    if plane.is_upper:
        gap = max(
            math.atan2(s_val, c_val) - plane.value(c_val, s_val)
            for c_val in c_values
            for s_val in s_values
        )
        return ATPlane(plane.alpha, plane.beta, plane.gamma + max(0.0, gap) + safety_margin, True)
    gap = min(
        math.atan2(s_val, c_val) - plane.value(c_val, s_val)
        for c_val in c_values
        for s_val in s_values
    )
    return ATPlane(plane.alpha, plane.beta, plane.gamma + min(0.0, gap) - safety_margin, False)


def compute_at_planes(
    c_bounds: tuple[float, float],
    s_bounds: tuple[float, float],
) -> tuple[ATPlane, ...]:
    c_lo, c_hi = c_bounds
    s_lo, s_hi = s_bounds
    if c_lo <= 0.0 or c_lo > c_hi or s_lo > s_hi:
        raise ValueError("AT envelopes require positive c lower bound and ordered bounds")
    if c_hi - c_lo <= 1e-12 or s_hi - s_lo <= 1e-12:
        angles = tuple(
            math.atan2(s_value, c_value)
            for c_value in (c_lo, c_hi)
            for s_value in (s_lo, s_hi)
        )
        return (
            ATPlane(0.0, 0.0, max(angles) + 1e-8, True),
            ATPlane(0.0, 0.0, min(angles) - 1e-8, False),
        )
    z1 = (c_lo, s_hi, math.atan2(s_hi, c_lo))
    z2 = (c_hi, s_hi, math.atan2(s_hi, c_hi))
    z3 = (c_hi, s_lo, math.atan2(s_lo, c_hi))
    z4 = (c_lo, s_lo, math.atan2(s_lo, c_lo))
    base = (
        _plane_from_points(z1, z2, z3, is_upper=True),
        _plane_from_points(z1, z3, z4, is_upper=True),
        _plane_from_points(z1, z2, z4, is_upper=False),
        _plane_from_points(z2, z3, z4, is_upper=False),
    )
    return tuple(_shift_plane(plane, c_bounds, s_bounds) for plane in base)


def validate_at_planes(
    planes: tuple[ATPlane, ...],
    c_bounds: tuple[float, float],
    s_bounds: tuple[float, float],
    *,
    samples: int = 15,
    tolerance: float = 1e-9,
) -> ATEnvelopeCertificate:
    upper_violation = 0.0
    lower_violation = 0.0
    sample_count = 0
    for c_value in _grid(c_bounds[0], c_bounds[1], samples):
        for s_value in _grid(s_bounds[0], s_bounds[1], samples):
            theta = math.atan2(s_value, c_value)
            sample_count += 1
            for plane in planes:
                if plane.is_upper:
                    upper_violation = max(upper_violation, theta - plane.value(c_value, s_value))
                else:
                    lower_violation = max(lower_violation, plane.value(c_value, s_value) - theta)
    status = "PASS" if (
        upper_violation <= tolerance
        and lower_violation <= tolerance
        and sum(1 for plane in planes if plane.is_upper) >= 1
        and sum(1 for plane in planes if not plane.is_upper) >= 1
    ) else "FAIL"
    return ATEnvelopeCertificate(
        status=status,
        plane_count=len(planes),
        sample_count=sample_count,
        max_upper_violation=float(max(0.0, upper_violation)),
        max_lower_violation=float(max(0.0, lower_violation)),
    )


def _branch_ids(leaf: SpatialTreeLeaf) -> tuple[str, ...]:
    ids = []
    for name in leaf.bounds:
        if name.startswith("cij_") and f"sij_{name.removeprefix('cij_')}" in leaf.bounds:
            ids.append(name.removeprefix("cij_"))
    return tuple(sorted(ids))


def build_case54_at_envelope_probe(data_dir: str | Path) -> ATEnvelopeProbe:
    tree = build_case54_spatial_tree_coverage_probe(data_dir)
    plane_count = 0
    branch_boxes = 0
    upper = 0.0
    lower = 0.0
    samples = 0
    status = "PASS"
    for leaf in tree.leaves:
        for branch_id in _branch_ids(leaf):
            c_bounds = leaf.bounds[f"cij_{branch_id}"]
            s_bounds = leaf.bounds[f"sij_{branch_id}"]
            planes = compute_at_planes(c_bounds, s_bounds)
            cert = validate_at_planes(planes, c_bounds, s_bounds)
            branch_boxes += 1
            plane_count += cert.plane_count
            samples += cert.sample_count
            upper = max(upper, cert.max_upper_violation)
            lower = max(lower, cert.max_lower_violation)
            if cert.status != "PASS":
                status = "FAIL"
    cert = ATEnvelopeCertificate(status, plane_count, samples, upper, lower)
    return ATEnvelopeProbe(status, len(tree.leaves), branch_boxes, plane_count, cert)


def render_at_envelope_report(probe: ATEnvelopeProbe) -> str:
    cert = probe.certificate
    lines = [
        "# AT Envelope Sampling",
        "",
        f"Status: {probe.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `sampled_arctangent_envelope_planes`",
        "- limitation: `not a SOCP node-relaxation proof`",
        "",
        "## Certificate",
        "",
        f"- leaf_count: `{probe.leaf_count}`",
        f"- branch_box_count: `{probe.branch_box_count}`",
        f"- plane_count: `{probe.plane_count}`",
        f"- sample_count: `{cert.sample_count}`",
        f"- max_upper_violation: `{cert.max_upper_violation:.3e}`",
        f"- max_lower_violation: `{cert.max_lower_violation:.3e}`",
        "",
        "## Interpretation",
        "",
        "The probe generates local upper and lower arctangent-envelope planes",
        "for certified spatial leaf boxes and validates them on sampled grids.",
        "This is not a SOCP node-relaxation proof and not a dual lower-bound",
        "cut; it is numerical evidence for the local AT envelope construction.",
    ]
    return "\n".join(lines) + "\n"
