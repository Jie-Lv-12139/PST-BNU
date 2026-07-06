from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cvxpy as cp

from .case54 import load_case54
from .case54_ac import Case54ACConfig, Case54ACResult, optimize_case54_tap
from .socp_diagnostics import LiftedBranchDiagnostic, lifted_branch_diagnostics


SOLVED_STATUSES = {"optimal", "optimal_inaccurate"}


@dataclass(frozen=True)
class NetworkSOCPEdgeProjection:
    branch_index: int
    from_node: int
    to_node: int
    c_value: float
    s_value: float
    c_reference: float
    s_reference: float
    reference_deviation: float
    soc_violation: float


@dataclass(frozen=True)
class NetworkSOCPProjectionResult:
    status: str
    selected_tap: int | None
    power_flow_status: str
    solver_name: str
    solver_status: str
    node_count: int
    branch_count: int
    objective_value: float
    max_voltage_sq_deviation: float
    max_c_deviation: float
    max_s_deviation: float
    max_reference_deviation: float
    max_soc_violation: float
    rows: tuple[NetworkSOCPEdgeProjection, ...]


def _selected_candidate(
    candidates: tuple[Case54ACResult, ...],
    selected_tap: int | None,
) -> Case54ACResult:
    if selected_tap is not None:
        for candidate in candidates:
            if candidate.tap == selected_tap:
                return candidate
    return min(candidates, key=lambda item: (item.max_residual, item.tap))


def _reference_lift(
    data_dir: str | Path,
) -> tuple[int | None, Case54ACResult, tuple[LiftedBranchDiagnostic, ...]]:
    case = load_case54(data_dir)
    result = optimize_case54_tap(case, Case54ACConfig.smoke())
    candidate = _selected_candidate(result.candidates, result.best_tap)
    branches = tuple((item.from_node, item.to_node) for item in case.branches)
    rows = lifted_branch_diagnostics(candidate.node_order, candidate.voltages, branches)
    return result.best_tap, candidate, rows


def _soc_constraints(
    v_sq,
    c_var,
    s_var,
    rows: tuple[LiftedBranchDiagnostic, ...],
    node_pos: dict[int, int],
):
    constraints = [v_sq >= 0.81, v_sq <= 1.21]
    for idx, row in enumerate(rows):
        i_idx = node_pos[row.from_node]
        j_idx = node_pos[row.to_node]
        constraints.append(
            cp.SOC(
                0.5 * (v_sq[i_idx] + v_sq[j_idx]),
                cp.hstack(
                    [
                        0.5 * (v_sq[i_idx] - v_sq[j_idx]),
                        c_var[idx],
                        s_var[idx],
                    ]
                ),
            )
        )
    return constraints


def _values(variable) -> tuple[float, ...]:
    if variable.value is None:
        return ()
    return tuple(float(item) for item in variable.value.tolist())


def _edge_rows(
    rows: tuple[LiftedBranchDiagnostic, ...],
    node_pos: dict[int, int],
    v_values: tuple[float, ...],
    c_values: tuple[float, ...],
    s_values: tuple[float, ...],
) -> tuple[NetworkSOCPEdgeProjection, ...]:
    edge_rows: tuple[NetworkSOCPEdgeProjection, ...] = ()
    for idx, row in enumerate(rows):
        i_idx = node_pos[row.from_node]
        j_idx = node_pos[row.to_node]
        c_value = c_values[idx]
        s_value = s_values[idx]
        violation = max(
            0.0,
            c_value * c_value + s_value * s_value
            - v_values[i_idx] * v_values[j_idx],
        )
        c_deviation = abs(c_value - row.cij)
        s_deviation = abs(s_value - row.sij)
        edge_rows = edge_rows + (
            NetworkSOCPEdgeProjection(
                branch_index=idx,
                from_node=row.from_node,
                to_node=row.to_node,
                c_value=c_value,
                s_value=s_value,
                c_reference=row.cij,
                s_reference=row.sij,
                reference_deviation=max(c_deviation, s_deviation),
                soc_violation=violation,
            ),
        )
    return edge_rows


def build_case54_network_socp_projection(
    data_dir: str | Path,
    *,
    solver_name: str = "CLARABEL",
    objective_tolerance: float = 1e-8,
    reference_tolerance: float = 1e-5,
    soc_tolerance: float = 1e-8,
) -> NetworkSOCPProjectionResult:
    selected_tap, candidate, rows = _reference_lift(data_dir)
    node_pos = {node_id: idx for idx, node_id in enumerate(candidate.node_order)}
    ref_v_sq = tuple(abs(voltage) ** 2 for voltage in candidate.voltages)
    ref_c = tuple(row.cij for row in rows)
    ref_s = tuple(row.sij for row in rows)

    v_sq = cp.Variable(len(candidate.node_order), name="v_sq")
    c_var = cp.Variable(len(rows), name="c")
    s_var = cp.Variable(len(rows), name="s")
    objective = cp.Minimize(
        cp.sum_squares(v_sq - ref_v_sq)
        + cp.sum_squares(c_var - ref_c)
        + cp.sum_squares(s_var - ref_s)
    )
    problem = cp.Problem(objective, _soc_constraints(v_sq, c_var, s_var, rows, node_pos))
    value = problem.solve(solver=solver_name)
    objective_value = float(value) if value is not None else float("inf")

    v_values = _values(v_sq)
    c_values = _values(c_var)
    s_values = _values(s_var)
    if len(v_values) != len(ref_v_sq) or len(c_values) != len(rows):
        return NetworkSOCPProjectionResult(
            "FAIL",
            selected_tap,
            candidate.status,
            solver_name,
            problem.status,
            len(candidate.node_order),
            len(rows),
            objective_value,
            float("inf"),
            float("inf"),
            float("inf"),
            float("inf"),
            float("inf"),
            (),
        )

    edge_rows = _edge_rows(rows, node_pos, v_values, c_values, s_values)
    max_v_dev = max(abs(value - ref) for value, ref in zip(v_values, ref_v_sq))
    max_c_dev = max(abs(value - ref) for value, ref in zip(c_values, ref_c))
    max_s_dev = max(abs(value - ref) for value, ref in zip(s_values, ref_s))
    max_ref_dev = max(max_v_dev, max_c_dev, max_s_dev)
    max_soc = max((row.soc_violation for row in edge_rows), default=float("inf"))
    solved = problem.status in SOLVED_STATUSES
    status = (
        "PASS"
        if candidate.status == "converged"
        and solved
        and objective_value <= objective_tolerance
        and max_ref_dev <= reference_tolerance
        and max_soc <= soc_tolerance
        else "FAIL"
    )
    return NetworkSOCPProjectionResult(
        status,
        selected_tap,
        candidate.status,
        solver_name,
        problem.status,
        len(candidate.node_order),
        len(rows),
        objective_value,
        max_v_dev,
        max_c_dev,
        max_s_dev,
        max_ref_dev,
        max_soc,
        edge_rows,
    )


def render_network_socp_projection_report(
    result: NetworkSOCPProjectionResult,
) -> str:
    lines = [
        "# Network SOCP Projection",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `case54_network_lifted_edge_soc_projection`",
        "- limitation: `not a full OPF/SOCP lower-bound proof`",
        "",
        "## Summary",
        "",
        f"- selected_tap: `{result.selected_tap}`",
        f"- power_flow_status: `{result.power_flow_status}`",
        f"- solver_name: `{result.solver_name}`",
        f"- solver_status: `{result.solver_status}`",
        f"- node_count: `{result.node_count}`",
        f"- branch_count: `{result.branch_count}`",
        f"- objective_value: `{result.objective_value:.6e}`",
        f"- max_voltage_sq_deviation: `{result.max_voltage_sq_deviation:.6e}`",
        f"- max_c_deviation: `{result.max_c_deviation:.6e}`",
        f"- max_s_deviation: `{result.max_s_deviation:.6e}`",
        f"- max_reference_deviation: `{result.max_reference_deviation:.6e}`",
        f"- max_soc_violation: `{result.max_soc_violation:.6e}`",
        "",
        "## Sample Branches",
        "",
        "| branch | ref_dev | soc_violation | c | s |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in result.rows[:10]:
        lines.append(
            f"| {row.from_node}->{row.to_node} | "
            f"{row.reference_deviation:.3e} | {row.soc_violation:.3e} | "
            f"{row.c_value:.6f} | {row.s_value:.6f} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "This audit solves one network-coupled lifted Edge-SOC projection:",
            "bus voltage-square variables are shared across all 54-node branch",
            "cones, and each branch has its own `c_ij` and `s_ij` variables.",
            "The objective projects onto the selected near-AC reference lift.",
            "PASS means Clarabel recovers the feasible network lift to the",
            "configured tolerance. It is not a full OPF/SOCP lower-bound proof.",
        ]
    )
    return "\n".join(lines) + "\n"
