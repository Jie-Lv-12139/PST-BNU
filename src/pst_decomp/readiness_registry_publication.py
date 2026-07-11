from __future__ import annotations

from .readiness_registry_types import EvidenceSpec


PUBLICATION_SPECS: tuple[EvidenceSpec, ...] = (
    EvidenceSpec(
        "Meshed active Kocuk-Luo topology gate",
        "complete",
        True,
        "results/experiments/meshed_topology_gate.md",
        "The four-bus chorded mesh runs the active path and matches the nonzero "
        "AC tap; scenario-specific perspective/pOBBT cuts close the relative "
        "gap to 0.00453% without visiting every tap. A standard benchmark and "
        "performance evidence remain open.",
    ),
    EvidenceSpec(
        "PGLib standard physical comparator gate",
        "complete",
        True,
        "results/experiments/pglib_case5_comparators.md",
        "PGLib v23.07 case5_pjm runs B0/B1/B3/B4/M on one standard ACOPF "
        "kernel and all methods recover nonzero tap -2. M visits all seven "
        "taps, so scalability and algorithmic benefit remain open.",
    ),
    EvidenceSpec(
        "Baseline, scalability, and ablation benchmark",
        "partial",
        True,
        "results/validation/case54_benchmarks.md",
        "Has no-PST, fixed-site, ablation, and site-limit scaling rows; needs broader cases and repeat timing.",
    ),
    EvidenceSpec(
        "Repeated case54 benchmark timing",
        "partial",
        True,
        "results/validation/case54_repeat_timing.md",
        "Repeated runs show objective stability; broader external cases remain open.",
    ),
    EvidenceSpec(
        "Manuscript claim/reference integrity gate",
        "partial",
        True,
        "results/validation/claim_integrity_audit.md",
        "Pre-manuscript claim registry binds internal claims to PASS reports; final draft still needs reference audit.",
    ),
)
