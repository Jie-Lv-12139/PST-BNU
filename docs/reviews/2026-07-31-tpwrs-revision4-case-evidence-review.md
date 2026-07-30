# TPWRS Revision 4 Independent Case-Evidence Review

Date: 2026-07-31

Scope: Revision 4 of `manuscript/pst_kocuk_luo_tpwrs_draft.tex`,
the authoritative case-evidence matrix, the frozen positive case30 and
case57 artifacts, and the full-rank case14 and case118 boundary artifacts.
The review cards were assessed independently before the editorial synthesis.

Severity convention:

- `P0`: fatal validity defect;
- `P1`: submission-blocking scientific defect;
- `P2`: bounded limitation or useful editorial strengthening.

## Review Card A: Power-System Domain

### Assessment

`SUBMITTABLE WITH BOUNDED CLAIMS`; no domain-level `P0` or `P1`.

### Strengths

- The PST has zero direct tap cost and remains a first-stage discrete
  decision whose phase shift enters the original second-stage AC equations.
- Positive rows use meshed networks and nonzero taps. Case30 supplies the
  representative 13-position, 2.5-degree setting and a certified 10-degree
  decision with more than 5% original-AC value.
- The preregistered case30 two-point audit attributes the benefit to loop-flow
  relief and lower-cost redispatch rather than to an optimization artifact.
- The case14 failure is not hidden. Cycle-space rank, AC feasibility, strict
  conic roots, and active-congestion value are separated diagnostically.

### Residual limitations

| ID | Severity | Finding | Required response |
| --- | --- | --- | --- |
| D1 | P2 | Experiments are single-period, base-topology ACOPF with controlled load stresses rather than utility-calibrated forecasts. | Preserve the explicit scope statement; do not infer security-constrained or operational deployment performance. |
| D2 | P2 | Complete representative-range evidence uses two PSTs on case30, while the four-independent-PST 13-position conjunction is not closed. | Retain this as a limitation, not a pending positive result. |
| D3 | P2 | Zero-tap infeasibility is now admissible for case design, so nonzero selection alone would not prove economic value. | Continue requiring a physical incumbent, strict certificates, and an objective comparison whenever a value claim is made. |

### Experiment judgment

No additional case14 search is justified. The registered full-rank routes
already distinguish base-load root/AC compatibility, active-congestion value,
and stressed root/AC overlap. None supplies the joint positive prior required
before another heavy M run.

## Review Card B: Global Optimization and Methodology

### Assessment

`SUBMITTABLE WITH BOUNDED CLAIMS`; no methodology-level `P0` or `P1`.

### Strengths

- The factorized master is connected to covering Kocuk spatial trees through
  selector-parametric OBBT and leaf dual rows, followed by Luo-Mehrotra CGLP
  convexification and exact ambiguity aggregation.
- Strict Luo, integrated Kocuk-Luo, spatial branching, original-AC physics,
  and pure-tap access accounting are reported as separate mandatory gates.
- Case30 closes the two-PST 13-position core without Cartesian
  materialization. Case57 closes deterministic and robust four-full-rank-PST
  requested-epsilon rows.
- `PARTIAL` is retained for the independent case30 B2 comparator, the
  full-rank case14 bridge, and the case118 trajectory. No local module test is
  promoted to end-to-end closure.
- Revision 4 hash-seals both positive and negative evidence and verifies the
  exact claim boundary against the mathematical model, matrix, and manuscript.

### Residual limitations

| ID | Severity | Finding | Required response |
| --- | --- | --- | --- |
| M1 | P2 | Broad scale closure is not established: case118 executes the strict chain but ends at 4.030% without final branching. | Present case118 only as an execution boundary. |
| M2 | P2 | The independent B2 path does not provide an agreeing complete comparator for the representative-range case30 row. | Keep B2 `PARTIAL`; the central claim must rest on the complete M certificate. |
| M3 | P2 | Empirical low access does not prove an asymptotic nonenumeration rate. | Report exact pure-tap counts and avoid complexity extrapolation. |

### Experiment judgment

No new M, B2, spatial-tree, or tap-search campaign has a sufficiently strong
prior to outweigh selective-reporting risk. The highest-value action is to
freeze the current evidence package and preserve deterministic verification.

## Review Card C: Adversarial Reviewer

### Strongest counter-argument

The work proves a rigorous certification architecture on modest tap domains
and controlled stresses, but does not yet establish broad computational
superiority on large security-constrained systems. A skeptical reviewer may
also characterize case30 as engineered because its congestion profile was
constructed to expose PST value.

### Response supported by the record

- The paper claims global validity and end-to-end closure only where every
  mandatory certificate passes; it does not claim universal scalability.
- Case construction is preregistered, and positive and negative gates are
  retained in the immutable record. The case14 and case118 NO-GO rows reduce,
  rather than conceal, selective-reporting risk.
- The case30 mechanism is checked in original AC physics and interpreted with
  a firewalled two-point audit. Controlled stress remains a limitation, but it
  does not invalidate the mathematical certificate.
- The two positive dimensions are complementary: case30 supplies realistic
  tap range, while case57 supplies four independent PST directions.

The strongest criticism therefore narrows the empirical scope; it does not
invalidate the Kocuk-Luo construction or the reported complete rows.

## Editorial Synthesis

### Decision

`TECHNICALLY READY FOR SUBMISSION`, conditional on preserving the current
claim boundary and completing submission metadata and formatting checks.

### Consensus

1. No unresolved defect breaks the mathematical mainline or the end-to-end
   certificate on the rows labeled complete.
2. The evidence supports a solver-backed Kocuk-Luo decomposition, complete
   two-PST realistic-range closure, and four-full-rank-PST requested-epsilon
   closure.
3. It does not support four-independent-PST 13-position closure, an agreeing
   B2 result, or broad large-network superiority.
4. The full-rank case14 investigation has reached a scientifically useful
   stopping point. More unguided computation would weaken, not strengthen,
   the experimental design.
5. Revision 4 should be frozen as the technical evidence release.

### Acceptance-risk judgment

Conditional on exact claim discipline, a polished artifact release, and
ordinary submission-format completion, the internal judgment is that the
paper has a credible greater-than-60% acceptance path. This is a reasoned
project assessment, not an empirical prediction of an editorial decision.
The dominant remaining risk is reviewer appetite for broader network-scale
evidence, not a missing closure element in the stated core.

### Remaining work

- Verify submission metadata, author information, references, and artifact
  access instructions.
- Preserve the Revision 4 hashes and do not replace negative rows with
  post-hoc case tuning.
- Treat any future security-constrained, larger-network, or four-PST
  13-position study as a new preregistered extension, not a requirement for
  the present technical freeze.
