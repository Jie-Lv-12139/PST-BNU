"""Joint continuous Kocuk-SOCP relaxation for Jabr generator/shunt controls."""

from __future__ import annotations

import math
import heapq
import time
import warnings
from dataclasses import dataclass
from typing import Sequence

import cvxpy as cp
import numpy as np

from .at_envelopes import compute_at_planes
from .jabr_diagnostic_master import dispatch_cost_floor
from .jabr_public_case import (
    JabrControlData,
    JabrSelectorStudy,
    apply_jabr_configuration,
    build_jabr_selector_study,
    build_zero_pst_study,
    configuration_from_selector_tap,
)
from .kocuk_edge import edge_minor_ec_planes
from .matpower_bounds import build_matpower_root_bounds
from .matpower_case import MatpowerCase
from .matpower_kocuk import solve_matpower_kocuk_node
from .matpower_network import branch_admittance
from .matpower_semantics import supported_angle_interval
from .matpower_cycle import build_matpower_cycle_topology
from .ring_cycle_sdp import (
    RingCycleSDPCut,
    RingCycleSDPSeparationDiagnostics,
    _build_cycle_sdp_separation_workspace,
    separate_ring_cycle_sdp_cuts,
)
from .ring_socp_duals import audit_problem_duals


JOINT_DUAL_ABSOLUTE_SAFETY = 1e-8
JOINT_DUAL_RELATIVE_SAFETY = 1e-8
JOINT_MAXIMUM_CONSTRAINT_VIOLATION = 1e-5
JOINT_COST_PERSPECTIVE_TANGENT_COUNT = 5


@dataclass(frozen=True)
class JabrJointRootResult:
    status: str
    solver_status: str
    certified_lower_bound: float
    primal_objective: float
    dual_objective: float
    dual_objective_gap: float
    safety_margin: float
    selector_values: tuple[float, ...]
    suggested_selector_tap: tuple[int, ...]
    maximum_selector_fractionality: float
    maximum_constraint_violation: float
    dual_constraint_count: int
    dual_soc_constraint_count: int
    missing_dual_constraint_count: int
    edge_minor_cut_count: int
    angle_envelope_count: int
    wall_seconds: float
    thermal_limit_model: str = "active_power"
    cycle_sdp_cut_count: int = 0
    cycle_sdp_round_count: int = 0
    cycle_sdp_solver_error_count: int = 0
    cycle_sdp_skipped_cycle_count: int = 0


@dataclass(frozen=True)
class JabrJointPurePointValidation:
    selector_tap: tuple[int, ...]
    joint_objective: float
    fixed_kocuk_lower_bound: float
    fixed_kocuk_primal_objective: float
    objective_difference: float
    status: str


@dataclass(frozen=True)
class JabrJointMISOCPResult:
    status: str
    solver_status: str
    solver_status_code: int
    objective: float
    best_bound: float
    certified_best_bound: float
    bound_safety_margin: float
    relative_gap: float
    selector_values: tuple[float, ...]
    selected_selector_tap: tuple[int, ...]
    maximum_selector_fractionality: float
    maximum_constraint_violation: float
    maximum_rank_residual: float
    maximum_angle_residual_rad: float
    voltage_magnitude_pu: tuple[float, ...]
    voltage_angle_deg: tuple[float, ...]
    generator_active_power_mw: tuple[float, ...]
    generator_reactive_power_mvar: tuple[float, ...]
    branch_flows_mw_mvar: tuple[tuple[float, float, float, float], ...]
    node_count: float
    solution_count: int
    inf_or_unbd_disambiguation_used: bool
    wall_seconds: float
    thermal_limit_model: str = "active_power"
    cycle_sdp_cut_count: int = 0
    primal_numerically_valid: bool = False
    native_bound_only_certified: bool = False
    mip_focus: str = "balanced"
    initial_selector_tap_used: tuple[int, ...] = ()


@dataclass(frozen=True)
class _JointModel:
    problem: cp.Problem
    selector: cp.Variable
    v_sq: cp.Variable
    c_var: cp.Variable
    s_var: cp.Variable
    theta: cp.Variable
    pg: cp.Variable
    qg: cp.Variable
    flows: tuple
    constraints: tuple
    objective_constant: float
    edge_minor_cut_count: int
    angle_envelope_count: int
    cycle_sdp_cut_count: int


def solve_jabr_joint_root(
    network: MatpowerCase,
    controls: JabrControlData,
    *,
    time_limit_seconds: float = 15.0,
    fixed_selector_tap: Sequence[int] | None = None,
    excluded_selector_taps: Sequence[Sequence[int]] = (),
    cycle_sdp_cuts: tuple[RingCycleSDPCut, ...] = (),
) -> JabrJointRootResult:
    if not math.isfinite(time_limit_seconds) or time_limit_seconds <= 0.0:
        raise ValueError("joint-root time limit must be finite and positive")
    selector_study = build_jabr_selector_study(network, controls)
    fixed_tap = (
        None
        if fixed_selector_tap is None
        else selector_study.validate_tap_vector(fixed_selector_tap)
    )
    excluded = tuple(
        selector_study.validate_tap_vector(tap)
        for tap in excluded_selector_taps
    )
    if len(frozenset(excluded)) != len(excluded):
        raise ValueError("joint-root exclusions must be unique")
    model = _build_joint_model(
        network,
        controls,
        selector_study,
        fixed_tap,
        selector_integral=False,
        excluded_taps=excluded,
        cycle_sdp_cuts=cycle_sdp_cuts,
    )
    started = time.perf_counter()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        model.problem.solve(
            solver="CLARABEL",
            tol_gap_abs=1e-9,
            tol_gap_rel=1e-9,
            tol_feas=1e-9,
            max_iter=1000,
            time_limit=float(time_limit_seconds),
        )
    wall = time.perf_counter() - started
    solver_status = str(model.problem.status)
    primal = (
        float(model.problem.value)
        if model.problem.value is not None else float("inf")
    )
    audit = audit_problem_duals(list(model.constraints), primal)
    dual = audit.dual_objective_value + model.objective_constant
    gap = abs(primal - dual) if math.isfinite(primal) else float("inf")
    missing_duals = sum(
        getattr(constraint, "dual_value", None) is None
        for constraint in model.constraints
    )
    maximum_violation = _maximum_constraint_violation(model.constraints)
    dual_valid = (
        solver_status in {"optimal", "optimal_inaccurate"}
        and missing_duals == 0
        and math.isfinite(primal)
        and math.isfinite(dual)
        and maximum_violation <= JOINT_MAXIMUM_CONSTRAINT_VIOLATION
        and (
            gap <= 1e-4
            or gap / max(1.0, abs(primal), abs(dual)) <= 1e-6
        )
    )
    scale = max(1.0, abs(primal), abs(dual))
    safety = (
        gap + JOINT_DUAL_RELATIVE_SAFETY * scale + JOINT_DUAL_ABSOLUTE_SAFETY
        if dual_valid else float("inf")
    )
    bound = dual - safety if dual_valid else float("-inf")
    raw_selector = (
        tuple(float(value) for value in np.asarray(model.selector.value).ravel())
        if model.selector.value is not None else ()
    )
    suggested = (
        _argmax_tap(selector_study, raw_selector)
        if raw_selector else tuple(0 for _ in selector_study.selector_layout.block_sizes)
    )
    fractionality = max(
        (min(abs(value), abs(1.0 - value)) for value in raw_selector),
        default=float("inf"),
    )
    return JabrJointRootResult(
        status=("PASS_CERTIFIED_JOINT_ROOT" if dual_valid else "PARTIAL_NO_CERTIFIED_DUAL"),
        solver_status=solver_status,
        certified_lower_bound=bound,
        primal_objective=primal,
        dual_objective=dual,
        dual_objective_gap=gap,
        safety_margin=safety,
        selector_values=raw_selector,
        suggested_selector_tap=suggested,
        maximum_selector_fractionality=fractionality,
        maximum_constraint_violation=maximum_violation,
        dual_constraint_count=audit.dual_constraint_count,
        dual_soc_constraint_count=audit.dual_soc_constraint_count,
        missing_dual_constraint_count=missing_duals,
        edge_minor_cut_count=model.edge_minor_cut_count,
        angle_envelope_count=model.angle_envelope_count,
        wall_seconds=wall,
        cycle_sdp_cut_count=model.cycle_sdp_cut_count,
    )


def solve_jabr_joint_root_cycle_sdp_loop(
    network: MatpowerCase,
    controls: JabrControlData,
    *,
    time_limit_seconds: float = 60.0,
    max_cut_rounds: int = 8,
    cut_tolerance: float = 1e-7,
    excluded_selector_taps: Sequence[Sequence[int]] = (),
) -> tuple[JabrJointRootResult, tuple[RingCycleSDPCut, ...]]:
    """Separate globally valid network-only cycle-SDP rows at the root."""
    if max_cut_rounds < 0:
        raise ValueError("joint cycle-SDP rounds must be nonnegative")
    started = time.perf_counter()
    deadline = started + float(time_limit_seconds)
    topology = build_matpower_cycle_topology(network)
    workspace = _build_cycle_sdp_separation_workspace(topology)
    diagnostics = RingCycleSDPSeparationDiagnostics()
    active: tuple[RingCycleSDPCut, ...] = ()
    rounds = 0
    result = solve_jabr_joint_root(
        network,
        controls,
        time_limit_seconds=max(0.01, deadline - time.perf_counter()),
        excluded_selector_taps=excluded_selector_taps,
    )
    for round_index in range(max_cut_rounds):
        if time.perf_counter() >= deadline:
            break
        if not (
            result.selector_values
            and result.status == "PASS_CERTIFIED_JOINT_ROOT"
        ):
            break
        # Rebuild once in continuous mode to expose the lifted state used by
        # the separator. This does not use any integer candidate or AC truth.
        selector_study = build_jabr_selector_study(network, controls)
        model = _build_joint_model(
            network,
            controls,
            selector_study,
            fixed_tap=None,
            selector_integral=False,
            excluded_taps=tuple(
                selector_study.validate_tap_vector(tap)
                for tap in excluded_selector_taps
            ),
            cycle_sdp_cuts=active,
        )
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            model.problem.solve(
                solver="CLARABEL",
                tol_gap_abs=1e-9,
                tol_gap_rel=1e-9,
                tol_feas=1e-9,
                max_iter=1000,
                time_limit=max(0.01, deadline - time.perf_counter()),
            )
        v_values = _variable_values(model.v_sq)
        c_values = _variable_values(model.c_var)
        s_values = _variable_values(model.s_var)
        if not (v_values and c_values and s_values):
            break
        new_cuts = separate_ring_cycle_sdp_cuts(
            topology,
            c_values,
            s_values,
            v_values,
            tolerance=cut_tolerance,
            cut_id_prefix=f"jabr_joint_cycle_sdp_round_{round_index}",
            workspace=workspace,
            diagnostics=diagnostics,
        )
        if not new_cuts:
            break
        remaining = deadline - time.perf_counter()
        if remaining <= 0.05:
            break
        candidate = active + new_cuts
        candidate_result = solve_jabr_joint_root(
            network,
            controls,
            time_limit_seconds=remaining,
            excluded_selector_taps=excluded_selector_taps,
            cycle_sdp_cuts=candidate,
        )
        if candidate_result.status != "PASS_CERTIFIED_JOINT_ROOT":
            break
        active = candidate
        rounds += 1
        result = candidate_result
    return (
        JabrJointRootResult(
            **{
                **result.__dict__,
                "wall_seconds": time.perf_counter() - started,
                "cycle_sdp_cut_count": len(active),
                "cycle_sdp_round_count": rounds,
                "cycle_sdp_solver_error_count": diagnostics.solver_error_count,
                "cycle_sdp_skipped_cycle_count": diagnostics.skipped_cycle_count,
            }
        ),
        active,
    )


def solve_jabr_joint_misocp(
    network: MatpowerCase,
    controls: JabrControlData,
    *,
    time_limit_seconds: float = 600.0,
    relative_gap_tolerance: float = 1e-5,
    threads: int = 1,
    verbose: bool = False,
    excluded_selector_taps: Sequence[Sequence[int]] = (),
    cycle_sdp_cuts: tuple[RingCycleSDPCut, ...] = (),
    mip_focus: Literal["balanced", "feasibility", "bound"] = "balanced",
    initial_selector_tap: Sequence[int] | None = None,
) -> JabrJointMISOCPResult:
    """Solve the integer-selector Kocuk master without using OA/AC truth."""
    if not math.isfinite(time_limit_seconds) or time_limit_seconds <= 0.0:
        raise ValueError("joint MISOCP time limit must be finite and positive")
    if (
        not math.isfinite(relative_gap_tolerance)
        or relative_gap_tolerance < 0.0
    ):
        raise ValueError("joint MISOCP relative gap must be finite and nonnegative")
    if not isinstance(threads, int) or threads <= 0:
        raise ValueError("joint MISOCP threads must be a positive integer")
    if mip_focus not in {"balanced", "feasibility", "bound"}:
        raise ValueError("joint MISOCP focus must be balanced, feasibility, or bound")
    selector_study = build_jabr_selector_study(network, controls)
    excluded = tuple(
        selector_study.validate_tap_vector(tap)
        for tap in excluded_selector_taps
    )
    if len(frozenset(excluded)) != len(excluded):
        raise ValueError("joint MISOCP exclusions must be unique")
    initial = (
        None
        if initial_selector_tap is None
        else selector_study.validate_tap_vector(initial_selector_tap)
    )
    if initial is not None and initial in excluded:
        raise ValueError("joint MISOCP initial selector tap is excluded")
    model = _build_joint_model(
        network,
        controls,
        selector_study,
        fixed_tap=None,
        selector_integral=True,
        excluded_taps=excluded,
        cycle_sdp_cuts=cycle_sdp_cuts,
    )
    started = time.perf_counter()
    solve_options = {
        "solver": "GUROBI",
        "MIPGap": float(relative_gap_tolerance),
        "TimeLimit": float(time_limit_seconds),
        "Threads": int(threads),
        "OutputFlag": 1 if verbose else 0,
        "FeasibilityTol": 1e-9,
        "IntFeasTol": 1e-9,
        "BarQCPConvTol": 1e-9,
    }
    if mip_focus == "feasibility":
        solve_options.update({"MIPFocus": 1, "Heuristics": 0.5})
    elif mip_focus == "bound":
        solve_options.update({"MIPFocus": 3, "Heuristics": 0.01})
    if initial is not None:
        model.selector.value = np.asarray(
            selector_study.selector_layout.encode(initial),
            dtype=float,
        )
        solve_options["warm_start"] = True
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        model.problem.solve(**solve_options)
    disambiguation_used = False
    if str(model.problem.status) == "infeasible_or_unbounded":
        disambiguation_used = True
        elapsed = time.perf_counter() - started
        remaining = max(0.01, float(time_limit_seconds) - elapsed)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            model.problem.solve(
                **{
                    **solve_options,
                    "TimeLimit": remaining,
                    "DualReductions": 0,
                }
            )
    wall = time.perf_counter() - started
    solver_status = str(model.problem.status)
    raw_selector = (
        tuple(float(value) for value in np.asarray(model.selector.value).ravel())
        if model.selector.value is not None else ()
    )
    selected = (
        _argmax_tap(selector_study, raw_selector)
        if raw_selector else ()
    )
    fractionality = max(
        (min(abs(value), abs(1.0 - value)) for value in raw_selector),
        default=float("inf"),
    )
    v_sq_values = _variable_values(model.v_sq)
    c_values = _variable_values(model.c_var)
    s_values = _variable_values(model.s_var)
    theta_values = _variable_values(model.theta)
    pg_values = _variable_values(model.pg)
    qg_values = _variable_values(model.qg)
    branch_flows = tuple(
        tuple(_expression_scalar_value(value) for value in flow)
        if all(
            _expression_scalar_value(value, missing=None) is not None
            for value in flow
        )
        else ()
        for flow in model.flows
    )
    maximum_violation = (
        _maximum_constraint_violation(model.constraints)
        if raw_selector else float("inf")
    )
    positions = {
        bus.bus_id: index for index, bus in enumerate(network.buses)
    }
    rank_residuals = []
    angle_residuals = []
    if v_sq_values and c_values and s_values and theta_values:
        for branch_index, branch in enumerate(network.branches):
            if branch.status <= 0:
                continue
            left = positions[branch.from_bus]
            right = positions[branch.to_bus]
            rank_residuals.append(abs(
                v_sq_values[left] * v_sq_values[right]
                - c_values[branch_index] ** 2
                - s_values[branch_index] ** 2
            ))
            angle_residuals.append(abs(
                theta_values[left] - theta_values[right]
                - math.atan2(s_values[branch_index], c_values[branch_index])
            ))
    extra = model.problem.solver_stats.extra_stats
    objective = (
        float(model.problem.value)
        if model.problem.value is not None else float("inf")
    )
    best_bound = float(getattr(extra, "ObjBound", float("-inf")))
    solver_status_code = int(getattr(extra, "Status", -1))
    node_count = float(getattr(extra, "NodeCount", float("nan")))
    solution_count = int(getattr(extra, "SolCount", 0))
    if solver_status == "optimal" and math.isfinite(objective):
        best_bound = min(objective, best_bound) if math.isfinite(best_bound) else objective
    bound_scale = max(
        1.0,
        abs(objective) if math.isfinite(objective) else 1.0,
        abs(best_bound) if math.isfinite(best_bound) else 1.0,
    )
    bound_safety_margin = 1e-6 + 1e-7 * bound_scale
    numerically_valid = bool(raw_selector) and (
        maximum_violation <= JOINT_MAXIMUM_CONSTRAINT_VIOLATION
    )
    native_bound_only_certified = (
        not raw_selector
        and solution_count == 0
        and solver_status_code in {9, 10, 15}
        and math.isfinite(best_bound)
    )
    certified_best_bound = (
        best_bound - bound_safety_margin
        if math.isfinite(best_bound)
        and (numerically_valid or native_bound_only_certified)
        else float("-inf")
    )
    relative_gap = (
        max(0.0, objective - best_bound) / max(abs(objective), 1.0)
        if math.isfinite(objective) and math.isfinite(best_bound)
        else float("inf")
    )
    integral = bool(raw_selector) and fractionality <= 1e-6
    if solver_status == "infeasible":
        status = "PASS_MISOCP_INFEASIBLE"
    elif raw_selector and not numerically_valid:
        status = "PARTIAL_MISOCP_NUMERICAL_VIOLATION"
    elif native_bound_only_certified:
        status = "PARTIAL_MISOCP_BOUND_ONLY"
    elif solver_status == "optimal" and integral:
        status = "PASS_OPTIMAL_MISOCP"
    elif integral and math.isfinite(best_bound):
        status = "PARTIAL_MISOCP_WITH_INCUMBENT"
    else:
        status = "PARTIAL_MISOCP_NO_INTEGER_INCUMBENT"
    return JabrJointMISOCPResult(
        status=status,
        solver_status=solver_status,
        solver_status_code=solver_status_code,
        objective=objective,
        best_bound=best_bound,
        certified_best_bound=certified_best_bound,
        bound_safety_margin=bound_safety_margin,
        relative_gap=relative_gap,
        selector_values=raw_selector,
        selected_selector_tap=selected,
        maximum_selector_fractionality=fractionality,
        maximum_constraint_violation=maximum_violation,
        maximum_rank_residual=max(rank_residuals, default=float("inf")),
        maximum_angle_residual_rad=max(angle_residuals, default=float("inf")),
        voltage_magnitude_pu=tuple(
            math.sqrt(max(0.0, value)) for value in v_sq_values
        ),
        voltage_angle_deg=tuple(math.degrees(value) for value in theta_values),
        generator_active_power_mw=pg_values,
        generator_reactive_power_mvar=qg_values,
        branch_flows_mw_mvar=branch_flows,
        node_count=node_count,
        solution_count=solution_count,
        inf_or_unbd_disambiguation_used=disambiguation_used,
        wall_seconds=wall,
        cycle_sdp_cut_count=model.cycle_sdp_cut_count,
        primal_numerically_valid=numerically_valid,
        native_bound_only_certified=native_bound_only_certified,
        mip_focus=mip_focus,
        initial_selector_tap_used=initial or (),
    )


def rank_jabr_joint_selector_taps(
    selector_study: JabrSelectorStudy,
    selector_values: Sequence[float],
    *,
    excluded_selector_taps: Sequence[Sequence[int]] = (),
    maximum_candidates: int = 16,
) -> tuple[tuple[int, ...], ...]:
    """Return best-first root roundings without materializing the Cartesian set."""
    if not isinstance(maximum_candidates, int) or maximum_candidates <= 0:
        raise ValueError("maximum selector candidates must be a positive integer")
    values = tuple(float(value) for value in selector_values)
    layout = selector_study.selector_layout
    if len(values) != layout.width:
        raise ValueError("joint selector rounding width mismatch")
    excluded = frozenset(
        selector_study.validate_tap_vector(tap)
        for tap in excluded_selector_taps
    )
    orders = []
    penalties = []
    for device_index, size in enumerate(layout.block_sizes):
        block = layout.block_slice(device_index)
        ranked = tuple(
            sorted(
                range(size),
                key=lambda state: (-values[block.start + state], state),
            )
        )
        orders.append(ranked)
        penalties.append(tuple(
            -math.log(max(1e-15, min(1.0, values[block.start + state])))
            for state in ranked
        ))
    origin = tuple(0 for _ in orders)
    heap = [(sum(row[0] for row in penalties), origin)]
    queued = {origin}
    ranked_taps = []
    while heap and len(ranked_taps) < maximum_candidates:
        _score, ranks = heapq.heappop(heap)
        tap = tuple(
            orders[index][rank]
            for index, rank in enumerate(ranks)
        )
        if tap not in excluded:
            ranked_taps.append(tap)
        for index, rank in enumerate(ranks):
            if rank + 1 >= len(orders[index]):
                continue
            child = ranks[:index] + (rank + 1,) + ranks[index + 1:]
            if child in queued:
                continue
            queued.add(child)
            child_score = (
                _score
                - penalties[index][rank]
                + penalties[index][rank + 1]
            )
            heapq.heappush(heap, (child_score, child))
    return tuple(ranked_taps)


def validate_joint_pure_point(
    network: MatpowerCase,
    controls: JabrControlData,
    selector_tap: Sequence[int],
) -> JabrJointPurePointValidation:
    selector_study = build_jabr_selector_study(network, controls)
    tap = selector_study.validate_tap_vector(selector_tap)
    joint = solve_jabr_joint_root(
        network,
        controls,
        time_limit_seconds=10.0,
        fixed_selector_tap=tap,
    )
    configuration = configuration_from_selector_tap(tap, network, controls)
    fixed_study = build_zero_pst_study(
        apply_jabr_configuration(network, controls, configuration)
    )
    fixed = solve_matpower_kocuk_node(
        fixed_study,
        (0,),
        build_matpower_root_bounds(fixed_study),
        use_edge_minor_cuts=True,
        use_angle_envelopes=True,
        solver_name="CLARABEL",
        time_limit_seconds=10.0,
        thermal_limit_model="active_power",
    )
    difference = joint.primal_objective - fixed.primal_objective_value
    return JabrJointPurePointValidation(
        selector_tap=tap,
        joint_objective=joint.primal_objective,
        fixed_kocuk_lower_bound=fixed.lower_bound,
        fixed_kocuk_primal_objective=fixed.primal_objective_value,
        objective_difference=difference,
        status=(
            "PASS_PURE_POINT_MATCH"
            if joint.solver_status in {"optimal", "optimal_inaccurate"}
            and fixed.solver_status in {"optimal", "optimal_inaccurate"}
            and abs(difference) <= 2e-4
            else "PARTIAL_PURE_POINT_MISMATCH"
        ),
    )


def _build_joint_model(
    network: MatpowerCase,
    controls: JabrControlData,
    selector_study: JabrSelectorStudy,
    fixed_tap: tuple[int, ...] | None,
    *,
    selector_integral: bool,
    excluded_taps: tuple[tuple[int, ...], ...] = (),
    cycle_sdp_cuts: tuple[RingCycleSDPCut, ...] = (),
) -> _JointModel:
    layout = selector_study.selector_layout
    bus_count = len(network.buses)
    branch_count = len(network.branches)
    generator_count = len(network.generators)
    selector = cp.Variable(
        layout.width,
        boolean=selector_integral,
        name="jabr_joint_selector",
    )
    v_sq = cp.Variable(bus_count, name="jabr_joint_v_sq")
    c_var = cp.Variable(branch_count, name="jabr_joint_c")
    s_var = cp.Variable(branch_count, name="jabr_joint_s")
    theta = cp.Variable(bus_count, name="jabr_joint_theta")
    pg = cp.Variable(generator_count, name="jabr_joint_pg")
    qg = cp.Variable(generator_count, name="jabr_joint_qg")
    constraints = []
    positions = {bus.bus_id: index for index, bus in enumerate(network.buses)}
    for device_index, size in enumerate(layout.block_sizes):
        block = layout.block_slice(device_index)
        constraints.append(cp.sum(selector[block]) == 1.0)
        constraints.append(selector[block] >= 0.0)
        constraints.append(selector[block] <= 1.0)
    if fixed_tap is not None:
        constraints.append(selector == np.asarray(layout.encode(fixed_tap), dtype=float))
    for excluded in excluded_taps:
        selected_indices = layout.selected_indices(excluded)
        constraints.append(
            cp.sum(selector[list(selected_indices)])
            <= len(layout.block_sizes) - 1
        )

    reference_position = positions[network.reference_bus_id]
    constraints.append(theta[reference_position] == 0.0)
    for bus_index, bus in enumerate(network.buses):
        constraints.extend((
            v_sq[bus_index] >= bus.vmin**2,
            v_sq[bus_index] <= bus.vmax**2,
        ))

    objective = 0.0
    objective_constant = 0.0
    costs = network.generator_costs[:generator_count]
    for index, (generator, cost) in enumerate(zip(network.generators, costs)):
        off_index = layout.block_slice(index).start
        on_index = off_index + 1
        alpha = selector[on_index]
        p_scale = max(1.0, abs(float(generator.pmax_mw)))
        q_scale = max(
            1.0,
            abs(float(generator.qmin_mvar)),
            abs(float(generator.qmax_mvar)),
        )
        constraints.extend((
            pg[index] / p_scale
            >= 0.2 * generator.pmax_mw / p_scale * alpha,
            pg[index] / p_scale
            <= generator.pmax_mw / p_scale * alpha,
            qg[index] / q_scale
            >= generator.qmin_mvar / q_scale * alpha,
            qg[index] / q_scale
            <= generator.qmax_mvar / q_scale * alpha,
        ))
        quadratic, linear, constant = (
            (0.0,) * (3 - len(cost.coefficients)) + cost.coefficients
        )
        if quadratic > 1e-12:
            # Scale the perspective cone so both scalar SOC coordinates remain
            # O(1) over the generator's complete on-domain.  This is exactly
            # equivalent to e * alpha >= q * pg**2 with e = scale * z; it only
            # avoids the severe q/pg/epigraph imbalance observed on case29 and
            # case39.  The tangent rows are globally valid supports of the same
            # perspective and improve the mixed-integer root without using an
            # AC or enumerated configuration.
            pmax = max(float(generator.pmax_mw), 1e-9)
            pmin = 0.2 * pmax
            cost_scale = max(1.0, float(quadratic) * pmax**2)
            scaled_epigraph = cp.Variable(
                nonneg=True,
                name=f"jabr_joint_scaled_cost_{index}",
            )
            constraints.append(
                cp.SOC(
                    scaled_epigraph + alpha,
                    cp.hstack((
                        2.0 * math.sqrt(quadratic / cost_scale) * pg[index],
                        scaled_epigraph - alpha,
                    )),
                )
            )
            for anchor in np.linspace(
                pmin,
                pmax,
                JOINT_COST_PERSPECTIVE_TANGENT_COUNT,
            ):
                constraints.append(
                    scaled_epigraph
                    >= (
                        2.0 * quadratic * float(anchor) * pg[index]
                        - quadratic * float(anchor) ** 2 * alpha
                    )
                    / cost_scale
                )
            objective += cost_scale * scaled_epigraph
        objective += linear * pg[index] + constant * alpha

    shunt_injections = [0.0 for _ in network.buses]
    offset = generator_count
    for bank_index, (bus_id, domain) in enumerate(zip(
        controls.capacitor_bus_ids,
        controls.capacitor_domains_mvar,
    )):
        bus_index = positions[bus_id]
        bus = network.buses[bus_index]
        block = layout.block_slice(offset + bank_index)
        local = cp.Variable(len(domain), name=f"jabr_joint_cap_vsq_{bank_index}")
        constraints.extend((
            cp.sum(local) == v_sq[bus_index],
            local >= bus.vmin**2 * selector[block],
            local <= bus.vmax**2 * selector[block],
        ))
        shunt_injections[bus_index] += sum(
            float(level) * local[state]
            for state, level in enumerate(domain)
        )
    offset += len(controls.capacitor_domains_mvar)
    for bank_index, (bus_id, domain) in enumerate(zip(
        controls.inductor_bus_ids,
        controls.inductor_domains_mvar,
    )):
        bus_index = positions[bus_id]
        bus = network.buses[bus_index]
        block = layout.block_slice(offset + bank_index)
        local = cp.Variable(len(domain), name=f"jabr_joint_ind_vsq_{bank_index}")
        constraints.extend((
            cp.sum(local) == v_sq[bus_index],
            local >= bus.vmin**2 * selector[block],
            local <= bus.vmax**2 * selector[block],
        ))
        shunt_injections[bus_index] += sum(
            float(level) * local[state]
            for state, level in enumerate(domain)
        )

    no_pst_study = build_zero_pst_study(network)
    bounds = build_matpower_root_bounds(no_pst_study)
    flows = []
    edge_count = 0
    angle_count = 0
    for branch_index, branch in enumerate(network.branches):
        c_lo, c_hi = bounds[f"cij_{branch_index}"]
        s_lo, s_hi = bounds[f"sij_{branch_index}"]
        if branch.status <= 0:
            constraints.extend((c_var[branch_index] == 0.0, s_var[branch_index] == 0.0))
            flows.append((0.0, 0.0, 0.0, 0.0))
            continue
        from_index = positions[branch.from_bus]
        to_index = positions[branch.to_bus]
        constraints.extend((
            c_var[branch_index] >= c_lo,
            c_var[branch_index] <= c_hi,
            s_var[branch_index] >= s_lo,
            s_var[branch_index] <= s_hi,
            cp.SOC(
                0.5 * (v_sq[from_index] + v_sq[to_index]),
                cp.hstack((
                    0.5 * (v_sq[from_index] - v_sq[to_index]),
                    c_var[branch_index],
                    s_var[branch_index],
                )),
            ),
        ))
        interval = supported_angle_interval(branch)
        if interval is not None:
            constraints.extend((
                c_var[branch_index] >= 0.0,
                s_var[branch_index] >= math.tan(math.radians(interval[0])) * c_var[branch_index],
                s_var[branch_index] <= math.tan(math.radians(interval[1])) * c_var[branch_index],
            ))
        for _m, _n, fv, fe, fd, gv, ge, gd in edge_minor_ec_planes(
            (network.buses[from_index].vmin**2, network.buses[from_index].vmax**2),
            (network.buses[to_index].vmin**2, network.buses[to_index].vmax**2),
            (c_lo, c_hi),
            (s_lo, s_hi),
        ):
            constraints.append(
                fv + fe * c_var[branch_index] + fd * s_var[branch_index]
                >= gv + ge * v_sq[from_index] + gd * v_sq[to_index]
            )
            edge_count += 1
        angle_difference = theta[from_index] - theta[to_index]
        for plane in compute_at_planes((c_lo, c_hi), (s_lo, s_hi)):
            affine = plane.gamma + plane.alpha * c_var[branch_index] + plane.beta * s_var[branch_index]
            constraints.append(
                angle_difference <= affine
                if plane.is_upper else angle_difference >= affine
            )
            angle_count += 1
        admittance = branch_admittance(branch, shift_deg=branch.angle_deg)
        c_value, s_value = c_var[branch_index], s_var[branch_index]
        pf = network.base_mva * (
            admittance.yff.real * v_sq[from_index]
            + admittance.yft.real * c_value
            + admittance.yft.imag * s_value
        )
        qf = network.base_mva * (
            -admittance.yff.imag * v_sq[from_index]
            - admittance.yft.imag * c_value
            + admittance.yft.real * s_value
        )
        pt = network.base_mva * (
            admittance.ytt.real * v_sq[to_index]
            + admittance.ytf.real * c_value
            - admittance.ytf.imag * s_value
        )
        qt = network.base_mva * (
            -admittance.ytt.imag * v_sq[to_index]
            - admittance.ytf.imag * c_value
            - admittance.ytf.real * s_value
        )
        if branch.rate_a_mva > 0.0:
            constraints.extend((
                pf / branch.rate_a_mva >= -1.0,
                pf / branch.rate_a_mva <= 1.0,
                pt / branch.rate_a_mva >= -1.0,
                pt / branch.rate_a_mva <= 1.0,
            ))
        flows.append((pf, qf, pt, qt))

    for cut in cycle_sdp_cuts:
        if cut.psd_min_eigenvalue < 0.0:
            raise ValueError("joint cycle-SDP cut lacks a PSD certificate")
        lhs = sum(
            cut.alpha[2 * local_index] * c_var[branch_index]
            + cut.alpha[2 * local_index + 1]
            * cut.s_signs[local_index]
            * s_var[branch_index]
            for local_index, branch_index in enumerate(cut.branch_indices)
        ) + sum(
            cut.alpha[2 * len(cut.branch_indices) + local_index]
            * v_sq[bus_index]
            for local_index, bus_index in enumerate(cut.cycle)
        )
        constraints.append(lhs >= cut.beta)

    for bus_index, bus in enumerate(network.buses):
        generators = tuple(
            index for index, generator in enumerate(network.generators)
            if generator.bus_id == bus.bus_id
        )
        outgoing = tuple(
            index for index, branch in enumerate(network.branches)
            if branch.status > 0 and branch.from_bus == bus.bus_id
        )
        incoming = tuple(
            index for index, branch in enumerate(network.branches)
            if branch.status > 0 and branch.to_bus == bus.bus_id
        )
        p_flow = sum(flows[index][0] for index in outgoing) + sum(
            flows[index][2] for index in incoming
        )
        q_flow = sum(flows[index][1] for index in outgoing) + sum(
            flows[index][3] for index in incoming
        )
        constraints.append(
            (
                sum(pg[index] for index in generators) - bus.pd_mw
                - p_flow - bus.gs_mw_at_1pu * v_sq[bus_index]
            )
            / network.base_mva
            == 0.0
        )
        constraints.append(
            (
                sum(qg[index] for index in generators)
                + shunt_injections[bus_index]
                - bus.qd_mvar
                - q_flow
                + bus.bs_mvar_at_1pu * v_sq[bus_index]
            )
            / network.base_mva
            == 0.0
        )
    # The unrestricted economic-dispatch floor is a redundant exact lower row
    # that improves numerical dual reconstruction without changing feasibility.
    floor = dispatch_cost_floor(network)
    constraints.append(objective >= floor)
    return _JointModel(
        problem=cp.Problem(cp.Minimize(objective), constraints),
        selector=selector,
        v_sq=v_sq,
        c_var=c_var,
        s_var=s_var,
        theta=theta,
        pg=pg,
        qg=qg,
        flows=tuple(flows),
        constraints=tuple(constraints),
        objective_constant=objective_constant,
        edge_minor_cut_count=edge_count,
        angle_envelope_count=angle_count,
        cycle_sdp_cut_count=len(cycle_sdp_cuts),
    )


def _variable_values(variable: cp.Variable) -> tuple[float, ...]:
    if variable.value is None:
        return ()
    return tuple(float(value) for value in np.asarray(variable.value).ravel())


def _maximum_constraint_violation(constraints: Sequence) -> float:
    maximum = 0.0
    for constraint in constraints:
        try:
            violation = constraint.violation()
        except (ValueError, TypeError):
            return float("inf")
        if violation is None:
            return float("inf")
        values = np.asarray(violation, dtype=float)
        if not np.all(np.isfinite(values)):
            return float("inf")
        maximum = max(maximum, float(np.max(values, initial=0.0)))
    return maximum


def _expression_scalar_value(value, *, missing=float("nan")):
    if isinstance(value, (int, float, np.number)):
        return float(value)
    raw = getattr(value, "value", None)
    if raw is None:
        return missing
    return float(np.asarray(raw))


def _argmax_tap(
    study: JabrSelectorStudy,
    selector_values: Sequence[float],
) -> tuple[int, ...]:
    values = tuple(float(value) for value in selector_values)
    if len(values) != study.selector_layout.width:
        raise ValueError("joint-root selector width mismatch")
    return tuple(
        study.selector_layout.tap_values_by_device[device_index][
            max(
                range(block.stop - block.start),
                key=lambda local_index: values[block.start + local_index],
            )
        ]
        for device_index, block in enumerate(
            study.selector_layout.block_slice(index)
            for index in range(len(study.selector_layout.block_sizes))
        )
    )
