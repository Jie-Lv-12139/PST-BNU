# TPWRS Publication Experiment Design

## Material Passport

- Origin Skill: `academic-research-suite/experiment-agent`
- Origin Mode: `plan`
- Origin Date: `2026-07-11`
- Verification Status: `PARTIALLY_EXECUTED`
- Target: `IEEE Transactions on Power Systems research paper`

## Research Question

Can a Luo-Mehrotra two-stage decomposition whose scenario oracle is a
Kocuk-style solver-backed spatial branch-and-cut method solve discrete PST tap
scheduling under uncertain AC network conditions with certified lower and
upper bounds more effectively than enumeration, direct finite-disjunction, and
weaker decomposition variants?

The PST tap has no direct first-stage cost. A nonzero tap must be selected only
because its second-stage AC operating value is better.

## Paper-Level Claims To Test

1. **Correctness:** the integrated algorithm returns the same tap vector and
   objective as exhaustive truth on domains where exhaustive truth is
   available, while independently recovered AC solutions satisfy all reported
   limits.
2. **Bound strength:** Kocuk EC/AT/SEP and OBBT reduce root and final optimality
   gaps relative to plain SOCP and weaker cut bundles.
3. **Decomposition value:** Luo master cuts reduce second-stage oracle calls
   relative to full tap enumeration and improve time or final gap relative to a
   direct finite-disjunction formulation as the number of PSTs grows.
4. **DRO value:** the distributionally robust solution improves out-of-sample
   operating risk relative to deterministic and sample-average variants at a
   measurable in-sample cost.
5. **Scalability:** one implementation path works on general meshed networks,
   not only `RingACCase`, and reports reproducible anytime gaps under fixed time
   budgets.

## Main Experimental Principle

Increasing bus count alone is not evidence for these claims. Every publication
row must use the same active Kocuk-Luo path and record:

```text
case, operating_condition, pst_count, tap_count, scenario_count, tv_radius,
method, seed, status, tap_vector, objective, AC_residual, max_limit_violation,
LB, UB, gap_percent, master_iterations, scenario_oracle_calls,
spatial_nodes, leaves, OBBT_problems, cuts_by_family, wall_seconds, peak_memory
```

No row produced by near-AC enumeration, a detached local cut probe, or a smoke
solver may be labeled as an integrated-algorithm result.

## Benchmark Data

Use versioned PGLib-OPF v23.07 MATPOWER cases. The library is maintained by the
IEEE PES benchmark task force and provides base, heavily loaded `api`, and
small-angle `sad` variants. Record the exact upstream version, file hash, and
every PST modification.

The strict PGLib v23.07 progression is
`case5_pjm -> case14_ieee -> case30_ieee`. MATPOWER `case9` is not a
PGLib-OPF v23.07 case; it may remain only as an optional non-PGLib cross-check
and does not count toward this progression.

Primary progression:

| tier | cases | purpose |
| --- | --- | --- |
| regression | current 3-bus ring | preserve the completed theory closure |
| topology gate | 4-bus chorded mesh, `case5_pjm` | remove ring-only assumptions |
| exactness | `case14_ieee`, `case30_ieee` and selected `api` variants | compare against full tap truth and direct formulation |
| performance | `case57`, `case118`, selected `api`/`sad` variants | main ablation and scalability tables |
| stress | `case300` and at least one larger PGLib case | fixed-budget anytime-gap evidence |

PST locations are fixed before optimization and must lie on detected cycle-basis
edges. Candidate locations are selected by a documented congestion/sensitivity
rule that does not inspect the final discrete optimum. At least one main-table
case in every size tier must have a physically induced nonzero optimal tap.

## Experimental Factors

### First Stage

- PST count: `1, 2, 4`, with `6` as a stress setting where feasible.
- Symmetric tap domains: `3, 7, 13` positions.
- Direct tap cost: always `0`.
- Small first-stage domains retain exhaustive truth only as an external audit;
  exhaustive values never enter the active master cuts.

Multiple fixed-location PSTs are necessary for the publication experiment:
one PST with thirteen taps is too small to demonstrate a decomposition advantage.

### Uncertainty

- Scenario counts: `5, 20, 50`, with `100` as a stress setting.
- At least `20` independent out-of-sample batches for risk evaluation.
- TV radii: `0, 0.05, 0.10, 0.20`; select the headline radius using a held-out
  calibration rule, not the test objective.
- Scenario perturbations preserve power factor and use documented spatial
  correlation or public load/renewable profiles.
- Report nominal expected cost, worst-case expected cost, tail violation rate,
  voltage/thermal violation rate, and load-shedding or infeasibility rate if the
  final physical model includes those quantities.

## Required Comparators

| ID | method | purpose |
| --- | --- | --- |
| B0 | zero-tap AC baseline | physical value of PST control |
| B1 | exhaustive tap truth | correctness on small domains only |
| B2 | direct finite-disjunction model | decomposition value |
| B3 | Luo master plus plain SOCP oracle | value of Kocuk strengthening |
| B4 | integrated Kocuk-Luo without pOBBT | value of parametric tightening |
| B5 | integrated Kocuk-Luo with root-only cuts | value of spatial branching |
| M | full Kocuk-Luo-pOBBT | proposed method |

Kocuk ablation rows additionally switch EC, AT, SEP(M), SEP(S), optimization
OBBT, and dual/pOBBT components off one at a time. A component is a supported
paper contribution only if it is solver-active in the integrated run and has a
measurable bound, node, oracle-call, or time effect.

## Verification Gates

### Gate G1: General-Mesh Correctness

- Same code path accepts at least the chorded 4-bus mesh and PGLib small cases.
- Cycle scheduling uses a scalable cycle basis; it must not enumerate all simple
  cycles on publication-size cases.
- The objective and AC certificate include every bus and branch.
- PST is on a cycle and the best tap is nonzero without direct tap cost.

### Gate G2: Exact Small-Case Agreement

- Proposed tap vector equals exhaustive truth.
- Relative objective difference is at most `1e-4`.
- AC power-balance residual and maximum constraint violation are at most `1e-6`.
- Solver-backed gap is at most `0.1%` or the tighter declared solver tolerance.

### Gate G3: Algorithmic Benefit

- Full method improves median final gap, wall time, or oracle calls over B3 and
  B4 on a predeclared majority of nontrivial instances.
- Report failures and timeouts; do not average them away.
- Use at least three timed repetitions after one untimed warm-up when runs are
  deterministic, and retain raw run-level records.

### Gate G4: DRO Benefit

- Use common random numbers for deterministic, stochastic, and DRO methods.
- Report confidence intervals and effect sizes across out-of-sample batches.
- The selected ambiguity radius must reduce a declared risk metric rather than
  merely increase the objective.

### Gate G5: Reproducibility

- One command regenerates tables from immutable case manifests and raw JSON/CSV.
- Record git commit, Python and solver versions, hardware, tolerances, time
  limit, random seeds, and input hashes.
- Generated Markdown is a view of raw results, never the only result artifact.

## Runtime Budgets

- Unit/topology gate: `10 min` per run.
- Exactness tier: `30 min` per method-instance.
- Performance tier: `2 h` per method-instance.
- Stress tier: `6 h` per method-instance.

Anytime methods report the best valid LB and AC-feasible UB at termination.
`optimal_inaccurate`, missing duals, non-finite bounds, and AC recovery failures
are separate statuses, not successful runs.

## Immediate Implementation Milestone

The first publication milestone is not a larger smoke case. It is:

1. generalize full-state AC/SOCP objectives beyond the first two non-slack buses;
2. replace factorial all-simple-cycle discovery with an explicit scalable
   cycle-basis mode while preserving the small all-simple regression path;
3. close the active two-scenario Kocuk-Luo loop on the 4-bus chorded mesh;
4. add a versioned PGLib parser and run the first standard small case;
5. generate raw and rendered reports containing the complete B0-B5-M surface.

Only after this milestone passes should `case57` and larger cases consume
substantial compute time.

Current execution state:

- items 1 and 2 are implemented and regression-tested;
- item 3 is complete on the chorded mesh: the strict two-scenario active path
  matches the nonzero AC tap, avoids visiting the third tap, and closes at a
  `0.00453%` relative gap;
- items 4 and 5 are complete on immutable PGLib-OPF v23.07 `case5_pjm` data.
  The seven-position, zero-cost PST is placed on cycle branch `4-5`; B1, B3,
  B4, and M select tap `-2`. B3 closes at `0.032886%`, B4 at `9.29e-8%`, and
  M at `6.06e-8%`. The raw and rendered comparator artifacts are
  `results/experiments/pglib_case5_comparators.json/.md`;
- the variable-level pOBBT rows now pass through each Kocuk node and the Luo raw
  multiplier ledger. Distinct load scenarios now receive their own perspective
  floor and pOBBT pool, and the floor is aggregated over the Luo ambiguity set.
  The Kocuk split rule now uses the paper's midpoint bisection. On the first
  standard case M still visits all seven taps and is slower than B4. A
  three-node incumbent spatial tree returns a leaf CGLP row to the master, so
  the branch path is closed, but this remains a transfer/exactness milestone
  rather than an algorithmic-benefit result.
- B2 is now a single binary-selector finite-disjunction MISOCP, not fixed-tap
  enumeration. B5 retains M's perspective and pOBBT rows but permits only the
  Kocuk root node. B4/M no longer have the old first-visit root-only override,
  and main-loop versus certificate work is reported separately;
- the seven-position `case14_ieee` exactness gate is complete. A zero-tap-only
  loading rule places the PST on nontransformer cycle branch `1-5`; B1 and
  B3/B4/B5/M select nonzero tap `-2`. B4/B5/M close near `5e-7%`; direct B2
  returns a valid `0.062720%` LB/AC-UB gap at tap `-3`. Every Luo method visits
  all seven taps and M builds no child node, so this is transfer/exactness
  evidence, not algorithmic benefit.
- the first two-PST standard gate is complete on case5 with branches `(5,2)`
  and nine tap vectors. B1 and B3/B4/B5/M select `(-1,1)`, but every Luo method
  visits all nine vectors and M is slower than B5. This is multi-PST
  correctness and negative performance evidence. The current one-binary-per-
  Cartesian-vector master must be factorized per PST before 4/6-device scaling
  can support a publication claim;
  The next strict PGLib gate is `case30_ieee`.
  Optional MATPOWER `case9` remains a non-PGLib cross-check and cannot satisfy
  that gate. Multiple-PST tests must pass before substantial `case57+`
  campaigns.

## Publication Readiness Interpretation

TPWRS states that it seeks technically sound, non-misleading research of lasting
value from a power-system viewpoint, and first submissions are limited to ten
pages. The experiment suite therefore prioritizes one coherent algorithmic
story over additional detached validation modules. A predicted acceptance
probability cannot be established statistically from local tests; the practical
target is to clear all five gates and then pass independent domain, methodology,
and adversarial reviewer simulations before submission.

## External Sources

- TPWRS scope and author information: https://ieee-pes.org/publications/transactions-on-power-systems/
- IEEE reproducibility guidance: https://journals.ieeeauthorcenter.ieee.org/create-your-ieee-journal-article/research-reproducibility/
- PGLib-OPF benchmark repository and v23.07 release: https://github.com/power-grid-lib/pglib-opf
- MATPOWER case format and AC OPF reference implementation: https://matpower.org/
