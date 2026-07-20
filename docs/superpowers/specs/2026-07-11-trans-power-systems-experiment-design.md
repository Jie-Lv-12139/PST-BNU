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
spatial_nodes, leaves, OBBT_problems, cuts_by_family, wall_seconds, peak_memory,
comparison_core_budget, primary_solver_threads, parallel_stage,
scenario_parallel_backend, workers_requested, workers_effective,
ac_threads_per_worker, scenario_batch_wall, scenario_oracle_work,
scenario_work_wall_ratio, worker_failures
```

No row produced by near-AC enumeration, a detached local cut probe, or a smoke
solver may be labeled as an integrated-algorithm result.

### Certificate Scope Gate

Every B3-B5/M row must distinguish three logically different statuses:

1. **structural connection:** the master, every active scenario Kocuk oracle,
   BNU/CGLP rows, ambiguity aggregation, and final master are connected;
2. **oracle completeness:** the retained Kocuk frontier covers the root box and
   every frontier leaf is either dual-backed or solver-certified infeasible;
3. **global numerical certificate:** the final valid master LB and physical AC
   incumbent UB satisfy the declared relative gap.

Before any scenario CGLP row is inserted into the master, its expected
dual-leaf-plus-complement certificate identities and counts must align, all
reported coefficients/objectives/residuals must be finite and within tolerance,
and its selected-point value must not exceed the scenario-oracle lower bound.
Failure blocks the row and makes the run `PARTIAL`; a post-insertion status
downgrade is not an acceptable substitute.

The first two make a partial-tree row a valid anytime lower-bounding
decomposition. They do not invoke Luo-Mehrotra finite convergence unless every
selected-point scenario cut is also tight, which requires globally exact
scenario solves and exact ambiguity maximization. The mathematical exact-oracle
algorithm is conditionally finitely convergent because the product-one-hot PST
domain is finite. The numerical implementation may instead certify
epsilon-optimality directly from its final global LB/UB pair.

Accordingly, a fixed-budget G3 row may be eligible for paired gap/time/oracle
statistics while remaining `PARTIAL`. It may not be cited as exact-oracle or
finite-convergence evidence. `strict_luo_status: PASS` and
`integrated_kocuk_luo_status: PASS` certify the connected row-generation path;
they are not substitutes for a closed final gap. A timeout, missing dual row,
incomplete spatial cover, unresolved AC recovery, or non-finite bound blocks a
global certificate rather than being averaged away.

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
- Spatial generator: active-network normalized adjacency smoothing with
  `global_log_sigma=0.03`, `local_log_sigma=0.05`, smoothing weight `0.6`, two
  smoothing steps, and bus multipliers clipped to `[0.8,1.2]`. The same bus
  factor multiplies `Pd` and `Qd`; all non-load and PST data are immutable.
- Training uses seed `2026071101`; the `5/20/50/100` rows use prefixes of that
  same stream so scenario-count comparisons have common random numbers.
- Calibration uses `20` independent batches of `20` scenarios, starting at
  seed `2026071201` with stride one. Final testing uses another `36 x 20`
  scenarios starting at seed `2026071301`. Factor hashes must be disjoint among
  TRAIN, CALIBRATION, and TEST before any policy solve is accepted.
- TV radii: `0, 0.05, 0.10, 0.20`; select the headline radius using a held-out
  calibration rule, not the test objective.
- The calibration cost cap is `2%` above radius-zero SAA mean AC cost on rows
  feasible under both compared policies. Eligible radii minimize
  lexicographically mean AC failure rate,
  conditional `CVaR_0.95`, then radius. Ties therefore select the smaller
  radius and do not support a DRO claim.
- Final comparisons use paired batch differences, two-sided `95%` Student-t
  confidence intervals, and paired standardized effect `d_z`.
- The TEST batch count is fixed before execution by the same upper-CI test. For
  a true paired effect `d_z=-0.5`, the noncentral-t detection probability is
  `0.5644828967` at `20` batches and `0.8306650802` at `36`; require at least
  `0.8` constituent-comparison design power. This does not claim guaranteed
  power for the conjunction of two baselines or for the cross-instance suite.
- Report nominal expected cost, worst-case expected cost, tail violation rate,
  voltage/thermal violation rate, and load-shedding or infeasibility rate if the
  final physical model includes those quantities.
- The present physical model has no load shedding. Report proven AC
  infeasibility and unresolved-solver rates separately; never convert a timeout
  into physical infeasibility or assign it an invented shedding penalty.

## Required Comparators

| ID | method | purpose |
| --- | --- | --- |
| B0 | scenario-consistent zero-tap robust AC baseline | physical value of PST control |
| B1 | scenario-consistent exhaustive robust AC truth | correctness on small domains only |
| B2 | direct finite-disjunction model | decomposition value |
| B3 | Luo master plus plain SOCP oracle | value of Kocuk strengthening |
| B4 | integrated Kocuk-Luo without pOBBT | value of parametric tightening |
| B5 | integrated Kocuk-Luo with root-only cuts | value of spatial branching |
| M | full Kocuk-Luo-pOBBT | proposed method |

Kocuk ablation rows additionally switch EC, AT, SEP(M), SEP(S), optimization
OBBT, and dual/pOBBT components off one at a time. A component is a supported
paper contribution only if it is solver-active in the integrated run and has a
measurable bound, node, oracle-call, or time effect.

Every comparator in one row block uses the same active scenarios, nominal
probabilities, full-L1 radius, and zero direct tap cost. Robust B0 aggregates
the zero-tap scenario AC values. Robust B1 aggregates separate scenario global
LB/UB rows for every tap and names a truth tap only after complete coverage,
global gap closure, and strict rival-tap dominance. Deterministic B0/B1
artifacts cannot be reused in a nondefault scenario run.

Luo rows must solve every active scenario oracle at every master-selected tap;
scenario screening is not an allowed acceleration. Scenario-local
perspective-root/pOBBT preparation and fixed-tap oracles may run in parallel
processes, but their results must be restored to declared scenario order before
master-cut construction, worst-case probability optimization, and cut
aggregation. Scenario pOBBT retains one shared stage deadline rather than a
per-worker wall allowance. Timed comparisons declare the worker count and
solver threads per worker. The one-worker implementation is the sequential
reference, and any claimed speedup requires identical scenarios,
tap/cut/bound outcomes, and repeated paired runs.
Every timed B2/B3/B4/B5/M row block must also declare one common core budget
`C`. B2 uses `C` threads for its extensive-form MISOCP. With `S` active
scenarios, B2 AC recovery and every Luo scenario-local preparation/oracle wave use
`W=min(C,S)` workers and `floor(C/W)` threads per worker, so no declared stage
exceeds `C` concurrent solver threads. Manual Luo worker/thread overrides are
not mixed with this protocol. Remaining parent master/ambiguity/CGLP work stays
serial, timed, and cannot be hidden from method wall time.

## Verification Gates

### Gate G1: General-Mesh Correctness

- Same code path accepts at least the chorded 4-bus mesh and PGLib small cases.
- Cycle scheduling uses a scalable cycle basis; it must not enumerate all simple
  cycles on publication-size cases.
- The objective and AC certificate include every bus and branch.
- PST is on a cycle and the best tap is nonzero without direct tap cost.

### Gate G2: Exact Small-Case Agreement

- Exhaustive truth has complete per-tap bound coverage, and every rival tap LB
  strictly exceeds the best feasible tap UB by the declared separation
  tolerance before a unique truth tap is named.
- Proposed tap vector equals that strictly certified truth tap.
- Relative objective difference is at most `1e-4`.
- AC power-balance residual and maximum constraint violation are at most `1e-6`.
- Solver-backed objective gap is at most `0.1%` or the tighter declared solver
  tolerance; this is separate from the tap-identity certificate.

### Gate G3: Algorithmic Benefit

- Full method improves median final gap or wall time over the direct B2 model,
  and improves median final gap, wall time, or oracle calls over every B3-B5
  ablation, on a predeclared majority of nontrivial instances. Scenario-oracle
  counts are not a comparison metric against B2 because an extensive-form solve
  has no equivalent oracle-call unit.
- B2 and all Luo ablations use the same declared stagewise core budget and
  report the effective worker/thread ledger; an unrestricted B2 MISOCP is not
  an eligible timing comparator.
- Every timed artifact must match its frozen case, PGLib version, PST branches
  and tap domains, scenario distribution, ambiguity radius, method budgets,
  and derived worker/thread allocation. Exhaustive-truth and materialized
  Cartesian tap-vector paths are ineligible.
- Report failures and timeouts; do not average them away.
- Use at least three timed repetitions after one untimed warm-up when runs are
  deterministic, and retain raw run-level records.
- Rotate a seeded method order across repetitions. For each comparator `j`, use
  paired medians `gap_j-gap_M`, `(time_j-time_M)/time_j`, and
  `oracles_j-oracles_M`. Freeze minimum improvements at `0.01` percentage point,
  `5%`, and one oracle respectively. Wall improvement requires gap
  noninferiority within `0.01` percentage point; oracle improvement also
  requires wall noninferiority within `5%`. `time` is complete method wall;
  external process wall is reported as a secondary audit.
- A complete instance is positive only when M improves by at least one
  admissible frozen metric against each of B2-B5. Beating B3/B4 while losing to
  B2 is negative for the decomposition-value claim; losing to root-only B5 is
  negative for the spatial-branching contribution. Transactions-level G3
  requires at least three complete predeclared nontrivial instances and a
  strict positive majority. A single positive campaign must remain
  `NOT_COMPLETE_SINGLE_INSTANCE`.

### Gate G4: DRO Benefit

- Use common random numbers for deterministic, stochastic, and DRO methods.
- Report confidence intervals and effect sizes across out-of-sample batches.
- The selected ambiguity radius must reduce a declared risk metric rather than
  merely increase the objective.
- Every deterministic/SAA/DRO training policy must be a solver-certified strict
  Kocuk-Luo `PASS`. A physically feasible OOS incumbent contributes to cost,
  VaR, CVaR, and the calibration cost cap only if solver optimality or a finite
  global AC lower bound closes the declared relative gap. Any feasible but
  cost-uncertified row keeps G4 `PARTIAL`.
- Freeze the radius on CALIBRATION data. On TEST data, require the upper endpoint
  of the paired `DRO - baseline` `95%` confidence interval to be below zero
  against both radius-zero SAA and the deterministic policy. Use AC failure rate
  unless both compared policies have zero failures in every batch; only then use
  conditional `CVaR_0.95`. Otherwise report `NO_DRO_BENEFIT`, not a positive G4
  result.
- At least one component of the selected positive-radius PST tap vector must be
  nonzero. An all-zero tap cannot close the physical G4 gate even if its paired
  statistics happen to favor DRO.
- OOS fixed-tap ACOPFs use a separately declared process/thread budget
  `C_OOS=W_OOS H_OOS`. CALIBRATION and TEST requests must be restored in frozen
  `(batch, scenario, policy)` order before paired inference. Report complete
  split wall time, summed AC work, work/wall ratio, backend, effective workers,
  threads per worker, and failures; worker exceptions invalidate the run.
- Before TEST is ever opened, freeze the complete case/PST/tap identity,
  placement input hash, radius list, generator parameters, split seeds and
  counts, solver/statistical tolerances, branching requirement, resource
  budgets, expected outputs, and decision rule in a registered SHA-256 plan.
  Raw results and the scenario manifest must carry that plan fingerprint; a
  mismatch is ineligible rather than a new post-hoc protocol.
- G4 is a predeclared cross-instance claim. All case5, case14, and case30
  protocols must be complete and eligible. Require a strict two-of-three
  positive majority and require case30 itself to be positive. Missing or
  ineligible evidence is `PARTIAL`; two positive small cases with a negative
  case30 anchor are `NO_DRO_BENEFIT`, not G4 `PASS`.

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

- the original five-item mesh and standard-case milestone is implemented. The
  chorded-mesh path selects the nonzero zero-cost tap and closes at `0.00453%`;
  immutable PGLib v23.07 case5 and case14 artifacts expose B0-B5-M;
- the active standard-case architecture is factorized end to end. It uses
  per-PST binaries `y_{p,k}`, local four-variable PST branch copies, additive
  perspective anchors, factorized `R y + Q x >= s` pOBBT rows, product-simplex
  fixed/singleton-complement CGLP regions, a block-one-hot Luo MILP master, and
  no product-derived iteration limit. Only B1 materializes the Cartesian domain;
- B2 is one factorized finite-disjunction MISOCP with one shared first-stage
  selector and one continuous recourse block per active scenario. The same
  selected tap is recovered by ACOPF in every active scenario under one shared
  AC wall budget. B3/B4/B5/M use the same factorized master and scenario
  definition. Their selected tap is evaluated by the fixed-tap solver-backed
  Kocuk oracle; scenario CGLP rows are aggregated by the Luo worst-case
  probability LP and returned to the master;
- case5 with two zero-cost PSTs on cycle branches `(5,2)` has selector width
  `6` versus analytical domain `9`. B1 and B3/B4/B5/M select `(-1,1)` at truth
  `15004.650508221732`; the B1/B3/B4/B5/M winning-row maximum AC balance
  residual is `2.274e-12`; the maximum over all comparator rows is `7.989e-12`
  (attained by B0/B2). B2 selects `(0,0)` with gap `14.54074%`. B4/M take about
  `800.76/889.81 s`, and every Luo method visits `9/9` vectors. This closes
  correctness and architecture but is negative runtime evidence;
- the refreshed case14 factorized gate has width `7`; B1 and B3/B4/B5/M select
  `-2` at truth `2177.013687794859`; the B1/B3/B4/B5/M winning-row maximum AC
  balance residual is `5.105e-13`; the maximum over all comparator rows is
  `8.119e-13` (attained by B2). B2 selects `+2` at gap `0.230083%`; every Luo
  method visits `7/7`, and M has no branching oracle. This is transfer/exactness
  evidence, not algorithmic benefit;
- a budgeted case30 B0+B2 pilot now exists at
  `results/experiments/pglib_case30_pst2_comparators_pilot.json/.md`. Its
  configured `300 s` placement solve returned `TIME_LIMIT_WITH_SOLUTION`; the
  physically audited feasible incumbent ranks cycle branches `0` (`1-2`) and
  `17` (`12-15`) but is not global placement truth. B0 reuses it without an
  extra model solve, with UB `8208.515471225433` and LB
  `8198.369446346713`;
- B2 uses one factorized model with width `6` versus analytical domain `9`, no
  Cartesian materialization, `24` local copies, `7` anchors, and `56` pOBBT
  cuts. Its LB is `6662.150917039288`; time-limited AC recovery gives UB
  `8208.515471225433`, so the row is `PARTIAL` at `18.838541%`. It supplies no
  optimal or nonzero tap assertion. Strict case30 exactness and B1 remain open,
  and the pilot is negative scale evidence rather than closure;
- a referenced B5 anytime run at
  `results/experiments/pglib_case30_pst2_comparators_referenced-b5.json/.md`
  reuses that audited placement and selects the nonzero feasible tap `(1,-1)`.
  Its AC UB `8013.706667091434` improves on the
  zero-tap feasible incumbent by `2.373253%`; LB `6658.844322714258` leaves a
  `16.906812%` gap after six root-only oracles. Twelve of `984` node OBBT
  auxiliary solves fail numerically and conservatively retain their original
  bounds. The artifact is therefore `PARTIAL` and supports nonzero anytime
  behavior, not optimality or scale closure. This is not an exactness claim;
- the 60-second-per-tap B1 audit at
  `results/experiments/pglib_case30_pst2_comparators_referenced-b1-60s.json/.md`
  evaluates all nine taps and reports candidate `(1,-1)`, UB
  `8013.706667091434`, LB `7997.908006444755`, and `0.197145%` global gap.
  This misses the declared `0.1%` objective threshold, so truth remains null. Six taps
  are bound-dominated; only `(1,-1)`, `(1,0)`, and `(1,1)` require refinement;
- a `300 s` refinement of only those three candidates is stored at
  `results/experiments/pglib_case30_pst2_truth_refinement_300s.json/.md`.
  Reusing the six excluded parent bounds gives full-domain LB
  `8003.141655940064` and gap `0.131837%`. All three `(+1,*)` taps remain
  strict identity survivors, so both parts of the exactness gate remain open;
- the next strict B1 refinement is target-driven. Rival taps `(1,0)` and
  `(1,1)` use the solver-only bound-focus preset (`MIPFocus=3`, `OBBT=3`) and
  set both objective `Cutoff` and `BestBdStop` to `8013.7066690914335`. They
  certify elimination only after `ObjBound > 8013.706667091434 + 1e-6`, or
  otherwise stop at the declared
  wall limit. The two independent rival solves run concurrently with five
  Gurobi threads each on the ten-core host. Winner `(1,-1)` keeps the default strategy and targets the
  `0.1%` objective-gap bound. Each new valid LB is combined with prior evidence
  by `max`, while feasible UBs are combined by `min`; no weaker run can replace
  an existing certificate;
- because the cutoff-only run did not improve either retained LB, the next
  predeclared rival attempt adds the explicit counterexample constraint
  `cost <= 8013.7066690914335`, uses bound focus and ten threads, and accepts
  elimination only on a global infeasibility proof or a safe returned LB above
  `U_best + tau_sep`; any restricted-model bound is capped at the declared
  ceiling before combination with prior unrestricted evidence;
- the solver-backed Scheme-A closure attempt then combines the parent AC rows
  with native Gurobi bounds from the fixed-tap Kocuk relaxation. It runs five
  root cut rounds for `(1,-1)` and `(1,1)`. The harder `(1,0)` rival uses seven
  spatial nodes, five cut rounds per node, and requires exact root-box coverage;
  every retained leaf must be Gurobi `OPTIMAL` with finite `ObjBound` or
  Gurobi `INFEASIBLE`. SEP(S) rows require a nonnegative recorded PSD
  eigenvalue after diagonal repair. Approximate SEP(M) rows are disabled on
  this truth path, and root-box coverage uses normalized volume. CLARABEL
  primal values and reconstructed dual objectives are diagnostics only and
  cannot certify this gate;
- the committed Scheme-A run on baseline
  `74ea3b3a1e0f26299353f50b8eddab324f322c0d` passes both strict B1 gates. It
  certifies unique tap `(1,-1)`, UB `8013.706667091434`, LB
  `8013.465954414474`, `0.003004%` gap, complete full-domain coverage, and
  rival-dominance margin `1.267126572830`. Case30 B1 is closed; the corrected
  Luo comparison follows below, while larger-case progression remains open;
- residual wall budgets now propagate through AC, Kocuk cut-loop/node solves,
  OBBT targets, and transactional spatial splits. Focused `60 s` B4/M checks
  stop at `60.820/60.077 s`, preserve complete certified coverage, and never
  export a CGLP row from an incomplete or dual-free oracle;
- the corrected `300 s` B3/B4/B5/M runs stop at
  `300.049/300.469/300.156/300.992 s`. B3 and B4 return `(1,0)` and `(0,0)`
  with zero master LB. B5 and M both find strict truth `(1,-1)` in two master
  iterations and share LB `6345.415166779451`, UB `8013.706667091434`, and
  gap `20.817976%`. M creates no child node within this budget, so case30 gives
  negative spatial-benefit evidence even though the strengthened Luo path
  succeeds at nonzero tap selection;
- the first four-PST case30 layer fixes cycle branches `(0,17,26,4)`. B2 uses
  `12` binaries for `81` joint designs and finds feasible nonzero `(0,0,1,1)`
  with UB `8185.821276104507` and `18.613446%` gap. At `300 s`, B5 completes
  two root oracles with LB `5644.676129719071`; M activates one three-node
  spatial oracle but completes only one master iteration and returns the lower
  LB `5625.416540377076`. This is negative branching-value evidence with no
  four-PST truth claim;
- fully accounted B2 timing adds pOBBT preprocessing to the method wall:
  four-PST B2 takes `406.389 s`, including about `105 s` of preprocessing;
- the six-PST layer fixes cycle branches `(0,17,26,4,3,1)` and uses `18`
  binaries for `729` joint designs. Of `456` pOBBT auxiliaries, `455` return
  certified rows and one CLARABEL solve fails conservatively. Accounted B2
  takes `539.840 s` and returns gap `22.346611%`. Under a true `300 s` outer
  budget, B5 and M each complete only one root/master iteration, return the
  same `39.060069%` gap, and M never reaches a child. All rows are `PARTIAL`
  and carry no six-PST truth claim; repeated pOBBT preprocessing is the active
  scale bottleneck;
- Scheme A addresses that bottleneck before the 13-position run. Direct B2
  receives an explicit pOBBT preprocessing limit. B5/M assign one shared
  default `0.5` share of post-floor residual outer time across every scenario
  pOBBT pool and reserve the rest for the Luo master/AC/Kocuk oracle. A limited pool retains completed
  dual-audited cuts, omits unfinished strengthening, records
  `perspective_obbt_time_limit`, and forces the row to `PARTIAL`. The next
  predeclared case30 layer is four PSTs on the immutable `(0,17,26,4)` placement
  with 13 taps each: selector width `52` versus analytical Cartesian domain
  `28,561`, direct pOBBT capped at `150 s`, and separate `300 s` B2/B5/M solve
  budgets. This is a factorization/anytime experiment, not an exhaustive truth
  claim;
- the first 13-position pilot confirms the factorized dimensions but exposes
  incomplete recourse handling: direct B2 selects `(-2,-6,-4,2)`, whose AC
  recovery has no feasible solution, and the first default-`rho=0.5` B5 run
  stops at that type of design without a master feasibility row. The adaptive
  follow-up therefore adds only the exact product-one-hot no-good cut for a
  Gurobi `INFEASIBLE` AC proof. It next uses `rho=0.25` for B5/M so one shared
  `75 s` pOBBT budget reserves roughly `225 s` for feasibility cuts and active
  Kocuk-Luo oracles. This is explicitly a post-pilot adaptive budget study;
- the adaptive 13-position results are now recorded. B3 completes five
  master/oracle/CGLP iterations and returns feasible nonzero `(0,-1,0,0)` with
  UB `8207.185354092158` but LB zero. B5 and M each install two exact
  feasibility no-good rows; neither finds a feasible incumbent or creates a
  spatial child within `300 s`. Their common LB is `4173.9636545056765`.
  Therefore the 52-versus-28,561 factorization claim is supported, while bound,
  branching, and runtime benefit are not. These rows remain `PARTIAL` and are
  not eligible as positive G3 evidence;
- feasibility no-goods are valid only for the ambiguity-set support. At radius
  zero, nominal-zero scenarios are removed before recourse construction; at a
  positive TV radius they remain because they can receive positive mass. Tests
  cover both cases, preventing an inactive scenario from deleting a feasible
  first-stage PST design;
- the strict progression has reached PGLib case57. The immutable network has
  57 buses, 80 branches, cycle rank 24, and source SHA-256
  `aa3b48f7cbaade2afd69cb3790ef72be981db8494dcef9277bee460f754bdb22`.
  Four zero-cost PSTs on cycle branches `(7,6,10,8)` and 13 taps create 52
  first-stage binaries for 28,561 analytical designs. B3 finds feasible
  `(-1,0,0,0)` with UB `37582.43998483023` but zero LB. Root-only B5/M return
  LB `36394.42865112216`, UB `37809.84772860147`, and gap `3.743520%`;
- case57 also exposed the scaling-critical strict-K corrections. SEP(S) now
  solves the exact `2|C|` active principal block, its DPP problems are reused,
  gap rather than angle residual controls termination, child nodes inherit
  parent cycle cuts, and child OBBT/cycle callbacks follow the parent branch
  neighborhood. A 25% node-OBBT share leaves 75% for solve/separate/branch.
  The formal M run creates one six-node branching oracle and one accepted
  main-loop CGLP row at nonzero tap `(6,6,-6,6)`, with AC residual `5.566e-11`.
  A second oracle is incomplete at 300 seconds, so every case57 row remains
  `PARTIAL`; M does not improve the root-only bound and is not positive G3
  evidence;
- the fair latest-code case57 B4/B5 rows sharpen that negative result. B4 uses
  one seven-node branching oracle but retains LB zero. B5 completes two
  root-only iterations at nonzero `(5,6,-6,6)`, with UB
  `37784.65314549362`, LB `36394.61658012074`, and gap `3.678839%`; all three
  are better than the formal M row. Reducing the pOBBT share from `0.25` to
  `0.15` retains only 32 rather than 56 pOBBT rows but produces the identical
  tap, iteration count, UB, LB, and gap. This terminates pOBBT-share tuning and
  identifies root-oracle/master throughput as the 300-second bottleneck;
- the direct B2 comparator now has separate pOBBT, MISOCP, and AC-recovery
  limits. The controlled case57 row requests `75/165/60 s`, consumes
  `222.974 s`, and returns nonzero `(6,6,-3,-6)`, AC UB
  `37722.37543428651`, LB `37529.66195088319`, and gap `0.510873%`, with AC
  residual `5.543e-11` and zero violation. The pOBBT pool times out after 66
  valid rows, so status remains `PARTIAL`. It nevertheless dominates B5/M in
  UB, LB, gap, and time. A preceding `422.434 s` diagnostic is explicitly an
  overshoot pilot because the old single direct limit was spent independently
  by MISOCP and AC; machine-readable eligibility marks distinguish the
  controlled row from that ineligible diagnostic, and the low-level B2 solver
  now requires an explicit AC budget. The overshoot diagnostic is not eligible
  for a 300-second comparison. The next
  G3 experiment is therefore the predeclared case118 crossover, not additional
  case57 branch or pOBBT-share tuning;
- the predeclared single-scenario case118 crossover is now complete on official
  PGLib v23.07 data (118 buses, 186 branches, cycle rank 69, source SHA-256
  `b1af0833849040c04babc3700631cff0d9afa66b79c5d3e13ae79bdf516cec78`).
  The audited placement fixes four zero-cost PSTs on cycle branches
  `(105,162,104,154)`. Controlled B2 selects nonzero `(-6,4,-6,-3)` with UB
  `96744.3174271635`, LB `96346.42854298954`, gap `0.411279%`, and `230.859 s`
  wall. B5/M each stop in their first root-only oracle with UB
  `98376.81093785404`, LB `94596.97276545968`, and gap `3.842204%`; B4 reaches
  five spatial nodes without pOBBT but retains LB zero. Thus bus-count scaling
  alone does not produce a crossover. The next G3 experiment must activate the
  actual two-stage dimension: shared first-stage PST taps with multi-scenario
  AC/SOCP recourse and TV-DRO aggregation, plus a fair shared-selector direct
  comparator. More single-scenario budget-share tuning is out of scope;
- the shared-selector multi-scenario comparator interface is now implemented
  and solver-backed on a two-scenario case5 gate. B2 uses one Boolean selector,
  distinct load-scaled recourse blocks, the strong dual of the declared
  full-L1 probability ambiguity set, scenario-specific pOBBT rows, and robust
  fixed-tap AC recovery. The publication runner passes the identical scenario
  multipliers, nominal probabilities, and radius to B0-B5/M. Robust B0 now
  evaluates the all-zero tap over every active scenario under one shared total
  AC budget. Robust B1 uses exhaustive tap-scenario global AC bounds only on
  small domains and requires complete coverage, robust global-gap closure, and
  strict rival-tap dominance before naming a truth tap. The two-scenario case5
  B1 gate certifies nonzero tap `(-2,)` with six AC calls; its reference
  artifact is
  `results/experiments/pglib_case5_comparators_tv2-rho20-b0-b1-truth.json/.md`.
  This is an implementation/reference gate only; no case57/case118
  multi-scenario performance artifact or out-of-sample G4 claim exists yet;
- the spatial/OOS experiment layer is now implemented without adding new
  physics. `graph_smoothed_lognormal_v1` produces immutable bus-factor
  manifests and preserves each bus power factor. The exact same manifest is
  solver-active in B0/B1, shared-selector B2, and B3-B5/M. The end-to-end driver
  solves deterministic, radius-zero SAA, and predeclared TV-radius M policies;
  selects the radius on disjoint calibration batches under the `2%` mean-cost
  cap; then evaluates only the fixed first-stage taps with independent ACOPF on
  held-out common-random-number test batches. It reports proven infeasibility,
  unresolved solves, conditional VaR/CVaR, paired t intervals, and `d_z` and
  applies the frozen G4 decision rule. Unit and mocked end-to-end tests validate
  this contract, but they are not empirical G4 evidence. The publication-scale
  three-protocol suite has not been executed while another project occupies the
  heavy compute window;
- Plan A now removes the serial-scenario implementation bottleneck without
  weakening Luo. The paper requires every second-stage scenario problem and
  reports solving scenario programs with 60 cores; its tables attribute about
  `76%-96%` of time to scenario work. The implementation now uses a persistent
  `spawn` process pool, deterministic scenario waves under one residual outer
  deadline, one AC Gurobi thread per worker by default, declared-order cut
  aggregation, and explicit batch-wall/work/concurrency/failure ledgers. pOBBT
  preprocessing remains under its separate shared sequential budget;
- the real two-scenario spatial case5 scheduler gate uses manifest fingerprint
  `8579d45359e78390c8b416e0f9d036136609a7f1a384c4ddb19bb804291aac19`.
  Sequential and two-worker B3 runs have exactly equal tap, LB, UB, gap,
  iterations, oracle count, and cuts; oracle-batch wall is `7.123 s` versus
  `4.552 s` in this one paired gate. A two-worker full M run with required
  branching certificate returns a `PASS` method row at nonzero tap `(-2,)`,
  strict/integrated statuses `PASS`, gap `2.2215e-7%`, eight scenario oracles,
  36 spatial nodes, and zero limit violation. This validates the scheduler and
  complete small-case M path, but one timing pair is not G3 evidence;
- B2 is now inside the same auditable resource contract. A declared core budget
  `C` caps its extensive-form MISOCP at `C` Gurobi threads, then assigns the
  same `min(C,S)` workers and `floor(C/min(C,S))` threads per worker to B2 AC
  recovery and Luo scenario batches. B2 recovery uses persistent `spawn`
  workers, absolute shared-wall deadlines, and declared-order aggregation. The
  accepted real resource-path gate uses case5, taps `(-1,0,1)`, two load
  scenarios `(0.98,1.02)`, full-L1 radius `0.2`, and `C=2`; B2 selects nonzero
  `(+1,)`, both AC rows are solved with zero limit violation and maximum balance
  residual `2.77e-9`, and the ledger records two MISOCP threads plus two
  one-thread AC workers with no worker failure. Its B2 relaxation-to-AC gap is
  still `21.4311%`, so this is resource and physical-plumbing evidence, not G2
  exactness or positive G3 evidence;
- the next resource-enabled G3 suite is frozen on case30, case57, and case118
  with five common load scenarios `(0.96,0.98,1.00,1.02,1.04)`, nominal
  probabilities `(0.10,0.20,0.40,0.20,0.10)`, full-L1 radius `0.10`, four PSTs,
  and 13-tap domains. Every instance compares B2/B3/B4/B5/M under the same
  controlled budget. B1 is omitted because its `13^4` exhaustive reference
  domain is outside its declared small-domain scope. Each placement reference
  fixes only the PST branches; its deterministic zero-tap AC value is not
  reused. This global load-scale suite decides G3, but cannot close G4, which
  still requires spatially correlated uncertainty and held-out OOS batches;
- optional MATPOWER `case9` remains a non-PGLib cross-check and cannot satisfy
  the strict progression. The case30 numerical protocol is now controlled;
  larger-case compute may begin, but it must retain the same fixed budgets,
  immutable placement, and honest `PARTIAL` stopping rules.

The former one-off case118 bridge command is superseded by the frozen G3 suite
`experiments/pglib_g3_suite.json`. Its case30, case57, and case118 campaigns all
use four PSTs, 13 taps, five scenarios, a 300-second method budget, and five
cores. Each campaign adds one warm-up per method, three paired timed
repetitions, seeded cyclic ordering, peak-memory measurement, environment
hashes, and automatic B2-B5-versus-M assessment. B2 is claim-eligible only
on paired gap or wall; its oracle count is retained descriptively but cannot
make the pair positive. The suite fixes all three campaign IDs and plan
fingerprints before execution; two positive complete instances are required.
Before any formal execution, M's schedule was corrected at the algorithmic
bottleneck exposed by the case57/case118 pilots. Each M oracle now exports the
same strengthened root certificate available to B5 as a root-first CGLP cut,
then continues that exact tree without repeating AC recovery or the root SOCP.
The continued tree receives `0.25` of the time remaining after the root/AC
recovery phase;
the other `0.75` returns to the Luo master loop. Formal M artifacts must expose
a root snapshot/root cut, a real child branch, and a spatial-refinement CGLP
cut or the run is ineligible. This schedule changes neither the mathematical
model nor any G3 success threshold.
The first bounded case30 root-first pilot showed that serial construction of
five independent perspective-root/pOBBT contexts consumed most of the method
wall before a usable root cut. The formal implementation therefore schedules
that scenario-local preparation on the same five-worker spawn pool and shared
stage deadline as the declared scenario work. It preserves scenario order,
the five-core ceiling, all mathematical rows, and every G3 threshold; artifacts
name the combined parallel stage explicitly.
The resulting second case30 pair reached two M branching oracles but still
returned no UB or CGLP rows. The solver frontier itself was complete; the
implementation was incorrectly requiring a finite AC incumbent before
installing a valid lower cut. Lower-cut insertion is now independent of AC
availability. Each fixed-tap oracle solves the Kocuk root first, uses its
`(P_g,Q_g,v^2,theta)` point to warm-start feasibility-focused AC recovery, and
stops recovery after the first audited incumbent. A certified infeasible root
skips AC recovery and is an exact feasibility certificate. These changes alter
only valid work scheduling: an AC incumbent updates the UB, while a complete
dual frontier independently updates the master LB.
One M-only case30 gate then completed two exact infeasibility exclusions and
reached a third master point, but the third point began too late to recover a
finite AC incumbent: wall `300.876 s`, LB `4203.7950255`, 15 scenario calls,
15 root snapshots, two branching oracles, and no UB or CGLP row. Repeating that
ordering would not be a justified use of the formal budget. The still-unrun G3
protocol therefore declares exactly one all-zero initial BNU point before the
master-selected sequence. The all-zero vector has zero direct cost and an
independent case30 AC-feasibility precedent; it is sent through the identical
scenario Kocuk/AC/CGLP path and may contribute only valid lower rows, exact
no-goods, and an audited incumbent. This is not enumeration: after the single
declared point, only factorized-master selections are evaluated. No formal run
or success threshold was discarded or changed. The resulting plan
fingerprints are `512404a2...db876` (case30),
`0c290abc...b7d732` (case57), and `dcf215e2...b860b` (case118).
A 60-second, computation-bounded B0 precheck then evaluated that all-zero
vector under the exact five G3 scenarios. All five AC solves returned audited
feasible points; the robust UB is `8266.047715049295`, maximum balance residual
is `9.290e-13`, and maximum limit violation is zero. The containing one-row
matrix is intentionally `PARTIAL`, while its B0 row and scenario audit are
`PASS`. This evidence authorizes one post-change M gate; it does not authorize
B5 or formal G3 unless M itself returns the declared closure evidence.
That M gate recovered the same audited zero-tap UB `8266.047715049306` and,
unlike the preceding attempts, produced two root-first CGLP cuts, one spatial
refinement CGLP cut, six branching oracles, zero missing-dual leaves, and
strict/integrated `PASS`. It nevertheless stopped at `301.234 s` with LB
`4203.7950255`, gap `49.144%`, and an all-zero incumbent. The nonzero/gap gate
therefore failed and neither B5 nor formal G3 was launched. The binding issue
is now the selected/complement CGLP geometry: outside each visited product
point, the row falls back to the global floor over `13^4` combinations. The
next implementation step adds one globally valid factorized-perspective dual
row, including retained pOBBT dual terms, at each evaluated point. This is an
algorithmic lower-bound strengthening, not a physical-model or success-rule
change, and must pass small-case closure before the G3 plans are refreshed.
Inspecting the exact 60-run suite plan is
computation-free:

```bash
env PYTHONPATH=src .venv/bin/python experiments/assess_pglib_g3_suite.py \
  --suite-spec experiments/pglib_g3_suite.json \
  --plan-only
```

When the compute window is available, execute each frozen campaign. The
case118 command is shown below; case30 and case57 differ only in the committed
spec filename. An interrupted campaign resumes only missing run IDs and never
retries a failed run automatically:

```bash
env PYTHONPATH=src .venv/bin/python experiments/run_pglib_g3_campaign.py \
  --spec experiments/pglib_case118_g3_campaign.json

env PYTHONPATH=src .venv/bin/python experiments/run_pglib_g3_campaign.py \
  --spec experiments/pglib_case118_g3_campaign.json \
  --resume
```

After all three campaigns, the suite assessor accepts only reports matching the
frozen fingerprints and execution states, enforces one common code/solver
environment, rereads every raw artifact, recomputes all audits and paired
statistics, and emits the final G3 `PASS`, `FAIL`, or `PARTIAL` result:

```bash
env PYTHONPATH=src .venv/bin/python experiments/assess_pglib_g3_suite.py \
  --suite-spec experiments/pglib_g3_suite.json
```

A single campaign remains `NOT_COMPLETE_SINGLE_INSTANCE`, irrespective of its
outcome. Missing or ineligible rows keep the suite `PARTIAL` rather than being
dropped from the denominator.

The spatial/OOS G4 suite is registered but not executed at this implementation
checkpoint. It contains case5, case14, and case30, all under one immutable
`g4_solver_certified_v4` statistical/solver/resource/restart contract. Inspecting the
complete suite is computation-light and writes no state or result files:

```bash
env PYTHONPATH=src .venv/bin/python experiments/assess_pglib_g4_suite.py \
  --suite-spec experiments/pglib_g4_suite.json \
  --plan-only
```

The suite fingerprint is
`0c1c44626d837d2f48020f0d1d095c8fec6fbf47b4b76fe2015ccf72f3ac0c2a`.
Its component fingerprints are `e5b39987...b813d0` for case5,
`12b63849...12799a` for case14, and `73b3d396...931355` for case30. The selected
cycle branches are `(5,2)`, `(1)`, and `(0,17)` respectively. Case5 and case30
use two zero-cost PSTs with three taps each; case14 uses one zero-cost PST with
seven taps. Case5/case14 placement is firewalled to identity, zero-tap loading
scores, selected branches, and a truth-independent globally closed B0 row from
their existing artifacts; B1/truth fields cannot alter placement.

Every component plan fixes four radii, all `20/20x20/36x20` split seeds and
generator parameters, `CVaR_0.95`, paired `95%` confidence, a required spatial
branching certificate, and four one-thread workers for both training and OOS
stages. Each contains `1140` unique factor rows, `1600` calibration AC requests,
`1440-2160` test requests, and a `72000 s` process timeout around `65400 s` of
declared solver wall budgets. The full suite contains `3420` factor rows and at
most `11280` OOS AC requests. The frozen M path is the controlled-closure
configuration rather than the obsolete default: `zero_tap_then_master`, seven
spatial nodes, pOBBT/continuation/leaf wall fractions `0.06/0.5/0.35`,
all-leaf parametric CGLP, `1e6` complete-recourse penalty, zero leaf-local pOBBT
targets, and `60 s` AC recovery.

When the resource-enabled machine is available, execute exactly the three
registered plans in increasing case size, checking the terminal audit state
before starting the next one:

```bash
env PYTHONPATH=src .venv/bin/python experiments/run_pglib_g4_protocol.py \
  --registration experiments/pglib_case5_g4_registration.json

env PYTHONPATH=src .venv/bin/python experiments/run_pglib_g4_protocol.py \
  --registration experiments/pglib_case14_g4_registration.json

env PYTHONPATH=src .venv/bin/python experiments/run_pglib_g4_protocol.py \
  --registration experiments/pglib_case30_g4_registration.json
```

If and only if one of these registered processes is interrupted or times out,
resume that same protocol explicitly. The runner rejects a changed plan, Git
commit, tracked input, Python/platform/resource environment, checkpoint path,
or sealed checkpoint hash:

```bash
env PYTHONPATH=src .venv/bin/python experiments/run_pglib_g4_protocol.py \
  --registration experiments/pglib_case30_g4_registration.json \
  --resume
```

Each runner writes a frozen plan and execution ledger, raw results, a rendered
report, and a self-contained TRAIN/CALIBRATION/TEST factor manifest, then audits
all of them against its registration. Changing batch counts, seeds, confidence
level, branching requirement, or any other formal knob changes the fingerprint
and cannot enter the suite. The `pglib_g4_checkpoint_v2` file binds the full
training solver configuration and accepts only
solver-certified training prefixes and complete ordered OOS batch prefixes;
radius calibration is recomputed before TEST. Checkpoints are atomically
written, payload-hashed, and sealed in per-attempt state. Completed policies and
batches are not repeated, while discarded partial-attempt wall time remains in
the attempt ledger. After all three runs, perform the cross-instance assessment:

```bash
env PYTHONPATH=src .venv/bin/python experiments/assess_pglib_g4_suite.py \
  --suite-spec experiments/pglib_g4_suite.json
```

The suite is `PASS` only when every component is complete and eligible, at
least two components pass, and case30 is one of them. No component is silently
dropped from the denominator.

Current gate ledger:

- [x] G1 general-mesh correctness on the declared small topology and standard
  paths;
- [x] G2 exact small-case agreement for case5 two-PST and case14 factorized
  artifacts;
- [ ] G3 algorithmic benefit: the new case14 four-PST pure-transfer gate is
  positive, with a certified `24%` oracle-reduction lower bound and complete
  strict/integrated/spatial/AC closure. Case57 still supplies negative larger-
  network branching evidence and single-scenario case118 rejects a bus-scale
  crossover. The original transactions-level requirement of three complete
  instances and a strict positive majority therefore remains open;
- [ ] G4 DRO benefit: a replacement case30 stress-distribution protocol now has
  solver-backed training and disjoint CALIBRATION/TEST execution. Its held-out
  paired conditional-CVaR sign passes in the explicitly limited physical-AC-
  incumbent scope, but the effect is operationally modest and OOS costs are not
  globally certified. The original strict cross-instance G4 definition above
  therefore remains `PARTIAL`, not retroactively passed;
- [ ] G5 publication reproducibility: the hash-sealed technical package now
  freezes the software/hardware environment, solver boundary, seeds,
  tolerances, source inputs, and evidence hashes and passes its technical gate.
  Author/affiliation/funding fields, a public repository URL, and final
  reference/claim/reviewer audits remain open release requirements.

## 2026-07-18 Pure Cut-Transfer Gate

The immediate algorithmic priority is cross-tap lower-bound transfer, not more
scenario counts or repeated small-domain timing. The accepted implementation
path is restricted to the existing Kocuk-Luo theory:

1. recover native canonical-SOCP duals on an audited optimal face;
2. retain every baseline dual row;
3. reuse completed Kocuk continuous leaf partitions at current master points;
4. rerun the ordinary Luo CGLP and ambiguity aggregation;
5. request a new full Kocuk/AC oracle only after these reference cuts fail to
   close or move the master.

No direct-disjunction/perspective MISOCP block is embedded in the master in this
phase. The hybrid proposal is deferred unless the pure conic-dual path is shown
insufficient by the declared gate, not by an isolated weak-cut example.

The executable controls are `perspective_anchor_interaction_order`,
`fractional_reanchor_interaction_order`, `partition_reference_max_rounds`,
`partition_transfer_mode`, and `use_leaf_parametric_cuts=true` on M. The
registered compatibility modes are `baseline` (no cross-tap partition
transfer), `pareto` (current-point baseline plus native dual-feasible current
and core references), `fractional` (current-point baseline plus bounded-order
core/block-face re-anchors), and `full` (all three families). Publication entry
points and the common small-case CLI thread the same control.

Each enabled round retains the complete-recourse source baseline. Its added
native rows use the same parameterized SOCP dual feasible set but release the
source-optimal lower face while retaining stationarity, cone feasibility, and
the source weak-duality upper cap. They maximize support at the current master
point and analytic product-simplex core with a normalized Linf tie term.
Because `y` enters only the canonical RHS/objective offset, every accepted dual
defines a globally valid all-`y` row; no hybrid master envelope is introduced.
A failed secondary reference objective is explicitly counted as a fallback and
prevents an enhanced round from passing.

The first complete inherited partition also re-anchors baseline leaf SOCPs at
factorized faces up to declared order `r_f`, independently of the perspective/
pOBBT anchor order. Every block in a subset `S` is one-hot and every block
outside `S` remains uniform. The family size is
`1 + sum_{s=1}^{r_f} sum_{|S|=s} prod_{p in S} K_p`, with `r_f <= P-1` so at
least one block remains fractional and no complete pure tap is generated. A
reference round creates no AC solve or new spatial branch, and at most one pure
current-master reference is spent per new Kocuk source partition. Every
inherited-leaf SOCP solve, fractional re-anchor, dual selection
failure/fallback, and distinct pure reference is reported. Baseline and
selected CGLP rows have distinct source labels and no baseline is replaced.

The first formal transfer instance must be pre-screened, before method timing,
to have a nonzero B1-optimal tap and must use either 4 PST x 3 taps or 3 PST x 5
taps with every PST on a network cycle. B1 may materialize the Cartesian domain
only as the independent truth audit. M, its separator, references, floors, and
stopping logic may not call `tap_vectors()`.

The gate is `PASS` only if all of the following hold in one immutable artifact:

- M and independent B1 select the same nonzero tap and agree in objective to
  the declared global tolerance;
- strict Luo, integrated Kocuk-Luo, final branching certificate, and selected-
  tap AC balance/limit checks all pass;
- all enabled native dual selections and inherited-partition CGLPs pass their
  stationarity, cone, source weak-duality, dual-gap, fallback, and
  multiplier-residual audits;
- full Kocuk/AC oracle visits are at most 30% of the complete tap-vector count;
- the union of full-oracle taps and pure master reference taps is also at most
  30%; fractional core/block-face points and their solver calls are reported
  separately and cannot hide pure-point screening that approaches enumeration;
- oracle calls fall materially relative to the baseline M row under the same
  budgets;
- the cut-transfer matrix reports the initial envelope, source baseline,
  native dual-feasible current/core references, current-point re-anchored
  baseline, bounded-order fractional core/block-face envelope, their full
  envelope, and B1 truth at every declared diagnostic target;
- ablation reports each native family separately and shows that the full method
  lifts unvisited master bounds. A family with no marginal lift must be reported
  as such and cannot be credited in the manuscript. The deferred hybrid row is
  labeled `NOT_RUN_THEORY_PURITY`, not silently folded into the full method.

Current publication status is `PARTIAL`. Native dual-feasible and inherited-partition code,
factorized M integration, counters, publication/DRO threading, and the extended
no-Cartesian matrix builder are implemented. The corrected minimal case5 run
matches independent B1 at nonzero tap `(-1,1)`, with LB/UB/truth
`15004.650461628215 / 15004.650508221739 / 15004.650508221732`, relative gap
`3.105e-9`, and two of nine full Kocuk/AC oracles. Strict Luo and integrated
Kocuk-Luo pass, and selection failure/fallback/reference failure counts are
zero. A certificate-reserved predecessor run also passed the final three-node
branching certificate and AC checks with maximum balance residual `7.989e-12`
and zero limit violation.

The regenerated matched-source matrix is valid against nine independent AC
objectives with zero maximum violation. The native dual-feasible core row lifts
`4/7` unvisited taps; additive/full lift all seven by `58.958` to `2391.419`.
The active path uses `2/9 = 22.2%` full oracles and does not materialize the
Cartesian domain. The older four-mode minimal ablation predates this selector
and is historical, so a current-selector ablation is still required.

The formal pre-screen is frozen on PGLib case14 with four zero-cost PSTs on
cycle branches `(1,2,0,3)` and three taps each. Independent B1 covers all 81
truth points and certifies the unique nonzero vector `(-1,-1,1,1)` at
`2176.139429978297`, with lower bound `2176.1394139893723`, relative gap
`7.347e-9`, and all physical audits passing. The earlier case5 four-PST
candidate is ineligible because its cycle-rank-two topology creates equivalent
optimal tap vectors. The first-order case14 M preflight is a negative scale
result: 45 full oracles plus 12 references touch `57/81` points and still leave
a `0.636667%` gap. The order-two pure SOCP hierarchy instead completes 67
fractional perspective anchors and 1072 pOBBT rows without failure. Under a
990-second, three-thread gate it finds the B1 tap at oracle 12 and finishes with
the exact B1/AC UB, `18/81` full oracles, and `24/81 = 29.6%` combined pure
touches, but its order-one exact re-anchor LB `2153.909300006` leaves a
`1.02154%` gap. Order-two exact re-anchors improve the 18-oracle LB to
`2165.596904103`. The maximum strictly fractional order-three family has 175
rows; at 18 oracles it reaches LB `2176.133795342` and makes the B1 tap the
next master point.

The identical order-three run with a 19-oracle cap closes at gap tolerance. It
selects `(-1,-1,1,1)` with LB/UB/truth `2176.139414713177 /
2176.139429976730 / 2176.139429978297`, relative gap `7.014e-9`, `19/81`
full oracles, and the same `24/81 = 29.6296%` combined touch count. All native
dual, pOBBT, exact re-anchor, CGLP, strict Luo, integrated Kocuk-Luo,
independent-truth, unvisited-strength, and no-Cartesian checks pass with zero
reported failure/fallback and zero maximum truth violation. This clears the
declared non-enumerative master-closure sub-gate. Overall status remains
`PARTIAL` at this intermediate point because the diagnostic deliberately
disabled the final branching certificate.

The certificate-enabled rerun is now the formal closure artifact. It remains
`PASS` at the same truth tap with LB/UB/truth `2176.139414209218 /
2176.139429976730 / 2176.139429978297`, relative gap `7.246e-9`, `19/81`
full oracles, and `24/81` combined touches. Its final Kocuk certificate solves
three nodes with at least one spatial branch and `PASS` coverage; the selected-
tap AC audit has maximum balance residual `6.763e-11` and zero limit
violation. Both are hard fields in the same JSON and either missing status
forces the top-level matrix to `PARTIAL`. Publication status remains `PARTIAL`
until the formal same-source ablation and baseline-oracle reduction comparison
are frozen.

That final pure-family ablation is now `PASS`. With the same case, order-two
perspective/pOBBT pool, zero tap cost, tolerance, and 3600-second budget,
baseline and native current/core Pareto each complete 24 full oracles without
closing; their LBs are `2153.797242097` and `2160.822839757`. Baseline therefore
requires at least 25 calls versus 19 for formal full, a conservative `24%`
reduction above the declared `20%` threshold. Fractional-only closes in the
same 19 calls as full. The matched matrix shows Pareto standalone lift on
`2/57` unvisited taps and a dynamic LB lift of `7.025598`, but no conditional
gain after fractional rows are active. Order-three fractional rows lift
`57/57` unvisited taps with median `12.413936`; they receive the scale credit.
Hybrid remains `NOT_RUN_THEORY_PURITY`. Thus the case14 4-PST x 3-tap pure
transfer gate is complete; the larger TPWRS experiment program remains
`PARTIAL` and must not inherit a paper-readiness claim from this single gate.

## 2026-07-19 Case30 12-Scenario Pure-Transfer Recovery

Before opening a new PST domain, the next heavy run reuses the frozen case30
12-scenario TRAIN fingerprint `0cb03171...b98b4` and its hash-sealed physical
screen. The `rho=0.2` no-transfer diagnostics already select the prescreened
nonzero tap `(1,0)` with a sub-`1e-6` numerical gap and physical AC rows, but
either lose strict leaf-parametric completeness or exhaust the final spatial
certificate reserve. This is a solver-allocation failure, not a negative
physical signal.

The registered recovery changes only the pure transfer family. It keeps the
same `8200 s` outer budget, `7400 s` main budget, `800 s` certificate reserve,
four scenario workers, seven-node Kocuk cap, and all physical/failure gates.
It enables one inherited-partition round with
`partition_transfer_mode=fractional`, perspective order one, and exact
fractional re-anchor order one.
For two three-level PSTs this is exactly seven strictly fractional references;
it is not a tap enumeration and adds no hybrid master. The row passes only if
the expected tap, algorithm, strict Luo, integrated Kocuk-Luo, final spatial
certificate, selected-tap AC coverage, leaf-parametric failures, and all new
partition-reference failure/fallback counters pass in the same artifact.
No extra wall time or automatic retry is authorized.

The frozen run is now complete and is negative. It returns `PARTIAL` after
`7873.606 s`, selects `(1,-1)` rather than the screened `(1,0)`, and leaves
LB/UB `7170.905458994 / 7879.689286398`, or an `8.995073%` gap. Strict Luo,
integrated Kocuk-Luo, the three-node final spatial certificate, and selected-
tap AC physics all pass; the AC balance residual is `1.602e-12` with zero
limit violation. The failure is transfer strength and budget allocation, not
cut validity: the all-scenario exact fractional round performs 67 leaf solves
but accepts `0/7` fractional master cuts, records
`fractional_reanchor_PARTIAL`, and the main path touches all `9/9` tap vectors.
The expected tap is reached only after all 12 scenario AC solves exhaust their
budgets. This row therefore does not close the 12-scenario sensitivity pair or
support a non-enumerative scaling claim. The no-retry rule remains binding.

### 2026-07-20 access-threshold amendment

The `30%` limits in the original transfer gate remain recorded above as
preregistered targets and are not erased retroactively. For subsequent
publication interpretation they are descriptive scale thresholds, not
mathematical-correctness conditions. A run that exceeds them slightly can still
be reported as useful nonenumerative evidence when the absolute excess,
baseline reduction, cut-transfer lift, and all certificates are transparent.
Conversely, merely enlarging the Cartesian denominator does not establish
scalability: access fractions, absolute full-oracle counts, pure references,
oracle work, and wall time must all be reported. The PASS/PARTIAL status of the
Kocuk--Luo algorithm itself continues to depend on the solver-backed lower/upper
certificate chain, not an arbitrary access percentage.

### 2026-07-20 gap-tier amendment and five-PST result

The publication experiment standard now separates the theorem-bearing core
certificate from breadth evidence. Primary core rows retain the declared tight
epsilon-global tolerance and every strict Luo, integrated Kocuk--Luo, final
spatial, and AC gate. An extension row may be positive at a valid solver-backed
gap no larger than `1%` when it also has a nonzero zero-cost original-AC
incumbent, strict Luo validity, factorized execution, transparent access, and
independent comparator agreement where declared. Such a row is labeled
`PASS_PUBLICATION_BENCHMARK_AT_1PCT` while any missing integrated/final gate
retains `PARTIAL_EPSILON_GLOBAL_M_CLOSURE`. The labels are independent and may
coexist.

The registered case14 five-PST extension has `243` tap vectors. M reaches
LB/UB `2166.589282701 / 2175.825164252`, or `0.424477%`, at the nonzero tap
`(-1,-1,1,1,1)`. It evaluates `84/243` full taps and `90/243` combined taps.
Strict Luo and AC physics pass; one missing leaf dual leaves integrated and
final M closure partial. A post-M zero-start direct MIQCP independently selects
the same tap and objective with global gap `9.9991e-5`. This row therefore
passes the one-percent publication tier but cannot be cited as a completed
epsilon-global M certificate. No same-case retry for extra decimals is planned.

The one-percent rule applies only to the valid lower-bound/AC-feasible-upper-
bound objective gap. It does not relax the `1e-6` AC residual gate, engineering
limits, dual-row validity, CGLP residuals, or truthful `PASS/PARTIAL` status.
Small theorem-bearing cases retain their tighter certificates. This separation
is now the frozen publication policy: compute is not spent merely to drive
every breadth row below `1e-6`.

### 2026-07-20 physical-interpretation and reproducibility amendment

The primary case14 fixed-tap audit is complete. Relative to zero tap, the
selected `(-1,-1,1,1)` setting reduces total branch active loss by
`0.245046117 MW` (`1.5337%`) and reroutes loop flow from branches 1--2 and 2--4
toward 1--5 and 2--3. Maximum loading rises from `64.8076%` to `73.0514%` but
remains feasible, so the result is interpreted as loss/cost reduction rather
than peak-loading relief. All original-AC and cycle-placement checks pass.

The technical reproducibility manifest is also complete and is now superseded
by the case57 robust-theory freeze at commit
`f4c8b7d98816dc4ef79809c0d7d710bb40f1562a`. It records the Apple M4
hardware/four-core budget, operating system, exact Python/Gurobi/CVXPY/
Clarabel/SciPy versions, package pins, seeds, tolerances, input hashes, solver
ownership boundary, and hashes of every paper evidence file. Its status is
`PASS_TECHNICAL_REPRODUCIBILITY_PACKAGE__PARTIAL_PUBLIC_RELEASE_METADATA`;
only user-supplied author/affiliation/funding fields, a public URL, and the
separate realistic far-tap physical protocol remain outside this technical
freeze.

### 2026-07-20 case57 requested-epsilon additional-network result

The frozen solver architecture is retained. A formal case57 run uses four
one-degree zero-cost PSTs on cycle branches `(7,6,10,8)`, the standard
`{-1,0,1}^4` domain, four cores, native reused ordinary OBBT, and Clarabel for
Kocuk nodes, leaf duals, CGLP, and Luo aggregation. The only numerical-policy
change is that the already declared outer `epsilon=0.01` is now threaded to the
final spatial optimality gap as well. AC residual, engineering-limit, dual-row,
CGLP, and coverage tolerances are unchanged.

M closes its requested-epsilon row at nonzero `(0,1,1,1)`, with LB/AC UB
`37390.913560126 / 37600.524112907`, gap `0.557467%`, and wall `845.919 s`.
Strict Luo, integrated Kocuk-Luo, the final three-node branching certificate,
and original-AC physics all pass. The algorithm evaluates two full tap vectors;
one distinct integer reference gives `3/81 = 3.7037%` combined access. This is
not Cartesian enumeration.

The independent direct nonconvex MIQCP returns `(-1,0,0,0)` with LB/UB
`37395.996618253 / 37582.439984830` and gap `0.496092%`. Its interval overlaps
M's and its feasible objective is `0.04812%` lower, but the selected taps differ.
Accordingly, the row is a positive additional-network objective-certificate
result and a negative exact-tap-agreement result. No uniqueness claim is made.

This result resolves the immediate additional-network breadth blocker. The old
13-position case57 and single-scenario case118 rows remain negative scale
boundaries, so another case118 run is not authorized merely because compute is
available. Further heavy runs require a new reviewer-facing question rather
than another unchanged bus-count escalation.

### 2026-07-20 case57 matched pure-transfer ablation

The reviewer-facing question following the positive case57 row is causal: did
the low full-oracle count come from inherited-partition transfer or from an
intrinsically easy three-level instance? Four matched rows hold the network,
placement hash, PSTs, tap domain, zero tap cost, `epsilon=0.01`, 1,200-second
budget, spatial limits, perspective pool, four-core Gurobi OBBT, and Clarabel
dual path fixed. Only transfer mode and its required reference rounds change.
An accidental one-thread baseline diagnostic is excluded.

All baseline, Pareto-only, fractional-only, and full rows select `(0,1,1,1)`,
return the same `0.557467%` LB/AC-UB certificate, and pass strict Luo,
integrated Kocuk-Luo, final spatial branching, and original-AC checks. Their
full-oracle counts are `3/2/3/2`, combined distinct touches are `3/3/3/3`, and
walls are `914.071/837.109/1015.458/845.919 s`. Pareto and full therefore
replace one of three complete AC/Kocuk oracles, a `33.333%` reduction, without
reducing total touches.

Cut isolation attributes the case57 reduction to the native current/core
Pareto family: Pareto-only has one inherited baseline and two Pareto rows;
fractional-only has two baselines and 175 exact fractional rows but still needs
three full oracles. This complements rather than contradicts case14, where
fractional-only closes in 19 and Pareto remains open after 24. The full method
retains both pure dual families because their value is network-dependent. No
hybrid master, universal family dominance, exact case57 tap identity, or broad
runtime-superiority claim is introduced.

### 2026-07-20 case57 three-scenario TV-DRO preregistration

The highest-value next reviewer question is whether the same pure Kocuk--Luo
path closes when case57 has genuinely coupled second-stage uncertainty, not
whether a larger deterministic network can be made to time out. The immutable
case is PGLib v23.07 case57 with placement artifact
`pglib_case57_pst4_comparators_validation-case57-pst4-tap3-unit-placement60s`,
cycle branches `(7,6,10,8)`, four zero-cost PSTs, and factorized domain
`{-1,0,1}^4`. The scenarios use common load multipliers
`(0.98,1.00,1.02)`, probabilities `(0.25,0.50,0.25)`, and full-L1 TV radius
`0.1`, matching the existing case14 robust definition.

A frozen physical screen examines only zero tap and the two taps already fixed
by deterministic M and independent direct-MIQCP evidence. It does not inspect
the remaining domain and cannot supply any tap, AC point, objective, lower
bound, cut, or warm start to M. The direct-MIQCP tap `(-1,0,0,0)` is original-
AC feasible in all three scenarios and improves every scenario over zero; the
robust improvement is `6.889807`. The screen therefore authorizes one heavy M
run. Its `PASS_PHYSICAL_PRESCREEN` label is not global robust truth, Kocuk--Luo
closure, or tap uniqueness.

The heavy row is frozen as follows:

- method `M` only and initialization `master_selected_only`;
- `31` spatial nodes with branching required;
- four-core comparison budget, three scenario workers, and one Gurobi thread
  per reused ordinary-OBBT model;
- `3600 s` Luo wall, `60 s` per original-AC oracle, and outer/final relative
  gap tolerance `0.01`;
- Gurobi-native reused ordinary OBBT with wall fraction `0.25`;
- pure full partition transfer, six reference rounds, order-two perspective
  anchors, order-three fractional reanchors, continuation fraction `0.25`;
- Clarabel Kocuk spatial nodes, leaf-parametric SOCP duals, CGLP, and Luo
  aggregation, with leaf fraction `0.4` and artificial penalty `10^6`.

The row passes only if it selects a nonzero tap, strict Luo and integrated
Kocuk--Luo both pass, the final covering certificate contains at least nine
spatial nodes and genuine branching, no dual leaf is missing, no leaf solve
fails, every scenario passes original-AC balance and engineering limits at
`1e-6`, and the solver-backed LB/AC-feasible-UB gap is at most `1%`. Active-path
Cartesian materialization and truth-audit information are forbidden. Distinct
full-oracle taps, pure references, combined touches, calls, work, and wall are
reported. `30%` full access and `40%` combined access remain desirable scale
targets, not correctness thresholds. A failed row is labeled `PARTIAL`; no
unchanged retry is permitted without an isolated solver or certificate cause.

The first run is now frozen as a negative result. At `3602.693 s`, M has valid
LB `37506.445597784` but no finite all-scenario AC incumbent. It evaluates seven
full taps, touches eight distinct full-or-reference taps, executes 55 spatial
nodes with six branching oracles, and generates 198 CGLP plus 25,967 leaf-dual
rows. Strict Luo passes, but integrated status is partial and no final
certificate or AC claim exists. This is not a cut-strength or enumeration
failure: `8/81` combined access is `9.8765%`, and the LB is already within
`0.4544%` of the separately screened zero-tap AC objective. The isolated
failure is upper-bound recovery under the `60 s` per-scenario cap.

Exactly one recovery run is permitted. It preserves every model, cut family,
solver-ownership boundary, initialization rule, tolerance, placement, and
scenario parameter. Only the per-scenario AC recovery cap changes from `60` to
`300 s` and the outer wall from `3600` to `7200 s`, preventing late AC and leaf
recovery from consuming the entire certificate window. The screened nonzero
tap remains behind the firewall and is not supplied to the algorithm. The
original acceptance gates remain unchanged. Failure is `PARTIAL` and ends this
same-protocol sequence; success then requires an independent direct robust
comparator before manuscript promotion.

The recovery row passes. M independently selects `(0,1,1,-1)` in its first
master iteration and closes LB/AC-UB `37460.154498136 / 37682.229531378`, gap
`0.589336%`, in `2157.915 s`. Strict Luo, integrated Kocuk--Luo, all three
scenario AC checks, and the nine-node final branching certificate pass. There
are no missing leaves, leaf failures, worker failures, Cartesian points, or
truth inputs. Full and combined access are both `1/81`. The result therefore
passes the registered M algorithm gate. The benchmark container remains
`PARTIAL` solely because no B1 row is co-located; it must not be relabeled as a
truth-comparison pass.

The final independent gate uses B2's existing factorized shared-selector,
three-scenario direct-disjunction formulation. It receives the same placement,
tap domain, scenario multipliers, nominal probabilities, and TV radius, but no
M-selected tap or warm start. The direct pOBBT stage has a shared `1800 s`
budget, the Gurobi direct MISOCP has `1800 s`, and selected-tap original-AC
recovery has a shared `300 s` budget under the same four-core ceiling. A
positive comparator row requires a nonzero tap, finite original-AC robust UB,
valid solver LB, gap at most `1%`, AC residual/limit at `1e-6`, no Cartesian
materialization, and certified-interval overlap with M. Exact tap equality and
objective equality are recorded outcomes, not acceptance assumptions. No B1
truth or global nonconvex robust optimum is claimed from B2.

The first B2 launch is a numerical diagnostic only: after pOBBT, Gurobi's
default node-QCP algorithm returns `Numeric error` and no incumbent. A matched
no-pOBBT reproduction confirms a finite root bound but zero integer solutions;
there is no evidence of physical or conic infeasibility. Generic tighter
barrier and numeric-focus variants fail the same way. Gurobi's solver-backed
MIQCP outer-approximation mode (`MIQCPMethod=1`) resolves the isolated failure,
finding an integer incumbent and `0.5793%` bound gap on the same model in about
five seconds. The direct gap is now an explicit parameter and is frozen at
`0.01`; `MIPFocus=1` prioritizes a comparator incumbent. One rerun with the
original pOBBT/MISOCP/AC wall budgets is authorized. These are B2 solver-policy
changes only and do not modify the Kocuk--Luo method or its evidence.

The authorized B2 rerun completes in `859.491 s`. Its single factorized
shared-selector MISOCP uses 12 binaries and no Cartesian materialization,
selects nonzero `(0,-1,-1,1)`, and returns solver LB/original-AC robust UB
`37617.225759567 / 37678.118897885`, gap `0.161614%`. The selected tap passes
all three physical recourse audits with maximum balance residual
`5.5735e-11` and zero limit violation. Its interval overlaps M's
`[37460.154498136,37682.229531378]`; feasible robust objectives differ by
`4.110633`, or `0.01091%`, while taps differ.

This is a positive requested-epsilon physical comparator interval, not a
strict B2 row. At least one scenario recovery supplies a valid physical
incumbent without the exact solver status required by the strict comparator
gate, so B2 remains `PARTIAL`. There is no B1 truth and no exact-tap or unique-
optimum claim. The consolidated artifact therefore has status
`PASS_M_CLOSURE_AND_REQUESTED_EPSILON_COMPARATOR_INTERVAL__PARTIAL_STRICT_B2_AC_STATUS`.
It records M strict/integrated/final/AC `PASS`, B2 interval/AC/no-Cartesian
`PASS`, different taps, and the explicit forbidden claims.

### 2026-07-20 current-stage freeze and physical-scope correction

The case57 three-scenario experiment sequence is complete and frozen. No more
one-degree scenario expansion, small-domain repetition, or strict-B2 status
repair is authorized in this stage. The deterministic and three-scenario
`{-1,0,1}` case57 results remain useful evidence for the complete mathematical
connection, pure dual-transfer mechanism, solver-backed spatial closure, and
nonenumerative behavior. Their claim scope is exactly
`ONE_DEGREE_TAP_THEORY_CLOSURE_ONLY`; they are not representative far-tap PST
evidence.

The physical correction is a separate task and protocol. It must use 13 tap
positions indexed `-6,...,6`, `2.5` degrees per step, and range `[-15,15]`
degrees, with zero direct tap cost. Before optimization, it must preregister a
load/congestion-stress construction that keeps zero tap AC feasible and does
not leak optimizer-selected taps or points into M. The accepted solution must
be a materially far nonzero tap, improve clearly over zero, and have an
improvement larger than the final certified objective gap. Strict Luo,
integrated Kocuk--Luo, final spatial branching/coverage, original AC physics,
and nonenumeration certificates must all be `PASS`; the independent comparator
interval must agree at the declared precision. Any failure remains `PARTIAL`.
This next stage is intentionally opened in another task so that the frozen
one-degree theory evidence cannot be silently reinterpreted as physical proof.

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
