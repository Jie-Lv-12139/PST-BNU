from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .readiness import read_report_status


@dataclass(frozen=True)
class ClaimRecord:
    claim_id: str
    claim: str
    claim_type: str
    scope: str
    evidence_path: str
    evidence_status: str
    allowed_in_manuscript: bool


@dataclass(frozen=True)
class ClaimAudit:
    verdict: str
    manuscript_gate: str
    claims: tuple[ClaimRecord, ...]


def default_claim_registry() -> tuple[ClaimRecord, ...]:
    return (
        ClaimRecord(
            "toy_theory_cut_validity",
            "Toy recourse cuts are valid and match exhaustive finite truth.",
            "positive_result",
            "toy validation only",
            "results/validation/toy_validation.md",
            "UNKNOWN",
            True,
        ),
        ClaimRecord(
            "pst_master_subproblem_bridge",
            "PST tap choices can be held in the master while fixed-tap subproblems are solved separately.",
            "positive_result",
            "small finite PST bridge",
            "results/validation/pst_bridge_validation.md",
            "UNKNOWN",
            True,
        ),
        ClaimRecord(
            "case54_ac_smoke",
            "The 54-node near-AC fixed-tap smoke problem converges on the tested domain.",
            "positive_result",
            "54-node smoke domain",
            "results/validation/case54_ac_smoke.md",
            "UNKNOWN",
            True,
        ),
        ClaimRecord(
            "siting_sizing_capacity_gate",
            "The finite site/size/tap master filters PST branch apparent-MVA violations.",
            "positive_result",
            "54-node finite siting/sizing domain",
            "results/validation/pst_siting_validation.md",
            "UNKNOWN",
            True,
        ),
        ClaimRecord(
            "finite_decomposition_exactness",
            "The finite decomposition trace matches exhaustive enumeration on the same candidate domain.",
            "positive_result",
            "finite 54-node candidate domain",
            "results/validation/decomposition_benchmark.md",
            "UNKNOWN",
            True,
        ),
        ClaimRecord(
            "not_submission_ready",
            "The project is not yet ready to claim Transactions-level submission readiness.",
            "limitation",
            "readiness audit",
            "results/validation/trans_readiness_audit.md",
            "UNKNOWN",
            False,
        ),
    )


def _with_status(root: Path, claim: ClaimRecord) -> ClaimRecord:
    path = root / claim.evidence_path
    status = read_report_status(path) if path.exists() else "MISSING"
    if claim.claim_type == "limitation" and path.exists() and status == "MISSING":
        status = "ANALYZED"
    return ClaimRecord(
        claim.claim_id,
        claim.claim,
        claim.claim_type,
        claim.scope,
        claim.evidence_path,
        status,
        claim.allowed_in_manuscript,
    )


def _evidence_status(claim: ClaimRecord) -> str:
    return claim.evidence_status


def _evidence_path(claim: ClaimRecord) -> str:
    return claim.evidence_path


def audit_default_claims(root: Path) -> ClaimAudit:
    claims = tuple(_with_status(root, claim) for claim in default_claim_registry())
    positives_ok = all(
        _evidence_status(claim) == "PASS"
        for claim in claims
        if claim.claim_type == "positive_result"
    )
    limitation_guard = any(
        claim.claim_type == "limitation" and not claim.allowed_in_manuscript
        for claim in claims
    )
    verdict = "PASS" if positives_ok and limitation_guard else "FAIL"
    return ClaimAudit(
        verdict=verdict,
        manuscript_gate="partial_pre_manuscript_only",
        claims=claims,
    )


def render_claim_integrity_report(audit: ClaimAudit) -> str:
    lines = [
        "# Claim Integrity Audit",
        "",
        f"Status: {audit.verdict}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `claim_registry_audit`",
        f"- manuscript_gate: `{audit.manuscript_gate}`",
        "- verification_status: `ANALYZED`",
        "",
        "## Claim Registry",
        "",
        "| claim_id | type | evidence_status | allowed | evidence |",
        "| --- | --- | --- | --- | --- |",
    ]
    for claim in audit.claims:
        lines.append(
            f"| {claim.claim_id} | {claim.claim_type} | "
            f"{_evidence_status(claim)} | {claim.allowed_in_manuscript} | "
            f"`{_evidence_path(claim)}` |"
        )
    lines.extend([
        "",
        "## Scope",
        "",
        "This audit verifies internal project evidence bindings for claims that",
        "may later enter a manuscript. It is not a substitute for a final",
        "reference-by-reference WebSearch audit of a completed paper draft.",
    ])
    return "\n".join(lines) + "\n"
