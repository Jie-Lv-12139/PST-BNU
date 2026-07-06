from __future__ import annotations

import cmath
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class TwoBusCase:
    r: float
    x: float
    p_load: float
    q_load: float
    tap_values: tuple[int, ...]
    step_deg: float
    slack_vm: float = 1.0
    min_vm: float = 0.85
    max_vm: float = 1.10
    initial_theta: float = -0.05
    initial_vm: float = 0.98
    loss_weight: float = 1.0
    angle_weight: float = 1.0
    voltage_weight: float = 0.2
    tap_weight: float = 0.002

    @classmethod
    def sample(
        cls,
        p_load: float = 0.55,
        q_load: float = 0.20,
    ) -> TwoBusCase:
        return cls(
            r=0.02,
            x=0.12,
            p_load=float(p_load),
            q_load=float(q_load),
            tap_values=tuple(range(-6, 7)),
            step_deg=2.5,
        )

    def tap_angle(self, tap: int) -> float:
        if tap not in self.tap_values:
            raise ValueError(f"tap {tap} is outside the configured domain")
        return math.radians(float(tap) * self.step_deg)


@dataclass(frozen=True)
class ACPFResult:
    tap: int
    status: str
    theta_pq: float
    vm_pq: float
    p_injection: float
    q_injection: float
    real_loss: float
    max_residual: float
    objective: float
    iterations: int


@dataclass(frozen=True)
class ACTapOptimizationResult:
    status: str
    best_tap: int | None
    objective: float
    theta_pq: float
    vm_pq: float
    real_loss: float
    max_residual: float
    candidates: tuple[ACPFResult, ...]


def _series_admittance(case: TwoBusCase) -> complex:
    denom = case.r * case.r + case.x * case.x
    if denom <= 0.0:
        raise ValueError("branch impedance must be nonzero")
    return complex(case.r, -case.x) / denom


def _voltages(case: TwoBusCase, theta: float, vm: float) -> tuple[complex, complex]:
    return (
        complex(case.slack_vm, 0.0),
        vm * cmath.exp(1j * theta),
    )


def _ybus(case: TwoBusCase, alpha: float) -> tuple[tuple[complex, complex], ...]:
    y = _series_admittance(case)
    return (
        (y, -y * cmath.exp(1j * alpha)),
        (-y * cmath.exp(-1j * alpha), y),
    )


def _injections(
    case: TwoBusCase,
    alpha: float,
    theta: float,
    vm: float,
) -> tuple[complex, complex]:
    v0, v1 = _voltages(case, theta, vm)
    y = _ybus(case, alpha)
    i0 = y[0][0] * v0 + y[0][1] * v1
    i1 = y[1][0] * v0 + y[1][1] * v1
    return v0 * i0.conjugate(), v1 * i1.conjugate()


def _mismatch(
    case: TwoBusCase,
    alpha: float,
    theta: float,
    vm: float,
) -> tuple[float, float]:
    _, s1 = _injections(case, alpha, theta, vm)
    return s1.real + case.p_load, s1.imag + case.q_load


def _solve_2x2(
    a11: float,
    a12: float,
    a21: float,
    a22: float,
    b1: float,
    b2: float,
) -> tuple[float, float] | None:
    det = a11 * a22 - a12 * a21
    if abs(det) < 1e-12:
        return None
    return ((b1 * a22 - a12 * b2) / det, (a11 * b2 - b1 * a21) / det)


def _objective(
    case: TwoBusCase,
    tap: int,
    theta: float,
    vm: float,
    real_loss: float,
    residual: float,
) -> float:
    return float(
        case.loss_weight * max(0.0, real_loss)
        + case.angle_weight * abs(theta)
        + case.voltage_weight * abs(vm - 1.0)
        + case.tap_weight * abs(tap)
        + 1000.0 * residual
    )


def solve_fixed_tap_ac(
    case: TwoBusCase,
    tap: int,
    *,
    max_iterations: int = 30,
    tolerance: float = 1e-9,
) -> ACPFResult:
    alpha = case.tap_angle(tap)
    theta = case.initial_theta - alpha
    vm = case.initial_vm
    status = "non_converged"
    residual = float("inf")
    iterations = 0

    for iterations in range(1, max_iterations + 1):
        p_mis, q_mis = _mismatch(case, alpha, theta, vm)
        residual = max(abs(p_mis), abs(q_mis))
        if residual <= tolerance:
            status = "converged"
            break

        h_theta = 1e-6
        h_vm = 1e-6
        p_th, q_th = _mismatch(case, alpha, theta + h_theta, vm)
        p_vm, q_vm = _mismatch(case, alpha, theta, vm + h_vm)
        j11 = (p_th - p_mis) / h_theta
        j21 = (q_th - q_mis) / h_theta
        j12 = (p_vm - p_mis) / h_vm
        j22 = (q_vm - q_mis) / h_vm
        step = _solve_2x2(j11, j12, j21, j22, -p_mis, -q_mis)
        if step is None:
            break

        d_theta, d_vm = step
        theta += max(-0.25, min(0.25, d_theta))
        vm += max(-0.10, min(0.10, d_vm))
        if vm <= 0.05 or abs(theta) > math.pi:
            break

    s0, s1 = _injections(case, alpha, theta, vm)
    raw_residual = max(abs(s1.real + case.p_load), abs(s1.imag + case.q_load))
    voltage_violation = max(0.0, case.min_vm - vm, vm - case.max_vm)
    residual = max(raw_residual, voltage_violation)
    if status == "converged" and voltage_violation > 1e-8:
        status = "limit_violation"

    real_loss = float(s0.real + s1.real)
    return ACPFResult(
        tap=tap,
        status=status,
        theta_pq=float(theta),
        vm_pq=float(vm),
        p_injection=float(s1.real),
        q_injection=float(s1.imag),
        real_loss=real_loss,
        max_residual=float(residual),
        objective=_objective(case, tap, theta, vm, real_loss, residual),
        iterations=iterations,
    )


def enumerate_ac_taps(case: TwoBusCase) -> tuple[ACPFResult, ...]:
    return tuple(solve_fixed_tap_ac(case, tap) for tap in case.tap_values)


def optimize_ac_taps(case: TwoBusCase) -> ACTapOptimizationResult:
    candidates = enumerate_ac_taps(case)
    feasible = tuple(item for item in candidates if item.status == "converged")
    if not feasible:
        best = min(candidates, key=lambda item: (item.max_residual, item.tap))
        return ACTapOptimizationResult(
            status="infeasible",
            best_tap=None,
            objective=float("inf"),
            theta_pq=best.theta_pq,
            vm_pq=best.vm_pq,
            real_loss=best.real_loss,
            max_residual=best.max_residual,
            candidates=candidates,
        )

    best = min(feasible, key=lambda item: (item.objective, item.tap))
    return ACTapOptimizationResult(
        status="optimal",
        best_tap=best.tap,
        objective=best.objective,
        theta_pq=best.theta_pq,
        vm_pq=best.vm_pq,
        real_loss=best.real_loss,
        max_residual=best.max_residual,
        candidates=candidates,
    )
