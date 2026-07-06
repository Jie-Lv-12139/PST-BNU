from __future__ import annotations

from dataclasses import dataclass
import math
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


@dataclass(frozen=True)
class EdgeSOCCut:
    coef_cii: float
    coef_cjj: float
    coef_cij: float
    coef_sij: float
    rhs: float
    source_point: tuple[float, float, float, float]
    violation: float

    def evaluate(
        self,
        cii: float,
        cjj: float,
        cij: float,
        sij: float,
    ) -> float:
        lhs = (
            self.coef_cii * cii
            + self.coef_cjj * cjj
            + self.coef_cij * cij
            + self.coef_sij * sij
        )
        return float(lhs - self.rhs)


@dataclass(frozen=True)
class EdgeSOCCutSanityProbe:
    status: str
    source_point: tuple[float, float, float, float]
    feasible_sample_count: int
    max_feasible_lhs: float
    violation_at_source: float
    cut: EdgeSOCCut


def edge_soc_residual(
    cii: float,
    cjj: float,
    cij: float,
    sij: float,
) -> float:
    return float(max(0.0, cij * cij + sij * sij - cii * cjj))


def separate_edge_soc_point(
    cii: float,
    cjj: float,
    cij: float,
    sij: float,
    *,
    tolerance: float = 1e-10,
) -> EdgeSOCCut | None:
    a = 0.5 * (cii + cjj)
    b = 0.5 * (cii - cjj)
    norm = math.sqrt(b * b + cij * cij + sij * sij)
    if norm <= a + tolerance or norm == 0.0:
        return None

    nb = b / norm
    nc = cij / norm
    ns = sij / norm
    return EdgeSOCCut(
        coef_cii=0.5 * nb - 0.5,
        coef_cjj=-0.5 * nb - 0.5,
        coef_cij=nc,
        coef_sij=ns,
        rhs=0.0,
        source_point=(cii, cjj, cij, sij),
        violation=float(norm - a),
    )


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


def _rank_one_edge_points() -> tuple[tuple[float, float, float, float], ...]:
    points = []
    for vi in (0.9, 1.0, 1.1):
        for vj in (0.9, 1.0, 1.1):
            for theta in (-0.4, 0.0, 0.4):
                points.append(
                    (
                        vi * vi,
                        vj * vj,
                        vi * vj * math.cos(theta),
                        vi * vj * math.sin(theta),
                    )
                )
    return tuple(points)


def build_case54_edge_soc_cut_sanity_probe(
    data_dir: str | Path,
    *,
    tolerance: float = 1e-10,
) -> EdgeSOCCutSanityProbe:
    sampling = build_case54_edge_soc_probe(data_dir)
    source = sampling.certificate.worst_point
    if source is None:
        raise ValueError("edge SOC sampling did not produce a violated point")
    cut = separate_edge_soc_point(*source, tolerance=tolerance)
    if cut is None:
        raise ValueError("sampled worst point is not separated by Edge-SOC")

    max_feasible_lhs = float("-inf")
    feasible_sample_count = 0
    for point in _rank_one_edge_points():
        feasible_sample_count += 1
        max_feasible_lhs = max(max_feasible_lhs, cut.evaluate(*point))
    violation_at_source = cut.evaluate(*source)
    status = (
        "PASS"
        if max_feasible_lhs <= tolerance and violation_at_source > tolerance
        else "FAIL"
    )
    return EdgeSOCCutSanityProbe(
        status,
        source,
        feasible_sample_count,
        max_feasible_lhs,
        violation_at_source,
        cut,
    )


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


def render_edge_soc_cut_sanity_report(probe: EdgeSOCCutSanityProbe) -> str:
    cut = probe.cut
    lines = [
        "# Edge SOC Cut Sanity",
        "",
        f"Status: {probe.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `edge_soc_separating_plane_sanity`",
        "- limitation: `not yet added to a solver loop`",
        "",
        "## Certificate",
        "",
        f"- feasible_sample_count: `{probe.feasible_sample_count}`",
        f"- max_feasible_lhs: `{probe.max_feasible_lhs:.3e}`",
        f"- violation_at_source: `{probe.violation_at_source:.3e}`",
        f"- source_point: `{probe.source_point}`",
        "",
        "## Cut",
        "",
        f"- coef_cii: `{cut.coef_cii:.12g}`",
        f"- coef_cjj: `{cut.coef_cjj:.12g}`",
        f"- coef_cij: `{cut.coef_cij:.12g}`",
        f"- coef_sij: `{cut.coef_sij:.12g}`",
        f"- rhs: `{cut.rhs:.12g}`",
        "",
        "## Interpretation",
        "",
        "The separator maps the Edge-SOC condition into a standard SOC and",
        "uses the violated direction to form a supporting half-space. Sampled",
        "rank-one AC points satisfy the cut, while the relaxed source point is",
        "separated. This is a cut-validity sanity check, not yet added to a",
        "solver loop or branch-and-cut lower-bound proof.",
    ]
    return "\n".join(lines) + "\n"
