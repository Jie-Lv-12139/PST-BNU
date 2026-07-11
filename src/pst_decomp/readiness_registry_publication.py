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
        "PGLib v23.07 case5_pjm now exposes the complete B0-B5-M matrix on "
        "one standard ACOPF kernel. The decomposition methods recover nonzero "
        "tap -2. M naturally branches in five oracles but matches root-only "
        "B5's bound at higher runtime, so algorithmic benefit remains open.",
    ),
    EvidenceSpec(
        "PGLib case14 exactness comparator gate",
        "complete",
        True,
        "results/experiments/pglib_case14_comparators.md",
        "The zero-tap AC loading rule places a zero-cost seven-position PST "
        "on cycle branch 1-5. B1 and B3/B4/B5/M select nonzero tap -2; B4, "
        "B5, and M close below 1e-6 percent. M needs no child node here, so "
        "the row proves transfer and exactness rather than branching benefit.",
    ),
    EvidenceSpec(
        "PGLib two-PST correctness gate",
        "complete",
        True,
        "results/experiments/pglib_case5_pst2_comparators.md",
        "Two zero-cost three-position PSTs on cycle branches 5 and 2 recover "
        "the exhaustive nonzero vector (-1,1). Every Luo method visits all "
        "nine vectors and M is slower than B5, so the performance/scaling "
        "gate stays open.",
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
