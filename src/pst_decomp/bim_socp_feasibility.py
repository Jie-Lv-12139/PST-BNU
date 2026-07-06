from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import warnings

import cvxpy as cp

from .case54 import Case54Branch, load_case54
from .case54_ac import Case54ACConfig, _load_pq, _node_order, build_ybus


SOLVED_STATUSES = {"optimal", "optimal_inaccurate"}


@dataclass(frozen=True)
class BIMSOCPFeasibilityResult:
    status: str
    tap: int
    solver_name: str
    solver_status: str
    node_count: int
    branch_count: int
    source_count: int
    objective_value: float
    v_sq_min: float
    v_sq_max: float
    max_p_balance_residual: float
    max_q_balance_residual: float
    max_power_balance_residual: float
    max_soc_violation: float


def _edge_index(branches: tuple[Case54Branch, ...]) -> dict[tuple[int, int], int]:
    index: dict[tuple[int, int], int] = {}
    for idx, branch in enumerate(branches):
        index[(branch.from_node, branch.to_node)] = idx
        index[(branch.to_node, branch.from_node)] = idx
    return index


def _w_expr(
    from_node: int,
    to_node: int,
    branches: tuple[Case54Branch, ...],
    edge_pos: dict[tuple[int, int], int],
    node_pos: dict[int, int],
    v_sq,
    c_var,
    s_var,
):
    if from_node == to_node:
        return v_sq[node_pos[from_node]], 0.0
    idx = edge_pos[(from_node, to_node)]
    branch = branches[idx]
    if branch.from_node == from_node and branch.to_node == to_node:
        return c_var[idx], s_var[idx]
    return c_var[idx], -s_var[idx]


def _balance_exprs(
    node_id: int,
    order: tuple[int, ...],
    ybus: tuple[tuple[complex, ...], ...],
    branches: tuple[Case54Branch, ...],
    edge_pos: dict[tuple[int, int], int],
    node_pos: dict[int, int],
    v_sq,
    c_var,
    s_var,
):
    row_idx = node_pos[node_id]
    p_expr = 0.0
    q_expr = 0.0
    for col_idx, other_id in enumerate(order):
        y_value = ybus[row_idx][col_idx]
        if abs(y_value) == 0.0:
            continue
        c_expr, s_expr = _w_expr(
            node_id,
            other_id,
            branches,
            edge_pos,
            node_pos,
            v_sq,
            c_var,
            s_var,
        )
        p_expr += y_value.real * c_expr + y_value.imag * s_expr
        q_expr += y_value.real * s_expr - y_value.imag * c_expr
    return p_expr, q_expr


def _constraints(case, config, tap: int, v_sq, c_var, s_var):
    order = _node_order(case)
    branches = tuple(case.branches)
    node_pos = {node_id: idx for idx, node_id in enumerate(order)}
    edge_pos = _edge_index(branches)
    ybus = build_ybus(case, config, tap)
    loads = _load_pq(case, config)
    constraints = [v_sq >= 0.81, v_sq <= 1.21]
    for source in case.source_nodes:
        constraints.append(v_sq[node_pos[source]] == case.params["V_SUBSTATION"] ** 2)
    for idx, branch in enumerate(branches):
        i_idx = node_pos[branch.from_node]
        j_idx = node_pos[branch.to_node]
        constraints.append(
            cp.SOC(
                0.5 * (v_sq[i_idx] + v_sq[j_idx]),
                cp.hstack([0.5 * (v_sq[i_idx] - v_sq[j_idx]), c_var[idx], s_var[idx]]),
            )
        )
    for node_id in order:
        if node_id in case.source_nodes:
            continue
        p_expr, q_expr = _balance_exprs(
            node_id,
            order,
            ybus,
            branches,
            edge_pos,
            node_pos,
            v_sq,
            c_var,
            s_var,
        )
        p_load, q_load = loads[node_id]
        constraints.extend([p_expr + p_load == 0.0, q_expr + q_load == 0.0])
    return constraints


def _residuals(case, config, tap: int, v_values, c_values, s_values) -> tuple[float, float, float]:
    order = _node_order(case)
    branches = tuple(case.branches)
    node_pos = {node_id: idx for idx, node_id in enumerate(order)}
    edge_pos = _edge_index(branches)
    ybus = build_ybus(case, config, tap)
    loads = _load_pq(case, config)
    max_p = 0.0
    max_q = 0.0
    max_soc = 0.0
    for branch_idx, branch in enumerate(branches):
        i_value = v_values[node_pos[branch.from_node]]
        j_value = v_values[node_pos[branch.to_node]]
        max_soc = max(
            max_soc,
            max(0.0, c_values[branch_idx] ** 2 + s_values[branch_idx] ** 2 - i_value * j_value),
        )
    for node_id in order:
        if node_id in case.source_nodes:
            continue
        row_idx = node_pos[node_id]
        p_value = 0.0
        q_value = 0.0
        for col_idx, other_id in enumerate(order):
            y_value = ybus[row_idx][col_idx]
            if abs(y_value) == 0.0:
                continue
            if node_id == other_id:
                c_item = v_values[node_pos[node_id]]
                s_item = 0.0
            else:
                edge_idx = edge_pos[(node_id, other_id)]
                branch = branches[edge_idx]
                c_item = c_values[edge_idx]
                s_item = s_values[edge_idx]
                if branch.from_node != node_id or branch.to_node != other_id:
                    s_item = -s_item
            p_value += y_value.real * c_item + y_value.imag * s_item
            q_value += y_value.real * s_item - y_value.imag * c_item
        p_load, q_load = loads[node_id]
        max_p = max(max_p, abs(p_value + p_load))
        max_q = max(max_q, abs(q_value + q_load))
    return max_p, max_q, max_soc


def solve_case54_fixed_tap_bim_socp(
    data_dir: str | Path,
    *,
    tap: int,
    config: Case54ACConfig | None = None,
    solver_name: str = "CLARABEL",
    balance_tolerance: float = 1e-8,
    soc_tolerance: float = 1e-8,
) -> BIMSOCPFeasibilityResult:
    case = load_case54(data_dir)
    active_config = config if config is not None else Case54ACConfig.smoke()
    order = _node_order(case)
    branches = tuple(case.branches)
    v_sq = cp.Variable(len(order), name="v_sq")
    c_var = cp.Variable(len(branches), name="c")
    s_var = cp.Variable(len(branches), name="s")
    problem = cp.Problem(
        cp.Minimize(cp.sum_squares(v_sq - 1.0)),
        _constraints(case, active_config, tap, v_sq, c_var, s_var),
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        value = problem.solve(solver=solver_name)
    objective = float(value) if value is not None else float("inf")
    if v_sq.value is None or c_var.value is None or s_var.value is None:
        return BIMSOCPFeasibilityResult(
            "FAIL",
            tap,
            solver_name,
            problem.status,
            len(order),
            len(branches),
            len(case.source_nodes),
            objective,
            float("inf"),
            float("inf"),
            float("inf"),
            float("inf"),
            float("inf"),
            float("inf"),
        )
    v_values = tuple(float(item) for item in v_sq.value.tolist())
    c_values = tuple(float(item) for item in c_var.value.tolist())
    s_values = tuple(float(item) for item in s_var.value.tolist())
    max_p, max_q, max_soc = _residuals(
        case,
        active_config,
        tap,
        v_values,
        c_values,
        s_values,
    )
    max_balance = max(max_p, max_q)
    status = (
        "PASS"
        if problem.status in SOLVED_STATUSES
        and max_balance <= balance_tolerance
        and max_soc <= soc_tolerance
        else "FAIL"
    )
    return BIMSOCPFeasibilityResult(
        status,
        tap,
        solver_name,
        problem.status,
        len(order),
        len(branches),
        len(case.source_nodes),
        objective,
        min(v_values),
        max(v_values),
        max_p,
        max_q,
        max_balance,
        max_soc,
    )


def render_bim_socp_feasibility_report(result: BIMSOCPFeasibilityResult) -> str:
    lines = [
        "# BIM SOCP Feasibility",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `case54_fixed_tap_bim_socp_feasibility`",
        "- limitation: `not a complete OPF lower-bound proof`",
        "",
        "## Summary",
        "",
        f"- tap: `{result.tap}`",
        f"- solver_name: `{result.solver_name}`",
        f"- solver_status: `{result.solver_status}`",
        f"- node_count: `{result.node_count}`",
        f"- branch_count: `{result.branch_count}`",
        f"- source_count: `{result.source_count}`",
        f"- objective_value: `{result.objective_value:.6e}`",
        f"- v_sq_min: `{result.v_sq_min:.6e}`",
        f"- v_sq_max: `{result.v_sq_max:.6e}`",
        f"- max_p_balance_residual: `{result.max_p_balance_residual:.6e}`",
        f"- max_q_balance_residual: `{result.max_q_balance_residual:.6e}`",
        f"- max_power_balance_residual: `{result.max_power_balance_residual:.6e}`",
        f"- max_soc_violation: `{result.max_soc_violation:.6e}`",
        "",
        "## Interpretation",
        "",
        "This fixed-tap subproblem enforces BIM linear P/Q balance at every",
        "non-source bus, source voltage-square fixing, voltage-square bounds,",
        "and one Edge-SOC cone per branch. PASS means the 54-node case has a",
        "solver-backed feasible lifted SOCP point for the chosen tap. It is",
        "not a complete OPF lower-bound proof or a branch-and-cut closure.",
    ]
    return "\n".join(lines) + "\n"
