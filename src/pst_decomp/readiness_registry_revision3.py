from __future__ import annotations

from .readiness_registry_types import EvidenceSpec


THEORY_SPECS: tuple[EvidenceSpec, ...] = (
    EvidenceSpec(
        "Literature-to-PST mathematical closure",
        "complete",
        True,
        "results/validation/theory_mainline_pst_closure.md",
        "The two papers, PST DistFlow bridge, Kocuk spatial solver, and strict "
        "Luo decomposition are mapped to executable modules and certificates.",
    ),
    EvidenceSpec(
        "Revision-2 reproducibility base",
        "complete",
        True,
        "results/experiments/tpwrs_reproducibility_manifest_v2.json",
        "The immutable V2 package verifies its declared file hashes. Revision 3 "
        "extends, rather than rewrites, this base.",
        status_path=("all_file_hashes_verified",),
        accepted_statuses=("true",),
    ),
)


PUBLICATION_CASE_SPECS: tuple[EvidenceSpec, ...] = (
    EvidenceSpec(
        "Case14 deterministic four-PST three-level exact closure",
        "complete",
        True,
        "results/experiments/"
        "pglib_case14_pst4_matched_cut_transfer_matrix_order2-face3-i19-r6-"
        "certificate-core4-native-current-3600s.json",
        "M matches the independent 81-vector truth at (-1,-1,1,1), closes the "
        "global interval, and passes strict Luo, integrated Kocuk-Luo, spatial, "
        "and original-AC checks.",
    ),
    EvidenceSpec(
        "Case14 robust four-PST three-level closure",
        "complete",
        True,
        "results/experiments/"
        "pglib_case14_pst4_comparators_transfer-multiscenario3-combined-"
        "certificate-core4.json",
        "The three-scenario case14 row closes its declared interval with the "
        "strict and integrated certificate chain.",
    ),
    EvidenceSpec(
        "Case57 deterministic requested-epsilon closure",
        "complete",
        True,
        "results/experiments/"
        "pglib_case57_pst4_comparators_case57-pst4-tap3-eps1pct-complete-"
        "cert1200s-core4.json",
        "The M row closes the preregistered one-percent target at 0.5575 percent; "
        "the wrapper remains PARTIAL only because optional comparator rows differ.",
        status_path=("rows", 0, "status"),
    ),
    EvidenceSpec(
        "Case57 robust requested-epsilon closure",
        "complete",
        True,
        "results/experiments/"
        "pglib_case57_pst4_multiscenario3_requested_epsilon_closure_v1.json",
        "The robust M row closes at 0.5893 percent and passes strict Luo, "
        "integrated Kocuk-Luo, spatial branching, and scenario AC checks.",
        status_path=("m", "status"),
    ),
    EvidenceSpec(
        "Case30 paired two-PST 13-position evidence",
        "complete",
        True,
        "results/experiments/case30_13tap_publication_evidence_final_v1.json",
        "The preregistered conjunction closes deterministic original-AC value "
        "and robust strict/integrated/spatial/AC/nonenumeration evidence on one "
        "13-position setting.",
        status_path=("combined_evidence_closed",),
        accepted_statuses=("true",),
    ),
    EvidenceSpec(
        "Case30 physical congestion-transfer mechanism",
        "complete",
        True,
        "results/experiments/case30_13tap_profile_a_physical_mechanism_v1.json",
        "The firewalled physical audit attributes the 10-degree choice and more "
        "than five-percent value to loop-flow relief and lower-cost redispatch.",
        accepted_statuses=("PASS_CASE30_PROFILE_A_PHYSICAL_MECHANISM",),
    ),
    EvidenceSpec(
        "Case14 transfer-family ablation",
        "complete",
        True,
        "results/experiments/pglib_case14_pst4_pure_transfer_ablation.json",
        "Matched baseline, transfer, and complete-method rows isolate the lower-"
        "bound contribution of the transferable cut families.",
    ),
)


BOUNDARY_SPECS: tuple[EvidenceSpec, ...] = (
    EvidenceSpec(
        "Case14 four-PST 13-position feasibility-restoration boundary",
        "partial",
        False,
        "results/experiments/"
        "case14_13tap_zero_infeasible_restoration_deterministic_m_v1.json",
        "Zero tap is exactly infeasible and M finds an original-AC feasible far "
        "tap while strict Luo, integrated Kocuk-Luo, final spatial, dual-frontier, "
        "and nonenumeration checks pass; the 27.1127-percent interval does not "
        "close, so this is a lower-bound migration boundary, not closure.",
        accepted_statuses=("PARTIAL_CASE14_RESTORATION_M_NO_GO",),
    ),
    EvidenceSpec(
        "Case118 four-PST 13-position trajectory boundary",
        "partial",
        False,
        "results/experiments/case118_full13_m_trajectory_gate_v1.json",
        "The fixed-budget trajectory executes strict and integrated paths but "
        "retains a 4.03-percent interval and lacks the final branching certificate.",
        accepted_statuses=("PARTIAL_TRAINING_ONLY_NOT_CLOSURE",),
    ),
    EvidenceSpec(
        "Case30 independent B2 comparator boundary",
        "partial",
        False,
        "results/experiments/case30_13tap_profile_a_b2_v1.json",
        "The independent B2 path remains a numerical-error diagnostic and is not "
        "used to support the complete case30 M claim.",
        accepted_statuses=(
            "PARTIAL_CASE30_PROFILE_A_INDEPENDENT_B2_NUMERIC_ERROR",
        ),
    ),
    EvidenceSpec(
        "Public release metadata",
        "pending_user",
        False,
        "results/experiments/tpwrs_reproducibility_manifest_v2.json",
        "The technical evidence is locally frozen; the public repository URL and "
        "submission metadata remain an author-side packaging task.",
        status_path=("claim_boundary", "submission_ready"),
        accepted_statuses=("false",),
    ),
)
