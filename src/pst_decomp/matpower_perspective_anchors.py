from __future__ import annotations

from itertools import combinations, product
from math import isfinite


def normalise_perspective_anchor(study, y_anchor) -> tuple[float, ...]:
    try:
        y = tuple(float(value) for value in y_anchor)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("perspective anchor must contain finite numbers") from exc
    layout = study.selector_layout
    if len(y) != layout.width:
        raise ValueError("perspective anchor width must match the selector layout")
    if any(not isfinite(value) or value < 0.0 for value in y):
        raise ValueError("perspective anchor must be finite and nonnegative")
    if any(
        abs(sum(y[layout.block_slice(device_index)]) - 1.0) > 1e-8
        for device_index in range(len(layout.block_sizes))
    ):
        raise ValueError("each perspective anchor block must sum to one")
    return y


def factorized_perspective_anchors(
    layout,
    core_weight: float,
    max_interaction_order: int = 1,
) -> tuple[tuple[float, ...], ...]:
    try:
        weight = float(core_weight)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("core weight must be finite") from exc
    if not isfinite(weight):
        raise ValueError("core weight must be finite")
    nontrivial_sizes = tuple(size for size in layout.block_sizes if size > 1)
    if any(not 1.0 / size < weight < 1.0 for size in nontrivial_sizes):
        raise ValueError("core weight must lie between local uniform and one")
    if (
        isinstance(max_interaction_order, bool)
        or not isinstance(max_interaction_order, int)
        or max_interaction_order <= 0
    ):
        raise ValueError("perspective anchor interaction order must be positive")
    nontrivial_indices = tuple(
        index for index, size in enumerate(layout.block_sizes) if size > 1
    )
    if max_interaction_order > max(1, len(nontrivial_indices)):
        raise ValueError(
            "perspective anchor interaction order exceeds nontrivial blocks"
        )

    uniform = tuple(
        1.0 / size
        for size in layout.block_sizes
        for _ in range(size)
    )
    anchors = [uniform]
    for order in range(1, max_interaction_order + 1):
        for block_indices in combinations(nontrivial_indices, order):
            level_ranges = tuple(
                range(layout.block_sizes[index]) for index in block_indices
            )
            for selected_levels in product(*level_ranges):
                selected = dict(zip(block_indices, selected_levels))
                anchors.append(tuple(
                    (
                        weight
                        if selected.get(block_index) == local_index
                        else (1.0 - weight) / (size - 1)
                        if block_index in selected
                        else 1.0 / size
                    )
                    for block_index, size in enumerate(layout.block_sizes)
                    for local_index in range(size)
                ))
    return tuple(anchors)
