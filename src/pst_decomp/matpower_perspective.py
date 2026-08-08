from __future__ import annotations

import math
import multiprocessing
import operator
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from math import isfinite
from typing import Any, Literal, Sequence

import cvxpy as cp
import numpy as np
from scipy.optimize import linprog

from .at_envelopes import compute_at_planes
from .kocuk_edge import edge_minor_ec_planes
from .matpower_kocuk import (
    _add_cycle_mccormick_constraints,
    _add_cycle_sdp_constraints,
    _add_voltage_generator_constraints,
    build_matpower_root_bounds,
)
from .matpower_kocuk_cost import add_kocuk_quadratic_cost_constraints, build_kocuk_objective
from .matpower_network import MatpowerPSTCase, branch_admittance
from .matpower_perspective_anchors import (
    factorized_perspective_anchors as _factorized_anchors,
    normalise_perspective_anchor as _normalise_anchor,
)
from .matpower_perspective_solver import (
    PerspectiveSolverFailure,
    PerspectiveTimeLimit,
    PerspectiveUserLimit,
    normalise_perspective_time_limit,
    run_perspective_batch,
    solve_perspective_problem,
)
from .matpower_perspective_dual_selection import (
    ConicReferenceSelectionOrder,
    MatpowerConicReferenceSelection,
    select_conic_kkt_reference_cut,
)
from .matpower_semantics import supported_angle_interval
from .parametric_obbt import ParametricOBBTCut
from .spatial_branching import Bounds
from .total_variation import (
    TotalVariationWorstCaseEpigraph,
    build_total_variation_worst_case_epigraph,
)


SOLVED_STATUSES = {"optimal", "optimal_inaccurate"}
ANGLE_ENVELOPE_METHODS = ("kocuk_at", "chowdhury_cyclic")
AngleEnvelopeMethod = Literal["kocuk_at", "chowdhury_cyclic"]
RECOURSE_DUAL_ABSOLUTE_SAFETY = 1e-8
RECOURSE_DUAL_RELATIVE_SAFETY = 1e-8
PERSPECTIVE_SOLVER_RECOVERY_PROFILES = (
    "default",
    "balanced_equilibration",
    "wide_equilibration",
)


@dataclass(frozen=True)
class MatpowerPerspectiveRecourseCut:
    coefficients: tuple[float, ...]
    constant: float
    anchor: tuple[float, ...]
    primal_objective: float
    dual_objective: float
    dual_objective_gap: float
    solver_status: str
    artificial_slack: float = 0.0
    artificial_penalty: float = 0.0
    softened_constraint_count: int = 0
    numerical_profile: str = "default"
    selection_mode: str = "baseline"
    reference_id: str | None = None
    reference_improvement: float | None = None
    stationarity_residual: float | None = None
    cone_residual: float | None = None
    explicit_certification_margin: float | None = None

    @property
    def dual_scale(self) -> float:
        return max(
            1.0,
            abs(self.primal_objective),
            abs(self.dual_objective),
        )

    @property
    def dual_relative_gap(self) -> float:
        if (
            not math.isfinite(self.dual_objective_gap)
            or not math.isfinite(self.dual_scale)
        ):
            return float("inf")
        return self.dual_objective_gap / self.dual_scale

    @property
    def certification_margin(self) -> float:
        if self.explicit_certification_margin is not None:
            return self.explicit_certification_margin
        return (
            self.dual_objective_gap
            + RECOURSE_DUAL_RELATIVE_SAFETY * self.dual_scale
            + RECOURSE_DUAL_ABSOLUTE_SAFETY
        )

    def value(self, y: Sequence[int | float]) -> float:
        if len(y) != len(self.coefficients):
            raise ValueError("perspective cut y width mismatch")
        return float(
            self.constant
            + sum(coefficient * float(value) for coefficient, value in zip(self.coefficients, y))
        )


@dataclass(frozen=True)
class MatpowerPerspectiveReferenceCutBundle:
    baseline_cut: MatpowerPerspectiveRecourseCut
    selected_cut: MatpowerPerspectiveRecourseCut | None
    selection: MatpowerConicReferenceSelection

    @property
    def status(self) -> str:
        return self.selection.status

    @property
    def cuts(self) -> tuple[MatpowerPerspectiveRecourseCut, ...]:
        return (
            (self.baseline_cut,)
            if self.selected_cut is None
            else (self.baseline_cut, self.selected_cut)
        )


@dataclass(frozen=True)
class MatpowerPerspectiveFeasibilityCut:
    coefficients: tuple[float, ...]
    constant: float
    anchor: tuple[float, ...]
    primal_slack: float
    dual_objective: float
    dual_objective_gap: float
    solver_status: str
    softened_constraint_count: int
    numerical_profile: str = "default"

    @property
    def dual_scale(self) -> float:
        return max(1.0, abs(self.primal_slack), abs(self.dual_objective))

    @property
    def dual_relative_gap(self) -> float:
        if not math.isfinite(self.dual_objective_gap):
            return float("inf")
        return self.dual_objective_gap / self.dual_scale

    def value(self, y: Sequence[int | float]) -> float:
        if len(y) != len(self.coefficients):
            raise ValueError("perspective feasibility cut y width mismatch")
        return float(
            self.constant
            + sum(
                coefficient * float(value)
                for coefficient, value in zip(self.coefficients, y)
            )
        )


@dataclass(frozen=True)
class MatpowerPerspectiveRootFloor:
    status: str
    floor_value: float
    selector_block_sizes: tuple[int, ...]
    selector_width: int
    anchor_count: int
    local_copy_count: int
    cuts: tuple[MatpowerPerspectiveRecourseCut, ...]
    max_dual_objective_gap: float

    @property
    def cut_count(self) -> int:
        return len(self.cuts)


@dataclass(frozen=True)
class MatpowerPerspectiveOBBTPool:
    status: str
    variable_names: tuple[str, ...]
    cuts: tuple[ParametricOBBTCut, ...]
    anchor_count: int
    max_dual_objective_gap: float
    attempted_problem_count: int
    solver_failure_count: int
    time_limit_reached: bool
    wall_seconds: float
    model_build_count: int = 0
    reoptimization_count: int = 0
    solver_recovery_attempt_count: int = 0
    solver_recovered_cut_count: int = 0
    solver_recovery_failure_count: int = 0
    workers_requested: int = 1
    workers_effective: int = 1


@dataclass(frozen=True)
class _PerspectiveOBBTWorkerResult:
    indexed_solved: tuple[tuple[int, ParametricOBBTCut, float], ...]
    attempted_problem_count: int
    solver_failure_count: int
    time_limit_reached: bool
    model_build_count: int
    reoptimization_count: int
    solver_recovery_attempt_count: int
    solver_recovered_cut_count: int
    solver_recovery_failure_count: int


@dataclass(frozen=True)
class MatpowerDirectDisjunctionModel:
    problem: Any
    selector: Any
    variables: Any
    x_names: tuple[str, ...]
    constraints: tuple[Any, ...]
    parametric_obbt_cut_count: int
    objective_constant: float


@dataclass(frozen=True)
class _PerspectiveVariables:
    v_sq: Any
    c_var: Any
    s_var: Any
    theta: Any
    pg: Any
    qg: Any
    p_quadratic_cost: Any
    q_quadratic_cost: Any
    z: tuple[Any, ...]


@dataclass(frozen=True)
class MatpowerMultiScenarioDirectDisjunctionModel:
    problem: Any
    selector: Any
    selector_constraints: tuple[Any, ...]
    scenario_variables: tuple[_PerspectiveVariables, ...]
    scenario_objectives: tuple[Any, ...]
    scenario_constraints: tuple[tuple[Any, ...], ...]
    constraints: tuple[Any, ...]
    parametric_obbt_cut_count: int
    tv_epigraph: TotalVariationWorstCaseEpigraph
    objective_constant: float


@dataclass(frozen=True)
class MatpowerContinuousPerspectiveFloor:
    status: str
    floor_value: float
    primal_objective: float
    dual_objective: float
    dual_objective_gap: float
    selector_values: tuple[float, ...]
    fixed_selector_index: int | None
    scenario_count: int
    parametric_obbt_cut_count: int
    solver_status: str
    wall_seconds: float


@dataclass(frozen=True)
class _DirectScenarioBlock:
    variables: _PerspectiveVariables
    objective: Any
    x_names: tuple[str, ...]
    constraints: tuple[Any, ...]
    parametric_obbt_cut_count: int
    objective_constant: float


@dataclass(frozen=True)
class _PerspectiveLink:
    lower: Any
    upper: Any
    lower_bounds: tuple[float, ...]
    upper_bounds: tuple[float, ...]


@dataclass(frozen=True)
class _PerspectiveParametricLink:
    constraint: Any
    y_coefficients: tuple[float, ...]


def _make_direct_selector(layout, *, name, integrality):
    if integrality not in {"binary", "continuous"}:
        raise ValueError(
            "selector integrality must be binary or continuous"
        )
    selector = cp.Variable(
        layout.width,
        boolean=integrality == "binary",
        name=name,
    )
    block_rows = tuple(
        cp.sum(selector[layout.block_slice(device_index)]) == 1.0
        for device_index in range(len(layout.block_sizes))
    )
    bound_rows = (
        (selector >= 0.0, selector <= 1.0)
        if integrality == "continuous" else ()
    )
    return selector, block_rows + bound_rows


def build_matpower_direct_disjunction_model(
    study: MatpowerPSTCase,
    *,
    bounds: Bounds | None = None,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    selector_integrality: Literal["binary", "continuous"] = "binary",
    angle_envelope_method: AngleEnvelopeMethod = "kocuk_at",
) -> MatpowerDirectDisjunctionModel:
    spatial_bounds = bounds or build_matpower_root_bounds(study)
    layout = study.selector_layout
    selector, selector_constraints = _make_direct_selector(
        layout,
        name="matpower_direct_selector",
        integrality=selector_integrality,
    )
    block = _build_direct_scenario_block(
        study,
        spatial_bounds,
        selector,
        tuple(parametric_obbt_cuts),
        name_suffix="",
        angle_envelope_method=angle_envelope_method,
    )
    constraints = selector_constraints + block.constraints
    return MatpowerDirectDisjunctionModel(
        problem=cp.Problem(cp.Minimize(block.objective), constraints),
        selector=selector,
        variables=block.variables,
        x_names=block.x_names,
        constraints=constraints,
        parametric_obbt_cut_count=block.parametric_obbt_cut_count,
        objective_constant=block.objective_constant,
    )


def build_matpower_multiscenario_direct_disjunction_model(
    scenario_studies: Sequence[MatpowerPSTCase],
    *,
    nominal_probabilities: Sequence[float] | None,
    total_variation_radius: float,
    bounds_by_scenario: Sequence[Bounds] | None = None,
    parametric_obbt_cuts_by_scenario: Sequence[
        Sequence[ParametricOBBTCut]
    ] | None = None,
    selector_integrality: Literal["binary", "continuous"] = "binary",
) -> MatpowerMultiScenarioDirectDisjunctionModel:
    studies = tuple(scenario_studies)
    if not studies:
        raise ValueError("multi-scenario direct model requires at least one scenario")
    layout = studies[0].selector_layout
    if any(study.selector_layout != layout for study in studies[1:]):
        raise ValueError("all scenarios must share the same PST selector layout")
    if any(
        study.pst_devices != studies[0].pst_devices
        for study in studies[1:]
    ):
        raise ValueError("all scenarios must share the same PST devices")
    bounds = (
        tuple(build_matpower_root_bounds(study) for study in studies)
        if bounds_by_scenario is None
        else tuple(bounds_by_scenario)
    )
    if len(bounds) != len(studies):
        raise ValueError("scenario bounds must match the scenario count")
    cut_groups = (
        tuple(() for _ in studies)
        if parametric_obbt_cuts_by_scenario is None
        else tuple(tuple(group) for group in parametric_obbt_cuts_by_scenario)
    )
    if len(cut_groups) != len(studies):
        raise ValueError("scenario pOBBT cut groups must match the scenario count")

    selector, selector_constraints = _make_direct_selector(
        layout,
        name="matpower_multiscenario_direct_selector",
        integrality=selector_integrality,
    )
    blocks = tuple(
        _build_direct_scenario_block(
            study,
            scenario_bounds,
            selector,
            scenario_cuts,
            name_suffix=f"scenario_{scenario_index}",
        )
        for scenario_index, (study, scenario_bounds, scenario_cuts) in enumerate(
            zip(studies, bounds, cut_groups)
        )
    )
    objectives = tuple(block.objective for block in blocks)
    objective_constants = {block.objective_constant for block in blocks}
    if len(objective_constants) != 1:
        raise ValueError("scenario objective constants must match")
    objective_constant = next(iter(objective_constants))
    tv_epigraph = build_total_variation_worst_case_epigraph(
        objectives,
        nominal_probabilities=nominal_probabilities,
        total_variation_radius=total_variation_radius,
        name_prefix="matpower_direct_tv",
    )
    scenario_constraints = tuple(block.constraints for block in blocks)
    constraints = (
        selector_constraints
        + tuple(row for group in scenario_constraints for row in group)
        + tv_epigraph.constraints
    )
    return MatpowerMultiScenarioDirectDisjunctionModel(
        problem=cp.Problem(cp.Minimize(tv_epigraph.objective), constraints),
        selector=selector,
        selector_constraints=selector_constraints,
        scenario_variables=tuple(block.variables for block in blocks),
        scenario_objectives=objectives,
        scenario_constraints=scenario_constraints,
        constraints=constraints,
        parametric_obbt_cut_count=sum(
            block.parametric_obbt_cut_count for block in blocks
        ),
        tv_epigraph=tv_epigraph,
        objective_constant=objective_constant,
    )


def _build_direct_scenario_block(
    study: MatpowerPSTCase,
    bounds: Bounds,
    selector: Any,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut],
    *,
    name_suffix: str,
    angle_envelope_method: AngleEnvelopeMethod = "kocuk_at",
) -> _DirectScenarioBlock:
    if angle_envelope_method not in ANGLE_ENVELOPE_METHODS:
        raise ValueError(
            "angle envelope method must be kocuk_at or chowdhury_cyclic"
        )
    names = _x_names(study)
    variables = _make_variables(study, name_suffix=name_suffix)
    x = cp.hstack((variables.v_sq, variables.c_var, variables.s_var))
    links, aggregate_links = _local_copy_links(study, bounds, variables, selector)
    constraints: list[Any] = [
        *(link.lower for link in links),
        *(link.upper for link in links),
        *aggregate_links,
    ]
    _add_aggregate_constraints(
        study,
        bounds,
        variables,
        constraints,
        angle_envelope_method=angle_envelope_method,
    )
    _add_global_parametric_obbt_constraints(
        names,
        selector,
        x,
        tuple(parametric_obbt_cuts),
        constraints,
    )
    objective, objective_constant, _sign = _perspective_objective(
        study,
        variables,
        names,
        None,
        "lower",
    )
    return _DirectScenarioBlock(
        variables=variables,
        objective=objective,
        x_names=names,
        constraints=tuple(constraints),
        parametric_obbt_cut_count=len(parametric_obbt_cuts),
        objective_constant=objective_constant,
    )


def solve_matpower_continuous_perspective_floor(
    scenario_studies: Sequence[MatpowerPSTCase],
    *,
    nominal_probabilities: Sequence[float] | None,
    total_variation_radius: float,
    bounds_by_scenario: Sequence[Bounds] | None = None,
    parametric_obbt_cuts_by_scenario: Sequence[
        Sequence[ParametricOBBTCut]
    ] | None = None,
    fixed_selector_index: int | None = None,
    time_limit_seconds: float | None = None,
) -> MatpowerContinuousPerspectiveFloor:
    studies = tuple(scenario_studies)
    if not studies:
        raise ValueError("continuous perspective floor requires a scenario")
    start = time.perf_counter()
    model = build_matpower_multiscenario_direct_disjunction_model(
        studies,
        nominal_probabilities=nominal_probabilities,
        total_variation_radius=total_variation_radius,
        bounds_by_scenario=bounds_by_scenario,
        parametric_obbt_cuts_by_scenario=parametric_obbt_cuts_by_scenario,
        selector_integrality="continuous",
    )
    selector = model.selector
    constraints = tuple(model.constraints)
    if fixed_selector_index is not None:
        if (
            isinstance(fixed_selector_index, bool)
            or not isinstance(fixed_selector_index, int)
            or fixed_selector_index < 0
            or fixed_selector_index >= int(selector.shape[0])
        ):
            raise ValueError("fixed selector index is outside the layout")
        constraints += (selector[fixed_selector_index] == 1.0,)
    problem = cp.Problem(model.problem.objective, constraints)
    primal, dual, gap = solve_perspective_problem(
        problem,
        constraints,
        model.objective_constant,
        time_limit_seconds=time_limit_seconds,
    )
    raw_selector = selector.value
    if raw_selector is None:
        raise ValueError("continuous perspective floor returned no selector")
    selector_values = tuple(
        float(value) for value in np.asarray(raw_selector).ravel()
    )
    floor = float(dual - gap - 1e-8)
    return MatpowerContinuousPerspectiveFloor(
        status=(
            "PASS"
            if gap <= 1e-4 and math.isfinite(floor)
            else "SOLVER_WARNING"
        ),
        floor_value=floor,
        primal_objective=primal,
        dual_objective=dual,
        dual_objective_gap=gap,
        selector_values=selector_values,
        fixed_selector_index=fixed_selector_index,
        scenario_count=len(studies),
        parametric_obbt_cut_count=model.parametric_obbt_cut_count,
        solver_status=str(problem.status),
        wall_seconds=time.perf_counter() - start,
    )


@dataclass(frozen=True)
class _PerspectiveModel:
    problem: cp.Problem
    constraints: tuple[Any, ...]
    links: tuple[_PerspectiveLink, ...]
    parametric_links: tuple[_PerspectiveParametricLink, ...]
    variables: _PerspectiveVariables
    x_names: tuple[str, ...]
    y_anchor: tuple[float, ...]
    selector_parameter: cp.Parameter
    objective_constant: float
    objective_sign: float
    selector_block_sizes: tuple[int, ...]
    objective_parameter: cp.Parameter | None = None
    artificial_slack: Any | None = None
    artificial_penalty: float = 0.0
    softened_constraint_count: int = 0


@dataclass(frozen=True)
class _ReusablePerspectiveOBBTProblem:
    study: MatpowerPSTCase
    model: _PerspectiveModel
    objective_parameter: cp.Parameter


@dataclass(frozen=True)
class MatpowerPerspectiveCompleteRecourseWorkspace:
    study: MatpowerPSTCase
    model: _PerspectiveModel


def build_matpower_perspective_root_floor(
    study: MatpowerPSTCase,
    *,
    bounds: Bounds | None = None,
    core_weight: float = 0.9,
    anchor_interaction_order: int = 1,
) -> MatpowerPerspectiveRootFloor:
    spatial_bounds = bounds or build_matpower_root_bounds(study)
    layout = study.selector_layout
    anchors = _factorized_anchors(
        layout,
        core_weight,
        anchor_interaction_order,
    )
    cuts = tuple(
        solve_matpower_perspective_recourse_cut(
            study,
            anchor,
            bounds=spatial_bounds,
        )
        for anchor in anchors
    )
    floor_value = _solve_perspective_floor(layout, cuts)
    max_gap = max((cut.dual_objective_gap for cut in cuts), default=float("inf"))
    return MatpowerPerspectiveRootFloor(
        status=(
            "PASS"
            if cuts
            and all(cut.solver_status in SOLVED_STATUSES for cut in cuts)
            and max_gap <= 1e-4
            else "SOLVER_WARNING"
        ),
        floor_value=floor_value,
        selector_block_sizes=layout.block_sizes,
        selector_width=layout.width,
        anchor_count=len(anchors),
        local_copy_count=4 * layout.width,
        cuts=cuts,
        max_dual_objective_gap=max_gap,
    )


def build_matpower_perspective_obbt_pool(
    study: MatpowerPSTCase,
    *,
    bounds: Bounds | None = None,
    core_weight: float = 0.9,
    anchor_interaction_order: int = 1,
    variable_names: Sequence[str] | None = None,
    max_wall_seconds: float | None = None,
    parallel_workers: int = 1,
) -> MatpowerPerspectiveOBBTPool:
    try:
        wall_limit = normalise_perspective_time_limit(max_wall_seconds)
    except ValueError as exc:
        raise ValueError(
            "perspective OBBT wall budget must be finite and positive"
        ) from exc
    spatial_bounds = bounds or build_matpower_root_bounds(study)
    names = tuple(variable_names or _default_obbt_names(study))
    workers_requested = _normalise_perspective_obbt_workers(parallel_workers)
    anchors = _factorized_anchors(
        study.selector_layout,
        core_weight,
        anchor_interaction_order,
    )
    start = time.perf_counter()
    deadline = start + wall_limit if wall_limit is not None else None
    workers_effective = min(workers_requested, len(anchors))
    indexed_anchors = tuple(enumerate(anchors))
    groups = tuple(
        indexed_anchors[worker_index::workers_effective]
        for worker_index in range(workers_effective)
    )

    if workers_effective == 1:
        worker_results = (
            _run_perspective_obbt_worker(
                study,
                spatial_bounds,
                names,
                groups[0],
                deadline,
            ),
        )
    else:
        with ProcessPoolExecutor(
            max_workers=workers_effective,
            mp_context=multiprocessing.get_context("spawn"),
        ) as executor:
            futures = tuple(
                executor.submit(
                    _run_perspective_obbt_worker,
                    study,
                    spatial_bounds,
                    names,
                    group,
                    deadline,
                )
                for group in groups
            )
            worker_results = tuple(future.result() for future in futures)

    indexed_solved = [
        item
        for worker_result in worker_results
        for item in worker_result.indexed_solved
    ]
    indexed_solved.sort(key=lambda item: item[0])
    cuts = tuple(item[1] for item in indexed_solved)
    gaps = tuple(item[2] for item in indexed_solved)
    attempted_problem_count = sum(
        result.attempted_problem_count for result in worker_results
    )
    solver_failure_count = sum(
        result.solver_failure_count for result in worker_results
    )
    time_limit_reached = any(
        result.time_limit_reached for result in worker_results
    )
    max_gap = max(gaps, default=float("inf"))
    return MatpowerPerspectiveOBBTPool(
        status=(
            "TIME_LIMIT"
            if time_limit_reached
            else "PASS"
            if cuts and solver_failure_count == 0 and max_gap <= 1e-4
            else "SOLVER_WARNING"
        ),
        variable_names=names,
        cuts=cuts,
        anchor_count=len(anchors),
        max_dual_objective_gap=max_gap,
        attempted_problem_count=attempted_problem_count,
        solver_failure_count=solver_failure_count,
        time_limit_reached=time_limit_reached,
        wall_seconds=time.perf_counter() - start,
        model_build_count=sum(result.model_build_count for result in worker_results),
        reoptimization_count=sum(
            result.reoptimization_count for result in worker_results
        ),
        solver_recovery_attempt_count=sum(
            result.solver_recovery_attempt_count for result in worker_results
        ),
        solver_recovered_cut_count=sum(
            result.solver_recovered_cut_count for result in worker_results
        ),
        solver_recovery_failure_count=sum(
            result.solver_recovery_failure_count for result in worker_results
        ),
        workers_requested=workers_requested,
        workers_effective=workers_effective,
    )


def _normalise_perspective_obbt_workers(value) -> int:
    if isinstance(value, bool):
        raise ValueError("perspective OBBT workers must be a positive integer")
    try:
        workers = operator.index(value)
    except TypeError as exc:
        raise ValueError(
            "perspective OBBT workers must be a positive integer"
        ) from exc
    if workers <= 0:
        raise ValueError("perspective OBBT workers must be a positive integer")
    return workers


def _run_perspective_obbt_worker(
    study,
    spatial_bounds,
    names,
    indexed_anchors,
    deadline,
) -> _PerspectiveOBBTWorkerResult:
    workspace = _build_reusable_obbt_problem(
        study,
        indexed_anchors[0][1],
        spatial_bounds,
    )
    remaining = deadline - time.perf_counter() if deadline is not None else None
    if remaining is not None and remaining <= 0.0:
        return _PerspectiveOBBTWorkerResult(
            indexed_solved=(),
            attempted_problem_count=0,
            solver_failure_count=0,
            time_limit_reached=True,
            model_build_count=1,
            reoptimization_count=0,
            solver_recovery_attempt_count=0,
            solver_recovered_cut_count=0,
            solver_recovery_failure_count=0,
        )

    recovery_attempt_count = 0
    recovered_cut_count = 0
    recovery_failure_count = 0

    def solve_task(task, task_deadline):
        nonlocal recovery_attempt_count
        nonlocal recovered_cut_count
        nonlocal recovery_failure_count
        task_index, anchor, variable_name, sense = task
        try:
            cut, gap = _solve_reusable_obbt_cut_with_gap(
                workspace,
                anchor,
                variable_name=variable_name,
                sense=sense,
                deadline=task_deadline,
            )
        except PerspectiveTimeLimit:
            raise
        except PerspectiveSolverFailure:
            last_failure = None
            for numerical_profile in PERSPECTIVE_SOLVER_RECOVERY_PROFILES:
                recovery_attempt_count += 1
                try:
                    cut, gap = _solve_obbt_cut_with_gap(
                        study,
                        anchor,
                        bounds=spatial_bounds,
                        variable_name=variable_name,
                        sense=sense,
                        deadline=task_deadline,
                        numerical_profile=numerical_profile,
                    )
                except PerspectiveTimeLimit:
                    raise
                except PerspectiveSolverFailure as exc:
                    last_failure = exc
                    continue
                recovered_cut_count += 1
                break
            else:
                recovery_failure_count += 1
                if last_failure is None:
                    raise PerspectiveSolverFailure(
                        "perspective OBBT recovery exhausted"
                    )
                raise last_failure
        return task_index, cut, gap

    task_count_per_anchor = 2 * len(names)
    batch = run_perspective_batch(
        (
            (
                anchor_index * task_count_per_anchor
                + variable_index * 2
                + sense_index,
                anchor,
                variable_name,
                sense,
            )
            for anchor_index, anchor in indexed_anchors
            for variable_index, variable_name in enumerate(names)
            for sense_index, sense in enumerate(("lower", "upper"))
        ),
        solve_task,
        max_wall_seconds=remaining,
    )
    return _PerspectiveOBBTWorkerResult(
        indexed_solved=batch.solved,
        attempted_problem_count=batch.attempted_problem_count,
        solver_failure_count=batch.solver_failure_count,
        time_limit_reached=batch.time_limit_reached,
        model_build_count=1 + recovery_attempt_count,
        reoptimization_count=batch.attempted_problem_count,
        solver_recovery_attempt_count=recovery_attempt_count,
        solver_recovered_cut_count=recovered_cut_count,
        solver_recovery_failure_count=recovery_failure_count,
    )


def solve_matpower_perspective_recourse_cut(
    study: MatpowerPSTCase,
    y_anchor: Sequence[float],
    *,
    bounds: Bounds | None = None,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    cycle_mccormick_cuts: Sequence[Any] = (),
    cycle_sdp_cuts: Sequence[Any] = (),
    time_limit_seconds: float | None = None,
    numerical_profile: str = "default",
) -> MatpowerPerspectiveRecourseCut:
    model = _build_problem(
        study,
        _normalise_anchor(study, y_anchor),
        bounds or build_matpower_root_bounds(study),
        variable_name=None,
        sense="lower",
        parametric_obbt_cuts=tuple(parametric_obbt_cuts),
        cycle_mccormick_cuts=tuple(cycle_mccormick_cuts),
        cycle_sdp_cuts=tuple(cycle_sdp_cuts),
    )
    return _solve_recourse_model_cut(
        model,
        time_limit_seconds,
        numerical_profile=numerical_profile,
    )


def solve_matpower_perspective_reference_cut(
    study: MatpowerPSTCase,
    y_anchor: Sequence[float],
    y_reference: Sequence[float],
    *,
    reference_id: str,
    bounds: Bounds | None = None,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    cycle_mccormick_cuts: Sequence[Any] = (),
    cycle_sdp_cuts: Sequence[Any] = (),
    objective_tolerance: float = 1e-5,
    feasibility_tolerance: float = 1e-7,
    reference_linf_weight: float = 1e-6,
    selection_order: ConicReferenceSelectionOrder = "linf_then_reference",
    artificial_penalty: float | None = None,
    use_edge_minor_cuts: bool = True,
    use_angle_envelopes: bool = True,
    time_limit_seconds: float | None = None,
    numerical_profile: str = "default",
) -> MatpowerPerspectiveReferenceCutBundle:
    """Return the baseline row and a native-dual reference row.

    The baseline is intentionally never replaced.  The requested selector may
    stay on its optimal face or use the common dual-feasible set to maximize
    support away from the source.
    """
    return solve_matpower_perspective_reference_cuts(
        study,
        y_anchor,
        ((reference_id, y_reference),),
        bounds=bounds,
        parametric_obbt_cuts=parametric_obbt_cuts,
        cycle_mccormick_cuts=cycle_mccormick_cuts,
        cycle_sdp_cuts=cycle_sdp_cuts,
        objective_tolerance=objective_tolerance,
        feasibility_tolerance=feasibility_tolerance,
        reference_linf_weight=reference_linf_weight,
        selection_order=selection_order,
        artificial_penalty=artificial_penalty,
        use_edge_minor_cuts=use_edge_minor_cuts,
        use_angle_envelopes=use_angle_envelopes,
        time_limit_seconds=time_limit_seconds,
        numerical_profile=numerical_profile,
    )[0]


def solve_matpower_perspective_reference_cuts(
    study: MatpowerPSTCase,
    y_anchor: Sequence[float],
    reference_points: Sequence[tuple[str, Sequence[float]]],
    *,
    bounds: Bounds | None = None,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    cycle_mccormick_cuts: Sequence[Any] = (),
    cycle_sdp_cuts: Sequence[Any] = (),
    objective_tolerance: float = 1e-5,
    feasibility_tolerance: float = 1e-7,
    reference_linf_weight: float = 1e-6,
    selection_order: ConicReferenceSelectionOrder = "linf_then_reference",
    artificial_penalty: float | None = None,
    use_edge_minor_cuts: bool = True,
    use_angle_envelopes: bool = True,
    time_limit_seconds: float | None = None,
    numerical_profile: str = "default",
) -> tuple[MatpowerPerspectiveReferenceCutBundle, ...]:
    """Select native-dual reference rows after one baseline SOCP solve."""
    points = tuple(
        (reference_id, _normalise_anchor(study, reference))
        for reference_id, reference in reference_points
    )
    if not points:
        raise ValueError("reference cut pool requires at least one point")
    reference_ids = tuple(reference_id for reference_id, _point in points)
    if (
        any(not isinstance(reference_id, str) or not reference_id.strip()
            for reference_id in reference_ids)
        or len(frozenset(reference_ids)) != len(reference_ids)
    ):
        raise ValueError("reference ids must be unique nonempty strings")

    start = time.perf_counter()
    wall_limit = normalise_perspective_time_limit(time_limit_seconds)
    deadline = None if wall_limit is None else start + wall_limit
    anchor = _normalise_anchor(study, y_anchor)
    penalty = (
        None
        if artificial_penalty is None
        else _normalise_artificial_penalty(artificial_penalty)
    )
    model = _build_problem(
        study,
        anchor,
        bounds or build_matpower_root_bounds(study),
        variable_name=None,
        sense="lower",
        parametric_obbt_cuts=tuple(parametric_obbt_cuts),
        cycle_mccormick_cuts=tuple(cycle_mccormick_cuts),
        cycle_sdp_cuts=tuple(cycle_sdp_cuts),
        artificial_penalty=penalty,
        use_edge_minor_cuts=use_edge_minor_cuts,
        use_angle_envelopes=use_angle_envelopes,
    )
    baseline_cut = _solve_recourse_model_cut(
        model,
        _remaining_perspective_time(deadline),
        numerical_profile=numerical_profile,
    )
    bundles: list[MatpowerPerspectiveReferenceCutBundle] = []
    for reference_id, reference in points:
        selection = select_conic_kkt_reference_cut(
            model.problem,
            model.selector_parameter,
            y_anchor=anchor,
            y_reference=reference,
            block_sizes=model.selector_block_sizes,
            baseline_coefficients=baseline_cut.coefficients,
            baseline_constant=baseline_cut.constant,
            primal_objective=baseline_cut.primal_objective,
            source_dual_objective=baseline_cut.dual_objective,
            reference_id=reference_id,
            objective_tolerance=objective_tolerance,
            feasibility_tolerance=feasibility_tolerance,
            reference_linf_weight=reference_linf_weight,
            selection_order=selection_order,
            time_limit_seconds=_remaining_perspective_time(deadline),
        )
        selection = _recover_dual_feasible_reference_fallback(
            selection,
            model=model,
            baseline_cut=baseline_cut,
            anchor=anchor,
            reference=reference,
            reference_id=reference_id,
            objective_tolerance=objective_tolerance,
            feasibility_tolerance=feasibility_tolerance,
            reference_linf_weight=reference_linf_weight,
            selection_order=selection_order,
            deadline=deadline,
        )
        selected_cut = _selected_reference_recourse_cut(
            baseline_cut,
            selection,
            anchor=anchor,
            numerical_profile=numerical_profile,
        )
        bundles.append(
            MatpowerPerspectiveReferenceCutBundle(
                baseline_cut=baseline_cut,
                selected_cut=selected_cut,
                selection=selection,
            )
        )
    return tuple(bundles)


def _recover_dual_feasible_reference_fallback(
    selection,
    *,
    model,
    baseline_cut,
    anchor,
    reference,
    reference_id,
    objective_tolerance,
    feasibility_tolerance,
    reference_linf_weight,
    selection_order,
    deadline,
):
    """Retry a weak valid fallback on the source-optimal Pareto face.

    The retry reuses the already-built parameterized SOCP.  If its certificate
    is unavailable, the original certified minimum-Linf row remains valid and
    is retained unchanged.
    """
    if not (
        selection_order == "reference_dual_feasible"
        and selection.success
        and selection.secondary_objective_fallback
    ):
        return selection
    trigger = selection.secondary_objective_fallback_reason
    try:
        remaining = _remaining_perspective_time(deadline)
    except PerspectiveTimeLimit:
        return replace(
            selection,
            fallback_recovery_attempted=True,
            fallback_recovery_order="reference_then_linf",
            fallback_recovery_trigger_reason=trigger,
            fallback_recovery_failure_reason="time_limit",
        )
    recovered = select_conic_kkt_reference_cut(
        model.problem,
        model.selector_parameter,
        y_anchor=anchor,
        y_reference=reference,
        block_sizes=model.selector_block_sizes,
        baseline_coefficients=baseline_cut.coefficients,
        baseline_constant=baseline_cut.constant,
        primal_objective=baseline_cut.primal_objective,
        source_dual_objective=baseline_cut.dual_objective,
        reference_id=reference_id,
        objective_tolerance=objective_tolerance,
        feasibility_tolerance=feasibility_tolerance,
        reference_linf_weight=reference_linf_weight,
        selection_order="reference_then_linf",
        time_limit_seconds=remaining,
    )
    if recovered.success and not recovered.secondary_objective_fallback:
        return replace(
            recovered,
            fallback_recovery_attempted=True,
            fallback_recovery_succeeded=True,
            fallback_recovery_order="reference_then_linf",
            fallback_recovery_trigger_reason=trigger,
        )
    return replace(
        selection,
        fallback_recovery_attempted=True,
        fallback_recovery_order="reference_then_linf",
        fallback_recovery_trigger_reason=trigger,
        fallback_recovery_failure_reason=(
            recovered.failure_reason
            or recovered.secondary_objective_fallback_reason
            or "uncertified_recovery"
        ),
    )


def _selected_reference_recourse_cut(
    baseline_cut,
    selection,
    *,
    anchor,
    numerical_profile,
):
    if not selection.success:
        return None
    assert selection.coefficients is not None
    assert selection.constant is not None
    assert selection.raw_anchor_support is not None
    assert selection.original_dual_gap is not None
    assert selection.certification_margin is not None
    return MatpowerPerspectiveRecourseCut(
        coefficients=selection.coefficients,
        constant=selection.constant,
        anchor=anchor,
        primal_objective=baseline_cut.primal_objective,
        dual_objective=selection.raw_anchor_support,
        dual_objective_gap=selection.original_dual_gap,
        solver_status=selection.solver_status,
        artificial_slack=baseline_cut.artificial_slack,
        artificial_penalty=baseline_cut.artificial_penalty,
        softened_constraint_count=baseline_cut.softened_constraint_count,
        numerical_profile=numerical_profile,
        selection_mode=(
            "kkt_optimal_face_min_linf_fallback"
            if selection.secondary_objective_fallback
            else "kkt_dual_feasible_reference_weighted"
            if selection.selection_order == "reference_dual_feasible"
            else "kkt_optimal_face_reference_weighted"
            if selection.selection_order == "reference_weighted"
            else "kkt_optimal_face_reference_first_epsilon_pareto"
            if selection.selection_order == "reference_then_linf"
            else "kkt_optimal_face_reference"
        ),
        reference_id=selection.reference_id,
        reference_improvement=selection.reference_improvement,
        stationarity_residual=selection.stationarity_residual,
        cone_residual=selection.cone_residual,
        explicit_certification_margin=selection.certification_margin,
    )


def solve_matpower_perspective_complete_recourse_cut(
    study: MatpowerPSTCase,
    y_anchor: Sequence[float],
    *,
    bounds: Bounds | None = None,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    cycle_mccormick_cuts: Sequence[Any] = (),
    cycle_sdp_cuts: Sequence[Any] = (),
    artificial_penalty: float = 1e6,
    use_edge_minor_cuts: bool = True,
    use_angle_envelopes: bool = True,
    time_limit_seconds: float | None = None,
    numerical_profile: str = "default",
) -> MatpowerPerspectiveRecourseCut:
    penalty = _normalise_artificial_penalty(artificial_penalty)
    model = _build_problem(
        study,
        _normalise_anchor(study, y_anchor),
        bounds or build_matpower_root_bounds(study),
        variable_name=None,
        sense="lower",
        parametric_obbt_cuts=tuple(parametric_obbt_cuts),
        cycle_mccormick_cuts=tuple(cycle_mccormick_cuts),
        cycle_sdp_cuts=tuple(cycle_sdp_cuts),
        artificial_penalty=penalty,
        use_edge_minor_cuts=use_edge_minor_cuts,
        use_angle_envelopes=use_angle_envelopes,
    )
    return _solve_recourse_model_cut(
        model,
        time_limit_seconds,
        numerical_profile=numerical_profile,
    )


def build_matpower_perspective_complete_recourse_workspace(
    study: MatpowerPSTCase,
    y_anchor: Sequence[float],
    *,
    bounds: Bounds | None = None,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    cycle_mccormick_cuts: Sequence[Any] = (),
    cycle_sdp_cuts: Sequence[Any] = (),
    artificial_penalty: float = 1e6,
) -> MatpowerPerspectiveCompleteRecourseWorkspace:
    penalty = _normalise_artificial_penalty(artificial_penalty)
    model = _build_problem(
        study,
        _normalise_anchor(study, y_anchor),
        bounds or build_matpower_root_bounds(study),
        variable_name=None,
        sense="lower",
        parametric_obbt_cuts=tuple(parametric_obbt_cuts),
        cycle_mccormick_cuts=tuple(cycle_mccormick_cuts),
        cycle_sdp_cuts=tuple(cycle_sdp_cuts),
        artificial_penalty=penalty,
    )
    if not model.problem.is_dpp():
        raise ValueError(
            "reusable complete-recourse perspective model must satisfy DPP"
        )
    return MatpowerPerspectiveCompleteRecourseWorkspace(
        study=study,
        model=model,
    )


def solve_matpower_perspective_complete_recourse_workspace(
    workspace: MatpowerPerspectiveCompleteRecourseWorkspace,
    y_anchor: Sequence[float],
    *,
    time_limit_seconds: float | None = None,
    numerical_profile: str = "default",
) -> MatpowerPerspectiveRecourseCut:
    anchor = _normalise_anchor(workspace.study, y_anchor)
    workspace.model.selector_parameter.value = np.asarray(anchor)
    current_model = replace(workspace.model, y_anchor=anchor)
    return _solve_recourse_model_cut(
        current_model,
        time_limit_seconds,
        numerical_profile=numerical_profile,
    )


def solve_matpower_perspective_feasibility_cut(
    study: MatpowerPSTCase,
    y_anchor: Sequence[float],
    *,
    bounds: Bounds | None = None,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    cycle_mccormick_cuts: Sequence[Any] = (),
    cycle_sdp_cuts: Sequence[Any] = (),
    time_limit_seconds: float | None = None,
    numerical_profile: str = "default",
) -> MatpowerPerspectiveFeasibilityCut:
    model = _build_problem(
        study,
        _normalise_anchor(study, y_anchor),
        bounds or build_matpower_root_bounds(study),
        variable_name=None,
        sense="lower",
        parametric_obbt_cuts=tuple(parametric_obbt_cuts),
        cycle_mccormick_cuts=tuple(cycle_mccormick_cuts),
        cycle_sdp_cuts=tuple(cycle_sdp_cuts),
        artificial_penalty=1.0,
    )
    if model.artificial_slack is None:
        raise RuntimeError("feasibility model did not create artificial slack")
    feasibility_model = replace(
        model,
        problem=cp.Problem(cp.Minimize(model.artificial_slack), model.constraints),
        objective_constant=0.0,
        objective_sign=1.0,
        artificial_penalty=0.0,
    )
    primal, dual, gap = solve_perspective_problem(
        feasibility_model.problem,
        feasibility_model.constraints,
        0.0,
        time_limit_seconds=time_limit_seconds,
        numerical_profile=numerical_profile,
    )
    coefficients = _link_gradient(feasibility_model)
    margin = (
        gap
        + RECOURSE_DUAL_RELATIVE_SAFETY * max(1.0, abs(primal), abs(dual))
        + RECOURSE_DUAL_ABSOLUTE_SAFETY
    )
    certified_dual = dual - margin
    constant = certified_dual - sum(
        coefficient * value
        for coefficient, value in zip(
            coefficients,
            feasibility_model.y_anchor,
        )
    )
    coefficients, constant = _center_selector_affine_at_anchor(
        coefficients,
        constant,
        feasibility_model.y_anchor,
        feasibility_model.selector_block_sizes,
    )
    return MatpowerPerspectiveFeasibilityCut(
        coefficients=coefficients,
        constant=float(constant),
        anchor=feasibility_model.y_anchor,
        primal_slack=primal,
        dual_objective=dual,
        dual_objective_gap=gap,
        solver_status=str(feasibility_model.problem.status),
        softened_constraint_count=feasibility_model.softened_constraint_count,
        numerical_profile=numerical_profile,
    )


def _solve_recourse_model_cut(
    model,
    time_limit_seconds,
    *,
    numerical_profile="default",
):
    primal, dual, gap = solve_perspective_problem(
        model.problem,
        model.constraints,
        model.objective_constant,
        time_limit_seconds=time_limit_seconds,
        numerical_profile=numerical_profile,
    )
    coefficients = _link_gradient(model)
    certification_margin = (
        gap
        + RECOURSE_DUAL_RELATIVE_SAFETY * max(1.0, abs(primal), abs(dual))
        + RECOURSE_DUAL_ABSOLUTE_SAFETY
    )
    certified_dual = dual - certification_margin
    constant = certified_dual - sum(
        coefficient * value
        for coefficient, value in zip(coefficients, model.y_anchor)
    )
    coefficients, constant = _center_selector_affine_at_anchor(
        coefficients,
        constant,
        model.y_anchor,
        model.selector_block_sizes,
    )
    return MatpowerPerspectiveRecourseCut(
        coefficients=coefficients,
        constant=float(constant),
        anchor=model.y_anchor,
        primal_objective=primal,
        dual_objective=dual,
        dual_objective_gap=gap,
        solver_status=str(model.problem.status),
        artificial_slack=(
            0.0
            if model.artificial_slack is None
            else float(model.artificial_slack.value)
        ),
        artificial_penalty=model.artificial_penalty,
        softened_constraint_count=model.softened_constraint_count,
        numerical_profile=numerical_profile,
    )


def solve_matpower_perspective_obbt_cut(
    study: MatpowerPSTCase,
    y_anchor: Sequence[float],
    *,
    variable_name: str,
    sense: Literal["lower", "upper"],
    bounds: Bounds | None = None,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    cycle_mccormick_cuts: Sequence[Any] = (),
    cycle_sdp_cuts: Sequence[Any] = (),
    time_limit_seconds: float | None = None,
) -> ParametricOBBTCut:
    deadline = (
        None
        if time_limit_seconds is None
        else time.perf_counter()
        + normalise_perspective_time_limit(time_limit_seconds)
    )
    cut, _gap = _solve_obbt_cut_with_gap(
        study,
        _normalise_anchor(study, y_anchor),
        bounds=bounds or build_matpower_root_bounds(study),
        variable_name=variable_name,
        sense=sense,
        parametric_obbt_cuts=tuple(parametric_obbt_cuts),
        cycle_mccormick_cuts=tuple(cycle_mccormick_cuts),
        cycle_sdp_cuts=tuple(cycle_sdp_cuts),
        deadline=deadline,
    )
    return cut


def _solve_obbt_cut_with_gap(
    study,
    y_anchor,
    *,
    bounds,
    variable_name,
    sense,
    parametric_obbt_cuts=(),
    cycle_mccormick_cuts=(),
    cycle_sdp_cuts=(),
    deadline=None,
    numerical_profile="default",
):
    model = _build_problem(
        study,
        _normalise_anchor(study, y_anchor),
        bounds,
        variable_name=variable_name,
        sense=sense,
        parametric_obbt_cuts=tuple(parametric_obbt_cuts),
        cycle_mccormick_cuts=tuple(cycle_mccormick_cuts),
        cycle_sdp_cuts=tuple(cycle_sdp_cuts),
    )
    return _solve_built_obbt_cut_with_gap(
        model,
        variable_name=variable_name,
        sense=sense,
        deadline=deadline,
        numerical_profile=numerical_profile,
    )


def _build_reusable_obbt_problem(
    study: MatpowerPSTCase,
    initial_anchor: Sequence[float],
    bounds: Bounds,
    *,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    cycle_mccormick_cuts: Sequence[Any] = (),
    cycle_sdp_cuts: Sequence[Any] = (),
) -> _ReusablePerspectiveOBBTProblem:
    names = _x_names(study)
    objective_parameter = cp.Parameter(
        len(names),
        value=np.zeros(len(names)),
        name="matpower_perspective_obbt_objective",
    )
    model = _build_problem(
        study,
        _normalise_anchor(study, initial_anchor),
        bounds,
        variable_name=None,
        sense="lower",
        parametric_obbt_cuts=tuple(parametric_obbt_cuts),
        cycle_mccormick_cuts=tuple(cycle_mccormick_cuts),
        cycle_sdp_cuts=tuple(cycle_sdp_cuts),
        objective_parameter=objective_parameter,
    )
    if not model.problem.is_dpp():
        raise ValueError("reusable perspective OBBT model must satisfy DPP")
    return _ReusablePerspectiveOBBTProblem(
        study=study,
        model=model,
        objective_parameter=objective_parameter,
    )


def _solve_reusable_obbt_cut_with_gap(
    workspace: _ReusablePerspectiveOBBTProblem,
    y_anchor: Sequence[float],
    *,
    variable_name: str,
    sense: Literal["lower", "upper"],
    deadline: float | None,
):
    anchor = _normalise_anchor(workspace.study, y_anchor)
    try:
        variable_index = workspace.model.x_names.index(variable_name)
    except ValueError as exc:
        raise ValueError(
            f"unknown perspective variable: {variable_name}"
        ) from exc
    sign = 1.0 if sense == "lower" else -1.0
    objective = np.zeros(len(workspace.model.x_names))
    objective[variable_index] = sign
    workspace.model.selector_parameter.value = np.asarray(anchor)
    workspace.objective_parameter.value = objective
    current_model = replace(
        workspace.model,
        y_anchor=anchor,
        objective_sign=sign,
    )
    return _solve_built_obbt_cut_with_gap(
        current_model,
        variable_name=variable_name,
        sense=sense,
        deadline=deadline,
    )


def _solve_built_obbt_cut_with_gap(
    model: _PerspectiveModel,
    *,
    variable_name: str,
    sense: Literal["lower", "upper"],
    deadline: float | None,
    numerical_profile: str = "default",
):
    time_limit_seconds = (
        deadline - time.perf_counter()
        if deadline is not None else None
    )
    if time_limit_seconds is not None and time_limit_seconds <= 0.0:
        raise PerspectiveTimeLimit("perspective OBBT wall budget expired")
    try:
        _primal, dual, gap = solve_perspective_problem(
            model.problem,
            model.constraints,
            model.objective_constant,
            time_limit_seconds=time_limit_seconds,
            numerical_profile=numerical_profile,
        )
    except PerspectiveUserLimit as exc:
        if deadline is not None and time.perf_counter() >= deadline:
            raise PerspectiveTimeLimit(
                "perspective OBBT wall budget expired"
            ) from exc
        raise
    gradient = _link_gradient(model)
    certified_dual = dual - gap - 1e-8
    value_constant = certified_dual - sum(
        coefficient * value
        for coefficient, value in zip(gradient, model.y_anchor)
    )
    variable_index = model.x_names.index(variable_name)
    unit = tuple(
        1.0 if idx == variable_index else 0.0
        for idx in range(len(model.x_names))
    )
    if sense == "lower":
        bound_coefficients = gradient
        bound_constant = value_constant
        r_coefficients = tuple(-value for value in gradient)
        q_coefficients = unit
        rhs = value_constant
    else:
        bound_coefficients = tuple(-value for value in gradient)
        bound_constant = -value_constant
        r_coefficients = bound_coefficients
        q_coefficients = tuple(-value for value in unit)
        rhs = value_constant
    dual_values = tuple(
        float(value)
        for link in model.links
        for constraint in (link.lower, link.upper)
        for value in np.asarray(constraint.dual_value, dtype=float).ravel()
    )
    return (
        ParametricOBBTCut(
            sense=sense,
            variable_name=variable_name,
            variable_index=variable_index,
            bound_coefficients=tuple(float(value) for value in bound_coefficients),
            bound_constant=float(bound_constant),
            r_coefficients=tuple(float(value) for value in r_coefficients),
            q_coefficients=tuple(float(value) for value in q_coefficients),
            rhs=float(rhs),
            dual=dual_values,
            source_dual_status=(
                f"matpower_perspective:{model.problem.status}:"
                f"profile={numerical_profile}:gap={gap:.17g}"
            ),
        ),
        gap,
    )


def _solve_perspective_floor(layout, cuts) -> float:
    variable_count = layout.width + 1
    objective = np.zeros(variable_count)
    objective[-1] = 1.0
    inequalities = np.asarray(
        [tuple(cut.coefficients) + (-1.0,) for cut in cuts],
        dtype=float,
    )
    inequality_rhs = np.asarray([-cut.constant for cut in cuts], dtype=float)
    equalities = np.zeros((len(layout.block_sizes), variable_count))
    for device_index in range(len(layout.block_sizes)):
        equalities[device_index, layout.block_slice(device_index)] = 1.0
    result = linprog(
        objective,
        A_ub=inequalities,
        b_ub=inequality_rhs,
        A_eq=equalities,
        b_eq=np.ones(len(layout.block_sizes)),
        bounds=((0.0, 1.0),) * layout.width + ((None, None),),
        method="highs",
    )
    if not result.success or result.fun is None or not isfinite(float(result.fun)):
        raise ValueError(f"perspective floor LP failed: {result.message}")
    return float(result.fun)


def _x_names(study) -> tuple[str, ...]:
    case = study.network
    return (
        tuple(f"v_sq_{idx}" for idx in range(len(case.buses)))
        + tuple(f"cij_{idx}" for idx in range(len(case.branches)))
        + tuple(f"sij_{idx}" for idx in range(len(case.branches)))
    )


def _default_obbt_names(study) -> tuple[str, ...]:
    return (
        tuple(f"cij_{idx}" for idx, branch in enumerate(study.network.branches) if branch.status > 0)
        + tuple(f"sij_{idx}" for idx, branch in enumerate(study.network.branches) if branch.status > 0)
    )


def _build_problem(
    study,
    y_anchor,
    bounds,
    *,
    variable_name,
    sense,
    parametric_obbt_cuts: Sequence[ParametricOBBTCut] = (),
    cycle_mccormick_cuts: Sequence[Any] = (),
    cycle_sdp_cuts: Sequence[Any] = (),
    artificial_penalty: float | None = None,
    objective_parameter: cp.Parameter | None = None,
    use_edge_minor_cuts: bool = True,
    use_angle_envelopes: bool = True,
) -> _PerspectiveModel:
    layout = study.selector_layout
    names = _x_names(study)
    y = cp.Parameter(layout.width, nonneg=True, value=np.asarray(y_anchor))
    variables = _make_variables(study)
    links, aggregate_links = _local_copy_links(study, bounds, variables, y)
    link_constraints: list[Any] = [
        *(link.lower for link in links),
        *(link.upper for link in links),
        *aggregate_links,
    ]
    aggregate_constraints: list[Any] = []
    _add_aggregate_constraints(
        study,
        bounds,
        variables,
        aggregate_constraints,
        use_edge_minor_cuts=use_edge_minor_cuts,
        use_angle_envelopes=use_angle_envelopes,
    )
    def add_cycle(_row_id, _category, constraint):
        aggregate_constraints.append(constraint)

    _add_cycle_mccormick_constraints(
        tuple(cycle_mccormick_cuts),
        variables,
        add_cycle,
    )
    _add_cycle_sdp_constraints(
        tuple(cycle_sdp_cuts),
        variables,
        add_cycle,
    )
    x = cp.hstack((variables.v_sq, variables.c_var, variables.s_var))
    parametric_constraints: list[Any] = []
    parametric_links = _add_global_parametric_obbt_constraints(
        names,
        y,
        x,
        tuple(parametric_obbt_cuts),
        parametric_constraints,
    )
    if objective_parameter is None:
        objective, objective_constant, objective_sign = _perspective_objective(
            study, variables, names, variable_name, sense
        )
    else:
        if tuple(objective_parameter.shape) != (len(names),):
            raise ValueError("perspective objective parameter width mismatch")
        objective = cp.sum(cp.multiply(objective_parameter, x))
        objective_constant = 0.0
        objective_sign = 1.0
    artificial_slack = None
    softened_constraint_count = 0
    if artificial_penalty is None:
        constraints = (
            link_constraints
            + aggregate_constraints
            + parametric_constraints
        )
    else:
        artificial_slack_scale = math.sqrt(artificial_penalty)
        scaled_artificial_slack = cp.Variable(
            nonneg=True,
            name="matpower_perspective_scaled_complete_recourse_slack",
        )
        artificial_slack = scaled_artificial_slack / artificial_slack_scale
        hard_constraints = list(link_constraints)
        _add_complete_recourse_hard_domain(
            study,
            bounds,
            variables,
            hard_constraints,
        )
        softened_aggregate = tuple(
            row
            for constraint in aggregate_constraints
            for row in _soften_constraint(constraint, artificial_slack)
        )
        softened_parametric: tuple[Any, ...] = ()
        softened_parametric_links: tuple[_PerspectiveParametricLink, ...] = ()
        for link in parametric_links:
            rows = _soften_constraint(link.constraint, artificial_slack)
            if len(rows) != 1:
                raise ValueError(
                    "parametric OBBT row must soften to one inequality"
                )
            softened_parametric += rows
            softened_parametric_links += (
                _PerspectiveParametricLink(
                    constraint=rows[0],
                    y_coefficients=link.y_coefficients,
                ),
            )
        parametric_links = softened_parametric_links
        constraints = (
            hard_constraints
            + list(softened_aggregate)
            + list(softened_parametric)
        )
        objective += (
            artificial_penalty / artificial_slack_scale
        ) * scaled_artificial_slack
        softened_constraint_count = (
            len(aggregate_constraints) + len(parametric_constraints)
        )
    return _PerspectiveModel(
        problem=cp.Problem(cp.Minimize(objective), constraints),
        constraints=tuple(constraints),
        links=links,
        parametric_links=parametric_links,
        variables=variables,
        x_names=names,
        y_anchor=tuple(y_anchor),
        selector_parameter=y,
        objective_constant=objective_constant,
        objective_sign=objective_sign,
        selector_block_sizes=layout.block_sizes,
        objective_parameter=objective_parameter,
        artificial_slack=artificial_slack,
        artificial_penalty=(
            0.0 if artificial_penalty is None else artificial_penalty
        ),
        softened_constraint_count=softened_constraint_count,
    )


def _normalise_artificial_penalty(value) -> float:
    if isinstance(value, bool):
        raise ValueError("artificial recourse penalty must be finite and positive")
    try:
        penalty = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "artificial recourse penalty must be finite and positive"
        ) from exc
    if not math.isfinite(penalty) or penalty <= 0.0:
        raise ValueError("artificial recourse penalty must be finite and positive")
    return penalty


def _remaining_perspective_time(deadline: float | None) -> float | None:
    if deadline is None:
        return None
    remaining = deadline - time.perf_counter()
    if remaining <= 0.0:
        raise PerspectiveTimeLimit(
            "perspective reference-cut wall budget expired"
        )
    return remaining


def _soften_constraint(constraint, artificial_slack) -> tuple[Any, ...]:
    if isinstance(constraint, cp.constraints.zero.Equality):
        return (
            constraint.expr <= artificial_slack,
            -constraint.expr <= artificial_slack,
        )
    if isinstance(constraint, cp.constraints.nonpos.Inequality):
        return (constraint.expr <= artificial_slack,)
    if isinstance(constraint, cp.constraints.second_order.SOC):
        return (
            cp.SOC(
                constraint.args[0] + artificial_slack,
                constraint.args[1],
                axis=constraint.axis,
            ),
        )
    raise ValueError(
        f"unsupported complete-recourse constraint: {type(constraint).__name__}"
    )


def _add_complete_recourse_hard_domain(
    study,
    bounds,
    variables,
    constraints,
) -> None:
    case = study.network
    reference_position = tuple(bus.bus_id for bus in case.buses).index(
        case.reference_bus_id
    )
    constraints.append(variables.theta[reference_position] == 0.0)
    for bus_index, bus in enumerate(case.buses):
        constraints.extend((
            variables.v_sq[bus_index] >= bus.vmin**2,
            variables.v_sq[bus_index] <= bus.vmax**2,
        ))
    for generator_index, generator in enumerate(case.generators):
        if generator.status > 0:
            constraints.extend((
                variables.pg[generator_index] >= generator.pmin_mw,
                variables.pg[generator_index] <= generator.pmax_mw,
                variables.qg[generator_index] >= generator.qmin_mvar,
                variables.qg[generator_index] <= generator.qmax_mvar,
            ))
        else:
            constraints.extend((
                variables.pg[generator_index] == 0.0,
                variables.qg[generator_index] == 0.0,
            ))
    for branch_index, branch in enumerate(case.branches):
        if branch.status <= 0:
            constraints.extend((
                variables.c_var[branch_index] == 0.0,
                variables.s_var[branch_index] == 0.0,
            ))
            continue
        c_lower, c_upper = bounds[f"cij_{branch_index}"]
        s_lower, s_upper = bounds[f"sij_{branch_index}"]
        constraints.extend((
            variables.c_var[branch_index] >= c_lower,
            variables.c_var[branch_index] <= c_upper,
            variables.s_var[branch_index] >= s_lower,
            variables.s_var[branch_index] <= s_upper,
        ))
    constraints.extend((
        variables.p_quadratic_cost >= 0.0,
        variables.q_quadratic_cost >= 0.0,
    ))


def _make_variables(study, *, name_suffix: str = ""):
    case = study.network
    suffix = f"_{name_suffix}" if name_suffix else ""
    return _PerspectiveVariables(
        v_sq=cp.Variable(
            len(case.buses), name=f"matpower_perspective_v_sq{suffix}"
        ),
        c_var=cp.Variable(
            len(case.branches), name=f"matpower_perspective_c{suffix}"
        ),
        s_var=cp.Variable(
            len(case.branches), name=f"matpower_perspective_s{suffix}"
        ),
        theta=cp.Variable(
            len(case.buses), name=f"matpower_perspective_theta{suffix}"
        ),
        pg=cp.Variable(
            len(case.generators), name=f"matpower_perspective_pg{suffix}"
        ),
        qg=cp.Variable(
            len(case.generators), name=f"matpower_perspective_qg{suffix}"
        ),
        p_quadratic_cost=cp.Variable(
            len(case.generators), name=f"matpower_perspective_p_cost{suffix}"
        ),
        q_quadratic_cost=cp.Variable(
            len(case.generators), name=f"matpower_perspective_q_cost{suffix}"
        ),
        z=tuple(
            cp.Variable(
                (len(device.tap_values), 4),
                name=f"matpower_perspective_z_{device_index}{suffix}",
            )
            for device_index, device in enumerate(study.pst_devices)
        ),
    )


def _local_copy_links(study, bounds, variables, selector):
    case = study.network
    layout = study.selector_layout
    positions = {bus.bus_id: idx for idx, bus in enumerate(case.buses)}
    links: tuple[_PerspectiveLink, ...] = ()
    aggregate_links: tuple[Any, ...] = ()
    for device_index, device in enumerate(study.pst_devices):
        branch = case.branches[device.branch_index]
        from_idx, to_idx = positions[branch.from_bus], positions[branch.to_bus]
        lower = (
            case.buses[from_idx].vmin**2,
            case.buses[to_idx].vmin**2,
            bounds[f"cij_{device.branch_index}"][0],
            bounds[f"sij_{device.branch_index}"][0],
        )
        upper = (
            case.buses[from_idx].vmax**2,
            case.buses[to_idx].vmax**2,
            bounds[f"cij_{device.branch_index}"][1],
            bounds[f"sij_{device.branch_index}"][1],
        )
        block_start = layout.block_slice(device_index).start
        device_links = tuple(
            _PerspectiveLink(
                lower=variables.z[device_index][local_index, :]
                >= cp.multiply(np.asarray(lower), selector[block_start + local_index]),
                upper=variables.z[device_index][local_index, :]
                <= cp.multiply(np.asarray(upper), selector[block_start + local_index]),
                lower_bounds=lower,
                upper_bounds=upper,
            )
            for local_index in range(len(device.tap_values))
        )
        shared = cp.hstack((
            variables.v_sq[from_idx],
            variables.v_sq[to_idx],
            variables.c_var[device.branch_index],
            variables.s_var[device.branch_index],
        ))
        links += device_links
        aggregate_links += (cp.sum(variables.z[device_index], axis=0) == shared,)
    return links, aggregate_links


def _add_global_parametric_obbt_constraints(
    names,
    selector,
    x,
    cuts,
    constraints,
) -> tuple[_PerspectiveParametricLink, ...]:
    links: tuple[_PerspectiveParametricLink, ...] = ()
    for cut in cuts:
        if len(cut.bound_coefficients) != int(selector.shape[0]):
            raise ValueError("parametric OBBT selector width mismatch")
        try:
            variable_index = names.index(cut.variable_name)
        except ValueError as exc:
            raise ValueError(
                f"unknown parametric OBBT variable: {cut.variable_name}"
            ) from exc
        bound = cut.bound_constant + cp.sum(
            cp.multiply(np.asarray(cut.bound_coefficients), selector)
        )
        constraint = (
            x[variable_index] >= bound
            if cut.sense == "lower"
            else x[variable_index] <= bound
        )
        constraints.append(constraint)
        links += (
            _PerspectiveParametricLink(
                constraint=constraint,
                y_coefficients=tuple(
                    float(value if cut.sense == "lower" else -value)
                    for value in cut.bound_coefficients
                ),
            ),
        )
    return links


def _add_aggregate_constraints(
    study,
    bounds,
    variables,
    constraints,
    *,
    use_edge_minor_cuts: bool = True,
    use_angle_envelopes: bool = True,
    angle_envelope_method: AngleEnvelopeMethod = "kocuk_at",
) -> None:
    if angle_envelope_method not in ANGLE_ENVELOPE_METHODS:
        raise ValueError(
            "angle envelope method must be kocuk_at or chowdhury_cyclic"
        )
    case = study.network
    positions = {bus.bus_id: idx for idx, bus in enumerate(case.buses)}
    add = lambda _row_id, _category, constraint: constraints.append(constraint)
    _add_voltage_generator_constraints(case, variables, add)
    add_kocuk_quadratic_cost_constraints(case, variables, add)
    flows = _branch_flows(study, variables, positions)
    for branch_idx, branch in enumerate(case.branches):
        if branch.status <= 0:
            constraints.extend((
                variables.c_var[branch_idx] == 0.0,
                variables.s_var[branch_idx] == 0.0,
            ))
            continue
        from_idx, to_idx = positions[branch.from_bus], positions[branch.to_bus]
        c_lower, c_upper = bounds[f"cij_{branch_idx}"]
        s_lower, s_upper = bounds[f"sij_{branch_idx}"]
        constraints.extend((
            variables.c_var[branch_idx] >= c_lower,
            variables.c_var[branch_idx] <= c_upper,
            variables.s_var[branch_idx] >= s_lower,
            variables.s_var[branch_idx] <= s_upper,
        ))
        constraints.append(cp.SOC(
            0.5 * (variables.v_sq[from_idx] + variables.v_sq[to_idx]),
            cp.hstack((
                0.5 * (variables.v_sq[from_idx] - variables.v_sq[to_idx]),
                variables.c_var[branch_idx],
                variables.s_var[branch_idx],
            )),
        ))
        interval = supported_angle_interval(branch)
        if interval is not None:
            constraints.extend((
                variables.c_var[branch_idx] >= 0.0,
                variables.s_var[branch_idx]
                >= math.tan(math.radians(interval[0]))
                * variables.c_var[branch_idx],
                variables.s_var[branch_idx]
                <= math.tan(math.radians(interval[1]))
                * variables.c_var[branch_idx],
            ))
        _add_edge_and_at(
            study,
            bounds,
            branch_idx,
            variables,
            constraints,
            positions,
            use_edge_minor_cuts=use_edge_minor_cuts,
            use_angle_envelopes=use_angle_envelopes,
            angle_envelope_method=angle_envelope_method,
        )
        if branch.rate_a_mva > 0.0:
            constraints.extend((
                cp.SOC(branch.rate_a_mva, cp.hstack(flows[branch_idx][:2])),
                cp.SOC(branch.rate_a_mva, cp.hstack(flows[branch_idx][2:])),
            ))
    _add_balances(study, variables, constraints, flows)


def _branch_flows(study, variables, positions):
    case = study.network
    device_by_branch = {
        device.branch_index: device_index
        for device_index, device in enumerate(study.pst_devices)
    }
    return tuple(
        (0.0, 0.0, 0.0, 0.0)
        if branch.status <= 0
        else _pst_branch_flows(study, device_by_branch[branch_index], variables)
        if branch_index in device_by_branch
        else _shared_branch_flows(case, branch_index, variables, positions)
        for branch_index, branch in enumerate(case.branches)
    )


def _pst_branch_flows(study, device_index, variables):
    case = study.network
    device = study.pst_devices[device_index]
    branch = case.branches[device.branch_index]
    local_flows = tuple(
        _local_tap_flows(
            case,
            branch,
            device.shift_deg(tap),
            variables.z[device_index][local_index, :],
        )
        for local_index, tap in enumerate(device.tap_values)
    )
    return tuple(sum(flow[quantity] for flow in local_flows) for quantity in range(4))


def _local_tap_flows(case, branch, additional_shift_deg, local_copy):
    return _flow_expressions(
        case,
        branch_admittance(branch, shift_deg=branch.angle_deg + additional_shift_deg),
        local_copy[0],
        local_copy[1],
        local_copy[2],
        local_copy[3],
    )


def _shared_branch_flows(case, branch_index, variables, positions):
    branch = case.branches[branch_index]
    from_idx, to_idx = positions[branch.from_bus], positions[branch.to_bus]
    return _flow_expressions(
        case,
        branch_admittance(branch, shift_deg=branch.angle_deg),
        variables.v_sq[from_idx],
        variables.v_sq[to_idx],
        variables.c_var[branch_index],
        variables.s_var[branch_index],
    )


def _flow_expressions(case, admittance, v_from, v_to, c_value, s_value):
    pf = case.base_mva * (
        admittance.yff.real * v_from + admittance.yft.real * c_value
        + admittance.yft.imag * s_value
    )
    qf = case.base_mva * (
        -admittance.yff.imag * v_from - admittance.yft.imag * c_value
        + admittance.yft.real * s_value
    )
    pt = case.base_mva * (
        admittance.ytt.real * v_to + admittance.ytf.real * c_value
        - admittance.ytf.imag * s_value
    )
    qt = case.base_mva * (
        -admittance.ytt.imag * v_to - admittance.ytf.imag * c_value
        - admittance.ytf.real * s_value
    )
    return pf, qf, pt, qt


def _add_edge_and_at(
    study,
    bounds,
    branch_idx,
    variables,
    constraints,
    positions,
    *,
    use_edge_minor_cuts: bool = True,
    use_angle_envelopes: bool = True,
    angle_envelope_method: AngleEnvelopeMethod = "kocuk_at",
):
    case = study.network
    branch = case.branches[branch_idx]
    from_idx, to_idx = positions[branch.from_bus], positions[branch.to_bus]
    from_bus, to_bus = case.buses[from_idx], case.buses[to_idx]
    if use_edge_minor_cuts:
        for (
            _m,
            _n,
            f_v,
            f_eta,
            f_delta,
            g_v,
            g_eta,
            g_delta,
        ) in edge_minor_ec_planes(
            (from_bus.vmin**2, from_bus.vmax**2),
            (to_bus.vmin**2, to_bus.vmax**2),
            bounds[f"cij_{branch_idx}"],
            bounds[f"sij_{branch_idx}"],
        ):
            constraints.append(
                f_v + f_eta * variables.c_var[branch_idx]
                + f_delta * variables.s_var[branch_idx]
                >= g_v + g_eta * variables.v_sq[from_idx]
                + g_delta * variables.v_sq[to_idx]
            )
    if (
        not use_angle_envelopes
        or supported_angle_interval(branch) is None
    ):
        return
    theta_difference = variables.theta[from_idx] - variables.theta[to_idx]
    if angle_envelope_method == "chowdhury_cyclic":
        _add_chowdhury_cyclic_envelope(
            constraints,
            theta_difference,
            variables.s_var[branch_idx],
            from_bus,
            to_bus,
            supported_angle_interval(branch),
        )
        return
    for plane in compute_at_planes(bounds[f"cij_{branch_idx}"], bounds[f"sij_{branch_idx}"]):
        affine = (
            plane.gamma + plane.alpha * variables.c_var[branch_idx]
            + plane.beta * variables.s_var[branch_idx]
        )
        constraints.append(
            theta_difference <= affine
            if plane.is_upper
            else theta_difference >= affine
        )


def _add_chowdhury_cyclic_envelope(
    constraints,
    theta_difference,
    sine_product,
    from_bus,
    to_bus,
    angle_interval_deg,
) -> None:
    """Add Chowdhury et al. (2024), equations (16)-(17).

    ``sine_product`` is the lifted quantity
    ``V_i V_j sin(theta_i-theta_j)``.  Explicit bus-angle variables make
    every oriented cycle sum telescope to zero, reproducing equation (15)
    without enumerating cycles.  The paper derives the envelope on the
    symmetric interval ``[-theta_m, theta_m]``; for an asymmetric MATPOWER
    interval we conservatively use its largest absolute endpoint and retain
    the original interval as an explicit domain restriction.
    """
    if angle_interval_deg is None:
        return
    lower_deg, upper_deg = angle_interval_deg
    theta_m = math.radians(max(abs(lower_deg), abs(upper_deg)))
    if not 0.0 < theta_m < math.pi / 2.0:
        raise ValueError(
            "Chowdhury cyclic envelope requires a nonzero angle width below 90 degrees"
        )
    half = 0.5 * theta_m
    cosine_half = math.cos(half)
    tangent_half = math.tan(half)
    lower = math.radians(lower_deg)
    upper = math.radians(upper_deg)
    constraints.extend((
        theta_difference >= lower,
        theta_difference <= upper,
        theta_difference
        >= sine_product
        / (from_bus.vmax * to_bus.vmax * cosine_half)
        - tangent_half
        + half,
        theta_difference
        <= sine_product
        / (from_bus.vmin * to_bus.vmin * cosine_half)
        + tangent_half
        - half,
    ))


def _add_balances(study, variables, constraints, flows) -> None:
    case = study.network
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
        p_flow = sum(flows[idx][0] for idx in outgoing) + sum(
            flows[idx][2] for idx in incoming
        )
        q_flow = sum(flows[idx][1] for idx in outgoing) + sum(
            flows[idx][3] for idx in incoming
        )
        constraints.extend((
            sum(variables.pg[idx] for idx in generators) - bus.pd_mw
            == p_flow + bus.gs_mw_at_1pu * variables.v_sq[bus_idx],
            sum(variables.qg[idx] for idx in generators) - bus.qd_mvar
            == q_flow - bus.bs_mvar_at_1pu * variables.v_sq[bus_idx],
        ))


def _perspective_objective(study, variables, names, variable_name, sense):
    if variable_name is not None:
        if variable_name not in names:
            raise ValueError(f"unknown perspective variable: {variable_name}")
        index = names.index(variable_name)
        x = cp.hstack((variables.v_sq, variables.c_var, variables.s_var))
        sign = 1.0 if sense == "lower" else -1.0
        return sign * x[index], 0.0, sign
    objective, constant, _mode = build_kocuk_objective(
        study.network,
        variables,
        objective_variable=None,
        objective_sense="min",
    )
    return objective, constant, 1.0


def _link_gradient(model: _PerspectiveModel) -> tuple[float, ...]:
    gradient = [
        float(
            np.dot(
                np.asarray(link.lower.dual_value, dtype=float).ravel(),
                link.lower_bounds,
            )
            - np.dot(
                np.asarray(link.upper.dual_value, dtype=float).ravel(),
                link.upper_bounds,
            )
        )
        for link in model.links
    ]
    for link in model.parametric_links:
        dual = float(np.asarray(link.constraint.dual_value, dtype=float).item())
        for index, coefficient in enumerate(link.y_coefficients):
            gradient[index] += dual * coefficient
    return tuple(gradient)


def _center_selector_affine_at_anchor(
    coefficients: Sequence[float],
    constant: float,
    anchor: Sequence[float],
    block_sizes: Sequence[int],
) -> tuple[tuple[float, ...], float]:
    centered: list[float] = []
    centered_constant = float(constant)
    offset = 0
    for size in block_sizes:
        stop = offset + int(size)
        block_coefficients = tuple(float(value) for value in coefficients[offset:stop])
        block_anchor = tuple(float(value) for value in anchor[offset:stop])
        shift = sum(
            coefficient * value
            for coefficient, value in zip(block_coefficients, block_anchor)
        )
        centered.extend(coefficient - shift for coefficient in block_coefficients)
        centered_constant += shift
        offset = stop
    if offset != len(coefficients) or len(anchor) != len(coefficients):
        raise ValueError("selector affine centering width mismatch")
    return tuple(centered), float(centered_constant)
