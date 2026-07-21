# TPWRS Three-Lens Internal Review

Date: 2026-07-21

Review status: internal adversarial simulation, not an independent external
peer review. The review uses the frozen V4 theory and solver architecture, the
sealed evidence manifest, the current manuscript, and the solver-backed test
suite. It does not authorize or reinterpret a new optimization run.

## Executive Decision

No remaining P0 mathematical, physical-model, or claim-evidence defect was
found after the corrections recorded below. The central contribution is
technically supportable: complete case14 deterministic and robust runs execute
the factorized master, original-AC upper oracle, Kocuk spatial lower oracle,
covering leaf dual export, Luo scenario CGLP, exact ambiguity aggregation, and
final master certificate as one loop. The case57 rows add requested-epsilon
network breadth.

The 13-position case30 experiment must retain its split status. It certifies a
far nonzero tap, original-AC feasibility, benefit over zero tap, and
nonenumerative access, but strict Luo and integrated Kocuk--Luo remain
`PARTIAL`, and B2 does not corroborate the selected tap. It is physical-value
and boundary evidence, not a realistic-range complete-method certificate.

The technical package is ready for targeted external human review. It is not
yet ready for final upload because author metadata, affiliations, funding, and
the public artifact URL are absent. A numerical probability of TPWRS
acceptance cannot be certified internally; the remaining reviewer risk is
predominantly external validity and positioning rather than an unimplemented
mathematical module. No additional heavy optimization run is justified unless
an external reviewer identifies a specific unsupported claim.

## Power-System Lens

### Findings that pass

- Every reported PST is placed on a network cycle, carries zero direct tap
  cost, and enters the second-stage equations through fixed complex tap
  admittances with the tested MATPOWER sign convention.
- Original-AC feasible points, rather than SOCP points, supply upper bounds.
  The reported points pass nodal active/reactive balance, voltage, generator,
  angle, and both-end thermal-limit audits.
- The primary case14 result has an interpretable physical mechanism: the
  nonzero policy redirects loop flow and reduces losses and quadratic
  generation cost without violating loading limits.
- The case30 extension uses 13 positions at 2.5 degrees per step over
  plus/minus 15 degrees. Zero tap remains feasible, while the selected
  `(10 degrees, 0 degrees)` policy is original-AC feasible.
- The case30 pressure profiles preserve total active load and bus power factor.
  Their two extreme profiles were chosen by a frozen DC-only screen before any
  AC/SOCP feedback, limiting post-hoc policy selection.
- A preregistered original-AC ceiling test proves the case30 zero-to-selected
  benefit is strictly above 100 PGLib objective-cost units, more than
  `5.11e5` times the M interval width.

### Residual P1 risks

- All studies are single-period, base-topology ACOPF. They do not establish
  unit-commitment, ramping, reserve, corrective-control, or N-1 performance.
- The case30 scenarios are controlled load redistributions, not a calibrated
  utility forecast. They establish a reproducible congestion mechanism, not a
  field-frequency claim.
- PGLib quadratic objective values are benchmark cost units, not settlement
  dollars. The manuscript now states this explicitly.
- Exact realistic-range method closure is not demonstrated: case30 strict Luo
  and integrated Kocuk--Luo are partial. This boundary is visible in the
  abstract, dedicated table, breadth table, limitations, and conclusion.

## Global-Optimization Lens

### Certificate chain

1. The first-stage domain is a product of one-hot PST blocks and is never
   materialized as a Cartesian-vector disjunction in the master.
2. Integer selectors activate exact tap coefficients; the fractional bridge
   keeps conic matrices fixed and selector dependence affine on the right-hand
   side.
3. Kocuk-type SOCP nodes provide valid lower relaxations over spatial boxes;
   every terminal and frontier leaf remains in the cover.
4. Selector-parametric OBBT and leaf rows use dual feasibility, not anchor-only
   scalar bounds, so their stated global or leaf-local domains are preserved.
5. The factorized CGLP lower-bounds every covering leaf over the product
   simplex. Exact total-variation aggregation then yields a valid master row.
6. Original-AC feasible points provide upper bounds, and the final spatial,
   dual, CGLP, aggregation, and physical audits determine PASS versus PARTIAL.

No sign, coverage, or aggregation gap was found in this chain. The manuscript
now uses `z^*=\min` and the same `\mathcal P_\rho` notation throughout. The
finite-convergence theorem remains explicitly conditional on exact incumbent
recourse, exact ambiguity maximization, and an incumbent-tight scenario cut.
Partial covering trees support the anytime lower-bound theorem only; the paper
does not transfer finite convergence to a budget-stopped tree.

The V4 inherited-partition reanchor does not change AC equations or spatial
boxes. It only selects additional dual-feasible rows from the same
selector-affine leaf SOCP at fractional product-simplex references. The matched
ablation, rather than Pareto row count, supports the cross-tap-strength claim.
The representation claim and the measured tap-access claim remain separate.

## Adversarial Claim Lens

The following predictable reviewer objections were checked and repaired:

- The frozen manifest commit in the manuscript was stale and is now
  `fe1c58d`, matching the sealed reproducibility package.
- The case30 benefit language now distinguishes the passed independent
  physical certificate from the still-partial strict method closure.
- Phan--Ghosh's two-stage nonconvex stochastic ACOPF and Lan et al.'s
  stochastic AC transmission-switching GBD are cited and confronted directly.
- The nearest-prior-art claim is narrow: selector-affine Kocuk covering-leaf
  rows are convexified through a Luo scenario CGLP and transferred to a
  factorized discrete PST master. The paper does not claim to be the first
  global two-stage ACOPF or the first global discrete ACOPF method.
- The immutable preregistered finalizer and the release-only `TRUTH`-mode
  erratum are both hash-sealed; the erratum test rejects any broader source
  change.
- The 30 percent access target is reported as a preregistered scale target, not
  converted into a mathematical validity gate. Pareto row count is diagnostic.

No new P0 issue remains. The principal residual P1 objection is limited
external validity, already disclosed rather than hidden. P2 presentation work
remains: insert author/funding/repository metadata, repeat the passed local
clean-clone reproduction after publication of the remote repository, and
obtain one independent power-systems review plus one global-optimization review
before submission.

## Verification Record

- Broad solver-backed mainline: 150 tests and 241 subtests passed in 695.03 s;
  one pre-existing non-fatal Clarabel accuracy warning was recorded.
- Release and claim-scope regression: 58 tests and 201 subtests passed.
- Final manuscript/release checks in this review: 14 tests passed.
- The IEEEtran manuscript builds to 12 pages with no undefined citation,
  undefined reference, duplicate definition, or overfull box. Key result,
  boundary, discussion, artifact, and reference pages were visually inspected.

## Required Next Actions

1. Insert final author, affiliation, funding, conflict, and public repository
   metadata.
2. Ask independent human reviewers to challenge the power-system scenario
   relevance and the global lower-bound proof, using this report as a checklist.
3. Repeat the documented and locally passed clean-clone smoke path from the
   final public remote, recording only reproducibility defects rather than new
   scientific tuning.
4. Submit without another heavy experiment unless a reviewer names a concrete
   unsupported claim that the frozen evidence cannot answer.
