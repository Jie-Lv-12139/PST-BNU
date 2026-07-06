from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from .edge_soc import EdgeSOCCut, edge_soc_residual, separate_edge_soc_point
from .spatial_tree import SpatialTreeLeaf, build_case54_spatial_tree_coverage_probe


EdgePoint = tuple[float, float, float, float]


@dataclass(frozen=True)
class EdgeSOCCutLoopResult:
    status: str
    sample_count: int
    initial_violating_count: int
    final_uncut_violating_count: int
    cut_count: int
    iteration_count: int
    max_initial_residual: float
    max_final_uncut_residual: float
    cuts: tuple[EdgeSOCCut, ...]


def _is_cut(point: EdgePoint, cuts: tuple[EdgeSOCCut, ...], tolerance: float) -> bool:
    return any(cut.evaluate(*point) > tolerance for cut in cuts)


def _uncut_violating_points(
    points: tuple[EdgePoint, ...],
    cuts: tuple[EdgeSOCCut, ...],
    tolerance: float,
) -> tuple[EdgePoint, ...]:
    return tuple(
        point
        for point in points
        if edge_soc_residual(*point) > tolerance and not _is_cut(point, cuts, tolerance)
    )


def run_sampled_edge_soc_cut_loop(
    points: Iterable[EdgePoint],
    *,
    max_iterations: int = 1000,
    tolerance: float = 1e-10,
) -> EdgeSOCCutLoopResult:
    samples = tuple(points)
    initial_residuals = tuple(edge_soc_residual(*point) for point in samples)
    initial_violating = sum(1 for value in initial_residuals if value > tolerance)
    max_initial = max(initial_residuals, default=0.0)
    cuts: tuple[EdgeSOCCut, ...] = ()
    iterations = 0

    while iterations < max_iterations:
        remaining = _uncut_violating_points(samples, cuts, tolerance)
        if not remaining:
            break
        worst = max(remaining, key=lambda point: edge_soc_residual(*point))
        cut = separate_edge_soc_point(*worst, tolerance=tolerance)
        if cut is None:
            break
        cuts = cuts + (cut,)
        iterations += 1

    final_remaining = _uncut_violating_points(samples, cuts, tolerance)
    final_residuals = tuple(edge_soc_residual(*point) for point in final_remaining)
    max_final = max(final_residuals, default=0.0)
    status = "PASS" if not final_remaining else "LIMIT"
    return EdgeSOCCutLoopResult(
        status,
        len(samples),
        initial_violating,
        len(final_remaining),
        len(cuts),
        iterations,
        max_initial,
        max_final,
        cuts,
    )


def _grid(lo: float, hi: float, samples: int) -> tuple[float, ...]:
    if samples <= 1:
        return (lo,)
    step = (hi - lo) / (samples - 1)
    return tuple(lo + idx * step for idx in range(samples))


def _branch_ids(leaf: SpatialTreeLeaf) -> tuple[str, ...]:
    return tuple(
        sorted(
            name.removeprefix("cij_")
            for name in leaf.bounds
            if name.startswith("cij_")
            and f"sij_{name.removeprefix('cij_')}" in leaf.bounds
        )
    )


def _box_points(
    cii_bounds: tuple[float, float],
    cjj_bounds: tuple[float, float],
    cij_bounds: tuple[float, float],
    sij_bounds: tuple[float, float],
    samples: int,
) -> tuple[EdgePoint, ...]:
    return tuple(
        (cii, cjj, cij, sij)
        for cii in _grid(cii_bounds[0], cii_bounds[1], samples)
        for cjj in _grid(cjj_bounds[0], cjj_bounds[1], samples)
        for cij in _grid(cij_bounds[0], cij_bounds[1], samples)
        for sij in _grid(sij_bounds[0], sij_bounds[1], samples)
    )


def build_case54_edge_soc_cut_loop_probe(
    data_dir: str | Path,
    *,
    samples: int = 3,
    max_iterations: int = 1000,
) -> EdgeSOCCutLoopResult:
    tree = build_case54_spatial_tree_coverage_probe(data_dir)
    voltage_sq_bounds = (0.81, 1.21)
    points: tuple[EdgePoint, ...] = ()
    for leaf in tree.leaves:
        for branch_id in _branch_ids(leaf):
            points = points + _box_points(
                voltage_sq_bounds,
                voltage_sq_bounds,
                leaf.bounds[f"cij_{branch_id}"],
                leaf.bounds[f"sij_{branch_id}"],
                samples,
            )
    return run_sampled_edge_soc_cut_loop(points, max_iterations=max_iterations)


def render_edge_soc_cut_loop_report(result: EdgeSOCCutLoopResult) -> str:
    lines = [
        "# Edge SOC Cut Loop",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `finite_sample_edge_soc_cut_loop`",
        "- limitation: `not a solver-backed SOCP proof`",
        "",
        "## Certificate",
        "",
        f"- sample_count: `{result.sample_count}`",
        f"- initial_violating_count: `{result.initial_violating_count}`",
        f"- final_uncut_violating_count: `{result.final_uncut_violating_count}`",
        f"- cut_count: `{result.cut_count}`",
        f"- iteration_count: `{result.iteration_count}`",
        f"- max_initial_residual: `{result.max_initial_residual:.3e}`",
        f"- max_final_uncut_residual: `{result.max_final_uncut_residual:.3e}`",
        "",
        "## Interpretation",
        "",
        "A finite cloud of lifted edge points is separated iteratively. Each",
        "new cut is generated from the currently worst sampled point that is",
        "both SOC-violating and not yet cut. PASS means the finite sample cloud",
        "has no remaining uncut SOC-violating point. This is not a",
        "solver-backed SOCP proof or a full branch-and-cut implementation.",
    ]
    return "\n".join(lines) + "\n"
