# TPWRS Evidence and Claim Audit

Date: 2026-07-21

Audit scope: the two papers and mathematical mainline under `literature/`, the
PST physical specialization, the current implementation and tests, the frozen
case14/case57 certificates, the preregistered 13-position case30 run, and the
current manuscript worktree. This is a read-only manuscript review. It does not
edit or silently stage the manuscript files.

## Executive Decision

The core mathematical mechanism is implemented and solver-backed. It is not a
collection of isolated Edge-SOC, AT-envelope, OBBT, or CGLP smoke tests: the
case14 deterministic and nonzero-radius rows execute the factorized master,
original-AC upper oracle, Kocuk spatial lower oracle, leaf dual export, Luo
scenario CGLP, worst-distribution aggregation, and final master certificate as
one loop. The requested-epsilon case57 rows provide an additional-network
certificate.

The realistic 13-position extension is not a complete method certificate. Its
far tap, original-AC feasibility, factorized nonenumeration, and physical
benefit now have positive evidence, but strict Luo and integrated Kocuk-Luo
remain `PARTIAL`; independent B2 does not corroborate the selected policy. The
correct overall label therefore remains `PARTIAL_13TAP_FINAL_PHYSICAL_V4_EVIDENCE`.

The highest-value next action is not another heavy run. It is to repair the
paper's claim/evidence alignment, add two omitted nearest-prior-art strands,
seal the finalizer correction and release manifest, and then run independent
power-system, methodology, and adversarial reviews. A new heavy experiment is
justified only if one of those reviews identifies a specific claim that cannot
be supported by the already frozen evidence.

## Requirement-By-Requirement Map

The status column distinguishes implementation closure from the realistic
13-position extension. `PASS (core)` means the requirement is exercised in a
complete case14 and/or case57 end-to-end certificate. It does not promote the
13-position row.

| ID | Theory requirement | Implementation | Authoritative verification | Status |
| --- | --- | --- | --- | --- |
| P1 | PST tap is a first-stage discrete one-hot decision | `matpower_network.py`, `matpower_luo_master.py` | factorized-selector tests; E1/E4/E11b artifacts | PASS (core and 13-position) |
| P2 | PST has zero direct tap cost | model objective and experiment registrations | artifact input ledgers and zero-cost gates | PASS |
| P3 | Fixed tap enters the second-stage AC equations with the correct phase-shift sign | `matpower_network.py`, `matpower_acopf.py`, `matpower_perspective.py` | `test_pst_tap_bridge.py`, `test_matpower_conventions.py`, `test_ac_pf_tap.py` | PASS |
| P4 | Zero shift reduces to the ordinary branch equations | same physical bridge | convention and fixed-tap AC tests | PASS |
| P5 | PST is on a cycle and the optimum is nonzero | topology loader and experiment registrations | ring demo, E1/E4, E14 | PASS |
| K1 | Lifted edge minor and SOC outer approximation | `matpower_kocuk.py`, `edge_soc.py` | Kocuk-node and edge-cut validity tests | PASS (core) |
| K2 | EC and AT envelopes are recomputed on constant node boxes | `matpower_kocuk.py`, `matpower_spatial_bnb.py` | analytic AT and spatial-node tests | PASS (core) |
| K3 | Type-2/3 cycle consistency is represented by cycle/angle separation | `matpower_cycle.py`, `matpower_kocuk.py` | SEP(M), SEP(M_C^D), SEP(S), cycle-scheduler tests | PASS (core) |
| K4 | Ordinary OBBT and dual reuse strengthen the same spatial box | `matpower_kocuk.py`; native reusable Gurobi OBBT workspace | Kocuk-node OBBT reuse and dual-improvement tests | PASS (core) |
| K5 | Spatial branching uses solver lower bounds, AC feasible upper bounds, and `c/s` bisection | `matpower_spatial_bnb.py` | solver-backed multi-node certificates and E1/E4/E11b | PASS (core); E14 branching subcheck PASS |
| K6 | Terminal and bound-pruned leaves cover the original root box | `spatial_tree.py`, `matpower_spatial_bnb.py` | coverage certificates and missing-child/overlap negative tests | PASS (core) |
| L1 | Master contains first-stage selectors and recourse epigraph variables, not AC states | `matpower_luo_master.py` | master-structure tests and artifact row ledgers | PASS (core and 13-position) |
| L2 | Every scenario recourse call fixes the current first-stage choice | `matpower_luo.py` | strict-loop tests and oracle traces | PASS (core) |
| L3 | Every exported leaf row is backed by conic dual feasibility and a strong-duality audit | `matpower_leaf_parametric.py` | leaf-bundle tests and dual-leaf artifact fields | PASS (core); PARTIAL E14 strengthening |
| L4 | Covering leaf epigraphs are convexified by a scenario CGLP | `matpower_cglp.py`, `matpower_leaf_parametric.py` | factorized CGLP all-pure-point tests and strict artifacts | PASS (core); PARTIAL E14 |
| L5 | Scenario cuts are aggregated with an exact worst-distribution oracle | `total_variation.py`, `matpower_luo.py` | TV primal/dual tests and E4 robust certificate | PASS (core) |
| L6 | Aggregated lower cuts are enforced by the master and drive later first-stage choices | `matpower_luo.py`, `matpower_luo_master.py` | strict master/cut/oracle traces; no upfront truth access | PASS (core); PARTIAL E14 |
| L7 | Partial-tree validity is separated from exact-oracle finite convergence | theorem/claim-integrity surfaces | `test_claim_integrity.py`, `test_readiness.py`, artifact statuses | PASS |
| O1 | pOBBT lower and upper cuts have the correct selector-affine signs | `parametric_obbt.py`, `matpower_obbt.py` | all-selector validity and sign tests | PASS |
| O2 | A fixed-incumbent OBBT constant is never exported as a global master argument | same modules | explicit rejection/counterexample tests | PASS |
| O3 | First-stage/recourse products are reformulated rather than left bilinear | `matpower_perspective.py` | perspective exactness and fractional-anchor validity tests | PASS |
| T1 | Product-one-hot encoding is additive and does not materialize the Cartesian tap set | `matpower_network.py`, `matpower_perspective.py`, `matpower_luo_master.py` | selector-layout tests and artifact firewalls | PASS |
| T2 | Inherited leaf partitions may be re-solved at current/core/face references without changing AC physics | `matpower_leaf_parametric.py`, `matpower_cut_transfer.py` | transfer-matrix and pure-family ablation artifacts | PASS (core) |
| U1 | Feasible original-AC points, not SOCP points, define upper bounds | `matpower_acopf.py`, `matpower_luo.py` | AC residual/limit audits in E1/E4/E11b/E14 | PASS |
| U2 | PASS/PARTIAL status cannot be promoted by a small master gap alone | `claim_integrity.py`, `readiness_registry.py` | claim-integrity tests and E14 finalizer | PASS |

No required mathematical-mainline item is missing from the implementation
surface. The unresolved issue is not a missing module. It is failure of all
mandatory dual/CGLP rows to complete within the frozen E14 run, which correctly
keeps the 13-position strict and integrated gates partial.

## Frozen Evidence Ledger

### Complete theorem-bearing evidence

1. Case14, four PSTs, three taps, deterministic: M and the independent 81-vector
   audit select `(-1,-1,1,1)`; M certifies
   `[2176.1394268999375, 2176.1394299767303]`; strict Luo, integrated
   Kocuk-Luo, spatial branching, and original AC all pass. Full recourse is
   called at 19 of 81 vectors.
2. Case14, four PSTs, three scenarios, TV radius 0.1: M and B1 select the same
   nonzero policy; the interval is
   `[2180.813739151421, 2180.8137543469065]`; strict Luo, integrated
   Kocuk-Luo, the nine-node final certificate, and all-scenario AC physics pass.
3. Case57, four PSTs, three taps: the M row closes its declared 1% target at
   0.557467% with strict/integrated/final-spatial/AC gates passing and 3 of 81
   combined touches. Its independent MIQCP interval overlaps but the tap differs,
   so the safe claim is objective closure, not unique tap identity.
4. Case57, four PSTs, three scenarios: M closes the declared 1% target at
   0.589336% with one full tap and all M gates passing. B2 supplies an
   overlapping physical interval but retains a partial strict comparator label.

### Realistic-range evidence

The final V4 case30 run uses two 13-position PSTs, `2.5` degrees per step,
`+/-15` degrees, zero direct tap cost, four congestion scenarios, and TV radius
0.1. M selects `(4,0)`, i.e. `(10,0)` degrees, with interval
`[6721.195620286526, 6721.195815958056]` and 38 of 169 combined touches. The
selected original-AC points are physical and the final spatial branching check
passes. Strict Luo and integrated Kocuk-Luo remain partial.

The later preregistered fixed-zero-tap original-AC certificate is positive:
every scenario is globally infeasible below
`6821.195815958052 = U_(4,0)^AC + 100`. Therefore the conservative zero-to-far
benefit is strictly greater than 100, versus an M certificate width of
`0.000195671530491`; the benefit/width ratio is 511060.55. This repairs the
physical-benefit subclaim only. It does not repair strict Luo, integrated
Kocuk-Luo, B2, or the original six-gate finalizer status.

## Literature Positioning Audit

The narrow novelty statement remains plausible after the current search:

> A factorized discrete PST first stage receives globally valid cuts obtained
> from selector-affine dualization and Luo-type convexification of covering
> Kocuk spatial AC leaf epigraphs.

The paper must not broaden this into "the first global two-stage ACOPF method"
or "the first global discrete ACOPF method." Two particularly close strands
are currently missing or under-emphasized:

1. Phan and Ghosh, *Two-Stage Stochastic Optimization for Optimal Power Flow
   Under Renewable Generation Uncertainty*, ACM TOMACS 24(1), 2014,
   DOI `10.1145/2553084`. It develops global outer-approximation schemes for a
   two-stage nonconvex AC stochastic program under structural zero-duality-gap
   assumptions. The distinction is its continuous generation first stage and
   subgradient construction, not a factorized discrete PST master or spatial
   leaf CGLP. This paper must be cited and confronted directly.
2. Lan et al., *Stochastic Optimization for AC Optimal Transmission Switching
   with Generalized Benders Decomposition*, IJEPES 133, 2021,
   DOI `10.1016/j.ijepes.2021.107140`. It has a two-stage stochastic discrete
   network decision and a GBD inner loop based on a convex AC relaxation, then
   original-AC validation. The distinction is that the present work exports
   solver-backed spatial lower certificates for the original nonconvex AC
   recourse rather than treating a relaxed inner problem plus validation as the
   global certificate.

The existing manuscript correctly discusses Kocuk, Luo-Mehrotra, Aigner,
Jabr, McNamara, Tu, MUSE-BB, Li-Cui, Zhong-Cui-Nie, and Yin-Charitopoulos. The
latest primary sources do not invalidate the narrow novelty statement, but they
make a broad "first two-stage/global AC" statement indefensible.

Primary-source links used in this audit:

- https://doi.org/10.1145/2553084
- https://doi.org/10.1016/j.ijepes.2021.107140
- https://doi.org/10.1287/ijoc.2023.1270
- https://doi.org/10.1109/TPWRS.2024.3442088
- https://doi.org/10.1109/TPWRS.2020.3002189
- https://doi.org/10.1007/s10898-025-01489-2
- https://doi.org/10.1007/s10107-025-02288-z
- https://doi.org/10.69997/sct.151562

## Claim-Evidence Findings

### P0: the manuscript understates a newly certified E14 benefit

The current draft and asset register still say the 13-position benefit is only
an incumbent comparison and is not certified. That was true for the original
full-gap finalizer, but is contradicted by
`case30_13tap_original_ac_benefit_certificate_v1.json`.

The stale locations include the abstract, Contribution 4, the 13-position
subsection, the breadth-table footnote, the experiment-limitations discussion,
the conclusion, E14 in the asset register, and its submission-blocker text.
The corrected claim must say both of the following:

- physical benefit over zero tap is independently certified to be strictly
  greater than 100 and therefore greater than the M certificate width;
- strict Luo and integrated Kocuk-Luo for the 13-position M execution remain
  partial, so the row is not a complete 13-position method certificate.

### P0: two nearest prior-art strands must be added

Omitting Phan-Ghosh and the stochastic AC-OTS GBD paper invites a predictable
novelty objection. Adding them strengthens rather than weakens the paper because
the distinction can be stated precisely at the cut-construction level.

### P1: the release source must reproduce the recorded finalizer semantics

The original preregistered finalizer called the one-tap-only `BASELINE` audit
with three taps. The recorded artifact was produced by the logged semantic
correction to multi-tap `TRUTH`. The checked-in source remains byte-for-byte
frozen so that the immutable preregistration still verifies. A separate release
erratum must preserve that original hash while supplying and hash-sealing a
reproducible corrected entry point. This is a release correction, not a theory,
solver, threshold, or physical-model change.

### P1: representation and access claims must stay separate

"Does not materialize the Cartesian tap domain" is a representation claim.
The number of complete tap vectors touched by full or reference oracles is a
different computational claim. Both are currently reported and must remain
separate; a factorized master does not by itself prove sub-Cartesian oracle
growth.

### P1: exactness language must retain tolerances and assumptions

The practical method may be called epsilon-global only when the valid lower
bound, original-AC upper bound, and every mandatory certificate close at the
declared epsilon. The finite-convergence theorem is conditional on exact
incumbent recourse, exact worst distribution, and a cut tight at the incumbent.
The partial-tree theorem supplies a valid anytime lower bound, not finite
convergence. The draft currently preserves this distinction and should not
compress it during shortening.

## Submission Risk Assessment

1. **Central contribution: supportable.** The cut-transfer junction between a
   discrete PST master and spatial nonconvex AC recourse is specific and not
   subsumed by the reviewed prior art.
2. **Mathematical correctness: strong in declared scope.** The requirement map,
   negative tests, and complete core artifacts cover the full lower-bound chain.
3. **External validity: the main reviewer risk.** Exact theory-bearing closure
   is concentrated in three-level case14/case57 rows. The 13-position row now
   proves a meaningful far-tap physical benefit and nonenumerative access, but
   not strict/integrated method closure. This must be presented as deliberate
   boundary evidence, not hidden.
4. **Computational superiority: only a scoped claim.** Case14 gives a positive
   within-instance oracle/time result and case57 gives low access; negative
   scale rows prevent a broad superiority claim. This honesty is an asset if
   the paper sells certification and transfer rather than universal speed.
5. **Reproducibility: technically strong but release-incomplete.** Hashes,
   firewalls, solver boundaries, and status semantics are unusually detailed.
   Untracked evidence/manuscript outputs, placeholder metadata, the finalizer
   erratum, and the public URL still block a release-ready package.

There is no defensible way to guarantee a greater-than-60% acceptance
probability. The technical package can plausibly enter that range only after
the P0/P1 items are closed and independent reviewers accept the deliberately
narrow claim. Additional undirected compute is less likely to improve the
decision than those actions.

## Next Actions, In Order

1. Update only the stale E14 benefit language, preserving the `PARTIAL` strict
   and integrated labels.
2. Add Phan-Ghosh and Lan et al. to the related-work table and explicitly state
   the cut-level distinction.
3. Record the finalizer `BASELINE` to `TRUTH` erratum, refresh the release
   manifest, and ensure all cited evidence artifacts are tracked.
4. Run independent power-system, methodology/global-optimization, and
   adversarial reviews against the frozen manuscript and evidence ledger.
5. Run the final claim/reference integrity gate and render the release PDF only
   after author, affiliation, funding, and repository metadata are supplied.
6. Do not authorize another heavy experiment unless a reviewer identifies one
   concrete missing claim that cannot be removed or narrowed.

## Verification Record

- The 260-test theory-to-code surface initially returned 257 passes and three
  failures caused by tests mocking the retired per-objective perspective OBBT
  function instead of the frozen reusable native-Gurobi workspace.
- The three tests were updated to exercise the reusable path, including its
  Clarabel recovery behavior and shared wall deadline. The affected test file
  now passes `20` tests and `194` subtests.
- The frozen-finalizer, theory-mainline, claim-integrity, readiness, and
  perspective-OBBT regression set passes `52` tests and `219` subtests.
- The finalizer source remains at its preregistered hash; the need for a
  separately hash-sealed `TRUTH` release erratum is recorded as a P1 blocker.

## Post-Audit Resolution

The P0 claim-alignment items and the P1 finalizer-release item have now been
closed without changing the theory or solver architecture. Revision 2 states
the E14 split scope consistently, cites and distinguishes Phan--Ghosh and Lan
et al., and compiles without undefined citations or references. The immutable
preregistered finalizer remains at hash `f81ec413...40038`; a separately
hash-sealed entry point differs only in its non-overwriting output path and the
required multi-tap `TRUTH` audit literal. The refreshed technical manifest
verifies 28 evidence files and ten support/protocol files and records E14 as
physical-benefit/nonenumeration PASS with strict-method closure PARTIAL.

Remaining submission work is independent power-system, methodology, and
adversarial review plus user-supplied author, affiliation, funding, and public
repository metadata. No additional undirected heavy experiment is authorized
by this audit.

Final audit verdict: **technical core PASS in its declared cases; realistic
13-position extension PARTIAL; manuscript/release MAJOR REVISION before
submission; no further heavy run currently authorized.**
