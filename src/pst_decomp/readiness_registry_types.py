from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EvidenceSpec:
    requirement: str
    state: str
    blocking: bool
    evidence_path: str
    note: str
    status_path: tuple[str | int, ...] = ("status",)
    accepted_statuses: tuple[str, ...] = ("PASS",)
