from __future__ import annotations

from dataclasses import dataclass

from .ring_ac_pst import RingACCase, solve_ring_fixed_tap
from .ring_socp_node import SOLVED_STATUSES, ring_ac_lifted_objective
from .ring_spatial_bnb import RingFixedTapSpatialBNBResult, solve_ring_fixed_tap_spatial_bnb


@dataclass(frozen=True)
class RingTapOracleRow:
    tap: int
    status: str
    solver_name: str
    ac_status: str
    kocuk_callback_policy_status: str
    cycle_callback_scheduler_status: str
    detected_three_cycle_count: int
    scheduled_three_cycle_count: int
    sdp_cycle_callback_scheduler_status: str
    cycle_sdp_supported_family_status: str
    cycle_sdp_supported_cycle_lengths: tuple[int, ...]
    detected_sdp_cycle_count: int
    scheduled_sdp_cycle_count: int
    kocuk_cycle_family_scheduler_status: str
    kocuk_cycle_topology_scope_status: str
    supported_kocuk_cycle_family_lengths: tuple[int, ...]
    detected_kocuk_cycle_family_count: int
    scheduled_kocuk_cycle_family_count: int
    unsupported_kocuk_cycle_family_count: int
    lower_bound: float
    upper_bound: float
    master_lower_bound: float
    master_upper_bound: float
    gap: float
    solved_node_count: int
    leaf_count: int
    cut_loop_status: str
    cut_loop_solve_count: int
    separated_cut_count: int
    max_final_cut_violation: float
    cycle_mccormick_cut_loop_status: str
    cycle_mccormick_cut_loop_node_count: int
    cycle_mccormick_separated_cut_count: int
    max_final_cycle_mccormick_violation: float
    cycle_sdp_cut_loop_status: str
    cycle_sdp_cut_loop_node_count: int
    cycle_sdp_separated_cut_count: int
    max_final_cycle_sdp_violation: float
    cycle_ms_cut_loop_status: str
    cycle_ms_cut_loop_node_count: int
    cycle_ms_separated_cut_count: int
    max_final_cycle_ms_violation: float
    obbt_status: str
    obbt_node_count: int
    obbt_problem_count: int
    obbt_improved_bound_count: int
    max_obbt_bound_improvement: float
    obbt_dual_improvement_status: str
    obbt_dual_improved_bound_count: int
    max_obbt_dual_bound_improvement: float
    obbt_dual_bound_row_count: int
    max_obbt_bound_dual_abs: float


@dataclass(frozen=True)
class RingTwoStagePSTResult:
    status: str
    best_tap: int | None
    objective_value: float
    zero_tap_objective: float
    zero_tap_feasible: bool
    pst_on_ring: bool
    solver_backed_spatial_bnb: bool
    dual_extraction_status: str
    rows: tuple[RingTapOracleRow, ...]
    oracles: tuple[RingFixedTapSpatialBNBResult, ...]
    branching_certificate_oracle: RingFixedTapSpatialBNBResult | None = None


def _tap_direct_cost(case: RingACCase, tap: int) -> float:
    return 0.0


def _pst_on_ring(case: RingACCase) -> bool:
    if not any(branch.has_pst for branch in case.branches):
        return False
    nodes = {0}
    for branch in case.branches:
        nodes.add(branch.from_bus)
        nodes.add(branch.to_bus)
    return len(nodes) == case.bus_count and case.branch_count >= case.bus_count


def _row(
    case: RingACCase,
    tap: int,
    oracle: RingFixedTapSpatialBNBResult,
) -> RingTapOracleRow:
    ac_result = solve_ring_fixed_tap(case, tap)
    ac_objective = ring_ac_lifted_objective(case, ac_result)
    direct_cost = _tap_direct_cost(case, tap)
    return RingTapOracleRow(
        tap=tap,
        status=oracle.status,
        solver_name=oracle.solver_name,
        ac_status=ac_result.status,
        kocuk_callback_policy_status=oracle.kocuk_callback_policy_status,
        cycle_callback_scheduler_status=oracle.cycle_callback_scheduler_status,
        detected_three_cycle_count=oracle.detected_three_cycle_count,
        scheduled_three_cycle_count=oracle.scheduled_three_cycle_count,
        sdp_cycle_callback_scheduler_status=oracle.sdp_cycle_callback_scheduler_status,
        cycle_sdp_supported_family_status=oracle.cycle_sdp_supported_family_status,
        cycle_sdp_supported_cycle_lengths=oracle.cycle_sdp_supported_cycle_lengths,
        detected_sdp_cycle_count=oracle.detected_sdp_cycle_count,
        scheduled_sdp_cycle_count=oracle.scheduled_sdp_cycle_count,
        kocuk_cycle_family_scheduler_status=(
            oracle.kocuk_cycle_family_scheduler_status
        ),
        kocuk_cycle_topology_scope_status=oracle.kocuk_cycle_topology_scope_status,
        supported_kocuk_cycle_family_lengths=(
            oracle.supported_kocuk_cycle_family_lengths
        ),
        detected_kocuk_cycle_family_count=(
            oracle.detected_kocuk_cycle_family_count
        ),
        scheduled_kocuk_cycle_family_count=(
            oracle.scheduled_kocuk_cycle_family_count
        ),
        unsupported_kocuk_cycle_family_count=(
            oracle.unsupported_kocuk_cycle_family_count
        ),
        lower_bound=oracle.lower_bound,
        upper_bound=ac_objective,
        master_lower_bound=oracle.lower_bound + direct_cost,
        master_upper_bound=ac_objective + direct_cost,
        gap=oracle.gap,
        solved_node_count=oracle.solved_node_count,
        leaf_count=oracle.leaf_count,
        cut_loop_status=oracle.cut_loop_status,
        cut_loop_solve_count=oracle.cut_loop_solve_count,
        separated_cut_count=oracle.separated_cut_count,
        max_final_cut_violation=oracle.max_final_cut_violation,
        cycle_mccormick_cut_loop_status=oracle.cycle_mccormick_cut_loop_status,
        cycle_mccormick_cut_loop_node_count=(
            oracle.cycle_mccormick_cut_loop_node_count
        ),
        cycle_mccormick_separated_cut_count=(
            oracle.cycle_mccormick_separated_cut_count
        ),
        max_final_cycle_mccormick_violation=(
            oracle.max_final_cycle_mccormick_violation
        ),
        cycle_sdp_cut_loop_status=oracle.cycle_sdp_cut_loop_status,
        cycle_sdp_cut_loop_node_count=oracle.cycle_sdp_cut_loop_node_count,
        cycle_sdp_separated_cut_count=oracle.cycle_sdp_separated_cut_count,
        max_final_cycle_sdp_violation=oracle.max_final_cycle_sdp_violation,
        cycle_ms_cut_loop_status=oracle.cycle_ms_cut_loop_status,
        cycle_ms_cut_loop_node_count=oracle.cycle_ms_cut_loop_node_count,
        cycle_ms_separated_cut_count=oracle.cycle_ms_separated_cut_count,
        max_final_cycle_ms_violation=oracle.max_final_cycle_ms_violation,
        obbt_status=oracle.obbt_status,
        obbt_node_count=oracle.obbt_node_count,
        obbt_problem_count=oracle.obbt_problem_count,
        obbt_improved_bound_count=oracle.obbt_improved_bound_count,
        max_obbt_bound_improvement=oracle.max_obbt_bound_improvement,
        obbt_dual_improvement_status=oracle.obbt_dual_improvement_status,
        obbt_dual_improved_bound_count=oracle.obbt_dual_improved_bound_count,
        max_obbt_dual_bound_improvement=oracle.max_obbt_dual_bound_improvement,
        obbt_dual_bound_row_count=oracle.obbt_dual_bound_row_count,
        max_obbt_bound_dual_abs=oracle.max_obbt_bound_dual_abs,
    )


def solve_ring_two_stage_pst(
    *,
    case: RingACCase,
    max_nodes_per_tap: int = 12,
    gap_tolerance: float = 1e-3,
    use_kocuk_callback_policy: bool = False,
    use_obbt_bound_tightening: bool = False,
    use_obbt_dual_improvement: bool = False,
    use_cut_loop: bool = True,
    use_cycle_mccormick_cut_loop: bool = True,
    use_cycle_discretized_mccormick_cut_loop: bool = False,
    use_cycle_sdp_cut_loop: bool = True,
    include_branching_certificate: bool = False,
) -> RingTwoStagePSTResult:
    oracles: tuple[RingFixedTapSpatialBNBResult, ...] = ()
    rows: tuple[RingTapOracleRow, ...] = ()
    for tap in case.tap_values:
        oracle = solve_ring_fixed_tap_spatial_bnb(
            case,
            tap,
            max_nodes=max_nodes_per_tap,
            gap_tolerance=gap_tolerance,
            use_kocuk_callback_policy=use_kocuk_callback_policy,
            use_obbt_bound_tightening=use_obbt_bound_tightening,
            use_obbt_dual_improvement=use_obbt_dual_improvement,
            use_cut_loop=use_cut_loop,
            use_cycle_mccormick_cut_loop=use_cycle_mccormick_cut_loop,
            use_cycle_discretized_mccormick_cut_loop=use_cycle_discretized_mccormick_cut_loop,
            use_cycle_sdp_cut_loop=use_cycle_sdp_cut_loop,
        )
        row = _row(case, tap, oracle)
        oracles = oracles + (oracle,)
        rows = rows + (row,)
    feasible = tuple(row for row in rows if row.ac_status == "converged")
    best = min(feasible, key=lambda item: (item.master_upper_bound, abs(item.tap), item.tap))
    zero = next(row for row in rows if row.tap == 0)
    solver_backed = all(
        row.solver_name in {"GUROBI", "CLARABEL"}
        and (
            row.status == "PASS"
            or row.master_lower_bound >= best.master_upper_bound - gap_tolerance
        )
        for row in rows
    )
    solved_leaves = tuple(
        leaf
        for oracle in oracles
        for leaf in oracle.leaves
        if leaf.node.solver_status in SOLVED_STATUSES
    )
    dual_status = "PASS" if solved_leaves and all(leaf.node.dual_available for leaf in solved_leaves) else "PARTIAL"
    status = "PASS" if (
        best.tap != 0
        and zero.ac_status == "converged"
        and zero.master_upper_bound > best.master_upper_bound
        and _pst_on_ring(case)
        and solver_backed
    ) else "FAIL"
    branching_certificate_oracle = (
        solve_ring_fixed_tap_spatial_bnb(
            case,
            best.tap,
            max_nodes=8,
            gap_tolerance=gap_tolerance,
        )
        if include_branching_certificate
        else None
    )
    return RingTwoStagePSTResult(
        status=status,
        best_tap=best.tap,
        objective_value=best.master_upper_bound,
        zero_tap_objective=zero.master_upper_bound,
        zero_tap_feasible=zero.ac_status == "converged",
        pst_on_ring=_pst_on_ring(case),
        solver_backed_spatial_bnb=solver_backed,
        dual_extraction_status=dual_status,
        rows=rows,
        oracles=oracles,
        branching_certificate_oracle=branching_certificate_oracle,
    )


def _master_certified(result: RingTwoStagePSTResult, row: RingTapOracleRow) -> bool:
    return row.status == "PASS" or row.master_lower_bound + 1e-9 >= result.objective_value


def render_ring_two_stage_pst_report(result: RingTwoStagePSTResult) -> str:
    solver_names = ", ".join(sorted({row.solver_name for row in result.rows}))
    cut_loop_statuses = ", ".join(sorted({row.cut_loop_status for row in result.rows}))
    cycle_cut_loop_statuses = ", ".join(
        sorted({row.cycle_mccormick_cut_loop_status for row in result.rows})
    )
    cycle_sdp_cut_loop_statuses = ", ".join(
        sorted({row.cycle_sdp_cut_loop_status for row in result.rows})
    )
    cycle_sdp_supported_family_statuses = ", ".join(
        sorted({row.cycle_sdp_supported_family_status for row in result.rows})
    )
    cycle_sdp_supported_lengths = ",".join(
        str(length)
        for length in sorted(
            {
                length
                for row in result.rows
                for length in row.cycle_sdp_supported_cycle_lengths
            }
        )
    )
    cycle_ms_cut_loop_statuses = ", ".join(
        sorted({row.cycle_ms_cut_loop_status for row in result.rows})
    )
    obbt_statuses = ", ".join(sorted({row.obbt_status for row in result.rows}))
    kocuk_callback_policy_statuses = ", ".join(
        sorted({row.kocuk_callback_policy_status for row in result.rows})
    )
    cycle_callback_scheduler_statuses = ", ".join(
        sorted({row.cycle_callback_scheduler_status for row in result.rows})
    )
    detected_three_cycle_counts = ", ".join(
        str(count)
        for count in sorted({row.detected_three_cycle_count for row in result.rows})
    )
    scheduled_three_cycle_counts = ", ".join(
        str(count)
        for count in sorted({row.scheduled_three_cycle_count for row in result.rows})
    )
    sdp_cycle_callback_scheduler_statuses = ", ".join(
        sorted({row.sdp_cycle_callback_scheduler_status for row in result.rows})
    )
    detected_sdp_cycle_counts = ", ".join(
        str(count)
        for count in sorted({row.detected_sdp_cycle_count for row in result.rows})
    )
    scheduled_sdp_cycle_counts = ", ".join(
        str(count)
        for count in sorted({row.scheduled_sdp_cycle_count for row in result.rows})
    )
    kocuk_cycle_family_scheduler_statuses = ", ".join(
        sorted({row.kocuk_cycle_family_scheduler_status for row in result.rows})
    )
    kocuk_cycle_topology_scope_statuses = ", ".join(
        sorted({row.kocuk_cycle_topology_scope_status for row in result.rows})
    )
    supported_kocuk_cycle_family_lengths = ", ".join(
        sorted(
            {
                ",".join(
                    str(length)
                    for length in row.supported_kocuk_cycle_family_lengths
                )
                for row in result.rows
            }
        )
    )
    detected_kocuk_cycle_family_counts = ", ".join(
        str(count)
        for count in sorted(
            {row.detected_kocuk_cycle_family_count for row in result.rows}
        )
    )
    scheduled_kocuk_cycle_family_counts = ", ".join(
        str(count)
        for count in sorted(
            {row.scheduled_kocuk_cycle_family_count for row in result.rows}
        )
    )
    unsupported_kocuk_cycle_family_counts = ", ".join(
        str(count)
        for count in sorted(
            {row.unsupported_kocuk_cycle_family_count for row in result.rows}
        )
    )
    obbt_dual_statuses = ", ".join(
        sorted({row.obbt_dual_improvement_status for row in result.rows})
    )
    branching_oracle = result.branching_certificate_oracle
    lines = [
        "# Ring Solver-Backed Spatial BNB PST Validation",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `solver_backed_spatial_bnb_ring_pst_two_stage_ac`",
        "- limitation: `three-bus ring demo; 54-node full closure remains separate`",
        "",
        "## Summary",
        "",
        f"- solver_backed_spatial_bnb: `{result.solver_backed_spatial_bnb}`",
        f"- solver_backend: `{solver_names}`",
        f"- kocuk_callback_policy: `{kocuk_callback_policy_statuses}`",
        f"- three_cycle_callback_scheduler: `{cycle_callback_scheduler_statuses}`",
        f"- detected_three_cycles: `{detected_three_cycle_counts}`",
        f"- scheduled_three_cycles: `{scheduled_three_cycle_counts}`",
        f"- sdp_cycle_callback_scheduler: `{sdp_cycle_callback_scheduler_statuses}`",
        f"- detected_sdp_cycles: `{detected_sdp_cycle_counts}`",
        f"- scheduled_sdp_cycles: `{scheduled_sdp_cycle_counts}`",
        f"- kocuk_cycle_family_scheduler: `{kocuk_cycle_family_scheduler_statuses}`",
        f"- kocuk_cycle_topology_scope: `{kocuk_cycle_topology_scope_statuses}`",
        f"- supported_kocuk_cycle_family_lengths: `{supported_kocuk_cycle_family_lengths}`",
        f"- detected_kocuk_cycle_families: `{detected_kocuk_cycle_family_counts}`",
        f"- scheduled_kocuk_cycle_families: `{scheduled_kocuk_cycle_family_counts}`",
        f"- unsupported_kocuk_cycle_families: `{unsupported_kocuk_cycle_family_counts}`",
        "- kocuk_edge_minor_ec_rows: `TYPE_1_EDGE_MINOR_EC_ROWS_ACTIVE`",
        f"- cycle_mccormick_sep_loop: `{cycle_cut_loop_statuses}`",
        f"- cycle_sdp_sep_loop: `{cycle_sdp_cut_loop_statuses}`",
        f"- cycle_sdp_supported_cycle_family: `{cycle_sdp_supported_family_statuses}`",
        f"- cycle_sdp_supported_cycle_lengths: `{cycle_sdp_supported_lengths}`",
        f"- cycle_ms_sep_loop: `{cycle_ms_cut_loop_statuses}`",
        f"- obbt_bound_tightening: `{obbt_statuses}`",
        f"- obbt_dual_improvement: `{obbt_dual_statuses}`",
        f"- dynamic_at_envelope_cut_loop: `{cut_loop_statuses}`",
        f"- dual_extraction_status: `{result.dual_extraction_status}`",
        f"- master_selection_status: `{result.status}`",
        f"- branching_certificate_status: `{branching_oracle.status if branching_oracle else 'NOT_REQUESTED'}`",
        f"- branching_certificate_solved_nodes: `{branching_oracle.solved_node_count if branching_oracle else 0}`",
        f"- branching_certificate_leaves: `{branching_oracle.leaf_count if branching_oracle else 0}`",
        f"- branching_certificate_gap: `{branching_oracle.gap if branching_oracle else 0.0:.3e}`",
        f"- best_tap: `{result.best_tap}`",
        f"- objective_value: `{result.objective_value:.10f}`",
        f"- zero_tap_objective: `{result.zero_tap_objective:.10f}`",
        f"- zero_tap_feasible: `{result.zero_tap_feasible}`",
        f"- pst_on_ring: `{result.pst_on_ring}`",
        "",
        "## Per-Tap Lower And Upper Bound Trace",
        "",
        "| tap | node_status | solver | master_certified | LB | UB | gap | nodes | leaves | detected_cycles | scheduled_cycles | detected_sdp_cycles | scheduled_sdp_cycles | detected_kocuk_cycle_families | scheduled_kocuk_cycle_families | unsupported_kocuk_cycle_families | obbt_nodes | obbt_problems | obbt_improved_bounds | max_obbt_improvement | obbt_dual_status | obbt_dual_rows | obbt_dual_improved_bounds | max_obbt_dual_improvement | max_obbt_bound_dual_abs | cut_solves | separated_cuts | cycle_sep_nodes | cycle_sep_cuts | cycle_sdp_sep_nodes | cycle_sdp_sep_cuts | cycle_ms_sep_nodes | cycle_ms_sep_cuts | max_final_cut_violation | max_final_cycle_sep_violation | max_final_cycle_sdp_sep_violation | max_final_cycle_ms_sep_violation |",
        "| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in result.rows:
        lines.append(
            f"| {row.tap} | {row.status} | {row.solver_name} | "
            f"{_master_certified(result, row)} | "
            f"{row.master_lower_bound:.10f} | {row.master_upper_bound:.10f} | "
            f"{row.gap:.3e} | {row.solved_node_count} | {row.leaf_count} | "
            f"{row.detected_three_cycle_count} | "
            f"{row.scheduled_three_cycle_count} | "
            f"{row.detected_sdp_cycle_count} | "
            f"{row.scheduled_sdp_cycle_count} | "
            f"{row.detected_kocuk_cycle_family_count} | "
            f"{row.scheduled_kocuk_cycle_family_count} | "
            f"{row.unsupported_kocuk_cycle_family_count} | "
            f"{row.obbt_node_count} | {row.obbt_problem_count} | "
            f"{row.obbt_improved_bound_count} | "
            f"{row.max_obbt_bound_improvement:.3e} | "
            f"{row.obbt_dual_improvement_status} | "
            f"{row.obbt_dual_bound_row_count} | "
            f"{row.obbt_dual_improved_bound_count} | "
            f"{row.max_obbt_dual_bound_improvement:.3e} | "
            f"{row.max_obbt_bound_dual_abs:.3e} | "
            f"{row.cut_loop_solve_count} | {row.separated_cut_count} | "
            f"{row.cycle_mccormick_cut_loop_node_count} | "
            f"{row.cycle_mccormick_separated_cut_count} | "
            f"{row.cycle_sdp_cut_loop_node_count} | "
            f"{row.cycle_sdp_separated_cut_count} | "
            f"{row.cycle_ms_cut_loop_node_count} | "
            f"{row.cycle_ms_separated_cut_count} | "
            f"{row.max_final_cut_violation:.3e} | "
            f"{row.max_final_cycle_mccormick_violation:.3e} | "
            f"{row.max_final_cycle_sdp_violation:.3e} | "
            f"{row.max_final_cycle_ms_violation:.3e} |"
        )
    lines.extend([
        "",
        "## Interpretation",
        "",
        "The first-stage PST tap is finite and discrete. Each fixed tap calls a",
        "second-stage AC feasible solve for the incumbent upper bound and a",
        "solver-backed lifted SOCP spatial branch-and-bound oracle for lower",
        "bounds over `c_ij/s_ij` boxes. Each node includes the Kocuk Type-1",
        "edge-minor EC rows from Proposition 3.5 for the current spatial box,",
        "the Kocuk SEP(M) cycle-McCormick separation problem, and the",
        "Kocuk SEP(S) cycle-SDP separation problem for all detected simple",
        "cycle minors. The callback scheduler detects both the oriented",
        "three-cycle embedding used by SEP(M)/SEP(M,S) and the supported SDP",
        "cycle family used by SEP(S), then records the branch-index/sign map used to",
        "return each separated row to the current SOCP node. When both cycle",
        "separators are active, the node cut callback",
        "is recorded as Kocuk SEP(M,S) because it separates the same point",
        "from both `M_C^D` and `S_C` before re-solving.",
        "When the discretized McCormick cycle option is enabled, the Kocuk",
        "3.4.2 construction bisects selected c/s box dimensions and separates",
        "the current point from `M_C^D = conv(union_d M_C(box_d))` with the",
        "same solver-backed separation problem (36).",
        "When enabled, optimization-based bound tightening solves the Kocuk",
        "3.8 bound subproblems for `c_ij` and `s_ij` before the node SOCP",
        "is solved on the tightened local box.",
        "When enabled, the Kocuk 3.8.2 dual-based OBBT improvement reuses",
        "the same solver-backed subproblem dual rows, separates the `c_ij/s_ij`",
        "box-bound contribution from the remaining dual objective constant,",
        "and reevaluates the target bound with the tightened box. Improvements",
        "below the configured numerical threshold are reported as no improvement",
        "rather than promoted to a mathematical closure claim.",
        "The oracle can use a solver-backed",
        "dynamic cut loop before branching: solve the relaxed node, separate",
        "violated arctangent-envelope rows, cycle-McCormick SEP(M) rows,",
        "and cycle-SDP SEP(S) rows, and re-solve until no callback cut is",
        "violated at the node solution.",
        "Non-incumbent taps are accepted when",
        "their fixed-tap oracle closes or their master lower bound is already",
        "dominated by the incumbent nonzero tap.",
    ])
    return "\n".join(lines) + "\n"
