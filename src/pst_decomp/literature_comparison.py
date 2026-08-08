from __future__ import annotations

import math
import time
from collections import deque
from collections.abc import Sequence
from dataclasses import asdict

import cvxpy as cp
import numpy as np

from .matpower_acopf import MatpowerACOPFResult
from .matpower_discrete_acopf import MatpowerDiscreteACOPFResult
from .matpower_network import MatpowerPSTCase, branch_admittance
from .matpower_perspective import build_matpower_direct_disjunction_model


def solve_chowdhury_adapted_discrete_socp(
    study: MatpowerPSTCase,
    *,
    time_limit_seconds: float,
    relative_gap_tolerance: float,
    threads: int,
) -> dict:
    """Solve the preregistered one-hot Chowdhury cyclic-envelope adaptation."""
    if "GUROBI" not in cp.installed_solvers():
        raise ValueError("GUROBI is required for the discrete cyclic-envelope SOCP")
    model = build_matpower_direct_disjunction_model(
        study,
        angle_envelope_method="chowdhury_cyclic",
    )
    started = time.perf_counter()
    model.problem.solve(
        solver="GUROBI",
        verbose=False,
        TimeLimit=float(time_limit_seconds),
        MIPGap=float(relative_gap_tolerance),
        FeasibilityTol=1e-8,
        IntFeasTol=1e-8,
        OptimalityTol=1e-8,
        MIQCPMethod=1,
        MIPFocus=1,
        Presolve=2,
        Threads=int(threads),
        OutputFlag=0,
    )
    wall_seconds = time.perf_counter() - started
    selector = _finite_vector(model.selector.value)
    if selector is None or model.problem.value is None:
        return {
            "method": "CHOWDHURY_CYCLIC_ENVELOPE_MISOCP_ADAPTATION",
            "status": "PARTIAL_NO_INCUMBENT",
            "solver_status": str(model.problem.status),
            "tap_vector": [],
            "selector_values": [],
            "selector_integrality_residual": None,
            "objective": None,
            "lower_bound": _solver_bound_or_none(model.problem),
            "relative_relaxation_gap": None,
            "wall_seconds": wall_seconds,
            "model_solve_count": 1,
            "distinct_complete_tap_vectors_visited": None,
            "tap_visit_metric_status": "PARTIAL_NOT_EXPOSED_BY_SOLVER",
            "reported_final_incumbent_tap_vectors": 0,
            "binary_selector_count": study.selector_layout.width,
            "cartesian_tap_count_metadata": study.tap_vector_count,
            "cartesian_taps_materialized": False,
            "constraint_count": len(model.constraints),
        }
    tap_vector = study.selector_layout.decode(selector, tolerance=1e-5)
    objective = float(model.problem.value)
    lower_bound = _solver_bound_or_none(model.problem)
    variables = model.variables
    v_sq = _required_vector(variables.v_sq.value, "cyclic-envelope v_sq")
    c_values = _required_vector(variables.c_var.value, "cyclic-envelope c")
    s_values = _required_vector(variables.s_var.value, "cyclic-envelope s")
    theta = _required_vector(variables.theta.value, "cyclic-envelope theta")
    pg = _required_vector(variables.pg.value, "cyclic-envelope pg")
    qg = _required_vector(variables.qg.value, "cyclic-envelope qg")
    branch_flows = lifted_branch_flows(
        study,
        tap_vector,
        v_sq,
        c_values,
        s_values,
    )
    cycle = cycle_metrics(study, c_values, s_values, theta)
    soc = edge_soc_metrics(study, v_sq, c_values, s_values)
    integrality = max(abs(value - round(value)) for value in selector)
    return {
        "method": "CHOWDHURY_CYCLIC_ENVELOPE_MISOCP_ADAPTATION",
        "status": (
            "PASS_RELAXATION_INCUMBENT"
            if integrality <= 1e-5 else "PARTIAL_NONINTEGRAL_INCUMBENT"
        ),
        "solver_status": str(model.problem.status),
        "tap_vector": list(tap_vector),
        "selector_values": list(selector),
        "selector_integrality_residual": integrality,
        "objective": objective,
        "lower_bound": lower_bound,
        "relative_relaxation_gap": (
            None
            if lower_bound is None
            else max(0.0, objective - lower_bound) / max(abs(objective), 1.0)
        ),
        "wall_seconds": wall_seconds,
        "model_solve_count": 1,
        "distinct_complete_tap_vectors_visited": None,
        "tap_visit_metric_status": "PARTIAL_NOT_EXPOSED_BY_SOLVER",
        "reported_final_incumbent_tap_vectors": 1,
        "binary_selector_count": study.selector_layout.width,
        "cartesian_tap_count_metadata": study.tap_vector_count,
        "cartesian_taps_materialized": False,
        "constraint_count": len(model.constraints),
        "v_sq": list(v_sq),
        "c_values": list(c_values),
        "s_values": list(s_values),
        "theta_rad": list(theta),
        "pg_mw": list(pg),
        "qg_mvar": list(qg),
        "branch_flows": _complex_flow_record(branch_flows),
        "cycle_metrics": cycle,
        "soc_metrics": soc,
    }


def independent_ac_comparison(
    study: MatpowerPSTCase,
    predicted_voltage_magnitudes: Sequence[float],
    predicted_branch_flows: Sequence[Sequence[complex]],
    independent_ac: MatpowerACOPFResult,
) -> dict:
    reference_flows = ac_branch_flows(study, independent_ac)
    voltage_errors = _error_summary(
        predicted_voltage_magnitudes,
        independent_ac.vm,
    )
    predicted_p = tuple(flow.real for pair in predicted_branch_flows for flow in pair)
    predicted_q = tuple(flow.imag for pair in predicted_branch_flows for flow in pair)
    reference_p = tuple(flow.real for pair in reference_flows for flow in pair)
    reference_q = tuple(flow.imag for pair in reference_flows for flow in pair)
    return {
        "voltage_magnitude_max_abs_error_pu": voltage_errors["max_abs"],
        "voltage_magnitude_rmse_pu": voltage_errors["rmse"],
        "branch_active_flow_max_abs_error_mw": _error_summary(
            predicted_p, reference_p
        )["max_abs"],
        "branch_active_flow_rmse_mw": _error_summary(
            predicted_p, reference_p
        )["rmse"],
        "branch_reactive_flow_max_abs_error_mvar": _error_summary(
            predicted_q, reference_q
        )["max_abs"],
        "branch_reactive_flow_rmse_mvar": _error_summary(
            predicted_q, reference_q
        )["rmse"],
        "independent_ac_status": independent_ac.status,
        "independent_ac_objective": independent_ac.objective,
        "independent_ac_lower_bound": independent_ac.lower_bound,
        "independent_ac_relative_gap": independent_ac.relative_gap,
        "independent_ac_balance_residual_mva": (
            independent_ac.max_power_balance_residual_mva
        ),
        "independent_ac_max_limit_violation": independent_ac.max_limit_violation,
        "independent_ac_runtime_seconds": independent_ac.runtime_seconds,
    }


def ac_result_prediction_record(
    study: MatpowerPSTCase,
    result: MatpowerACOPFResult | MatpowerDiscreteACOPFResult,
) -> tuple[tuple[float, ...], tuple[tuple[complex, complex], ...]]:
    return tuple(result.vm), phasor_branch_flows(
        study,
        result.tap_vector,
        result.vm,
        result.va_deg,
    )


def ac_branch_flows(
    study: MatpowerPSTCase,
    result: MatpowerACOPFResult,
) -> tuple[tuple[complex, complex], ...]:
    return phasor_branch_flows(
        study,
        result.tap_vector,
        result.vm,
        result.va_deg,
    )


def phasor_branch_flows(
    study: MatpowerPSTCase,
    tap_vector: Sequence[int],
    vm: Sequence[float],
    va_deg: Sequence[float],
) -> tuple[tuple[complex, complex], ...]:
    taps = study.validate_tap_vector(tap_vector)
    case = study.network
    if len(vm) != len(case.buses) or len(va_deg) != len(case.buses):
        raise ValueError("voltage vectors do not match the network")
    positions = {bus.bus_id: index for index, bus in enumerate(case.buses)}
    voltage = tuple(
        magnitude * complex(
            math.cos(math.radians(angle)),
            math.sin(math.radians(angle)),
        )
        for magnitude, angle in zip(vm, va_deg)
    )
    rows = []
    for branch_index, branch in enumerate(case.branches):
        if branch.status <= 0:
            rows.append((0.0j, 0.0j))
            continue
        vi = voltage[positions[branch.from_bus]]
        vj = voltage[positions[branch.to_bus]]
        admittance = branch_admittance(
            branch,
            shift_deg=study.branch_shift_deg(branch_index, taps),
        )
        current_from = admittance.yff * vi + admittance.yft * vj
        current_to = admittance.ytf * vi + admittance.ytt * vj
        rows.append((
            case.base_mva * vi * current_from.conjugate(),
            case.base_mva * vj * current_to.conjugate(),
        ))
    return tuple(rows)


def lifted_branch_flows(
    study: MatpowerPSTCase,
    tap_vector: Sequence[int],
    v_sq: Sequence[float],
    c_values: Sequence[float],
    s_values: Sequence[float],
) -> tuple[tuple[complex, complex], ...]:
    taps = study.validate_tap_vector(tap_vector)
    case = study.network
    positions = {bus.bus_id: index for index, bus in enumerate(case.buses)}
    rows = []
    for branch_index, branch in enumerate(case.branches):
        if branch.status <= 0:
            rows.append((0.0j, 0.0j))
            continue
        from_index = positions[branch.from_bus]
        to_index = positions[branch.to_bus]
        admittance = branch_admittance(
            branch,
            shift_deg=study.branch_shift_deg(branch_index, taps),
        )
        c_value = c_values[branch_index]
        s_value = s_values[branch_index]
        pf = case.base_mva * (
            admittance.yff.real * v_sq[from_index]
            + admittance.yft.real * c_value
            + admittance.yft.imag * s_value
        )
        qf = case.base_mva * (
            -admittance.yff.imag * v_sq[from_index]
            - admittance.yft.imag * c_value
            + admittance.yft.real * s_value
        )
        pt = case.base_mva * (
            admittance.ytt.real * v_sq[to_index]
            + admittance.ytf.real * c_value
            - admittance.ytf.imag * s_value
        )
        qt = case.base_mva * (
            -admittance.ytt.imag * v_sq[to_index]
            - admittance.ytf.imag * c_value
            - admittance.ytf.real * s_value
        )
        rows.append((complex(pf, qf), complex(pt, qt)))
    return tuple(rows)


def edge_soc_metrics(study, v_sq, c_values, s_values) -> dict:
    positions = {bus.bus_id: index for index, bus in enumerate(study.network.buses)}
    slacks = tuple(
        max(
            0.0,
            v_sq[positions[branch.from_bus]] * v_sq[positions[branch.to_bus]]
            - c_values[index] ** 2 - s_values[index] ** 2,
        )
        for index, branch in enumerate(study.network.branches)
        if branch.status > 0
    )
    return {
        "definition": "v_i_squared*v_j_squared-c_ij_squared-s_ij_squared",
        "maximum_slack": max(slacks, default=0.0),
        "mean_slack": sum(slacks) / len(slacks) if slacks else 0.0,
    }


def cycle_metrics(study, c_values, s_values, theta_values) -> dict:
    recovered = tuple(math.atan2(s, c) for c, s in zip(c_values, s_values))
    positions = {bus.bus_id: index for index, bus in enumerate(study.network.buses)}
    linked = tuple(
        theta_values[positions[branch.from_bus]]
        - theta_values[positions[branch.to_bus]]
        for branch in study.network.branches
    )
    recovered_residuals = _fundamental_cycle_residuals(study, recovered)
    linked_residuals = _fundamental_cycle_residuals(study, linked)
    link_errors = tuple(
        _wrap_radians(raw - model)
        for raw, model in zip(recovered, linked)
    )
    return {
        "fundamental_cycle_count": len(recovered_residuals),
        "maximum_recovered_atan_cycle_residual_deg": math.degrees(
            max((abs(value) for value in recovered_residuals), default=0.0)
        ),
        "maximum_explicit_theta_cycle_residual_deg": math.degrees(
            max((abs(value) for value in linked_residuals), default=0.0)
        ),
        "maximum_theta_to_atan_link_error_deg": math.degrees(
            max((abs(value) for value in link_errors), default=0.0)
        ),
    }


def _fundamental_cycle_residuals(study, edge_angles):
    case = study.network
    active = tuple(
        index for index, branch in enumerate(case.branches) if branch.status > 0
    )
    if not active:
        return ()
    adjacency = {bus.bus_id: [] for bus in case.buses}
    tree_edges = set()
    visited = {case.reference_bus_id}
    queue = deque([case.reference_bus_id])
    while queue:
        bus = queue.popleft()
        for edge_index in active:
            branch = case.branches[edge_index]
            other = (
                branch.to_bus if branch.from_bus == bus
                else branch.from_bus if branch.to_bus == bus else None
            )
            if other is None:
                continue
            adjacency[bus].append((other, edge_index))
            if other not in visited:
                visited.add(other)
                tree_edges.add(edge_index)
                queue.append(other)
    tree_adjacency = {bus.bus_id: [] for bus in case.buses}
    for edge_index in tree_edges:
        branch = case.branches[edge_index]
        tree_adjacency[branch.from_bus].append((branch.to_bus, edge_index))
        tree_adjacency[branch.to_bus].append((branch.from_bus, edge_index))
    residuals = []
    for edge_index in active:
        if edge_index in tree_edges:
            continue
        branch = case.branches[edge_index]
        path = _tree_path(tree_adjacency, branch.to_bus, branch.from_bus)
        residual = edge_angles[edge_index]
        for source, target, tree_edge in path:
            tree_branch = case.branches[tree_edge]
            residual += (
                edge_angles[tree_edge]
                if (source, target) == (tree_branch.from_bus, tree_branch.to_bus)
                else -edge_angles[tree_edge]
            )
        residuals.append(_wrap_radians(residual))
    return tuple(residuals)


def _tree_path(adjacency, start, target):
    queue = deque([start])
    predecessor = {start: None}
    incoming = {}
    while queue:
        node = queue.popleft()
        if node == target:
            break
        for other, edge_index in adjacency[node]:
            if other in predecessor:
                continue
            predecessor[other] = node
            incoming[other] = edge_index
            queue.append(other)
    if target not in predecessor:
        raise ValueError("active network is disconnected")
    reverse = []
    node = target
    while predecessor[node] is not None:
        prior = predecessor[node]
        reverse.append((prior, node, incoming[node]))
        node = prior
    return tuple(reversed(reverse))


def _wrap_radians(value):
    return (value + math.pi) % (2.0 * math.pi) - math.pi


def _error_summary(predicted, reference):
    predicted_values = tuple(float(value) for value in predicted)
    reference_values = tuple(float(value) for value in reference)
    if len(predicted_values) != len(reference_values) or not predicted_values:
        raise ValueError("error vectors must be nonempty and have equal length")
    errors = tuple(
        left - right for left, right in zip(predicted_values, reference_values)
    )
    return {
        "max_abs": max(abs(value) for value in errors),
        "rmse": math.sqrt(sum(value * value for value in errors) / len(errors)),
    }


def _solver_bound_or_none(problem):
    if problem.value is None:
        return None
    extra = problem.solver_stats.extra_stats
    candidate = getattr(extra, "ObjBound", None)
    if candidate is None:
        return float(problem.value)
    value = float(candidate)
    return value if math.isfinite(value) else None


def _finite_vector(value):
    if value is None:
        return None
    values = tuple(float(item) for item in np.asarray(value).ravel())
    return values if values and all(math.isfinite(item) for item in values) else None


def _required_vector(value, label):
    values = _finite_vector(value)
    if values is None:
        raise ValueError(f"{label} is unavailable")
    return values


def _complex_flow_record(rows):
    return [
        {
            "from_p_mw": pair[0].real,
            "from_q_mvar": pair[0].imag,
            "to_p_mw": pair[1].real,
            "to_q_mvar": pair[1].imag,
        }
        for pair in rows
    ]


def dataclass_record(value):
    return asdict(value)
