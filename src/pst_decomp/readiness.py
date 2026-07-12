from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .readiness_registry import READINESS_SPECS


_CLOSED_READINESS_STATES = frozenset({"proved", "complete"})


@dataclass(frozen=True)
class EvidenceItem:
    requirement: str
    state: str
    blocking: bool
    evidence_path: str
    evidence_status: str
    note: str


def read_report_status(path: Path) -> str:
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("Status:"):
            return line.split(":", 1)[1].strip()
    return "MISSING"


def _status(root: Path, relative_path: str) -> str:
    path = root / relative_path
    return read_report_status(path) if path.exists() else "MISSING"


def _item(
    root: Path,
    requirement: str,
    state: str,
    blocking: bool,
    evidence_path: str,
    note: str,
) -> EvidenceItem:
    status = _status(root, evidence_path) if evidence_path else "MISSING"
    return EvidenceItem(
        requirement=requirement,
        state=state,
        blocking=blocking,
        evidence_path=evidence_path,
        evidence_status=status,
        note=note,
    )


def build_trans_readiness_matrix(root: Path) -> tuple[EvidenceItem, ...]:
    return tuple(
        _item(
            root,
            spec.requirement,
            spec.state,
            spec.blocking,
            spec.evidence_path,
            spec.note,
        )
        for spec in READINESS_SPECS
    )


def _is_blocking_gap(item: EvidenceItem) -> bool:
    return item.blocking and item.state not in _CLOSED_READINESS_STATES


def overall_readiness_verdict(matrix: tuple[EvidenceItem, ...]) -> str:
    blocking_open = any(_is_blocking_gap(item) for item in matrix)
    return "not_ready_for_trans_submission" if blocking_open else "ready_for_draft_review"


def render_trans_readiness_report(root: Path) -> str:
    matrix = build_trans_readiness_matrix(root)
    verdict = overall_readiness_verdict(matrix)
    lines = [
        "# Trans Readiness Audit",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `theory_to_pst_numerical_closure`",
        "- verification_status: `ANALYZED`",
        f"- verdict: `{verdict}`",
        "",
        "## Evidence Matrix",
        "",
        "| requirement | state | blocking | evidence_status | evidence |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in matrix:
        evidence = item.evidence_path if item.evidence_path else "not yet produced"
        lines.append(
            f"| {item.requirement} | {item.state} | {item.blocking} | "
            f"{item.evidence_status} | `{evidence}` |"
        )
    lines.extend([
        "",
        "## Blocking Gaps",
        "",
    ])
    for item in matrix:
        if _is_blocking_gap(item):
            lines.append(f"- **{item.requirement}:** {item.note}")
    lines.extend([
        "",
        "## Interpretation",
        "",
        "The current evidence is strong enough to justify continuing the",
        "algorithmic path, but not strong enough to claim Transactions-level",
        "submission readiness. Numerical PASS reports are treated as authoritative",
        "within their scoped experiments; smoke tests remain partial evidence.",
    ])
    return "\n".join(lines) + "\n"
