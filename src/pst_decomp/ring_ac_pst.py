from __future__ import annotations

import cmath
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class RingBranch:
    from_bus: int
    to_bus: int
    r: float
    x: float
    has_pst: bool = False


@dataclass(frozen=True)
class RingACCase:
    branches: tuple[RingBranch, ...]
    pq_loads: tuple[tuple[float, float], ...]
    tap_values: tuple[int, ...]
    step_deg: float
    tap_weight: float
    loss_weight: float
    angle_weight: float
    voltage_weight: float
    initial_values: tuple[float, ...]
    cycle_family_mode: str = "all_simple"

    @property
    def bus_count(self) -> int:
        return 1 + max(max(branch.from_bus, branch.to_bus) for branch in self.branches)

    @property
    def branch_count(self) -> int:
        return len(self.branches)

    @classmethod
    def sample(cls) -> RingACCase:
        return cls(
            branches=(
                RingBranch(0, 1, 0.01, 0.10, True),
                RingBranch(1, 2, 0.015, 0.12, False),
                RingBranch(2, 0, 0.02, 0.18, False),
            ),
            pq_loads=((0.0, 0.0), (1.0, 0.25), (-0.2, -0.02)),
            tap_values=tuple(range(-6, 7)),
            step_deg=2.5,
            tap_weight=0.0,
            loss_weight=1.0,
            angle_weight=0.1,
            voltage_weight=0.1,
            initial_values=(-0.05, -0.03, 0.98, 0.99),
        )

    def tap_angle(self, tap: int) -> float:
        if tap not in self.tap_values:
            raise ValueError(f"tap {tap} is outside the configured tap domain")
        return math.radians(float(tap) * self.step_deg)


@dataclass(frozen=True)
class RingACPFTapResult:
    tap: int
    status: str
    theta_1: float
    theta_2: float
    vm_1: float
    vm_2: float
    real_loss: float
    max_residual: float
    objective: float
    iterations: int
    theta_values: tuple[float, ...]
    vm_values: tuple[float, ...]


@dataclass(frozen=True)
class RingACPSTOptimizationResult:
    case: RingACCase
    status: str
    best_tap: int | None
    objective: float
    max_residual: float
    zero_tap_objective: float
    candidates: tuple[RingACPFTapResult, ...]


def _series_y(branch: RingBranch) -> complex:
    denom = branch.r * branch.r + branch.x * branch.x
    if denom <= 0.0:
        raise ValueError("branch impedance must be nonzero")
    return complex(branch.r, -branch.x) / denom


def _ybus(case: RingACCase, tap: int) -> tuple[tuple[complex, ...], ...]:
    alpha = case.tap_angle(tap)
    ybus = [[0j for _ in range(case.bus_count)] for _ in range(case.bus_count)]
    for branch in case.branches:
        y = _series_y(branch)
        f_idx = branch.from_bus
        t_idx = branch.to_bus
        ybus[f_idx][f_idx] += y
        ybus[t_idx][t_idx] += y
        if branch.has_pst:
            ybus[f_idx][t_idx] += -y * cmath.exp(1j * alpha)
            ybus[t_idx][f_idx] += -y * cmath.exp(-1j * alpha)
        else:
            ybus[f_idx][t_idx] += -y
            ybus[t_idx][f_idx] += -y
    return tuple(tuple(row) for row in ybus)


def _state_width(case: RingACCase) -> int:
    return 2 * (case.bus_count - 1)


def _split_state(
    case: RingACCase,
    values: tuple[float, ...],
) -> tuple[tuple[float, ...], tuple[float, ...]]:
    width = case.bus_count - 1
    if len(values) != 2 * width:
        raise ValueError("AC state width must be twice the non-slack bus count")
    return tuple(values[:width]), tuple(values[width:])


def _voltages(case: RingACCase, values: tuple[float, ...]) -> tuple[complex, ...]:
    angles, magnitudes = _split_state(case, values)
    return (complex(1.0, 0.0),) + tuple(
        magnitude * cmath.exp(1j * angle)
        for angle, magnitude in zip(angles, magnitudes)
    )


def _injections(
    case: RingACCase,
    tap: int,
    values: tuple[float, ...],
) -> tuple[complex, ...]:
    volts = _voltages(case, values)
    ybus = _ybus(case, tap)
    return tuple(
        volts[idx] * sum(yij * vj for yij, vj in zip(row, volts)).conjugate()
        for idx, row in enumerate(ybus)
    )


def _mismatch(
    case: RingACCase,
    tap: int,
    values: tuple[float, ...],
) -> tuple[float, ...]:
    injections = _injections(case, tap, values)
    rows: tuple[float, ...] = ()
    for bus_idx in range(1, case.bus_count):
        p_load, q_load = case.pq_loads[bus_idx]
        rows = rows + (
            injections[bus_idx].real + p_load,
            injections[bus_idx].imag + q_load,
        )
    return rows


def _solve_dense(matrix: list[list[float]], rhs: list[float]) -> list[float] | None:
    n = len(rhs)
    aug = [row[:] + [rhs[idx]] for idx, row in enumerate(matrix)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda row: abs(aug[row][col]))
        if abs(aug[pivot][col]) < 1e-12:
            return None
        aug[col], aug[pivot] = aug[pivot], aug[col]
        scale = aug[col][col]
        for idx in range(col, n + 1):
            aug[col][idx] /= scale
        for row in range(n):
            if row == col:
                continue
            factor = aug[row][col]
            for idx in range(col, n + 1):
                aug[row][idx] -= factor * aug[col][idx]
    return [aug[idx][n] for idx in range(n)]


def _objective(
    case: RingACCase,
    tap: int,
    values: tuple[float, ...],
    real_loss: float,
    residual: float,
) -> float:
    angles, magnitudes = _split_state(case, values)
    mean_angle = (
        sum(abs(angle) for angle in angles) / len(angles)
        if angles else 0.0
    )
    max_vdev = 0.5 * max(
        (abs(magnitude * magnitude - 1.0) for magnitude in magnitudes),
        default=0.0,
    )
    return float(
        case.loss_weight * max(0.0, real_loss)
        + case.angle_weight * mean_angle
        + case.voltage_weight * max_vdev
        + 1000.0 * residual
    )


def solve_ring_fixed_tap(
    case: RingACCase,
    tap: int,
    *,
    max_iterations: int = 40,
    tolerance: float = 1e-9,
) -> RingACPFTapResult:
    if len(case.pq_loads) != case.bus_count:
        raise ValueError("pq_loads width must match bus_count")
    if len(case.initial_values) != _state_width(case):
        raise ValueError("initial_values width must match AC state width")
    values = list(case.initial_values)
    residual = float("inf")
    status = "non_converged"
    iterations = 0
    for iterations in range(1, max_iterations + 1):
        mismatch = _mismatch(case, tap, tuple(values))
        residual = max(abs(item) for item in mismatch)
        if residual <= tolerance:
            status = "converged"
            break
        jacobian: list[list[float]] = [[0.0 for _ in values] for _ in values]
        for col in range(len(values)):
            shifted = values[:]
            shifted[col] += 1e-6
            shifted_mismatch = _mismatch(case, tap, tuple(shifted))
            for row in range(len(values)):
                jacobian[row][col] = (shifted_mismatch[row] - mismatch[row]) / 1e-6
        step = _solve_dense(jacobian, [-item for item in mismatch])
        if step is None:
            break
        angle_width = case.bus_count - 1
        for idx, delta in enumerate(step):
            limit = 0.2 if idx < angle_width else 0.08
            values[idx] += max(-limit, min(limit, delta))
        if any(value <= 0.2 for value in values[angle_width:]):
            break

    final_values = tuple(values)
    injections = _injections(case, tap, final_values)
    real_loss = sum(item.real for item in injections)
    residual = max(abs(item) for item in _mismatch(case, tap, final_values))
    angles, magnitudes = _split_state(case, final_values)
    theta_1 = angles[0] if len(angles) >= 1 else 0.0
    theta_2 = angles[1] if len(angles) >= 2 else 0.0
    vm_1 = magnitudes[0] if len(magnitudes) >= 1 else 1.0
    vm_2 = magnitudes[1] if len(magnitudes) >= 2 else 1.0
    return RingACPFTapResult(
        tap=tap,
        status=status,
        theta_1=float(theta_1),
        theta_2=float(theta_2),
        vm_1=float(vm_1),
        vm_2=float(vm_2),
        real_loss=float(real_loss),
        max_residual=float(residual),
        objective=_objective(case, tap, final_values, real_loss, residual),
        iterations=iterations,
        theta_values=(0.0,) + tuple(float(value) for value in angles),
        vm_values=(1.0,) + tuple(float(value) for value in magnitudes),
    )


def enumerate_ring_taps(case: RingACCase) -> tuple[RingACPFTapResult, ...]:
    return tuple(solve_ring_fixed_tap(case, tap) for tap in case.tap_values)


def optimize_ring_pst_tap(case: RingACCase) -> RingACPSTOptimizationResult:
    candidates = enumerate_ring_taps(case)
    feasible = tuple(item for item in candidates if item.status == "converged")
    zero = next(item for item in candidates if item.tap == 0)
    if not feasible:
        return RingACPSTOptimizationResult(
            case,
            "infeasible",
            None,
            float("inf"),
            min(item.max_residual for item in candidates),
            zero.objective,
            candidates,
        )
    best = min(feasible, key=lambda item: (item.objective, abs(item.tap), item.tap))
    return RingACPSTOptimizationResult(
        case,
        "optimal",
        best.tap,
        best.objective,
        best.max_residual,
        zero.objective,
        candidates,
    )


def render_ring_ac_pst_report(result: RingACPSTOptimizationResult) -> str:
    lines = [
        "# Ring AC PST Validation",
        "",
        f"Status: {'PASS' if result.status == 'optimal' else 'FAIL'}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `small_ring_ac_pst_nonzero_tap`",
        "- limitation: `small ring network numerical evidence; not a full OPF proof`",
        "",
        "## Selected Tap",
        "",
        f"- best_tap: `{result.best_tap}`",
        f"- objective: `{result.objective:.10f}`",
        f"- zero_tap_objective: `{result.zero_tap_objective:.10f}`",
        f"- max_residual: `{result.max_residual:.3e}`",
        "",
        "## Candidate Table",
        "",
        "| tap | status | theta_1 | theta_2 | vm_1 | vm_2 | loss | residual | objective |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in result.candidates:
        lines.append(
            f"| {row.tap} | {row.status} | {row.theta_1:.6f} | {row.theta_2:.6f} | "
            f"{row.vm_1:.6f} | {row.vm_2:.6f} | {row.real_loss:.6e} | "
            f"{row.max_residual:.3e} | {row.objective:.10f} |"
        )
    return "\n".join(lines) + "\n"
