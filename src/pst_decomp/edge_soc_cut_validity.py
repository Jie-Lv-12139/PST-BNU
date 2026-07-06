from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from .edge_soc_loop import EdgePoint, build_case54_edge_soc_cut_loop_probe


@dataclass(frozen=True)
class EdgeSOCCutValidityProbe:
    status: str
    cut_count: int
    feasible_sample_count: int
    invalid_cut_count: int
    unseparated_source_count: int
    max_feasible_lhs: float
    min_source_violation: float


def _rank_one_edge_points() -> tuple[EdgePoint, ...]:
    return tuple(
        (
            vi * vi,
            vj * vj,
            vi * vj * math.cos(theta),
            vi * vj * math.sin(theta),
        )
        for vi in (0.9, 1.0, 1.1)
        for vj in (0.9, 1.0, 1.1)
        for theta in (-0.6, -0.3, 0.0, 0.3, 0.6)
    )


def build_case54_edge_soc_cut_validity_probe(
    data_dir: str | Path,
    *,
    tolerance: float = 1e-10,
) -> EdgeSOCCutValidityProbe:
    loop = build_case54_edge_soc_cut_loop_probe(data_dir)
    feasible_points = _rank_one_edge_points()
    max_feasible_lhs = float("-inf")
    invalid_cut_count = 0
    unseparated_source_count = 0
    source_violations = []

    for cut in loop.cuts:
        cut_max = max(cut.evaluate(*point) for point in feasible_points)
        max_feasible_lhs = max(max_feasible_lhs, cut_max)
        if cut_max > tolerance:
            invalid_cut_count += 1
        source_violation = cut.evaluate(*cut.source_point)
        source_violations.append(source_violation)
        if source_violation <= tolerance:
            unseparated_source_count += 1

    min_source_violation = min(source_violations, default=0.0)
    status = (
        "PASS"
        if invalid_cut_count == 0
        and unseparated_source_count == 0
        and loop.cut_count > 0
        else "FAIL"
    )
    return EdgeSOCCutValidityProbe(
        status,
        loop.cut_count,
        len(feasible_points),
        invalid_cut_count,
        unseparated_source_count,
        max_feasible_lhs if loop.cut_count else 0.0,
        min_source_violation,
    )


def render_edge_soc_cut_validity_report(probe: EdgeSOCCutValidityProbe) -> str:
    lines = [
        "# Edge SOC Cut Validity",
        "",
        f"Status: {probe.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `edge_soc_cut_loop_validity_audit`",
        "- limitation: `not a solver-backed SOCP proof`",
        "",
        "## Certificate",
        "",
        f"- cut_count: `{probe.cut_count}`",
        f"- feasible_sample_count: `{probe.feasible_sample_count}`",
        f"- invalid_cut_count: `{probe.invalid_cut_count}`",
        f"- unseparated_source_count: `{probe.unseparated_source_count}`",
        f"- max_feasible_lhs: `{probe.max_feasible_lhs:.3e}`",
        f"- min_source_violation: `{probe.min_source_violation:.3e}`",
        "",
        "## Interpretation",
        "",
        "Every generated Edge-SOC cut is checked against sampled rank-one AC",
        "edge points and against its own relaxed source point. PASS means no",
        "sampled rank-one point violates the cuts and each source point is",
        "separated. This is not a solver-backed SOCP proof or a node lower-bound",
        "certificate.",
    ]
    return "\n".join(lines) + "\n"

