# Revision 6: Submission Draft and Zero-Optional Case14 Boundary

Status: `TECHNICAL_FREEZE__SUBMISSION_METADATA_PENDING`

## Completed

- Added the leaf-specific selector-feasibility region needed to keep
  source-infeasible spatial leaves inside the generalized Luo--Mehrotra CGLP.
- Added focused unit coverage for leaf-region exclusion, CGLP cover
  enforcement, and the complete Kocuk--Luo path.
- Produced a seven-page TPWRS main manuscript and a seven-page supplementary
  manuscript with the detailed theory-to-code map, proofs, and full positive
  and negative evidence matrix.
- Reopened case14 design under the corrected rule that the zero tap may be
  exactly infeasible. Four preregistered screens preserve zero PST cost,
  network data, generation data, topology, the `13^4` factorized domain, and
  the frozen solver architecture.
- The low-total sentinel atlas found five genuine nonzero-tap AC feasibility
  restorations among 76 exact-zero-infeasible profiles and 1140 AC solves.
  The strict roots that passed numerical audit nevertheless retained
  `34.16%` and `42.49%` initial widths. The series is therefore frozen as
  `PARTIAL / NO_GO`; no screening truth entered M and no formal M, B2, or
  finalizer was opened.

## Verification

- `38` focused factorized-CGLP and leaf-parametric tests pass.
- `94` Luo/Kocuk integration tests pass after the sole macOS sandbox
  multiprocessing test is rerun outside the sandbox.
- `16` revision/evidence tests pass.
- The main, supplement, and archival draft compile without undefined
  references or overfull boxes. The main and supplement each render to seven
  letter-size pages and pass visual inspection.

## Remaining Author Actions

- Replace author, affiliation, funding, and public-repository placeholders.
- Perform the author-side final reference and submission-form review.
- Preserve the exact claim boundary: realistic-range closure is complete for
  the paired two-PST case30 evidence, not for four-PST 13-position case14 or
  broad large-network instances.
