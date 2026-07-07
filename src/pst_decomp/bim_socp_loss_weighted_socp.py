from __future__ import annotations

import math
from pathlib import Path
import warnings

import cvxpy as cp

from .bim_socp_feasibility import SOLVED_STATUSES, _constraints, _residuals
from .case54 import Case54Data, load_case54
from .case54_ac import Case54ACConfig, _node_order, _series_y


def _loss_exprs(
    case: Case54Data,
    config: Case54ACConfig,
    tap: int,
    v_sq,
    c_var,
    s_var,
):
    order = _node_order(case)
    node_pos = {node_id: idx for idx, node_id in enumerate(order)}
    alpha = config.tap_angle(tap)
    terms = []
    for idx, branch in enumerate(case.branches):
        from_idx = node_pos[branch.from_node]
        to_idx = node_pos[branch.to_node]
        conductance = _series_y(case, branch.length_km).real
        if (
            branch.from_node == config.pst_from_node
            and branch.to_node == config.pst_to_node
        ):
            cross = c_var[idx] * math.cos(alpha) + s_var[idx] * math.sin(alpha)
        else:
            cross = c_var[idx]
        terms.append(conductance * (v_sq[from_idx] + v_sq[to_idx] - 2.0 * cross))
    return terms


def solve_loss_weighted_socp(
    data_dir: str | Path,
    config: Case54ACConfig,
    tap: int,
    *,
    loss_scale: float,
    solver_name: str = "CLARABEL",
    balance_tolerance: float = 1e-8,
    soc_tolerance: float = 1e-8,
) -> tuple[str, float, float, float]:
    case = load_case54(data_dir)
    order = _node_order(case)
    v_sq = cp.Variable(len(order), name="v_sq")
    c_var = cp.Variable(len(case.branches), name="c")
    s_var = cp.Variable(len(case.branches), name="s")
    objective = cp.sum_squares(v_sq - 1.0) + loss_scale * cp.sum(
        _loss_exprs(case, config, tap, v_sq, c_var, s_var)
    )
    problem = cp.Problem(
        cp.Minimize(objective),
        _constraints(case, config, tap, v_sq, c_var, s_var),
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        value = problem.solve(solver=solver_name)
    if v_sq.value is None or c_var.value is None or s_var.value is None:
        return "FAIL", float(value or float("inf")), float("inf"), float("inf")

    v_values = tuple(float(item) for item in v_sq.value.tolist())
    c_values = tuple(float(item) for item in c_var.value.tolist())
    s_values = tuple(float(item) for item in s_var.value.tolist())
    max_p, max_q, max_soc = _residuals(
        case,
        config,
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
    return status, float(value), max_balance, max_soc
