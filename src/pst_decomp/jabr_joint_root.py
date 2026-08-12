"""Joint continuous Kocuk-SOCP relaxation for Jabr generator/shunt controls."""

from __future__ import annotations

import math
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
from .ring_socp_duals import audit_problem_duals


JOINT_DUAL_ABSOLUTE_SAFETY = 1e-8
JOINT_DUAL_RELATIVE_SAFETY = 1e-8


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


@dataclass(frozen=True)
class JabrJointPurePointValidation:
    selector_tap: tuple[int, ...]
    joint_objective: float
    fixed_kocuk_lower_bound: float
    fixed_kocuk_primal_objective: float
    objective_difference: float
    status: str


@dataclass(frozen=True)
class _JointModel:
    problem: cp.Problem
    selector: cp.Variable
    constraints: tuple
    objective_constant: float
    edge_minor_cut_count: int
    angle_envelope_count: int


def solve_jabr_joint_root(
    network: MatpowerCase,
    controls: JabrControlData,
    *,
    time_limit_seconds: float = 15.0,
    fixed_selector_tap: Sequence[int] | None = None,
) -> JabrJointRootResult:
    if not math.isfinite(time_limit_seconds) or time_limit_seconds <= 0.0:
        raise ValueError("joint-root time limit must be finite and positive")
    selector_study = build_jabr_selector_study(network, controls)
    fixed_tap = (
        None
        if fixed_selector_tap is None
        else selector_study.validate_tap_vector(fixed_selector_tap)
    )
    model = _build_joint_model(network, controls, selector_study, fixed_tap)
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
    dual_valid = (
        solver_status in {"optimal", "optimal_inaccurate"}
        and missing_duals == 0
        and math.isfinite(primal)
        and math.isfinite(dual)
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
    maximum_violation = max(
        (
            float(np.max(np.asarray(constraint.violation(), dtype=float)))
            for constraint in model.constraints
        ),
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
    )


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
) -> _JointModel:
    layout = selector_study.selector_layout
    bus_count = len(network.buses)
    branch_count = len(network.branches)
    generator_count = len(network.generators)
    selector = cp.Variable(layout.width, name="jabr_joint_selector")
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
        constraints.extend((
            pg[index] >= 0.2 * generator.pmax_mw * alpha,
            pg[index] <= generator.pmax_mw * alpha,
            qg[index] >= generator.qmin_mvar * alpha,
            qg[index] <= generator.qmax_mvar * alpha,
        ))
        quadratic, linear, constant = (
            (0.0,) * (3 - len(cost.coefficients)) + cost.coefficients
        )
        if quadratic > 1e-12:
            epigraph = cp.Variable(name=f"jabr_joint_cost_{index}")
            constraints.append(
                cp.SOC(
                    epigraph + alpha,
                    cp.hstack((
                        2.0 * math.sqrt(quadratic) * pg[index],
                        epigraph - alpha,
                    )),
                )
            )
            objective += epigraph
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
                pf >= -branch.rate_a_mva,
                pf <= branch.rate_a_mva,
                pt >= -branch.rate_a_mva,
                pt <= branch.rate_a_mva,
            ))
        flows.append((pf, qf, pt, qt))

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
            sum(pg[index] for index in generators) - bus.pd_mw
            == p_flow + bus.gs_mw_at_1pu * v_sq[bus_index]
        )
        constraints.append(
            sum(qg[index] for index in generators) + shunt_injections[bus_index] - bus.qd_mvar
            == q_flow - bus.bs_mvar_at_1pu * v_sq[bus_index]
        )
    # The unrestricted economic-dispatch floor is a redundant exact lower row
    # that improves numerical dual reconstruction without changing feasibility.
    floor = dispatch_cost_floor(network)
    constraints.append(objective >= floor)
    return _JointModel(
        problem=cp.Problem(cp.Minimize(objective), constraints),
        selector=selector,
        constraints=tuple(constraints),
        objective_constant=objective_constant,
        edge_minor_cut_count=edge_count,
        angle_envelope_count=angle_count,
    )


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
