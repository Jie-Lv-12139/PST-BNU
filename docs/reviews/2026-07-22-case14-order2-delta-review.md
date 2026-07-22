# Case14 Order-Two Delta Review

Date: 2026-07-22

Scope: editorial and methodological impact of the sealed case14 four-PST,
13-position order-two training rerun. This is a post-freeze development review,
not a new manuscript result and not an independent external peer review.

## Evidence Reviewed

- preregistration SHA-256:
  `8a050c1313bb18524bb80c38a8bf32417e47508960c37f4acaf30fbdbf54068e`;
- result JSON SHA-256:
  `782f25fc28db01a001563b259d2a8526d9a866eccc9deee43108ccd2c84a745b`;
- status: `PARTIAL_ORDER2_TRAINING_NO_GO`;
- selected tap `(0,0,0,0)`, LB/UB
  `2420.8264103172/3272.6399912703`, gap `26.028331%`;
- 21 distinct taps out of 28,561 (`0.07353%`), 19 exact
  AC-infeasibility no-goods, two branching oracles, and 47 main-loop spatial
  nodes;
- original AC and factorized nonenumeration pass; far selection, benefit,
  strict Luo, integrated Kocuk--Luo, and the two-percent gap gate fail;
- all 85,360 pOBBT tasks use four workers; the persistent master has one build,
  23 logical solves, and 46 in-place reoptimizations;
- fixed-tap scenario oracles consume `11983.2907` of `14021.5344` seconds,
  approximately `85.5%` of total M wall time.

## Editorial Lens

The new row does not contradict the manuscript. The paper's complete-method
claim is attached to the three-level case14 certificates and the declared
one-percent case57 certificates. Its representative 13-position claim is
already split: physical far-tap value and nonenumeration pass on case30, while
strict and integrated realistic-range closure remain partial.

Adding this training-only case14 row to the main paper would not close a stated
gap. It would add another partial realistic-range result, duplicate an already
visible limitation, and make the result hierarchy harder to read. It should
remain in the development ledger and repository, not be promoted into the
abstract, result tables, or evidence manifest.

## Methodology Lens

The run is useful as a falsification test. It shows that removing quadratic
Python accumulation, parallelizing pOBBT, and persisting the master does not
manufacture algorithmic closure. The implementation changes are exercised in
the live row, yet the master lower bound remains weak away from visited taps.
This separates execution overhead from the scientific bottleneck.

The formal held-out scenarios, B2, and finalizer were correctly not opened.
Doing so after a failed training gate would violate the preregistered decision
rule and weaken rather than strengthen the paper's evidentiary discipline.

## Adversarial Lens

The strongest reviewer attack remains that complete Kocuk--Luo closure is
shown on small three-level domains, whereas representative 13-position closure
is partial. This new row cannot rebut that attack. More runtime under the same
architecture is also poorly motivated: 85.5% of wall time is already inside
fixed-tap oracles, the run stops 26.0% open, and no far policy is selected.

The defensible response is the manuscript's current narrow claim: complete
solver-backed mechanism on the core cases, requested-epsilon breadth on
case57, and explicitly limited realistic-range physical evidence. Calling the
new row scalable, nonenumerative closure, or a complete four-PST 13-position
experiment would be false even though its access fraction is small.

## Decision

1. Freeze the order-two case14 attempt as `PARTIAL / NOT COMPLETE`.
2. Do not launch its formal scenarios, B2, finalizer, order-three pOBBT, or an
   unchanged longer retry.
3. Do not modify the frozen manuscript or public-release evidence manifest for
   this training-only row.
4. Reopen heavy case14 13-position work only after a theory-level, pure-dual
   transfer improvement passes a cheap preregistered unvisited-tap envelope
   gate. The gate must show material lower-bound lift before any full M run;
   pOBBT row count or faster model lifecycle alone is insufficient.
5. Direct submission effort to the remaining high-value blockers: independent
   power-system/global-optimization review, author and funding metadata, public
   repository publication, and a final remote clean-clone reproduction.

This decision does not assign a numerical TPWRS acceptance probability. It
does remove an unproductive compute path and preserves the claim/evidence
alignment needed for a credible submission.
