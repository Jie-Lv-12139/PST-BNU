from __future__ import annotations

from dataclasses import dataclass
from importlib import import_module


@dataclass(frozen=True)
class SolverCandidate:
    name: str
    modules: tuple[str, ...]


@dataclass(frozen=True)
class SolverAvailabilityRow:
    name: str
    modules: tuple[str, ...]
    available: bool


@dataclass(frozen=True)
class ConicSolverAvailabilityAudit:
    status: str
    candidate_count: int
    available_candidate_count: int
    rows: tuple[SolverAvailabilityRow, ...]


DEFAULT_SOLVER_CANDIDATES: tuple[SolverCandidate, ...] = (
    SolverCandidate("cvxpy+clarabel", ("cvxpy", "clarabel")),
    SolverCandidate("cvxpy+scs", ("cvxpy", "scs")),
    SolverCandidate("cvxpy+ecos", ("cvxpy", "ecos")),
    SolverCandidate("scipy-lp-only", ("scipy",)),
    SolverCandidate("gurobipy", ("gurobipy",)),
)


def _importable(module_name: str) -> bool:
    try:
        import_module(module_name)
    except ImportError:
        return False
    return True


def audit_solver_candidates(
    candidates: tuple[SolverCandidate, ...] = DEFAULT_SOLVER_CANDIDATES,
    *,
    importer=_importable,
) -> ConicSolverAvailabilityAudit:
    rows: tuple[SolverAvailabilityRow, ...] = ()
    for candidate in candidates:
        available = all(importer(module_name) for module_name in candidate.modules)
        rows = rows + (
            SolverAvailabilityRow(candidate.name, candidate.modules, available),
        )
    available_count = sum(1 for row in rows if row.available)
    return ConicSolverAvailabilityAudit(
        status="PASS" if available_count > 0 else "MISSING",
        candidate_count=len(rows),
        available_candidate_count=available_count,
        rows=rows,
    )


def build_current_conic_solver_availability() -> ConicSolverAvailabilityAudit:
    return audit_solver_candidates(DEFAULT_SOLVER_CANDIDATES)


def render_conic_solver_availability_report(
    audit: ConicSolverAvailabilityAudit,
) -> str:
    lines = [
        "# Conic Solver Availability",
        "",
        f"Status: {audit.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `solver_dependency_gate`",
        "- limitation: `does not install dependencies`",
        "",
        "## Candidate Solvers",
        "",
        "| candidate | modules | available |",
        "| --- | --- | --- |",
    ]
    for row in audit.rows:
        modules = ", ".join(row.modules)
        lines.append(f"| {row.name} | `{modules}` | {row.available} |")
    lines.extend([
        "",
        "## Summary",
        "",
        f"- candidate_count: `{audit.candidate_count}`",
        f"- available_candidate_count: `{audit.available_candidate_count}`",
        "",
        "## Interpretation",
        "",
        "A solver-backed SOCP node relaxation needs at least one conic-capable",
        "dependency path. This report records current environment availability",
        "only; it does not install dependencies or claim solver-backed closure.",
    ])
    return "\n".join(lines) + "\n"
