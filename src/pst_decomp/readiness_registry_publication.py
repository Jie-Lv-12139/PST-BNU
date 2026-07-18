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
        "on cycle branch 1-5. The factorized selector width 7 versus analytical "
        "Cartesian domain 7; B2-B5/M active-path Cartesian materialization is "
        "false. B1 and B3/B4/B5/M recover truth tap -2 at objective "
        "2177.013687794859; B2 gap 0.230083 percent. Every Luo method visits "
        "7/7 taps. B4/M times 302.10/252.37 seconds, and M needs no child node, "
        "so this proves transfer and exactness rather than branching benefit.",
    ),
    EvidenceSpec(
        "PGLib two-PST correctness gate",
        "complete",
        True,
        "results/experiments/pglib_case5_pst2_comparators.md",
        "Two zero-cost three-position PSTs on cycle branches 5 and 2 use "
        "factorized selector width 6 versus analytical Cartesian domain 9; "
        "B2-B5/M active-path Cartesian materialization is false. B1 and "
        "B3/B4/B5/M recover truth tap (-1,1) at objective 15004.650508221732; "
        "B2 gap 14.540740 percent. Every Luo method visits 9/9 vectors. "
        "B4/M times 800.76/889.81 seconds, so this is negative runtime evidence "
        "and the performance/scaling gate stays open.",
    ),
    EvidenceSpec(
        "PGLib case30 budgeted pilot",
        "partial",
        True,
        "results/experiments/pglib_case30_pst2_comparators_pilot.md",
        "The configured 300 s feasible-incumbent placement pilot selects cycle "
        "branches (0, 17) and remains non-global. B0 reuses that physically "
        "audited baseline with B0 UB 8208.515471225433 and B0 LB "
        "8198.369446346713. B2 uses selector width 6 versus analytical domain 9, "
        "with B2 LB 6662.150917039288, B2 UB 8208.515471225433, and B2 gap "
        "18.838541 percent. The artifact is PARTIAL with no B1 truth, no "
        "nonzero-tap claim, and negative scale evidence; strict case30 exactness "
        "remains blocking.",
    ),
    EvidenceSpec(
        "PGLib case30 referenced B5 anytime gate",
        "partial",
        True,
        "results/experiments/pglib_case30_pst2_comparators_referenced-b5.md",
        "The factorized root-only B5 path evaluates six tap vectors and selects "
        "nonzero feasible tap (1,-1), with AC UB 8013.706667091434, LB "
        "6658.844322714258, and gap 16.906812 percent. AC balance residual is "
        "5.288e-13 and limit violation is zero. 12 of 984 node OBBT solves "
        "fail numerically and retain their original valid bounds. The artifact "
        "is PARTIAL anytime evidence, not case30 tap truth or scale closure.",
    ),
    EvidenceSpec(
        "PGLib case30 budgeted B1 truth audit",
        "partial",
        False,
        "results/experiments/pglib_case30_pst2_comparators_referenced-b1-60s.md",
        "The exhaustive nine-tap AC audit records physically valid incumbents "
        "for every tap. Best feasible tap is (1,-1), with UB "
        "8013.706667091434, global LB 7997.908006444755, and gap 0.197145 "
        "percent versus the declared 0.1 percent threshold. Top-level truth "
        "remains null. Bounds exclude six taps and leave only the three "
        "(+1,*) candidates for targeted refinement. This checkpoint is "
        "superseded by the Scheme-A strict B1 closure artifact.",
    ),
    EvidenceSpec(
        "PGLib case30 B1 candidate refinement",
        "partial",
        False,
        "results/experiments/pglib_case30_pst2_truth_refinement_300s.md",
        "The 300 s refinement reruns only the three surviving (+1,*) taps and "
        "reuses six valid parent lower bounds. Best feasible tap remains "
        "(1,-1), with full-domain UB 8013.706667091434 and LB "
        "8003.141655940064, so gap falls to 0.131837 percent. This remains "
        "above the declared 0.1 percent objective threshold; all three (+1,*) "
        "taps also remain strict identity survivors. Certified truth is null "
        "at this checkpoint, now superseded by the Scheme-A strict closure.",
    ),
    EvidenceSpec(
        "PGLib case30 Scheme-A strict B1 truth closure",
        "complete",
        False,
        "results/experiments/pglib_case30_pst2_truth_closure_scheme-a.md",
        "The full nine-vector cost-free tap domain is covered. AC incumbents "
        "and native Gurobi Kocuk bounds certify unique tap (1,-1) at objective "
        "8013.706667091434, global LB 8013.465954414474, and gap 0.003004 "
        "percent versus the declared 0.1 percent threshold. The hard rival "
        "(1,0) uses a seven-node spatial partition with normalized coverage; "
        "uncertified SEP(M) rows are excluded and every SEP(S) row carries a "
        "nonnegative PSD eigenvalue certificate.",
    ),
    EvidenceSpec(
        "Pure partition-transfer ablation",
        "partial",
        True,
        "results/experiments/pglib_case5_pst2_partition_transfer_ablation.md",
        "The registered minimal 2-PST x 3-tap ablation isolates baseline, "
        "Pareto, fractional, and full native-SOCP transfer. Full transfer "
        "reduces fixed-tap oracle calls from 9 to 2 and conservative tap-vector "
        "touch from 9/9 to 2/9 while matching independent B1. The companion "
        "matched transfer matrix attributes positive lift on all seven unvisited "
        "targets to fractional core/block-face reanchoring, records no measurable "
        "Pareto lift, and has zero AC-truth violation. The formal 4-PST x 3-tap "
        "or 3-PST x 5-tap gate remains unrun.",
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
