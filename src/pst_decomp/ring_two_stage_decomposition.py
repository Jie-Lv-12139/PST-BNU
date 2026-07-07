from __future__ import annotations

from dataclasses import dataclass

from .ring_ac_pst import RingACCase, solve_ring_fixed_tap
from .ring_socp_node import ring_ac_lifted_objective
from .ring_spatial_bnb import RingFixedTapSpatialBNBResult, solve_ring_fixed_tap_spatial_bnb


@dataclass(frozen=True)
class RingTapOracleRow:
    tap: int
    status: str
    solver_name: str
    ac_status: str
    lower_bound: float
    upper_bound: float
    master_lower_bound: float
    master_upper_bound: float
    gap: float
    solved_node_count: int
    leaf_count: int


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


def _tap_penalty(case: RingACCase, tap: int) -> float:
    return case.tap_weight * abs(tap)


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
    penalty = _tap_penalty(case, tap)
    return RingTapOracleRow(
        tap=tap,
        status=oracle.status,
        solver_name=oracle.solver_name,
        ac_status=ac_result.status,
        lower_bound=oracle.lower_bound,
        upper_bound=ac_objective,
        master_lower_bound=oracle.lower_bound + penalty,
        master_upper_bound=ac_objective + penalty,
        gap=oracle.gap,
        solved_node_count=oracle.solved_node_count,
        leaf_count=oracle.leaf_count,
    )


def solve_ring_two_stage_pst(
    *,
    case: RingACCase,
    max_nodes_per_tap: int = 12,
    gap_tolerance: float = 1e-3,
) -> RingTwoStagePSTResult:
    oracles: tuple[RingFixedTapSpatialBNBResult, ...] = ()
    rows: tuple[RingTapOracleRow, ...] = ()
    for tap in case.tap_values:
        oracle = solve_ring_fixed_tap_spatial_bnb(
            case,
            tap,
            max_nodes=max_nodes_per_tap,
            gap_tolerance=gap_tolerance,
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
    dual_status = "PASS" if all(any(leaf.node.dual_available for leaf in oracle.leaves) for oracle in oracles) else "PARTIAL"
    status = "PASS" if (
        best.tap != 0
        and zero.ac_status == "converged"
        and zero.master_upper_bound > best.master_upper_bound
        and _pst_on_ring(case)
        and solver_backed
    ) else "FAIL"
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
    )
