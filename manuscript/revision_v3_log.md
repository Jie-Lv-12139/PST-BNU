# Revision 3 Technical Evidence Freeze

Status: TECHNICAL_EVIDENCE_READY__SUBMISSION_METADATA_PENDING

## Purpose

Revision 3 does not change the PST model, Kocuk spatial solver, Luo
decomposition, cut families, or solver ownership. It adds the independently
frozen case14 zero-infeasible restoration experiment and reconciles the
manuscript-facing evidence gates with the current artifact set.

## Added evidence

- The fresh case14 factor and placement `(0,2,5,9)` pass the formal
  feasibility-restoration gate: zero is exactly AC-infeasible, a far physical
  tap appears at root rank four, the order-one root is strict, and every AC
  outcome resolves.
- Formal M independently selects `(2,-6,5,1)` and passes strict Luo,
  integrated Kocuk-Luo, final spatial branching, complete dual frontier,
  CGLP, persistent-master, selected-tap AC, and nonenumeration checks.
- The M interval remains `[2375.618105,3259.303307]`, or `27.1127%`, after
  651 iterations and 657 combined touches of 28561. The result is therefore
  `PARTIAL_CASE14_RESTORATION_M_NO_GO`.

## Claim boundary

- Complete: theory mainline; deterministic and robust case14 three-level
  rows; deterministic and robust case57 requested-epsilon rows; paired case30
  13-position core; case30 physical mechanism; matched transfer ablation.
- Partial: case14 four-PST 13-position restoration; case118 trajectory;
  independent case30 B2 comparator.
- Not claimed: agreeing case30 B2, four-PST 13-position closure, broad
  large-network closure, asymptotic speed superiority, or percentage benefit
  relative to infeasible zero.

## Integrity changes

- The obsolete smoke-test readiness ledger is replaced by structured Markdown
  and nested-JSON evidence bindings.
- A closed label is insufficient unless the bound artifact status is accepted.
- The manuscript gate checks that all three principal PARTIAL boundaries are
  present and rejects explicit completion overclaims.
- V1 and V2 remain byte-immutable historical manifests. Revision 3 extends
  them rather than rebuilding either in place.

## Remaining author tasks

- Insert author, affiliation, funding, and public repository metadata.
- Complete final IEEE formatting, reference, and editorial review.
