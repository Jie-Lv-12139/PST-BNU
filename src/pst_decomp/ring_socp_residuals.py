from __future__ import annotations

from .ring_ac_pst import RingACCase, _ybus


def _numeric_w(
    case: RingACCase,
    from_bus: int,
    to_bus: int,
    v_values: tuple[float, ...],
    c_values: tuple[float, ...],
    s_values: tuple[float, ...],
) -> tuple[float, float]:
    if from_bus == to_bus:
        return v_values[from_bus], 0.0
    for idx, branch in enumerate(case.branches):
        if branch.from_bus == from_bus and branch.to_bus == to_bus:
            return c_values[idx], s_values[idx]
        if branch.from_bus == to_bus and branch.to_bus == from_bus:
            return c_values[idx], -s_values[idx]
    raise ValueError(f"missing branch {from_bus}->{to_bus}")


def ring_lifted_residuals(
    case: RingACCase,
    tap: int,
    v_values: tuple[float, ...],
    c_values: tuple[float, ...],
    s_values: tuple[float, ...],
) -> tuple[float, float, float]:
    ybus = _ybus(case, tap)
    max_p = 0.0
    max_q = 0.0
    for node in range(1, case.bus_count):
        p_value = 0.0
        q_value = 0.0
        for other in range(case.bus_count):
            y_value = ybus[node][other]
            if abs(y_value) == 0.0:
                continue
            c_item, s_item = _numeric_w(case, node, other, v_values, c_values, s_values)
            p_value += y_value.real * c_item + y_value.imag * s_item
            q_value += y_value.real * s_item - y_value.imag * c_item
        p_load, q_load = case.pq_loads[node]
        max_p = max(max_p, abs(p_value + p_load))
        max_q = max(max_q, abs(q_value + q_load))
    max_soc = 0.0
    for idx, branch in enumerate(case.branches):
        lhs = c_values[idx] * c_values[idx] + s_values[idx] * s_values[idx]
        rhs = v_values[branch.from_bus] * v_values[branch.to_bus]
        max_soc = max(max_soc, max(0.0, lhs - rhs))
    return max_p, max_q, max_soc
