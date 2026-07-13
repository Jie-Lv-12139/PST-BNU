from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .spatial_branching import Bounds, build_case54_spatial_branching_probe


@dataclass(frozen=True)
class SpatialTreeLeaf:
    leaf_id: int
    depth: int
    bounds: Bounds


@dataclass(frozen=True)
class SpatialTreeCertificate:
    status: str
    leaf_count: int
    root_volume: float
    leaf_volume: float
    volume_gap: float
    has_overlap: bool
    all_inside_root: bool
    same_dimensions: bool
    max_depth: int
    normalized_leaf_volume: float
    relative_volume_gap: float


@dataclass(frozen=True)
class SpatialTreeCoverageProbe:
    root: SpatialTreeLeaf
    leaves: tuple[SpatialTreeLeaf, ...]
    certificate: SpatialTreeCertificate


def box_volume(bounds: Bounds) -> float:
    volume = 1.0
    for lo, hi in bounds.values():
        volume *= max(0.0, hi - lo)
    return float(volume)


def split_leaf_box(
    leaf: SpatialTreeLeaf,
    variable: str,
    split_value: float,
    left_id: int,
    right_id: int,
) -> tuple[SpatialTreeLeaf, SpatialTreeLeaf]:
    if variable not in leaf.bounds:
        raise ValueError(f"missing split variable {variable}")
    lo, hi = leaf.bounds[variable]
    if split_value < lo or split_value > hi:
        raise ValueError("split value must lie inside the parent interval")
    left_bounds = dict(leaf.bounds)
    right_bounds = dict(leaf.bounds)
    left_bounds[variable] = (lo, split_value)
    right_bounds[variable] = (split_value, hi)
    return (
        SpatialTreeLeaf(left_id, leaf.depth + 1, left_bounds),
        SpatialTreeLeaf(right_id, leaf.depth + 1, right_bounds),
    )


def _same_dimensions(root_bounds: Bounds, leaves: tuple[SpatialTreeLeaf, ...]) -> bool:
    root_keys = set(root_bounds)
    return all(set(leaf.bounds) == root_keys for leaf in leaves)


def _inside_root(root_bounds: Bounds, leaf: SpatialTreeLeaf) -> bool:
    for variable, (lo, hi) in leaf.bounds.items():
        root_lo, root_hi = root_bounds[variable]
        if lo < root_lo or hi > root_hi or lo > hi:
            return False
    return True


def _positive_overlap(first: Bounds, second: Bounds) -> bool:
    for variable, (first_lo, first_hi) in first.items():
        second_lo, second_hi = second[variable]
        if min(first_hi, second_hi) <= max(first_lo, second_lo):
            return False
    return True


def _normalized_box_volume(root_bounds: Bounds, leaf_bounds: Bounds) -> float:
    volume = 1.0
    for variable, (root_lo, root_hi) in root_bounds.items():
        leaf_lo, leaf_hi = leaf_bounds[variable]
        root_width = root_hi - root_lo
        leaf_width = max(0.0, leaf_hi - leaf_lo)
        if root_width < 0.0:
            return 0.0
        if root_width == 0.0:
            if leaf_lo != root_lo or leaf_hi != root_hi:
                return 0.0
            continue
        volume *= leaf_width / root_width
    return float(volume)


def certify_box_partition(
    root_bounds: Bounds,
    leaves: tuple[SpatialTreeLeaf, ...],
    *,
    tolerance: float = 1e-10,
) -> SpatialTreeCertificate:
    root_volume = box_volume(root_bounds)
    leaf_volume = sum(box_volume(leaf.bounds) for leaf in leaves)
    volume_gap = abs(root_volume - leaf_volume)
    same_dimensions = _same_dimensions(root_bounds, leaves)
    all_inside = same_dimensions and all(_inside_root(root_bounds, leaf) for leaf in leaves)
    normalized_leaf_volume = (
        sum(_normalized_box_volume(root_bounds, leaf.bounds) for leaf in leaves)
        if same_dimensions and all_inside
        else 0.0
    )
    relative_volume_gap = abs(1.0 - normalized_leaf_volume)
    has_overlap = False
    if same_dimensions:
        for idx, first in enumerate(leaves):
            for second in leaves[idx + 1:]:
                if _positive_overlap(first.bounds, second.bounds):
                    has_overlap = True
                    break
            if has_overlap:
                break
    status = "PASS" if (
        same_dimensions
        and all_inside
        and not has_overlap
        and relative_volume_gap <= tolerance
    ) else "FAIL"
    return SpatialTreeCertificate(
        status=status,
        leaf_count=len(leaves),
        root_volume=float(root_volume),
        leaf_volume=float(leaf_volume),
        volume_gap=float(volume_gap),
        has_overlap=has_overlap,
        all_inside_root=all_inside,
        same_dimensions=same_dimensions,
        max_depth=max((leaf.depth for leaf in leaves), default=0),
        normalized_leaf_volume=float(normalized_leaf_volume),
        relative_volume_gap=float(relative_volume_gap),
    )


def _reconstruct_parent_bounds(left: Bounds, right: Bounds, variable: str) -> Bounds:
    root = dict(left)
    root_lo = min(left[variable][0], right[variable][0])
    root_hi = max(left[variable][1], right[variable][1])
    root[variable] = (root_lo, root_hi)
    return root


def build_case54_spatial_tree_coverage_probe(
    data_dir: str | Path,
) -> SpatialTreeCoverageProbe:
    branch_probe = build_case54_spatial_branching_probe(data_dir)
    if branch_probe.decision is None:
        root = SpatialTreeLeaf(0, 0, {})
        cert = certify_box_partition(root.bounds, ())
        return SpatialTreeCoverageProbe(root, (), cert)
    variable = branch_probe.decision.variable
    root_bounds = _reconstruct_parent_bounds(
        branch_probe.left_bounds,
        branch_probe.right_bounds,
        variable,
    )
    root = SpatialTreeLeaf(0, 0, root_bounds)
    leaves = (
        SpatialTreeLeaf(1, 1, dict(branch_probe.left_bounds)),
        SpatialTreeLeaf(2, 1, dict(branch_probe.right_bounds)),
    )
    return SpatialTreeCoverageProbe(root, leaves, certify_box_partition(root.bounds, leaves))


def render_spatial_tree_coverage_report(probe: SpatialTreeCoverageProbe) -> str:
    cert = probe.certificate
    lines = [
        "# Spatial Tree Coverage",
        "",
        f"Status: {cert.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `constant_box_spatial_leaf_cover`",
        "- limitation: `not a SOCP node-relaxation proof`",
        "",
        "## Certificate",
        "",
        f"- leaf_count: `{cert.leaf_count}`",
        f"- root_volume: `{cert.root_volume:.10f}`",
        f"- leaf_volume: `{cert.leaf_volume:.10f}`",
        f"- volume_gap: `{cert.volume_gap:.3e}`",
        f"- normalized_leaf_volume: `{cert.normalized_leaf_volume:.12f}`",
        f"- relative_volume_gap: `{cert.relative_volume_gap:.3e}`",
        f"- has_overlap: `{cert.has_overlap}`",
        f"- all_inside_root: `{cert.all_inside_root}`",
        f"- same_dimensions: `{cert.same_dimensions}`",
        f"- max_depth: `{cert.max_depth}`",
        "",
        "## Interpretation",
        "",
        "The probe certifies that the current spatial split replaces a parent",
        "constant `c/s` box with leaf boxes whose volume covers the parent box",
        "without positive-volume interior overlap. This is not a SOCP",
        "node-relaxation proof; it is the geometric prerequisite for later",
        "solver-backed leaf relaxations and disjunctive cuts.",
    ]
    return "\n".join(lines) + "\n"
