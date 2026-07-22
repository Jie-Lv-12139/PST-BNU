# TPWRS External Review Packet

Purpose: give an independent power-systems reviewer and an independent global-
optimization reviewer a short, auditable path through the manuscript, theory,
and frozen evidence. This packet does not ask a reviewer to rerun a heavy
publication experiment and is not itself evidence of independent review.

## Manuscript Identity and Boundary

- working title: *Globally Certified Two-Stage Discrete Phase-Shifting
  Transformer Optimization with Nonconvex AC Recourse*;
- intended venue: *IEEE Transactions on Power Systems*;
- manuscript: `manuscript/pst_kocuk_luo_tpwrs_draft.pdf` and
  `manuscript/pst_kocuk_luo_tpwrs_draft.tex`;
- evidence freeze commit: `fe1c58d5b941d765f059eb45cf084d3987efc202`;
- frozen manifest status:
  `PASS_TECHNICAL_REPRODUCIBILITY_PACKAGE__PARTIAL_PUBLIC_RELEASE_METADATA`;
- manifest JSON SHA-256:
  `319605bb487684abcb6f13152057341048bd8039f4e7389098ab82fe1ff708df`.

The central claim is deliberately narrow: a factorized discrete PST first
stage receives globally valid cuts derived from selector-affine dualizations
of covering Kocuk spatial AC leaves, convexified through a Luo--Mehrotra CGLP
and aggregated across scenarios. Complete solver-backed closure is claimed on
the theorem-bearing core cases and at declared one-percent case57 tolerances.
Complete realistic-range 13-position closure, broad scalability, and universal
speed superiority are not claimed.

## Recommended Reading Order

1. `manuscript/pst_kocuk_luo_tpwrs_draft.pdf`: contribution and claimed scope.
2. `literature/codex_implementation_plan_parametric_obbt_acopf.md`: immutable
   mathematical mainline used for implementation.
3. `literature/Kocuk-等-2018-Matrix-minor-reformulation-and-SOCP-based-spatial-branch-and-cut-method-for-the-A.md`
   and `literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md`:
   source theories.
4. `literature/phase_shifter_DistFlow.md`: PST sign and zero-shift
   specialization.
5. `manuscript/asset_register.md`: requirement-to-code-to-test map and exact
   evidence hierarchy.
6. `results/experiments/tpwrs_reproducibility_manifest_v1.md`: frozen hashes,
   statuses, environment, and claim boundary.

## Certificate Chain to Challenge

1. A product of one-hot PST blocks defines the first-stage domain without a
   Cartesian tap-vector disjunction.
2. An integer tap fixes the exact complex transformer admittance in every
   second-stage original-AC and conic model; tap cost is exactly zero.
3. Original-AC feasible points, not SOCP points, define upper bounds.
4. Kocuk-type edge/cycle relaxations, OBBT, and spatial branching provide node
   lower bounds; terminal and frontier leaves cover the root AC box.
5. Selector-parametric OBBT and leaf rows retain affine first-stage dependence
   and pass conic dual-feasibility and strong-duality audits.
6. A factorized Luo CGLP convexifies each covering scenario-leaf epigraph over
   the product simplex.
7. An exact ambiguity oracle aggregates scenario rows, and the resulting
   affine cut is appended to the first-stage master.
8. PASS requires the lower/upper gap, strict Luo chain, integrated Kocuk--Luo
   chain, final spatial certificate, and original-AC physical checks. A budget-
   stopped covering tree may retain a valid anytime lower bound while its run
   remains PARTIAL.

## Evidence Hierarchy

| Tier | Authoritative artifact | Defensible conclusion |
| --- | --- | --- |
| Deterministic core | `results/experiments/pglib_case14_pst4_matched_cut_transfer_matrix_order2-face3-i19-r6-certificate-core4-native-current-3600s.json` | Four zero-cost PSTs select `(-1,-1,1,1)`; LB/UB `2176.139426900/2176.139429977`; relative gap `1.414e-9`; independent 81-vector tap and objective agree; strict Luo, integrated Kocuk--Luo, three-node certificate, and AC physics PASS; 19 full oracles and 24 combined touches out of 81. |
| Robust core | `results/experiments/pglib_case14_pst4_comparators_transfer-multiscenario3-combined-certificate-core4.json` | Three scenarios and TV radius `0.1` select the same nonzero tap as B1; M LB/UB `2180.813739151/2180.813754347`; relative gap `6.968e-9`; strict/integrated/nine-node/AC gates PASS; 19 full oracles and 25 combined touches out of 81. |
| Transfer mechanism | `results/experiments/pglib_case14_pst4_pure_transfer_ablation.json` and `results/experiments/pglib_case57_pst4_pure_transfer_ablation_v1.json` | On case14, fractional inherited-partition reanchoring closes where baseline and Pareto remain open; on case57, native Pareto replaces one complete oracle. The two pure families are complementary; no hybrid master is credited. |
| Physical mechanism | `results/experiments/pglib_case14_pst4_physical_interpretation_v1.json` | The selected tap reduces active loss by `1.5337%` and objective by `1.9410` through loop-flow rerouting. Peak loading rises but remains within its rating, so peak-loading relief is explicitly not claimed. |
| Additional network | `results/experiments/pglib_case57_pst4_comparators_case57-pst4-tap3-eps1pct-complete-cert1200s-core4.json` | The M row closes the declared 1% target at `0.5575%`, with strict/integrated/AC gates passing and three combined touches out of 81. The aggregate file remains PARTIAL because it does not provide B1 truth; exact tap identity is not claimed. |
| Additional robust network | `results/experiments/pglib_case57_pst4_multiscenario3_requested_epsilon_closure_v1.json` | Three-scenario M closure passes at `0.5893%`; the independent B2 interval overlaps but its strict AC-status label is PARTIAL. |
| Realistic PST range | `results/experiments/pst_13tap_physical_final_v4.json` and `results/experiments/case30_13tap_original_ac_benefit_certificate_v1.json` | Two 13-position, `2.5`-degree PSTs select feasible `(10,0)` degrees with 38/169 combined touches; an independent original-AC ceiling proves benefit over zero tap above 100 objective units. Strict Luo, integrated Kocuk--Luo, B2 corroboration, and complete fixed-tap intervals remain PARTIAL or false. |
| Held-out policy value | `results/experiments/pglib_case30_pst2_dro_stress_formal-v1-s2111-s3111.json` | On 36 disjoint test batches, the DRO policy's paired conditional-CVaR95 difference has mean `-0.08502` and 95% interval `[-0.08843,-0.08161]`, while mean cost rises `0.02779`. This is feasible-policy evidence, not globally certified out-of-sample AC cost. |

## Power-Systems Review Questions

1. Do the PST admittance equations use the correct phase-shift sign at both
   branch ends, and does zero tap reduce exactly to the ordinary branch model?
2. Are all reported PSTs on cycles, zero cost, and physically capable of the
   stated loop-flow redistribution?
3. Do the selected-tap original-AC audits cover active/reactive balance,
   voltages, generation, angle differences, and both-end thermal limits?
4. Is the reported case14 mechanism supported by losses and branch flows, or
   merely by an objective change?
5. Are the controlled load-redistribution scenarios useful stress mechanisms
   despite not being calibrated utility forecasts?
6. Is the 13-position case30 claim correctly limited to far-tap feasibility,
   certified zero-to-selected benefit, and factorized access?
7. Which single-period, base-topology assumptions most limit practical value,
   and are those limitations stated prominently enough?

## Global-Optimization Review Questions

1. Is every pOBBT or leaf row globally valid on its stated selector/leaf
   domain, rather than a fixed-incumbent scalar promoted across taps?
2. Does every partial spatial tree retain a complete root-box cover, including
   terminal, bound-pruned, frontier, and failed-refinement leaves?
3. Does the CGLP lower-bound all pure points of the product one-hot domain
   without materializing the Cartesian vector disjunction?
4. Is total-variation aggregation exact and applied to scenario-valid rows
   with consistent probability conventions?
5. Are the anytime theorem and finite-convergence theorem separated by their
   exact-oracle assumptions?
6. Can any independent truth or screening result enter the active M master or
   select its cuts?
7. Do the reported PASS/PARTIAL labels match all mandatory dual, CGLP,
   coverage, gap, and AC checks rather than only the apparent master interval?

## Required Review Output

For every finding, report severity (`P0`, `P1`, or `P2`), the exact manuscript
claim/equation/table, the contradicting or missing evidence, and the smallest
scientifically valid repair. A recommendation for another heavy experiment is
actionable only if it names an unsupported manuscript claim that cannot be
resolved by narrowing or existing frozen evidence.

| ID | Severity | Lens | Claim/equation/table | Evidence inspected | Finding | Required repair |
| --- | --- | --- | --- | --- | --- | --- |
| R1 |  |  |  |  |  |  |

The reviewer should finish with one of: `NO_P0`, `P0_FOUND`, or
`INSUFFICIENT_EVIDENCE_TO_REVIEW`, plus a short submission recommendation.

## Fast Integrity Check

From the repository root, the standard-library verifier should return
`PASS_FROZEN_ARTIFACT_INTEGRITY` without solving an optimization problem:

```bash
python experiments/verify_tpwrs_release.py
```

The exact-environment claim and solver-backed regression commands are listed
in `README.md`. Heavy publication experiments should not be rerun merely to
review the paper.

## Post-Freeze Development Note

The later case14 four-PST, 13-position order-two training run is recorded in
`docs/reviews/2026-07-22-case14-order2-delta-review.md`. It is a preregistered
`PARTIAL_ORDER2_TRAINING_NO_GO` development result, not formal manuscript
evidence. It does not change the frozen paper boundary and does not authorize
formal scenarios, B2, finalization, or a longer retry.
