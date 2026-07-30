from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .readiness_registry import READINESS_SPECS
from .readiness_registry_types import EvidenceSpec


_CLOSED_READINESS_STATES = frozenset({"proved", "complete"})


@dataclass(frozen=True)
class EvidenceItem:
    requirement: str
    state: str
    blocking: bool
    evidence_path: str
    evidence_status: str
    note: str
    evidence_accepted: bool = False


def read_report_status(path: Path) -> str:
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("Status:"):
            return line.split(":", 1)[1].strip().strip("`")
    return "MISSING"


def _normalise_status(value: Any) -> str:
    if isinstance(value, (bool, type(None), dict, list)):
        return json.dumps(value, sort_keys=True, separators=(",", ":"))
    return str(value).strip().strip("`")


def read_evidence_status(
    root: Path,
    evidence_path: str,
    status_path: tuple[str | int, ...] = ("status",),
) -> str:
    path = root / evidence_path
    if not evidence_path or not path.exists():
        return "MISSING"
    if path.suffix.lower() != ".json":
        return read_report_status(path)
    try:
        value: Any = json.loads(path.read_text(encoding="utf-8"))
        for key in status_path:
            value = value[key]
    except (json.JSONDecodeError, KeyError, IndexError, TypeError):
        return "INVALID_STATUS_PATH"
    return _normalise_status(value)


def _item(root: Path, spec: EvidenceSpec) -> EvidenceItem:
    status = read_evidence_status(root, spec.evidence_path, spec.status_path)
    return EvidenceItem(
        requirement=spec.requirement,
        state=spec.state,
        blocking=spec.blocking,
        evidence_path=spec.evidence_path,
        evidence_status=status,
        note=spec.note,
        evidence_accepted=status in spec.accepted_statuses,
    )


def build_trans_readiness_matrix(root: Path) -> tuple[EvidenceItem, ...]:
    return tuple(_item(root, spec) for spec in READINESS_SPECS)


def _is_blocking_gap(item: EvidenceItem) -> bool:
    return item.blocking and (
        item.state not in _CLOSED_READINESS_STATES
        or not item.evidence_accepted
    )


def overall_readiness_verdict(matrix: tuple[EvidenceItem, ...]) -> str:
    if any(_is_blocking_gap(item) for item in matrix):
        return "technical_evidence_not_ready"
    if any(item.state == "pending_user" for item in matrix):
        return "technical_evidence_ready__submission_metadata_pending"
    return "technical_evidence_ready_for_author_review"


def render_trans_readiness_report(root: Path) -> str:
    matrix = build_trans_readiness_matrix(root)
    verdict = overall_readiness_verdict(matrix)
    report_status = (
        "FAIL"
        if verdict == "technical_evidence_not_ready"
        else "PASS"
    )
    lines = [
        "# Trans Readiness Audit",
        "",
        f"Status: {report_status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `revision3_bounded_technical_evidence`",
        "- verification_status: `ANALYZED`",
        f"- verdict: `{verdict}`",
        "",
        "## Evidence Matrix",
        "",
        "| requirement | state | blocking | accepted | evidence_status | evidence |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for item in matrix:
        evidence = item.evidence_path if item.evidence_path else "not yet produced"
        lines.append(
            f"| {item.requirement} | {item.state} | {item.blocking} | "
            f"{item.evidence_accepted} | {item.evidence_status} | `{evidence}` |"
        )
    lines.extend([
        "",
        "## Blocking Gaps",
        "",
    ])
    blocking_items = tuple(item for item in matrix if _is_blocking_gap(item))
    if not blocking_items:
        lines.append("- None.")
    for item in matrix:
        if _is_blocking_gap(item):
            lines.append(f"- **{item.requirement}:** {item.note}")
    lines.extend([
        "",
        "## Nonblocking Boundaries",
        "",
    ])
    boundary_items = tuple(
        item
        for item in matrix
        if not item.blocking and item.state not in _CLOSED_READINESS_STATES
    )
    if not boundary_items:
        lines.append("- None.")
    for item in boundary_items:
        lines.append(
            f"- **{item.requirement} ({item.state}):** {item.note}"
        )
    lines.extend([
        "",
        "## Interpretation",
        "",
    ])
    if verdict == "technical_evidence_not_ready":
        lines.extend([
            "At least one required technical result is open or its bound evidence",
            "does not match the preregistered accepted status.",
        ])
    elif verdict == "technical_evidence_ready__submission_metadata_pending":
        lines.extend([
            "The bounded technical package is ready for author review: the theory",
            "closure and declared publication cases have accepted evidence. The",
            "four-PST 13-position case14 row, independent case30 B2 row, and",
            "case118 row remain explicit nonblocking PARTIAL boundaries. This",
            "verdict is not a claim of broad scalability or literal submission",
            "readiness; public-release and author metadata are still pending.",
        ])
    else:
        lines.extend([
            "All required technical evidence and packaging gates are accepted for",
            "author review, subject to the explicit claim boundaries above.",
        ])
    return "\n".join(lines) + "\n"
