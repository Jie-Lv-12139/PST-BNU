from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .at_envelopes import compute_at_planes, validate_at_planes
from .spatial_tree import SpatialTreeLeaf, build_case54_spatial_tree_coverage_probe


@dataclass(frozen=True)
class ATEnvelopeDenseProbe:
    status: str
    leaf_count: int
    branch_box_count: int
    samples_per_axis: int
    sample_count: int
    plane_count: int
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


def build_case54_at_envelope_dense_probe(
    data_dir: str | Path,
    *,
    samples: int = 41,
) -> ATEnvelopeDenseProbe:
    tree = build_case54_spatial_tree_coverage_probe(data_dir)
    branch_boxes = 0
    sample_count = 0
    plane_count = 0
    max_upper = 0.0
    max_lower = 0.0
    status = "PASS"
    for leaf in tree.leaves:
        for branch_id in _branch_ids(leaf):
            c_bounds = leaf.bounds[f"cij_{branch_id}"]
            s_bounds = leaf.bounds[f"sij_{branch_id}"]
            planes = compute_at_planes(c_bounds, s_bounds)
            cert = validate_at_planes(
                planes,
                c_bounds,
                s_bounds,
                samples=samples,
            )
            branch_boxes += 1
            sample_count += cert.sample_count
            plane_count += cert.plane_count
            max_upper = max(max_upper, cert.max_upper_violation)
            max_lower = max(max_lower, cert.max_lower_violation)
            if cert.status != "PASS":
                status = "FAIL"
    return ATEnvelopeDenseProbe(
        status=status,
        leaf_count=len(tree.leaves),
        branch_box_count=branch_boxes,
        samples_per_axis=samples,
        sample_count=sample_count,
        plane_count=plane_count,
        max_upper_violation=max_upper,
        max_lower_violation=max_lower,
    )


def render_at_envelope_dense_report(probe: ATEnvelopeDenseProbe) -> str:
    lines = [
        "# AT Envelope Dense Sweep",
        "",
        f"Status: {probe.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `dense_arctangent_envelope_sweep`",
        "- limitation: `not an analytic global AT/EC proof`",
        "",
        "## Certificate",
        "",
        f"- leaf_count: `{probe.leaf_count}`",
        f"- branch_box_count: `{probe.branch_box_count}`",
        f"- samples_per_axis: `{probe.samples_per_axis}`",
        f"- sample_count: `{probe.sample_count}`",
        f"- plane_count: `{probe.plane_count}`",
        f"- max_upper_violation: `{probe.max_upper_violation:.3e}`",
        f"- max_lower_violation: `{probe.max_lower_violation:.3e}`",
        "",
        "## Interpretation",
        "",
        "This dense sweep reruns the local arctangent-envelope validation on",
        "all certified 54-node leaf branch boxes with a higher grid density.",
        "It strengthens the numerical AT evidence but is not an analytic",
        "global AT/EC proof or a solver-backed node relaxation.",
    ]
    return "\n".join(lines) + "\n"
