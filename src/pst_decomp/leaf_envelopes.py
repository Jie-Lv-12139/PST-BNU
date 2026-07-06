from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

from .spatial_tree import (
    SpatialTreeCertificate,
    SpatialTreeLeaf,
    build_case54_spatial_tree_coverage_probe,
)


@dataclass(frozen=True)
class LeafEnvelopeIssue:
    leaf_id: int
    variable: str
    message: str


@dataclass(frozen=True)
class LeafEnvelopeCertificate:
    status: str
    valid_leaf_count: int
    invalid_leaf_count: int
    valid_branch_box_count: int
    min_angle: float | None
    max_angle: float | None
    issues: tuple[LeafEnvelopeIssue, ...]


@dataclass(frozen=True)
class LeafEnvelopeProbe:
    coverage_certificate: SpatialTreeCertificate
    envelope_certificate: LeafEnvelopeCertificate


def _is_finite_interval(bounds: tuple[float, float]) -> bool:
    lo, hi = bounds
    return math.isfinite(lo) and math.isfinite(hi) and lo <= hi


def _branch_ids(bounds: dict[str, tuple[float, float]]) -> tuple[str, ...]:
    ids = []
    for name in bounds:
        if name.startswith("cij_"):
            ids.append(name.removeprefix("cij_"))
    return tuple(sorted(ids))


def _angle_range(
    c_bounds: tuple[float, float],
    s_bounds: tuple[float, float],
) -> tuple[float, float]:
    c_lo, c_hi = c_bounds
    s_lo, s_hi = s_bounds
    angles = (
        math.atan2(s_lo, c_lo),
        math.atan2(s_lo, c_hi),
        math.atan2(s_hi, c_lo),
        math.atan2(s_hi, c_hi),
    )
    return min(angles), max(angles)


def _certify_leaf(
    leaf: SpatialTreeLeaf,
) -> tuple[int, tuple[float, ...], tuple[LeafEnvelopeIssue, ...]]:
    issues: list[LeafEnvelopeIssue] = []
    angles: list[float] = []
    valid_boxes = 0
    ids = _branch_ids(leaf.bounds)
    if not ids:
        issues.append(LeafEnvelopeIssue(leaf.leaf_id, "cij_*", "missing cij bounds"))
    for branch_id in ids:
        c_name = f"cij_{branch_id}"
        s_name = f"sij_{branch_id}"
        if s_name not in leaf.bounds:
            issues.append(LeafEnvelopeIssue(leaf.leaf_id, s_name, f"missing {s_name}"))
            continue
        c_bounds = leaf.bounds[c_name]
        s_bounds = leaf.bounds[s_name]
        if not _is_finite_interval(c_bounds):
            issues.append(LeafEnvelopeIssue(leaf.leaf_id, c_name, "invalid c interval"))
            continue
        if not _is_finite_interval(s_bounds):
            issues.append(LeafEnvelopeIssue(leaf.leaf_id, s_name, "invalid s interval"))
            continue
        if c_bounds[0] <= 0.0:
            issues.append(LeafEnvelopeIssue(leaf.leaf_id, c_name, "c lower bound must be positive"))
            continue
        lo_angle, hi_angle = _angle_range(c_bounds, s_bounds)
        if not math.isfinite(lo_angle) or not math.isfinite(hi_angle):
            issues.append(LeafEnvelopeIssue(leaf.leaf_id, c_name, "nonfinite atan2 angle range"))
            continue
        angles.extend([lo_angle, hi_angle])
        valid_boxes += 1
    return valid_boxes, tuple(angles), tuple(issues)


def certify_leaf_envelope_inputs(
    leaves: tuple[SpatialTreeLeaf, ...],
) -> LeafEnvelopeCertificate:
    issues: list[LeafEnvelopeIssue] = []
    all_angles: list[float] = []
    valid_leaf_count = 0
    valid_branch_box_count = 0
    for leaf in leaves:
        boxes, angles, leaf_issues = _certify_leaf(leaf)
        issues.extend(leaf_issues)
        all_angles.extend(angles)
        valid_branch_box_count += boxes
        if boxes > 0 and not leaf_issues:
            valid_leaf_count += 1
    invalid_leaf_count = len(leaves) - valid_leaf_count
    status = "PASS" if leaves and not issues and valid_branch_box_count > 0 else "FAIL"
    return LeafEnvelopeCertificate(
        status=status,
        valid_leaf_count=valid_leaf_count,
        invalid_leaf_count=invalid_leaf_count,
        valid_branch_box_count=valid_branch_box_count,
        min_angle=min(all_angles) if all_angles else None,
        max_angle=max(all_angles) if all_angles else None,
        issues=tuple(issues),
    )


def build_case54_leaf_envelope_probe(data_dir: str | Path) -> LeafEnvelopeProbe:
    coverage = build_case54_spatial_tree_coverage_probe(data_dir)
    envelope = certify_leaf_envelope_inputs(coverage.leaves)
    return LeafEnvelopeProbe(coverage.certificate, envelope)


def render_leaf_envelope_report(probe: LeafEnvelopeProbe) -> str:
    cert = probe.envelope_certificate
    lines = [
        "# Leaf Envelope Validity",
        "",
        f"Status: {cert.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `leaf_constant_bounds_for_at_ec_updates`",
        "- limitation: `not an AT/EC cut implementation`",
        "",
        "## Certificate",
        "",
        f"- coverage_status: `{probe.coverage_certificate.status}`",
        f"- valid_leaf_count: `{cert.valid_leaf_count}`",
        f"- invalid_leaf_count: `{cert.invalid_leaf_count}`",
        f"- valid_branch_box_count: `{cert.valid_branch_box_count}`",
        f"- min_angle: `{cert.min_angle}`",
        f"- max_angle: `{cert.max_angle}`",
        f"- issue_count: `{len(cert.issues)}`",
        "",
        "## Interpretation",
        "",
        "The probe checks that spatial leaves use constant paired `cij` and",
        "`sij` bounds with positive `cij` lower bounds, so arctangent-envelope",
        "and edge-cut data can later be recomputed on leaf boxes. This is not",
        "an AT/EC cut implementation and not a SOCP node-relaxation proof.",
    ]
    if cert.issues:
        lines.extend(["", "## Issues", ""])
        for issue in cert.issues:
            lines.append(f"- leaf `{issue.leaf_id}` `{issue.variable}`: {issue.message}")
    return "\n".join(lines) + "\n"
