from __future__ import annotations

import math
import time
from dataclasses import asdict, dataclass, replace
from typing import Sequence

from .matpower_acopf import MatpowerACOPFResult, MatpowerACOPFSolveOptions
from .matpower_network import MatpowerPSTCase


FEASIBLE_INCUMBENT_STATUSES = frozenset({
    "OPTIMAL",
    "TIME_LIMIT_WITH_SOLUTION",
    "SUBOPTIMAL_WITH_SOLUTION",
    "BOUND_TARGET_REACHED_WITH_SOLUTION",
})
BOUND_CERTIFYING_STATUSES = FEASIBLE_INCUMBENT_STATUSES | frozenset({
    "INFEASIBLE",
    "GUROBI_STATUS_9",
    "BOUND_TARGET_REACHED_NO_SOLUTION",
    "CUTOFF_PROVEN_NO_BETTER_SOLUTION",
    "OBJECTIVE_CEILING_SET_INFEASIBLE",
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
class PGLibTapLowerBoundCertificate:
    tap_vector: tuple[int, ...]
    source: str
    solver_status: str
    raw_lower_bound: float
    safety_margin: float
    certified_lower_bound: float
    runtime_seconds: float
    dual_gap: float
    max_constraint_violation: float
    solve_count: int
    cycle_mccormick_cut_count: int
    cycle_discretized_mccormick_cut_count: int
    cycle_sdp_cut_count: int
    min_cycle_sdp_eigenvalue: float

    def __post_init__(self) -> None:
        if not self.tap_vector or any(
            not isinstance(value, int) or isinstance(value, bool)
            for value in self.tap_vector
        ):
            raise ValueError("bound certificate tap vector must contain integers")
        if not self.source or not self.solver_status:
            raise ValueError("bound certificate provenance must be nonempty")
        numeric = (
            self.raw_lower_bound,
            self.safety_margin,
            self.certified_lower_bound,
            self.runtime_seconds,
            self.dual_gap,
            self.max_constraint_violation,
        )
        if any(not math.isfinite(value) for value in numeric):
            raise ValueError("bound certificate values must be finite")
        if any(
            value < 0.0
            for value in (
                self.safety_margin,
                self.runtime_seconds,
                self.dual_gap,
                self.max_constraint_violation,
            )
        ):
            raise ValueError("bound certificate tolerances must be nonnegative")
        counts = (
            self.solve_count,
            self.cycle_mccormick_cut_count,
            self.cycle_discretized_mccormick_cut_count,
            self.cycle_sdp_cut_count,
        )
        if any(
            not isinstance(value, int) or isinstance(value, bool) or value < 0
            for value in counts
        ):
            raise ValueError("bound certificate counts must be nonnegative integers")
        if (
            math.isnan(self.min_cycle_sdp_eigenvalue)
            or self.min_cycle_sdp_eigenvalue < 0.0
        ):
            raise ValueError("bound certificate cycle SDP matrix must be PSD")
        expected = self.raw_lower_bound - self.safety_margin
        if abs(self.certified_lower_bound - expected) > 1e-9:
            raise ValueError("certified lower bound must include the safety margin")

    def to_record(self) -> dict[str, object]:
        record = asdict(self)
        record["tap_vector"] = list(self.tap_vector)
        return record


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
    tap_separation_tolerance: float = 1e-6

    @property
    def coverage_status(self) -> str:
        return (
            "COMPLETE"
            if all(_has_valid_domain_bound(row) for row in self.tap_rows)
            else "INCOMPLETE"
        )

    @property
    def objective_gap_closed(self) -> bool:
        return (
            self.best_feasible_tap_vector is not None
            and self.coverage_status == "COMPLETE"
            and self.relative_gap <= self.global_gap_tolerance
        )

    @property
    def surviving_tap_vectors(self) -> tuple[tuple[int, ...], ...]:
        if self.best_feasible_tap_vector is None or not math.isfinite(self.upper_bound):
            return tuple(row.tap_vector for row in self.tap_rows)
        cutoff = self.upper_bound + self.tap_separation_tolerance
        return tuple(
            row.tap_vector
            for row in self.tap_rows
            if row.tap_vector == self.best_feasible_tap_vector
            or not _has_valid_domain_bound(row)
            or row.solver_status != "INFEASIBLE"
            and row.lower_bound <= cutoff
        )

    @property
    def eliminated_tap_vectors(self) -> tuple[tuple[int, ...], ...]:
        surviving = frozenset(self.surviving_tap_vectors)
        return tuple(
            row.tap_vector for row in self.tap_rows if row.tap_vector not in surviving
        )

    @property
    def tap_identity_certified(self) -> bool:
        return (
            self.best_feasible_tap_vector is not None
            and self.coverage_status == "COMPLETE"
            and self.surviving_tap_vectors == (self.best_feasible_tap_vector,)
        )

    @property
    def winner_dominance_margin(self) -> float | None:
        if self.best_feasible_tap_vector is None or self.coverage_status != "COMPLETE":
            return None
        rival_bounds = tuple(
            row.lower_bound
            for row in self.tap_rows
            if row.tap_vector != self.best_feasible_tap_vector
            and row.solver_status != "INFEASIBLE"
        )
        return min(rival_bounds) - self.upper_bound if rival_bounds else math.inf

    @property
    def winner_self_gap(self) -> float | None:
        winner = next(
            (
                row
                for row in self.tap_rows
                if row.tap_vector == self.best_feasible_tap_vector
            ),
            None,
        )
        if winner is None or not math.isfinite(winner.lower_bound):
            return None
        return max(0.0, self.upper_bound - winner.lower_bound)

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
            "tap_separation_tolerance": self.tap_separation_tolerance,
            "coverage_status": self.coverage_status,
            "objective_gap_closed": self.objective_gap_closed,
            "tap_identity_certified": self.tap_identity_certified,
            "surviving_tap_vectors": [
                list(tap) for tap in self.surviving_tap_vectors
            ],
            "eliminated_tap_vectors": [
                list(tap) for tap in self.eliminated_tap_vectors
            ],
            "winner_dominance_margin": _finite_or_none(
                self.winner_dominance_margin
            ),
            "winner_self_gap": _finite_or_none(self.winner_self_gap),
            "wall_seconds": self.wall_seconds,
            "termination_reason": self.termination_reason,
            "tap_rows": [row.to_record() for row in self.tap_rows],
        }


def build_kocuk_root_native_bound_certificate(
    cut_loop_result,
    *,
    runtime_seconds: float,
    safety_margin: float = 0.0,
    bound_consistency_tolerance: float = 1e-4,
) -> PGLibTapLowerBoundCertificate:
    tolerances = (
        runtime_seconds,
        safety_margin,
        bound_consistency_tolerance,
    )
    if any(not math.isfinite(value) or value < 0.0 for value in tolerances):
        raise ValueError("Kocuk certificate tolerances must be nonnegative")
    node = cut_loop_result.node
    if node.objective_mode != "generation_cost":
        raise ValueError("Kocuk certificate requires the generation-cost objective")
    if (
        node.solver_name != "GUROBI"
        or node.solver_status != "optimal"
        or node.native_solver_status_code != 2
        or not node.native_bound_available
    ):
        raise ValueError("Kocuk certificate requires a native Gurobi objective bound")
    if not math.isfinite(node.native_lower_bound):
        raise ValueError("Kocuk certificate native lower bound must be finite")
    if (
        node.native_lower_bound
        > node.primal_objective_value + bound_consistency_tolerance
    ):
        raise ValueError("Kocuk native bound exceeds the relaxation incumbent")
    if cut_loop_result.min_cycle_sdp_eigenvalue < 0.0:
        raise ValueError("Kocuk certificate requires PSD-valid cycle cuts")
    if (
        cut_loop_result.cycle_mccormick_cut_count != 0
        or cut_loop_result.cycle_discretized_mccormick_cut_count != 0
    ):
        raise ValueError(
            "Kocuk truth certificate excludes uncertified McCormick cuts"
        )
    return PGLibTapLowerBoundCertificate(
        tap_vector=tuple(node.tap_vector),
        source="KOCUK_ROOT_CUT_LOOP_GUROBI_OBJBOUND",
        solver_status=str(node.solver_status),
        raw_lower_bound=float(node.native_lower_bound),
        safety_margin=float(safety_margin),
        certified_lower_bound=float(node.native_lower_bound - safety_margin),
        runtime_seconds=float(runtime_seconds),
        dual_gap=float(node.dual_objective_gap),
        max_constraint_violation=float(node.max_constraint_violation),
        solve_count=int(cut_loop_result.solve_count),
        cycle_mccormick_cut_count=int(cut_loop_result.cycle_mccormick_cut_count),
        cycle_discretized_mccormick_cut_count=int(
            cut_loop_result.cycle_discretized_mccormick_cut_count
        ),
        cycle_sdp_cut_count=int(cut_loop_result.cycle_sdp_cut_count),
        min_cycle_sdp_eigenvalue=float(
            cut_loop_result.min_cycle_sdp_eigenvalue
        ),
    )


def build_kocuk_spatial_bound_certificate(
    spatial_result,
    *,
    runtime_seconds: float,
    safety_margin: float = 0.0,
) -> PGLibTapLowerBoundCertificate:
    if any(
        not math.isfinite(value) or value < 0.0
        for value in (runtime_seconds, safety_margin)
    ):
        raise ValueError("Kocuk spatial certificate values must be nonnegative")
    if spatial_result.coverage.status != "PASS":
        raise ValueError("Kocuk spatial certificate requires complete box coverage")
    if not math.isfinite(spatial_result.lower_bound):
        raise ValueError("Kocuk spatial certificate lower bound must be finite")
    for leaf in spatial_result.leaves:
        node = leaf.node
        if node.solver_name != "GUROBI":
            raise ValueError("Kocuk spatial certificate requires Gurobi leaves")
        if node.solver_status == "infeasible":
            if node.native_solver_status_code != 3:
                raise ValueError("Kocuk infeasible leaf lacks a Gurobi proof")
            continue
        if (
            node.solver_status != "optimal"
            or node.native_solver_status_code != 2
            or not node.native_bound_available
        ):
            raise ValueError(
                "Kocuk spatial certificate requires native bounds on all leaves"
            )
    if spatial_result.min_cycle_sdp_eigenvalue < 0.0:
        raise ValueError("Kocuk spatial certificate requires PSD-valid cycle cuts")
    if (
        spatial_result.cycle_mccormick_cut_count != 0
        or spatial_result.cycle_discretized_mccormick_cut_count != 0
    ):
        raise ValueError(
            "Kocuk truth certificate excludes uncertified McCormick cuts"
        )
    finite_dual_gaps = tuple(
        leaf.node.dual_objective_gap
        for leaf in spatial_result.leaves
        if math.isfinite(leaf.node.dual_objective_gap)
    )
    finite_violations = tuple(
        leaf.node.max_constraint_violation
        for leaf in spatial_result.leaves
        if math.isfinite(leaf.node.max_constraint_violation)
    )
    return PGLibTapLowerBoundCertificate(
        tap_vector=tuple(spatial_result.tap_vector),
        source="KOCUK_SPATIAL_BNB_GUROBI_OBJBOUND",
        solver_status=str(spatial_result.status),
        raw_lower_bound=float(spatial_result.lower_bound),
        safety_margin=float(safety_margin),
        certified_lower_bound=float(spatial_result.lower_bound - safety_margin),
        runtime_seconds=float(runtime_seconds),
        dual_gap=max(finite_dual_gaps, default=0.0),
        max_constraint_violation=max(finite_violations, default=0.0),
        solve_count=int(spatial_result.solved_nodes),
        cycle_mccormick_cut_count=int(
            spatial_result.cycle_mccormick_cut_count
        ),
        cycle_discretized_mccormick_cut_count=int(
            spatial_result.cycle_discretized_mccormick_cut_count
        ),
        cycle_sdp_cut_count=int(spatial_result.cycle_sdp_cut_count),
        min_cycle_sdp_eigenvalue=float(
            spatial_result.min_cycle_sdp_eigenvalue
        ),
    )


def apply_pglib_tap_bound_certificates(
    results: Sequence[MatpowerACOPFResult],
    certificates: Sequence[PGLibTapLowerBoundCertificate],
) -> tuple[MatpowerACOPFResult, ...]:
    solved = tuple(results)
    tap_vectors = tuple(tuple(result.tap_vector) for result in solved)
    if len(frozenset(tap_vectors)) != len(tap_vectors):
        raise ValueError("AC evidence tap vectors must be unique")
    known = frozenset(tap_vectors)
    certified = tuple(certificates)
    unknown = tuple(
        certificate.tap_vector
        for certificate in certified
        if certificate.tap_vector not in known
    )
    if unknown:
        raise ValueError(f"bound certificate tap vector is outside AC evidence: {unknown}")

    refined: tuple[MatpowerACOPFResult, ...] = ()
    for result in solved:
        matching = tuple(
            certificate
            for certificate in certified
            if certificate.tap_vector == tuple(result.tap_vector)
        )
        if not matching:
            refined += (result,)
            continue
        certificate_bound = max(
            certificate.certified_lower_bound for certificate in matching
        )
        if (
            math.isfinite(result.objective)
            and certificate_bound > result.objective + 1e-4
        ):
            raise ValueError("certified lower bound exceeds the AC incumbent")
        lower_bound = max(float(result.lower_bound), certificate_bound)
        refined += (
            replace(
                result,
                lower_bound=lower_bound,
                relative_gap=_relative_gap(float(result.objective), lower_bound),
                runtime_seconds=float(result.runtime_seconds)
                + sum(certificate.runtime_seconds for certificate in matching),
            ),
        )
    return refined


def build_pglib_ac_truth_audit(
    results: Sequence[MatpowerACOPFResult],
    *,
    global_gap_tolerance: float = 1e-6,
    physical_tolerance: float = 1e-6,
    tap_separation_tolerance: float = 1e-6,
) -> PGLibACTruthAudit:
    tolerances = (
        global_gap_tolerance,
        physical_tolerance,
        tap_separation_tolerance,
    )
    if any(not math.isfinite(value) or value < 0.0 for value in tolerances):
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
    audit = PGLibACTruthAudit(
        status="PARTIAL",
        best_feasible_tap_vector=(tuple(best.tap_vector) if best is not None else None),
        certified_truth_tap_vector=None,
        certified_truth_objective=None,
        upper_bound=float(upper_bound),
        lower_bound=float(lower_bound),
        relative_gap=float(relative_gap),
        gap_percent=100.0 * float(relative_gap),
        global_gap_tolerance=float(global_gap_tolerance),
        physical_tolerance=float(physical_tolerance),
        wall_seconds=sum(float(result.runtime_seconds) for result in solved),
        termination_reason="global_gap_open",
        tap_rows=tap_rows,
        results=solved,
        tap_separation_tolerance=float(tap_separation_tolerance),
    )
    passed = audit.objective_gap_closed and audit.tap_identity_certified
    termination_reason = (
        "global_gap_tolerance"
        if passed
        else "incomplete_tap_coverage"
        if not complete_coverage
        else "no_feasible_incumbent"
        if best is None
        else "tap_identity_open"
        if audit.objective_gap_closed
        else "global_gap_open"
    )
    return replace(
        audit,
        status="PASS" if passed else "PARTIAL",
        certified_truth_tap_vector=(tuple(best.tap_vector) if passed else None),
        certified_truth_objective=(float(best.objective) if passed else None),
        termination_reason=termination_reason,
    )


def run_pglib_ac_truth_audit(
    study: MatpowerPSTCase,
    *,
    time_limit_seconds: float = 300.0,
    global_gap_tolerance: float = 1e-6,
    physical_tolerance: float = 1e-6,
    tap_separation_tolerance: float = 1e-6,
    solve_ac=None,
    solve_options: MatpowerACOPFSolveOptions | None = None,
) -> PGLibACTruthAudit:
    if time_limit_seconds <= 0.0:
        raise ValueError("truth-audit AC time limit must be positive")
    if solve_ac is None:
        from .matpower_acopf import solve_fixed_tap_acopf

        solve_ac = solve_fixed_tap_acopf
    start = time.perf_counter()
    solve_kwargs = {"time_limit_seconds": time_limit_seconds}
    if solve_options is not None:
        solve_kwargs["solve_options"] = solve_options
    results = tuple(solve_ac(study, taps, **solve_kwargs) for taps in study.tap_vectors())
    audit = build_pglib_ac_truth_audit(
        results,
        global_gap_tolerance=global_gap_tolerance,
        physical_tolerance=physical_tolerance,
        tap_separation_tolerance=tap_separation_tolerance,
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
        f"- tap separation tolerance: `{audit.tap_separation_tolerance}`",
        f"- coverage status: `{audit.coverage_status}`",
        f"- objective gap closed: `{audit.objective_gap_closed}`",
        f"- strict tap identity certified: `{audit.tap_identity_certified}`",
        f"- surviving tap vectors: `{audit.surviving_tap_vectors}`",
        f"- eliminated tap vectors: `{audit.eliminated_tap_vectors}`",
        f"- winner dominance margin: `{audit.winner_dominance_margin}`",
        f"- winner self gap: `{audit.winner_self_gap}`",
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


def _finite_or_none(value: float | None) -> float | None:
    return float(value) if value is not None and math.isfinite(value) else None
