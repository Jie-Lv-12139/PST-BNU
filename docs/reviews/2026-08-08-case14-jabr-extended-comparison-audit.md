# IEEE 14-Bus Jabr OA and Extended-Budget Comparison Audit

Date: 2026-08-08
Deliverable classification: **COMPLETE**
Metric completeness: **PARTIAL** where explicitly identified below

## 1. Verified Jabr source

Rabih A. Jabr, “Outer Approximation Method for Discrete AC Optimal Power
Flow,” *IEEE Transactions on Power Systems*, vol. 40, no. 2, pp. 1943--1954,
March 2025, DOI `10.1109/TPWRS.2024.3442088`.

- Local PDF SHA-256:
  `3b2015384170fe8ff4cec3ffeb3445afd2f2f864e017724d31dd18860a95f332`.
- The title, sole author, journal coordinates, DOI, abstract, equations, and
  result-table headings were checked both from extracted text and rendered PDF
  pages.
- The paper's discrete variables represent generator selection and switched
  capacitor/inductor banks. They do **not** represent phase-shifting
  transformer taps.
- Primary model locators are printed pp. 1947--1949: the non-globality caveat
  and NLP/MISOCP sequence, Steps 0--5, master equations (50)--(58) and
  (69)--(78), fixed-discrete NLP (61)--(65), integer cuts (59)--(60) and
  (79)--(80), and Fig. 2. The numerical setup on printed p. 1949 gives Gurobi
  11, IPOPT, a 0.001% master tolerance, and penalty weights equal to 100 times
  the corresponding multiplier magnitudes. Equation (83) defines OAG.
- The algorithm solves an initial NLP relaxation, a MISOCP or MILP outer-
  approximation master, and fixed-discrete NLP subproblems. Feasible NLP
  subproblems generate linearizations of the AC equalities with penalized
  slacks; integer cuts exclude already examined binary vectors. The algorithm
  stops when the next feasible NLP objective does not improve the incumbent.
- Equation (83) defines the paper's reported outer-approximation gap as
  `100*abs(NLP objective - same-integer master objective)/abs(NLP objective)`.
- The paper explicitly states that OA applied to this nonconvex MINLP does not
  intrinsically guarantee global optimality. Its numerical agreement with
  global methods is empirical evidence, not a theorem.

## 2. PST structural adaptation and claim boundary

The implemented baseline is a **solver-backed structural adaptation**, not a
verbatim reproduction of Jabr's device model or every implementation detail.
The mapping is:

| Jabr OA component | Frozen case14 PST adaptation |
|---|---|
| Binary generator/bank decisions | Four independent one-hot PST selectors, 13 positions each |
| MISOCP OA master | Existing direct PST disjunction plus Kocuk lifted AC/SOC constraints |
| Fixed-discrete NLP | Original nonconvex fixed-tap AC OPF |
| Integer cut | Complete-tap no-good cut over the four one-hot selectors |
| Equality OA cut | Rank-one and two-sided angle-link tangent rows anchored at an AC-feasible subproblem state |
| No-improvement stopping | Stop after a later feasible fixed-tap AC objective fails to improve the incumbent |

The source weights OA equality slacks using NLP multipliers. Gurobi's nonconvex
QCP interface used here does not expose the required multipliers, so the frozen
adaptation uses a disclosed fixed penalty of `1e6`, with no claim that this
finite weight is mathematically exact. It does not claim to
reproduce Jabr's multiplier-scaled penalties or initial NLP-relaxation
sign-selection procedure. Consequently, conclusions are restricted to the
behavior of this structural OA transfer on the frozen PST problem; they are not
claims about the source paper's generator/bank test cases.

## 3. Frozen extended protocol

- Network, loads, topology, generator costs, line data, and PST placement are
  identical to the completed comparison: meshed PGLib IEEE 14 on branch indices
  `(0,2,5,9)`, with 13 zero-direct-cost taps `-6,...,6`, a 2.5-degree step, and
  range -15 to +15 degrees.
- The registration was frozen before implementation and target runs in
  `experiments/case14_jabr_extended_comparison_preregistration_v1.json`.
- Jabr OA: 1,800-second total cap, 20 master/subproblem iterations, 180 seconds
  per master, 120 seconds per fixed-tap AC subproblem, and a 600-second final
  independent AC budget.
- Exact factorized AC-MIQCP: 3,600-second cap, four threads, 2% target gap, no
  warm start.
- Strict Kocuk--Luo M: fresh run with a 14,400-second Luo budget and the frozen
  certificate settings; no prior M, OA, or MIQCP tap, state, objective, bound,
  cut, dual, or Cartesian truth is available to its master.
- Wall time is descriptive because formulations and budgets differ. No speed
  ranking is claimed.

## 4. Completed extended runs

### Jabr structural OA

The formal run completed 20 MISOCP masters and visited 20 distinct complete tap
vectors. Every master solved to its requested solver tolerance, but every
selected vector was proved infeasible by its fixed-tap original-AC subproblem.
Therefore the run ended `PARTIAL_NO_OA_INCUMBENT`: it has no feasible OA anchor,
no selected AC incumbent, and no equation-(83) OAG. These values are `NA`, not
zero.

The selected master points had maximum edge-SOC slacks near numerical zero but
recovered-angle cycle residuals from approximately 6.5 to 22.6 degrees. This is
useful negative evidence: tight local edge cones alone did not yield a common
AC phasor or an AC-feasible discrete tap on this adaptation.

### Extended exact AC-MIQCP

The 3,600-second run returned an independently AC-feasible incumbent
`(2,4,-5,1)` with cost `3259.303307154635`, lower bound
`2554.246679126430`, and a `21.6321269%` global interval. It processed 217,232
solver nodes and reported five incumbents; the exact number of distinct complete
tap assignments internally visited remains
`PARTIAL_NOT_EXPOSED_BY_SOLVER`.

This incumbent exactly ties the earlier strict Kocuk--Luo incumbent in economic
objective at stored precision. The raw taps differ, but cycle-space projection
has rank three for the four selectors: `(2,4,-5,1)` and `(2,-6,5,1)` have a
maximum projected difference of approximately `3.6e-14` degrees, and both have
canonical representative `(2,-1,0,1)`. The earlier 900-second claim that method
M was 0.829% cheaper is therefore superseded under the extended budget.

### Extended fresh strict Kocuk--Luo M

The fresh run returned `(2,-6,5,1)` and independently reproduced the AC cost
`3259.303307154634`. Its lower bound was `2377.625546485111`, leaving a
`27.0511112%` interval after `10854.8079` seconds. Relative to the earlier M
run, the number of distinct complete taps increased from 651 to 871 (combined
full/reference touches from 657 to 877), while the lower bound improved only
from `2375.618104598856` to `2377.625546485111`. The strict Luo, integrated
Kocuk--Luo, final branching, factorized nonenumeration, and independent-AC
checks all passed. The 2% target did not, so global discrete optimality remains
**PARTIAL**.

## 5. Unified paper-facing results

| Method | Raw tap | Canonical tap | Original AC | AC cost | Lower bound | Gap/OAG | Visits or nodes | Time (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Strict Kocuk--Luo M, fresh extended run | `(2,-6,5,1)` | `(2,-1,0,1)` | `OPTIMAL` | 3259.303307 | 2377.625546 | 27.0511% global | 871 complete taps | 10854.808 |
| Strengthened Chowdhury MISOCP adaptation | `(3,-1,0,1)` | NA | **INFEASIBLE** | NA | 3213.586038 | 0.0001115% solver | NA | 23.304 |
| Jabr 2025 OA PST structural adaptation | NA | NA | no OA incumbent | NA | NA | OAG NA | 20 complete taps / 20 AC-infeasible | 1509.360 |
| Exact factorized AC-MIQCP, extended | `(2,4,-5,1)` | `(2,-1,0,1)` | `OPTIMAL` | 3259.303307 | 2554.246679 | 21.6321% global | 217232 nodes / 5 incumbents; visits NA | 3600.062 |

The Chowdhury row's tiny solver gap and the Jabr masters' small edge-SOC
slacks do not imply original-AC feasibility. Conversely, M and MIQCP have the
same independently verified cost to stored precision, and their different raw
tap coordinates are members of the same 12-vector discrete equivalence class.
MIQCP has the stronger lower bound and smaller global interval.

### Uniform original-AC error metrics

All P/Q metrics concatenate both directed branch ends and use the same max/RMSE
definitions.

| Method | V max / RMSE (p.u.) | P max / RMSE (MW) | Q max / RMSE (Mvar) | AC balance residual (MVA) | Max limit violation |
|---|---:|---:|---:|---:|---:|
| Strict Kocuk--Luo M | `2.22e-16 / 1.60e-16` | `1.99e-13 / 7.13e-14` | `7.53e-13 / 1.86e-13` | `2.98e-11` | `0` |
| Strengthened Chowdhury MISOCP | `NA / NA` | `NA / NA` | `NA / NA` | `NA` | `NA` |
| Jabr OA structural adaptation | `NA / NA` | `NA / NA` | `NA / NA` | `NA` | `NA` |
| Exact factorized AC-MIQCP | `4.44e-16 / 1.19e-16` | `2.13e-12 / 4.81e-13` | `5.01e-13 / 1.67e-13` | `2.96e-11` | `0` |

The `NA` values are not imputed zeros: Chowdhury's selected tap is AC-
infeasible, and Jabr OA returned no AC-feasible incumbent.

## 6. Paper-usable conclusion

On the same preregistered meshed IEEE 14-bus four-PST stress instance, the
strengthened Chowdhury cyclic-envelope adaptation selected an original-AC-
infeasible tap, while the disclosed Jabr OA structural adaptation visited 20
distinct master tap vectors but obtained no AC-feasible subproblem and hence no
OA incumbent or OAG. The fresh strict Kocuk--Luo run and the 3,600-second exact
AC-MIQCP both returned independently AC-feasible cost 3259.3033072; their stored
cost difference is `9.09e-13`, and their raw taps are cycle-space equivalent
with projection residual `3.6e-14` degrees. Thus the earlier 0.829% incumbent-
economy advantage over the 900-second MIQCP is superseded. MIQCP retains the
stronger reported lower bound on this run. The defensible advantage of method M
in this controlled comparison is AC-consistent incumbent production and its
explicit strict/integrated/branching certificate chain relative to the two
relaxation/OA transfers, not speed, unique raw-tap optimality, economy over
extended MIQCP, or a closed global interval.

## 7. Completion, partial items, and provenance

- **COMPLETE:** the Jabr source/model audit, solver-backed structural OA run,
  extended MIQCP run, fresh extended M run, common independent-AC metrics,
  information-firewall checks, combined JSON/Markdown, tests, and revised paper
  insert.
- **PARTIAL:** Jabr OA incumbent/OAG/AC-state errors (no feasible OA
  subproblem); Jabr reproduction fidelity (device and multiplier/solver
  mismatch); exact MIQCP complete-tap visit count (not exposed); and global
  optimality for Jabr, M, and MIQCP.
- Raw Jabr OA JSON SHA-256:
  `3f524052cb32757f3f2fdd6bbf5a13bae4c02cde03637465a7d1f1d668c940a7`.
- Raw extended MIQCP JSON SHA-256:
  `be808c12e87656e13e58bfffafdb876c2808081b4b67dd7dbb59f0f03c4e1356`.
- Raw extended M JSON SHA-256:
  `87445613ad04e6772d293fa78f5ae0451d033d27a4fb38958fdb10783195759f`.
- Combined final JSON SHA-256:
  `a4ead3601b87b09bd1064317205130725cebad41f4e8c8c4fa0f7e82a3dcbebc`.

AI assistance was used to audit and visually verify the source PDF, implement
the disclosed adaptation, execute the frozen runs, validate artifacts, and
draft the comparison text. Quantitative claims above are traceable to the
stored solver artifacts and executable tests.
