from __future__ import annotations

import cmath
import math
from dataclasses import dataclass

from .case54 import Case54Data


@dataclass(frozen=True)
class Case54ACConfig:
    pst_from_node: int
    pst_to_node: int
    tap_values: tuple[int, ...]
    step_deg: float
    load_scale: float
    max_iterations: int
    tolerance: float
    loss_weight: float
    voltage_weight: float
    angle_weight: float
    tap_weight: float

    @classmethod
    def smoke(
        cls,
        tap_values: tuple[int, ...] = (-2, -1, 0, 1, 2),
        load_scale: float = 0.05,
    ) -> Case54ACConfig:
        return cls(
            pst_from_node=51,
            pst_to_node=1,
            tap_values=tuple(int(tap) for tap in tap_values),
            step_deg=2.5,
            load_scale=float(load_scale),
            max_iterations=14,
            tolerance=1e-8,
            loss_weight=1.0,
            voltage_weight=2.0,
            angle_weight=0.1,
            tap_weight=0.002,
        )

    def tap_angle(self, tap: int) -> float:
        if tap not in self.tap_values:
            raise ValueError(f"tap {tap} is outside the configured domain")
        return math.radians(float(tap) * self.step_deg)


@dataclass(frozen=True)
class Case54ACResult:
    tap: int
    status: str
    max_residual: float
    v_min: float
    v_max: float
    real_loss: float
    mean_abs_angle: float
    objective: float
    iterations: int
    node_order: tuple[int, ...]
    voltages: tuple[complex, ...]


@dataclass(frozen=True)
class Case54TapOptimizationResult:
    status: str
    best_tap: int | None
    objective: float
    candidates: tuple[Case54ACResult, ...]


def _node_order(case: Case54Data) -> tuple[int, ...]:
    return tuple(sorted(case.nodes))


def _series_y(case: Case54Data, length_km: float) -> complex:
    r = case.params["R_PER_KILO"] * length_km
    x = case.params["X_PER_KILO"] * length_km
    if "LINE_LENGTHS_TIMES" in case.params:
        r *= case.params["LINE_LENGTHS_TIMES"]
        x *= case.params["LINE_LENGTHS_TIMES"]
    r /= case.params["Z_BASE"]
    x /= case.params["Z_BASE"]
    return 1.0 / complex(r, x)


def build_ybus(
    case: Case54Data,
    config: Case54ACConfig,
    tap: int,
) -> tuple[tuple[complex, ...], ...]:
    order = _node_order(case)
    pos = {node_id: idx for idx, node_id in enumerate(order)}
    ybus = [[0j for _ in order] for _ in order]
    alpha = config.tap_angle(tap)

    for branch in case.branches:
        f_idx = pos[branch.from_node]
        t_idx = pos[branch.to_node]
        y = _series_y(case, branch.length_km)
        ybus[f_idx][f_idx] += y
        ybus[t_idx][t_idx] += y
        if (
            branch.from_node == config.pst_from_node
            and branch.to_node == config.pst_to_node
        ):
            ybus[f_idx][t_idx] += -y * cmath.exp(1j * alpha)
            ybus[t_idx][f_idx] += -y * cmath.exp(-1j * alpha)
        else:
            ybus[f_idx][t_idx] += -y
            ybus[t_idx][f_idx] += -y
    return tuple(tuple(row) for row in ybus)


def _load_pq(case: Case54Data, config: Case54ACConfig) -> dict[int, tuple[float, float]]:
    pf = float(case.params.get("POWER_FACTOR", 0.9))
    q_ratio = math.sqrt(max(0.0, 1.0 - pf * pf))
    s_base = float(case.params.get("S_BASE", 1.0))
    loads = {}
    for node_id, node in case.nodes.items():
        s_mva = node.load_kva / 1000.0 * config.load_scale
        loads[node_id] = (s_mva * pf / s_base, s_mva * q_ratio / s_base)
    return loads


def _voltages(
    order: tuple[int, ...],
    source_nodes: tuple[int, ...],
    source_vm: float,
    values: list[float],
) -> list[complex]:
    pq_nodes = tuple(node for node in order if node not in source_nodes)
    count = len(pq_nodes)
    voltages = []
    for node_id in order:
        if node_id in source_nodes:
            voltages.append(complex(source_vm, 0.0))
        else:
            idx = pq_nodes.index(node_id)
            theta = values[idx]
            vm = values[count + idx]
            voltages.append(vm * cmath.exp(1j * theta))
    return voltages


def _mismatch(
    case: Case54Data,
    config: Case54ACConfig,
    ybus: tuple[tuple[complex, ...], ...],
    values: list[float],
) -> list[float]:
    order = _node_order(case)
    pq_nodes = tuple(node for node in order if node not in case.source_nodes)
    loads = _load_pq(case, config)
    voltages = _voltages(order, case.source_nodes, case.params["V_SUBSTATION"], values)
    result = []
    injections = []
    for i, voltage in enumerate(voltages):
        current = sum(yij * vj for yij, vj in zip(ybus[i], voltages))
        injections.append(voltage * current.conjugate())
    for node_id in pq_nodes:
        idx = order.index(node_id)
        p_load, q_load = loads[node_id]
        result.append(injections[idx].real + p_load)
        result.append(injections[idx].imag + q_load)
    return result


def _solve_dense(matrix: list[list[float]], rhs: list[float]) -> list[float] | None:
    n = len(rhs)
    aug = [row[:] + [rhs[i]] for i, row in enumerate(matrix)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda row: abs(aug[row][col]))
        if abs(aug[pivot][col]) < 1e-12:
            return None
        aug[col], aug[pivot] = aug[pivot], aug[col]
        scale = aug[col][col]
        for j in range(col, n + 1):
            aug[col][j] /= scale
        for row in range(n):
            if row == col:
                continue
            factor = aug[row][col]
            if factor == 0.0:
                continue
            for j in range(col, n + 1):
                aug[row][j] -= factor * aug[col][j]
    return [aug[i][n] for i in range(n)]


def _jacobian(
    case: Case54Data,
    config: Case54ACConfig,
    ybus: tuple[tuple[complex, ...], ...],
    values: list[float],
    base: list[float],
) -> list[list[float]]:
    n = len(values)
    jac = [[0.0 for _ in range(n)] for _ in range(n)]
    for col in range(n):
        step = 1e-6
        perturbed = values[:]
        perturbed[col] += step
        shifted = _mismatch(case, config, ybus, perturbed)
        for row in range(n):
            jac[row][col] = (shifted[row] - base[row]) / step
    return jac


def solve_case54_fixed_tap(
    case: Case54Data,
    config: Case54ACConfig,
    tap: int,
) -> Case54ACResult:
    order = _node_order(case)
    pq_nodes = tuple(node for node in order if node not in case.source_nodes)
    ybus = build_ybus(case, config, tap)
    values = [0.0 for _ in pq_nodes] + [case.params["V_SUBSTATION"] for _ in pq_nodes]
    status = "non_converged"
    residual = float("inf")
    iterations = 0

    for iterations in range(1, config.max_iterations + 1):
        mis = _mismatch(case, config, ybus, values)
        residual = max(abs(item) for item in mis)
        if residual <= config.tolerance:
            status = "converged"
            break
        jac = _jacobian(case, config, ybus, values, mis)
        step = _solve_dense(jac, [-item for item in mis])
        if step is None:
            break
        for idx, delta in enumerate(step):
            limit = 0.15 if idx < len(pq_nodes) else 0.05
            values[idx] += max(-limit, min(limit, delta))

    voltages = _voltages(order, case.source_nodes, case.params["V_SUBSTATION"], values)
    magnitudes = [abs(v) for v in voltages]
    angles = [cmath.phase(v) for v in voltages]
    injections = []
    for i, voltage in enumerate(voltages):
        current = sum(yij * vj for yij, vj in zip(ybus[i], voltages))
        injections.append(voltage * current.conjugate())
    real_loss = sum(item.real for item in injections)
    v_dev = max(abs(vm - 1.0) for vm in magnitudes)
    mean_angle = sum(abs(angle) for angle in angles) / len(angles)
    objective = (
        config.loss_weight * max(0.0, real_loss)
        + config.voltage_weight * v_dev
        + config.angle_weight * mean_angle
        + config.tap_weight * abs(tap)
        + 1000.0 * residual
    )
    return Case54ACResult(
        tap=tap,
        status=status,
        max_residual=float(residual),
        v_min=min(magnitudes),
        v_max=max(magnitudes),
        real_loss=float(real_loss),
        mean_abs_angle=float(mean_angle),
        objective=float(objective),
        iterations=iterations,
        node_order=order,
        voltages=tuple(voltages),
    )


def enumerate_case54_taps(
    case: Case54Data,
    config: Case54ACConfig,
) -> tuple[Case54ACResult, ...]:
    return tuple(solve_case54_fixed_tap(case, config, tap) for tap in config.tap_values)


def optimize_case54_tap(
    case: Case54Data,
    config: Case54ACConfig,
) -> Case54TapOptimizationResult:
    candidates = enumerate_case54_taps(case, config)
    feasible = tuple(item for item in candidates if item.status == "converged")
    if not feasible:
        return Case54TapOptimizationResult("infeasible", None, float("inf"), candidates)
    best = min(feasible, key=lambda item: (item.objective, item.tap))
    return Case54TapOptimizationResult("optimal", best.tap, best.objective, candidates)
