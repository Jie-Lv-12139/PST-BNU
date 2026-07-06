from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .spatial_tree import SpatialTreeLeaf, build_case54_spatial_tree_coverage_probe


@dataclass(frozen=True)
class EdgeSOCCertificate:
    status: str
    sample_count: int
    max_violation: float
    worst_point: tuple[float, float, float, float] | None


@dataclass(frozen=True)
class EdgeSOCProbe:
    status: str
    leaf_count: int
    branch_box_count: int
    certificate: EdgeSOCCertificate


def edge_soc_residual(
    cii: float,
    cjj: float,
    cij: float,
    sij: float,
) -> float:
    return float(max(0.0, cij * cij + sij * sij - cii * cjj))


def _grid(lo: float, hi: float, samples: int) -> tuple[float, ...]:
    if samples <= 1:
        return (lo,)
    step = (hi - lo) / (samples - 1)
    return tuple(lo + idx * step for idx in range(samples))


def sample_edge_soc_box(
    cii_bounds: tuple[float, float],
    cjj_bounds: tuple[float, float],
    cij_bounds: tuple[float, float],
    sij_bounds: tuple[float, float],
    *,
    samples: int = 3,
    tolerance: float = 1e-10,
) -> EdgeSOCCertificate:
    max_violation = 0.0
    worst: tuple[float, float, float, float] | None = None
    sample_count = 0
    for cii in _grid(cii_bounds[0], cii_bounds[1], samples):
        for cjj in _grid(cjj_bounds[0], cjj_bounds[1], samples):
            for cij in _grid(cij_bounds[0], cij_bounds[1], samples):
                for sij in _grid(sij_bounds[0], sij_bounds[1], samples):
                    sample_count += 1
                    violation = edge_soc_residual(cii, cjj, cij, sij)
                    if violation > max_violation:
                        max_violation = violation
                        worst = (cii, cjj, cij, sij)
    status = "VIOLATED" if max_violation > tolerance else "PASS"
    return EdgeSOCCertificate(status, sample_count, float(max_violation), worst)


def _branch_ids(leaf: SpatialTreeLeaf) -> tuple[str, ...]:
    ids = []
    for name in leaf.bounds:
        if name.startswith("cij_") and f"sij_{name.removeprefix('cij_')}" in leaf.bounds:
            ids.append(name.removeprefix("cij_"))
    return tuple(sorted(ids))


def build_case54_edge_soc_probe(data_dir: str | Path) -> EdgeSOCProbe:
    tree = build_case54_spatial_tree_coverage_probe(data_dir)
    voltage_sq_bounds = (0.81, 1.21)
    max_violation = 0.0
    worst = None
    sample_count = 0
    branch_boxes = 0
    for leaf in tree.leaves:
        for branch_id in _branch_ids(leaf):
            cert = sample_edge_soc_box(
                voltage_sq_bounds,
                voltage_sq_bounds,
                leaf.bounds[f"cij_{branch_id}"],
                leaf.bounds[f"sij_{branch_id}"],
            )
            branch_boxes += 1
            sample_count += cert.sample_count
            if cert.max_violation > max_violation:
                max_violation = cert.max_violation
                worst = cert.worst_point
    aggregate = EdgeSOCCertificate("ANALYZED", sample_count, max_violation, worst)
    return EdgeSOCProbe("ANALYZED", len(tree.leaves), branch_boxes, aggregate)


def render_edge_soc_report(probe: EdgeSOCProbe) -> str:
    cert = probe.certificate
    lines = [
        "# Edge SOC Sampling",
        "",
        f"Status: {probe.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `sampled_edge_soc_leaf_boxes`",
        "- limitation: `not an Edge-Cut implementation`",
        "",
        "## Certificate",
        "",
        f"- leaf_count: `{probe.leaf_count}`",
        f"- branch_box_count: `{probe.branch_box_count}`",
        f"- sample_count: `{cert.sample_count}`",
        f"- max_violation: `{cert.max_violation:.3e}`",
        f"- worst_point: `{cert.worst_point}`",
        "",
        "## Interpretation",
        "",
        "The probe samples certified spatial leaf boxes against the Edge-SOC",
        "condition `cij^2+sij^2 <= cii*cjj`. It is not an Edge-Cut",
        "implementation and not a SOCP lower-bound proof; it identifies how",
        "much a relaxed leaf box can violate the SOC before constraints are added.",
    ]
    return "\n".join(lines) + "\n"
