from __future__ import annotations

import math
import time
from dataclasses import asdict
from typing import Sequence

import cvxpy as cp
import numpy as np

from .literature_comparison import (
    cycle_metrics,
    independent_ac_comparison,
    lifted_branch_flows,
)
from .matpower_acopf import MatpowerACOPFResult, MatpowerACOPFSolveOptions, solve_fixed_tap_acopf
from .matpower_network import MatpowerPSTCase
from .matpower_perspective import build_matpower_direct_disjunction_model


def solve_jabr_pst_oa(
    study: MatpowerPSTCase,
    *,
    total_wall_seconds: float,
    per_master_wall_seconds: float,
    per_ac_wall_seconds: float,
    independent_ac_wall_seconds: float,
    maximum_iterations: int,
    master_relative_gap_tolerance: float,
    penalty_weight: float,
    threads: int,
) -> dict:
    """Run the preregistered PST adaptation of Jabr's MISOCP-NLP OA loop.

    The adaptation preserves the paper's master/subproblem/no-good/stopping
    structure.  Gurobi does not expose multipliers for the nonconvex fixed-tap
    QCP, so the preregistered fixed penalty replaces the paper's multiplier-
    scaled weights.  No mathematical exactness is claimed for that fixed
    penalty, and the returned status never asserts global optimality.
    """
    _validate_options(
        total_wall_seconds,
        per_master_wall_seconds,
        per_ac_wall_seconds,
        independent_ac_wall_seconds,
        maximum_iterations,
        master_relative_gap_tolerance,
        penalty_weight,
        threads,
    )
    if "GUROBI" not in cp.installed_solvers():
        raise ValueError("GUROBI is required for the Jabr PST OA master")

    started = time.perf_counter()
    excluded: list[tuple[int, ...]] = []
    oa_anchors: list[dict] = []
    trace: list[dict] = []
    best: dict | None = None
    termination_reason = "maximum_iterations"

    for iteration in range(1, maximum_iterations + 1):
        remaining = total_wall_seconds - (time.perf_counter() - started)
        if remaining <= 1e-6:
            termination_reason = "total_wall_limit"
            break
        master = _solve_master(
            study,
            excluded,
            oa_anchors,
            time_limit_seconds=min(per_master_wall_seconds, remaining),
            relative_gap_tolerance=master_relative_gap_tolerance,
            penalty_weight=penalty_weight,
            threads=threads,
        )
        row = {
            "iteration": iteration,
            "master": master,
            "ac_subproblem": None,
            "oag_percent": None,
            "improves_incumbent": None,
        }
        if not master["tap_vector"]:
            trace.append(row)
            termination_reason = (
                "master_no_incumbent"
                if master["solver_status"] not in {"infeasible", "infeasible_inaccurate"}
                else "master_infeasible"
            )
            break

        tap = tuple(master["tap_vector"])
        if tap in excluded:
            raise RuntimeError("Jabr OA master repeated an excluded tap vector")
        excluded.append(tap)
        remaining = total_wall_seconds - (time.perf_counter() - started)
        if remaining <= 1e-6:
            trace.append(row)
            termination_reason = "total_wall_limit_before_ac_subproblem"
            break
        ac = solve_fixed_tap_acopf(
            study,
            tap,
            time_limit_seconds=min(per_ac_wall_seconds, remaining),
            relative_gap_tolerance=master_relative_gap_tolerance,
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=threads,
            ),
        )
        row["ac_subproblem"] = asdict(ac)
        if _is_physical_ac(ac):
            oag = 100.0 * abs(ac.objective - master["base_objective"]) / max(
                abs(ac.objective), 1.0
            )
            improves = best is None or ac.objective < best["ac"].objective - 1e-7
            row["oag_percent"] = oag
            row["improves_incumbent"] = improves
            if not improves:
                trace.append(row)
                termination_reason = "first_nonimproving_feasible_ac_subproblem"
                break
            anchor = _ac_anchor(study, ac)
            oa_anchors.append(anchor)
            best = {
                "iteration": iteration,
                "tap": tap,
                "ac": ac,
                "master": master,
                "anchor": anchor,
                "oag_percent": oag,
            }
        else:
            row["improves_incumbent"] = False
        trace.append(row)

    fresh = None
    comparison = None
    if best is not None:
        fresh = solve_fixed_tap_acopf(
            study,
            best["tap"],
            time_limit_seconds=independent_ac_wall_seconds,
            relative_gap_tolerance=master_relative_gap_tolerance,
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=threads,
            ),
        )
        if _is_physical_ac(fresh):
            predicted_flows = tuple(
                (
                    complex(row["from_p_mw"], row["from_q_mvar"]),
                    complex(row["to_p_mw"], row["to_q_mvar"]),
                )
                for row in best["master"]["branch_flows"]
            )
            comparison = independent_ac_comparison(
                study,
                tuple(math.sqrt(max(value, 0.0)) for value in best["master"]["v_sq"]),
                predicted_flows,
                fresh,
            )

    return {
        "method": "JABR_2025_MISOCP_NLP_OA_PST_ADAPTATION",
        "adaptation_status": "STRUCTURAL_ADAPTATION_NOT_VERBATIM_REPRODUCTION",
        "global_optimality_status": "PARTIAL_HEURISTIC_OA_NO_GLOBAL_GUARANTEE",
        "status": "PASS_OA_INCUMBENT" if best is not None else "PARTIAL_NO_OA_INCUMBENT",
        "termination_reason": termination_reason,
        "tap_vector": [] if best is None else list(best["tap"]),
        "objective": None if best is None else best["ac"].objective,
        # A bound on the penalized OA master is not generally a valid lower
        # bound on the original nonconvex discrete AC problem: a feasible AC
        # point away from an OA anchor can require positive linearization
        # slacks and therefore pay an artificial penalty.  Preserve the raw
        # solver quantity under an unambiguous name and never promote it to a
        # global certificate.
        "lower_bound": None,
        "lower_bound_status": "PARTIAL_NO_VALID_GLOBAL_BOUND_FROM_HEURISTIC_OA",
        "penalized_master_solver_bound": (
            None if best is None else best["master"]["solver_bound"]
        ),
        "master_base_objective": None if best is None else best["master"]["base_objective"],
        "oag_percent": None if best is None else best["oag_percent"],
        "best_iteration": None if best is None else best["iteration"],
        "outer_iterations": len(trace),
        "distinct_complete_tap_vectors_visited": len(excluded),
        "tap_visit_metric_status": "MEASURED_BY_OUTER_LOOP",
        "feasible_ac_subproblem_count": sum(
            _trace_ac_status(row) in {
                "OPTIMAL", "TIME_LIMIT_WITH_SOLUTION", "SUBOPTIMAL_WITH_SOLUTION"
            }
            and (row["ac_subproblem"] or {}).get("max_power_balance_residual_mva", math.inf)
            <= 1e-6
            and (row["ac_subproblem"] or {}).get("max_limit_violation", math.inf) <= 1e-6
            for row in trace
        ),
        "infeasible_ac_subproblem_count": sum(
            _trace_ac_status(row) == "INFEASIBLE" for row in trace
        ),
        "oa_anchor_count": len(oa_anchors),
        "fixed_penalty_weight": penalty_weight,
        "dual_multiplier_weighting": "PARTIAL_UNAVAILABLE_FOR_NONCONVEX_GUROBI_QCP",
        "cartesian_tap_count_metadata": study.tap_vector_count,
        "cartesian_taps_materialized": False,
        "binary_selector_count": study.selector_layout.width,
        "wall_seconds": time.perf_counter() - started,
        "trace": trace,
        "fresh_independent_ac": None if fresh is None else asdict(fresh),
        "independent_ac_comparison": comparison,
        "cycle_metrics": None if best is None else best["master"]["cycle_metrics"],
        "soc_metrics": None if best is None else best["master"]["soc_metrics"],
    }


def _solve_master(
    study: MatpowerPSTCase,
    excluded: Sequence[Sequence[int]],
    oa_anchors: Sequence[dict],
    *,
    time_limit_seconds: float,
    relative_gap_tolerance: float,
    penalty_weight: float,
    threads: int,
) -> dict:
    model = build_matpower_direct_disjunction_model(
        study,
        angle_envelope_method="kocuk_at",
    )
    constraints = list(model.constraints)
    for tap in excluded:
        constraints.append(integer_no_good_constraint(study, model.selector, tap))
    rank_slacks = []
    angle_slacks = []
    for anchor_index, anchor in enumerate(oa_anchors):
        new_rank, new_angle = _add_penalized_oa_rows(
            study,
            model.variables,
            constraints,
            anchor,
            anchor_index,
        )
        rank_slacks.extend(new_rank)
        angle_slacks.extend(new_angle)
    penalty_expression = (
        penalty_weight * cp.sum(cp.hstack(rank_slacks + angle_slacks))
        if rank_slacks or angle_slacks
        else 0.0
    )
    base_expression = model.problem.objective.args[0]
    problem = cp.Problem(cp.Minimize(base_expression + penalty_expression), constraints)
    started = time.perf_counter()
    problem.solve(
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
    wall = time.perf_counter() - started
    selector = _finite_vector(model.selector.value)
    if selector is None or problem.value is None:
        return {
            "solver_status": str(problem.status),
            "tap_vector": [],
            "wall_seconds": wall,
            "base_objective": None,
            "penalized_objective": None,
            "solver_bound": _solver_bound(problem),
            "selector_integrality_residual": None,
            "rank_penalty_slack_sum": None,
            "angle_penalty_slack_sum": None,
        }
    tap = study.selector_layout.decode(selector, tolerance=1e-5)
    v_sq = _required_vector(model.variables.v_sq.value, "Jabr OA v_sq")
    c_values = _required_vector(model.variables.c_var.value, "Jabr OA c")
    s_values = _required_vector(model.variables.s_var.value, "Jabr OA s")
    theta = _required_vector(model.variables.theta.value, "Jabr OA theta")
    flows = lifted_branch_flows(study, tap, v_sq, c_values, s_values)
    return {
        "solver_status": str(problem.status),
        "tap_vector": list(tap),
        "wall_seconds": wall,
        "base_objective": float(base_expression.value),
        "penalized_objective": float(problem.value),
        "solver_bound": _solver_bound(problem),
        "selector_integrality_residual": max(
            abs(value - round(value)) for value in selector
        ),
        "rank_penalty_slack_sum": _slack_sum(rank_slacks),
        "angle_penalty_slack_sum": _slack_sum(angle_slacks),
        "v_sq": list(v_sq),
        "c_values": list(c_values),
        "s_values": list(s_values),
        "theta_rad": list(theta),
        "branch_flows": [
            {
                "from_p_mw": pair[0].real,
                "from_q_mvar": pair[0].imag,
                "to_p_mw": pair[1].real,
                "to_q_mvar": pair[1].imag,
            }
            for pair in flows
        ],
        "cycle_metrics": cycle_metrics(study, c_values, s_values, theta),
        "soc_metrics": _edge_soc_metrics(study, v_sq, c_values, s_values),
    }


def integer_no_good_constraint(study, selector, tap_vector):
    taps = study.validate_tap_vector(tap_vector)
    indices = study.selector_layout.selected_indices(taps)
    return cp.sum(selector[list(indices)]) <= len(indices) - 1


def rank_one_tangent_value(anchor, candidate) -> float:
    vi, vj, c_value, s_value = (float(value) for value in anchor)
    vi_new, vj_new, c_new, s_new = (float(value) for value in candidate)
    g_anchor = vi * vj - c_value * c_value - s_value * s_value
    return (
        g_anchor
        + vj * (vi_new - vi)
        + vi * (vj_new - vj)
        - 2.0 * c_value * (c_new - c_value)
        - 2.0 * s_value * (s_new - s_value)
    )


def angle_link_tangent_value(anchor, candidate) -> float:
    c_value, s_value, theta_value = (float(value) for value in anchor)
    c_new, s_new, theta_new = (float(value) for value in candidate)
    denominator = c_value * c_value + s_value * s_value
    if denominator <= 1e-12:
        raise ValueError("angle OA anchor has degenerate voltage product")
    h_anchor = theta_value - math.atan2(s_value, c_value)
    return (
        h_anchor
        + (s_value / denominator) * (c_new - c_value)
        - (c_value / denominator) * (s_new - s_value)
        + (theta_new - theta_value)
    )


def _add_penalized_oa_rows(study, variables, constraints, anchor, anchor_index):
    positions = {bus.bus_id: index for index, bus in enumerate(study.network.buses)}
    rank_slacks = []
    angle_slacks = []
    for branch_index, branch in enumerate(study.network.branches):
        if branch.status <= 0:
            continue
        left = positions[branch.from_bus]
        right = positions[branch.to_bus]
        vi = anchor["v_sq"][left]
        vj = anchor["v_sq"][right]
        c_value = anchor["c_values"][branch_index]
        s_value = anchor["s_values"][branch_index]
        rank_slack = cp.Variable(nonneg=True, name=f"jabr_rank_p_{anchor_index}_{branch_index}")
        rank_linearization = (
            (vi * vj - c_value * c_value - s_value * s_value)
            + vj * (variables.v_sq[left] - vi)
            + vi * (variables.v_sq[right] - vj)
            - 2.0 * c_value * (variables.c_var[branch_index] - c_value)
            - 2.0 * s_value * (variables.s_var[branch_index] - s_value)
        )
        constraints.append(rank_linearization <= rank_slack)
        rank_slacks.append(rank_slack)

        denominator = c_value * c_value + s_value * s_value
        if denominator <= 1e-12:
            continue
        theta_value = anchor["theta_rad"][left] - anchor["theta_rad"][right]
        h_anchor = theta_value - math.atan2(s_value, c_value)
        angle_linearization = (
            h_anchor
            + (s_value / denominator) * (variables.c_var[branch_index] - c_value)
            - (c_value / denominator) * (variables.s_var[branch_index] - s_value)
            + variables.theta[left]
            - variables.theta[right]
            - theta_value
        )
        angle_slack = cp.Variable(nonneg=True, name=f"jabr_angle_q_{anchor_index}_{branch_index}")
        constraints.extend((
            angle_linearization <= angle_slack,
            angle_linearization >= -angle_slack,
        ))
        angle_slacks.append(angle_slack)
    return rank_slacks, angle_slacks


def _ac_anchor(study, ac):
    positions = {bus.bus_id: index for index, bus in enumerate(study.network.buses)}
    theta = tuple(math.radians(value) for value in ac.va_deg)
    v_sq = tuple(value * value for value in ac.vm)
    c_values = []
    s_values = []
    for branch in study.network.branches:
        left = positions[branch.from_bus]
        right = positions[branch.to_bus]
        product = ac.vm[left] * ac.vm[right]
        delta = theta[left] - theta[right]
        c_values.append(product * math.cos(delta))
        s_values.append(product * math.sin(delta))
    return {
        "v_sq": tuple(v_sq),
        "c_values": tuple(c_values),
        "s_values": tuple(s_values),
        "theta_rad": tuple(theta),
    }


def _edge_soc_metrics(study, v_sq, c_values, s_values):
    positions = {bus.bus_id: index for index, bus in enumerate(study.network.buses)}
    slacks = []
    for branch_index, branch in enumerate(study.network.branches):
        if branch.status <= 0:
            continue
        left = positions[branch.from_bus]
        right = positions[branch.to_bus]
        slacks.append(
            v_sq[left] * v_sq[right]
            - c_values[branch_index] ** 2
            - s_values[branch_index] ** 2
        )
    return {
        "definition": "v_i_squared*v_j_squared-c_ij_squared-s_ij_squared",
        "maximum_slack": max(slacks),
        "mean_slack": sum(slacks) / len(slacks),
    }


def _is_physical_ac(result: MatpowerACOPFResult) -> bool:
    return (
        result.status in {"OPTIMAL", "TIME_LIMIT_WITH_SOLUTION", "SUBOPTIMAL_WITH_SOLUTION"}
        and bool(result.vm)
        and math.isfinite(result.objective)
        and result.max_power_balance_residual_mva <= 1e-6
        and result.max_limit_violation <= 1e-6
    )


def _trace_ac_status(row):
    return (row.get("ac_subproblem") or {}).get("status")


def _solver_bound(problem):
    extra = getattr(problem.solver_stats, "extra_stats", None)
    candidate = getattr(extra, "ObjBound", None)
    if candidate is None:
        return None if problem.value is None else float(problem.value)
    value = float(candidate)
    return value if math.isfinite(value) else None


def _finite_vector(value):
    if value is None:
        return None
    values = tuple(float(item) for item in np.asarray(value).ravel())
    return values if values and all(math.isfinite(item) for item in values) else None


def _required_vector(value, label):
    vector = _finite_vector(value)
    if vector is None:
        raise ValueError(f"{label} is unavailable")
    return vector


def _slack_sum(slacks):
    values = [float(variable.value) for variable in slacks if variable.value is not None]
    return sum(values) if len(values) == len(slacks) else None


def _validate_options(*values):
    (
        total_wall,
        master_wall,
        ac_wall,
        independent_wall,
        iterations,
        gap,
        penalty,
        threads,
    ) = values
    if any(
        not math.isfinite(float(value)) or float(value) <= 0.0
        for value in (total_wall, master_wall, ac_wall, independent_wall, penalty)
    ):
        raise ValueError("Jabr OA time and penalty settings must be finite and positive")
    if not isinstance(iterations, int) or isinstance(iterations, bool) or iterations <= 0:
        raise ValueError("Jabr OA maximum iterations must be a positive integer")
    if not math.isfinite(float(gap)) or not 0.0 <= float(gap) < 1.0:
        raise ValueError("Jabr OA master gap must be finite and in [0,1)")
    if not isinstance(threads, int) or isinstance(threads, bool) or threads <= 0:
        raise ValueError("Jabr OA threads must be a positive integer")
