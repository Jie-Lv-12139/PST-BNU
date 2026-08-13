from __future__ import annotations

import math
import time
import warnings
from dataclasses import dataclass
from math import isfinite
from typing import Any, Literal, Sequence

import cvxpy as cp
import numpy as np

from .at_envelopes import compute_at_planes
from .kocuk_edge import edge_minor_ec_planes
from .matpower_bounds import build_matpower_root_bounds
from .matpower_cycle import build_matpower_cycle_topology
from .matpower_kocuk_cost import (
    add_kocuk_quadratic_cost_constraints,
    build_kocuk_objective,
)
from .matpower_network import MatpowerPSTCase, branch_admittance
from .matpower_semantics import (
    dispatchable_load_power_factor_ratio,
    generator_capability_lines,
    supported_angle_interval,
)
from .parametric_obbt import ParametricOBBTCut
from .ring_socp_duals import audit_problem_duals, dual_constant_contribution
from .ring_cycle_mccormick import (
    RingCycleMcCormickCut,
    separate_ring_cycle_discretized_mccormick_cuts,
    separate_ring_cycle_mccormick_cuts,
)
from .ring_cycle_sdp import (
    RingCycleSDPCut,
    RingCycleSDPSeparationDiagnostics,
    _build_cycle_sdp_separation_workspace,
    separate_ring_cycle_sdp_cuts,
)
from .ring_cycle_topology import select_ring_cycles
from .spatial_branching import Bounds


SOLVED_STATUSES = {"optimal", "optimal_inaccurate"}
CERTIFIED_INFEASIBLE_STATUSES = {"infeasible"}
CERTIFIED_NODE_STATUSES = SOLVED_STATUSES | CERTIFIED_INFEASIBLE_STATUSES
KOCUK_DUAL_ABSOLUTE_GAP_TOLERANCE = 1e-4
KOCUK_DUAL_RELATIVE_GAP_TOLERANCE = 1e-6
KOCUK_DUAL_RELATIVE_SAFETY = 1e-8
KOCUK_DUAL_ABSOLUTE_SAFETY = 1e-8
KOCUK_MAXIMUM_CONSTRAINT_VIOLATION = 1e-5
KOCUK_CLARABEL_NUMERICAL_PROFILES = (
    "default",
    "balanced_equilibration",
    "wide_equilibration",
)


@dataclass(frozen=True)
class MatpowerDualInventoryRow:
    row_id: str
    category: str
    cone_type: str
    dual_entry_count: int
    max_dual_abs: float
    dual_objective_contribution: float


@dataclass(frozen=True)
class MatpowerKocukNodeResult:
    tap_vector: tuple[int, ...]
    solver_name: str
    solver_status: str
    lower_bound: float
    objective_mode: str
    pg_mw: tuple[float, ...]
    qg_mvar: tuple[float, ...]
    v_sq: tuple[float, ...]
    c_values: tuple[float, ...]
    s_values: tuple[float, ...]
    theta_values: tuple[float, ...]
    angle_residuals: tuple[float, ...]
    rank_residuals: tuple[float, ...]
    max_angle_residual: float
    max_rank_residual: float
    max_constraint_violation: float
    edge_minor_cut_count: int
    angle_envelope_count: int
    parametric_obbt_cut_count: int
    dual_available: bool
    dual_constraint_count: int
    dual_soc_constraint_count: int
    dual_objective_value: float
    dual_objective_gap: float
    constraint_inventory: tuple[MatpowerDualInventoryRow, ...]
    constraint_inventory_count: int
    missing_dual_constraint_count: int
    primal_objective_value: float = float("inf")
    native_lower_bound: float = float("-inf")
    native_bound_available: bool = False
    native_solver_status_code: int = -1
    lower_bound_source: str = "unavailable"
    lower_bound_safety_margin: float = float("inf")
    thermal_limit_model: str = "apparent_power"
    numerical_profile: str = "default"
    solver_attempt_count: int = 1
    solver_recovered: bool = False


@dataclass(frozen=True)
class MatpowerKocukCutLoopResult:
    node: MatpowerKocukNodeResult
    solve_count: int
    cycle_basis_count: int
    cycle_mccormick_cut_count: int
    cycle_discretized_mccormick_cut_count: int
    cycle_sdp_cut_count: int
    max_separated_violation: float
    final_separation_violation: float
    min_cycle_sdp_eigenvalue: float = float("inf")
    time_limit_reached: bool = False
    active_cycle_mccormick_cuts: tuple[RingCycleMcCormickCut, ...] = ()
    active_cycle_discretized_mccormick_cuts: tuple[RingCycleMcCormickCut, ...] = ()
    active_cycle_sdp_cuts: tuple[RingCycleSDPCut, ...] = ()
    cycle_sdp_solver_error_count: int = 0
    cycle_sdp_skipped_cycle_count: int = 0
    solver_attempt_count: int = 0
    solver_recovered_solve_count: int = 0
    solver_exhausted_recovery_count: int = 0


@dataclass(frozen=True)
class _NodeVariables:
    v_sq: Any
    c_var: Any
    s_var: Any
    theta: Any
    pg: Any
    qg: Any
    p_quadratic_cost: Any
    q_quadratic_cost: Any


@dataclass(frozen=True)
class _NodeModel:
    problem: cp.Problem
    variables: _NodeVariables
    constraints: tuple[Any, ...]
    specs: tuple[tuple[str, str, Any], ...]
    edge_minor_cut_count: int
    angle_envelope_count: int
    parametric_obbt_cut_count: int
    objective_constant: float
    objective_mode: str
    thermal_limit_model: str


def build_matpower_kocuk_unsolved_result(
    study: MatpowerPSTCase,
    tap_vector: Sequence[int],
    *,
    solver_name: str,
    status: str = "wall_time_limit",
    thermal_limit_model: Literal[
        "apparent_power", "active_power"
    ] = "apparent_power",
    numerical_profile: str = "unavailable",
    solver_attempt_count: int = 0,
) -> MatpowerKocukNodeResult:
    taps = study.validate_tap_vector(tap_vector)
    return MatpowerKocukNodeResult(
        tap_vector=taps,
        solver_name=solver_name,
        solver_status=status,
        lower_bound=float("-inf"),
        objective_mode="generation_cost",
        pg_mw=(),
        qg_mvar=(),
        v_sq=(),
        c_values=(),
        s_values=(),
        theta_values=(),
        angle_residuals=(),
        rank_residuals=(),
        max_angle_residual=float("inf"),
        max_rank_residual=float("inf"),
        max_constraint_violation=float("inf"),
        edge_minor_cut_count=0,
        angle_envelope_count=0,
        parametric_obbt_cut_count=0,
        dual_available=False,
        dual_constraint_count=0,
        dual_soc_constraint_count=0,
        dual_objective_value=float("-inf"),
        dual_objective_gap=float("inf"),
        constraint_inventory=(),
        constraint_inventory_count=0,
        missing_dual_constraint_count=0,
        thermal_limit_model=thermal_limit_model,
        numerical_profile=numerical_profile,
        solver_attempt_count=solver_attempt_count,
        solver_recovered=False,
    )


def solve_matpower_kocuk_node(
    study: MatpowerPSTCase,
    tap_vector: Sequence[int],
    bounds: Bounds,
    *,
    use_edge_minor_cuts: bool = True,
    use_angle_envelopes: bool = True,
    objective_variable: tuple[Literal["cij", "sij"], int] | None = None,
    objective_sense: Literal["min", "max"] = "min",
    solver_name: str = "CLARABEL",
    cycle_mccormick_cuts: tuple[RingCycleMcCormickCut, ...] = (),
    cycle_sdp_cuts: tuple[RingCycleSDPCut, ...] = (),
    parametric_obbt_cuts: tuple[ParametricOBBTCut, ...] = (),
    time_limit_seconds: float | None = None,
    thermal_limit_model: Literal["apparent_power", "active_power"] = "apparent_power",
) -> MatpowerKocukNodeResult:
    taps = study.validate_tap_vector(tap_vector)
    time_limit = _normalise_time_limit(time_limit_seconds)
    if solver_name not in cp.installed_solvers():
        raise ValueError(f"conic solver is not installed: {solver_name}")
    _validate_bounds(study, bounds)
    if thermal_limit_model not in {"apparent_power", "active_power"}:
        raise ValueError(
            "Kocuk thermal limit model must be apparent_power or active_power"
        )
    start = time.perf_counter()
    deadline = start + time_limit if time_limit is not None else None
    profiles = (
        KOCUK_CLARABEL_NUMERICAL_PROFILES
        if solver_name == "CLARABEL"
        else ("default",)
    )
    for attempt_index, numerical_profile in enumerate(profiles):
        model = _build_node_model(
            study,
            taps,
            bounds,
            use_edge_minor_cuts=use_edge_minor_cuts,
            use_angle_envelopes=use_angle_envelopes,
            objective_variable=objective_variable,
            objective_sense=objective_sense,
            cycle_mccormick_cuts=cycle_mccormick_cuts,
            cycle_sdp_cuts=cycle_sdp_cuts,
            parametric_obbt_cuts=parametric_obbt_cuts,
            thermal_limit_model=thermal_limit_model,
        )
        remaining = (
            time_limit
            if attempt_index == 0
            else _remaining_seconds(deadline)
        )
        if remaining is not None and remaining <= 0.0:
            return build_matpower_kocuk_unsolved_result(
                study,
                taps,
                solver_name=solver_name,
                status="time_limit",
                thermal_limit_model=thermal_limit_model,
                numerical_profile=numerical_profile,
                solver_attempt_count=attempt_index,
            )
        solve_options = _kocuk_solve_options(
            solver_name,
            time_limit_seconds=remaining,
            numerical_profile=numerical_profile,
        )
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                model.problem.solve(**solve_options)
        except cp.error.SolverError:
            continue
        return _build_result(
            study,
            taps,
            model,
            solver_name,
            numerical_profile=numerical_profile,
            solver_attempt_count=attempt_index + 1,
        )
    return build_matpower_kocuk_unsolved_result(
        study,
        taps,
        solver_name=solver_name,
        status="solver_error",
        thermal_limit_model=thermal_limit_model,
        numerical_profile=profiles[-1],
        solver_attempt_count=len(profiles),
    )


def _kocuk_solve_options(
    solver_name: str,
    *,
    time_limit_seconds: float | None,
    numerical_profile: str,
) -> dict[str, Any]:
    solve_options: dict[str, Any] = {"solver": solver_name}
    if solver_name == "CLARABEL":
        if numerical_profile not in KOCUK_CLARABEL_NUMERICAL_PROFILES:
            raise ValueError("unknown Kocuk Clarabel numerical profile")
        solve_options.update({
            "tol_gap_abs": 1e-9,
            "tol_gap_rel": 1e-9,
            "tol_feas": 1e-9,
            "max_iter": 500,
        })
        if numerical_profile == "balanced_equilibration":
            solve_options.update({
                "equilibrate_max_iter": 20,
                "equilibrate_min_scaling": 1e-6,
                "equilibrate_max_scaling": 1e6,
            })
        elif numerical_profile == "wide_equilibration":
            solve_options.update({
                "equilibrate_max_iter": 50,
                "equilibrate_min_scaling": 1e-8,
                "equilibrate_max_scaling": 1e8,
            })
        if time_limit_seconds is not None:
            solve_options["time_limit"] = time_limit_seconds
    elif solver_name == "GUROBI":
        solve_options.update({
            "BarConvTol": 1e-9,
            "BarIterLimit": 5000,
            "NumericFocus": 3,
            "Presolve": 0,
            "Aggregate": 0,
            "QCPDual": 1,
            "ScaleFlag": 2,
        })
        if time_limit_seconds is not None:
            solve_options["TimeLimit"] = time_limit_seconds
    return solve_options


def _normalise_time_limit(value: float | None) -> float | None:
    if value is None:
        return None
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0.0
    ):
        raise ValueError("Kocuk solver time limit must be finite and positive")
    return float(value)


def solve_matpower_kocuk_root_cut_loop(
    study: MatpowerPSTCase,
    tap_vector: Sequence[int],
    bounds: Bounds,
    *,
    max_cut_rounds: int = 8,
    cut_tolerance: float = 1e-7,
    use_cycle_mccormick: bool = True,
    use_cycle_discretized_mccormick: bool = True,
    use_cycle_sdp: bool = True,
    use_edge_minor_cuts: bool = True,
    use_angle_envelopes: bool = True,
    solver_name: str = "CLARABEL",
    parametric_obbt_cuts: tuple[ParametricOBBTCut, ...] = (),
    cycle_branch_indices: tuple[int, ...] | None = None,
    initial_cycle_mccormick_cuts: tuple[RingCycleMcCormickCut, ...] = (),
    initial_cycle_discretized_mccormick_cuts: tuple[RingCycleMcCormickCut, ...] = (),
    initial_cycle_sdp_cuts: tuple[RingCycleSDPCut, ...] = (),
    cut_id_namespace: str = "matpower",
    max_wall_seconds: float | None = None,
    thermal_limit_model: Literal[
        "apparent_power", "active_power"
    ] = "apparent_power",
) -> MatpowerKocukCutLoopResult:
    if max_cut_rounds < 0:
        raise ValueError("max_cut_rounds must be nonnegative")
    wall_limit = _normalise_time_limit(max_wall_seconds)
    deadline = time.perf_counter() + wall_limit if wall_limit is not None else None
    taps = study.validate_tap_vector(tap_vector)
    topology = build_matpower_cycle_topology(study.network)
    cycle_sdp_workspace = (
        _build_cycle_sdp_separation_workspace(topology, cycle_branch_indices)
        if use_cycle_sdp
        else ()
    )
    active_m = initial_cycle_mccormick_cuts
    active_md = initial_cycle_discretized_mccormick_cuts
    active_s = initial_cycle_sdp_cuts
    cycle_sdp_diagnostics = RingCycleSDPSeparationDiagnostics()
    remaining = _remaining_seconds(deadline)
    if remaining is not None and remaining <= 0.0:
        return MatpowerKocukCutLoopResult(
            node=build_matpower_kocuk_unsolved_result(
                study,
                taps,
                solver_name=solver_name,
                thermal_limit_model=thermal_limit_model,
            ),
            solve_count=0,
            cycle_basis_count=len(select_ring_cycles(topology)),
            cycle_mccormick_cut_count=0,
            cycle_discretized_mccormick_cut_count=0,
            cycle_sdp_cut_count=0,
            max_separated_violation=0.0,
            final_separation_violation=0.0,
            time_limit_reached=True,
        )
    node = solve_matpower_kocuk_node(
        study,
        taps,
        bounds,
        solver_name=solver_name,
        use_edge_minor_cuts=use_edge_minor_cuts,
        use_angle_envelopes=use_angle_envelopes,
        cycle_mccormick_cuts=active_m + active_md,
        cycle_sdp_cuts=active_s,
        parametric_obbt_cuts=parametric_obbt_cuts,
        time_limit_seconds=remaining,
        thermal_limit_model=thermal_limit_model,
    )
    solve_count = 1
    solver_attempt_count = getattr(node, "solver_attempt_count", 1)
    solver_recovered_solve_count = int(
        getattr(node, "solver_recovered", False)
    )
    solver_exhausted_recovery_count = int(
        node.solver_status == "solver_error"
    )
    max_violation = 0.0
    final_violation = 0.0
    if node.solver_status not in SOLVED_STATUSES or not node.c_values:
        remaining = _remaining_seconds(deadline)
        return MatpowerKocukCutLoopResult(
            node=node,
            solve_count=solve_count,
            cycle_basis_count=len(select_ring_cycles(topology)),
            cycle_mccormick_cut_count=0,
            cycle_discretized_mccormick_cut_count=0,
            cycle_sdp_cut_count=0,
            max_separated_violation=0.0,
            final_separation_violation=0.0,
            min_cycle_sdp_eigenvalue=float("inf"),
            time_limit_reached=(
                wall_limit is not None
                and (
                    _is_time_limit_status(node.solver_status)
                    or (remaining is not None and remaining <= 0.0)
                )
            ),
            solver_attempt_count=solver_attempt_count,
            solver_recovered_solve_count=solver_recovered_solve_count,
            solver_exhausted_recovery_count=(
                solver_exhausted_recovery_count
            ),
        )
    time_limit_reached = False
    for round_index in range(max_cut_rounds):
        remaining = _remaining_seconds(deadline)
        if remaining is not None and remaining <= 0.0:
            time_limit_reached = True
            break
        new_m = (
            separate_ring_cycle_mccormick_cuts(
                topology,
                bounds,
                node.c_values,
                node.s_values,
                node.v_sq,
                tolerance=cut_tolerance,
                cut_id_prefix=f"{cut_id_namespace}_sep_m_round_{round_index}",
                required_branch_indices=cycle_branch_indices,
            )
            if use_cycle_mccormick else ()
        )
        new_md = (
            separate_ring_cycle_discretized_mccormick_cuts(
                topology,
                bounds,
                node.c_values,
                node.s_values,
                node.v_sq,
                tolerance=cut_tolerance,
                cut_id_prefix=f"{cut_id_namespace}_sep_md_round_{round_index}",
                required_branch_indices=cycle_branch_indices,
            )
            if use_cycle_discretized_mccormick else ()
        )
        new_s = (
            separate_ring_cycle_sdp_cuts(
                topology,
                node.c_values,
                node.s_values,
                node.v_sq,
                tolerance=cut_tolerance,
                cut_id_prefix=f"{cut_id_namespace}_sep_s_round_{round_index}",
                workspace=cycle_sdp_workspace,
                required_branch_indices=cycle_branch_indices,
                diagnostics=cycle_sdp_diagnostics,
            )
            if use_cycle_sdp else ()
        )
        final_violation = max(
            tuple(cut.violation for cut in new_m + new_md + new_s),
            default=0.0,
        )
        max_violation = max(max_violation, final_violation)
        if not (new_m or new_md or new_s):
            break
        remaining = _remaining_seconds(deadline)
        if remaining is not None and remaining <= 0.0:
            time_limit_reached = True
            break
        candidate_m = active_m + new_m
        candidate_md = active_md + new_md
        candidate_s = active_s + new_s
        candidate_node = solve_matpower_kocuk_node(
            study,
            taps,
            bounds,
            solver_name=solver_name,
            use_edge_minor_cuts=use_edge_minor_cuts,
            use_angle_envelopes=use_angle_envelopes,
            cycle_mccormick_cuts=candidate_m + candidate_md,
            cycle_sdp_cuts=candidate_s,
            parametric_obbt_cuts=parametric_obbt_cuts,
            time_limit_seconds=remaining,
            thermal_limit_model=thermal_limit_model,
        )
        solve_count += 1
        solver_attempt_count += getattr(
            candidate_node, "solver_attempt_count", 1
        )
        solver_recovered_solve_count += int(
            getattr(candidate_node, "solver_recovered", False)
        )
        solver_exhausted_recovery_count += int(
            candidate_node.solver_status == "solver_error"
        )
        if candidate_node.solver_status in CERTIFIED_INFEASIBLE_STATUSES:
            active_m = candidate_m
            active_md = candidate_md
            active_s = candidate_s
            node = candidate_node
            break
        if candidate_node.solver_status not in SOLVED_STATUSES or not candidate_node.c_values:
            remaining = _remaining_seconds(deadline)
            time_limit_reached = wall_limit is not None and (
                _is_time_limit_status(candidate_node.solver_status)
                or (remaining is not None and remaining <= 0.0)
            )
            break
        active_m = candidate_m
        active_md = candidate_md
        active_s = candidate_s
        node = candidate_node
    return MatpowerKocukCutLoopResult(
        node=node,
        solve_count=solve_count,
        cycle_basis_count=len(select_ring_cycles(topology)),
        cycle_mccormick_cut_count=len(active_m),
        cycle_discretized_mccormick_cut_count=len(active_md),
        cycle_sdp_cut_count=len(active_s),
        max_separated_violation=max_violation,
        final_separation_violation=final_violation,
        min_cycle_sdp_eigenvalue=min(
            (cut.psd_min_eigenvalue for cut in active_s),
            default=float("inf"),
        ),
        time_limit_reached=time_limit_reached,
        active_cycle_mccormick_cuts=active_m,
        active_cycle_discretized_mccormick_cuts=active_md,
        active_cycle_sdp_cuts=active_s,
        cycle_sdp_solver_error_count=cycle_sdp_diagnostics.solver_error_count,
        cycle_sdp_skipped_cycle_count=cycle_sdp_diagnostics.skipped_cycle_count,
        solver_attempt_count=solver_attempt_count,
        solver_recovered_solve_count=solver_recovered_solve_count,
        solver_exhausted_recovery_count=solver_exhausted_recovery_count,
    )


def _remaining_seconds(deadline: float | None) -> float | None:
    return None if deadline is None else deadline - time.perf_counter()


def _is_time_limit_status(status: str) -> bool:
    return str(status).lower() in {"user_limit", "time_limit", "timelimit"}


def _validate_bounds(study: MatpowerPSTCase, bounds: Bounds) -> None:
    for branch_idx, branch in enumerate(study.network.branches):
        for prefix in ("cij", "sij"):
            key = f"{prefix}_{branch_idx}"
            if key not in bounds:
                raise ValueError(f"missing spatial bound: {key}")
            lo, hi = bounds[key]
            if not isfinite(lo) or not isfinite(hi) or lo > hi:
                raise ValueError(f"invalid spatial bound: {key}")


def _build_node_model(
    study: MatpowerPSTCase,
    taps: tuple[int, ...],
    bounds: Bounds,
    *,
    use_edge_minor_cuts: bool,
    use_angle_envelopes: bool,
    objective_variable: tuple[Literal["cij", "sij"], int] | None,
    objective_sense: Literal["min", "max"],
    cycle_mccormick_cuts: tuple[RingCycleMcCormickCut, ...],
    cycle_sdp_cuts: tuple[RingCycleSDPCut, ...],
    parametric_obbt_cuts: tuple[ParametricOBBTCut, ...],
    thermal_limit_model: Literal["apparent_power", "active_power"],
) -> _NodeModel:
    case = study.network
    variables = _make_variables(case)
    constraints: list[Any] = []
    specs: list[tuple[str, str, Any]] = []

    def add(row_id: str, category: str, constraint: Any) -> None:
        constraints.append(constraint)
        specs.append((row_id, category, constraint))

    _add_voltage_generator_constraints(case, variables, add)
    add_kocuk_quadratic_cost_constraints(case, variables, add)
    _add_branch_constraints(
        study,
        taps,
        bounds,
        variables,
        add,
        thermal_limit_model=thermal_limit_model,
    )
    edge_count = _add_edge_minor_constraints(
        study, bounds, variables, add
    ) if use_edge_minor_cuts else 0
    _add_cycle_mccormick_constraints(cycle_mccormick_cuts, variables, add)
    _add_cycle_sdp_constraints(cycle_sdp_cuts, variables, add)
    _add_parametric_obbt_constraints(
        study,
        taps,
        parametric_obbt_cuts,
        variables,
        add,
    )
    angle_count = _add_angle_envelopes(
        study, bounds, variables, add
    ) if use_angle_envelopes else 0
    _add_balance_constraints(study, taps, variables, add)
    objective, objective_constant, objective_mode = build_kocuk_objective(
        case,
        variables,
        objective_variable,
        objective_sense,
    )
    return _NodeModel(
        problem=cp.Problem(cp.Minimize(objective), constraints),
        variables=variables,
        constraints=tuple(constraints),
        specs=tuple(specs),
        edge_minor_cut_count=edge_count,
        angle_envelope_count=angle_count,
        parametric_obbt_cut_count=len(parametric_obbt_cuts),
        objective_constant=objective_constant,
        objective_mode=objective_mode,
        thermal_limit_model=thermal_limit_model,
    )


def _make_variables(case) -> _NodeVariables:
    return _NodeVariables(
        v_sq=cp.Variable(len(case.buses), name="matpower_kocuk_v_sq"),
        c_var=cp.Variable(len(case.branches), name="matpower_kocuk_c"),
        s_var=cp.Variable(len(case.branches), name="matpower_kocuk_s"),
        theta=cp.Variable(len(case.buses), name="matpower_kocuk_theta"),
        pg=cp.Variable(len(case.generators), name="matpower_kocuk_pg"),
        qg=cp.Variable(len(case.generators), name="matpower_kocuk_qg"),
        p_quadratic_cost=cp.Variable(
            len(case.generators), name="matpower_kocuk_p_quadratic_cost"
        ),
        q_quadratic_cost=cp.Variable(
            len(case.generators), name="matpower_kocuk_q_quadratic_cost"
        ),
    )


def _add_voltage_generator_constraints(case, variables: _NodeVariables, add) -> None:
    reference_position = tuple(bus.bus_id for bus in case.buses).index(case.reference_bus_id)
    add("reference_angle", "reference", variables.theta[reference_position] == 0.0)
    for idx, bus in enumerate(case.buses):
        add(f"v_sq_{idx}_lower", "voltage_bound", variables.v_sq[idx] >= bus.vmin**2)
        add(f"v_sq_{idx}_upper", "voltage_bound", variables.v_sq[idx] <= bus.vmax**2)
    for idx, generator in enumerate(case.generators):
        p_scale = max(
            1.0,
            abs(float(generator.pmin_mw)),
            abs(float(generator.pmax_mw)),
        )
        q_scale = max(
            1.0,
            abs(float(generator.qmin_mvar)),
            abs(float(generator.qmax_mvar)),
        )
        if generator.status > 0:
            add(f"pg_{idx}_lower", "generator_bound", variables.pg[idx] / p_scale >= generator.pmin_mw / p_scale)
            add(f"pg_{idx}_upper", "generator_bound", variables.pg[idx] / p_scale <= generator.pmax_mw / p_scale)
            add(f"qg_{idx}_lower", "generator_bound", variables.qg[idx] / q_scale >= generator.qmin_mvar / q_scale)
            add(f"qg_{idx}_upper", "generator_bound", variables.qg[idx] / q_scale <= generator.qmax_mvar / q_scale)
        else:
            add(f"pg_{idx}_offline", "generator_status", variables.pg[idx] == 0.0)
            add(f"qg_{idx}_offline", "generator_status", variables.qg[idx] == 0.0)
        capability = generator_capability_lines(generator)
        if capability:
            upper, lower = capability
            add(
                f"generator_capability_upper_{idx}",
                "generator_capability",
                (
                    variables.qg[idx]
                    - upper.slope * variables.pg[idx]
                    - upper.intercept
                ) / q_scale <= 0.0,
            )
            add(
                f"generator_capability_lower_{idx}",
                "generator_capability",
                (
                    variables.qg[idx]
                    - lower.slope * variables.pg[idx]
                    - lower.intercept
                ) / q_scale >= 0.0,
            )
        power_factor = dispatchable_load_power_factor_ratio(generator)
        if power_factor is not None:
            add(
                f"dispatchable_load_power_factor_{idx}",
                "dispatchable_load",
                (
                    variables.qg[idx]
                    - power_factor * variables.pg[idx]
                ) / max(p_scale, q_scale) == 0.0,
            )


def _add_branch_constraints(
    study: MatpowerPSTCase,
    taps: tuple[int, ...],
    bounds: Bounds,
    variables: _NodeVariables,
    add,
    *,
    thermal_limit_model: Literal["apparent_power", "active_power"],
) -> None:
    case = study.network
    positions = {bus.bus_id: idx for idx, bus in enumerate(case.buses)}
    for idx, branch in enumerate(case.branches):
        c_lo, c_hi = bounds[f"cij_{idx}"]
        s_lo, s_hi = bounds[f"sij_{idx}"]
        if branch.status <= 0:
            add(f"c_{idx}_offline", "branch_status", variables.c_var[idx] == 0.0)
            add(f"s_{idx}_offline", "branch_status", variables.s_var[idx] == 0.0)
            continue
        from_idx, to_idx = positions[branch.from_bus], positions[branch.to_bus]
        add(f"c_branch_{idx}_lower", "box_bound", variables.c_var[idx] >= c_lo)
        add(f"c_branch_{idx}_upper", "box_bound", variables.c_var[idx] <= c_hi)
        add(f"s_branch_{idx}_lower", "box_bound", variables.s_var[idx] >= s_lo)
        add(f"s_branch_{idx}_upper", "box_bound", variables.s_var[idx] <= s_hi)
        add(
            f"edge_soc_{idx}",
            "edge_soc",
            cp.SOC(
                0.5 * (variables.v_sq[from_idx] + variables.v_sq[to_idx]),
                cp.hstack((
                    0.5 * (variables.v_sq[from_idx] - variables.v_sq[to_idx]),
                    variables.c_var[idx],
                    variables.s_var[idx],
                )),
            ),
        )
        interval = supported_angle_interval(branch)
        if interval is not None:
            add(f"angle_c_positive_{idx}", "angle_bound", variables.c_var[idx] >= 0.0)
            add(
                f"angle_min_{idx}",
                "angle_bound",
                variables.s_var[idx]
                >= math.tan(math.radians(interval[0])) * variables.c_var[idx],
            )
            add(
                f"angle_max_{idx}",
                "angle_bound",
                variables.s_var[idx]
                <= math.tan(math.radians(interval[1])) * variables.c_var[idx],
            )
        pf, qf, pt, qt = _branch_flow_expressions(
            study, taps, idx, variables, positions
        )
        if branch.rate_a_mva > 0.0 and thermal_limit_model == "apparent_power":
            add(f"thermal_from_{idx}", "thermal_soc", cp.SOC(1.0, cp.hstack((pf / branch.rate_a_mva, qf / branch.rate_a_mva))))
            add(f"thermal_to_{idx}", "thermal_soc", cp.SOC(1.0, cp.hstack((pt / branch.rate_a_mva, qt / branch.rate_a_mva))))
        elif branch.rate_a_mva > 0.0:
            add(
                f"active_thermal_from_lower_{idx}",
                "thermal_linear",
                pf / branch.rate_a_mva >= -1.0,
            )
            add(
                f"active_thermal_from_upper_{idx}",
                "thermal_linear",
                pf / branch.rate_a_mva <= 1.0,
            )
            add(
                f"active_thermal_to_lower_{idx}",
                "thermal_linear",
                pt / branch.rate_a_mva >= -1.0,
            )
            add(
                f"active_thermal_to_upper_{idx}",
                "thermal_linear",
                pt / branch.rate_a_mva <= 1.0,
            )


def _branch_flow_expressions(study, taps, branch_idx, variables, positions):
    case = study.network
    branch = case.branches[branch_idx]
    from_idx, to_idx = positions[branch.from_bus], positions[branch.to_bus]
    admittance = branch_admittance(
        branch,
        shift_deg=study.branch_shift_deg(branch_idx, taps),
    )
    c_value, s_value = variables.c_var[branch_idx], variables.s_var[branch_idx]
    pf = case.base_mva * (
        admittance.yff.real * variables.v_sq[from_idx]
        + admittance.yft.real * c_value
        + admittance.yft.imag * s_value
    )
    qf = case.base_mva * (
        -admittance.yff.imag * variables.v_sq[from_idx]
        - admittance.yft.imag * c_value
        + admittance.yft.real * s_value
    )
    pt = case.base_mva * (
        admittance.ytt.real * variables.v_sq[to_idx]
        + admittance.ytf.real * c_value
        - admittance.ytf.imag * s_value
    )
    qt = case.base_mva * (
        -admittance.ytt.imag * variables.v_sq[to_idx]
        - admittance.ytf.imag * c_value
        - admittance.ytf.real * s_value
    )
    return pf, qf, pt, qt


def _add_edge_minor_constraints(study, bounds, variables, add) -> int:
    case = study.network
    positions = {bus.bus_id: idx for idx, bus in enumerate(case.buses)}
    count = 0
    for idx, branch in enumerate(case.branches):
        if branch.status <= 0:
            continue
        if supported_angle_interval(branch) is None:
            continue
        from_idx, to_idx = positions[branch.from_bus], positions[branch.to_bus]
        from_bus, to_bus = case.buses[from_idx], case.buses[to_idx]
        for m_idx, n_idx, f_v, f_eta, f_delta, g_v, g_eta, g_delta in edge_minor_ec_planes(
            (from_bus.vmin**2, from_bus.vmax**2),
            (to_bus.vmin**2, to_bus.vmax**2),
            bounds[f"cij_{idx}"],
            bounds[f"sij_{idx}"],
        ):
            lhs = f_v + f_eta * variables.c_var[idx] + f_delta * variables.s_var[idx]
            rhs = g_v + g_eta * variables.v_sq[from_idx] + g_delta * variables.v_sq[to_idx]
            add(f"edge_minor_ec_{idx}_m{m_idx}_n{n_idx}", "edge_minor_ec", lhs >= rhs)
            count += 1
    return count


def _add_angle_envelopes(study, bounds, variables, add) -> int:
    case = study.network
    positions = {bus.bus_id: idx for idx, bus in enumerate(case.buses)}
    count = 0
    for idx, branch in enumerate(case.branches):
        if branch.status <= 0:
            continue
        theta_difference = variables.theta[positions[branch.from_bus]] - variables.theta[positions[branch.to_bus]]
        for plane_idx, plane in enumerate(
            compute_at_planes(bounds[f"cij_{idx}"], bounds[f"sij_{idx}"])
        ):
            affine = plane.gamma + plane.alpha * variables.c_var[idx] + plane.beta * variables.s_var[idx]
            constraint = theta_difference <= affine if plane.is_upper else theta_difference >= affine
            add(f"angle_envelope_{idx}_{plane_idx}", "angle_envelope", constraint)
            count += 1
    return count


def _add_cycle_mccormick_constraints(cuts, variables, add) -> None:
    for cut in cuts:
        lhs = sum(
            cut.alpha[2 * local_idx] * variables.c_var[branch_idx]
            + cut.alpha[2 * local_idx + 1]
            * cut.s_signs[local_idx]
            * variables.s_var[branch_idx]
            for local_idx, branch_idx in enumerate(cut.branch_indices)
        ) + sum(
            cut.voltage_alpha[local_idx] * variables.v_sq[bus_idx]
            for local_idx, bus_idx in enumerate(cut.cycle)
        )
        add(cut.cut_id, "cycle_mccormick", lhs >= cut.beta)


def _add_cycle_sdp_constraints(cuts, variables, add) -> None:
    for cut in cuts:
        if cut.psd_min_eigenvalue < 0.0:
            raise ValueError("cycle SDP cut lacks a PSD certificate")
        lhs = sum(
            cut.alpha[2 * local_idx] * variables.c_var[branch_idx]
            + cut.alpha[2 * local_idx + 1]
            * cut.s_signs[local_idx]
            * variables.s_var[branch_idx]
            for local_idx, branch_idx in enumerate(cut.branch_indices)
        ) + sum(
            cut.alpha[2 * len(cut.branch_indices) + local_idx]
            * variables.v_sq[bus_idx]
            for local_idx, bus_idx in enumerate(cut.cycle)
        )
        add(cut.cut_id, "cycle_sdp", lhs >= cut.beta)


def _add_parametric_obbt_constraints(study, taps, cuts, variables, add) -> None:
    if not cuts:
        return
    y = study.selector_layout.encode(study.validate_tap_vector(taps))
    for cut_index, cut in enumerate(cuts):
        variable = _parametric_variable(cut.variable_name, variables)
        bound = cut.bound_value(y)
        constraint = variable >= bound if cut.sense == "lower" else variable <= bound
        add(
            f"parametric_obbt_{cut_index}_{cut.sense}_{cut.variable_name}",
            "parametric_obbt",
            constraint,
        )


def _parametric_variable(variable_name: str, variables):
    prefix, separator, index_text = variable_name.rpartition("_")
    if not separator:
        raise ValueError(f"invalid parametric OBBT variable: {variable_name}")
    try:
        index = int(index_text)
    except ValueError as exc:
        raise ValueError(f"invalid parametric OBBT variable: {variable_name}") from exc
    if prefix == "v_sq":
        return variables.v_sq[index]
    if prefix == "cij":
        return variables.c_var[index]
    if prefix == "sij":
        return variables.s_var[index]
    raise ValueError(f"unsupported parametric OBBT variable: {variable_name}")


def _add_balance_constraints(study, taps, variables, add) -> None:
    case = study.network
    positions = {bus.bus_id: idx for idx, bus in enumerate(case.buses)}
    flows = tuple(
        _branch_flow_expressions(study, taps, idx, variables, positions)
        if branch.status > 0 else (0.0, 0.0, 0.0, 0.0)
        for idx, branch in enumerate(case.branches)
    )
    for bus_idx, bus in enumerate(case.buses):
        generators = tuple(
            idx for idx, generator in enumerate(case.generators)
            if generator.bus_id == bus.bus_id
        )
        outgoing = tuple(
            idx for idx, branch in enumerate(case.branches)
            if branch.status > 0 and branch.from_bus == bus.bus_id
        )
        incoming = tuple(
            idx for idx, branch in enumerate(case.branches)
            if branch.status > 0 and branch.to_bus == bus.bus_id
        )
        p_flow = sum(flows[idx][0] for idx in outgoing) + sum(flows[idx][2] for idx in incoming)
        q_flow = sum(flows[idx][1] for idx in outgoing) + sum(flows[idx][3] for idx in incoming)
        add(
            f"p_balance_{bus.bus_id}",
            "power_balance",
            (
                sum(variables.pg[idx] for idx in generators)
                - bus.pd_mw
                - p_flow
                - bus.gs_mw_at_1pu * variables.v_sq[bus_idx]
            ) / case.base_mva == 0.0,
        )
        add(
            f"q_balance_{bus.bus_id}",
            "power_balance",
            (
                sum(variables.qg[idx] for idx in generators)
                - bus.qd_mvar
                - q_flow
                + bus.bs_mvar_at_1pu * variables.v_sq[bus_idx]
            ) / case.base_mva == 0.0,
        )


def _build_result(
    study,
    taps,
    model: _NodeModel,
    solver_name: str,
    *,
    numerical_profile: str = "default",
    solver_attempt_count: int = 1,
) -> MatpowerKocukNodeResult:
    variables = model.variables
    values_available = all(
        variable.value is not None
        for variable in (variables.pg, variables.qg, variables.v_sq, variables.c_var, variables.s_var, variables.theta)
    )
    status = str(model.problem.status)
    primal_objective = (
        float(model.problem.value)
        if model.problem.value is not None
        else float("inf")
    )
    (
        native_lower_bound,
        native_bound_available,
        native_solver_status_code,
    ) = _native_solver_bound(
        model,
        solver_name,
    )
    inventory = _dual_inventory(model.specs)
    raw_audit = audit_problem_duals(list(model.constraints), primal_objective)
    dual_objective = raw_audit.dual_objective_value + model.objective_constant
    dual_gap = (
        abs(primal_objective - dual_objective)
        if isfinite(primal_objective)
        else float("inf")
    )
    dual_scale = max(1.0, abs(primal_objective), abs(dual_objective))
    missing_duals = sum(1 for row in inventory if row.dual_entry_count <= 0)
    maximum_violation = (
        _max_violation(model.constraints)
        if values_available else float("inf")
    )
    dual_available = (
        status in SOLVED_STATUSES
        and missing_duals == 0
        and maximum_violation <= KOCUK_MAXIMUM_CONSTRAINT_VIOLATION
        and (
            dual_gap <= KOCUK_DUAL_ABSOLUTE_GAP_TOLERANCE
            or dual_gap / dual_scale <= KOCUK_DUAL_RELATIVE_GAP_TOLERANCE
        )
    )
    lower_bound, lower_bound_source, lower_bound_safety_margin = (
        _certified_node_lower_bound(
            primal_objective=primal_objective,
            dual_objective=dual_objective,
            dual_gap=dual_gap,
            dual_available=dual_available,
            solver_status=status,
            native_lower_bound=native_lower_bound,
            native_bound_available=native_bound_available,
        )
    )
    if not values_available:
        return _empty_result(
            taps, solver_name, status, lower_bound, model, inventory,
            dual_objective, dual_gap, missing_duals, primal_objective,
            native_lower_bound, native_bound_available,
            native_solver_status_code, lower_bound_source,
            lower_bound_safety_margin, numerical_profile,
            solver_attempt_count,
        )
    pg = _values(variables.pg)
    qg = _values(variables.qg)
    v_sq = _values(variables.v_sq)
    c_values = _values(variables.c_var)
    s_values = _values(variables.s_var)
    theta = _values(variables.theta)
    angle_residuals, rank_residuals = _residuals(study, v_sq, c_values, s_values, theta)
    return MatpowerKocukNodeResult(
        tap_vector=taps,
        solver_name=solver_name,
        solver_status=status,
        lower_bound=lower_bound,
        objective_mode=model.objective_mode,
        pg_mw=pg,
        qg_mvar=qg,
        v_sq=v_sq,
        c_values=c_values,
        s_values=s_values,
        theta_values=theta,
        angle_residuals=angle_residuals,
        rank_residuals=rank_residuals,
        max_angle_residual=max(angle_residuals, default=0.0),
        max_rank_residual=max(rank_residuals, default=0.0),
        max_constraint_violation=maximum_violation,
        edge_minor_cut_count=model.edge_minor_cut_count,
        angle_envelope_count=model.angle_envelope_count,
        parametric_obbt_cut_count=model.parametric_obbt_cut_count,
        dual_available=dual_available,
        dual_constraint_count=raw_audit.dual_constraint_count,
        dual_soc_constraint_count=raw_audit.dual_soc_constraint_count,
        dual_objective_value=dual_objective,
        dual_objective_gap=dual_gap,
        constraint_inventory=inventory,
        constraint_inventory_count=len(inventory),
        missing_dual_constraint_count=missing_duals,
        primal_objective_value=primal_objective,
        native_lower_bound=native_lower_bound,
        native_bound_available=native_bound_available,
        native_solver_status_code=native_solver_status_code,
        lower_bound_source=lower_bound_source,
        lower_bound_safety_margin=lower_bound_safety_margin,
        thermal_limit_model=model.thermal_limit_model,
        numerical_profile=numerical_profile,
        solver_attempt_count=solver_attempt_count,
        solver_recovered=solver_attempt_count > 1,
    )


def _native_solver_bound(
    model: _NodeModel,
    solver_name: str,
) -> tuple[float, bool, int]:
    if solver_name != "GUROBI":
        return float("-inf"), False, -1
    native_model = getattr(model.problem.solver_stats, "extra_stats", None)
    status_code = int(getattr(native_model, "Status", -1))
    raw_bound = getattr(native_model, "ObjBound", None)
    if raw_bound is None or not isfinite(float(raw_bound)):
        return float("-inf"), False, status_code
    return float(raw_bound), True, status_code


def _certified_node_lower_bound(
    *,
    primal_objective: float,
    dual_objective: float,
    dual_gap: float,
    dual_available: bool,
    solver_status: str,
    native_lower_bound: float,
    native_bound_available: bool,
) -> tuple[float, str, float]:
    if solver_status in CERTIFIED_INFEASIBLE_STATUSES:
        return float("inf"), "certified_infeasible", 0.0
    if native_bound_available:
        return native_lower_bound, "native_solver_bound", 0.0
    if not (
        dual_available
        and isfinite(primal_objective)
        and isfinite(dual_objective)
        and isfinite(dual_gap)
    ):
        return float("-inf"), "unavailable", float("inf")
    scale = max(1.0, abs(primal_objective), abs(dual_objective))
    safety_margin = (
        dual_gap
        + KOCUK_DUAL_RELATIVE_SAFETY * scale
        + KOCUK_DUAL_ABSOLUTE_SAFETY
    )
    return (
        dual_objective - safety_margin,
        "audited_conic_dual",
        safety_margin,
    )


def _dual_inventory(specs) -> tuple[MatpowerDualInventoryRow, ...]:
    return tuple(
        MatpowerDualInventoryRow(
            row_id=row_id,
            category=category,
            cone_type=constraint.__class__.__name__,
            dual_entry_count=len(_flatten(getattr(constraint, "dual_value", None))),
            max_dual_abs=max((abs(value) for value in _flatten(getattr(constraint, "dual_value", None))), default=0.0),
            dual_objective_contribution=dual_constant_contribution(constraint),
        )
        for row_id, category, constraint in specs
    )


def _flatten(value: Any) -> tuple[float, ...]:
    if value is None:
        return ()
    if isinstance(value, (list, tuple)):
        return tuple(item for part in value for item in _flatten(part))
    if hasattr(value, "tolist"):
        return _flatten(value.tolist())
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return ()
    return (numeric,) if isfinite(numeric) else ()


def _values(variable) -> tuple[float, ...]:
    return tuple(float(value) for value in np.asarray(variable.value).ravel())


def _residuals(study, v_sq, c_values, s_values, theta_values):
    case = study.network
    positions = {bus.bus_id: idx for idx, bus in enumerate(case.buses)}
    angles: tuple[float, ...] = ()
    ranks: tuple[float, ...] = ()
    for idx, branch in enumerate(case.branches):
        if branch.status <= 0:
            angles += (0.0,)
            ranks += (0.0,)
            continue
        from_idx, to_idx = positions[branch.from_bus], positions[branch.to_bus]
        raw = theta_values[from_idx] - theta_values[to_idx] - math.atan2(s_values[idx], c_values[idx])
        angles += (abs(math.atan2(math.sin(raw), math.cos(raw))),)
        ranks += (abs(v_sq[from_idx] * v_sq[to_idx] - c_values[idx]**2 - s_values[idx]**2),)
    return angles, ranks


def _max_violation(constraints) -> float:
    return max(
        (
            float(np.max(np.asarray(constraint.violation(), dtype=float)))
            for constraint in constraints
        ),
        default=0.0,
    )


def _empty_result(
    taps, solver_name, status, lower_bound, model, inventory,
    dual_objective, dual_gap, missing_duals, primal_objective,
    native_lower_bound, native_bound_available, native_solver_status_code,
    lower_bound_source, lower_bound_safety_margin, numerical_profile,
    solver_attempt_count,
) -> MatpowerKocukNodeResult:
    return MatpowerKocukNodeResult(
        tap_vector=taps,
        solver_name=solver_name,
        solver_status=status,
        lower_bound=lower_bound,
        objective_mode=model.objective_mode,
        pg_mw=(),
        qg_mvar=(),
        v_sq=(),
        c_values=(),
        s_values=(),
        theta_values=(),
        angle_residuals=(),
        rank_residuals=(),
        max_angle_residual=float("inf"),
        max_rank_residual=float("inf"),
        max_constraint_violation=float("inf"),
        edge_minor_cut_count=model.edge_minor_cut_count,
        angle_envelope_count=model.angle_envelope_count,
        parametric_obbt_cut_count=model.parametric_obbt_cut_count,
        dual_available=False,
        dual_constraint_count=sum(row.dual_entry_count > 0 for row in inventory),
        dual_soc_constraint_count=sum(row.dual_entry_count > 0 and row.cone_type == "SOC" for row in inventory),
        dual_objective_value=dual_objective,
        dual_objective_gap=dual_gap,
        constraint_inventory=inventory,
        constraint_inventory_count=len(inventory),
        missing_dual_constraint_count=missing_duals,
        primal_objective_value=primal_objective,
        native_lower_bound=native_lower_bound,
        native_bound_available=native_bound_available,
        native_solver_status_code=native_solver_status_code,
        lower_bound_source=lower_bound_source,
        lower_bound_safety_margin=lower_bound_safety_margin,
        thermal_limit_model=model.thermal_limit_model,
        numerical_profile=numerical_profile,
        solver_attempt_count=solver_attempt_count,
        solver_recovered=solver_attempt_count > 1,
    )
