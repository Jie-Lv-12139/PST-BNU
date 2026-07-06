from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .at_envelopes import ATPlane, compute_at_planes
from .edge_soc import EdgeSOCCut
from .edge_soc_loop import run_sampled_edge_soc_cut_loop
from .edge_soc_lp import _case54_edge_boxes
from .edge_soc_lp_batch import _batch_cuts
from .edge_soc_lp_strengthening import _original_vertices
from .spatial_tree import SpatialTreeLeaf, build_case54_spatial_tree_coverage_probe


@dataclass(frozen=True)
class LinearCutDescriptor:
    kind: str
    scope: str
    coefficients: tuple[tuple[str, float], ...]
    sense: str
    rhs: float


@dataclass(frozen=True)
class LeafCutPool:
    status: str
    leaf_count: int
    branch_box_count: int
    at_cut_count: int
    edge_soc_cut_count: int
    total_cut_count: int
    cuts: tuple[LinearCutDescriptor, ...]


def _branch_ids(leaf: SpatialTreeLeaf) -> tuple[str, ...]:
    return tuple(
        sorted(
            name.removeprefix("cij_")
            for name in leaf.bounds
            if name.startswith("cij_")
            and f"sij_{name.removeprefix('cij_')}" in leaf.bounds
        )
    )


def _at_cut(
    plane: ATPlane,
    *,
    leaf_id: int,
    branch_id: str,
    index: int,
) -> LinearCutDescriptor:
    if plane.is_upper:
        coefficients = (
            ("theta", 1.0),
            ("cij", -plane.alpha),
            ("sij", -plane.beta),
        )
        rhs = plane.gamma
    else:
        coefficients = (
            ("theta", -1.0),
            ("cij", plane.alpha),
            ("sij", plane.beta),
        )
        rhs = -plane.gamma
    return LinearCutDescriptor(
        kind="AT_UPPER" if plane.is_upper else "AT_LOWER",
        scope=f"leaf:{leaf_id}:branch:{branch_id}:plane:{index}",
        coefficients=coefficients,
        sense="<=",
        rhs=float(rhs),
    )


def _at_cuts(data_dir: str | Path) -> tuple[LinearCutDescriptor, ...]:
    tree = build_case54_spatial_tree_coverage_probe(data_dir)
    cuts: tuple[LinearCutDescriptor, ...] = ()
    for leaf in tree.leaves:
        for branch_id in _branch_ids(leaf):
            c_bounds = leaf.bounds[f"cij_{branch_id}"]
            s_bounds = leaf.bounds[f"sij_{branch_id}"]
            for idx, plane in enumerate(compute_at_planes(c_bounds, s_bounds)):
                cuts = cuts + (
                    _at_cut(plane, leaf_id=leaf.leaf_id, branch_id=branch_id, index=idx),
                )
    return cuts


def _edge_soc_cut(cut: EdgeSOCCut, index: int) -> LinearCutDescriptor:
    return LinearCutDescriptor(
        kind="EDGE_SOC_SUPPORT",
        scope=f"edge_soc:cut:{index}",
        coefficients=(
            ("cii", cut.coef_cii),
            ("cjj", cut.coef_cjj),
            ("cij", cut.coef_cij),
            ("sij", cut.coef_sij),
        ),
        sense="<=",
        rhs=float(cut.rhs),
    )


def _edge_soc_cuts(
    data_dir: str | Path,
    *,
    max_batch_iterations: int = 4,
    tolerance: float = 1e-8,
) -> tuple[LinearCutDescriptor, ...]:
    boxes = _case54_edge_boxes(data_dir)
    loop = run_sampled_edge_soc_cut_loop(_original_vertices(boxes))
    cuts = loop.cuts
    for _iteration in range(max_batch_iterations):
        additions = _batch_cuts(boxes, cuts, tolerance)
        if not additions:
            break
        cuts = cuts + additions
    return tuple(_edge_soc_cut(cut, idx) for idx, cut in enumerate(cuts))


def build_case54_leaf_cut_pool(data_dir: str | Path) -> LeafCutPool:
    at_cuts = _at_cuts(data_dir)
    edge_cuts = _edge_soc_cuts(data_dir)
    branch_boxes = len(at_cuts) // 4
    cuts = at_cuts + edge_cuts
    status = "PASS" if at_cuts and edge_cuts and all(cut.sense == "<=" for cut in cuts) else "FAIL"
    return LeafCutPool(
        status=status,
        leaf_count=build_case54_spatial_tree_coverage_probe(data_dir).certificate.leaf_count,
        branch_box_count=branch_boxes,
        at_cut_count=len(at_cuts),
        edge_soc_cut_count=len(edge_cuts),
        total_cut_count=len(cuts),
        cuts=cuts,
    )


def render_leaf_cut_pool_report(pool: LeafCutPool) -> str:
    lines = [
        "# Leaf Relaxation Cut Pool",
        "",
        f"Status: {pool.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `leaf_relaxation_cut_pool`",
        "- limitation: `not attached to an optimization solver`",
        "",
        "## Summary",
        "",
        f"- leaf_count: `{pool.leaf_count}`",
        f"- branch_box_count: `{pool.branch_box_count}`",
        f"- at_cut_count: `{pool.at_cut_count}`",
        f"- edge_soc_cut_count: `{pool.edge_soc_cut_count}`",
        f"- total_cut_count: `{pool.total_cut_count}`",
        "",
        "## Interpretation",
        "",
        "This export converts validated AT envelope planes and strengthened",
        "Edge-SOC support cuts into solver-neutral affine descriptors. It is a",
        "bridge artifact for future solver integration and is not attached to",
        "an optimization solver or branch-and-cut callback yet.",
    ]
    return "\n".join(lines) + "\n"
