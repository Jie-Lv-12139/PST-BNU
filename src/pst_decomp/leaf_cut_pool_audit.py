from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

from .at_envelope_analytic import _candidate_points
from .at_envelopes import compute_at_planes
from .edge_soc import _rank_one_edge_points
from .leaf_cut_pool import LinearCutDescriptor, build_case54_leaf_cut_pool
from .spatial_tree import build_case54_spatial_tree_coverage_probe


@dataclass(frozen=True)
class LeafCutPoolDescriptorAudit:
    status: str
    total_cut_count: int
    at_cut_count: int
    edge_soc_cut_count: int
    checked_at_point_count: int
    checked_edge_soc_point_count: int
    max_at_lhs_minus_rhs: float
    max_edge_soc_lhs_minus_rhs: float
    sense_violation_count: int


def _lhs_minus_rhs(
    cut: LinearCutDescriptor,
    values: dict[str, float],
) -> float:
    lhs = sum(coef * values[name] for name, coef in cut.coefficients)
    return float(lhs - cut.rhs)


def _parse_at_scope(scope: str) -> tuple[int, str, int]:
    parts = scope.split(":")
    if len(parts) != 6 or parts[0] != "leaf" or parts[2] != "branch" or parts[4] != "plane":
        raise ValueError(f"unexpected AT cut scope: {scope}")
    return int(parts[1]), parts[3], int(parts[5])


def _audit_at_cuts(
    data_dir: str | Path,
    cuts: tuple[LinearCutDescriptor, ...],
) -> tuple[int, float]:
    tree = build_case54_spatial_tree_coverage_probe(data_dir)
    leaves = {leaf.leaf_id: leaf for leaf in tree.leaves}
    checked = 0
    max_lhs = 0.0
    for cut in cuts:
        leaf_id, branch_id, plane_index = _parse_at_scope(cut.scope)
        leaf = leaves[leaf_id]
        bounds = (
            leaf.bounds[f"cij_{branch_id}"],
            leaf.bounds[f"sij_{branch_id}"],
        )
        plane = compute_at_planes(*bounds)[plane_index]
        if (cut.kind == "AT_UPPER") != plane.is_upper:
            max_lhs = max(max_lhs, math.inf)
            continue
        for c_value, s_value in _candidate_points(plane, bounds):
            checked += 1
            max_lhs = max(
                max_lhs,
                _lhs_minus_rhs(
                    cut,
                    {
                        "theta": math.atan2(s_value, c_value),
                        "cij": c_value,
                        "sij": s_value,
                    },
                ),
            )
    return checked, max_lhs


def _audit_edge_soc_cuts(cuts: tuple[LinearCutDescriptor, ...]) -> tuple[int, float]:
    points = _rank_one_edge_points()
    max_lhs = 0.0
    for cut in cuts:
        for cii, cjj, cij, sij in points:
            max_lhs = max(
                max_lhs,
                _lhs_minus_rhs(
                    cut,
                    {
                        "cii": cii,
                        "cjj": cjj,
                        "cij": cij,
                        "sij": sij,
                    },
                ),
            )
    return len(points), max_lhs


def build_case54_leaf_cut_pool_audit(
    data_dir: str | Path,
    *,
    tolerance: float = 1e-8,
) -> LeafCutPoolDescriptorAudit:
    pool = build_case54_leaf_cut_pool(data_dir)
    at_cuts = tuple(cut for cut in pool.cuts if cut.kind in {"AT_UPPER", "AT_LOWER"})
    edge_cuts = tuple(cut for cut in pool.cuts if cut.kind == "EDGE_SOC_SUPPORT")
    checked_at, max_at = _audit_at_cuts(data_dir, at_cuts)
    checked_edge, max_edge = _audit_edge_soc_cuts(edge_cuts)
    sense_violations = sum(1 for cut in pool.cuts if cut.sense != "<=")
    status = (
        "PASS"
        if pool.status == "PASS"
        and sense_violations == 0
        and checked_at > 0
        and checked_edge > 0
        and max_at <= tolerance
        and max_edge <= tolerance
        else "FAIL"
    )
    return LeafCutPoolDescriptorAudit(
        status=status,
        total_cut_count=pool.total_cut_count,
        at_cut_count=len(at_cuts),
        edge_soc_cut_count=len(edge_cuts),
        checked_at_point_count=checked_at,
        checked_edge_soc_point_count=checked_edge,
        max_at_lhs_minus_rhs=float(max_at),
        max_edge_soc_lhs_minus_rhs=float(max_edge),
        sense_violation_count=sense_violations,
    )


def render_leaf_cut_pool_audit_report(audit: LeafCutPoolDescriptorAudit) -> str:
    lines = [
        "# Leaf Cut Pool Descriptor Audit",
        "",
        f"Status: {audit.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `leaf_cut_pool_descriptor_audit`",
        "- limitation: `not a solver callback test`",
        "",
        "## Metrics",
        "",
        f"- total_cut_count: `{audit.total_cut_count}`",
        f"- at_cut_count: `{audit.at_cut_count}`",
        f"- edge_soc_cut_count: `{audit.edge_soc_cut_count}`",
        f"- checked_at_point_count: `{audit.checked_at_point_count}`",
        f"- checked_edge_soc_point_count: `{audit.checked_edge_soc_point_count}`",
        f"- max_at_lhs_minus_rhs: `{audit.max_at_lhs_minus_rhs:.6e}`",
        f"- max_edge_soc_lhs_minus_rhs: `{audit.max_edge_soc_lhs_minus_rhs:.6e}`",
        f"- sense_violation_count: `{audit.sense_violation_count}`",
        "",
        "## Interpretation",
        "",
        "The exported affine descriptors use a unified `lhs - rhs <= 0` convention.",
        "AT cuts are checked on analytic arctangent candidate points, while Edge-SOC",
        "cuts are checked on rank-one AC edge samples. This is a sign and descriptor",
        "validity gate before attaching the cuts to a solver.",
    ]
    return "\n".join(lines) + "\n"
