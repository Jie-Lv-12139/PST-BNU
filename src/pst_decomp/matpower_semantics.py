from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .matpower_case import MatpowerBranch, MatpowerCase, MatpowerGenerator


@dataclass(frozen=True)
class AffineGeneratorLimit:
    slope: float
    intercept: float

    def value(self, active_power_mw: float) -> float:
        return float(self.slope * float(active_power_mw) + self.intercept)


def supported_angle_interval(
    branch: MatpowerBranch,
) -> tuple[float, float] | None:
    """Return the finite angle interval supported by the c/s formulation.

    MATPOWER uses both zero/zero and the +/-360 sentinels for an unconstrained
    branch. One-sided sentinel intervals are kept explicit rather than silently
    replacing them with a stronger tan half-space.
    """

    lower = float(branch.angle_min_deg)
    upper = float(branch.angle_max_deg)
    if (abs(lower) <= 1e-12 and abs(upper) <= 1e-12) or (
        lower <= -360.0 and upper >= 360.0
    ):
        return None
    if lower <= -360.0 or upper >= 360.0:
        raise NotImplementedError(
            "one-sided MATPOWER angle sentinels are not supported by the c/s formulation"
        )
    if lower <= -90.0 or upper >= 90.0:
        raise NotImplementedError(
            "finite MATPOWER angle bounds must lie strictly inside +/-90 degrees"
        )
    return lower, upper


def generator_capability_lines(
    generator: MatpowerGenerator,
) -> tuple[AffineGeneratorLimit, AffineGeneratorLimit] | tuple[()]:
    if generator.pc2_mw <= generator.pc1_mw + 1e-12:
        return ()
    width = generator.pc2_mw - generator.pc1_mw
    upper_slope = (generator.qc2_max_mvar - generator.qc1_max_mvar) / width
    lower_slope = (generator.qc2_min_mvar - generator.qc1_min_mvar) / width
    upper = AffineGeneratorLimit(
        upper_slope,
        generator.qc1_max_mvar - upper_slope * generator.pc1_mw,
    )
    lower = AffineGeneratorLimit(
        lower_slope,
        generator.qc1_min_mvar - lower_slope * generator.pc1_mw,
    )
    return upper, lower


def dispatchable_load_power_factor_ratio(
    generator: MatpowerGenerator,
) -> float | None:
    if generator.pmin_mw >= -1e-12 or abs(generator.pmax_mw) > 1e-12:
        return None
    if abs(generator.qmax_mvar) <= 1e-12 and abs(generator.qmin_mvar) > 1e-12:
        return float(generator.qmin_mvar / generator.pmin_mw)
    if abs(generator.qmin_mvar) <= 1e-12 and abs(generator.qmax_mvar) > 1e-12:
        return float(generator.qmax_mvar / generator.pmin_mw)
    raise ValueError(
        "dispatchable load must have exactly one zero reactive-power limit"
    )


def evaluate_generator_costs(
    case: MatpowerCase,
    pg_mw: Sequence[float],
    qg_mvar: Sequence[float],
) -> float:
    generator_count = len(case.generators)
    if len(pg_mw) != generator_count or len(qg_mvar) != generator_count:
        raise ValueError("generator value width does not match the MATPOWER case")
    active_costs = case.generator_costs[:generator_count]
    reactive_costs = case.generator_costs[generator_count:]
    total = sum(
        cost.evaluate(pg_mw[idx])
        for idx, (generator, cost) in enumerate(zip(case.generators, active_costs))
        if generator.status > 0
    )
    if reactive_costs:
        total += sum(
            cost.evaluate(qg_mvar[idx])
            for idx, (generator, cost) in enumerate(zip(case.generators, reactive_costs))
            if generator.status > 0
        )
    return float(total)
