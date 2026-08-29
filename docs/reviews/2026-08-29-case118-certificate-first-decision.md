# Case118 Certificate-First Decision and Research Roadmap

Date: 2026-08-29  
Base branch: `codex/audit-case118-certification-gates`  
Base commit: `0f15b66fa381452846ab95bae301a95c5dd0847a`

## Decision

The PST-BNU project is **not** a waste of time. The existing case14, case57, and case30 evidence is sufficient to support a real research paper if the claims are kept within the demonstrated scope. However, an unchanged twelve-hour case118 formal-M rerun currently has poor expected scientific value.

The immediate decision is therefore:

> **Continue the project, but block another full case118 M run until the zero-tap value certificate, execution provenance, and root-construction smoke gates pass.**

The latest audit correctly identifies that a large incumbent-to-incumbent reduction is not the same as a certified economic improvement over the optimal zero-tap policy. This is a useful correction, not a failure of the research program. It prevents a numerically attractive but logically invalid paper claim.

## 1. Current evidence state

### 1.1 What the latest branch actually adds

The two latest commits add a fail-closed post-audit and regression tests. They do not contain a committed case118 formal-closure result. The formal runner remains frozen with the earlier gate definitions, while the new auditor overrides three known weak gates after the fact.

Relevant files:

- `experiments/run_case118_h2_pressure_v4_order2_formal.py`
- `src/pst_decomp/formal_result_audit.py`
- `tests/test_formal_result_audit.py`
- `experiments/case118_h2_pressure_v4_order2_formal_preregistration.json`

The first formal launch did not enter a master iteration. Generic root construction attempted all order-2 anchors with the default conic profile, while a separate strict-root diagnostic required equilibrated recovery for 8 of 1067 anchors. The retry patch changes only numerical recovery profiles and preserves the model, anchors, and intended method semantics. This is a legitimate numerical repair, but it does not address the economic-certificate defect.

### 1.2 The case118 H2 case is a designed training case

The repository correctly labels the H2 pressure case as designed/training rather than an independent holdout. It was selected after structured pressure screening and original-AC probing. A successful row may support mechanism and scalability evidence, but it cannot by itself serve as an unbiased external validation row.

### 1.3 Existing evidence outside case118 remains valuable

The project should not be judged only by case118. The repository already contains:

- exact or near-exact small/medium rows for case14 and case57;
- a two-PST, 13-position case30 row with a very small certified interval and a physically executable nonzero tap;
- a robust case30 replication row with all scenarios physically checked;
- explicit partial labels for rows whose comparator or large-scale closure is incomplete.

This is already more than exploratory code. The risk is overextending the claim from “a valid certificate-transfer architecture with exact rows and partial large-scale evidence” to “a generally scalable solver that closes large discrete AC-OPF instances.” The latter is not yet established.

## 2. The economic-certificate correction

Consider a positive-cost minimization problem. Let

- `z0` be the unknown optimum under the zero-tap policy;
- `z1` be the unknown optimum under a candidate PST policy;
- `L0 <= z0 <= U0` be a certified zero-tap interval;
- `L1 <= z1 <= U1` be a candidate interval, where `U1` is physically feasible.

The relative economic benefit is

```text
B = (z0 - z1) / z0 = 1 - z1 / z0.
```

Because this expression is increasing in `z0` and decreasing in `z1`, the interval implication is

```text
1 - U1 / L0 <= B <= 1 - L1 / U0.
```

Therefore a target benefit `delta` is certified whenever

```text
U1 <= (1 - delta) L0,
```

or equivalently

```text
L0 >= U1 / (1 - delta).
```

The commonly reported quantity

```text
(U0 - U1) / U0
```

only compares two feasible incumbents. It is useful as a diagnostic, but it is not a lower bound on improvement over the optimal zero-tap policy.

### 2.1 Numeric consequence for the frozen case118 values

The regression test freezes the following values:

| Quantity | Value |
|---|---:|
| Zero-tap feasible upper bound `U0` | 175595.48241242545 |
| Zero-tap lower bound `L0` | 147744.70668924612 |
| Candidate feasible upper bound `U1` | 159090.43916159720 |
| Incumbent-to-incumbent reduction | 9.39946918% |
| Certified benefit lower bound | -7.67928187% |
| Zero-reference relative gap | 15.86075868% |
| Required `L0` for a 5% certificate | 167463.62017010230 |
| Current lower-bound shortfall | 19718.91348085620 |
| Five-percent certificate margin | -18732.96780681340 |

Thus the current candidate looks economically attractive, but the zero-tap relaxation is too loose to prove even a positive benefit. The required five-percent threshold is still below the current zero-tap feasible objective by about 8131.8622 cost units, so certification is logically possible. It simply has not been proved.

### 2.2 The candidate global gap and the economic certificate are separate claims

If `U1` is a physically feasible candidate objective, the candidate's global optimality gap is not needed to prove that this feasible policy is better than the optimal zero-tap policy. The zero-policy lower bound is the decisive quantity.

Two separate statements should therefore be reported:

1. **Algorithmic closure:** the full discrete problem has interval `[L, U]` with a stated gap.
2. **Economic value:** a physically feasible candidate `U1` satisfies `U1 <= (1-delta)L0` against a certified zero-policy lower bound.

The current “benefit minus candidate gap” gate may be retained as a conservative publication margin, but it should not be presented as the mathematical definition of certified benefit.

## 3. Highest-value computation: fixed-zero objective-ceiling certification

Before running the full 52-binary, 28561-placement M problem again, solve the much smaller fixed-zero global question:

```text
Does a zero-tap AC-feasible point exist with objective < 167463.6201701023?
```

This can be implemented as an objective-ceiling feasibility problem or as a global fixed-zero minimization with the same threshold. It removes every tap selector and the placement combinatorics.

The outcomes are decisive:

- **Globally infeasible below the threshold:** the current candidate is certified to improve on the optimal zero-tap policy by at least 5%; proceed to the full-M closure run.
- **A feasible zero-tap point is found below the threshold:** the current candidate cannot certify 5%; improve the candidate, reduce the target, or stop the case118 economic claim.
- **The fixed-zero proof remains unresolved:** the bottleneck is relaxation strength, not the number of M iterations. Invest in fixed-zero OBBT, angle/rank partitioning, objective-cut propagation, or stronger AC envelopes before spending on the full discrete run.

This preflight has much higher expected value than another blind twelve-hour M run because it directly attacks the missing premise of the economic claim.

A reusable implementation is added in `src/pst_decomp/value_certificate.py`. For the frozen numbers:

```bash
PYTHONPATH=src python -m pst_decomp.value_certificate \
  --reference-lower-bound 147744.70668924612 \
  --reference-upper-bound 175595.48241242545 \
  --candidate-upper-bound 159090.43916159720 \
  --target-relative-improvement 0.05
```

The expected decision is:

```text
TIGHTEN_REFERENCE_BOUND_BEFORE_FULL_M
```

## 4. Staged compute policy

A full M run should only start after all earlier gates pass.

### Gate A — immutable protocol and artifact identity

- Source and preregistration hashes match.
- The output path is new and cannot overwrite a prior artifact.
- The exact PGLib version, case source hash, pressure map, PST placement, and tap domain are serialized.

### Gate B — value-certificate preflight

- The candidate is physically re-evaluated in original AC.
- The raw incumbent reduction is reported only as a diagnostic.
- The fixed-zero threshold certificate is either already satisfied or a dedicated fixed-zero solve is launched first.
- A full M run is blocked while the decision is `TIGHTEN_REFERENCE_BOUND_BEFORE_FULL_M`.

### Gate C — deterministic root-construction smoke test

- All 1067 registered anchors are attempted under the frozen retry chain.
- Every accepted anchor reports solver profile, primal/dual residuals, and acceptance tolerance.
- Repeated execution produces the same accepted cut coefficients within a declared tolerance.
- No master solve is started if root construction is incomplete.

### Gate D — one-iteration execution-provenance smoke test

- Initial full oracle tap is exactly `(0,0,0,0)`.
- Every expected scenario is successfully evaluated under the full original-AC oracle.
- Persistent master build count is exactly one.
- Master solve count and master iteration count are both positive.
- The serialized model fingerprint is unchanged across the iteration.

### Gate E — capped formal M run

Only after Gates A-D pass should the expensive run be allowed. The formal artifact must retain all partial results even when a later gate fails. A failed publication gate must not erase a valid algorithmic interval or physical candidate.

## 5. Critical defects and required fixes

### P0 — frozen runner still computes an incumbent comparison as economic proof

`run_case118_h2_pressure_v4_order2_formal.py` computes economic improvement from `baseline.objective` and `result.upper_bound`. The post-audit catches this, but the frozen runner itself can still emit a misleading PASS label. Do not edit the frozen v1/v2 protocol in place. Create a new preregistered v3 runner with the corrected certificate definition.

### P0 — no committed formal closure artifact

The latest branch contains the retry preregistration and the audit, but not the final `case118_h2_pressure_v4_order2_formal_v2.json` closure artifact. No case118 success probability should be updated as though the formal run had completed.

### P0 — zero lower-bound provenance is insufficiently explicit

A number called `lower_bound` is not enough. The artifact must identify:

- the exact fixed-zero model and source hash;
- minimization sense and objective definition;
- global solver status and valid-bound status;
- feasibility and integrality tolerances;
- spatial node coverage or termination condition;
- whether any cutoff, warm start, or local-only routine could invalidate the bound.

### P1 — comparator serialization drops decisive execution evidence

`MatpowerLuoResult` retains the initial and evaluated tap vectors, but the publication comparator row does not currently serialize enough zero-specific evidence. Add at least:

- `initial_full_oracle_tap_vector`;
- `zero_tap_full_oracle_count`;
- expected and successful scenario identifiers;
- a hash of the full-oracle tap sequence;
- `master_model_build_count`;
- `master_solve_count` and `master_iterations`;
- model and preregistration fingerprints.

A positive total oracle-call count does not prove that the zero tap received a complete oracle.

### P1 — the independent auditor has a limited scope

The current auditor recomputes the known weak gates but inherits all remaining booleans from the original record. A future successful status should therefore be named `PASS_REAUDITED_SCOPE_ONLY` unless every publication gate is recomputed from primitive data. Otherwise “PASS” can be misread as an independent end-to-end certification.

The auditor should additionally recompute the candidate gap directly from lower and upper bounds instead of trusting the serialized percentage.

### P1 — the formal case is not a holdout

The H2 pressure profile is a designed training case. After the method is frozen, add one independently preregistered holdout case or pressure rule with no tap/objective screening. Report training and holdout roles explicitly.

### P1 — all order-2 anchors are paid up front

The 1067-anchor root is both a startup bottleneck and a numerical failure surface. Retrying identical conic models under better scaling is necessary hygiene, but it does not change asymptotic behavior.

The higher-value direction is delayed activation of pair/group perspective cuts, subject to a proof that each omitted inequality is independently globally valid.

### P2 — raw tap distance is not always physical action distance

The case14 gauge audit found selector/tap redundancy. Far-tap claims should be made in a canonical quotient representation induced by the phase-shift incidence rank, not from an arbitrary raw tap vector. Case118 is full rank, but the theorem and reporting convention should be network-independent.

## 6. High-value theoretical directions

### 6.1 Benefit-interval composition theorem

The interval result in Section 2 should be formalized as a proposition and used consistently in the paper, audit, and tables. It is not the main algorithmic novelty, but it closes a serious logical gap and generalizes to any device-versus-reference comparison.

A table should expose four independent columns:

- full-problem optimality interval;
- original-AC physical feasibility;
- reference-policy economic certificate;
- independent-holdout status.

### 6.2 Objective-ceiling certificate corollary

For a target benefit `delta`, define

```text
T(delta, U1) = U1 / (1 - delta).
```

If the reference-policy problem with objective strictly below `T` is globally infeasible, then the candidate delivers at least `delta` relative improvement. This turns the economic claim into a focused global-feasibility certificate and provides a principled stop/go gate.

### 6.3 Lazy finite-pool anchor activation

Conditional on every perspective anchor producing an independently valid global cut, any subset of those cuts preserves lower-bound validity. Adding cuts monotonically strengthens the master. A finite-convergence result can be obtained if the activation policy is fair: every violated cut is eventually separated, or the finite registered pool is exhausted.

This direction can replace the 1067-cut all-at-once root with:

1. a small mandatory core;
2. master-solution-driven pair/group separation;
3. deterministic residual-based acceptance;
4. full-pool exhaustion as a closure fallback.

The required proof obligation is not “the heuristic usually finds useful pairs.” It is that omitted cuts cannot invalidate the current lower bound, and that the declared closure status is unavailable until the separation condition is satisfied.

This is more likely to produce a material algorithmic contribution than further tuning of solver scaling profiles.

### 6.4 Canonical selector quotient

Let the PST phase shifts enter cycle equations through a linear incidence map. Tap vectors in the null space of this map are physically equivalent with respect to network phase consistency. Define equivalence classes and a canonical representative, then base:

- action distance;
- far-tap reporting;
- no-good cuts;
- access fractions;
- holdout comparisons

on canonical classes rather than raw vectors. This can reduce redundant search and removes ambiguity exposed by the case14 audit.

### 6.5 Certification contract as an algorithmic invariant

The paper's finite-convergence theorem should list software-verifiable preconditions:

- every transferred row covers the consuming node domain;
- bound-dependent rows are either recomputed or rejected after domain changes;
- all accepted dual rows pass residual and sign checks;
- every infeasible selector receives a valid exclusion certificate;
- every reported upper bound is original-AC feasible;
- every reported lower bound has explicit global provenance.

This turns implementation details into auditable theorem premises rather than informal assurances.

## 7. Novelty positioning against the current literature

The paper should not claim novelty for global discrete AC-OPF, generic outer approximation, spatial branch-and-bound, OBBT, or generic nonconvex two-stage decomposition. Those spaces are already occupied by, among others:

- Aigner et al., global discrete AC-OPF with adaptive relaxations, MISOCP, and primal/dual cuts;
- Jabr, outer approximation for discrete AC-OPF at large scale;
- Kocuk et al., SOCP-based spatial branch-and-cut for AC-OPF;
- Langiu et al., MUSE-BB for globally solving nonconvex two-stage problems with finite convergence;
- Lou et al., nonlinear nonconvex two-stage decomposition;
- recent robust AC-OPF work combining spatial branch-and-bound, OBBT, and robust cut generation.

The defensible novelty is narrower and potentially stronger:

1. a factorized product-of-one-hot master for preventive discrete PST settings without explicit Cartesian enumeration;
2. globally valid AC-recourse certificates transferred through explicit coverage and domain-validity invariants;
3. a persistent master that composes strict selector, spatial SOCP, CGLP, and parametric-bound information;
4. separate, fail-closed algorithmic and economic certificates;
5. finite requested-accuracy convergence under explicit oracle and validity assumptions.

The certificate-first and lazy-anchor developments strengthen this position. The benefit correction alone is necessary scientific hygiene, not a headline contribution.

## 8. Probability assessment

These ranges are judgmental research-risk estimates, not statistical probabilities or publication-acceptance forecasts.

| Outcome | Current unchanged route | Certificate-first staged route |
|---|---:|---:|
| Physically feasible nonzero case118 candidate with >5% incumbent reduction | 80-95% | 80-95% |
| Case118 M interval closes to <=2% with all numerical gates | 35-60% | 40-65% |
| Correctly certifies >=5% benefit over the optimal zero tap | 5-20% | 20-40% |
| Produces a paper-grade case118 row with complete provenance | 10-25% | 30-50% |
| Produces a defensible paper without relying on case118 as an exact large row | 60-80% | 65-85% |
| Produces a genuinely new theoretical result beyond method integration | 15-30% | 30-50% if lazy activation or canonical quotient closes rigorously |

The key conclusion is asymmetric:

- **The overall research program has substantial remaining value.**
- **Another unchanged long case118 run has low expected value.**
- **A fixed-zero certificate, provenance instrumentation, and lazy-anchor theory are high-value work.**

## 9. Recommended next commits

1. Add the fixed-zero objective-ceiling experiment and preregistration. Do not alter the frozen formal-v2 runner.
2. Extend comparator serialization with zero-specific full-oracle and persistent-master execution evidence.
3. Upgrade the audit status to reflect its recomputation scope and derive gaps from primitive bounds.
4. Add a deterministic all-anchor root smoke artifact with residuals and solver-profile provenance.
5. Prototype lazy order-2 activation on case30 and case57 before case118.
6. Formalize canonical tap equivalence and rerun the case14 action-distance table.
7. Freeze the method, then run one genuinely independent holdout row.
8. Rewrite the manuscript result table around four independent certificates rather than a single PASS label.

## 10. Immediate stop/go rule

Do not launch the next full case118 M job unless all of the following are true:

```text
value certificate preflight is GO
AND all 1067 root anchors pass deterministic recovery
AND one-iteration provenance smoke passes
AND the new runner and preregistration hashes are frozen
```

If the value preflight cannot be made GO, retain case118 as a partial scalability/fragility row and redirect the paper's main empirical claim to the exact case14/case57 and near-exact case30 evidence. That is scientifically stronger than presenting an uncertified 9.4% incumbent reduction as an economic theorem.
