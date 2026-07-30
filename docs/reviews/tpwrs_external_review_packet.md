# TPWRS External Review Packet

Purpose: give an independent power-systems reviewer and an independent global-
optimization reviewer a short, auditable path through the manuscript, theory,
and frozen evidence. This packet does not ask a reviewer to rerun a heavy
publication experiment and is not itself evidence of independent review.

## Manuscript Identity and Boundary

- working title: *Globally Certified Two-Stage Discrete Phase-Shifting
  Transformer Optimization with Nonconvex AC Recourse*;
- intended venue: *IEEE Transactions on Power Systems*;
- tracked manuscript source: `manuscript/pst_kocuk_luo_tpwrs_draft.tex`;
- local review PDF, generated from that source and intentionally ignored by
  Git: `manuscript/pst_kocuk_luo_tpwrs_draft.pdf`;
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
Complete two-PST 13-position closure is additionally claimed on case30 using
a deterministic value certificate and a four-scenario strict/integrated core
on the same physical setting. Four-PST 13-position closure, broad scalability,
and universal speed superiority are not claimed.

## Recommended Reading Order

1. Build `manuscript/pst_kocuk_luo_tpwrs_draft.tex` with `latexmk -pdf`, then
   read `manuscript/pst_kocuk_luo_tpwrs_draft.pdf` for the contribution and
   claimed scope.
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

## Claim-to-Math-to-Evidence Locator

The page numbers below refer to the current 12-page build. The asset register
contains the longer requirement ledger; this table is the shortest route for
challenging each mathematical link rather than reviewing isolated modules.

| Mathematical link and provenance | Manuscript locator | Primary code | Verification and frozen evidence |
| --- | --- | --- | --- |
| Zero-cost, factorized discrete first stage (mainline Sec. 1.1) | (1)--(4), p. 2; master (33), p. 4 | `src/pst_decomp/matpower_network.py`; `src/pst_decomp/matpower_luo_master.py` | `tests/test_matpower_factorized_selector.py`; E1, E4 |
| Exact tap admittance and DistFlow zero-shift specialization (PST DistFlow note) | (5)--(12), pp. 2--3 | `src/pst_decomp/matpower_network.py`; `src/pst_decomp/matpower_perspective.py`; `src/pst_decomp/matpower_acopf.py` | `tests/test_pst_tap_bridge.py`; `tests/test_matpower_conventions.py`; `tests/test_ac_pf_tap.py`; E12 |
| Original nonconvex AC recourse, total-variation ambiguity, and two-stage objective (mainline Sec. 1.2) | (13)--(15), p. 3 | `src/pst_decomp/matpower_acopf.py`; `src/pst_decomp/total_variation.py`; `src/pst_decomp/matpower_luo.py` | `tests/test_matpower_acopf.py`; `tests/test_matpower_multiscenario_direct.py`; E4, E11h |
| Selector-affine product-simplex bridge (physical patch plus mainline Sec. 9.8) | (17)--(18), p. 3; Proposition 1, p. 5 | `src/pst_decomp/matpower_perspective.py`; `src/pst_decomp/matpower_network.py` | `tests/test_matpower_factorized_perspective.py`; `tests/test_matpower_factorized_selector.py`; E1 |
| Kocuk edge/cycle node relaxation, EC/AT envelopes, and valid SOCP lower bound (Kocuk; mainline Secs. 1.3 and 9.9) | (19)--(21), p. 4 | `src/pst_decomp/matpower_kocuk.py`; `src/pst_decomp/matpower_cycle.py` | `tests/test_matpower_kocuk_node.py`; `tests/test_edge_soc_cut_validity.py`; `tests/test_at_envelope_analytic.py`; E1 |
| Selector-parametric lower/upper OBBT, with no fixed-tap scalar promoted globally (mainline Sec. 2 and Secs. 9.2--9.3) | (22)--(24), p. 4; Proposition 2, p. 5 | `src/pst_decomp/parametric_obbt.py`; `src/pst_decomp/matpower_obbt.py` | `tests/test_parametric_obbt_global_validity.py`; E1 |
| Spatial branching and a complete terminal/frontier/pruned leaf cover of the original AC box (Kocuk; mainline Sec. 3 and Secs. 9.4--9.6) | (25), p. 4; Algorithm 1 lines 7--8, p. 6 | `src/pst_decomp/matpower_spatial_bnb.py`; `src/pst_decomp/spatial_tree.py` | `tests/test_ring_solver_backed_spatial_bnb.py`; `tests/test_spatial_tree.py`; E1, E4, E11b |
| Solver-backed leaf dual rows, dual feasibility, and strong-duality acceptance (mainline Sec. 4.1 and Sec. 9.7) | (26)--(27), p. 4; Proposition 3, p. 5 | `src/pst_decomp/matpower_leaf_parametric.py` | `tests/test_matpower_leaf_parametric.py`; E1, E4 |
| Factorized Luo--Mehrotra leaf-epigraph CGLP, without a Cartesian tap-vector disjunction (Luo--Mehrotra; mainline Secs. 4.2--4.3) | (28)--(30), p. 4; Proposition 4, p. 5 | `src/pst_decomp/matpower_cglp.py`; `src/pst_decomp/matpower_leaf_parametric.py` | `tests/test_matpower_factorized_cglp.py`; E1, E4 |
| Exact worst-distribution oracle, scenario-row aggregation, and master cut direction (Luo--Mehrotra; mainline Sec. 5 and Sec. 9.1) | (31)--(33), p. 4; Proposition 5, p. 5 | `src/pst_decomp/total_variation.py`; `src/pst_decomp/matpower_luo.py`; `src/pst_decomp/matpower_luo_master.py` | `tests/test_luo_mehrotra_decomposition.py`; `tests/test_matpower_multiscenario_direct.py`; E4, E11h |
| Inherited-partition fractional reanchoring: new dual rows, unchanged spatial cover and AC model (mainline cut reuse/strengthening) | (34)--(35), p. 5; Corollary 1, p. 5 | `src/pst_decomp/matpower_cut_transfer.py`; `src/pst_decomp/matpower_luo.py` | `tests/test_matpower_cut_transfer.py`; E3, E11d |
| Strict outer loop, AC upper bounds, anytime lower bound, finite convergence assumptions, and epsilon certificate (Luo--Mehrotra plus Kocuk cover; mainline Secs. 7 and 9.10) | Algorithm 1 and Theorems 1--2, p. 6; (36), p. 6 | `src/pst_decomp/matpower_luo.py`; `src/pst_decomp/matpower_luo_master.py`; `src/pst_decomp/claim_integrity.py` | `tests/test_matpower_luo_decomposition.py`; `tests/test_claim_integrity.py`; E1, E4, E11b |
| Physical mechanism, realistic-range boundary, and PASS/PARTIAL semantics | Tables II--VIII, pp. 7--11 | `src/pst_decomp/matpower_physical_interpretation.py`; `src/pst_decomp/readiness_registry.py` | `tests/test_matpower_physical_interpretation.py`; `tests/test_readiness.py`; E12, E14 |

Together these rows cover mathematical mainline Sections 1--5, the complete
outer loop, and every self-audit item 9.1--9.10. They also expose the only
physical specialization: the zero-cost PST selector is first stage and its
exact admittance enters every second-stage model. No additional surrogate
physics or hybrid master is part of the claimed method.

## Claim-Boundary Cross-Check

The abstract, contribution list, experiment-scope discussion, and conclusion
must use the same evidence boundary: complete Kocuk--Luo closure is claimed
for the core case14 rows and declared-epsilon M closure for case57. On
case30, deterministic profile A certifies a ten-degree zero-cost choice and
more than five-percent original-AC value; the four-scenario row on the same
case, placement, domain, and selected tap certifies strict Luo, integrated
Kocuk--Luo, branching, original-AC physics, and 38/169 factorized access.
No fresh robust zero-tap benefit or agreeing B2 comparator is inferred.
Case118 supplies a strict/integrated 1800-second boundary at `4.030%`, not a
complete large-network certificate. None claims four-PST 13-position closure,
broad large-network superiority, exact tap identity on case57, or globally
certified held-out AC cost.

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
| Realistic PST range | `results/experiments/case30_13tap_publication_evidence_final_v1.json` | On one common case30 physical setting, deterministic profile A certifies a ten-degree zero-cost choice and more than five-percent original-AC value; the four-scenario robust row closes `[6721.1956203,6721.1958160]`, passes strict Luo, integrated Kocuk--Luo, branching and AC, and touches 38/169 vectors. Fresh robust zero-benefit and agreeing B2 are not claimed. |
| Four-PST realistic-range boundary | `results/experiments/case14_13tap_fresh_deterministic_m_trajectory_gate_v1.json` | Removing the zero-infeasible anchor restores strict/integrated M, 58 CGLPs, complete leaf duals, and physical AC, but the interval remains `[2407.14654,3481.61721]` (`30.861%`) at zero. The paired two-scenario trajectory has no incumbent. This is a cross-tap migration boundary, not closure. |
| Large-network boundary | `results/experiments/case118_full13_m_trajectory_gate_v1.json` | On case118 with four 13-position PSTs, the 1800-second M trajectory selects a physical nonzero tap, passes strict Luo and integrated Kocuk--Luo, forms 74 CGLPs with zero missing leaves, and touches 10/28561 vectors. Its `4.030%` interval and absent final branching certificate keep the row `PARTIAL / NO_GO`. |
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
6. Does the paired case30 evidence correctly separate deterministic
   zero-to-selected value from four-scenario strict/integrated closure, without
   transferring a fresh robust benefit or B2-agreement claim?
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

The final case14 four-PST, 13-position campaign remains development evidence,
not closure. Allowing exact zero-tap infeasibility exposes a genuine
ten-degree AC-restoration mechanism and a fresh two-scenario bridge with two
strict 1067-cut roots. Its one-hour M trajectory nevertheless evaluates 236
vectors without finding an incumbent and forms no CGLP. A causal deterministic
ablation removes only the zero-infeasible anchor: strict Luo, integrated
Kocuk--Luo, 58 CGLPs, complete leaf duals, and AC physics then pass, but M
retains zero at a `30.861%` gap. Thus the current boundary is weak cross-tap
lower-bound migration on the four-by-thirteen master, not missing physical
case construction. No formal M, B2, or finalizer is released, and this row
must not replace the complete three-position case14 evidence.

Subsequent case30 work supersedes the old realistic-range boundary in this
packet. The authoritative combined artifact is
`results/experiments/case30_13tap_publication_evidence_final_v1.json` with
status
`PASS_CASE30_DETERMINISTIC_VALUE_AND_ROBUST_CORE__B2_PARTIAL`.

The final case118 scale campaign remains development evidence. The sparse
three-level gate is `NO_GO`; the distinct four-PST, 13-position trajectory
passes strict Luo and integrated Kocuk--Luo but stops at `4.030%` without a
final branching certificate. It is a useful large-network boundary, not
closure, and does not release a longer formal run.
