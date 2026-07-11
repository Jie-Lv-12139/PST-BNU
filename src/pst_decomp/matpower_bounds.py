from __future__ import annotations

import math

from .matpower_network import MatpowerPSTCase
from .matpower_semantics import supported_angle_interval
from .spatial_branching import Bounds


def build_matpower_root_bounds(study: MatpowerPSTCase) -> Bounds:
    case = study.network
    positions = {bus.bus_id: idx for idx, bus in enumerate(case.buses)}
    bounds: Bounds = {}
    for branch_idx, branch in enumerate(case.branches):
        if branch.status <= 0:
            bounds[f"cij_{branch_idx}"] = (0.0, 0.0)
            bounds[f"sij_{branch_idx}"] = (0.0, 0.0)
            continue
        from_bus = case.buses[positions[branch.from_bus]]
        to_bus = case.buses[positions[branch.to_bus]]
        product_min = from_bus.vmin * to_bus.vmin
        product_max = from_bus.vmax * to_bus.vmax
        interval = supported_angle_interval(branch)
        if interval is None:
            bounds[f"cij_{branch_idx}"] = (-product_max, product_max)
            bounds[f"sij_{branch_idx}"] = (-product_max, product_max)
            continue
        angle_lo = math.radians(interval[0])
        angle_hi = math.radians(interval[1])
        cosine_min = min(math.cos(angle_lo), math.cos(angle_hi))
        cosine_max = 1.0 if angle_lo <= 0.0 <= angle_hi else max(
            math.cos(angle_lo), math.cos(angle_hi)
        )
        sine_lo = math.sin(angle_lo)
        sine_hi = math.sin(angle_hi)
        if sine_lo >= 0.0:
            s_bounds = (product_min * sine_lo, product_max * sine_hi)
        elif sine_hi <= 0.0:
            s_bounds = (product_max * sine_lo, product_min * sine_hi)
        else:
            s_bounds = (product_max * sine_lo, product_max * sine_hi)
        bounds[f"cij_{branch_idx}"] = (
            product_min * cosine_min,
            product_max * cosine_max,
        )
        bounds[f"sij_{branch_idx}"] = s_bounds
    return bounds
