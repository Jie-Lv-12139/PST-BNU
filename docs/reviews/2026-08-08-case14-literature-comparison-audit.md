# IEEE 14-Bus PST Literature-Comparison Audit

> **Superseded budget note (2026-08-08):** the 0.829% incumbent-economy
> statement below describes only the frozen 900-second MIQCP run. A later,
> separately preregistered 3,600-second MIQCP run matches method M's stored AC
> objective with a cycle-space-equivalent tap. Do not cite the old economy
> statement without this qualification; use
> `2026-08-08-case14-jabr-extended-comparison-audit.md` and the extended
> comparison artifact for the current paper conclusion.

Date: 2026-08-08  
Deliverable classification: **COMPLETE**  
Component completeness: **PARTIAL** where explicitly identified below

## 1. Source verification

### Chowdhury, Kamalasadan, and Paudyal

- Verified source: Md Mahmud-Ul-Tarik Chowdhury, Sukumar Kamalasadan, and Sumit
  Paudyal, “A Second-Order Cone Programming (SOCP) Based Optimal Power Flow
  (OPF) Model With Cyclic Constraints for Power Transmission Systems,” *IEEE
  Transactions on Power Systems*, DOI
  [10.1109/TPWRS.2023.3247891](https://doi.org/10.1109/TPWRS.2023.3247891).
- Local source SHA-256:
  `ba5c5c50ec12f1947b13b673fd113a33c7c5c33c8b5a7a6e1ce3429e85a34d25`.
- Evidence locators: Section II-B, (14)--(17); Section V, Tables I and VI; and
  the conclusion. Equation (14) is the conic relaxation, (15) is cycle-angle
  consistency, and (16)--(17) define the convex angle envelope. Table I reports
  near-zero explicit cycle sums with cyclic constraints on IEEE 14, while Table
  VI reports 0.000% voltage mismatch and an average solution gap of `5.1e-09`
  for that paper's continuous IEEE 14 case.
- Critical boundary: the conclusion explicitly leaves mixed-integer OPF to
  future work. The source has neither discrete PSTs nor the present two-stage
  zero-cost PST decision semantics.

### Hayward, Doff-Sotta, Merlin, Williams, and Morstyn

- Verified source: Samuel Hayward, Martin Doff-Sotta, Michael Merlin, Matthew
  Williams, and Thomas Morstyn, “Optimal Placement of Smart Hybrid Transformers
  in Distribution Networks,” *IEEE Transactions on Smart Grid*, vol. 17, no. 1,
  pp. 161--177, Jan. 2026, DOI
  [10.1109/TSG.2025.3628489](https://doi.org/10.1109/TSG.2025.3628489).
- Local source SHA-256:
  `c84bcfac7190a97714a679d53600283d283594ea2eadd0867d1168edcc780d17`.
- Evidence locators: title page/abstract (printed p. 161), HT MILP (23.1)--
  (23.17) around printed p. 165, and the HT MILP/HT SLP comparison around
  printed p. 175. The paper jointly determines placement and utilization of
  three-phase distribution-network hybrid transformers, maximizes lifetime NPV
  from increased DG export, represents series/shunt converter compensation and
  investment limits, and uses a sequential-linear-programming procedure with a
  MILP benchmark.
- Erratum: the frozen preregistration's abbreviated citation omitted Martin
  Doff-Sotta. The complete byline above was verified visually from the PDF and
  is used in the paper material.

## 2. Model mapping and fairness boundary

| Item | Strict Kocuk--Luo method M | Chowdhury source / Group A | Hayward source / Group B decision |
|---|---|---|---|
| Network | Meshed single-phase transmission AC OPF | Meshed transmission branch-flow SOCP: directly relevant | Three-phase distribution HT planning: not network-equivalent |
| Device | Four phase-shifting transformers on cycle branches | No PST in source; Group A adds a disclosed one-hot PST admittance disjunction | SHT with series/shunt power electronics, voltage/reactive control, ratings, and investment |
| Discrete decision | Four factorized one-hot selectors, 13 positions each | Mixed-integer model is future work; Group A is an adaptation, not a verbatim reproduction | Binary HT placement and multi-period utilization, not a 13-position phase shift |
| Objective | Frozen generation cost; direct tap cost zero | Continuous OPF generation cost maps cleanly after preserving the frozen case costs | Lifetime NPV and investment cost do not map to zero-cost operational PST control |
| Physics | Strict Luo two-stage decomposition plus solver-backed Kocuk spatial certification; selected taps checked by original AC | Equations (14)--(17) map to edge SOC plus explicit angle/cycle envelopes | Linearized multi-period SHT equations are inappropriate as a transmission-PST AC reference |
| Comparable claims | Feasible cost, AC residual, errors, tap quality, bounds, certificate chain | Relaxation objective/gap, edge-SOC slack, explicit and recovered cycle residual, selected-tap AC feasibility | Device-level placement/NPV claims are not comparable; an exact factorized discrete AC-MIQCP is used as the stronger operational benchmark |

Group A is deliberately conservative toward the proposed method: besides the
faithful (14)--(17) angle-envelope mapping and the exact one-hot PST branch
admittance disjunction, it retains the repository's existing Kocuk edge-minor
cuts. It is therefore a **strengthened Chowdhury adaptation**. A negative
physical-validation outcome cannot be attributed to intentionally weakening the
source model.

Group B does not transplant the Hayward SHT model. Such a transplant would alter
the device, network, planning horizon, and objective simultaneously and would be
a straw comparison. The preregistered replacement is a factorized one-hot
nonconvex AC-MIQCP with exact PST-dependent branch equations, no warm start from
M or Group A, and a 900-second limit.

## 3. Frozen design and information firewall

- Network: `data/pglib/v23.07/pglib_opf_case14_ieee.m`, SHA-256
  `bd5c568621de65e4b0922317010868bc7fa94173807faa10ea8fdbbe77c28106`.
- Existing restoration scenario:
  `experiments/case14_13tap_zero_infeasible_restoration_formal_scenario_v1.json`,
  SHA-256
  `43abe411714dea357059443c4633e41baf9f328e6458fd9b09a86261e88c71fd`.
- PST branch indices `(0, 2, 5, 9)` are all on cycles. Each has taps
  `-6,...,6`, a 2.5-degree step, range -15 to +15 degrees, and zero direct
  cost. The metadata Cartesian size is `13^4 = 28,561`; it is never materialized
  for or passed to method M.
- Method M uses an immutable prior solver-backed result plus two fresh fixed-tap
  AC solves. The master was not rerun and received no baseline taps, baseline
  objective, independent AC state, screening truth, or Cartesian enumeration.
- Group A and Group B were executed only after
  `experiments/case14_literature_comparison_preregistration_v1.json` was frozen.
  No post-run scenario change or parameter retuning was performed.

## 4. Solver-backed results

| Method | Tap vector (index) | Phase shifts (deg) | Independent original AC | AC objective | Lower bound | Reported gap | Relative AC cost | Main solve time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Strict Kocuk--Luo M | `(2,-6,5,1)` | `(5,-15,12.5,2.5)` | `OPTIMAL` fixed-tap solve | 3259.303307 | 2375.618105 | 27.1127% | 0.0000% | 5424.210 s (immutable prior run) |
| Strengthened Chowdhury MISOCP | `(3,-1,0,1)` | `(7.5,-2.5,0,2.5)` | **INFEASIBLE** | NA | 3213.586038 | 0.0001115% | NA | 23.304 s |
| Exact factorized discrete AC-MIQCP | `(2,-3,1,1)` | `(5,-7.5,2.5,2.5)` | `OPTIMAL` fixed-tap solve | 3286.325566 | 2513.614941 | 23.5129% | +0.829081% | 900.015 s |

The fixed-tap solver's `OPTIMAL` label means that Gurobi completed its solve at
the requested fixed integer vector; its stored nonconvex continuous relative
gap is 1.955% for M and 1.968% for Group B. It is not used to claim exact global
discrete optimality.

### Uniform original-AC error metrics

All branch metrics concatenate both directed ends of each branch. `max` is the
maximum componentwise absolute difference and RMSE is the square root of the
mean squared componentwise difference.

| Method | V max / RMSE (p.u.) | P max / RMSE (MW) | Q max / RMSE (Mvar) | AC balance residual (MVA) | Max limit violation |
|---|---:|---:|---:|---:|---:|
| Strict Kocuk--Luo M | `2.22e-16 / 1.60e-16` | `1.99e-13 / 7.13e-14` | `7.53e-13 / 1.86e-13` | `2.98e-11` | `0` |
| Strengthened Chowdhury MISOCP | `NA / NA` | `NA / NA` | `NA / NA` | `NA` | `NA` |
| Exact factorized discrete AC-MIQCP | `2.22e-16 / 1.36e-16` | `1.51e-12 / 3.43e-13` | `4.01e-13 / 1.44e-13` | `2.95e-11` | `0` |

The Chowdhury row is `NA`, not zero: its selected tap has no feasible original-
AC reference state.

### Relaxation, cycle, and certificate evidence

- Group A maximum/mean edge-SOC slack is `2.2918e-9 / 3.3216e-10`; selector
  integrality residual is zero.
- Group A's explicit-theta cycle residual is zero, but the angle recovered from
  the lifted `(c,s)` state has a maximum cycle residual of `4.167639 deg`, and
  the maximum theta-to-atan link error is `3.432532 deg`. Thus a tiny edge-SOC
  slack and explicit telescoping angles do not establish a common AC phasor for
  this mixed-integer PST adaptation.
- Method M and Group B have zero recovered-angle cycle residual at stored
  precision after original-AC recovery.
- Method M passes strict Luo, integrated Kocuk--Luo, and final branching checks,
  but its global interval remains **PARTIAL** at 27.1127% after its prior wall
  limit. Group B also remains **PARTIAL** for global optimality at 23.5129%
  after 900 seconds; its lower bound and gap are stronger than M's.
- Method M evaluated 651 distinct complete tap vectors (657 combined full and
  reference touches). Group A/B exact distinct-complete-vector visit counts are
  **PARTIAL_NOT_EXPOSED_BY_SOLVER**. Group B exposes 69,370 B&B nodes and four
  solver incumbents; neither quantity is relabeled as a complete-vector count.

## 5. Paper-usable conclusion

On the preregistered meshed IEEE 14-bus restoration case, the strengthened
Chowdhury cyclic-envelope MISOCP selected `(3,-1,0,1)` with a 0.000111% solver
gap and a maximum edge-SOC slack of `2.29e-9`, yet the independently solved
original AC model proved that tap vector infeasible; its recovered-angle cycle
residual was 4.17 degrees despite zero explicit-theta cycle residual. The strict
Kocuk--Luo method selected `(2,-6,5,1)`, reproduced an AC-feasible cost of
3259.3033, and passed its strict, integrated, and branching certificate checks.
Against the exact factorized discrete AC-MIQCP benchmark, its AC-feasible
incumbent was 0.829% cheaper, although the 900-second benchmark had the stronger
lower bound and smaller reported gap (23.51% versus 27.11%). These data support
claims of AC-consistency and incumbent-economy advantage on this frozen
instance, not claims of speed or global-optimality-gap superiority.

## 6. Completion and limitations

- **COMPLETE:** two preregistered solver-backed groups, three method rows, fresh
  original-AC verification attempts for every selected tap, common metrics,
  immutable raw JSON, corrected final JSON/Markdown, tests, and a paper insert.
- **PARTIAL:** Group A AC voltage/flow error values, because its selected tap is
  provably AC-infeasible; exact Group A/B distinct complete tap visit counts,
  because the solver does not expose them; and global discrete optimality for M
  and Group B, because both retain nonzero intervals at their wall limits.
- Evidence is one frozen stress scenario. It is sufficient for a narrow
  controlled comparison but not for a population-level claim.
- Solver time is descriptive across different formulations and run budgets.

## 7. Reproducibility and disclosure

Raw solver output is preserved as
`results/experiments/case14_literature_comparison_v1.json` (SHA-256
`c66b41530f25d4d262f98a053cd15966a4025efa3d49552ee93eeb6b46fda3bf`).
The non-destructive v2 artifact corrects only reporting semantics and adds the
paper-facing summary; it does not change numerical solver output.

AI assistance was used to audit the two sources, implement the documented
baseline adaptations, run the frozen experiments, and draft the comparison
text. Every quantitative claim above is linked to stored solver output or a
verified source locator and was checked by executable tests.
