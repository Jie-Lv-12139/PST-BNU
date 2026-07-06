from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .at_envelope_analytic import build_case54_at_envelope_analytic_probe
from .edge_soc_conic_sweep import run_case54_edge_soc_conic_sweep
from .spatial_tree import build_case54_spatial_tree_coverage_probe


@dataclass(frozen=True)
class LeafRelaxationBundle:
    status: str
    coverage_status: str
    at_status: str
    edge_soc_status: str
    leaf_count: int
    branch_box_count: int
    at_plane_count: int
    at_candidate_count: int
    edge_soc_closed_box_count: int
    edge_soc_max_strengthened_gap: float
    edge_soc_min_gap_reduction: float
    coverage_volume_gap: float


def build_case54_leaf_relaxation_bundle(data_dir: str | Path) -> LeafRelaxationBundle:
    coverage = build_case54_spatial_tree_coverage_probe(data_dir).certificate
    at_probe = build_case54_at_envelope_analytic_probe(data_dir)
    edge_probe = run_case54_edge_soc_conic_sweep(data_dir)
    counts_match = at_probe.branch_box_count == edge_probe.box_count
    status = (
        "PASS"
        if coverage.status == "PASS"
        and at_probe.status == "PASS"
        and edge_probe.status == "PASS"
        and counts_match
        else "LIMIT"
    )
    return LeafRelaxationBundle(
        status=status,
        coverage_status=coverage.status,
        at_status=at_probe.status,
        edge_soc_status=edge_probe.status,
        leaf_count=coverage.leaf_count,
        branch_box_count=at_probe.branch_box_count,
        at_plane_count=at_probe.plane_count,
        at_candidate_count=at_probe.candidate_count,
        edge_soc_closed_box_count=edge_probe.closed_box_count,
        edge_soc_max_strengthened_gap=edge_probe.max_strengthened_gap,
        edge_soc_min_gap_reduction=edge_probe.min_gap_reduction,
        coverage_volume_gap=coverage.volume_gap,
    )


def render_leaf_relaxation_bundle_report(bundle: LeafRelaxationBundle) -> str:
    lines = [
        "# Leaf Relaxation Evidence Bundle",
        "",
        f"Status: {bundle.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `leaf_relaxation_evidence_bundle`",
        "- limitation: `not a full solver-backed network SOCP relaxation`",
        "",
        "## Component Gates",
        "",
        f"- spatial_coverage_status: `{bundle.coverage_status}`",
        f"- analytic_at_status: `{bundle.at_status}`",
        f"- edge_soc_conic_sweep_status: `{bundle.edge_soc_status}`",
        "",
        "## Certificate",
        "",
        f"- leaf_count: `{bundle.leaf_count}`",
        f"- branch_box_count: `{bundle.branch_box_count}`",
        f"- at_plane_count: `{bundle.at_plane_count}`",
        f"- at_candidate_count: `{bundle.at_candidate_count}`",
        f"- edge_soc_closed_box_count: `{bundle.edge_soc_closed_box_count}`",
        f"- edge_soc_max_strengthened_gap: `{bundle.edge_soc_max_strengthened_gap:.3e}`",
        f"- edge_soc_min_gap_reduction: `{bundle.edge_soc_min_gap_reduction:.3e}`",
        f"- coverage_volume_gap: `{bundle.coverage_volume_gap:.3e}`",
        "",
        "## Interpretation",
        "",
        "This bundle collects three local leaf-relaxation prerequisites for the",
        "54-node case: spatial coverage, analytic AT envelope candidate checks,",
        "and Edge-SOC conic support closure. PASS means these scoped local gates",
        "are simultaneously satisfied. It is not a full solver-backed network",
        "SOCP relaxation or a complete branch-and-cut proof.",
    ]
    return "\n".join(lines) + "\n"
