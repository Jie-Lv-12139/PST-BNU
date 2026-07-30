from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .readiness import read_evidence_status


MANUSCRIPT_PATH = "manuscript/pst_kocuk_luo_tpwrs_draft.tex"


@dataclass(frozen=True)
class ClaimRecord:
    claim_id: str
    claim: str
    claim_type: str
    scope: str
    evidence_path: str
    evidence_status: str
    allowed_in_manuscript: bool
    status_path: tuple[str | int, ...]
    accepted_statuses: tuple[str, ...]
    required: bool

    @property
    def evidence_accepted(self) -> bool:
        return self.evidence_status in self.accepted_statuses


@dataclass(frozen=True)
class ClaimAudit:
    verdict: str
    manuscript_gate: str
    claims: tuple[ClaimRecord, ...]
    manuscript_boundary_violations: tuple[str, ...]


def _claim(
    claim_id: str,
    claim: str,
    claim_type: str,
    scope: str,
    evidence_path: str,
    *,
    allowed_in_manuscript: bool = True,
    status_path: tuple[str | int, ...] = ("status",),
    accepted_statuses: tuple[str, ...] = ("PASS",),
    required: bool = True,
) -> ClaimRecord:
    return ClaimRecord(
        claim_id=claim_id,
        claim=claim,
        claim_type=claim_type,
        scope=scope,
        evidence_path=evidence_path,
        evidence_status="UNKNOWN",
        allowed_in_manuscript=allowed_in_manuscript,
        status_path=status_path,
        accepted_statuses=accepted_statuses,
        required=required,
    )


def default_claim_registry() -> tuple[ClaimRecord, ...]:
    return (
        _claim(
            "theory_mainline_complete",
            "The literature mainline, Kocuk spatial solver, and strict Luo "
            "two-stage decomposition are closed for the declared PST model.",
            "positive_result",
            "theory and executable certificate mapping",
            "results/validation/theory_mainline_pst_closure.md",
        ),
        _claim(
            "case14_deterministic_exact",
            "Four zero-cost, three-level PSTs on case14 match independent truth "
            "with a complete Kocuk-Luo certificate.",
            "positive_result",
            "case14, four PSTs, three levels, deterministic",
            "results/experiments/"
            "pglib_case14_pst4_matched_cut_transfer_matrix_order2-face3-i19-r6-"
            "certificate-core4-native-current-3600s.json",
        ),
        _claim(
            "case14_robust_complete",
            "The three-scenario case14 extension closes its declared interval.",
            "positive_result",
            "case14, four PSTs, three levels, three scenarios",
            "results/experiments/"
            "pglib_case14_pst4_comparators_transfer-multiscenario3-combined-"
            "certificate-core4.json",
        ),
        _claim(
            "case57_deterministic_requested_epsilon",
            "The deterministic case57 M row closes the preregistered one-percent "
            "target.",
            "positive_result",
            "case57, four PSTs, three levels, deterministic",
            "results/experiments/"
            "pglib_case57_pst4_comparators_case57-pst4-tap3-eps1pct-complete-"
            "cert1200s-core4.json",
            status_path=("rows", 0, "status"),
        ),
        _claim(
            "case57_robust_requested_epsilon",
            "The three-scenario case57 M row closes the preregistered one-percent "
            "target.",
            "positive_result",
            "case57, four PSTs, three levels, three scenarios",
            "results/experiments/"
            "pglib_case57_pst4_multiscenario3_requested_epsilon_closure_v1.json",
            status_path=("m", "status"),
        ),
        _claim(
            "case30_realistic_range_core",
            "The paired case30 evidence closes deterministic physical value and "
            "robust Kocuk-Luo certificates for two 13-position PSTs.",
            "positive_result",
            "case30, two PSTs, 13 positions, paired deterministic and robust rows",
            "results/experiments/case30_13tap_publication_evidence_final_v1.json",
            status_path=("combined_evidence_closed",),
            accepted_statuses=("true",),
        ),
        _claim(
            "case30_physical_mechanism",
            "The case30 far tap has a firewalled original-AC congestion-transfer "
            "mechanism and more than five-percent deterministic value.",
            "positive_result",
            "case30 deterministic profile A physical audit",
            "results/experiments/"
            "case30_13tap_profile_a_physical_mechanism_v1.json",
            accepted_statuses=("PASS_CASE30_PROFILE_A_PHYSICAL_MECHANISM",),
        ),
        _claim(
            "transfer_ablation",
            "The matched case14 ablation isolates the contribution of "
            "transferable cut families.",
            "positive_result",
            "case14 matched transfer-family ablation",
            "results/experiments/pglib_case14_pst4_pure_transfer_ablation.json",
        ),
        _claim(
            "case14_four_pst_13_position_partial",
            "The zero-infeasible case14 restoration row passes the physical and "
            "algorithmic chain but remains PARTIAL at a 27.1127-percent gap.",
            "limitation",
            "case14, four PSTs, 13 positions",
            "results/experiments/"
            "case14_13tap_zero_infeasible_restoration_deterministic_m_v1.json",
            accepted_statuses=("PARTIAL_CASE14_RESTORATION_M_NO_GO",),
        ),
        _claim(
            "case118_partial",
            "The case118 trajectory remains PARTIAL and is not large-network "
            "closure.",
            "limitation",
            "case118, four PSTs, 13 positions",
            "results/experiments/case118_full13_m_trajectory_gate_v1.json",
            accepted_statuses=("PARTIAL_TRAINING_ONLY_NOT_CLOSURE",),
        ),
        _claim(
            "case30_b2_partial",
            "The independent case30 B2 comparator remains PARTIAL and is not "
            "part of the complete M claim.",
            "limitation",
            "case30 independent B2 comparator",
            "results/experiments/case30_13tap_profile_a_b2_v1.json",
            accepted_statuses=(
                "PARTIAL_CASE30_PROFILE_A_INDEPENDENT_B2_NUMERIC_ERROR",
            ),
        ),
        _claim(
            "submission_metadata_pending",
            "Public repository and author-side submission metadata remain pending.",
            "pending_user",
            "release packaging only",
            "results/experiments/tpwrs_reproducibility_manifest_v2.json",
            allowed_in_manuscript=False,
            status_path=("claim_boundary", "submission_ready"),
            accepted_statuses=("false",),
            required=False,
        ),
    )


def _with_status(root: Path, claim: ClaimRecord) -> ClaimRecord:
    return ClaimRecord(
        claim_id=claim.claim_id,
        claim=claim.claim,
        claim_type=claim.claim_type,
        scope=claim.scope,
        evidence_path=claim.evidence_path,
        evidence_status=read_evidence_status(
            root,
            claim.evidence_path,
            claim.status_path,
        ),
        allowed_in_manuscript=claim.allowed_in_manuscript,
        status_path=claim.status_path,
        accepted_statuses=claim.accepted_statuses,
        required=claim.required,
    )


_REQUIRED_MANUSCRIPT_BOUNDARIES = (
    (
        "missing_case30_b2_partial_boundary",
        re.compile(r"B2 remains (?:\\textsc\{)?PARTIAL", re.IGNORECASE),
    ),
    (
        "missing_four_pst_13_position_boundary",
        re.compile(r"not (?:a )?four-PST 13-position", re.IGNORECASE),
    ),
    (
        "missing_large_network_boundary",
        re.compile(
            r"(?:not|without claiming)[^.]{0,80}large-network closure",
            re.IGNORECASE,
        ),
    ),
    (
        "missing_case14_restoration_gap",
        re.compile(r"27\.1127\\%"),
    ),
)

_PROHIBITED_MANUSCRIPT_CLAIMS = (
    (
        "claims_complete_four_pst_13_position",
        re.compile(
            r"complete four-PST 13-position (?:M )?closure",
            re.IGNORECASE,
        ),
    ),
    (
        "claims_complete_case118",
        re.compile(r"complete case118 (?:M )?closure", re.IGNORECASE),
    ),
    (
        "claims_complete_case30_b2",
        re.compile(r"complete case30 (?:independent )?B2", re.IGNORECASE),
    ),
)


def audit_manuscript_boundaries(manuscript_text: str) -> tuple[str, ...]:
    violations = [
        label
        for label, pattern in _REQUIRED_MANUSCRIPT_BOUNDARIES
        if pattern.search(manuscript_text) is None
    ]
    violations.extend(
        label
        for label, pattern in _PROHIBITED_MANUSCRIPT_CLAIMS
        if pattern.search(manuscript_text) is not None
    )
    return tuple(violations)


def audit_default_claims(root: Path) -> ClaimAudit:
    claims = tuple(_with_status(root, claim) for claim in default_claim_registry())
    manuscript_path = root / MANUSCRIPT_PATH
    manuscript_violations = (
        audit_manuscript_boundaries(
            manuscript_path.read_text(encoding="utf-8")
        )
        if manuscript_path.exists()
        else ("missing_manuscript",)
    )
    required_evidence_ok = all(
        claim.evidence_accepted
        for claim in claims
        if claim.required
    )
    verdict = (
        "PASS"
        if required_evidence_ok and not manuscript_violations
        else "FAIL"
    )
    gate = (
        "revision3_technical_claims_verified__submission_metadata_pending"
        if verdict == "PASS"
        else "revision3_claim_gate_failed"
    )
    return ClaimAudit(
        verdict=verdict,
        manuscript_gate=gate,
        claims=claims,
        manuscript_boundary_violations=manuscript_violations,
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
        "| claim_id | type | required | accepted | evidence_status | allowed | evidence |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for claim in audit.claims:
        lines.append(
            f"| {claim.claim_id} | {claim.claim_type} | {claim.required} | "
            f"{claim.evidence_accepted} | {claim.evidence_status} | "
            f"{claim.allowed_in_manuscript} | `{claim.evidence_path}` |"
        )
    lines.extend([
        "",
        "## Manuscript Boundary Audit",
        "",
    ])
    if audit.manuscript_boundary_violations:
        lines.extend(
            f"- {violation}"
            for violation in audit.manuscript_boundary_violations
        )
    else:
        lines.append(
            "- PASS: required PARTIAL boundaries are present and no "
            "prohibited completion claim was found."
        )
    lines.extend([
        "",
        "## Scope",
        "",
        "This audit binds the Revision-3 technical claims to immutable local",
        "artifacts and checks the manuscript's principal PASS/PARTIAL boundaries.",
        "It deliberately does not promote the case14 four-PST 13-position row,",
        "case118, or independent case30 B2 path to closure. Public-release and",
        "author metadata remain outside this technical gate.",
    ])
    return "\n".join(lines) + "\n"
