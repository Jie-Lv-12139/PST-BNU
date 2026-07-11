from __future__ import annotations

from dataclasses import dataclass

from .ring_ac_pst import RingACCase
from .ring_cycle_mccormick import (
    RingCycleMcCormickCut,
    separate_ring_cycle_discretized_mccormick_cuts,
    separate_ring_cycle_mccormick_cuts,
)
from .ring_cycle_sdp import RingCycleSDPCut, separate_ring_cycle_sdp_cuts
from .spatial_branching import Bounds


@dataclass(frozen=True)
class RingCycleMSSeparation:
    source: str
    mccormick_cuts: tuple[RingCycleMcCormickCut, ...]
    sdp_cuts: tuple[RingCycleSDPCut, ...]

    @property
    def cut_count(self) -> int:
        return len(self.mccormick_cuts) + len(self.sdp_cuts)

    @property
    def max_violation(self) -> float:
        return max(
            (
                cut.violation
                for cut in self.mccormick_cuts + self.sdp_cuts
            ),
            default=0.0,
        )


def separate_ring_cycle_ms_cuts(
    case: RingACCase,
    bounds: Bounds,
    c_values: tuple[float, ...],
    s_values: tuple[float, ...],
    v_sq_values: tuple[float, ...],
    *,
    tolerance: float = 1e-7,
    cut_id_prefix: str = "cycle_ms_sep_ring_0",
    use_discretized_mccormick: bool = False,
) -> RingCycleMSSeparation:
    mccormick_separator = (
        separate_ring_cycle_discretized_mccormick_cuts
        if use_discretized_mccormick
        else separate_ring_cycle_mccormick_cuts
    )
    mccormick_cuts = mccormick_separator(
        case,
        bounds,
        c_values,
        s_values,
        v_sq_values,
        tolerance=tolerance,
        cut_id_prefix=f"{cut_id_prefix}_m",
    )
    sdp_cuts = separate_ring_cycle_sdp_cuts(
        case,
        c_values,
        s_values,
        v_sq_values,
        tolerance=tolerance,
        cut_id_prefix=f"{cut_id_prefix}_s",
    )
    return RingCycleMSSeparation(
        source="kocuk_sep_ms_cycle_mccormick_sdp",
        mccormick_cuts=mccormick_cuts,
        sdp_cuts=sdp_cuts,
    )
