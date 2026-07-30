# TPWRS Independent Pre-Submission Review

Date: 2026-07-30

Scope: Revision 2 of
`manuscript/pst_kocuk_luo_tpwrs_draft.tex`, the authoritative evidence
matrix, E1--E17 in the asset register, and the frozen experiment artifacts.
The three review cards below were written independently before the editorial
synthesis. No manuscript change is counted as a review result.

Severity convention:

- `P0`: fatal claim or validity defect that cannot be repaired without
  changing the method or central result;
- `P1`: submission-blocking issue with a scientifically bounded repair;
- `P2`: useful strengthening that does not block the central claim.

## Review Card A: Power-System Domain

### Overall recommendation

`MAJOR REVISION`, with no domain-level `P0`.

### Strengths

- The PST is a zero-cost first-stage discrete control and its selected phase
  shift enters original second-stage AC equations, not only a DC or SOCP
  dispatch surrogate.
- Every reported PST is on a meshed cycle, and the primary and realistic-range
  rows select nonzero taps.
- Original-AC residuals, voltage/generator/thermal limits, both branch ends,
  and fixed-tap physical upper bounds are audited.
- The manuscript explicitly limits the experiments to single-period,
  base-topology ACOPF and does not claim calibrated utility forecasts or
  security-constrained operation.

### Findings

| ID | Severity | Claim/evidence | Finding | Smallest valid repair |
| --- | --- | --- | --- | --- |
| D1 | P1 | Case30 realistic-range result, manuscript Sec. VI-D and Table VI | The strongest practical row proves a ten-degree choice and more than 5% value, but the paper does not explain which congestion, generation redispatch, losses, or loop flows make that choice beneficial. The physical mechanism is explained only for the one-degree case14 core. A power-system reviewer can therefore accept mathematical value while still viewing the representative-range case as synthetic. | Run one preregistered post-M fixed-tap physical audit on the already frozen case30 profile A, comparing only zero and `(4,0)`. It must not search taps or feed M. Report generator, loss, voltage, loading, and branch-flow changes. |
| D2 | P2 | Case30 placement `(0,17)` and controlled congestion factors | The manuscript states that the devices are on cycles and the scenarios preserve total load, but gives little physical interpretation of why these two branches are a meaningful loop-flow actuator pair. | Add branch endpoints and connect the selected phase shift to the D1 flow changes. Do not claim an installed utility PST placement. |
| D3 | P2 | Held-out policy subsection | The held-out CVaR sign is consistent but its operating magnitude is only `0.00108%`. It is honest evidence, but it can distract from the certified AC contribution if presented as a practical-benefit result. | Retain the numerical magnitude and label the row as a policy-sensitivity diagnostic, not operational impact. |

### Experiment judgment

D1 is the only domain finding that justifies new solver calls. It needs two
fixed-tap AC solves, not another master, spatial tree, B2 run, or tap search.

## Review Card B: Global Optimization and Methodology

### Overall recommendation

`MAJOR REVISION`, with no methodology-level `P0`.

### Strengths

- The first and second stages are connected by selector-affine leaf dual rows,
  a factorized leaf CGLP, exact ambiguity aggregation, and persistent master
  cuts. Fixed-tap objectives are not used as an enumeration table.
- The Kocuk spatial tree retains a covering terminal/frontier leaf set.
  Partial-tree lower-bound validity is separated from exact-oracle finite
  convergence.
- Cut transfer is based on dual feasibility under an unchanged
  selector-affine right-hand side. The fractional reference is never treated
  as a physical tap.
- PASS/PARTIAL semantics correctly prevent a small apparent master gap from
  replacing leaf coverage, dual, CGLP, branching, and original-AC checks.

### Findings

| ID | Severity | Claim/evidence | Finding | Smallest valid repair |
| --- | --- | --- | --- | --- |
| M1 | P1 | Table VI versus Table VIII and `case30_13tap_robust_v4_provenance_replication_m_v1.json` | Table VI reports `33 / 38` full/combined vectors, while the authoritative robust row reports 34 distinct full-oracle taps and 38 combined pure taps. Table VIII already uses 34. | Change Table VI to `34 / 38`; add a regression assertion that manuscript summary values agree with the authoritative aggregate. |
| M2 | P1 | E13 reproducibility manifest versus manuscript E15--E17 claims | The verified V1 manifest freezes E1--E14 at commit `fe1c58d`; it contains none of the current case30 aggregate, case118 boundary, or case14 causal gates now used in the manuscript. The asset register labels them post-freeze, but the paper's reproducibility language can be read as covering all reported results. | Preserve V1 and create a V2 manifest/verifier that hash-seals E15--E17, the current manuscript source, and this review/revision node. State explicitly which manifest is authoritative for Revision 2. |
| M3 | P2 | Combined access language | The implementation's `38/169` metric is the union of complete-oracle pure taps and pure partition-reference taps. Fractional leaf re-solves are reported separately and are not in the numerator. The manuscript defines this distinction, but phrases such as "touches 38 vectors" are easy to misread as all computational work. | Use "38 distinct pure tap vectors, including 34 full-oracle taps" at first occurrence and retain fractional-reference solve counts in the artifact. |
| M4 | P2 | Case30 combined evidence status | The underlying robust wrapper is `PARTIAL` because optional reference constructions fail, while the later preregistered aggregate declares the mandatory strict/integrated core PASS. This is logically defensible but vulnerable to accusations of post-hoc relabeling. | Keep the immutable wrapper status, cite the predeclared mandatory gates, and state that only the conjunction artifact, not the old wrapper label, supports the complete core claim. |

### Experiment judgment

No methodology finding justifies another heavy solve. M1--M4 are
claim-integrity and release-package repairs.

## Review Card C: Adversarial Evidence Review

### Strongest counter-argument

The method may be globally rigorous but computationally demonstrated mainly
where either the network or the tap domain is modest. Exact core closure uses
three-level PSTs; complete realistic-range closure uses only two PSTs on
case30; the four-PST 13-position case14 row remains 30.861% open, and case118
remains 4.030% open without final branching. A skeptical reviewer can argue
that the paper demonstrates a certification architecture rather than a
scalable PST optimizer, and that the specially constructed congestion
profiles make the positive practical result easier to obtain.

This counter-argument does not collapse the paper because the manuscript
already narrows its contribution to the solver-backed Kocuk--Luo handoff and
reports the negative boundaries. It becomes damaging only if the abstract,
conclusion, or artifact package implies broad scale closure or hides the
case-design protocol.

### Findings

| ID | Severity | Claim/evidence | Finding | Smallest valid repair |
| --- | --- | --- | --- | --- |
| A1 | P1 | Central computational story | The current evidence supports a new global-certification mechanism, not broad computational superiority. This boundary must remain prominent even after adding the positive case30 mechanism. | Preserve the final sentence of the abstract and conclusion: no four-PST 13-position or broad large-network closure. |
| A2 | P1 | Reproducibility and selective reporting | Positive and negative rows are both reported, but the current release verifier omits the newest boundary and closure artifacts. A reviewer can otherwise allege that only the older favorable freeze is machine-verifiable. | Same V2 manifest repair as M2, including negative E16/E17 rows. |
| A3 | P2 | Case30 benefit certificate | The more-than-5% statement uses a post-M zero-tap objective-ceiling infeasibility proof, not an exact zero-tap optimum. The proof is valid but not intuitive from the result table. | Add one sentence explaining that `J_0 > U_selected/(1-0.05)` is certified by infeasibility below the registered ceiling. Do not call it an exact zero-tap objective. |
| A4 | P2 | New experiment temptation | Every remaining heavy candidate fails at least one cheap admission gate. Opening another long M trajectory without both physical and conic-root prior would look like result shopping. | Keep the frozen compute decision. Permit only the D1 two-tap explanatory audit. |

## Editorial Synthesis

### Decision

`MAJOR REVISION`, technically promising and suitable for re-review.

### Consensus

1. There is no fatal mathematical-mainline defect in the reviewed scope.
2. The paper's strongest defensible contribution is the globally valid
   connection between a factorized PST master and covering Kocuk leaf
   certificates through Luo-type cuts.
3. Broad scalability is not established and must remain an explicit boundary.
4. Undirected heavy computation is not justified.
5. Revision 2 needs a current release manifest and a physical explanation of
   the representative-range case.

### Required revisions

| Priority | Item | Source | Requires new optimization? |
| --- | --- | --- | --- |
| P1 | Correct case30 full-oracle count from 33 to 34 | M1 | No |
| P1 | Produce a Revision-2 V2 manifest covering E15--E17 | M2/A2 | No |
| P1 | Preregister and run the case30 zero-versus-`(4,0)` physical mechanism audit | D1 | Two fixed-tap AC solves only |
| P1 | Keep the narrow scale claim visible in abstract and conclusion | A1 | No |
| P2 | Clarify pure-tap access accounting and benefit-certificate logic | M3/A3 | No |
| P2 | Keep held-out policy value explicitly modest | D3 | No |

### Heavy-experiment decision

No new M, B2, spatial-tree campaign, tap-domain search, or scenario
interpolation is authorized. The only new solver-backed evidence with positive
prior and direct reviewer value is the bounded case30 physical-interpretation
pair. Completion of that pair does not change any theorem, cut, solver
ownership boundary, tap choice, or certified objective interval.

## Revision Resolution

- `D1/D2`: resolved by the preregistered two-point case30 audit. It identifies
  binding branch-0 relief, bus 1--3--4 loop-flow transfer, and lower-cost
  generation redispatch; the result is interpretation only.
- `M1/M3/A3`: resolved in the manuscript by reporting `34 / 38`, defining the
  38 as distinct pure tap vectors, and stating the zero-ceiling infeasibility
  proof without calling it an exact zero-tap optimum.
- `M4`: resolved by preserving the generic wrapper's `PARTIAL` label and
  naming the preregistered mandatory-gate conjunction as the complete-core
  authority.
- `M2/A2`: resolved by preserving V1 and adding the separately hash-sealed
  Revision-2 V2 manifest/verifier over E15--E18, the current manuscript, and
  positive and negative boundary evidence.
