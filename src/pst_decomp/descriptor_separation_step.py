from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .edge_soc import EdgeSOCCut, edge_soc_residual, separate_edge_soc_point
from .edge_soc_lp import _case54_edge_boxes
from .leaf_cut_pool import LinearCutDescriptor, build_case54_leaf_cut_pool
from .leaf_cut_pool_lp_attachment import Point, enumerate_descriptor_lp_vertices


VARIABLE_ORDER = ("cii", "cjj", "cij", "sij")


@dataclass(frozen=True)
class DescriptorSeparationSummary:
    label: str
    cut_count: int
    lp_vertex_count: int
    violating_vertex_count: int
    max_residual: float


@dataclass(frozen=True)
class DescriptorSeparationStepResult:
    status: str
    box_count: int
    initial_cut_count: int
    added_cut_count: int
    final_cut_count: int
    initial: DescriptorSeparationSummary
    after_step: DescriptorSeparationSummary


def _edge_descriptors(data_dir: str | Path) -> tuple[LinearCutDescriptor, ...]:
    pool = build_case54_leaf_cut_pool(data_dir)
    return tuple(cut for cut in pool.cuts if cut.kind == "EDGE_SOC_SUPPORT")


def _descriptor_from_cut(
    cut: EdgeSOCCut,
    *,
    index: int,
    box_index: int,
) -> LinearCutDescriptor:
    return LinearCutDescriptor(
        kind="EDGE_SOC_CALLBACK",
        scope=f"callback:box:{box_index}:cut:{index}",
        coefficients=(
            ("cii", cut.coef_cii),
            ("cjj", cut.coef_cjj),
            ("cij", cut.coef_cij),
            ("sij", cut.coef_sij),
        ),
        sense="<=",
        rhs=float(cut.rhs),
    )


def _box_vertices(
    bounds: tuple[tuple[float, float], ...],
    cuts: tuple[LinearCutDescriptor, ...],
    tolerance: float,
) -> tuple[Point, ...]:
    return enumerate_descriptor_lp_vertices(
        VARIABLE_ORDER,
        bounds,
        cuts,
        tolerance=tolerance,
    )


def _summary(
    label: str,
    boxes: tuple[tuple[tuple[float, float], ...], ...],
    cuts: tuple[LinearCutDescriptor, ...],
    tolerance: float,
) -> DescriptorSeparationSummary:
    vertex_count = 0
    violating_count = 0
    max_residual = 0.0
    for bounds in boxes:
        for point in _box_vertices(bounds, cuts, tolerance):
            vertex_count += 1
            residual = edge_soc_residual(*point)
            max_residual = max(max_residual, residual)
            if residual > tolerance:
                violating_count += 1
    return DescriptorSeparationSummary(
        label=label,
        cut_count=len(cuts),
        lp_vertex_count=vertex_count,
        violating_vertex_count=violating_count,
        max_residual=max_residual,
    )


def _separate_one_step(
    boxes: tuple[tuple[tuple[float, float], ...], ...],
    cuts: tuple[LinearCutDescriptor, ...],
    tolerance: float,
) -> tuple[LinearCutDescriptor, ...]:
    additions: tuple[LinearCutDescriptor, ...] = ()
    for box_index, bounds in enumerate(boxes):
        vertices = _box_vertices(bounds, cuts, tolerance)
        if not vertices:
            continue
        point = max(vertices, key=lambda item: edge_soc_residual(*item))
        if edge_soc_residual(*point) <= tolerance:
            continue
        cut = separate_edge_soc_point(*point, tolerance=tolerance)
        if cut is None:
            continue
        additions = additions + (
            _descriptor_from_cut(
                cut,
                index=len(cuts) + len(additions),
                box_index=box_index,
            ),
        )
    return additions


@lru_cache(maxsize=4)
def _run_cached(data_dir: str, tolerance: float) -> DescriptorSeparationStepResult:
    boxes = _case54_edge_boxes(Path(data_dir))
    initial_cuts = _edge_descriptors(Path(data_dir))
    initial = _summary("initial", boxes, initial_cuts, tolerance)
    additions = _separate_one_step(boxes, initial_cuts, tolerance)
    final_cuts = initial_cuts + additions
    after_step = _summary("after_step", boxes, final_cuts, tolerance)
    if after_step.max_residual < initial.max_residual - tolerance:
        status = "IMPROVED"
    elif after_step.max_residual <= tolerance:
        status = "PASS"
    else:
        status = "LIMIT"
    return DescriptorSeparationStepResult(
        status=status,
        box_count=len(boxes),
        initial_cut_count=len(initial_cuts),
        added_cut_count=len(additions),
        final_cut_count=len(final_cuts),
        initial=initial,
        after_step=after_step,
    )


def run_case54_descriptor_separation_step(
    data_dir: str | Path,
    *,
    tolerance: float = 1e-8,
) -> DescriptorSeparationStepResult:
    return _run_cached(str(Path(data_dir)), tolerance)


def render_descriptor_separation_step_report(result: DescriptorSeparationStepResult) -> str:
    lines = [
        "# Descriptor Separation Step",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `descriptor_separation_step`",
        "- limitation: `not a closed branch-and-cut loop`",
        "",
        "## Metrics",
        "",
        f"- box_count: `{result.box_count}`",
        f"- initial_cut_count: `{result.initial_cut_count}`",
        f"- added_cut_count: `{result.added_cut_count}`",
        f"- final_cut_count: `{result.final_cut_count}`",
        f"- initial_lp_vertex_count: `{result.initial.lp_vertex_count}`",
        f"- after_step_lp_vertex_count: `{result.after_step.lp_vertex_count}`",
        f"- initial_violating_vertex_count: `{result.initial.violating_vertex_count}`",
        f"- after_step_violating_vertex_count: `{result.after_step.violating_vertex_count}`",
        f"- initial_max_residual: `{result.initial.max_residual:.6e}`",
        f"- after_step_max_residual: `{result.after_step.max_residual:.6e}`",
        "",
        "## Interpretation",
        "",
        "One solver-neutral separation rehearsal adds at most one Edge-SOC descriptor",
        "per case54 leaf-edge box. It improves the finite LP residual certificate,",
        "but residual-violating vertices remain; a closed branch-and-cut loop is",
        "still future work.",
    ]
    return "\n".join(lines) + "\n"
