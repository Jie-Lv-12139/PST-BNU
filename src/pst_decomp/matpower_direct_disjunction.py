from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Sequence

import cvxpy as cp
import numpy as np

from .luo_mehrotra_decomposition import solve_worst_case_distribution
from .matpower_acopf import (
    MatpowerACOPFResult,
    build_unsolved_matpower_acopf_result,
    solve_fixed_tap_acopf,
)
from .matpower_bounds import build_matpower_root_bounds
from .matpower_luo_support import (
    ambiguity_support_indices,
    normalise_total_variation_radius,
)
from .matpower_network import MatpowerPSTCase
from .matpower_perspective import (
    build_matpower_direct_disjunction_model,
    build_matpower_multiscenario_direct_disjunction_model,
)
from .parametric_obbt import ParametricOBBTCut
from .matpower_uncertainty import (
    MatpowerLoadScenarioSet,
    resolve_matpower_load_scenarios,
)


_ADMISSIBLE_INCUMBENT_STATUSES = frozenset({
    "optimal",
    "optimal_inaccurate",
    "user_limit",
})


@dataclass(frozen=True)
class MatpowerDirectDisjunctionResult:
    status: str
    solver_name: str
    solver_status: str
    selected_tap_vector: tuple[int, ...]
    selector_values: tuple[float, ...]
    selector_integrality_residual: float
    selector_encoding: str
    selector_binary_count: int
    cartesian_tap_vector_count: int
    active_path_materialized_tap_vectors: bool
    lower_bound: float
    misocp_objective: float
    ac_upper_bound: float
    relative_gap: float
    model_solve_count: int
    ac_oracle_calls: int
    scenario_count: int
    scenario_names: tuple[str, ...]
    scenario_load_multipliers: tuple[float, ...]
    nominal_probabilities: tuple[float, ...]
    total_variation_radius: float
    scenario_misocp_objectives: tuple[float, ...]
    final_worst_case_probabilities: tuple[float, ...]
    parametric_obbt_cut_count: int
    active_path_uses_exhaustive_truth: bool
    misocp_runtime_seconds: float
    runtime_seconds: float
    ac_result: MatpowerACOPFResult
    ac_results: tuple[MatpowerACOPFResult, ...]
    scenario_definition_kind: str = "uniform_scalar"
    scenario_set_fingerprint: str | None = None


def solve_matpower_direct_disjunction(
    study: MatpowerPSTCase,
    *,
    ac_time_limit_seconds: float,
    time_limit_seconds: float = 300.0,
    relative_gap_tolerance: float = 1e-6,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    scenario_load_multipliers: Sequence[float] = (1.0,),
    nominal_probabilities: Sequence[float] | None = None,
    load_scenario_set: MatpowerLoadScenarioSet | None = None,
    total_variation_radius: float = 0.0,
    scenario_parametric_obbt_cuts: Sequence[
        Sequence[ParametricOBBTCut]
    ] | None = None,
) -> MatpowerDirectDisjunctionResult:
    misocp_time_limit = float(time_limit_seconds)
    if not math.isfinite(misocp_time_limit) or misocp_time_limit <= 0.0:
        raise ValueError("direct-disjunction time limit must be positive")
    effective_ac_time_limit = float(ac_time_limit_seconds)
    if (
        not math.isfinite(effective_ac_time_limit)
        or effective_ac_time_limit <= 0.0
    ):
        raise ValueError(
            "direct-disjunction AC recovery time limit must be positive"
        )
    if relative_gap_tolerance < 0.0:
        raise ValueError("direct-disjunction gap tolerance must be nonnegative")
    if "GUROBI" not in cp.installed_solvers():
        raise ValueError("GUROBI is required for the direct finite-disjunction MISOCP")
    resolved_scenarios = resolve_matpower_load_scenarios(
        study,
        scenario_load_multipliers=scenario_load_multipliers,
        nominal_probabilities=nominal_probabilities,
        load_scenario_set=load_scenario_set,
    )
    declared_multipliers = resolved_scenarios.aggregate_load_multipliers
    declared_nominal = resolved_scenarios.nominal_probabilities
    radius = normalise_total_variation_radius(total_variation_radius)
    scenario_indices = ambiguity_support_indices(declared_nominal, radius)
    active_multipliers = tuple(
        declared_multipliers[index] for index in scenario_indices
    )
    active_nominal_mass = sum(declared_nominal[index] for index in scenario_indices)
    active_nominal = tuple(
        declared_nominal[index] / active_nominal_mass
        for index in scenario_indices
    )
    scenario_studies = tuple(
        resolved_scenarios.studies[index] for index in scenario_indices
    )
    cut_groups = _normalise_scenario_cut_groups(
        declared_scenario_count=len(declared_multipliers),
        active_scenario_indices=scenario_indices,
        legacy_cuts=tuple(parametric_obbt_cuts),
        scenario_cuts=scenario_parametric_obbt_cuts,
    )
    scenario_names = tuple(
        resolved_scenarios.scenario_names[index]
        for index in scenario_indices
    )
    start = time.perf_counter()
    model = (
        build_matpower_direct_disjunction_model(
            scenario_studies[0],
            bounds=build_matpower_root_bounds(scenario_studies[0]),
            parametric_obbt_cuts=cut_groups[0],
        )
        if len(scenario_studies) == 1
        else build_matpower_multiscenario_direct_disjunction_model(
            scenario_studies,
            nominal_probabilities=active_nominal,
            total_variation_radius=radius,
            bounds_by_scenario=tuple(
                build_matpower_root_bounds(scenario_study)
                for scenario_study in scenario_studies
            ),
            parametric_obbt_cuts_by_scenario=cut_groups,
        )
    )
    solve_start = time.perf_counter()
    model.problem.solve(
        solver="GUROBI",
        verbose=False,
        TimeLimit=misocp_time_limit,
        MIPGap=min(float(relative_gap_tolerance), 1e-9),
        FeasibilityTol=1e-9,
        IntFeasTol=1e-9,
        OptimalityTol=1e-9,
        Presolve=2,
        OutputFlag=0,
    )
    solve_wall = time.perf_counter() - solve_start
    layout = study.selector_layout
    raw_selector = _incumbent_selector_value(model.problem, model.selector)
    selector = _selector_values(raw_selector, layout.width)
    selected_tap = layout.decode(selector)
    ac_results, ac_oracle_calls = _recover_scenario_ac_results(
        scenario_studies,
        selected_tap,
        total_time_limit_seconds=effective_ac_time_limit,
        relative_gap_tolerance=relative_gap_tolerance,
    )
    scenario_misocp_objectives = _scenario_objective_values(model)
    return _build_result(
        model,
        layout,
        selector,
        selected_tap,
        ac_results,
        ac_oracle_calls,
        scenario_names,
        active_multipliers,
        active_nominal,
        radius,
        scenario_misocp_objectives,
        resolved_scenarios.definition_kind,
        resolved_scenarios.scenario_set_fingerprint,
        solve_wall,
        time.perf_counter() - start,
    )


def _incumbent_selector_value(problem: cp.Problem, selector_variable):
    status = str(problem.status)
    if status not in _ADMISSIBLE_INCUMBENT_STATUSES:
        raise ValueError(
            "direct finite-disjunction MISOCP has no admissible incumbent; "
            f"solver status={status}"
        )
    try:
        objective = float(problem.value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "direct finite-disjunction MISOCP incumbent objective is invalid; "
            f"solver status={status}"
        ) from exc
    if not math.isfinite(objective):
        raise ValueError(
            "direct finite-disjunction MISOCP incumbent objective is nonfinite; "
            f"solver status={status}"
        )
    raw_selector = selector_variable.value
    if raw_selector is None:
        raise ValueError(
            "direct finite-disjunction MISOCP returned no incumbent selector; "
            f"solver status={status}"
        )
    return raw_selector


def _selector_values(raw_values, expected_width: int) -> tuple[float, ...]:
    if raw_values is None:
        raise ValueError("direct finite-disjunction MISOCP returned no selector")
    values = tuple(float(value) for value in np.asarray(raw_values).ravel())
    if len(values) != expected_width or any(not math.isfinite(value) for value in values):
        raise ValueError("direct finite-disjunction selector is invalid")
    return values


def _solver_lower_bound(problem: cp.Problem) -> float:
    if problem.value is None or not math.isfinite(float(problem.value)):
        raise ValueError(f"direct finite-disjunction MISOCP failed: {problem.status}")
    extra = problem.solver_stats.extra_stats
    candidate = getattr(extra, "ObjBound", problem.value)
    return float(min(float(candidate), float(problem.value)))


def _normalise_scenario_cut_groups(
    *,
    declared_scenario_count: int,
    active_scenario_indices: tuple[int, ...],
    legacy_cuts: tuple[ParametricOBBTCut, ...],
    scenario_cuts: Sequence[Sequence[ParametricOBBTCut]] | None,
) -> tuple[tuple[ParametricOBBTCut, ...], ...]:
    if scenario_cuts is not None and legacy_cuts:
        raise ValueError(
            "legacy and scenario-specific pOBBT cuts cannot be combined"
        )
    if scenario_cuts is None:
        if declared_scenario_count != 1 and legacy_cuts:
            raise ValueError(
                "multi-scenario direct pOBBT cuts must be scenario specific"
            )
        declared_groups = (
            (legacy_cuts,)
            if declared_scenario_count == 1
            else tuple(() for _ in range(declared_scenario_count))
        )
    else:
        declared_groups = tuple(tuple(group) for group in scenario_cuts)
        if len(declared_groups) != declared_scenario_count:
            raise ValueError(
                "scenario-specific pOBBT cuts must match the declared scenarios"
            )
    return tuple(declared_groups[index] for index in active_scenario_indices)


def _scenario_objective_values(model) -> tuple[float, ...]:
    expressions = getattr(model, "scenario_objectives", None)
    if expressions is None:
        return (float(model.problem.value),)
    try:
        values = tuple(float(expression.value) for expression in expressions)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "direct finite-disjunction scenario objectives are invalid"
        ) from exc
    if any(not math.isfinite(value) for value in values):
        raise ValueError(
            "direct finite-disjunction scenario objectives are nonfinite"
        )
    return values


def _recover_scenario_ac_results(
    scenario_studies: tuple[MatpowerPSTCase, ...],
    selected_tap: tuple[int, ...],
    *,
    total_time_limit_seconds: float,
    relative_gap_tolerance: float,
) -> tuple[tuple[MatpowerACOPFResult, ...], int]:
    if len(scenario_studies) == 1:
        return (
            (
                solve_fixed_tap_acopf(
                    scenario_studies[0],
                    selected_tap,
                    time_limit_seconds=total_time_limit_seconds,
                    relative_gap_tolerance=relative_gap_tolerance,
                ),
            ),
            1,
        )

    deadline = time.perf_counter() + total_time_limit_seconds
    results: tuple[MatpowerACOPFResult, ...] = ()
    calls = 0
    for position, scenario_study in enumerate(scenario_studies):
        remaining = deadline - time.perf_counter()
        if remaining <= 0.0:
            results += (
                build_unsolved_matpower_acopf_result(
                    scenario_study,
                    selected_tap,
                ),
            )
            continue
        scenario_budget = remaining / (len(scenario_studies) - position)
        results += (
            solve_fixed_tap_acopf(
                scenario_study,
                selected_tap,
                time_limit_seconds=scenario_budget,
                relative_gap_tolerance=relative_gap_tolerance,
            ),
        )
        calls += 1
    return results, calls


def _build_result(
    model,
    layout,
    selector,
    selected_tap,
    ac_results,
    ac_oracle_calls,
    scenario_names,
    scenario_load_multipliers,
    nominal_probabilities,
    total_variation_radius,
    scenario_misocp_objectives,
    scenario_definition_kind,
    scenario_set_fingerprint,
    solve_wall,
    total_wall,
):
    objective = float(model.problem.value)
    lower_bound = _solver_lower_bound(model.problem)
    integrality = max(abs(value - round(value)) for value in selector)
    finite_ac = all(math.isfinite(ac.objective) for ac in ac_results)
    final_probabilities = (
        solve_worst_case_distribution(
            tuple(ac.objective for ac in ac_results),
            nominal=nominal_probabilities,
            total_variation_radius=total_variation_radius,
        )
        if finite_ac else ()
    )
    ac_upper_bound = (
        sum(
            probability * ac.objective
            for probability, ac in zip(final_probabilities, ac_results)
        )
        if final_probabilities else float("inf")
    )
    relative_gap = (
        max(0.0, ac_upper_bound - lower_bound)
        / max(abs(ac_upper_bound), 1.0)
        if math.isfinite(ac_upper_bound) else float("inf")
    )
    successful = (
        model.problem.status in {"optimal", "optimal_inaccurate"}
        and integrality <= 1e-7
        and all(ac.status == "OPTIMAL" for ac in ac_results)
        and lower_bound <= ac_upper_bound + 1e-6
        and all(
            ac.max_power_balance_residual_mva <= 1e-6
            and ac.max_limit_violation <= 1e-6
            for ac in ac_results
        )
    )
    return MatpowerDirectDisjunctionResult(
        status="PASS" if successful else "PARTIAL",
        solver_name="GUROBI",
        solver_status=str(model.problem.status),
        selected_tap_vector=tuple(selected_tap),
        selector_values=selector,
        selector_integrality_residual=integrality,
        selector_encoding="factorized_per_pst_one_hot",
        selector_binary_count=layout.width,
        cartesian_tap_vector_count=layout.cartesian_point_count,
        active_path_materialized_tap_vectors=False,
        lower_bound=lower_bound,
        misocp_objective=objective,
        ac_upper_bound=ac_upper_bound,
        relative_gap=relative_gap,
        model_solve_count=1,
        ac_oracle_calls=ac_oracle_calls,
        scenario_count=len(ac_results),
        scenario_names=tuple(scenario_names),
        scenario_load_multipliers=tuple(scenario_load_multipliers),
        nominal_probabilities=tuple(nominal_probabilities),
        total_variation_radius=total_variation_radius,
        scenario_misocp_objectives=tuple(scenario_misocp_objectives),
        final_worst_case_probabilities=final_probabilities,
        parametric_obbt_cut_count=model.parametric_obbt_cut_count,
        active_path_uses_exhaustive_truth=False,
        misocp_runtime_seconds=solve_wall,
        runtime_seconds=total_wall,
        ac_result=ac_results[0],
        ac_results=tuple(ac_results),
        scenario_definition_kind=scenario_definition_kind,
        scenario_set_fingerprint=scenario_set_fingerprint,
    )
