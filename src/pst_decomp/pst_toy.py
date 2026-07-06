from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class PSTTapProblem:
    tap_values: tuple[int, ...]
    step_deg: float
    p_target: float
    transfer_scale: float
    max_abs_angle: float
    angle_weight: float
    mismatch_weight: float
    tap_weight: float

    @classmethod
    def sample(cls, p_target: float = 0.35) -> PSTTapProblem:
        return cls(
            tap_values=tuple(range(-6, 7)),
            step_deg=2.5,
            p_target=float(p_target),
            transfer_scale=1.0,
            max_abs_angle=0.5,
            angle_weight=1.0,
            mismatch_weight=1000.0,
            tap_weight=0.002,
        )

    def tap_angle(self, tap: int) -> float:
        if tap not in self.tap_values:
            raise ValueError(f"tap {tap} is outside the configured tap domain")
        return math.radians(float(tap) * self.step_deg)


@dataclass(frozen=True)
class PSTSubproblemResult:
    tap: int
    status: str
    angle_delta: float
    tap_angle: float
    power_flow: float
    residual: float
    objective: float


@dataclass(frozen=True)
class PSTOptimizationResult:
    status: str
    best_tap: int | None
    objective: float
    angle_delta: float
    power_flow: float
    residual: float
    candidates: tuple[PSTSubproblemResult, ...]


def _objective(
    problem: PSTTapProblem,
    tap: int,
    angle_delta: float,
    residual: float,
) -> float:
    return float(
        problem.angle_weight * abs(angle_delta)
        + problem.mismatch_weight * abs(residual)
        + problem.tap_weight * abs(tap)
    )


def _flow(problem: PSTTapProblem, angle_delta: float, alpha: float) -> float:
    return float(problem.transfer_scale * math.sin(angle_delta - alpha))


def solve_fixed_tap(problem: PSTTapProblem, tap: int) -> PSTSubproblemResult:
    if problem.transfer_scale <= 0.0:
        raise ValueError("transfer_scale must be positive")

    alpha = problem.tap_angle(tap)
    ratio = problem.p_target / problem.transfer_scale
    if abs(ratio) > 1.0:
        edge_angle = math.copysign(math.pi / 2.0, ratio)
        angle_delta = alpha + edge_angle
        power_flow = _flow(problem, angle_delta, alpha)
        residual = abs(problem.p_target - power_flow)
        return PSTSubproblemResult(
            tap=tap,
            status="infeasible",
            angle_delta=float(angle_delta),
            tap_angle=float(alpha),
            power_flow=float(power_flow),
            residual=float(residual),
            objective=_objective(problem, tap, angle_delta, residual),
        )

    angle_delta = alpha + math.asin(ratio)
    power_flow = _flow(problem, angle_delta, alpha)
    residual = abs(problem.p_target - power_flow)
    angle_violation = max(0.0, abs(angle_delta) - problem.max_abs_angle)
    status = "feasible" if angle_violation <= 1e-10 else "infeasible"
    effective_residual = residual + angle_violation
    return PSTSubproblemResult(
        tap=tap,
        status=status,
        angle_delta=float(angle_delta),
        tap_angle=float(alpha),
        power_flow=float(power_flow),
        residual=float(effective_residual),
        objective=_objective(problem, tap, angle_delta, effective_residual),
    )


def enumerate_taps(problem: PSTTapProblem) -> tuple[PSTSubproblemResult, ...]:
    return tuple(solve_fixed_tap(problem, tap) for tap in problem.tap_values)


def optimize_taps(problem: PSTTapProblem) -> PSTOptimizationResult:
    candidates = enumerate_taps(problem)
    feasible = tuple(item for item in candidates if item.status == "feasible")
    if not feasible:
        best_infeasible = min(candidates, key=lambda item: (item.residual, item.tap))
        return PSTOptimizationResult(
            status="infeasible",
            best_tap=None,
            objective=float("inf"),
            angle_delta=best_infeasible.angle_delta,
            power_flow=best_infeasible.power_flow,
            residual=best_infeasible.residual,
            candidates=candidates,
        )

    best = min(feasible, key=lambda item: (item.objective, item.tap))
    return PSTOptimizationResult(
        status="optimal",
        best_tap=best.tap,
        objective=best.objective,
        angle_delta=best.angle_delta,
        power_flow=best.power_flow,
        residual=best.residual,
        candidates=candidates,
    )


def tap_table_rows(
    candidates: Sequence[PSTSubproblemResult],
) -> tuple[tuple[int, str, float, float, float, float], ...]:
    return tuple(
        (
            item.tap,
            item.status,
            item.angle_delta,
            item.power_flow,
            item.residual,
            item.objective,
        )
        for item in candidates
    )
