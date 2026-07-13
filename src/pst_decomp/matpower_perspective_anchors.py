from __future__ import annotations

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

    uniform = tuple(
        1.0 / size
        for size in layout.block_sizes
        for _ in range(size)
    )
    heavy = tuple(
        tuple(
            (
                weight
                if block_index == device_index and index == local_index
                else (1.0 - weight) / (size - 1)
                if block_index == device_index
                else 1.0 / size
            )
            for block_index, size in enumerate(layout.block_sizes)
            for index in range(size)
        )
        for device_index, device_size in enumerate(layout.block_sizes)
        if device_size > 1
        for local_index in range(device_size)
    )
    return (uniform,) + heavy
