from __future__ import annotations

import math
import time
from dataclasses import asdict, dataclass, replace
from typing import Sequence

from .matpower_acopf import MatpowerACOPFResult
from .matpower_network import MatpowerPSTCase


FEASIBLE_INCUMBENT_STATUSES = frozenset({
    "OPTIMAL",
    "TIME_LIMIT_WITH_SOLUTION",
    "SUBOPTIMAL_WITH_SOLUTION",
})
BOUND_CERTIFYING_STATUSES = FEASIBLE_INCUMBENT_STATUSES | frozenset({
    "INFEASIBLE",
    "GUROBI_STATUS_9",
})


@dataclass(frozen=True)
class PGLibACTapAuditRow:
    tap_vector: tuple[int, ...]
    solver_status: str
    physical_status: str
    upper_bound: float
    lower_bound: float
    gap_percent: float
    runtime_seconds: float
    ac_balance_residual: float
    max_limit_violation: float

    def to_record(self) -> dict[str, object]:
        record = asdict(self)
        record["tap_vector"] = list(self.tap_vector)
        return {
            key: value if not isinstance(value, float) or math.isfinite(value) else None
            for key, value in record.items()
        }


@dataclass(frozen=True)
class PGLibACTruthAudit:
    status: str
    best_feasible_tap_vector: tuple[int, ...] | None
    certified_truth_tap_vector: tuple[int, ...] | None
    certified_truth_objective: float | None
    upper_bound: float
    lower_bound: float
    relative_gap: float
    gap_percent: float
    global_gap_tolerance: float
    physical_tolerance: float
    wall_seconds: float
    termination_reason: str
    tap_rows: tuple[PGLibACTapAuditRow, ...]
    results: tuple[MatpowerACOPFResult, ...] = ()

    def to_record(self) -> dict[str, object]:
        return {
            "status": self.status,
            "best_feasible_tap_vector": (
                list(self.best_feasible_tap_vector)
                if self.best_feasible_tap_vector is not None
                else None
            ),
            "certified_truth_tap_vector": (
                list(self.certified_truth_tap_vector)
                if self.certified_truth_tap_vector is not None
                else None
            ),
            "certified_truth_objective": self.certified_truth_objective,
            "upper_bound": _finite_or_none(self.upper_bound),
            "lower_bound": _finite_or_none(self.lower_bound),
            "relative_gap": _finite_or_none(self.relative_gap),
            "gap_percent": _finite_or_none(self.gap_percent),
            "global_gap_tolerance": self.global_gap_tolerance,
            "physical_tolerance": self.physical_tolerance,
            "wall_seconds": self.wall_seconds,
            "termination_reason": self.termination_reason,
            "tap_rows": [row.to_record() for row in self.tap_rows],
        }


def build_pglib_ac_truth_audit(
    results: Sequence[MatpowerACOPFResult],
    *,
    global_gap_tolerance: float = 1e-6,
    physical_tolerance: float = 1e-6,
) -> PGLibACTruthAudit:
    if global_gap_tolerance < 0.0 or physical_tolerance < 0.0:
        raise ValueError("truth-audit tolerances must be nonnegative")
    solved = tuple(results)
    if not solved:
        raise ValueError("truth audit requires at least one tap result")
    tap_vectors = tuple(tuple(result.tap_vector) for result in solved)
    if len(frozenset(tap_vectors)) != len(tap_vectors):
        raise ValueError("truth audit tap vectors must be unique")

    tap_rows = tuple(
        _tap_audit_row(result, physical_tolerance) for result in solved
    )
    feasible_results = tuple(
        result
        for result, row in zip(solved, tap_rows)
        if row.physical_status == "PASS"
    )
    best = min(feasible_results, key=lambda result: result.objective, default=None)
    complete_coverage = all(_has_valid_domain_bound(row) for row in tap_rows)
    finite_domain_lowers = tuple(
        row.lower_bound
        for row in tap_rows
        if row.solver_status != "INFEASIBLE" and math.isfinite(row.lower_bound)
    )
    lower_bound = (
        min(finite_domain_lowers)
        if complete_coverage and finite_domain_lowers
        else float("-inf")
    )
    upper_bound = best.objective if best is not None else float("inf")
    relative_gap = _relative_gap(upper_bound, lower_bound)
    passed = (
        best is not None
        and complete_coverage
        and relative_gap <= global_gap_tolerance
    )
    termination_reason = (
        "global_gap_tolerance"
        if passed
        else "incomplete_tap_coverage"
        if not complete_coverage
        else "no_feasible_incumbent"
        if best is None
        else "global_gap_open"
    )
    return PGLibACTruthAudit(
        status="PASS" if passed else "PARTIAL",
        best_feasible_tap_vector=(tuple(best.tap_vector) if best is not None else None),
        certified_truth_tap_vector=(tuple(best.tap_vector) if passed else None),
        certified_truth_objective=(float(best.objective) if passed else None),
        upper_bound=float(upper_bound),
        lower_bound=float(lower_bound),
        relative_gap=float(relative_gap),
        gap_percent=100.0 * float(relative_gap),
        global_gap_tolerance=float(global_gap_tolerance),
        physical_tolerance=float(physical_tolerance),
        wall_seconds=sum(float(result.runtime_seconds) for result in solved),
        termination_reason=termination_reason,
        tap_rows=tap_rows,
        results=solved,
    )


def run_pglib_ac_truth_audit(
    study: MatpowerPSTCase,
    *,
    time_limit_seconds: float = 300.0,
    global_gap_tolerance: float = 1e-6,
    physical_tolerance: float = 1e-6,
    solve_ac=None,
) -> PGLibACTruthAudit:
    if time_limit_seconds <= 0.0:
        raise ValueError("truth-audit AC time limit must be positive")
    if solve_ac is None:
        from .matpower_acopf import solve_fixed_tap_acopf

        solve_ac = solve_fixed_tap_acopf
    start = time.perf_counter()
    results = tuple(
        solve_ac(study, taps, time_limit_seconds=time_limit_seconds)
        for taps in study.tap_vectors()
    )
    audit = build_pglib_ac_truth_audit(
        results,
        global_gap_tolerance=global_gap_tolerance,
        physical_tolerance=physical_tolerance,
    )
    return replace(audit, wall_seconds=time.perf_counter() - start)


def render_pglib_ac_truth_audit(audit: PGLibACTruthAudit) -> tuple[str, ...]:
    lines = (
        "## B1 Tap Truth Audit",
        "",
        f"- status: `{audit.status}`",
        f"- best feasible tap: `{audit.best_feasible_tap_vector}`",
        f"- certified truth tap: `{audit.certified_truth_tap_vector}`",
        f"- global LB: `{audit.lower_bound}`",
        f"- global UB: `{audit.upper_bound}`",
        f"- global gap (%): `{audit.gap_percent}`",
        f"- global gap tolerance: `{audit.global_gap_tolerance}`",
        f"- physical tolerance: `{audit.physical_tolerance}`",
        f"- termination: `{audit.termination_reason}`",
        "",
        "| Tap | Solver status | Physical status | UB | LB | Gap (%) | AC residual | Limit violation | Time (s) |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    )
    rows = tuple(
        f"| {row.tap_vector} | {row.solver_status} | {row.physical_status} | "
        f"{row.upper_bound:.6f} | {row.lower_bound:.6f} | {row.gap_percent:.6f} | "
        f"{row.ac_balance_residual:.3e} | {row.max_limit_violation:.3e} | "
        f"{row.runtime_seconds:.3f} |"
        for row in audit.tap_rows
    )
    return lines + rows + ("",)


def pglib_truth_audit_comparator_values(
    audit: PGLibACTruthAudit,
) -> tuple[MatpowerACOPFResult, dict[str, object]]:
    best = next(
        (
            result
            for result in audit.results
            if tuple(result.tap_vector) == audit.best_feasible_tap_vector
        ),
        min(audit.results, key=lambda result: result.objective),
    )
    return best, {
        "status": audit.status,
        "lower_bound": audit.lower_bound,
        "upper_bound": audit.upper_bound,
        "objective": audit.upper_bound,
        "gap_percent": audit.gap_percent,
        "tap_vector": audit.best_feasible_tap_vector or tuple(best.tap_vector),
        "termination_reason": audit.termination_reason,
    }


def _tap_audit_row(result, physical_tolerance: float) -> PGLibACTapAuditRow:
    has_incumbent = (
        result.status in FEASIBLE_INCUMBENT_STATUSES
        and math.isfinite(result.objective)
    )
    physically_feasible = (
        has_incumbent
        and math.isfinite(result.max_power_balance_residual_mva)
        and math.isfinite(result.max_limit_violation)
        and result.max_power_balance_residual_mva <= physical_tolerance
        and result.max_limit_violation <= physical_tolerance
    )
    physical_status = (
        "PASS"
        if physically_feasible
        else "PHYSICAL_AUDIT_FAILED"
        if has_incumbent
        else "NO_FEASIBLE_INCUMBENT"
    )
    relative_gap = _relative_gap(result.objective, result.lower_bound)
    return PGLibACTapAuditRow(
        tap_vector=tuple(result.tap_vector),
        solver_status=str(result.status),
        physical_status=physical_status,
        upper_bound=float(result.objective),
        lower_bound=float(result.lower_bound),
        gap_percent=100.0 * relative_gap,
        runtime_seconds=float(result.runtime_seconds),
        ac_balance_residual=float(result.max_power_balance_residual_mva),
        max_limit_violation=float(result.max_limit_violation),
    )


def _has_valid_domain_bound(row: PGLibACTapAuditRow) -> bool:
    return (
        row.solver_status == "INFEASIBLE"
        or row.solver_status in BOUND_CERTIFYING_STATUSES
        and math.isfinite(row.lower_bound)
    )


def _relative_gap(upper_bound: float, lower_bound: float) -> float:
    if not math.isfinite(upper_bound) or not math.isfinite(lower_bound):
        return float("inf")
    return max(0.0, upper_bound - lower_bound) / max(abs(upper_bound), 1.0)


def _finite_or_none(value: float) -> float | None:
    return float(value) if math.isfinite(value) else None
