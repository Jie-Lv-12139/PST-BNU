from __future__ import annotations

import math
import time
from dataclasses import dataclass
from math import inf
from typing import Literal, Sequence

from scipy.optimize import Bounds as ScipyBounds
from scipy.optimize import LinearConstraint, milp

from .luo_mehrotra_decomposition import (
    ScenarioCut,
    ScenarioNodeCut,
    aggregate_scenario_cuts,
    solve_worst_case_distribution,
)
from .matpower_acopf import solve_fixed_tap_acopf
from .matpower_cglp import (
    fixed_selector_region,
    selector_complement_region,
    solve_matpower_local_cglp,
)
from .matpower_kocuk import (
    MatpowerKocukNodeResult,
    SOLVED_STATUSES,
    build_matpower_root_bounds,
    solve_matpower_kocuk_node,
)
from .matpower_network import MatpowerPSTCase
from .matpower_luo_support import (
    network_independent_cost_floor as _network_independent_cost_floor,
    normalise_load_multipliers as _normalise_multipliers,
    normalise_probabilities as _normalise_probabilities,
    relative_optimality_gap as _relative_gap,
    scale_matpower_loads as _scale_loads,
)
from .matpower_perspective import (
    MatpowerPerspectiveOBBTPool,
    MatpowerPerspectiveRootFloor,
    build_matpower_perspective_obbt_pool,
    build_matpower_perspective_root_floor,
)
from .matpower_spatial_bnb import solve_matpower_fixed_tap_spatial_bnb
from .parametric_obbt import ParametricOBBTCut


Method = Literal["B3", "B4", "M"]

@dataclass(frozen=True)
class MatpowerMasterCut:
    coefficients: tuple[float, ...]
    constant: float
    source: str
    selected_tap_vector: tuple[int, ...] | None
    scenario_names: tuple[str, ...]
    probabilities: tuple[float, ...]
    cglp_certificate_count: int
    max_cglp_certificate_residual: float
    raw_dual_row_count: int
    missing_dual_row_count: int

    def value(self, y: Sequence[int | float]) -> float:
        if len(y) != len(self.coefficients):
            raise ValueError("master cut y width mismatch")
        return float(
            self.constant
            + sum(coefficient * float(value) for coefficient, value in zip(self.coefficients, y))
        )


@dataclass(frozen=True)
class MatpowerMasterSolution:
    status: str
    selected_tap_vector: tuple[int, ...]
    y: tuple[int, ...]
    eta: float
    lower_bound: float
    active_cut_count: int
    max_cut_violation: float


@dataclass(frozen=True)
class MatpowerLuoOracle:
    scenario_name: str
    load_multiplier: float
    tap_vector: tuple[int, ...]
    method: str
    lower_bound: float
    upper_bound: float
    spatial_status: str
    spatial_nodes: int
    spatial_branch_count: int
    leaf_count: int
    coverage_status: str
    raw_dual_row_count: int
    missing_dual_row_count: int
    max_dual_objective_gap: float
    obbt_problem_count: int
    cycle_cut_count: int
    edge_minor_cut_count: int
    angle_envelope_count: int
    parametric_obbt_cut_count: int
    ac_balance_residual: float
    ac_limit_violation: float
    leaf_nodes: tuple[MatpowerKocukNodeResult, ...]

@dataclass(frozen=True)
class MatpowerLuoIteration:
    iteration: int
    selected_tap_vector: tuple[int, ...]
    master_lower_bound: float
    incumbent_upper_bound: float
    relative_gap: float
    scenario_lower_bounds: tuple[float, ...]
    scenario_upper_bounds: tuple[float, ...]
    lower_cut_probabilities: tuple[float, ...]
    upper_bound_probabilities: tuple[float, ...]
    generated_cut_source: str


@dataclass(frozen=True)
class MatpowerLuoResult:
    status: str
    method: str
    strict_luo_status: str
    integrated_kocuk_luo_status: str
    best_tap_vector: tuple[int, ...] | None
    lower_bound: float
    upper_bound: float
    absolute_gap: float
    relative_gap: float
    final_master: MatpowerMasterSolution
    master_iteration_count: int
    cglp_cut_count: int
    perspective_master_cut_count: int
    parametric_obbt_cut_count: int
    raw_dual_row_count: int
    missing_dual_row_count: int
    max_cglp_certificate_residual: float
    spatial_node_count: int
    cycle_cut_count: int
    obbt_problem_count: int
    branching_certificate_status: str
    branching_certificate_solved_nodes: int
    scenario_count: int
    final_worst_case_probabilities: tuple[float, ...]
    evaluated_tap_vectors: tuple[tuple[int, ...], ...]
    oracle_policy: str
    active_path_uses_exhaustive_truth: bool
    tap_cost_total: float
    wall_seconds: float
    cuts: tuple[MatpowerMasterCut, ...]
    iterations: tuple[MatpowerLuoIteration, ...]
    oracles: tuple[MatpowerLuoOracle, ...]

@dataclass(frozen=True)
class _ScenarioContext:
    name: str
    load_multiplier: float
    study: MatpowerPSTCase
    floor: float
    perspective: MatpowerPerspectiveRootFloor | None
    pobbt: MatpowerPerspectiveOBBTPool | None

def solve_matpower_luo_decomposition(
    study: MatpowerPSTCase,
    *,
    method: Method = "M",
    scenario_load_multipliers: Sequence[float] = (1.0,),
    nominal_probabilities: Sequence[float] | None = None,
    total_variation_radius: float = 0.0,
    relative_gap_tolerance: float = 1e-4,
    max_iterations: int | None = None,
    max_spatial_nodes: int | None = 255,
    perspective_core_weight: float = 0.9,
    parametric_obbt_variable_names: Sequence[str] | None = None,
) -> MatpowerLuoResult:
    start = time.perf_counter()
    if method not in {"B3", "B4", "M"}:
        raise ValueError("method must be B3, B4, or M")
    if study.tap_cost(study.tap_vectors()[0]) != 0.0:
        raise ValueError("PST tap cost must be exactly zero")
    multipliers = _normalise_multipliers(scenario_load_multipliers)
    nominal = _normalise_probabilities(nominal_probabilities, len(multipliers))
    contexts = _build_scenario_contexts(
        study,
        method,
        multipliers,
        perspective_core_weight,
        parametric_obbt_variable_names,
    )
    global_floor, perspective_cuts = _initial_master_cuts(
        study,
        contexts,
        nominal,
        total_variation_radius,
    )
    cuts = perspective_cuts
    oracles: tuple[MatpowerLuoOracle, ...] = ()
    iterations: tuple[MatpowerLuoIteration, ...] = ()
    evaluated: tuple[tuple[int, ...], ...] = ()
    incumbent_tap: tuple[int, ...] | None = None
    incumbent_upper = inf
    incumbent_probabilities: tuple[float, ...] = nominal
    iteration_limit = max_iterations or study.tap_vector_count + 2

    for iteration in range(1, iteration_limit + 1):
        master = _solve_master(study, cuts, global_floor)
        selected_index = study.tap_vectors().index(master.selected_tap_vector)
        scenario_oracles = tuple(
            _solve_oracle(
                context,
                master.selected_tap_vector,
                method,
                (
                    max_spatial_nodes
                    if master.selected_tap_vector in evaluated
                    else 1
                ),
            )
            for context in contexts
        )
        oracles += scenario_oracles
        scenario_cglp = tuple(
            _build_scenario_cglp_cut(
                oracle,
                selected_index,
                study.tap_vector_count,
                context.floor,
            )
            for context, oracle in zip(contexts, scenario_oracles)
        )
        y_current = master.y
        lower_values = tuple(
            cglp.scenario_cut.value(y_current) for cglp in scenario_cglp
        )
        lower_probabilities = solve_worst_case_distribution(
            lower_values,
            nominal=nominal,
            total_variation_radius=total_variation_radius,
        )
        aggregated = aggregate_scenario_cuts(
            probabilities=lower_probabilities,
            scenario_cuts=tuple(item.scenario_cut for item in scenario_cglp),
        )
        new_cut = MatpowerMasterCut(
            coefficients=aggregated.coefficients,
            constant=aggregated.constant,
            source=f"luo_bnu_cglp_{method.lower()}",
            selected_tap_vector=master.selected_tap_vector,
            scenario_names=aggregated.scenario_names,
            probabilities=aggregated.probabilities,
            cglp_certificate_count=sum(len(item.certificates) for item in scenario_cglp),
            max_cglp_certificate_residual=max(
                (item.max_certificate_residual for item in scenario_cglp),
                default=inf,
            ),
            raw_dual_row_count=sum(oracle.raw_dual_row_count for oracle in scenario_oracles),
            missing_dual_row_count=sum(oracle.missing_dual_row_count for oracle in scenario_oracles),
        )
        cuts += (new_cut,)

        scenario_upper = tuple(oracle.upper_bound for oracle in scenario_oracles)
        upper_probabilities = solve_worst_case_distribution(
            scenario_upper,
            nominal=nominal,
            total_variation_radius=total_variation_radius,
        )
        candidate_upper = sum(
            probability * value
            for probability, value in zip(upper_probabilities, scenario_upper)
        )
        if candidate_upper < incumbent_upper:
            incumbent_upper = candidate_upper
            incumbent_tap = master.selected_tap_vector
            incumbent_probabilities = upper_probabilities
        evaluated += (master.selected_tap_vector,)
        updated_master = _solve_master(study, cuts, global_floor)
        gap = _relative_gap(incumbent_upper, updated_master.lower_bound)
        iterations += (
            MatpowerLuoIteration(
                iteration=iteration,
                selected_tap_vector=master.selected_tap_vector,
                master_lower_bound=updated_master.lower_bound,
                incumbent_upper_bound=incumbent_upper,
                relative_gap=gap,
                scenario_lower_bounds=tuple(oracle.lower_bound for oracle in scenario_oracles),
                scenario_upper_bounds=scenario_upper,
                lower_cut_probabilities=lower_probabilities,
                upper_bound_probabilities=upper_probabilities,
                generated_cut_source=new_cut.source,
            ),
        )
        if gap <= relative_gap_tolerance:
            break

    branching_certificate_status = "NOT_APPLICABLE"
    branching_certificate_solved_nodes = 0
    if method in {"B4", "M"} and incumbent_tap is not None:
        certificate_oracles = tuple(
            _solve_branching_certificate_oracle(
                context,
                incumbent_tap,
                method,
                max_spatial_nodes,
            )
            for context in contexts
        )
        certificate_cglp = tuple(
            _build_scenario_cglp_cut(
                oracle,
                study.tap_vectors().index(incumbent_tap),
                study.tap_vector_count,
                context.floor,
            )
            for context, oracle in zip(contexts, certificate_oracles)
        )
        certificate_y = tuple(
            1 if tap_vector == incumbent_tap else 0
            for tap_vector in study.tap_vectors()
        )
        certificate_values = tuple(
            item.scenario_cut.value(certificate_y)
            for item in certificate_cglp
        )
        certificate_probabilities = solve_worst_case_distribution(
            certificate_values,
            nominal=nominal,
            total_variation_radius=total_variation_radius,
        )
        certificate_aggregate = aggregate_scenario_cuts(
            probabilities=certificate_probabilities,
            scenario_cuts=tuple(item.scenario_cut for item in certificate_cglp),
        )
        cuts += (
            MatpowerMasterCut(
                coefficients=certificate_aggregate.coefficients,
                constant=certificate_aggregate.constant,
                source=f"luo_bnu_cglp_{method.lower()}_spatial_branching_certificate",
                selected_tap_vector=incumbent_tap,
                scenario_names=certificate_aggregate.scenario_names,
                probabilities=certificate_aggregate.probabilities,
                cglp_certificate_count=sum(len(item.certificates) for item in certificate_cglp),
                max_cglp_certificate_residual=max(
                    (item.max_certificate_residual for item in certificate_cglp),
                    default=inf,
                ),
                raw_dual_row_count=sum(oracle.raw_dual_row_count for oracle in certificate_oracles),
                missing_dual_row_count=sum(oracle.missing_dual_row_count for oracle in certificate_oracles),
            ),
        )
        oracles += certificate_oracles
        branching_certificate_solved_nodes = min(
            (oracle.spatial_nodes for oracle in certificate_oracles),
            default=0,
        )
        branching_certificate_status = (
            "PASS"
            if certificate_oracles
            and all(
                oracle.spatial_status == "PASS"
                and oracle.spatial_nodes >= 3
                and oracle.spatial_branch_count >= 1
                and oracle.coverage_status == "PASS"
                for oracle in certificate_oracles
            )
            else "PARTIAL"
        )

    final_master = _solve_master(study, cuts, global_floor)
    lower_bound = final_master.lower_bound
    absolute_gap = max(0.0, incumbent_upper - lower_bound)
    relative_gap = _relative_gap(incumbent_upper, lower_bound)
    strict_luo = _strict_luo_status(cuts, oracles, final_master)
    integrated = _integrated_status(
        method,
        strict_luo,
        oracles,
        branching_certificate_status,
    )
    success = (
        incumbent_tap is not None
        and relative_gap <= relative_gap_tolerance
        and strict_luo == "PASS"
        and (method == "B3" or integrated == "PASS")
    )
    cglp_cuts = tuple(cut for cut in cuts if cut.source.startswith("luo_bnu_cglp"))
    return MatpowerLuoResult(
        status="PASS" if success else "PARTIAL",
        method=method,
        strict_luo_status=strict_luo,
        integrated_kocuk_luo_status=integrated,
        best_tap_vector=incumbent_tap,
        lower_bound=lower_bound,
        upper_bound=incumbent_upper,
        absolute_gap=absolute_gap,
        relative_gap=relative_gap,
        final_master=final_master,
        master_iteration_count=len(iterations),
        cglp_cut_count=len(cglp_cuts),
        perspective_master_cut_count=len(perspective_cuts),
        parametric_obbt_cut_count=sum(
            len(context.pobbt.cuts) if context.pobbt is not None else 0
            for context in contexts
        ),
        raw_dual_row_count=sum(cut.raw_dual_row_count for cut in cglp_cuts),
        missing_dual_row_count=sum(cut.missing_dual_row_count for cut in cglp_cuts),
        max_cglp_certificate_residual=max(
            (cut.max_cglp_certificate_residual for cut in cglp_cuts),
            default=inf,
        ),
        spatial_node_count=sum(oracle.spatial_nodes for oracle in oracles),
        cycle_cut_count=sum(oracle.cycle_cut_count for oracle in oracles),
        obbt_problem_count=sum(oracle.obbt_problem_count for oracle in oracles),
        branching_certificate_status=branching_certificate_status,
        branching_certificate_solved_nodes=branching_certificate_solved_nodes,
        scenario_count=len(contexts),
        final_worst_case_probabilities=incumbent_probabilities,
        evaluated_tap_vectors=evaluated,
        oracle_policy="master_selected_tap_only",
        active_path_uses_exhaustive_truth=False,
        tap_cost_total=0.0,
        wall_seconds=time.perf_counter() - start,
        cuts=cuts,
        iterations=iterations,
        oracles=oracles,
    )


def _build_scenario_contexts(study, method, multipliers, core_weight, variable_names):
    contexts: tuple[_ScenarioContext, ...] = ()
    for index, multiplier in enumerate(multipliers):
        scenario_study = _scale_loads(study, multiplier)
        root_bounds = build_matpower_root_bounds(scenario_study)
        perspective = (
            build_matpower_perspective_root_floor(
                scenario_study,
                bounds=root_bounds,
                core_weight=core_weight,
            )
            if method == "M" else None
        )
        pobbt = (
            build_matpower_perspective_obbt_pool(
                scenario_study,
                bounds=root_bounds,
                core_weight=core_weight,
                variable_names=variable_names,
            )
            if method == "M" else None
        )
        contexts += (
            _ScenarioContext(
                name=f"load_{index}_{multiplier:.6g}",
                load_multiplier=multiplier,
                study=scenario_study,
                floor=(
                    perspective.floor_value
                    if perspective is not None
                    else _network_independent_cost_floor(scenario_study)
                ),
                perspective=perspective,
                pobbt=pobbt,
            ),
        )
    return contexts


def _initial_master_cuts(study, contexts, nominal, radius):
    if not contexts or contexts[0].perspective is None:
        return min(context.floor for context in contexts), ()
    cut_count = len(contexts[0].perspective.cuts)
    cuts: tuple[MatpowerMasterCut, ...] = ()
    for cut_index in range(cut_count):
        scenario_cuts = tuple(
            ScenarioCut(
                scenario=context.name,
                coefficients=context.perspective.cuts[cut_index].coefficients,
                constant=context.perspective.cuts[cut_index].constant,
                leaf_count=1,
                cglp_objective=context.perspective.cuts[cut_index].primal_objective,
                node_ids=(f"perspective_anchor_{cut_index}",),
            )
            for context in contexts
        )
        anchor = contexts[0].perspective.cuts[cut_index].anchor
        values = tuple(cut.value(anchor) for cut in scenario_cuts)
        probabilities = solve_worst_case_distribution(
            values,
            nominal=nominal,
            total_variation_radius=radius,
        )
        aggregate = aggregate_scenario_cuts(
            probabilities=probabilities,
            scenario_cuts=scenario_cuts,
        )
        cuts += (
            MatpowerMasterCut(
                coefficients=aggregate.coefficients,
                constant=aggregate.constant,
                source="perspective_root_dual_cut",
                selected_tap_vector=None,
                scenario_names=aggregate.scenario_names,
                probabilities=aggregate.probabilities,
                cglp_certificate_count=0,
                max_cglp_certificate_residual=0.0,
                raw_dual_row_count=0,
                missing_dual_row_count=0,
            ),
        )
    basis_values = tuple(
        max(cut.value(tuple(1 if idx == tap_idx else 0 for idx in range(study.tap_vector_count))) for cut in cuts)
        for tap_idx in range(study.tap_vector_count)
    )
    return min(basis_values), cuts


def _solve_oracle(context, tap_vector, method, max_spatial_nodes):
    pobbt_cuts: tuple[ParametricOBBTCut, ...] = (
        context.pobbt.cuts if context.pobbt is not None else ()
    )
    root = build_matpower_root_bounds(context.study)
    if method == "B3":
        node = solve_matpower_kocuk_node(
            context.study,
            tap_vector,
            root,
            use_edge_minor_cuts=False,
            use_angle_envelopes=False,
        )
        ac = solve_fixed_tap_acopf(context.study, tap_vector)
        return _oracle_record(
            context,
            tap_vector,
            method,
            node.lower_bound,
            ac.objective,
            "ROOT_SOCP",
            1,
            "PASS",
            (node,),
            0,
            0,
            0,
            0,
            0,
            0,
            ac.max_power_balance_residual_mva,
            ac.max_limit_violation,
        )
    spatial = solve_matpower_fixed_tap_spatial_bnb(
        context.study,
        tap_vector,
        root_bounds=root,
        relative_gap_tolerance=1e-7,
        max_nodes=max_spatial_nodes,
        use_kocuk_callback_policy=True,
        parametric_obbt_cuts=pobbt_cuts,
    )
    dual_leaf_nodes = tuple(
        leaf.node
        for leaf in spatial.leaves
        if leaf.node.solver_status in SOLVED_STATUSES
        and leaf.node.dual_available
        and math.isfinite(leaf.node.dual_objective_value)
    )
    return _oracle_record(
        context,
        tap_vector,
        method,
        spatial.lower_bound,
        spatial.upper_bound,
        spatial.status,
        spatial.solved_nodes,
        spatial.coverage.status,
        dual_leaf_nodes,
        spatial.obbt_problem_count,
        spatial.cycle_cut_count,
        spatial.edge_minor_cut_count,
        spatial.angle_envelope_count,
        spatial.parametric_obbt_cut_count,
        len(spatial.traces),
        spatial.ac_result.max_power_balance_residual_mva,
        spatial.ac_result.max_limit_violation,
    )


def _solve_branching_certificate_oracle(
    context,
    tap_vector,
    method,
    max_spatial_nodes,
):
    pobbt_cuts: tuple[ParametricOBBTCut, ...] = (
        context.pobbt.cuts if context.pobbt is not None else ()
    )
    spatial = solve_matpower_fixed_tap_spatial_bnb(
        context.study,
        tap_vector,
        root_bounds=build_matpower_root_bounds(context.study),
        relative_gap_tolerance=1e-6,
        angle_tolerance=1e-12,
        max_nodes=max(3, max_spatial_nodes or 3),
        min_solved_nodes=3,
        use_kocuk_callback_policy=True,
        parametric_obbt_cuts=pobbt_cuts,
    )
    dual_leaf_nodes = tuple(
        leaf.node
        for leaf in spatial.leaves
        if leaf.node.solver_status in SOLVED_STATUSES
        and leaf.node.dual_available
        and math.isfinite(leaf.node.dual_objective_value)
    )
    return _oracle_record(
        context,
        tap_vector,
        method,
        spatial.lower_bound,
        spatial.upper_bound,
        spatial.status,
        spatial.solved_nodes,
        spatial.coverage.status,
        dual_leaf_nodes,
        spatial.obbt_problem_count,
        spatial.cycle_cut_count,
        spatial.edge_minor_cut_count,
        spatial.angle_envelope_count,
        spatial.parametric_obbt_cut_count,
        len(spatial.traces),
        spatial.ac_result.max_power_balance_residual_mva,
        spatial.ac_result.max_limit_violation,
    )


def _oracle_record(
    context,
    tap_vector,
    method,
    lower,
    upper,
    status,
    nodes,
    coverage,
    leaf_nodes,
    obbt_count,
    cycle_count,
    edge_count,
    angle_count,
    pobbt_count,
    spatial_branch_count,
    ac_balance_residual,
    ac_limit_violation,
):
    return MatpowerLuoOracle(
        scenario_name=context.name,
        load_multiplier=context.load_multiplier,
        tap_vector=tuple(tap_vector),
        method=method,
        lower_bound=lower,
        upper_bound=upper,
        spatial_status=status,
        spatial_nodes=nodes,
        spatial_branch_count=spatial_branch_count,
        leaf_count=len(leaf_nodes),
        coverage_status=coverage,
        raw_dual_row_count=sum(node.constraint_inventory_count for node in leaf_nodes),
        missing_dual_row_count=sum(node.missing_dual_constraint_count for node in leaf_nodes),
        max_dual_objective_gap=max((node.dual_objective_gap for node in leaf_nodes), default=inf),
        obbt_problem_count=obbt_count,
        cycle_cut_count=cycle_count,
        edge_minor_cut_count=edge_count,
        angle_envelope_count=angle_count,
        parametric_obbt_cut_count=pobbt_count,
        ac_balance_residual=ac_balance_residual,
        ac_limit_violation=ac_limit_violation,
        leaf_nodes=leaf_nodes,
    )


def _build_scenario_cglp_cut(oracle, selected_index, width, floor):
    zero = tuple(0.0 for _ in range(width))
    node_cuts = tuple(
        ScenarioNodeCut(
            leaf_id=f"{oracle.scenario_name}_leaf_{index}",
            coefficients=zero,
            constant=node.dual_objective_value - node.dual_objective_gap - 1e-5,
        )
        for index, node in enumerate(oracle.leaf_nodes)
    ) + (
        ScenarioNodeCut(
            leaf_id=f"{oracle.scenario_name}_unvisited_tap_floor",
            coefficients=zero,
            constant=floor,
        ),
    )
    regions = tuple(
        fixed_selector_region(width, selected_index)
        for _node in oracle.leaf_nodes
    ) + (selector_complement_region(width, selected_index),)
    y = tuple(1 if idx == selected_index else 0 for idx in range(width))
    return solve_matpower_local_cglp(
        scenario=oracle.scenario_name,
        y_current=y,
        node_cuts=node_cuts,
        node_regions=regions,
    )


def _solve_master(study, cuts, global_floor):
    tap_vectors = study.tap_vectors()
    width = len(tap_vectors) + 1
    objective = [0.0] * len(tap_vectors) + [1.0]
    rows = [[1.0] * len(tap_vectors) + [0.0]]
    lower = [1.0]
    upper = [1.0]
    for cut in cuts:
        rows.append([-value for value in cut.coefficients] + [1.0])
        lower.append(cut.constant)
        upper.append(inf)
    bounds = ScipyBounds(
        [0.0] * len(tap_vectors) + [global_floor],
        [1.0] * len(tap_vectors) + [inf],
    )
    result = milp(
        c=objective,
        integrality=[1] * len(tap_vectors) + [0],
        bounds=bounds,
        constraints=LinearConstraint(rows, lower, upper),
        options={"disp": False},
    )
    if not result.success or result.x is None:
        return MatpowerMasterSolution("infeasible", tap_vectors[0], tuple(0 for _ in tap_vectors), inf, inf, 0, inf)
    primary = float(result.fun)
    tie_objective = [
        1000.0 * sum(abs(value) for value in tap_vector)
        + sum((index + 1) * value for index, value in enumerate(tap_vector))
        for tap_vector in tap_vectors
    ] + [0.0]
    tie_rows = rows + [objective]
    tie_result = milp(
        c=tie_objective,
        integrality=[1] * len(tap_vectors) + [0],
        bounds=bounds,
        constraints=LinearConstraint(tie_rows, lower + [-inf], upper + [primary + 1e-7]),
        options={"disp": False},
    )
    values = tie_result.x if tie_result.success and tie_result.x is not None else result.x
    selected = max(range(len(tap_vectors)), key=lambda idx: values[idx])
    y = tuple(1 if idx == selected else 0 for idx in range(len(tap_vectors)))
    eta = max(global_floor, max((cut.value(y) for cut in cuts), default=global_floor))
    slacks = tuple(eta - cut.value(y) for cut in cuts)
    return MatpowerMasterSolution(
        status="optimal",
        selected_tap_vector=tap_vectors[selected],
        y=y,
        eta=eta,
        lower_bound=eta,
        active_cut_count=sum(abs(slack) <= 1e-7 for slack in slacks),
        max_cut_violation=max((max(0.0, -slack) for slack in slacks), default=0.0),
    )


def _strict_luo_status(cuts, oracles, final_master):
    cglp = tuple(cut for cut in cuts if cut.source.startswith("luo_bnu_cglp"))
    if not cglp or final_master.status != "optimal" or final_master.max_cut_violation > 1e-7:
        return "PARTIAL"
    if any(cut.cglp_certificate_count <= 0 for cut in cglp):
        return "PARTIAL"
    if max(cut.max_cglp_certificate_residual for cut in cglp) > 1e-7:
        return "PARTIAL"
    if any(cut.missing_dual_row_count != 0 for cut in cglp):
        return "PARTIAL"
    if any(oracle.coverage_status != "PASS" for oracle in oracles):
        return "PARTIAL"
    if any(oracle.raw_dual_row_count <= 0 or oracle.missing_dual_row_count != 0 for oracle in oracles):
        return "PARTIAL"
    return "PASS"


def _integrated_status(method, strict_luo, oracles, branching_certificate_status):
    if method == "B3":
        return "NOT_APPLICABLE"
    if strict_luo != "PASS" or not oracles:
        return "PARTIAL"
    if branching_certificate_status != "PASS":
        return "PARTIAL"
    if sum(oracle.cycle_cut_count for oracle in oracles) <= 0:
        return "PARTIAL"
    if sum(oracle.obbt_problem_count for oracle in oracles) <= 0:
        return "PARTIAL"
    if sum(oracle.edge_minor_cut_count for oracle in oracles) <= 0:
        return "PARTIAL"
    if sum(oracle.angle_envelope_count for oracle in oracles) <= 0:
        return "PARTIAL"
    if method == "M" and any(oracle.parametric_obbt_cut_count <= 0 for oracle in oracles):
        return "PARTIAL"
    return "PASS"
