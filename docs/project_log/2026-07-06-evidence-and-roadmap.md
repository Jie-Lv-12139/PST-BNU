# 2026-07-06 Evidence And Roadmap

## Objective Snapshot

The active project goal is to test the proposed decomposition theory from both
theoretical and numerical angles, with numerical evidence taking precedence.
After that, the implementation should move toward PST tap optimization where
PST tap positions live in the master problem and AC-like power-flow recourse is
solved in subproblems. If the approach is effective, it should be exercised on a
larger case such as the 54-node data from the `10` project, and then extended
toward PST siting and sizing.

## Current Evidence

- Local repository initialized on branch `main`.
- Python virtual environment exists at `.venv/`.
- Baseline commit: `57de014 chore: initialize research workspace`.
- Source documents in `literature/`:
  - `codex_implementation_plan_parametric_obbt_acopf.md`
  - Kocuk et al. 2018, matrix-minor SOCP spatial branch-and-cut for AC OPF
  - Luo and Mehrotra 2021/2022, DR two-stage stochastic MICP decomposition
- Reference code found in `../17 分支定界+移相变压器`.
- 54-node data found in `../10_reabiliy_副本/data/54_nodes`.

## 2026-07-11 Publication Experiment Phase

- Created branch `codex/trans-experiments` and a predeclared TPWRS experiment
  design. The design separates correctness, bound strength, decomposition
  value, DRO value, and scalability instead of treating larger bus count as
  sufficient evidence.
- Generalized the fixed-tap AC and lifted SOCP objectives to every non-slack
  bus and every branch. The exported recourse vector now carries the complete
  `abs_theta` block rather than two hard-coded angle-deviation variables.
- Added a deterministic fundamental cycle basis for meshed runs while retaining
  all-simple-cycle discovery only as a small-case regression mode. The 4-bus
  chorded mesh has two basis cycles versus three simple cycles.
- Found and fixed a correctness defect in the previous SEP(M) prototype. Its
  chain-product lift omitted the Kocuk Type-2 diagonal voltage-square terms;
  after OBBT it could declare a feasible nonzero-tap branch infeasible. SEP(M)
  now triangulates selected cycles into voltage-aware Kocuk Type-2/Type-3
  minors, and a rank-one non-unit-voltage validity regression protects the fix.
- Hardened spatial gap closure: non-finite or reversed bounds can no longer
  pass the BNB termination gate.
- Ran the first active chorded-mesh Kocuk-Luo checkpoint with zero direct tap
  cost. AC exhaustive truth and the active decomposition both selected
  `tap=-1`; AC residual was about `5.35e-14`; the master visited taps `(0,-1)`.
  The active execution path is `PASS`, but the combined topology/exactness gate
  and publication readiness remain `PARTIAL`.
- The checkpoint exposed the next main blocker. Its accepted absolute gap is
  `1.668e-4`, equal to a `100%` relative gap because the lower bound is zero.
  Under a tighter tolerance, the current selected-tap/complement-floor master
  rows visit the entire three-tap domain. Therefore non-enumerative progress at
  a loose absolute tolerance is not yet publishable decomposition evidence.
- Immediate next work is globally effective parameterized OBBT/BNU/CGLP rows
  across unvisited tap regions, followed by a versioned MATPOWER/PGLib parser
  and standard small-case B0/B1/B3/B4/full-method comparisons. Larger cases
  should not consume substantial compute before these gates pass.
- Tightened the checkpoint semantics after independent review: cycle-basis
  statuses now mean every configured basis cycle is supported, not that every
  simple cycle is scheduled; legacy three-cycle and SDP scheduler labels also
  identify the configured basis subfamilies. The experiment artifact labels
  its absolute-tolerance chain separately from publication exactness.
- Final core regression for this milestone: `90 passed` in `488.75 s`, covering
  AC truth, cycle topology, solver-backed Kocuk spatial BNB, Luo Benders/CGLP,
  the full meshed checkpoint, theory-mainline documentation, and readiness.
- Began the main cross-tap-bound fix with a perspective-safe parametric SOCP.
  It disaggregates the PST-dependent lifted state as `z_t = y_t x`, keeps the
  recourse matrix fixed, and exports affine dual cuts from fractional simplex
  anchors without solving any unvisited AC/Kocuk oracle.
- Added solver-backed perspective pOBBT lower/upper cuts for selected lifted
  variables and verified them against every one-hot tap on the chorded mesh.
  The four-core recourse cut pool gives a positive all-tap master floor near
  `7.89e-5`, replacing the previous zero complement floor. One CLARABEL core
  solve is currently `optimal_inaccurate`; its dual reconstruction gap is below
  `1e-8`, a conservative gap margin is subtracted from the cut, and the status
  remains explicitly `PASS_WITH_SOLVER_WARNING` rather than plain `PASS`.
- The perspective floor is now active in both the ring demo and chorded-mesh
  Benders master. Sixteen selective pOBBT rows per scenario (four core anchors,
  lower/upper, PST-branch `c/s`), `32` in the two-scenario run, now pass through
  fixed-tap OBBT and every Kocuk spatial node, enter the raw PST parametric row
  inventory, and reconstruct inside the Luo symbolic multiplier node cut with
  nonzero cross-tap coefficients. Distinct load scenarios build distinct pools;
  no scenario reuses another scenario's pOBBT rows. The full parameterized
  publication gate remains open because the master bound is still too weak, not
  because the pOBBT rows are detached.
- Re-ran the chorded-mesh experiment with a tighter `1.5e-4` absolute stopping
  tolerance. The lower bound increased from `0` to `7.893540e-5`, the relative
  gap fell from `100%` to `52.686%`, taps remained `(0,-1)`, and AC truth and
  Benders still selected the zero-cost nonzero tap `-1`. This is material
  progress on the main blocker, but the publication exactness gate remains
  `FAIL`.
- Corrected the Kocuk spatial split rule from incumbent-value splitting to the
  interval midpoint required by the paper and the theory mainline. The child
  boxes now implement a literal bisection and retain exact parent-box coverage.
- Replaced the earlier angle-penalty-driven synthetic mesh with an asymmetric
  four-bus loss/voltage case. The PST is the sole device on cycle edge `1-2`,
  tap cost and angle penalty are both zero, and the physical AC objective selects
  tap `-1` because it improves network loss/voltage performance.
- Closed the strict two-scenario topology gate with perspective core weight
  `0.99`, absolute tolerance `5e-7`, and angle tolerance `1e-8`. The master
  evaluated taps `(0,-1)` rather than all three taps; AC truth and Benders select
  `-1`, `LB=5.685686e-4`, `UB=5.685943e-4`, and the relative gap is `0.00453%`.
  A separate solver-backed certificate processes at least three spatial nodes.
  The topology/exactness gate is now `PASS`, while Transactions readiness remains
  `PARTIAL` until standard cases, comparators, and scaling evidence are complete.
- Added a structured, non-evaluating MATPOWER parser and immutable PGLib-OPF
  v23.07 manifest for `pglib_opf_case5_pjm` (SHA-256
  `cadf7501a15c2d508820493cef6acc85757274197e74c40bcec4fc4ecf619e6f`).
  The standard physical kernel includes generator P/Q costs and limits, PQ
  capability curves, dispatchable-load power factor, bus shunts, branch
  charging, transformer ratio/shift, thermal limits, and MATPOWER angle/rating
  sentinel semantics.
- Ported the Kocuk node, EC/AT rows, cycle-basis SEP(M), discretized SEP(M),
  SEP(S), optimization/dual OBBT, midpoint spatial BNB, perspective floor, and
  pOBBT pool onto that standard physical model. A constant-head SOC dual-sign
  defect exposed by thermal limits was corrected in the shared dual objective
  reconstruction.
- Added the standard Luo master/BNU/CGLP loop. Its active B3/B4/M path solves
  only the master-selected tap, exports every fixed-leaf solver dual row, uses
  the certified spatial leaf cover, and aggregates scenario rows with the TV
  support LP. External exhaustive AC values remain isolated in B1.
- Ran the seven-position zero-cost comparator gate. B1, B3, B4, and M all
  select nonzero tap `-2`; B1 objective is `15004.650508222`. B3 closes at
  `0.032886%`, B4 at `9.29e-8%`, and M at `6.06e-8%`. B4 uses `128` cycle
  cuts and `240` OBBT subproblems; M additionally uses eight perspective master
  cuts and `192` pOBBT rows. After root bounds close the global master, both B4
  and M process a three-node incumbent spatial tree and return its leaf CGLP
  cut to the same master. Raw and rendered results are
  `results/experiments/pglib_case5_comparators.json/.md`.
- Interpretation remains deliberately narrow: M visited all seven taps and
  took about `74.3 s` versus B4's `37.1 s` in the current raw run; the spatial refinement certifies
  the branch path but does not improve this small-case performance. The result
  closes the first standard
  correctness/transfer milestone, not the pruning, branching-benefit,
  scalability, or Transactions-readiness gates.
- Added immutable PGLib-OPF v23.07 `case14_ieee` and `case30_ieee` inputs with
  verified SHA-256 and Git blob identifiers. The strict progression is now
  `case5_pjm -> case14_ieee -> case30_ieee`; `case9` is not present in PGLib
  v23.07 and cannot be counted as a PGLib gate.
- Added the predeclared standard-case placement rule. It uses only one zero-tap
  ACOPF, excludes existing ratio/phase transformers and bridges, ranks rated
  cycle edges by maximum end loading divided by `RATE_A`, and never reads a
  solved discrete PST objective. On case14 it selects branch index `1` (`1-5`).
- Implemented B2 as one direct binary-selector perspective MISOCP. Its
  disaggregated `z_t`, one-hot `y_t`, edge-SOC/EC/AT/thermal rows, generator
  model, and coupled pOBBT rows are solved together; only the selected tap is
  sent to AC recovery. B2 therefore has `model_solve_count=1` and is not an
  enumeration oracle.
- Implemented B5 as the exact root-only ablation of M: it retains perspective
  master rows, pOBBT, Kocuk OBBT/EC/AT/cycle separation, dual reconstruction,
  BNU/CGLP, and Luo master feedback, while forbidding child spatial nodes. The
  old first-visit root-only override was removed from B4/M. Main-loop and
  optional certificate work are now separate metrics.
- Regenerated the seven-position case5 matrix with certificate work disabled.
  M now naturally branches in five of seven oracles (`17` main-loop nodes),
  while B5 solves seven roots. Both close near `1.70e-7%` and select `-2`, but
  M takes `68.47 s` versus B5's `31.98 s`; branching supplies no bound or time
  benefit on this instance. Direct B2 is one MISOCP, selects `-3`, and retains
  a `0.097524%` LB/AC-UB gap.
- The first case14 run exposed a legitimate OBBT boundary case: branch `7-8`
  has `s_ij` fixed to zero. The old two-dimensional AT/EC constructors assumed
  nonzero box area. They now use certified constant AT extrema and a valid
  one-dimensional norm secant for OBBT-degenerate boxes instead of disabling
  the cuts. The focused regression is `14 passed`.
- Completed the seven-position, zero-cost case14 matrix. B1 selects nonzero
  tap `-2` with objective `2177.013687795`. B2 selects `-3` with
  `LB=2175.704406020`, `UB=2177.069859180`, gap `0.062720%`; B3 selects `-2`
  at `0.060134%`; B4/B5/M select `-2` near `5e-7%`. All rows pass their solver
  and AC audits. Every Luo method still visits all seven taps, and M has zero
  branching oracles on this case, so the result closes transfer/exactness only.
  Raw and rendered evidence is in
  `results/experiments/pglib_case14_comparators.json/.md`.
- Completed the first multi-PST standard matrix on case5. The zero-tap loading
  rule selects cycle branches `(5,2)`; two three-position PSTs create nine
  vectors. B1 and B3/B4/B5/M select `(-1,1)` and close physically, but every
  Luo method visits all nine vectors. M branches in eight oracles and takes
  `114.88 s` versus B5's `50.96 s`; B2 retains a `14.540740%` gap. This is a
  historical pre-factorization correctness result and negative performance
  result. Its Cartesian master exposed the architectural blocker that the
  2026-07-12 milestone below replaces.

## 2026-07-13 Case30 Comparator Reuse

- Added an immutable strict-B1 reference path for the case30 comparator matrix.
  `--truth-reference-artifact` loads the committed Scheme-A closure, rebuilds
  the full-domain truth audit, validates exact case/PST/tap-domain/tap-step and
  zero-cost identity, checks the strict Kocuk certificate declarations, and
  records the reference path and SHA-256. A real case30 B1 warm-up completes
  without launching a new nine-tap AC sweep. The B1 row retains the historical
  certification cost; B3/B4/B5/M remain active solver-backed runs and receive
  no truth values in their master or recourse models. This removes redundant
  truth enumeration before the method/ablation runs; overall readiness remains
  `PARTIAL / NOT READY`.
- Ran the equal-requested-budget case30 B3/B4/B5/M ablation at
  `results/experiments/pglib_case30_pst2_comparators_referenced-b345m-300s.json/.md`
  from commit `097a6f1`. With `300 s` outer, `60 s` AC, and seven-node spatial
  limits, B5 and M both find certified truth `(1,-1)` after `2/9` master tap
  vectors; B3 visits five and returns `(1,0)`, and B4 visits only `(0,0)`.
  B5 and M share LB `6345.415166779451` and gap `20.817976%`, so M's six child
  nodes add no bound benefit at this horizon. The decisive failure is budget
  control: B4 takes `1032.434 s` and M `1324.216 s` because the outer wall gate
  cannot interrupt an active OBBT/spatial oracle. The next implementation task
  is residual wall-budget propagation, before repeated timing or larger cases.
- Implemented residual wall-budget propagation through AC recovery, Kocuk
  node/cut-loop solves, OBBT targets, and spatial child solves. Expired calls
  now return explicit unsolved records without usable bounds or dual rows;
  cut insertion and child splitting are transactional, so a limited solve
  retains the last certified node/parent box and cannot create false coverage.
  Luo installs a CGLP cut only from complete box coverage with finite audited
  raw-dual rows; otherwise it exits as `oracle_incomplete` or
  `wall_time_limit`. A targeted regression also exercises the legitimate case
  where a timed child split retains a dual-backed parent leaf and may still
  support a valid CGLP cut.
- Regenerated focused case30 budget evidence at
  `results/experiments/pglib_case30_pst2_comparators_budgeted-b4-60s.json/.md`
  and
  `results/experiments/pglib_case30_pst2_comparators_budgeted-m-60s.json/.md`.
  Against a `60 s` outer request, B4 stops at `60.820 s` after `63` OBBT
  targets and M at `60.077 s` after `21` OBBT targets plus `56` pOBBT rows.
  Both retain one certified root leaf, contribute one valid main-loop CGLP
  cut, and report `PARTIAL / wall_time_limit`; the former fourfold budget
  overrun is removed. This closes the budget-control implementation milestone,
  not the publication experiment program. The next critical run is the
  corrected equal-budget `300 s` B3/B4/B5/M matrix.
- Completed that corrected case30 `300 s` ablation as four independently
  flushed artifacts (`corrected-b3-300s`, `corrected-b4-300s`,
  `corrected-b5-300s`, and `corrected-m-300s`). B3 stops at `300.049 s`, visits
  five taps, and returns `(1,0)` with LB zero. B4 stops at `300.469 s`, returns
  `(0,0)` with LB zero, and records two oracle calls, one branching oracle, and
  one accepted main-loop CGLP cut; its strict and integrated statuses are
  `PARTIAL`. B5 and M stop at `300.156 s` and `300.992 s`; both find strict B1
  truth `(1,-1)` after two master iterations and share LB
  `6345.415166779451`, UB `8013.706667091434`, and gap
  `20.817975621230055%`. M creates no spatial child within the budget, so its
  result is numerically identical to root-only B5. Every row remains honest
  `PARTIAL / wall_time_limit`; case30 therefore supports nonzero tap selection
  by the strengthened Luo path but supplies negative spatial-benefit evidence.
- Added the first four-PST scale layer on case30. The immutable pilot selects
  cycle branches `(0,17,26,4)` and defines `81` joint three-tap designs. B2
  represents them with `12` binaries, `48` local copies, `13` anchors, and
  `208` pOBBT rows; it finds feasible nonzero `(0,0,1,1)` with AC UB
  `8185.821276104507`, improving zero-tap `8208.515471225433`, but retains an
  `18.613446%` gap. Under separate `300 s` runs, B5 completes two root oracles
  and reports LB `5644.676129719071`, while M activates one three-node spatial
  oracle but completes only one master iteration and reports the weaker LB
  `5625.416540377076`. Both choose `(-1,-1,-1,-1)` with AC UB
  `8433.759602875281`. This is honest `PARTIAL` scale evidence: factorization
  works and M really branches, but branching loses to another root iteration
  at the current horizon; no four-PST truth claim is made.
- Corrected B2 timing to include pOBBT preprocessing. Reusing the fixed
  four-PST placement, the fully accounted B2 wall is `406.389 s`, not the
  pilot row's `301.440 s`; about `105 s` belongs to the `208` pOBBT auxiliary
  solves. This timing correction changes no tap, bound, gap, or physical audit.
- Added the six-PST case30 scale layer on cycle branches `(0,17,26,4,3,1)`.
  The factorized selector uses `18` binaries for `729` joint designs, `72`
  local copies, and `19` anchors. One of `456` pOBBT auxiliary solves raises a
  CLARABEL solver failure; the implementation now omits only that row, retains
  `455` certified cuts, records `perspective_obbt_solver_failure=1`, and lets
  model/input errors propagate. The accounted B2 wall is `539.840 s`, including
  about `237.6 s` of preprocessing; its nonzero tap
  `(-1,-1,-1,1,1,0)` has LB `6662.139846331974`, AC UB
  `8579.329185464228`, and gap `22.346611%`.
- Under the actual `300 s` Luo outer budget, six-PST B5 and M each complete one
  root oracle and one CGLP/master iteration after preprocessing. Both select
  `(-1,-1,-1,-1,-1,1)`, return LB `5139.527254955661`, AC UB
  `8433.759602875298`, and gap `39.060069%`; M creates no child. Strict Luo is
  `PASS`, but the integrated/overall status remains `PARTIAL`, and there is no
  six-PST truth claim. The main scale bottleneck is now measured as repeated
  pOBBT preprocessing, not hidden inside solver time.
- Implemented Scheme A for that bottleneck before attempting the 13-position
  scale layer. B2 now accepts an independent direct-pOBBT wall limit. B5/M use
  one validated `0 < rho < 1` share (default `rho=0.5`) of the post-perspective-
  floor residual Luo wall across all scenario pOBBT pools, leaving the
  complement for the active master/AC/Kocuk oracle. Remaining scenarios share
  the unused preprocessing time, so scenario count cannot compound the
  fraction. Each auxiliary receives the current residual solver
  limit; expiry stops the batch, retains completed dual-audited rows, and is
  exposed as `perspective_obbt_time_limit`. The corresponding comparator row
  is forced to `PARTIAL`; skipped strengthening cannot create an invalid bound.
  Because CVXPY conflates Clarabel time and iteration limits as `user_limit`,
  only a simultaneously elapsed measured deadline is labeled as wall expiry;
  an earlier user limit remains a solver failure.
  CLI and run-configuration records now expose both controls. A real case5
  `0.05 s` probe stopped after one certified row with `TIME_LIMIT`, confirming
  solver-backed interruption rather than a mocked ledger-only path. A real
  `2 s` B5 integration probe then retained `11` pOBBT cuts, completed one
  selected-tap Kocuk oracle and one master iteration, and stopped at `2.019 s`
  with `perspective_obbt_time_limit=1` and zero pOBBT solver failures. This is a
  budget-control milestone, not 13-position or publication closure.
- Completed the four-PST, 13-position case30 pilot on fixed cycle branches
  `(0,17,26,4)`. The factorized model uses `52` binaries, `208` local copies,
  and `53` anchors for an analytical Cartesian domain of `28,561`. Under the
  direct `150 s` pOBBT limit, `247` rows are retained, one CLARABEL solve fails,
  and the pool stops on time. B2 returns LB `6662.08816625038` at
  `(-2,-6,-4,2)`, but independent AC recovery has no feasible solution, so UB,
  gap, and physical residuals are explicitly `null`/`NA`, not IEEE-754
  `Infinity`/`NaN`. The serializer now emits strict JSON and the dynamic
  Markdown pOBBT column has matching header/separator/data widths.
- That pilot exposed a missing relatively-incomplete-recourse branch in the
  Luo loop. A globally proven fixed-tap AC `INFEASIBLE` status now adds the
  exact product-one-hot no-good row
  `sum_p y[p,k_p*] <= |P|-1`; time limits cannot generate it. The row excludes
  only that complete design, is counted as `feasibility_no_good`, and leaves
  the AC/SOCP model unchanged. Focused tests prove that the master advances to
  a different design and subsequently installs a normal CGLP row.
- Closed the ambiguity-support edge case found in independent review. The
  no-good is now driven only by scenarios that can receive positive mass in the
  declared TV ambiguity set. With radius zero, nominal vector `(1,0)` instantiates
  only the first scenario; with positive radius, the nominal-zero scenario is
  retained and its proven AC infeasibility can exclude the tap. End-to-end tests
  cover both directions, while original scenario indices remain in oracle names.
- SHA256 pins now cover the pilot, pre-feasibility-cut diagnostic, and every B3,
  B5, and M 13-position follow-up JSON, not only the initial placement artifact.
- Milestone verification passed `72` tests plus `61` subtests on the modified
  Luo/budget/publication/artifact surface, `25` theory/readiness tests plus `25`
  subtests, and `15` factorized selector/CGLP tests plus `68` subtests.
  `compileall`, `git diff --check`, and an external `pip-audit` also pass; the
  dependency audit reports no known vulnerabilities. Independent review reports
  zero critical or high findings after the ambiguity-support correction.
- The real 13-position follow-up remains negative but now terminates honestly.
  Plain B3 completes five master-selected oracles and five CGLP rows in
  `300.034 s`, selects feasible nonzero `(0,-1,0,0)` with AC UB
  `8207.185354092158`, residual `6.827e-13`, and zero violation, but retains
  LB zero. Adaptive `rho=0.25` B5 and M each exclude two globally infeasible
  designs with valid no-good rows; B5 uses two root oracles, M makes three
  oracle calls, neither reaches a spatial child or a feasible incumbent, and
  both retain LB `4173.9636545056765` at about `300.8 s`. Thus factorization
  reaches `28,561` analytical designs without product materialization, but the
  current 300-second 13-position evidence does not support algorithmic benefit
  or publication closure. Status remains `PARTIAL / NOT READY`.
- Added the official PGLib v23.07 case57 input with source SHA-256
  `aa3b48f7cbaade2afd69cb3790ef72be981db8494dcef9277bee460f754bdb22`.
  It has 57 buses, 80 branches, and cycle rank 24. The immutable 60-second
  placement pilot fixes four zero-cost PSTs on cycle branches `(7,6,10,8)`;
  13 taps per PST give 52 one-hot binaries for 28,561 analytical joint designs.
  B3 returns feasible `(-1,0,0,0)` with UB `37582.43998483023` and zero LB.
  Initial B5/M runs share LB `36394.42865112216`, UB `37809.84772860147`, and
  gap `3.743520%`, but remain root-only.
- Traced the root-only case57 behavior to four mainline issues rather than
  adding sidecar evidence. SEP(S) formerly built a mostly-zero 114-by-114 PSD
  matrix for every cycle; it now solves the exactly equivalent active
  `2|C|` principal block and reuses DPP-parameterized solver models. The spatial
  tree no longer treats small angle residual as an optimality stop, because
  Kocuk Algorithm 2 uses that residual only to select the branch line. Children
  now inherit all parent SEP(M), SEP(M_D), and SEP(S) rows, perform OBBT on the
  parent line's one-hop electrical neighborhood, and separate only cycles
  containing that line. Node budgets reserve 25% for optional OBBT and 75% for
  solve/separate/branch work.
- The formal post-correction artifact is
  `results/experiments/pglib_case57_pst4_comparators_scale-pst4-tap13-m-strict-inherit-local-budget25-rho25-300s.json/.md`.
  It records one genuine branching oracle, six main-loop spatial nodes, two
  retained leaves, and one solver-backed Luo CGLP at cost-free nonzero tap
  `(6,6,-6,6)`. The AC balance residual is `5.566e-11` with zero limit
  violation. A second root-only oracle is incomplete at the wall limit, so the
  strict/integrated and overall statuses remain `PARTIAL`. The unchanged
  `3.743520%` gap and B3's better feasible UB make this positive strict-tree
  execution evidence but negative G3 algorithmic-benefit evidence.
- Completed the fair latest-code case57 B4/B5 comparison at the same immutable
  placement and 300-second outer budget. B4 builds a seven-node spatial tree
  but evaluates only zero tap and leaves LB zero. B5 completes two root-only
  iterations, selects cost-free nonzero `(5,6,-6,6)`, and returns UB
  `37784.65314549362`, LB `36394.61658012074`, and gap `3.678839%`; it is
  strictly better than formal M in UB, LB, and gap. Lowering the B5 pOBBT share
  from `0.25` to `0.15` reduces retained pOBBT rows from 56 to 32 but changes
  none of the tap, iteration, UB, LB, or gap values. Further case57 budget-share
  tuning is stopped; root-oracle/master throughput is the active bottleneck.
- Split B2's direct MISOCP and AC-recovery limits after an ostensibly 300-second
  diagnostic exposed `422.434 s` of accounted wall time: the old
  `direct_time_limit_seconds=225` was independently reused by both phases. That
  diagnostic is retained under an explicit `accounted422s` name and is not a
  fair comparator; its raw configuration is marked
  `INELIGIBLE_OVERSHOOT_DIAGNOSTIC`. The low-level direct solver now requires
  an explicit AC budget, and the CLI default is `60 s`. The corrected case57
  B2 row declares `75 s` pOBBT, `165 s`
  MISOCP, and `60 s` AC budgets. It finishes in `222.974 s`, selects nonzero
  `(6,6,-3,-6)`, and returns AC UB `37722.37543428651`, solver LB
  `37529.66195088319`, gap `0.510873%`, AC residual `5.543e-11`, and zero
  violation. pOBBT expiry keeps the artifact `PARTIAL`, but B2 dominates B5/M
  in UB, LB, gap, and wall. This makes the case118 scale crossover, rather than
  more case57 tree tuning, the next main contradiction.
- A full-suite rerun exposed a reproducible numerical certificate failure in
  the existing meshed-ring gate: default CLARABEL accuracy produced one raw
  dual-objective gap `1.364e-7`, above the unchanged strict certificate cap
  `1e-7`. The implementation does not enable post-hoc fallback and does not
  relax that cap. Ring SOCP node solves now request CLARABEL absolute gap,
  relative gap, and feasibility tolerances of `1e-10` with at most 500
  iterations. A non-solved status now advances to the next installed conic
  solver instead of suppressing fallback. The previously failing strict meshed
  gate then passes with its solver-backed symbolic certificate intact.
- The corrected Kocuk surfaces pass `66` tests plus `5` subtests, including
  active-principal-block equality, DPP reuse, gap-controlled branching, local
  OBBT targets, local cycle scheduling, parent-cut inheritance, transactional
  child coverage, and the existing ring/Matpower regressions. Case57 artifact
  checks pin placement, B3, root-only B5/M, and the formal strict M JSON.
- Final verification after the controlled B2 budget split and strict ring
  solver correction passes the complete suite: `526` tests plus `425`
  subtests in `1514.40 s`. A repository-wide `compileall` pass over `src`,
  `experiments`, and `tests` also succeeds.

## 2026-07-13 Case118 Crossover Gate

- Added the official PGLib-OPF v23.07 `case118` input with source SHA-256
  `b1af0833849040c04babc3700631cff0d9afa66b79c5d3e13ae79bdf516cec78`
  and upstream Git blob `59f5b27205f8aff56339d9aa666460ce056e6482`. The
  parsed network has 118 buses, 54 generators, 186 branches, and cycle rank 69.
  CLI, manifest, parser identity, and result-path tests now treat it as a
  first-class publication case.
- The immutable zero-tap 60-second pilot passes its physical audit and fixes
  four zero-cost PSTs on cycle branches `(105,162,104,154)`, with endpoints
  `(49,69)`, `(100,103)`, `(47,69)`, and `(94,100)`. Thirteen positions per PST
  preserve 52 factorized selector binaries for 28,561 analytical designs.
- The controlled B2 row spends at most `75 s` on pOBBT, `165 s` on the direct
  MISOCP, and `60 s` on AC recovery. It finishes in `230.859 s`, selects
  nonzero `(-6,4,-6,-3)`, and returns UB `96744.3174271635`, LB
  `96346.42854298954`, gap `0.411279%`, AC residual `1.335e-11`, and zero limit
  violation. Its machine-readable budget status is
  `ELIGIBLE_CONTROLLED_BUDGET`.
- Same-placement 300-second B5 and M runs produce the same incumbent, bounds,
  and gap despite different tree allowances: B5 is intentionally root-only,
  while M permits 31 main-loop and certificate nodes. Both stop in their first
  root oracle at nonzero `(-6,6,6,-6)`, UB `98376.81093785404`, LB
  `94596.97276545968`, and gap `3.842204%`; even the wider M allowance produces
  no CGLP row or spatial child. Strict and integrated statuses are `PARTIAL`.
  B4 disables pOBBT and reaches one five-node branching oracle, but evaluates
  only zero tap and leaves LB zero. This isolates the bottleneck: pOBBT supplies
  the useful first-stage floor but consumes root throughput; removing it
  restores branching without a competitive bound.
- The predeclared single-scenario case118 scale crossover is therefore
  rejected. B2 dominates B5/M in UB, LB, gap, and wall on both case57 and
  case118. Further bus-only budget-share tuning is stopped. The next main
  contradiction is genuine two-stage scale: multi-scenario recourse and TV-DRO
  with a fair shared-selector direct comparator, followed by repetitions only
  after that configuration is frozen. Overall status remains
  `PARTIAL / NOT READY`.
- Byte-exact provenance and artifact checks pass `27` tests plus `41` subtests;
  theory/readiness checks pass `25` tests plus `25` subtests. `compileall` and
  `git diff --check` pass, and independent re-review reports no remaining
  critical, high, or medium finding. The user-owned untracked certificate file
  remains outside this checkpoint.

## 2026-07-16 Shared-Selector Multi-Scenario Gate

- Implemented the fair direct comparator required after the negative
  single-scenario case57/case118 crossover. B2 now solves one Gurobi MISOCP
  with one shared factorized PST selector and one independent continuous
  AC/SOCP recourse block per active load scenario. It embeds the strong dual of
  the same finite-support ambiguity problem used by Luo. The repository radius
  is explicitly the full L1 probability-distance budget in Luo-Mehrotra
  equation (53), not the half-L1 convention sometimes also called total
  variation.
- Preserved the only physical patch: PST taps remain zero-cost first-stage
  discrete variables, and the same selected tap enters every second-stage
  scenario. Scenario loads, nominal probabilities, support pruning, and TV
  radius are shared by B2 and B3/B4/B5/M. Nominal-zero scenarios are pruned
  only at zero radius; positive radius retains them because adversarial mass
  can move onto them.
- Made B2 strengthening and recovery budget-honest in the multi-scenario
  setting. Each active scenario receives its own pOBBT pool built from that
  scenario's load-scaled network, while all pools share one direct-pOBBT wall
  limit. Fixed-tap AC recovery also shares one total wall limit across all
  active scenarios. The robust AC upper bound is recomputed from all recovered
  scenario objectives under the same ambiguity set, and publication residuals
  use the worst scenario rather than the first scenario compatibility field.
- Threaded `scenario_load_multipliers`, `nominal_probabilities`, and
  `total_variation_radius` through the named publication runner and CLI.
  Nondefault artifacts record declared/active scenario counts, normalized
  probabilities, the radius, and its L1 convention. The default deterministic
  path and its existing artifact schema remain unchanged. Nondefault B0/B1
  rows are rejected rather than mislabeled; the current fair performance
  surface is B2-B5/M.
- The low-resource case5 gate solves two distinct load scenarios with one
  Boolean selector, selects zero-cost nonzero tap `(-1,)`, performs two AC
  recourse audits, computes a robust AC upper bound, and uses no tap
  enumeration. Its solver-backed LB is `15119.585900759492`, robust AC UB is
  `15496.027026897147`, gap is `2.429275%`, final worst-case probabilities are
  `(0.4,0.6)`, maximum AC balance residual is `4.578e-12`, and maximum limit
  violation is zero. Focused tests also compare the embedded strong dual against the
  existing worst-case probability LP, verify zero-radius reduction, enforce
  scenario-local pOBBT pools and shared budgets, and check publication/CLI
  parameter identity. No case57/case118 heavy run was launched in this
  checkpoint.
- Froze the next resource-enabled bridge experiment on the immutable four-PST
  case118 placement: load multipliers
  `(0.96,0.98,1.00,1.02,1.04)`, nominal probabilities
  `(0.10,0.20,0.40,0.20,0.10)`, and full-L1 radius `0.10`, initially for
  B2/B5/M under the existing controlled budgets. This run tests the immediate
  G3 scenario-scaling contradiction. It is not sufficient for G4, which still
  requires spatially correlated uncertainty, out-of-sample batches, confidence
  intervals, and risk-effect evidence. Overall status remains
  `PARTIAL / NOT READY`.
- Final low-resource verification passes `109` focused tests plus `269`
  subtests across the new multi-scenario direct solver, deterministic direct
  regressions, factorized perspective model, publication runner/CLI, and
  theory/readiness gates. `compileall` and `git diff --check` pass. The complete
  solver-heavy suite and the frozen case118 bridge were intentionally not run
  while other heavy workloads are active.

## 2026-07-16 Robust B0/B1 Reference Closure

- Closed the missing scenario-consistent reference layer without changing the
  physical model. `pglib_robust_ac_audit.py` now evaluates the same active
  load scenarios, normalized nominal probabilities, and full-L1 ambiguity set
  used by B2-B5/M. PST tap remains a zero-cost first-stage discrete choice and
  the fixed tap enters every second-stage nonconvex ACOPF.
- For every tap, the audit aggregates solver-backed scenario lower bounds and
  physically audited incumbent upper bounds through separate worst-case
  probability LPs. Robust B1 computes the minimum tap LB and UB, requires a
  valid global bound for every tap, closes the declared global gap, and names a
  tap only when every rival robust LB strictly exceeds the best robust UB by
  the separation tolerance or is globally robust-infeasible. Incomplete
  scenario solves remain `PARTIAL`; they cannot create a truth certificate.
- Robust B0 evaluates only the zero tap and shares one total AC wall budget
  across active scenarios. Robust B1 is explicitly exhaustive and gives every
  tap-scenario global AC solve its declared per-call limit. Artifacts record
  both budget scopes, actual oracle-call counts, per-scenario physical rows,
  separate robust LB/UB distributions, coverage, surviving taps, and the
  dominance margin. Deterministic precomputed B0/B1 evidence is rejected for
  nondefault scenario runs.
- Added B0/B1 to the common publication scenario interface and threaded the B0
  budget through the named matrix runner and CLI. The deterministic default
  schema remains unchanged. For a multi-scenario referenced case, the runner
  reuses the certified PST branch placement but deliberately drops the
  reference artifact's deterministic zero-tap AC value, forcing robust B0 to
  resolve every active scenario. The frozen case118 bridge is now B0/B2/B5/M;
  exhaustive B1 remains restricted to small reference domains and is not
  attempted on the `13^4` case118 tap product.
- The real case5 two-scenario solver gate uses taps `(-2,0,2)`, load
  multipliers `(0.98,1.02)`, nominal probabilities `(0.5,0.5)`, and full-L1
  radius `0.2`. Six tap-scenario global AC solves close robust B1 at nonzero
  tap `(-2,)`, with LB `15124.49763751859`, UB `15124.497732394666`, relative
  gap below `1e-6`, complete coverage, unique tap identity, and all physical
  rows passing. Robust B0's zero-tap UB is `17683.548165564145`. The raw and
  rendered reference artifact is
  `results/experiments/pglib_case5_comparators_tv2-rho20-b0-b1-truth.json/.md`;
  its overall matrix status remains honestly `PARTIAL` because it contains
  reference rows only and no B3/B4/B5/M algorithm row.
- This closes the comparator/reference implementation gap, not the paper.
  G3 multi-scenario scaling, repeated timing, G4 out-of-sample DRO evidence,
  and the final manuscript package remain `PARTIAL / NOT READY`. No case57 or
  case118 heavy computation was launched in this checkpoint.
- Final low-resource regression passes `103` tests plus `94` subtests across
  robust B0/B1 aggregation, the real case5 global-AC truth solve, publication
  structure, named runner/CLI, committed artifacts, theory documentation, and
  readiness guards. `compileall` and `git diff --check` also pass.

## 2026-07-12 Factorized Kocuk-Luo Gate

- Implemented the approved option A end to end for B2-B5/M. The first-stage
  selector is now one block `y_{p,k}` per PST with additive width
  `sum_p |T_p|`. The perspective model copies only `(v_i,v_j,c_ij,s_ij)` for
  each local tap, uses `1 + sum_p |T_p|` additive anchors, and exports
  factorized recourse and `R y + Q x >= s` pOBBT rows. Kocuk remains a
  fixed-tap solver-backed spatial oracle and evaluates pOBBT through
  `encode(tap)`.
- Replaced Cartesian CGLP regions with the product-simplex fixed point and exact
  singleton complement. Scenario-local BNU/CGLP rows still pass through the
  Luo worst-case probability aggregation and return to a block-one-hot MILP
  master. The active loop no longer derives an iteration budget from the
  Cartesian count and reports explicit gap, iteration, wall-time,
  `repeated_master_point_no_progress`, and infeasible-master exits. The default
  wall budget is `1800 s`. The pre-certificate `termination_reason` is retained,
  while final `PASS` is determined by the final solver-backed certificate
  gap/status.
- Preserved the sole physical patch and the unified cost convention: every PST
  tap is a first-stage discrete variable, the selected tap changes second-stage
  AC/SOCP branch admittance, and direct tap cost is exactly zero. Independent
  selected-tap ACOPF recovery still supplies the feasible UB and residual audit.
- Regenerated the case5 two-PST gate. The PSTs remain on cycle branches `(5,2)`;
  selector width is `6` for analytical Cartesian domain `9`, while B2-B5/M
  report `active_path_materialized_tap_vectors=false`. B1 and B3/B4/B5/M select
  `(-1,1)` at truth objective `15004.650508221732`; the B1/B3/B4/B5/M
  winning-row maximum AC balance residual is `2.274e-12`; the maximum over all
  comparator rows is `7.989e-12` (attained by B0/B2). Maximum limit violation
  is zero. B2 selects `(0,0)` with gap `14.54074%`. B4 takes about `800.76 s`,
  M about `889.81 s`, and every Luo method visits `9/9` tap vectors. This is a
  correctness and architecture `PASS`, but explicitly negative runtime/scaling
  evidence.
- Refreshed the factorized case14 regression. Selector width is `7`; B1 and
  B3/B4/B5/M select `-2` at truth objective `2177.013687794859`; the
  B1/B3/B4/B5/M winning-row maximum AC balance residual is `5.105e-13`; the
  maximum over all comparator rows is `8.119e-13` (attained by B2). Maximum
  limit violation is zero. B2 selects `+2` with gap `0.230083%`. Every Luo
  method visits `7/7` taps and M has no branching oracle, so the row proves
  transfer/exactness rather than spatial-branching benefit.
- Recorded the completed case30 budgeted pilot without rerunning it at
  `results/experiments/pglib_case30_pst2_comparators_pilot.json/.md`. The
  configured `300 s` placement solve returned `TIME_LIMIT_WITH_SOLUTION`; its
  physically audited feasible incumbent has gap `0.12360365177220077%`, runtime
  `300.00731587409973 s`, balance residual `8.909199090190844e-13`, and zero
  limit violation. It ranks cycle branches `0` (`1-2`) and `17` (`12-15`) first,
  but is explicitly not global placement truth.
- B0 reuses that baseline without an extra model solve at `(0,0)`, with
  UB/objective `8208.515471225433` and LB `8198.369446346713`. B2 uses one
  factorized model: selector width `6` versus analytical domain `9`, no product
  materialization, `24` local copies, `7` anchors, and `56` pOBBT cuts. Its LB
  is `6662.150917039288`; its time-limited selected-tap AC recovery gives UB
  `8208.515471225433`, leaving the row `PARTIAL` at `18.838541%` gap. The
  recorded zero tap is an incumbent only, not an optimal or nonzero tap claim.
  Thus strict case30 exactness and B1 remain open, and this is negative scale
  evidence rather than case30 closure.
- Ran the referenced case30 B5 anytime gate at
  `results/experiments/pglib_case30_pst2_comparators_referenced-b5.json/.md`.
  The factorized active path evaluates six of nine tap vectors with six
  root-only Kocuk-Luo oracles and selects the nonzero feasible incumbent
  `(1,-1)`. Its AC UB is `8013.706667091434`, a `2.373253%` feasible-cost
  improvement over the audited zero-tap incumbent; balance residual is
  `5.288e-13` and limit violation is zero. The LB is `6658.844322714258`, so
  the `wall_time_limit` row remains `PARTIAL` at `16.906812%` gap. The run
  attempts `984` OBBT subproblems with `12` numerical solver failures; failed
  tightenings retain their original valid bounds and are surfaced in raw and
  rendered evidence. Actual time is `1068.422 s` for the requested `900 s`
  outer budget because the wall gate does not interrupt an active root oracle.
  This is not an exactness claim.
- Added a strict budgeted B1 truth-audit path and ran the case30 nine-tap sweep
  at `results/experiments/pglib_case30_pst2_comparators_referenced-b1-60s.json/.md`.
  Each tap receives `60 s`; all nine rows are physically valid
  `TIME_LIMIT_WITH_SOLUTION` incumbents. The best feasible candidate is
  `(1,-1)` with UB `8013.706667091434`; global LB `7997.908006444755` leaves
  `0.197145%` gap, above the declared `0.1%` threshold. The artifact therefore
  keeps top-level truth null and remains `PARTIAL`. Bounds exclude every tap
  whose first component is `-1` or `0`, leaving only `(1,-1)`, `(1,0)`, and
  `(1,1)` for targeted refinement instead of rerunning all nine taps.
- Refined only those three candidates for `300 s` each and recorded the
  combined full-domain certificate at
  `results/experiments/pglib_case30_pst2_truth_refinement_300s.json/.md`.
  The best tap remains `(1,-1)`; its LB improves to `8003.141655940064`, so
  the full-domain gap falls from `0.197145%` to `0.131837%`. This is still
  above the `0.1%` gate and remains `PARTIAL`, but avoids rerunning six taps
  whose parent lower bounds already exceed the best feasible UB.
- Corrected the strict B1 truth criterion after an independent mathematical
  review exposed that an epsilon-closed objective gap alone does not certify a
  discrete tap identity. The audit now requires both objective-gap closure and
  strict rival-bound dominance `L_t > U_best + tau_sep` before publishing a
  single `certified_truth_tap_vector`. At the 300 s checkpoint all three
  `(+1,*)` taps remain identity survivors; the winner dominance margin is
  `-9.262335708112914`, so truth remains null for two independent reasons.
- Added an immutable solver-only refinement option for Gurobi bound focus
  (`MIPFocus=3`, `OBBT=3`) and `BestBdStop`. The default ACOPF model and solver
  policy remain unchanged. A real case5 integration test confirms that a
  `USER_OBJ_LIMIT` exit without an incumbent preserves `ObjBound` as a
  certifying row instead of being mistaken for AC feasibility.
- A non-artifact 60 s tuning probe showed why the option must be targeted, not
  global: bound focus raised the `(1,0)` case30 LB to `8006.774285259779`
  versus the earlier 60 s LB `7997.919234765964`, but reduced the `(1,-1)` LB
  to `7995.692492453985`. The predeclared next run therefore applies bound
  focus only to rival elimination and keeps the default strategy for closing
  the winner's own objective interval.
- Formal target-driven rival runs confirmed valid but incomplete progress.
  With ten threads and 300 s, bound focus reached LBs `8009.836055544873` for
  `(1,0)` and `8010.809666626309` for `(1,1)`. Splitting ten host cores across
  concurrent 600 s runs did not improve the retained evidence, and adding only
  Gurobi `Cutoff` produced weaker bounds; those rows are discarded under the
  predeclared max-LB rule. A ten-thread 900 s run improved `(1,1)` to
  `8012.302996920854`, still `1.403672170580` below the strict target.
- Added an explicit objective-ceiling counterexample formulation. For rival
  tap `t`, global infeasibility of
  `{x in F_t : cost_t(x) <= U_best + delta}` directly proves that no rival AC
  point beats the threshold and therefore proves strict elimination. This does
  not distinguish an infeasible original fixed-tap problem from one whose
  optimum exceeds the threshold. A real case5 test verifies the solver status
  and lower-bound translation; this is a derived certification subproblem, not
  a physical or objective-model change.
- The formal objective-ceiling probe excluded `(1,1)` in `128.399855 s` with
  Gurobi status `INFEASIBLE`. The corresponding `600 s` `(1,0)` probe stopped
  without an incumbent at safe LB `8005.462955202047`, weaker than the retained
  unrestricted LB, so it was discarded rather than used to claim progress.
- Replaced the exploratory CLARABEL-dual shortcut with a native Gurobi Kocuk
  certificate path. Kocuk nodes now retain Gurobi `ObjBound`; the certificate
  rejects approximate reconstructed duals. The strict certificate path also
  PSD-repairs and eigenvalue-checks SEP(S), disables uncertified approximate
  SEP(M) rows, and uses normalized box coverage. A seven-node fixed-tap spatial
  run for case30 `(1,0)` produced complete coverage, three
  Gurobi-infeasible leaves, and one bounded leaf, giving global LB
  `8014.973793664263`, above the winner UB `8013.706667091434`. The winner root
  cut loop gave native LB `8013.465954414474`, already inside the declared
  `0.1%` objective gap; `(1,1)` gave native LB `8019.615773050412`. These are
  pre-artifact execution results. The committed runner subsequently reproduced
  them in
  `results/experiments/pglib_case30_pst2_truth_closure_scheme-a.json/.md` on
  baseline `74ea3b3a1e0f26299353f50b8eddab324f322c0d`. The formal audit is `PASS`:
  unique tap `(1,-1)`, UB `8013.706667091434`, LB `8013.465954414474`, gap
  `0.003003762016%`, normalized full-domain coverage, and strict rival margin
  `1.267126572830`. This closes case30 B1 truth, not the full B0-B5-M runtime
  and ablation matrix.
- Milestone interpretation: small-case theory closure and factorized
  correctness/architecture are `PASS`. Scaling, speed, DRO benefit, repeated
  timing, statistical evidence, and TPWRS submission readiness remain
  `PARTIAL / NOT READY`.

- Task 8 release regression used only the predeclared main-path commands. The
  factorization/publication suite passed `70` tests plus `242` subtests in
  `692.03 s`. The ring/mesh/case5 matrix suite passed `93` tests in `566.81 s`
  with eight known CLARABEL accuracy warnings. No redundant full-suite run was
  retained.
- The exact stdlib `trace` command on the selector/CGLP tests passed `15` tests
  plus `68` subtests in `1.29 s`, writing to the fresh directory
  `/tmp/pst-factorized-coverage-task8-20260712-184336`. Executable-line coverage
  for `PSTSelectorLayout` was `100/109 = 91.74%`; the CGLP region module was
  `231/241 = 95.85%`. Both exceed the declared `80%` gate. Focused
  docs/readiness tests passed `14` tests in `0.05 s`; `compileall`,
  `git diff --check`, and the B2-B5/M no-`tap_vectors()` source audit passed.

Authoritative Task 8 commands:

```bash
env PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_factorized_selector.py tests/test_matpower_factorized_cglp.py tests/test_matpower_factorized_perspective.py tests/test_matpower_direct_disjunction.py tests/test_matpower_luo_decomposition.py tests/test_matpower_kocuk_node.py tests/test_pglib_publication_benchmark.py tests/test_pglib_experiment_artifacts.py -q
env PYTHONPATH=src .venv/bin/python -m pytest tests/test_ring_ac_pst.py tests/test_ring_solver_backed_spatial_bnb.py tests/test_ring_benders_decomposition.py tests/test_ring_cycle_topology.py tests/test_ring_parametric_perspective.py tests/test_meshed_topology_gate.py tests/test_pglib_case5_benchmark.py tests/test_pglib_small_case_matrix.py -q
env PYTHONPATH=src .venv/bin/python -m trace --count --summary --missing --ignore-dir="$PWD/.venv" --coverdir=/tmp/pst-factorized-coverage-task8-20260712-184336 --module pytest tests/test_matpower_factorized_selector.py tests/test_matpower_factorized_cglp.py -q
env PYTHONPATH=src .venv/bin/python -m pytest tests/test_readiness.py tests/test_theory_mainline_closure.py -q
env PYTHONPATH=src .venv/bin/python -m compileall -q src tests experiments
```

## 2026-07-09 Active Closure

- Reduced the active demo to the required small ring PST tap domain
  `(-1, 0, 1)` with a light-load, small-step ring case while keeping PST on
  the ring, zero direct tap cost, and nonzero reported tap `-1`.
- Added total-variation extreme probability companion rows from the same
  finite-support scenario CGLP cuts. These rows use the Luo-Mehrotra DRO
  probability support function and do not call unvisited tap oracles.
- Rejected the tempting no-complement selected raw-symbolic cut path as an
  active closure proof: it can raise the unvisited-tap master lower bound, but
  without the complement/fixed-region certificate it is not accepted as a PST
  recourse-matrix CGLP-integrated cut.
- Current active status is closed for the ring PST demo:
  `pst_recourse_matrix_parametric_status: PASS`,
  `integrated_benders_kocuk_luo_status: PASS`, and
  `active_ring_kocuk_luo_solver_backed_closure_status: PASS`. The master
  selected only `(0, -1)` in a three-tap domain, so
  `master_visited_all_taps: False`.

## 2026-07-08 BNU/CGLP Closure Push

- Tap has no direct cost; the master objective is eta only.
- Active Benders demo now uses a master-selected cut pool with selected-tap
  BNU/CGLP rows plus accumulated master-selected tap-set BNU/CGLP rows, not a
  finite-domain selector-bundle enumeration.
- Finite-domain local-region BNU/CGLP is kept as a sidecar/audit path, but its
  node rows now pass the full raw symbolic multiplier affine expression and raw
  constant from each fixed-tap spatial leaf into the CGLP. The previous
  value-only selector collapse is no longer the finite-domain CGLP handoff.
- Added a master-selected tap-set BNU/CGLP mode: it accumulates only tap
  oracles already selected by the master, combines their fixed-tap leaf regions
  in one CGLP, and covers unvisited taps by a complement floor instead of
  solving every tap upfront.
- Extended that accumulation to finite-support scenario recourse: each
  scenario now keeps its own selected-tap oracle history before
  Luo-Mehrotra worst-case probability aggregation.
- Tightened the active Benders closure gate so
  `second_stage_scenario_kocuk_status: PASS` is computed over every
  finite-support scenario oracle, including solver status, spatial coverage,
  implemented Kocuk callback policy, and scheduled cycle-family support. The
  report now exposes both the scenario Kocuk gate and the scenario Kocuk
  callback-policy statuses.
- Tightened the same closure gate on the master side:
  `master_solver_backed_cut_status: PASS` now requires every cut actually
  enforced by the Benders master to pass the solver-backed symbolic CGLP
  certificate. A numerically closed gap can no longer be reported through
  fallback/all-tap-sweep validity alone.
- Added `strict_luo_decomposition_status: PASS` for the active ring demo:
  the executable gate now joins master-selected oracle calls, second-stage
  Kocuk recourse, solver-backed symbolic CGLP master cuts, finite-support
  Luo-Mehrotra aggregation, no fallback rows, and final master cut enforcement.
  This closes the strict two-stage decomposition chain for the demo while the
  full symbolic Kocuk/Luo theory status remains PARTIAL.
- Added `integrated_benders_kocuk_luo_status` as the narrower mainline
  connection gate: strict Luo status, master-selected oracle policy, BNU/CGLP
  master rows, zero fallback cuts, no finite-domain selector bundle, nonzero
  ring PST solution, non-enumerative master progress, full PST recourse-matrix
  parameterization, and solver-backed scenario Kocuk oracle status must hold
  together before the Benders-Kocuk-Luo link can ever be marked PASS.
- Added `fixed_leaf_symbolic_multiplier_closure_status: PASS` and wired it
  into `benders_gap_closed`: every active master cut must now close the raw
  affine/SOC row export, solver-row coverage, source/projected/replaced row
  ledger, CGLP certificate, and raw residual checks before the numerical gap is
  accepted through the Luo path.
- Added `raw_multiplier_row_ledger_closure_status: PASS` for the active ring
  demo: every active cut now has a raw multiplier-row ledger that covers PST
  parametric source rows, non-SOC affine recourse rows, and SOC/conic recourse
  rows, with zero uncovered raw recourse rows, zero uncovered solver rows, zero
  unaccounted symbolic projection rows, and a closed raw dual-objective
  reconstruction gap. This is an active-cut Luo gate, not a claim of complete
  arbitrary-network symbolic multiplier-row closure.
- Extended that ledger through finite-support scenario aggregation:
  `scenario_raw_multiplier_row_ledger_status: PASS` is now recorded for every
  scenario CGLP cut used by a worst-case Luo-Mehrotra aggregated master row, so
  the active certificate cannot pass by checking only the first scenario.
- Added `complement_floor_certificate_status: PASS`: every complement-floor BNU
  cut must now include the extra complement-floor CGLP certificate row in every
  finite-support scenario; tampering certificate counts back to the raw dual-row
  count is rejected by `_solver_backed_symbolic_cut_certificate_valid`.
- Hardened the active solver-backed Kocuk-Luo closure gate against fallback row
  injection: `_active_ring_kocuk_luo_solver_backed_closure_status` now rejects
  any active cut whose `row_mode` or `source` is a post-hoc fallback, even if
  caller-supplied status strings are `PASS`.
- Hardened `strict_luo_decomposition_status` and
  `integrated_benders_kocuk_luo_status` against the same fallback identity
  injection: zero fallback count is no longer enough if any cut still carries a
  fallback `row_mode` or `source`.
- Tightened the active Benders oracle chain: the Benders-driving finite-support
  second-stage oracles now require at least three Kocuk spatial BNB solved
  nodes, selected-tap raw rows that would cut off the incumbent feasible upper
  bound are capped before entering the master, and the active integrated gate
  now reports `MASTER_VISITED_ALL_TAPS` /
  `INTEGRATED_KOCUK_LUO_GATE_FAIL`. This moves the main blocker: raw PST rows
  now export tap-domain coefficient snapshots for the PST-dependent recourse
  matrix `W(y)` and active master cuts use those coefficients through
  fixed-region CGLP rows, but the numerical gap still closes only after the
  master has visited the whole finite tap domain.
- Propagated those `W(y)` snapshots from the SOCP node rows into the
  leaf-CGLP and active Benders ledger as
  `raw_pst_recourse_matrix_parametric_rows`,
  `raw_pst_recourse_matrix_coefficient_l1`, and
  `max_raw_pst_recourse_matrix_selected_residual`; this is a mathematical
  interface for the next CGLP step, not a closure claim.
- Removed the active no-selector path's AC-sweep precheck before complement
  repair: an insufficient selected-tap raw CGLP certificate now goes straight to
  the complement-floor CGLP row, and strict solver-backed cut validation raises
  instead of using the post-hoc AC-sweep fallback.
- Added a `min_solved_nodes` certificate mode to the Kocuk spatial BNB oracle
  and attached `second_stage_branching_certificate_status: PASS` to the active
  Benders report, so the reported nonzero tap carries a multi-node
  solver-backed Kocuk callback-policy BNB certificate inside the two-stage
  recourse evidence chain.
- Moved the active Benders path from selected-tap-only BNU rows to a two-row
  cut pool per master-selected oracle: the selected-tap raw-symbolic BNU row
  keeps the current master point tight, while the master-selected tap-set BNU
  row accumulates already visited tap regions. The active no-cost demo still
  closes at nonzero tap -1 without visiting the full 13-tap domain and without
  enabling the finite-domain selector bundle.
- Generalized the fixed-tap AC upper-bound solve from the 3-bus state layout to
  the RingACCase non-slack state dimension, then added a solver-backed Kocuk
  callback-policy test for a 4-bus ring: the length-4 simple-cycle family is
  detected, scheduled, and separated through SEP(M) and SEP(S) inside the
  spatial BNB oracle.
- Added a solver-backed Kocuk callback-policy regression for a chorded 4-bus
  meshed topology. The oracle now reports
  `kocuk_cycle_topology_scope: KOCUK_GENERAL_MESHED_SIMPLE_CYCLE_CALLBACK_SCHEDULER`
  when the detected simple-cycle set contains the two triangular cycles and
  the four-cycle induced by the chord, and schedules all three cycle families
  through the same SEP(M)/SEP(S) callback path.
- Status is still PARTIAL / NOT COMPLETE: this advances the Luo-Mehrotra BNU
  connection, but does not yet complete arbitrary-network Kocuk callbacks or
  every raw AC/SOCP symbolic multiplier row.

## Theory Audit Targets

The implementation plan identifies several conditions that must hold before a
strong convergence or validity claim is made:

- Master cuts must lower-bound recourse: `eta >= valid lower bound`.
- Parametric OBBT signs must follow the conic dual derivation.
- Fixed-incumbent OBBT constants cannot be promoted to global master cuts.
- Spatial leaf boxes must cover the full relevant AC feasible region.
- Nodes pruned for the current incumbent must still be terminal leaves for
  disjunctive cut generation unless a global infeasibility proof exists.
- Complete recourse or explicit slack is needed for infeasible-node handling.
- Strong duality and dual status must be checked before using node cuts.
- First-stage variables must enter subproblems affinely, or be reformulated via
  finite disjunction, indicators, big-M, or perspective-safe constructs.
- Exact finite convergence requires exact subproblem oracles. Partial spatial
  trees support only valid anytime lower-bounding claims.

## Numerical Validation Ladder

The numerical path should be staged so that failed assumptions are caught early:

1. Toy conic recourse:
   - enumerate all binary `y`;
   - generate parametric cuts;
   - verify every cut against all `y`;
   - compare decomposition result with exhaustive truth.
2. Small PST AC-like case:
   - use finite tap enumeration as numerical ground truth;
   - test master-tap / subproblem-flow decomposition;
   - compare selected tap and objective against enumeration.
3. Kocuk BIM/SOCP bridge:
   - reuse or port the finite-disjunction tap modeling pattern from `17`;
   - verify lifted master choice matches fixed-tap enumeration on a small case.
4. Larger 54-node case:
   - copy needed data into this repo;
   - run a bounded experiment first;
   - report tap choice, objective, feasibility diagnostics, and AC-like residuals.
5. PST siting and sizing:
   - begin only after tap optimization has a passing small and larger-case
     validation record.

## Reference Implementation Findings

From `../17 分支定界+移相变压器/src/kocuk_bim`:

- `tap_endogenous.py` implements a finite tap-disjunction BIM SOCP model.
- It uses an exact-one binary selector over tap scenarios.
- Each tap scenario has local scaled variables and perspective-style bounds.
- Tests check equivalence against fixed-tap enumeration on a 4-node case.
- The reference uses `gurobipy`, so this project needs a solver availability
  check before deciding whether to port directly or implement a solver-neutral
  toy validation first.

From `../17 分支定界+移相变压器/src/kocuk_bim/spatial_bc.py`:

- The spatial branch-and-cut follows Kocuk's root relaxation plus branch rule.
- Branching is driven by angle residual
  `theta_j - theta_i - atan(s_ij / c_ij)`.
- The implementation maintains lower and upper bounds, node counts, and AC
  diagnostic fields.

## Working Decision

The next implementation should not start with the 54-node case. It should first
prove the cut machinery on a small enumerated problem where the true answer is
available. After that, the PST tap model can be brought in with numerical
equivalence tests against fixed-tap enumeration. This avoids mistaking a passing
large run for a valid decomposition.

## Immediate Next Steps

- Create a short design/spec for the validation-first implementation route.
- Add minimal project files: package skeleton, tests, and dependency list.
- Write failing tests for toy cut validity and exhaustive-vs-decomposition
  agreement before production code.
- Commit after each validated milestone.

## 54-Node AC Smoke Update

- Added a dependency-free 54-node AC power-flow smoke solver with finite PST tap
  enumeration on branch `51 -> 1`.
- Generated `results/validation/case54_ac_smoke.md`.
- Current smoke result: all taps in `(-2, -1, 0, 1, 2)` converge; the local
  objective selects tap `0` at 5% load scale.
- This is a numerical bridge, not yet a full decomposition or siting/sizing
  result. The next useful step is to add a stronger objective/constraint set and
  compare against a larger candidate branch set.

## PST Siting/Sizing Prototype Update

- Work moved to branch `feat/pst-siting-sizing` for the siting/sizing milestone.
- The current prototype treats site, size option, and tap as finite master
  choices, then calls the 54-node AC power-flow subproblem for each fixed choice.
- The initial size model changed tap range, phase step, rating label, and
  install cost but did not yet enforce thermal capacity constraints.
- Capacity gate follow-up: `feat/pst-siting-sizing` now computes apparent MVA on
  the selected PST branch from the solved AC voltage state and excludes size
  options whose rating is exceeded. This makes the first sizing variable
  operational, though it still lacks full network thermal limits and investment
  budget constraints.

## Trans Readiness Gate

- Added a reproducible readiness ledger to prevent overclaiming smoke-test
  evidence as a Transactions-level result.
- The current verdict is `not_ready_for_trans_submission`: toy theory checks,
  small PST/AC bridges, 54-node smoke, and capacity-gated siting are recorded as
  evidence, while full decomposition benchmarking, baseline/scalability
  comparisons, and manuscript claim/reference integrity remain blocking gaps.
- Added a first 54-node benchmark suite with no-PST, fixed-site, site-ablation,
  site-and-size, and site-limit scaling rows. This turns the baseline/scalability
  gap from missing evidence into partial evidence, but repeat timing, broader
  cases, and a real decomposition benchmark are still required.
- Added a finite-master decomposition benchmark: site, size, and tap remain in
  the master layer; each fixed candidate calls the 54-node near-AC power-flow
  subproblem; the trace matches exhaustive enumeration on the same finite domain.
  This closes one numerical loop but is still not a Kocuk-style SOCP/Benders
  branch-and-cut proof.
- Added a pre-manuscript claim integrity ledger. Core claims now bind to PASS
  validation reports, and a limitation claim explicitly blocks submission-ready
  overclaims until a full manuscript reference/claim audit is performed.
- Added a Kocuk migration audit against `../17 分支定界+移相变压器/src/kocuk_bim`.
  The audit finds tap-endogenous selector, BIM SOCP, and Spatial B&C source
  anchors, while recording that solver-backed strong cut semantics are not yet
  ported into this project.
- Added a solver-neutral BIM/SOCP lifted diagnostic for the 54-node near-AC
  solution. It maps AC voltages to `c_ii`, `c_ij`, and `s_ij`, checks edge-SOC
  tightness and arctangent consistency, and explicitly records that this is not
  a SOCP lower-bound or strong-cut proof.
- Added a solver-neutral spatial branching kernel that follows the Kocuk rule:
  select the largest arctangent residual, choose `c_ij` or `s_ij` by the wider
  interior margin, and split bound boxes immutably. This is still only a
  branch-rule probe, not a solver-backed spatial branch-and-cut tree.
- Added a spatial tree coverage certificate for constant `c/s` boxes. It checks
  same dimensions, root containment, no positive-volume interior overlap, and
  volume equality for the generated leaf boxes. This validates the geometric
  cover requirement before solver-backed SOCP leaf relaxations are attempted.
- Added a leaf envelope validity gate for later Kocuk-style AT/EC updates. It
  checks paired `cij`/`sij` constant bounds, positive `cij` lower bounds, and
  finite arctangent ranges on certified leaves, while recording that AT/EC cuts
  and SOCP node relaxations are still not implemented.
- Added sampled arctangent-envelope plane generation on certified leaf boxes.
  The standard-library implementation builds two upper and two lower planes per
  local `cij/sij` box, shifts them conservatively, and validates them on grids.
  This is numerical envelope evidence, not a SOCP node or dual-cut proof.
- Added a dense arctangent-envelope stress sweep. The same local AT planes are
  revalidated on a 41x41 grid for every 54-node leaf branch box, increasing
  numerical confidence before solver-backed AT/EC cuts are attempted.
- Added an analytic arctangent-envelope candidate audit. For each local AT
  plane, corners, edge stationary points, and interior stationary points are
  checked, moving the AT evidence beyond grid sampling.
- Added sampled Edge-SOC diagnostics on certified leaf boxes. The probe
  evaluates `cij^2+sij^2 <= cii*cjj` over local boxes and records the maximum
  violation, giving a concrete target for future Edge-SOC constraints and edge
  cuts without claiming those cuts are implemented.
- Added an Edge-SOC separating-plane sanity check. The cut is derived from the
  standard SOC transform, separates the sampled relaxed worst point, and is
  validated against sampled rank-one AC points; it is not yet integrated into
  a solver loop or lower-bound node relaxation.
- Added a finite sampled Edge-SOC cut loop. The loop repeatedly separates the
  worst remaining sampled SOC-violating point until no sampled relaxed point is
  both uncut and SOC-violating, while still not claiming solver-backed SOCP
  lower-bound closure.
- Added analytic Edge-SOC box worst-point diagnostics. For each certified
  leaf-edge box, the probe evaluates the point with lowest voltage squares and
  largest `cij/sij` magnitudes, then confirms those representative worst points
  are closed by the current cut loop without claiming node-level lower bounds.
- Added an Edge-SOC cut-loop validity audit. All generated loop cuts are checked
  for source separation and sampled rank-one AC validity, strengthening the
  strong-cut evidence chain without claiming solver-backed SOCP lower bounds.
- Added finite Edge-SOC vertex coverage for each certified leaf-edge box. The
  cut loop is run on all lifted endpoint vertices and closes every violating
  vertex while still not replacing a solver-backed node lower-bound proof.
- Added repeated case54 benchmark timing. The repeated suite checks scenario
  candidate-count and objective stability across runs, while broader external
  case coverage remains a separate manuscript-readiness gap.
- Added a 54-node near-AC load stress sweep for PST tap optimization. The sweep
  reruns finite tap optimization across load-scale scenarios and records
  convergence, voltage limits, residuals, and selected taps.
- Added a PST siting/sizing load stress sweep. The finite master reruns joint
  site, size, and tap choices across load scales while preserving capacity
  filtering and near-AC subproblem checks.
- Added a decomposition load stress sweep. The finite master/subproblem trace
  is rerun across load scales and compared with exhaustive site/size/tap
  enumeration for each scale.
- Split the Trans-readiness evidence registry out of `readiness.py` so future
  validation rows can be added without violating the 300-line file limit.
- Added an Edge-SOC finite LP-vertex audit. Current cuts close original lifted
  box vertices, but induced LP-relaxation vertices still expose a measurable
  residual gap before a solver-backed conic lower-bound proof.
- Added a finite Edge-SOC LP-vertex strengthening loop. The loop separates the
  worst induced LP vertex and reduces the measured residual under a small
  iteration budget, while still not closing a full SOCP proof.
- Added a batch Edge-SOC LP-vertex strengthening loop. Each iteration separates
  one worst induced LP vertex per leaf-edge box; the 54-node finite audit lowers
  the residual further, but still records the remaining conic-proof gap.
- Added an Edge-SOC node-bound audit. A data-derived diagnostic LP objective
  shows the batch cuts raise a finite lower-bound surrogate, which is closer to
  node-relaxation evidence while remaining short of a conic solver proof.
- Added an Edge-SOC conic support gap audit. The strengthened LP surrogate is
  compared with an analytic local Edge-SOC support lower bound and closes the
  gap to numerical tolerance, without claiming a full network SOCP solve.
- Added an Edge-SOC conic support sweep. Every 54-node leaf-edge box now has a
  local worst-direction support audit that closes to tolerance under the batch
  cuts, broadening the local conic-bound evidence beyond a single direction.
- Added a leaf relaxation evidence bundle. The bundle checks that spatial
  coverage, analytic AT envelopes, and Edge-SOC conic support closure all pass
  together for the same 54-node leaf branch boxes.
- Added a leaf relaxation cut-pool export. Validated AT planes and Edge-SOC
  support cuts are now available as solver-neutral affine descriptors, while
  still not claiming solver callback integration.
- Added a leaf cut-pool descriptor audit. The exported descriptors now pass a
  unified sign-convention check against analytic AT candidates and rank-one
  Edge-SOC feasible points before solver integration.
- Added a leaf cut-pool LP attachment audit. The exported Edge-SOC descriptors
  are now loaded through a generic finite LP adapter and close a diagnostic
  support-bound gap, while residual closure and callback integration remain open.
- Added a descriptor separation callback step. One solver-neutral per-box
  separation pass appends Edge-SOC descriptors and lowers the maximum finite LP
  residual, while a closed branch-and-cut loop remains open.
- Added a conic solver availability gate. The current `.venv` has no available
  cvxpy/scipy/gurobi-style dependency path, so solver-backed SOCP closure is a
  recorded environment blocker rather than an implicit assumption.
- Installed the local conic solver stack in `.venv` and recorded it in
  `requirements-conic.txt`. The solver availability gate now detects cvxpy,
  clarabel, scs, and scipy as available paths for solver-backed SOCP work.
- Added a solver-backed Edge-SOC SOCP node smoke audit. Clarabel now solves
  each local four-variable 54-node leaf-edge cone box to the analytic support
  bound, while full network SOCP closure and callback integration remain open.
- Added a network-coupled lifted Edge-SOC solver smoke audit. Clarabel now
  projects the selected 54-node near-AC lift through shared bus-voltage-square
  variables and all branch cones, without claiming an OPF/SOCP lower bound.
- Added a fixed-tap BIM/SOCP feasibility smoke audit. Clarabel now solves a
  54-node lifted subproblem with P/Q balance, source voltage fixing, voltage
  bounds, and all branch Edge-SOC cones for tap 0.
- Added a BIM/SOCP voltage objective lower-bound audit. For each 54-node smoke
  tap, the solver-backed voltage-square optimum lower-bounds the near-AC lifted
  voltage-square objective, while full OPF and MISOCP lower-bound proof remains
  open.
- Added a BIM/SOCP master tap sweep. The finite tap master now calls a
  solver-backed lifted subproblem for every 54-node smoke tap and selects the
  same tap as the existing near-AC optimizer on the same smoke domain.
- Added a BIM/SOCP siting-sizing bridge. A small 54-node site/size/tap master
  now calls solver-backed lifted subproblems and agrees with the existing
  near-AC finite optimizer on the same candidate domain.
- Added a BIM/SOCP siting-sizing load stress sweep. The solver-backed
  site/size/tap bridge now reruns across load scales and continues to agree
  with the near-AC finite optimizer, while broad external-case MISOCP evidence
  remains open.
- Added a BIM/SOCP siting-sizing lower-bound audit. The voltage-square
  lower-bound relation now covers the small 54-node site/size/tap candidate
  domain, while full siting/sizing MISOCP proof remains open.
- Added a BIM/SOCP siting-sizing lower-bound load stress sweep. The same
  small-domain lower-bound relation now holds across 54-node load-scale
  scenarios, while broader external-case proof remains open.
- Added a BIM/SOCP lower-bound finite master loop. The master orders
  site/size/tap candidates by solver-backed lower bounds and updates an
  incumbent with near-AC surrogate subproblems; the loop matches exhaustive
  finite-domain optimum while exposing that the current bounds do not prune.
- Added a BIM/SOCP finite master loop load stress sweep. The
  lower-bound-ordered finite master/subproblem loop closes across 54-node
  load scales while recording that current SOCP bounds still provide weak
  pruning.
- Added a BIM/SOCP finite master loop domain-scaling audit. The same
  lower-bound-ordered loop closes on 54-node site limits 2, 3, and 6, matching
  the existing benchmark scale while still recording weak pruning.
- Added a BIM/SOCP loss-weighted finite master loop. A scaled real-loss term
  strengthens the lifted surrogate lower bound enough to prune candidates on
  the 54-node finite site/size/tap domain, while remaining a surrogate result.
- Added a BIM/SOCP loss-weighted load stress sweep. The stronger lower bound
  keeps pruning across 54-node load scales under an explicit numerical stress
  tolerance, while still not claiming full AC/MISOCP proof.
- Added a small ring AC PST validation. The 3-bus ring selects nonzero tap
  `-1` with zero-tap worse, replacing two-bus-only small-case evidence.
- Refocused the evidence chain on the planned parametric OBBT object. Added
  lower and upper OBBT dual cut generation in the form `R y + Q x >= s`,
  verified both cuts against all binary `y` in linear and SOC toy relaxations,
  and showed the parametric cut row entering a Luo-Mehrotra-style recourse dual
  lower bound. The 54-node and ring studies remain supporting smoke evidence,
  not the core mathematical contribution.
- Added the missing Luo-Mehrotra cut-generation mechanism as a toy validation:
  leaf-node affine recourse rows define scenario epigraphs, a CGLP projects the
  leaf epigraph union into scenario cuts, and a total-variation worst-case
  probability LP aggregates those scenario cuts into a master `(y, eta)`
  optimality cut. This is now the core decomposition-cut evidence; the older
  finite-master benchmark remains only a finite-domain numerical oracle check.
- Added explicit pOBBT global-validity and node-dual-status gates. The pOBBT
  report now includes counterexamples showing fixed-incumbent OBBT constants
  are not global cuts, while affine pOBBT cuts match OBBT values for every
  enumerated binary `y`. The Luo-Mehrotra report now records primal feasible,
  dual feasible, closed duality gap, node lower-bound equality, and all-y cut
  validity before node rows enter scenario/master cuts.
- Added a user-goal theory-mainline PST closure audit. It maps the
  Luo-Mehrotra decomposition line, the Kocuk lifted AC/SOCP line, the
  parametric OBBT sign gates, and the `phase_shifter_DistFlow.md` PST patch to
  existing validation evidence, then independently checks that the demo case is
  a ring network with the PST branch on the ring and a nonzero optimal tap.
- Added the first integrated ring solver-backed spatial BNB closure for the
  demo PST case. The finite first-stage tap master calls fixed-tap second-stage
  AC incumbents and lifted SOCP spatial BNB lower-bound oracles; the generated
  validation report selects nonzero tap `-1`, keeps tap `0` feasible and worse,
  and certifies every tap either by fixed-tap gap closure or incumbent
  lower-bound dominance. This completes the small ring Route A milestone while
  keeping 54-node full closure as a separate later milestone.
- Finalized the user-goal closure record. Gurobi availability is now recorded in
  `requirements-conic.txt` and `results/validation/conic_solver_availability.md`;
  the theory closure report now explicitly cites
  `results/validation/ring_solver_backed_spatial_bnb.md` for the solver-backed
  Kocuk spatial BNB and strict finite-tap/two-stage AC split. The final
  verification pass ran the full unittest suite with 169 passing tests, reran
  both ring-BNB and theory-mainline report writers, and left the git worktree
  clean after the closure commits.
- Corrected the previous overclaim: the user-goal theory report is now
  `PARTIAL`, not complete. A new ring PST Benders loop solves a one-hot
  `(y, eta)` master, calls the fixed-tap solver-backed spatial BNB oracle only
  for the current master tap, and adds valid single-scenario CGLP cuts.
  Remaining blockers are explicit: Kocuk leaf SOCP dual rows are not yet
  exported through Luo-Mehrotra scenario CGLP into global PST master cuts, and
  the ring oracle is not yet a full Kocuk branch-and-cut callback loop.
- Advanced the Benders loop evidence one step closer to Luo-Mehrotra/Kocuk:
  fixed-tap SOCP nodes now record solver-returned dual metadata, and the ring
  Benders report records how many spatial leaves behind each CGLP cut are
  dual-backed. This still remains `PARTIAL` because the implementation has not
  exported affine master rows directly from raw SOCP multipliers for every leaf.
- Tightened the ring PST Benders/CGLP connection. SOCP node dual objectives are
  now reconstructed and audited against primal objectives, the default node
  solver prefers CLARABEL when available for stronger duality closure, and the
  Benders cut generator can build finite-domain local-region CGLP rows: each
  discrete tap receives its own local one-hot region and solver-backed spatial
  leaf dual objective rows before projection into a master cut. The report still
  remains `PARTIAL`: these are audited dual-objective rows, not yet symbolic
  parametric multiplier rows for every PST-dependent AC/SOCP constraint, and the
  Kocuk oracle is still spatial BNB rather than a complete branch-and-cut
  callback loop.
- Added CGLP multiplier-certificate auditing for the ring PST finite-domain
  local-region cuts. The Benders report now records `cglp_cert_gap` for each
  iteration, proving the local-region CGLP projection constraints reconstruct
  the reported master cut. This strengthens the Luo-Mehrotra cut evidence while
  keeping the remaining blocker visible: raw PST-dependent AC/SOCP constraint
  multipliers are still not exported as symbolic parametric rows.
- Added an explicit perspective leaf-epigraph symbolic row layer for the ring
  PST CGLP path. Each audited leaf dual objective row is now counted as a row of
  the form `eta >= theta_leaf * y_t` before entering the finite-domain CGLP,
  and the report lists `symbolic_rows` for every Benders iteration. This is a
  stricter provenance chain for the master cuts, but it is deliberately not
  labeled as the final raw AC/SOCP multiplier-row export.
- Added raw PST-dependent balance dual-row extraction at the solver-backed SOCP
  node layer. Ring nodes now identify balance equations incident to the PST
  branch, record their equality multipliers, and propagate `raw_pst_rows` into
  the Benders report. This is the next prerequisite for full parametric
  multiplier cuts, but not yet the final `W x >= r - T y` conversion for all
  PST-dependent AC/SOCP constraints.
- Converted those raw PST balance equations into finite-domain plus/minus
  `W x >= r - T y` row certificates at the ring SOCP node layer. The Benders
  report now carries `raw_param_rows` alongside `raw_pst_rows`, while still
  leaving the broader blocker open: the implementation has not yet converted
  every raw AC/SOCP multiplier, including conic and envelope rows, into full
  Luo-Mehrotra parametric multiplier cuts.
- Added the PST-dependent loss epigraph row to the same raw-row provenance
  chain. Solver-backed SOCP nodes now extract the dual for
  `loss >= total_real_injection(tap, x)`, export it as a finite-domain
  `W x >= r - T y` row with the loss variable included in `x`, and propagate
  `raw_loss_rows` / `raw_loss_param_rows` into the ring Benders report. The
  closure status remains `PARTIAL` because SOC, arctangent-envelope, box-bound,
  and remaining raw AC/SOCP multiplier rows are still not fully converted into
  Luo-Mehrotra master cuts.
- Added a full raw constraint inventory at the ring SOCP node layer. Every
  solver constraint is now tagged by category (`edge_soc`, `angle_envelope`,
  `box_bound`, `power_balance`, `loss_epigraph`, and related epigraph/reference
  rows), audited against the solver dual count, and propagated to the Benders
  report as `raw_inventory_rows` plus `raw_unexported_rows`. This makes the
  remaining multiplier-cut backlog explicit rather than hidden behind a few
  local row checks.
- Added per-row raw multiplier dual-objective reconstruction to that inventory.
  Each audited solver constraint now records its contribution to the reconstructed
  SOCP dual objective; the node checks that these contributions sum back to the
  solver-backed leaf dual objective, and the Benders trace reports
  `raw_dual_obj_gap`. This tightens provenance for the Luo-Mehrotra leaf rows
  without claiming that all raw multipliers have already been exported as
  symbolic master cuts.
- Exported non-SOC affine solver constraints as raw recourse rows at each ring
  SOCP leaf. The exporter builds scalar rows over the full recourse vector
  `(v_sq, c, s, theta, abs_theta_1, abs_theta_2, vdev, loss)`, audits active
  residuals, propagates `raw_affine_rows` and `raw_affine_resid` into the
  Benders report, and keeps SOC rows visible as `raw_conic_pending` rather than
  incorrectly flattening conic constraints into affine cuts.
- Exported SOC solver constraints as raw conic recourse rows at each ring SOCP
  leaf. The exporter preserves the `SOC(t, x)` structure as
  `soc_t_ge_norm_x`, records linear coefficients over the same recourse vector,
  solver dual head/tail values, active cone residuals, and propagates
  `raw_conic_rows`, `raw_conic_resid`, and `raw_recourse_unexported` into the
  Benders report. This closes the raw fixed-leaf recourse-row export inventory,
  but still does not convert those rows into Luo-Mehrotra symbolic master cuts.
- Added a solver-backed dynamic AT envelope cut loop to the ring PST spatial
  oracle and routed the Benders subproblem calls through it. Each SOCP node can
  start from the relaxed node, separate violated arctangent-envelope cuts,
  re-solve, and report `cut_solves`, `separated_cuts`, and
  `max_final_cut_violation` before spatial branching. This is real callback
  integration for the AT-envelope slice, while the full Kocuk branch-and-cut
  closure over all strong cuts remains open.
- Propagated raw PST finite-domain multiplier contribution audits into the ring
  Benders cut data and report. The CGLP layer now records
  `raw_pst_mult_rows`, `raw_pst_mult_active`, and `raw_pst_mult_l1` by applying
  solver multipliers to exported `W x >= r - T y` rows. This moves the
  PST-dependent raw rows closer to Luo-Mehrotra master-cut provenance, but it
  is still a contribution audit rather than the final symbolic multiplier cut.
- Propagated raw affine recourse-row multiplier contribution audits into the
  ring Benders cut data and report. The CGLP layer now records
  `raw_affine_mult_rows`, `raw_affine_mult_active`, `raw_affine_mult_l1`, and
  `raw_affine_mult_const_l1` by applying solver multipliers to every exported
  non-SOC affine recourse row. This tightens the raw AC/SOCP multiplier
  provenance chain while still remaining `PARTIAL`: it is recourse-row
  multiplier evidence, not the final symbolic parametric master-cut system.
- Added `docs/current_mathematical_model.md` as the maintained description of
  the current mathematical model: one-hot PST tap master, fixed-tap AC/SOCP
  recourse, Kocuk-style solver-backed spatial BNB, Luo-Mehrotra CGLP cut
  connection, raw multiplier provenance, the nonzero-tap ring demo, and the
  remaining `PARTIAL / NOT COMPLETE` mathematical gaps.
- Promoted the raw PST finite-domain multiplier evidence from a scalar L1 audit
  into explicit raw PST symbolic master-row candidates of the form
  `lambda * (r - T y)`. The Benders trace now records `raw_pst_sym_rows`,
  `raw_pst_sym_l1`, and `raw_pst_sym_resid`. This is a direct step toward the
  Luo-Mehrotra symbolic multiplier-row cut system, but it is still not the full
  symbolic parametric master-cut closure for every raw AC/SOCP multiplier.
- Promoted the raw non-SOC affine multiplier evidence into explicit raw affine
  symbolic constant-row candidates of the form `lambda * b`. The Benders trace
  now records `raw_affine_sym_rows`, `raw_affine_sym_const_l1`, and
  `raw_affine_sym_resid`. These rows cover fixed-leaf affine constants without
  first-stage technology coefficients, so they remain a partial ingredient, not
  the final Luo-Mehrotra symbolic master-cut system.
- Promoted the raw SOC conic recourse-row evidence into explicit raw conic
  symbolic support-row candidates by applying solver SOC dual vectors to the
  exported `SOC(t, x)` representation. The Benders trace now records
  `raw_conic_sym_rows`, `raw_conic_sym_l1`, `raw_conic_sym_const_l1`, and
  `raw_conic_sym_resid`. This covers the conic support-piece provenance while
  still remaining `PARTIAL`: the final symbolic parametric master-cut closure
  over every raw AC/SOCP multiplier is not yet complete.
- Assembled the raw PST, affine, and conic symbolic pieces into leaf-level raw
  symbolic multiplier candidates and propagated `raw_symbolic_piece_rows`,
  `raw_symbolic_candidates`, and `raw_symbolic_gap` into the Benders trace.
  The nonzero `raw_symbolic_gap` keeps the remaining objective-reconstruction
  gap explicit rather than pretending these pieces already form a complete
  Luo-Mehrotra master cut.
- Corrected the leaf-level raw symbolic multiplier assembly so PST parametric
  symbolic rows use the solver dual objective convention `lambda * (T y - r)`
  and replace their same-source fixed-y affine constants instead of double
  counting them. The Benders trace now carries
  `raw_symbolic_replaced_affine`, and the fixed-leaf
  `raw_symbolic_gap` closes to numerical tolerance. This closes the raw
  fixed-leaf objective reconstruction audit, while the full Luo-Mehrotra
  symbolic parametric master-cut system remains `PARTIAL / NOT COMPLETE`.
- Split numerical Benders gap closure from theory closure in the ring PST
  decomposition result. A stronger finite-domain local-region CGLP trace can
  close the demo master-oracle gap with best tap `-1`, but the report now keeps
  `Status: PARTIAL` and records
  `theory_closure_status: NOT_FULL_KOCUK_LUO_SYMBOLIC_CLOSURE` so this numerical
  evidence cannot be mistaken for full Kocuk/Luo closure.
- Promoted the leaf-level raw symbolic multiplier candidates from report-side
  audit rows into the finite-domain CGLP node-cut list. In fixed-tap local
  regions, the CGLP now receives raw symbolic multiplier node cuts assembled
  from PST parametric pieces, non-PST affine constants, and SOC support
  constants after fixed-tap local-region normalization, with
  `raw_symbolic_node_cuts` and `raw_symbolic_node_gap` auditing the handoff.
  This is a real step beyond report-only raw symbolic candidates, but it
  remains `PARTIAL / NOT COMPLETE` because the full Kocuk cut family and every
  AC/SOCP multiplier row are not yet represented in a complete symbolic
  parametric cut system.
- Added the Luo-Mehrotra scenario aggregation step to the ring PST Benders
  driver. The implementation now copies the same fixed-tap physical recourse
  over a finite support, solves the scenario cut row, solves the worst-case
  probability LP, and aggregates the scenario cuts into the master cut. This
  moves the ring loop from single-scenario reporting toward Algorithm 1's
  scenario aggregation row without adding a new physical patch. It remains
  `PARTIAL / NOT COMPLETE` because the scenario rows are still copies of the
  same physical recourse and the complete symbolic multiplier-row system plus
  full Kocuk branch-and-cut callback family remain open.
- Added Kocuk Type-1 edge-minor EC rows to the solver-backed ring SOCP node.
  Each branch now receives the four Proposition 3.5 EC inequalities computed
  from the active local `c_ij/s_ij` spatial bounds and voltage-square bounds.
  This moves the ring oracle beyond a base Edge-SOC plus AT-only relaxation,
  but it remains `PARTIAL / NOT COMPLETE` because the cycle-based SEP(M)/SEP(S)
  cut families, OBBT/callback policy, and full Luo symbolic multiplier-row
  closure are still not complete.
- Added the first solver-backed Kocuk SEP(M) cycle-McCormick separation slice
  to the ring oracle. For the three-bus ring cycle, the code solves the paper's
  separation problem (36) against the Type-2 minor McCormick relaxation, injects
  violated affine rows back into the same SOCP node, and propagates the active
  cut counts through the ring spatial BNB and Benders reports. This is still
  `PARTIAL / NOT COMPLETE`: SEP(S), SEP(M,S), discretized cycle relaxations,
  OBBT/dual-bound tightening, full callback policy, and complete Luo symbolic
  multiplier-row closure remain open.
- Added the solver-backed Kocuk SEP(S) cycle-SDP separation slice to the ring
  oracle. For the same three-bus ring cycle, the separator solves the SDP
  support problem over the cycle cone in `(c_ij, s_ij, v_i)`, injects violated
  affine rows back into the SOCP node, and propagates `cycle_sdp_sep` counts
  through fixed-tap spatial BNB, the two-stage PST report, and the Benders
  report. This is still `PARTIAL / NOT COMPLETE`: SEP(M,S), discretized cycle
  relaxations, OBBT/dual-bound tightening, full callback policy, and complete
  Luo symbolic multiplier-row closure remain open.
- Added the combined Kocuk SEP(M,S) cycle separation slice to the same ring
  oracle. The callback separates the same relaxed node point from both
  `M_C^D` through the SEP(M) McCormick separation problem and `S_C` through
  the SEP(S) cycle-SDP support problem, injects both affine row families back
  into the same SOCP node, and propagates `cycle_ms_sep` counts through
  fixed-tap spatial BNB, the two-stage PST report, and the Benders report.
  This is still `PARTIAL / NOT COMPLETE`: discretized cycle relaxations,
  OBBT/dual-bound tightening, full callback policy over all Kocuk strong cuts,
  and complete Luo symbolic multiplier-row closure remain open.
- Added an optional solver-backed Kocuk Sect. 3.8.1 optimization-based OBBT
  slice for the ring fixed-tap oracle. For every branch, the code solves the
  four bound-tightening SOCPs for `c_ij` and `s_ij` using the same lifted SOCP
  node constraints, tightens the local node box when the improvement clears the
  tolerance, and reports `obbt_bound_tightening`, `obbt_problems`,
  `obbt_improved_bounds`, and `max_obbt_improvement` through the spatial BNB
  and Benders report layers. This is still `PARTIAL / NOT COMPLETE`:
  Kocuk dual-based OBBT improvement, discretized cycle relaxations, full
  callback policy over all strong cuts, and complete Luo symbolic
  multiplier-row closure remain open.
- Added Kocuk Sect. 3.8.2 dual-based OBBT row reuse for the ring fixed-tap
  oracle. Each OBBT subproblem now exports the solver-backed `c_ij/s_ij`
  box-bound dual rows, separates their contribution from the remaining dual
  objective constant, and re-evaluates the target bound on the tightened box.
  The report path exposes `obbt_dual_improvement`, dual row counts, and the
  maximum bound-dual magnitude without promoting below-threshold numerical
  movement to a closure claim. This is still `PARTIAL / NOT COMPLETE`:
  discretized cycle relaxations, full callback policy over all Kocuk strong
  cuts, and complete Luo symbolic multiplier-row closure remain open.
- Added the solver-backed Kocuk discretized cycle McCormick slice
  `SEP(M_C^D)` for the three-bus ring oracle. The separator bisects selected
  `c_ij/s_ij` box dimensions, constructs the finite collection
  `M_C(box_d)`, and solves one common separation LP so the returned affine cut
  is valid for `conv(union_d M_C(box_d))` as in Kocuk (24) and (36). The ring
  validation report now runs this discretized callback path and records
  `KOCUK_SEP_M_D_CYCLE_DISCRETIZED_CUT_LOOP` while preserving nonzero best tap
  `-1` and `pst_on_ring=True`. This is still `PARTIAL / NOT COMPLETE`:
  the complete callback policy over all Kocuk strong cuts and the complete
  Luo-Mehrotra symbolic multiplier-row master-cut system remain open.
- Added `KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY`, a single fixed-tap
  solver-backed policy that turns on the currently implemented Kocuk pieces
  together: optimization-based OBBT, dual-based OBBT row reuse, dynamic AT
  envelope callbacks, discretized SEP(M_C^D), SEP(S), and the combined
  SEP(M_D,S) cycle callback before spatial branching. The ring solver-backed
  validation entry now runs this policy directly on the full finite tap domain
  with best tap `-1` and `pst_on_ring=True`, reducing the prior module-only
  evidence gap. This is still `PARTIAL / NOT COMPLETE`: generic
  multi-cycle/network callback scheduling and the complete Luo-Mehrotra
  symbolic multiplier-row master-cut system remain open.
- Added selected-tap BNU raw symbolic multiplier node rows to the ring
  Benders CGLP path. The active ring Benders validation now solves the
  one-hot tap master, calls the selected second-stage Kocuk oracle with
  `KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY`, projects the selected leaf raw
  symbolic multiplier node row through the Luo-Mehrotra scenario-node CGLP, and
  aggregates two finite-support scenario copies through the worst-case
  probability LP. The validation report closes the demo numerical Benders gap
  with best tap `-1`, `pst_on_ring=True`, and fewer than all finite taps
  evaluated. This
  is still `PARTIAL / NOT COMPLETE`: generic Kocuk callbacks and complete
  symbolic multiplier-row coverage for every raw AC/SOCP constraint remain
  open.
- Added an explicit fixed-leaf raw AC/SOCP multiplier coverage gate to the
  selected-tap BNU CGLP path. Each Benders cut now reports
  `raw_symbolic_coverage`, covered solver-row count, and uncovered solver-row
  count, separating the fixed-leaf raw affine/SOC recourse-row export
  invariant from the older `raw_unexported_rows` PST-parametric inventory
  backlog. The report status remains `PARTIAL / NOT COMPLETE`: this proves the
  selected leaf has all solver dual rows exported before raw symbolic node-row
  assembly, but it is still not the full parametric Kocuk/Luo multiplier-row
  closure over arbitrary network callbacks.
- Added scenario-node CGLP multiplier-certificate residuals to the
  selected-tap BNU raw symbolic node-row path. The active Benders report now
  records `cglp_cert_gap = 0.000e+00` for selected-tap BNU cuts, showing that
  the reported master cut is reconstructed from the active Luo-Mehrotra
  scenario-node rows rather than only emitted as an oracle value. This remains
  `PARTIAL / NOT COMPLETE`: it certifies the current selected-node projection,
  not generic multi-cycle Kocuk callbacks or the complete parametric
  AC/SOCP multiplier-row closure.
- Replaced the hard-coded ring-cycle separator assumption with a detected
  oriented three-cycle scheduler. Kocuk SEP(M), discretized SEP(M_C^D),
  SEP(S), and SEP(M,S) now carry the detected branch indices and `s_ij` signs
  into the SOCP node constraints, and the spatial BNB, two-stage, and Benders
  reports expose `three_cycle_callback_scheduler`, `detected_three_cycles`,
  and `scheduled_three_cycles`. This remains `PARTIAL / NOT COMPLETE`: the
  demo scheduler covers the supported three-bus ring embedding, not arbitrary
  cycle-family/network callback scheduling or the complete Luo-Mehrotra
  symbolic multiplier-row closure.
- Added solver-backed Kocuk Type-3 4-cycle support to SEP(S). The cycle-SDP
  separator now detects supported 3- and 4-cycles, builds the corresponding
  PSD support-cut separation problem over the cycle submatrix, and maps the
  resulting affine row back through the detected branch-index/sign embedding.
  Reports expose `cycle_sdp_supported_cycle_lengths: 3,4`. This remains
  `PARTIAL / NOT COMPLETE`: it adds the Type-3 SDP slice, not the full
  arbitrary cycle-family McCormick triangulation or complete Luo-Mehrotra
  symbolic multiplier-row closure.
- Added a master-row enforcement audit to the ring PST Benders trace. Each
  master solve now records `master_cut_rows`, `master_active_cuts`,
  `master_cut_viol`, and `master_min_cut_slack` for the previously generated
  `eta >= cut(y)` rows, so selected-tap BNU / scenario-node CGLP cuts are shown
  as enforced MILP rows rather than only generated report artifacts. This
  remains `PARTIAL / NOT COMPLETE`: it tightens the Luo-Mehrotra master-cut
  evidence chain, but does not complete the symbolic multiplier-row closure for
  every raw AC/SOCP constraint or the arbitrary Kocuk callback family.
- Extended the master-row audit to the final Benders lower-bound solve. The
  result/report now expose `final_master_cut_rows`,
  `final_master_active_cuts`, `final_master_cut_viol`, and
  `final_master_min_cut_slack`, proving the final reported lower bound is
  computed with all generated CGLP/Benders cuts installed as master rows. This
  remains `PARTIAL / NOT COMPLETE`: the audit proves enforcement of the current
  cut set, not the missing complete symbolic multiplier-row family.
- Added final-master solution identity audit to the ring PST Benders trace. The
  result/report now expose `final_master_selected_tap`, `final_master_eta`, and
  `final_master_y`, proving the reported lower bound comes from a concrete
  one-hot master solution with objective `final_master_eta` under the active
  no-direct-tap-cost convention. This remains
  `PARTIAL / NOT COMPLETE`: it strengthens the Luo-Mehrotra master evidence
  chain, but does not supply the missing complete symbolic multiplier-row
  family or arbitrary Kocuk callback family.
- Added supported SDP-cycle family scheduler evidence to the solver-backed ring
  oracle and Benders reports. The result/report now expose
  `sdp_cycle_callback_scheduler`, `detected_sdp_cycles`, and
  `scheduled_sdp_cycles`, separating the SEP(M)/SEP(M,S) oriented three-cycle
  scheduler from the SEP(S) supported 3- and Type-3 4-cycle family scheduler.
  This remains `PARTIAL / NOT COMPLETE`: it records the supported SDP cycle
  family inside the current solver-backed callback loop, not arbitrary Kocuk
  cycle-family/network closure.
- Added a selected-tap BNU leaf-union audit before the Luo-Mehrotra
  scenario-node CGLP projection. Each CGLP/Benders cut now carries
  `bnu_leaf_status`, `bnu_leaves`, `bnu_dual_leaves`, and
  `bnu_missing_leaves`, so the report distinguishes all solved selected-tap
  Kocuk leaves from the subset with solver-dual rows and records any missing
  dual-backed leaf before node-row projection. This remains
  `PARTIAL / NOT COMPLETE`: it certifies the selected-tap BNU handoff count,
  not the full finite-domain parametric symbolic multiplier-row closure.
- Added a selected-tap BNU spatial partition audit to the same CGLP path.
  Each CGLP/Benders cut now also carries `bnu_partition_status`,
  `bnu_partition_leaves`, `bnu_partition_gap`, and `bnu_partition_depth`,
  bringing the Kocuk spatial leaf-box cover certificate into the
  Luo-Mehrotra scenario-node union evidence. This remains
  `PARTIAL / NOT COMPLETE`: it proves partition provenance for the current
  selected-tap spatial tree, not arbitrary-network Kocuk callbacks or the
  complete symbolic multiplier-row closure.
- Added a unified Kocuk cycle-family scheduler audit to the solver-backed ring
  oracle and Benders reports. The result/report now expose
  `kocuk_cycle_family_scheduler`, `supported_kocuk_cycle_family_lengths`,
  `detected_kocuk_cycle_families`, `scheduled_kocuk_cycle_families`, and
  `unsupported_kocuk_cycle_families`, so the callback trace distinguishes all
  detected simple cycle families in the demo topology from the subset covered
  by the implemented 3/4-cycle callbacks. This remains
  `PARTIAL / NOT COMPLETE`: the demo has zero unsupported detected families,
  but arbitrary-network Kocuk callback closure and complete Luo symbolic
  multiplier-row closure remain open.
- Extended Kocuk SEP(S) SDP support from the earlier 3/4-cycle-only slice to
  all detected simple cycles. The cycle-SDP separator now detects a five-cycle
  test case, builds the solver-backed PSD support-cut row over the full cycle
  submatrix, and reports `cycle_sdp_supported_cycle_family: all_simple_cycles`
  plus the active demo's supported cycle lengths. This remains
  `PARTIAL / NOT COMPLETE`: it strengthens the supported SDP cycle family, but
  does not complete arbitrary-network Kocuk callback closure or the complete
  Luo symbolic multiplier-row master-cut system.
- Added a BNU tap-domain coverage audit to the ring Benders/CGLP trace. Each
  CGLP/Benders cut now reports `bnu_tap_status`, `bnu_taps`,
  `bnu_covered_taps`, and `bnu_missing_taps`, separating the active
  selected-tap BNU path from finite-domain all-tap local-region CGLP coverage.
  This remains `PARTIAL / NOT COMPLETE`: it makes the BNU tap-domain handoff
  explicit, but does not complete arbitrary-network Kocuk callback closure or
  every AC/SOCP symbolic multiplier-row master cut.
- Added a non-driving finite-domain BNU audit sidecar to the active ring
  Benders report. The selected-tap BNU raw-symbolic path still supplies the
  active CGLP rows, while `finite_domain_bnu_audit_status`,
  `finite_domain_bnu_audit_tap_coverage`,
  `finite_domain_bnu_audit_dual_rows`, and
  `finite_domain_bnu_audit_cglp_cert_gap` run the all-tap local-region CGLP
  machinery as evidence only. This remains `PARTIAL / NOT COMPLETE`: it
  answers the tap-domain coverage audit question, but it is not the complete
  Kocuk solver-backed branch-and-cut plus Luo-Mehrotra symbolic multiplier-row
  closure.
- Added a row-level raw symbolic projection audit before the CGLP handoff.
  The Benders/CGLP trace now records `raw_symbolic_source_rows`,
  `raw_symbolic_projected_rows`, `raw_symbolic_replaced_rows`,
  `raw_symbolic_unaccounted_rows`, and `raw_symbolic_projection_status`, so
  every raw PST, affine, and conic symbolic source row is accounted as either
  projected into the raw symbolic node cut or explicitly replaced by its
  PST-parametric counterpart. This remains `PARTIAL / NOT COMPLETE`: it
  strengthens multiplier-row provenance, but does not finish arbitrary-network
  Kocuk callback closure or the complete Luo-Mehrotra symbolic multiplier-row
  master-cut system.
- Added explicit BNU master-connection evidence to the ring PST Benders loop.
  The result/report now expose `bnu_connection_status`, `oracle_call_policy`,
  `bnu_cuts_drive_master`, `cglp_cuts_drive_master`, and
  `validated_fallback_cut_count`, proving that the active selected-tap
  CGLP/Benders cuts are installed as master cuts under a master-selected-tap
  oracle policy rather than being merely an upfront finite-tap enumeration.
  Under the no-direct-tap-cost convention, raw selected-tap BNU rows that are
  not all-tap valid are now re-generated through fixed-tap BNU leaf regions
  plus a complement floor region before master insertion, so the active report
  has `cglp_cuts_drive_master: True`, `bnu_cuts_drive_master: True`, and
  `validated_fallback_cut_count: 0`.
  This remains `PARTIAL / NOT COMPLETE`: it answers the current BNU-connection
  audit, but it still does not finish the complete Luo-Mehrotra symbolic
  multiplier-row system or arbitrary-network Kocuk branch-and-cut closure.
- Unified the active ring PST optimization convention to no direct tap cost. The sample
  ring case now has `tap_weight = 0`, fixed-tap AC objectives ignore tap
  magnitude, and the Benders master objective is `min eta`; the tap affects the
  objective only through second-stage AC/SOCP recourse. With the active
  13-iteration selected-tap CGLP/Benders run, the demo selects nonzero tap
  `-1` and closes the numerical master-oracle gap to `9.515e-04` after
  evaluating 11 of 13 finite taps. This is a model correction and numerical
  demo closure, not full Kocuk/Luo symbolic closure.
- Added an unbudgeted fixed-tap Kocuk spatial BNB mode. Passing
  `max_nodes=None` now continues branch-and-bound until the requested
  lower/upper gap closes instead of stopping on a node budget; the active ring
  Benders report uses this path and records `second_stage_oracle_status: PASS`
  for all driving recourse calls. This moves the demo recourse oracle from a
  budgeted smoke loop toward solver-backed closure, while the overall theory
  status remains `PARTIAL / NOT COMPLETE` pending arbitrary-network Kocuk
  callbacks and complete Luo symbolic multiplier-row closure.
- Added explicit per-scenario second-stage oracle retention to the
  load-scaled Luo-Mehrotra Benders trace. `RingBendersPSTResult` now keeps
  `scenario_oracles` as one solver-backed fixed-tap oracle group per master
  iteration, and the active report records
  `second_stage_scenario_oracle_count`,
  `second_stage_scenario_oracle_widths`,
  `second_stage_scenario_oracle_status`, and
  `second_stage_scenario_oracle_solved_nodes`. This closes a trace gap where
  the aggregated scenario cut values were present but only the first scenario's
  oracle was retained in the public result. It remains
  `PARTIAL / NOT COMPLETE`: the scenario recourse calls are now visible as
  solver-backed objects, but full arbitrary-network Kocuk branch-and-cut and
  complete Luo symbolic multiplier-row closure remain open.
- Added a solver-backed multi-node branching certificate to the ring Kocuk
  spatial BNB validation report. The active two-stage fixed-tap report can now
  request `include_branching_certificate=True`; it solves the nonzero ring tap
  through a genuine spatial tree and records `branching_certificate_status`,
  `branching_certificate_solved_nodes`, `branching_certificate_leaves`, and
  `branching_certificate_gap`. This closes the evidence gap where the active
  Benders recourse calls were gap-closed at the root and therefore did not show
  that the spatial branch-and-bound machinery itself closes a multi-node tree.
  This remains `PARTIAL / NOT COMPLETE`: the certificate is still the demo ring,
  not arbitrary-network Kocuk branch-and-cut plus complete Luo symbolic cut
  export.
- Added the direct Luo scenario cut-to-oracle audit. Each generated scenario
  CGLP cut now stores the matching solver-backed second-stage oracle lower
  bound and the slack `oracle_lower_bound - scenario_cut_value`; the report
  exposes `scenario_cut_oracle_lower_status`,
  `scenario_cut_oracle_lower_slack_range`, and
  `scenario_cut_oracle_lower_violation_max`. This targets the main
  master-recourse linkage instead of adding another sidecar smoke check, and
  remains `PARTIAL / NOT COMPLETE` because complete symbolic multiplier-row
  closure is still open.
- Added a finite-domain BNU selector-bundle master cut for the active demo.
  The same BNU/CGLP row union now produces a binary one-hot row
  `eta >= sum_t theta_t y_t`, where each `theta_t` is the
  Luo-Mehrotra worst-case scenario CGLP lower bound at that tap vertex. The
  active load-scaled ring report now closes the numerical gap with best tap
  `-1` after visiting 2 of 3 master tap vertices, records
  `finite_domain_selector_bundle_status: PASS`, and records
  `master_visited_all_taps: False`. This directly addresses the enumeration
  concern while keeping the theory status `PARTIAL / NOT COMPLETE` until the
  complete symbolic multiplier-row system is finished.
- Added a solver-backed oracle-lower audit for the finite-domain selector
  bundle. The selector row now retains per-scenario, per-tap CGLP bundle
  values, the matching fixed-tap oracle lower bounds, aggregated worst-case
  oracle lower values, and slacks. The active report records
  `finite_domain_selector_bundle_oracle_status: PASS` and
  `finite_domain_selector_bundle_oracle_violation_max: 0.000e+00`, showing
  that the bundle row is not merely a compact selector table but is backed by
  the second-stage lower-bound solves.
- Added CGLP multiplier-certificate retention for every finite-domain
  selector-bundle tap vertex. The active report now records
  `finite_domain_selector_bundle_cglp_certificate_status: PASS`,
  `finite_domain_selector_bundle_cglp_certificates: 36`, and
  `finite_domain_selector_bundle_cglp_cert_gap: 0.000e+00`, showing that each
  selector-bundle `theta_t` is projected from the BNU node rows through a
  certificate-backed CGLP solve rather than only checked after the fact.
- Re-centered the active ring Benders demo on the main BNU/Luo connection
  instead of the finite-domain selector acceleration path. The experiment now
  uses `build_active_ring_benders_demo()`, which calls only master-selected
  fixed-tap second-stage oracles, exports selected-tap BNU raw symbolic
  multiplier rows into scenario-node CGLP cuts, and records
  `oracle_call_policy: MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION`.
  That checkpoint recorded `finite_domain_selector_bundle_status:
  NOT_USED`, `master_visited_taps: 11/13`, `master_visited_all_taps: False`,
  `best_tap: -1`, and `gap: 9.515e-04`. The selector-bundle implementation is
  retained as an optional acceleration/audit module, but it is no longer the
  active theory-mainline demo path. Status remains `PARTIAL / NOT COMPLETE`.
- Historical checkpoint: added a zero-cost tie rule to the no-direct-tap-cost one-hot master. When
  multiple tap vertices have the same cut-only lower bound, the master chooses
  a center-first representative instead of inheriting the MILP solver endpoint
  ordering. This does not add tap cost or solve extra second-stage oracles; it
  reduces the active trace from the old endpoint scan `6,5,...,-4` to
  `0,-1,1,-2,2,-3,3,-4`, with `master_visited_taps: 8/13`, `best_tap: -1`,
  and `master_visited_all_taps: False`. The current active demo status is
  recorded in the 2026-07-09 section above.
- Made the active Benders output tap explicit: `reported_solution_tap` records
  the incumbent feasible PST tap returned by the decomposition loop, while the
  `final_master_*` fields remain the lower-bound master certificate. This keeps
  the nonzero PST decision output at tap `-1` even when the final lower-bound
  master vertex is a different tap within the closed optimality gap.
- Generalized Kocuk SEP(M) cycle-McCormick separation from the hard-coded
  three-cycle slice to detected all-simple cycles in the RingACCase topology.
  The separator now uses a dynamic `2|C|` cycle-product McCormick lift and the
  Kocuk cycle-family scheduler marks a four-cycle as supported by SEP(M)
  without relying on SEP(S). Focused tests now cover both a separated four-cycle
  McCormick cut and scheduler support for cycle length 4. This advances the
  Kocuk branch-and-cut closure, while the project remains
  `PARTIAL / NOT COMPLETE` because arbitrary non-RingACCase network callback
  integration and full Luo symbolic multiplier-row closure remain open.
- Added an all-domain accumulated tap-set raw-symbolic BNU/CGLP row to the
  active Benders cut pool. Each master-selected oracle now contributes three
  rows: the selected-tap raw-symbolic row, an all-domain tap-set raw-symbolic
  row assembled only from already selected tap oracles, and the separate
  complement-floor safety row for unvisited tap regions. This moves the active
  Luo path away from relying solely on floor support outside the visited tap set
  without adding any upfront tap-domain oracle enumeration.
- Historical checkpoint: made the active Luo finite-support recourse non-degenerate by using
  `scenario_load_multipliers: (0.998, 1.002)` instead of two identical
  scenarios. The active run still closes with reported PST tap `-1` and visits
  only `8/13` tap values, so the stricter scenario aggregation does not turn
  into upfront tap-domain enumeration. The current active demo uses the small
  three-tap domain and `scenario_load_multipliers: (0.999, 1.001)`.
- Removed the remaining all-tap Python candidate scan from the first-stage
  master tie rule. The master now solves the true lower-bound MILP, then solves
  a second MILP restricted to that same lower-bound face for deterministic
  zero-cost tie selection. This keeps tap cost at zero while making the
  first-stage choice solver-backed rather than scan-backed.
- Moved active cut acceptance off the all-tap AC sweep when the symbolic CGLP
  certificate is present. The gate now accepts solver-backed raw symbolic CGLP
  cuts using dual-row counts, CGLP residual, raw node reconstruction, Kocuk
  partition status, missing-dual count, and raw AC/SOCP row coverage. In the
  current active no-selector path, uncertified selected-tap raw cuts are repaired
  by complement-floor CGLP rows before any tap-domain AC sweep, and strict
  validation disables the post-hoc AC-sweep fallback.
- Added per-scenario CGLP certificate counts and residuals to Luo finite-support
  aggregate cuts. The active symbolic gate now requires certificate evidence
  for every scenario before accepting a worst-case aggregated cut without the
  legacy all-tap AC sweep fallback.
- Added the Luo aggregate lower-bound slack under the same worst-case
  probability row used by the master cut. The symbolic gate now rejects a cut
  if that aggregated second-stage lower-bound audit fails, instead of relying
  only on per-scenario local slacks.

## 2026-07-16 Plan A: Spatial Uncertainty And Held-Out G4 Pipeline

- Confirmed Plan A: stop adding detached credibility probes and close the
  experiment-layer contradiction first. The audit found that all active
  B0-B5/M paths shared only whole-network scalar load multipliers, while the
  frozen G4 claim required spatially correlated, power-factor-preserving
  uncertainty. This was a real model-interface gap, not a missing large case.
- Added `matpower_uncertainty.py`. The generator uses active-network normalized
  adjacency smoothing, a global plus graph-correlated local Gaussian latent,
  mean-corrected lognormal factors, and declared clipping. Every bus uses the
  same multiplier for `Pd` and `Qd`. Case/PST provenance, factor-row hashes,
  generator configuration, role, probabilities, and a complete manifest
  fingerprint are immutable and validated. No branch, generator, cost, voltage,
  or PST datum may differ from the base study.
- Replaced the duplicated scalar-only preparation logic with one resolver while
  retaining backward compatibility. One bus-profile manifest now reaches
  robust B0/B1 AC audits, B2's shared-selector scenario blocks, and every
  B3-B5/M scenario-local Kocuk/Luo recourse context. Aggregate load multipliers
  remain reporting fields only. Direct and Luo results retain the scenario
  definition kind and manifest fingerprint, and the publication configuration
  records scenario names, generator parameters, and factor hashes.
- Added `matpower_oos_evaluation.py`. Fixed first-stage taps are evaluated by
  independent ACOPF recourse on identical ordered calibration/test batches.
  Proven physical infeasibility and unresolved solver rows are distinct;
  unresolved rows cannot improve a risk claim. Outputs include failure,
  infeasibility, unresolved, balance, and voltage/thermal rates plus conditional
  mean/worst/VaR/CVaR. Paired batch differences use Student-t confidence
  intervals and paired `d_z`.
- Froze the no-test-leakage selection rule. Radius candidates are screened by a
  `2%` calibration mean-cost cap, then ranked lexicographically by AC failure
  rate, conditional `CVaR_0.95`, and radius. TRAIN/CALIBRATION/TEST factor rows
  must be disjoint. Held-out G4 requires the upper `95%` confidence endpoint of
  `DRO - baseline` to be below zero against both radius-zero SAA and the
  deterministic policy. Failure rate is primary; CVaR is used only when both
  policies have zero failures in every batch.
- Added `matpower_dro_experiment.py` and
  `experiments/run_pglib_dro_oos.py`. The driver solves deterministic, SAA, and
  all predeclared TV-radius M policies on one training manifest, selects only on
  calibration batches, evaluates fixed taps only on test batches, and writes
  raw JSON, Markdown, and a self-contained scenario manifest. The existing
  publication matrix CLI can also generate one solver-active spatial TRAIN or
  INTEGRATION manifest for B0-B5/M.
- Verification is deliberately split. A real solver-backed regression over the
  affected direct, Luo, publication, and uncertainty surfaces completed with
  `83 passed, 66 subtests passed` in `599.69 s`. The new low-cost uncertainty,
  OOS, end-to-end orchestration, and CLI contracts add `16 passed`. These tests
  establish implementation consistency, including an actual case5 solver path,
  but mocked statistical tests are not empirical G4 evidence.
- Ran one additional real bus-profile case5 gate with two nonuniform spatial
  scenarios and manifest fingerprint
  `34f046c64f37f7fe9b19dcc9954c1138124e777192f88d378fd7025bd16ba895`.
  Shared-selector B2 returns `PASS`, nonzero tap `(-1,)`, LB
  `15000.572603598592`, AC UB `15233.240976828094`, gap `1.527373%`, two
  `OPTIMAL` AC recourse rows, maximum balance residual `4.6951e-12`, and zero
  limit violation. A separate 30-second M run consumes the same named scenarios
  in four solver-backed recourse calls and 12 spatial nodes; strict Luo and
  integrated Kocuk-Luo statuses are `PASS`, but the row is honestly `PARTIAL /
  wall_time_limit` with tap `(0,)` and `13.8898%` gap. This proves scenario
  plumbing into the real algorithms, not spatial-policy optimality or G4 value.
- No case57/case118 or `20 x 20` OOS workload was launched. The next
  resource-enabled run is the frozen case30 two-PST spatial/OOS command in the
  experiment design. Overall status remains `PARTIAL / NOT READY FOR TRANS`:
  the G4 mathematical and software loop is implemented, while the held-out
  result and multi-scenario G3 scale evidence remain unexecuted.

## 2026-07-16 Plan A: All-Scenario Luo Parallel Recourse

- Confirmed Plan A after auditing the actual bottleneck rather than adding
  another detached module. The implementation previously solved every active
  Luo scenario oracle serially. This was mathematically valid but not a fair
  computational realization of Luo-Mehrotra's experiment: Algorithm 1 solves
  the second-stage problem for every scenario, while the paper reports using
  60 cores for those scenario programs and attributes roughly `76%-96%` of
  wall time to scenario work. The accepted acceleration therefore preserves
  every active scenario and parallelizes only their execution.
- Added a persistent `spawn` process scheduler to `matpower_luo.py`. Requested
  workers are capped by active scenario count, scenarios run in deterministic
  waves under one residual outer deadline, unused wave budget rolls forward,
  and results are restored to declared scenario order before the ambiguity LP
  and BNU/CGLP aggregation. The one-worker path recovers the previous shared
  sequential budget. The same scheduler drives main-loop and optional final
  branching-certificate oracles; pOBBT preprocessing remains under its existing
  separate shared sequential budget.
- Added explicit solver-resource isolation. Each worker receives an ACOPF
  `Threads` value, default one, through both direct B3 AC recovery and the
  fixed-tap Kocuk spatial solver. The process pool is sized to the effective
  scenario width rather than the requested ceiling. Worker exceptions are
  raised and close the pool; they are not silently converted to a valid cut or
  a favorable `PARTIAL` row.
- Added iteration- and run-level resource ledgers: requested/effective workers,
  backend, AC threads per worker, scenario-batch wall, summed oracle work,
  work/wall concurrency ratio, and worker failures. Publication JSON and
  Markdown, the named-case CLI, and the DRO TRAIN/CALIBRATION/TEST driver now
  carry the same resource contract. This is a computational schedule only; it
  changes no PST cost, first-stage selector, AC/SOCP physics, Kocuk tree,
  scenario set, ambiguity set, CGLP row, aggregation, or stopping proof.
- Ran an actual sequential/parallel equivalence gate on case5, taps
  `(-2,0,2)`, two spatial scenarios, full-L1 radius `0.1`, and manifest
  fingerprint
  `8579d45359e78390c8b416e0f9d036136609a7f1a384c4ddb19bb804291aac19`.
  B3 is exactly identical across one-worker sequential and two-worker `spawn`:
  nonzero tap `(-2,)`, LB `14999.88094008029`, UB
  `15005.084630132067`, gap `0.0346795%`, three master iterations, six
  scenario oracles, and three CGLP cuts. Scenario-batch wall is `7.123 s`
  sequential versus `4.552 s` parallel, with concurrency ratio `1.663` in the
  parallel run. The evidence is in
  `pglib_case5_comparators_parallel-a-b3-seq1.json/.md` and
  `pglib_case5_comparators_parallel-a-b3-spawn2.json/.md`.
- Ran the full M path on the same manifest with two workers, seven spatial
  nodes per main oracle, and a required branching certificate. The M row is
  `PASS`: strict Luo and integrated Kocuk-Luo both pass, tap is nonzero
  `(-2,)`, LB is `15005.084596798788`, UB is `15005.084630132067`, gap is
  `2.2215e-7%`, and all eight scenario oracles return in declared order. The
  run records 36 spatial nodes, six certificate nodes, four CGLP cuts including
  one certificate cut, 32 pOBBT cuts, AC balance residual `8.547e-12`, zero
  limit violation, scenario work `128.641 s`, batch wall `65.485 s`, and
  concurrency ratio `1.964`. The evidence is
  `pglib_case5_comparators_parallel-a-m-spawn2-cert.json/.md`.
- The matrix-level status of these algorithm-only gates remains honestly
  `PARTIAL` because B1 was deliberately omitted; they do not establish
  publication-scale G3 superiority, repeated timing, or held-out G4 benefit.
  The final focused scheduler/Luo/publication/DRO regression passes `84` tests
  in `81.182 s`; both experiment CLIs expose the worker/backend/thread
  contract, and Python compilation plus `git diff --check` pass.
  The immediate next experiment is no longer another single-scenario tuning
  run. When compute is available, use this scheduler in the frozen
  multi-scenario case118 bridge and case30 spatial/OOS program, then compare
  solver resources and repeated wall distributions. Overall status remains
  `PARTIAL / NOT READY FOR TRANS`.

## 2026-07-16 Plan A: Fair B2-Luo Stagewise Core Budget

- Closed the remaining timing-fairness defect before launching case118. B2's
  extensive-form Gurobi MISOCP previously had no explicit thread cap and its
  selected-tap multi-scenario AC recovery was serial, while the Luo path had an
  explicit process/thread ledger. A wall-time comparison under those settings
  would not be eligible G3 evidence even if both algorithms were otherwise
  correct.
- Added one comparison-level core budget `C`. For `S` active scenarios, both B2
  AC recovery and Luo scenario batches use `W=min(C,S)` workers and
  `H=floor(C/W)` threads per worker, hence `W H <= C`; B2's serial MISOCP stage
  uses exactly `C` Gurobi threads. The stages do not overlap. Manual Luo
  worker/backend/thread overrides cannot be combined with this derived policy.
  Without a comparison budget, B2 now defaults conservatively to one MISOCP
  thread and one sequential one-thread AC worker.
- Implemented B2 AC recovery with a batch-local persistent `spawn` pool,
  consecutive deterministic waves, one shared total AC wall deadline, unused
  time rollover, and absolute worker deadlines that debit process startup and
  serialization. Results are collected in declared scenario order. Expired
  tasks produce explicit unsolved AC rows, while worker exceptions propagate
  instead of becoming favorable mathematical evidence.
- Extended raw and rendered comparator rows with declared core budget, primary
  solver threads, parallel stage, requested/effective workers, backend,
  threads per worker, batch wall, summed work, work/wall ratio, and worker
  failures. Run configuration separately records the B2 MISOCP cap, B2 AC
  allocation, Luo allocation, and maximum declared concurrent solver threads.
  This is only a solver schedule; PST cost remains zero and no first-stage,
  ambiguity, AC/SOCP, Kocuk, CGLP, or aggregation equation changed.
- Accepted one real low-cost resource-path gate at
  `results/experiments/pglib_case5_comparators_resource-fair-b2-core2-nonzero.json/.md`.
  It uses PGLib v23.07 case5, the on-cycle PST branch `5`, tap domain
  `(-1,0,1)`, zero tap cost, load scenarios `(0.98,1.02)`, nominal
  probabilities `(0.5,0.5)`, full-L1 radius `0.2`, and `C=2`. B2 returns a
  `PASS` method row and nonzero tap `(+1,)`; the MISOCP uses two threads and the
  two selected-tap AC rows use two `spawn` workers with one thread each. Both
  AC calls complete, maximum balance residual is `2.7665e-9`, maximum limit
  violation is zero, and worker failures are zero.
- The accepted gate is not promoted to exactness or algorithmic-benefit
  evidence. Its LB is `15119.587627950166`, robust AC UB is
  `19243.73065405293`, and gap is `21.431099%`; B1 and Luo rows were deliberately
  omitted, so matrix status remains `PARTIAL`. The gate proves that the fair
  B2 resource path is executable with a physically audited nonzero PST tap,
  while the earlier full-M case5 certificate remains the small-case integrated
  Kocuk-Luo closure.
- The affected direct/Luo-resource/publication/CLI regression passes `100`
  tests in `87.129 s`; Python compilation and `git diff --check` also pass.
  The frozen case118 five-scenario G3 bridge now uses
  `--comparison-core-budget 5` instead of incomparable manual settings. No
  case118 or held-out case30 G4 workload was launched during the constrained
  compute window. Overall status remains `PARTIAL / NOT READY FOR TRANS`.

## 2026-07-16 Plan A: Frozen Repeated G3 Suite

- Closed the experiment-design gap between one controlled command and a formal
  algorithmic-benefit decision. `pglib_g3_campaign.py` now freezes one excluded
  warm-up per method, three timed repetitions, a seeded cyclic B2/B3/B4/B5/M
  order, paired medians against M, noninferiority guards, and the strict rule
  that M must improve at least one declared metric against both B3 and B4.
  One positive campaign remains `NOT_COMPLETE_SINGLE_INSTANCE`; the suite
  requires two positive complete instances out of three.
- The artifact gate now compares every result with its frozen protocol, not
  merely with the other repetitions. It checks PGLib case/version, on-cycle PST
  placement, four 13-tap domains, five-scenario distribution and TV radius,
  zero tap cost, exact method budgets, exact derived worker/thread allocation,
  consistent LB/UB/gap, AC residuals, and solver-backed status. Exhaustive-truth
  use or Cartesian tap-vector materialization makes a row ineligible.
- Added an isolated-process campaign runner with immutable plans, tracked input
  hashes including the placement reference, fixed support-library thread pools,
  hard process-group deadlines, stdout/stderr and artifact hashes, external
  wall/RSS measurements, atomic state updates, and conservative resume. A
  failed run is never automatically retried; a failed warm-up blocks all timed
  rows.
- Froze case30, case57, and case118 campaigns in
  `experiments/pglib_g3_suite.json`. Every instance uses four PSTs, 13 taps,
  scenarios `(0.96,0.98,1.00,1.02,1.04)`, probabilities
  `(0.10,0.20,0.40,0.20,0.10)`, full-L1 radius `0.10`, 300-second method
  budgets, and five cores. The three immutable plan fingerprints are
  `df49a87a...`, `f15b1498...`, and `ece993de...`; the suite contains 60 runs,
  of which 45 are timed.
- Added a suite assessor that rejects changed campaign fingerprints, rereads
  raw timed artifacts, verifies immutable execution states and a common
  code/solver environment, recomputes eligibility and paired statistics, and
  emits `PASS`, `FAIL`, or `PARTIAL` without dropping failed or missing
  instances.
  The computation-free suite plan gate and Python compilation pass. The new
  campaign tests pass `15` cases; the combined campaign, named-matrix, and
  publication-structure regression passes `75` tests plus `65` subtests in
  `1.73 s`.
- No case30, case57, case118, or held-out G4 solve was launched. This milestone
  makes the G3 compute campaign executable and decision-complete, but it is not
  empirical G3 evidence. Overall status remains
  `PARTIAL / NOT READY FOR TRANS`; the next substantive work is to execute the
  frozen suite when the compute window is available, then run held-out G4.

## 2026-07-16 Plan A: Formal Kocuk-Luo-PST Proof Contract

- Closed the main remaining theory-presentation gap without launching another
  credibility sidecar. `current_mathematical_model.md` now states one integrated
  zero-cost PST problem, its extended-value AC recourse, full-L1 robust
  objective, and the exact conditions under which an active-scenario
  infeasibility can remove a complete first-stage tap vector.
- Added the proof chain required by the local mainline and the two source
  papers: integral exactness of the factorized perspective selector; global
  validity of `R y + Q x >= s` pOBBT rows by conic weak duality; validity of a
  Kocuk partial-tree leaf union only when the retained frontier covers the root
  box; validity of the selected/complement BNU-CGLP scenario row; validity of a
  fixed-probability Luo aggregate; and monotone global master LB/physical AC UB
  invariants.
- Formalized the finite outer-convergence extension with exact active-scenario
  infeasibility no-goods. Under a globally exact master, globally exact
  selected-point scenario oracles with strong-duality-tight rows, exact
  ambiguity maximization, and zero cut inexactness, a nonterminal iteration
  cannot revisit a feasible tap vector and an infeasible vector is permanently
  excluded. Finiteness of the product-one-hot domain then gives Luo-Mehrotra
  finite termination. The zero-cost center-first second MILP remains on the same
  master lower-bound face and does not change the argument.
- Scoped the inner Kocuk claim correctly. Complete retained leaf coverage gives
  a valid anytime global lower bound at any finite depth. Finite positive-gap
  termination additionally needs exact conic nodes, exhaustive bisection, and
  uniform consistency as box diameters vanish. Exact zero-gap finite
  termination for a continuous spatial tree is not claimed.
- Recorded the numerical distinction that matters for the implementation. Raw
  dual rows subtract the audited primal-dual discrepancy and a safety margin;
  this protects validity but can remove selected-point tightness. Therefore the
  exact finite-termination theorem is conditional, while an actual run is
  globally epsilon-certified only when its independent final master LB and
  physically audited AC UB close the declared gap. Structural
  `strict_luo_status` or `integrated_kocuk_luo_status` alone cannot promote a
  row from `PARTIAL`.
- Added a proof-obligation-to-code table covering the first-stage master,
  factorized perspective recourse, pOBBT generation/injection, Kocuk spatial
  tree, BNU/CGLP, ambiguity aggregation, physical upper bound, exact no-good,
  and final status. The experiment design now imposes the same three-way scope
  gate: structural connection, oracle completeness, and global numerical
  certificate.
- Tightened the active oracle gate discovered by the proof audit. Complete box
  coverage alone is no longer enough to enter CGLP: every frontier leaf must be
  either solver-dual-backed or solver-certified infeasible, and the three counts
  must reconstruct the complete frontier. The Luo result and publication JSON
  now expose total, dual-backed, infeasible, and missing-dual leaf counts. A
  regression constructs a formally complete two-leaf cover with one missing
  dual and confirms that no scenario CGLP row is generated.
- Added the corresponding pre-insertion CGLP gate. A candidate row is discarded
  before it can alter the master unless its dual-leaf-plus-complement region and
  certificate identities/counts align, every numerical field and multiplier
  residual passes, and its selected-point value is no greater than the oracle
  lower bound. Regressions cover residual, identity, non-finite multiplier,
  objective-mismatch, and lower-bound violations.
- No publication experiment or G3/G4 campaign was run. One broad regression
  invocation entered an existing full-M solver test and was interrupted to
  honor the compute constraint; the targeted lightweight suite and one existing
  small solver-backed B3 path passed. In total, `65` targeted tests pass: `19`
  Luo light/mock tests, `9` wall-budget/oracle-gate tests, `12` Luo budget and
  scheduler tests, the real two-scenario B3 test, and `24`
  publication/G3/theory-closure tests. Python compilation and `git diff --check`
  also pass. The frozen 300-second G3 campaigns remain
  anytime performance comparisons rather than convergence evidence. Overall
  status remains `PARTIAL / NOT READY FOR TRANS`; the next empirical work is
  still the frozen repeated G3 suite followed by held-out G4 when compute is
  available.

## 2026-07-16 Plan A: Claim-Aligned G3 Direct-And-Spatial Gate

- Corrected a decision-rule mismatch before spending the frozen G3 compute
  budget. The paper-level decomposition claim compares M with the direct
  finite-disjunction B2 formulation, but the previous instance conclusion
  required positive pairs only against B3 and B4. It also omitted root-only B5,
  the comparator that isolates the value of spatial branching. It could
  therefore have labeled an instance `POSITIVE` while either the direct model
  or the no-spatial-branching ablation remained faster and tighter.
- Every formal campaign now freezes `(B2,B3,B4,B5)` as required comparators. M
  must have at least one admissible positive paired metric against each
  comparator before the instance is positive. Gap and complete method wall are
  admissible against B2; scenario-oracle calls are not, because no equivalent
  oracle-call work unit exists for an extensive-form MISOCP. B3-B5 retain gap,
  wall, and oracle metrics with the existing noninferiority guards.
- The suite decision rule is now
  `claim_aligned_strict_positive_instance_majority`, and the output suite ID is
  suffixed `claim-gated` so it cannot be confused with the superseded analysis
  contract. The refreshed case30/case57/case118 plan fingerprints are
  `57a41c31...`, `b93dc0be...`, and `a32887e0...`; execution remains the same
  60-run, 45-timed-run, five-core protocol.
- Added a counterexample regression in which M beats B3 and B4, B2 has better
  gap and wall, and B2 is assigned 100 descriptive oracle calls. The B2 oracle
  difference is ignored for the claim and the instance is correctly
  `NEGATIVE`. A second counterexample makes M beat B2/B3/B4 but lose to B5 and
  likewise requires `NEGATIVE`. The computation-free suite plan, all `17` G3
  campaign tests, and `8` theory-closure tests pass; compilation and
  `git diff --check` also pass.
  No publication solve was launched. Overall status remains
  `PARTIAL / NOT READY FOR TRANS` pending execution of the corrected G3 suite
  and held-out G4.

## 2026-07-16 Plan A: Solver-Certified Nonzero-PST G4 Gate

- Closed two G4 false-positive paths before any publication OOS workload was
  launched. A finite, physically audited fixed-tap AC incumbent was previously
  allowed into calibration cost caps and held-out CVaR even when the nonconvex
  ACOPF stopped with an unaudited or open global gap. In addition, statistically
  favorable DRO rows could receive top-level `PASS` with an all-zero selected
  PST vector, which does not verify the required PST physics.
- OOS rows now separate physical feasibility from operating-cost
  certification. A feasible cost is admissible only for solver `OPTIMAL`, or
  when a finite global lower bound makes both the solver-reported and
  independently reconstructed gaps no larger than the declared OOS AC
  tolerance. Uncertified feasible costs remain visible as physical incumbents
  but are excluded from mean/VaR/CVaR and make the evaluation `PARTIAL`.
- Every deterministic, radius-zero SAA, and positive-radius training policy
  must now have an AC incumbent and simultaneous solver, strict-Luo, and
  integrated-Kocuk-Luo `PASS` status before calibration starts. An incomplete
  calibration AC contract stops before opening TEST solves. The selected
  positive-radius policy can close G4 only if at least one PST tap component is
  nonzero; otherwise even two favorable paired tests remain `PARTIAL` with
  `selected_dro_tap_is_zero`.
- Raw OOS rows and summaries now record global lower bounds, relative gaps,
  per-row cost certification, certified/uncertified counts, and a split-level
  certification gate. The G4 CLI exposes the frozen
  `--oos-ac-relative-gap-tolerance`, default `1e-6`, and rendered reports expose
  both cost-certification and nonzero-tap decisions.
- Added direct counterexamples for a physically feasible `10%`-gap time-limit
  incumbent and for a zero-tap DRO policy that statistically beats both SAA and
  deterministic baselines. Both are rejected from G4 `PASS`; the former also
  proves that no TEST call is spent after incomplete calibration. The focused
  OOS/DRO/CLI/uncertainty/theory regression passes `28` tests; Python
  compilation and `git diff --check` pass. No AC, G3, or G4 solver workload was
  launched. Overall status remains `PARTIAL / NOT READY FOR TRANS` pending the
  corrected repeated G3 suite and frozen held-out G4 execution.

## 2026-07-16 Plan A: Resource-Controlled OOS AC Scheduler

- Removed the main avoidable G4 runtime bottleneck without launching the
  publication workload. Under the frozen default split, calibration alone
  evaluates four radius policies on `20 x 20` scenarios, and TEST evaluates up
  to three policies on another `20 x 20` scenarios: up to `2,800` independent
  fixed-tap nonconvex ACOPFs. The previous implementation solved every row
  serially even though the rows are independent conditional on the fixed taps.
- Added a dedicated OOS batch executor. Requests are frozen in
  `(batch, scenario, policy)` order, run in consecutive waves through a
  batch-persistent `spawn` process pool, and restored to that order before any
  radius decision or paired statistic. The sequential one-worker path remains
  the reference. A worker exception propagates and aborts the evaluation rather
  than being converted into a missing or favorable row.
- Added an independent OOS resource contract with requested/effective workers,
  backend, and Gurobi threads per worker. The maximum declared concurrent OOS
  solver threads are `W_OOS H_OOS`; training and OOS stages do not overlap. Each
  worker receives `MatpowerACOPFSolveOptions(threads=H_OOS)`. Raw calibration
  and TEST records now include split wall time, summed AC work, work/wall
  concurrency ratio, and worker-failure count.
- The G4 CLI now exposes `--oos-parallel-workers`,
  `--oos-parallel-backend`, and
  `--oos-ac-solver-threads-per-worker`; the publication command declares four
  one-thread workers. Top-level JSON retains the requested resource contract
  even if a training or calibration gate terminates before TEST.
- Scheduler regressions force out-of-order completion and verify that raw OOS
  rows remain ordered, validate the three-thread worker solve option, prove
  worker exceptions propagate, and reject an invalid multiworker-sequential
  contract before any training solve. The focused OOS/DRO/CLI/uncertainty/theory
  suite passes `32` tests; Python compilation, CLI parsing, and
  `git diff --check` pass. No AC, G3, or G4 solver workload was launched, so no
  empirical speedup is claimed. Overall status remains
  `PARTIAL / NOT READY FOR TRANS`; the next protocol task is freezing the G4
  plan and then executing G3/G4 when resources are available.

## 2026-07-16 Plan A: Registered And Audited G4 Protocol

- Replaced the mutable documented G4 shell command with a registered formal
  protocol. `experiments/pglib_case30_g4_registration.json` binds protocol
  `g4-case30-pst2-tap3-tv4-split20x20-core4` to plan fingerprint
  `94c8dbfcefac2c0febdfe78e8178deb3182eda09ed1e092a80bb59aafc015b99`.
  The spec freezes PGLib v23.07 case30, two zero-cost PSTs on cycle branches
  `(0,17)`, endpoints `(1,2)/(12,15)`, tap domain `(-1,0,1)`, placement input
  SHA-256 `4b757527...0af135`, four radii, all split seeds, generator parameters,
  solver budgets, `CVaR_0.95`, paired `95%` confidence, and the nonzero-PST
  dual-baseline decision rule.
- The deterministic plan regenerates and hashes all inputs before a solve. It
  fixes `20` TRAIN samples, `20 x 20` CALIBRATION samples, and `20 x 20` TEST
  samples with `820` unique, split-disjoint factor rows. The training manifest
  fingerprint is `a044c2e3...5a380f`; the complete scenario payload fingerprint
  is `a9f17aab...64827e`. Calibration contains `1600` fixed-tap AC requests and
  TEST contains `800-1200`, for at most `2800` OOS ACOPFs.
- Both training and OOS stages declare four one-thread spawn workers under one
  four-core ceiling. Each of the five deterministic/SAA/DRO training policies
  must return solver, strict-Luo, and integrated-Kocuk-Luo `PASS`, and the formal
  run requires the solver-backed spatial branching certificate. The sum of
  declared solver wall limits is `51000 s`; an independent process-group timeout
  is fixed at `64800 s`.
- Added `experiments/run_pglib_g4_protocol.py`. `--plan-only` reconstructs the
  complete plan and writes nothing. The execution path requires every formal
  input to be Git tracked, a clean tracked worktree, and sufficient CPUs,
  refuses output collisions, enforces a hard timeout, records
  git/environment/input hashes and peak memory, and stamps the protocol ID and
  fingerprint into raw results and the scenario manifest.
  CVaR and held-out confidence levels are now explicit CLI/result fields rather
  than unrecorded defaults.
- Added a post-run eligibility audit for exact case/PST/tap/cost identity,
  registration and manifest fingerprints, all training policies and branching
  evidence, OOS resources and cost certification, calibrated-radius ledger,
  selected-policy/tap consistency, nonzero physical action, and both held-out
  confidence rows. Counterexamples reject fingerprint drift, `90%` substituted
  confidence, an all-zero selected PST, and a top-level `PASS` that hides a
  partial training solve. A mocked registered execution verifies the terminal
  ledger without invoking a solver.
- The focused G4/OOS/uncertainty/Luo-budget/theory suite passes `62` lightweight
  tests. Python compilation, registered plan-only reconstruction, and
  `git diff --check` pass. No AC, SOCP, G3, or G4 solver workload was launched.
  This milestone closes pre-registration and execution/audit plumbing only; it
  is not empirical G4 evidence. Overall status remains
  `PARTIAL / NOT READY FOR TRANS`, with the corrected repeated G3 suite and then
  this exact held-out G4 fingerprint still awaiting a compute window.

## 2026-07-16 Plan A: Cross-Instance G4 Claim Gate

- Replaced the single-case G4 evidence target with a frozen case5/case14/case30
  suite so that one favorable case30 result cannot be presented as a
  cross-instance DRO claim. Case5 uses two zero-cost PSTs on cycle branches
  `(5,2)` with three taps, case14 uses one on branch `(1)` with seven taps, and
  case30 retains two on `(0,17)` with three taps.
- Added a narrow placement-reference firewall for the existing complete case5
  and case14 comparator artifacts. The formal G4 builder may consume only case
  identity, eligible branches, sorted zero-tap loading scores, selected
  branches, and exactly one truth-independent zero-tap B0 row. B0 must be
  zero-cost, physically audited, and globally closed to relative gap `1e-6`.
  B1/truth fields are not used for placement; mutation tests show arbitrary B1
  and truth values cannot change the selected branches. The prior audited
  PARTIAL-pilot path remains unchanged for case30.
- Registered case5 plan fingerprint `d72ab1d0...03e94e` and case14 fingerprint
  `89b2f28f...b35444`; case30 remains `94c8dbfc...15b99`. All three plans share
  one statistical, solver, and resource contract. Each freezes `820` disjoint
  TRAIN/CALIBRATION/TEST factor rows and at most `2800` OOS AC requests under a
  required spatial-branching certificate and four-core ceiling.
- Added suite fingerprint `f7c5f27d...0b2bd2f`, covering `2460` unique factor
  rows, at most `8400` OOS AC requests, and `153000 s` of serial declared solver
  wall. Suite `PASS` requires all three artifacts complete and eligible, a
  strict two-of-three positive majority, and a positive case30 anchor. Two
  positive small cases with negative case30 return `NO_DRO_BENEFIT`; any
  missing, partial, ineligible, or fingerprint-drifted protocol returns
  `PARTIAL`.
- Added the computation-light suite planner/auditor and CLI. Counterexamples
  cover the anchor rule, missing evidence, partial evidence, failed artifact
  audits, plan drift, duplicate/unknown protocols, and a changed common
  statistical contract. The focused placement/G4/OOS/uncertainty/theory
  regression passes `78` tests, all three registered protocol plans and the
  suite plan reconstruct successfully, and Python compilation passes. No AC,
  SOCP, G3, or G4 solver workload was launched. This milestone freezes the
  cross-instance claim protocol only; overall status remains
  `PARTIAL / NOT READY FOR TRANS` until the registered G3 and all three G4 runs
  are executed and audited.

## 2026-07-16 Plan A: Power-Calibrated G4 Protocol V2

- Audited the frozen held-out sample size before spending solver time. Under the
  exact two-sided `95%` paired upper-confidence-bound rule, a true standardized
  paired improvement `d_z=-0.5` has noncentral-t detection probability only
  `0.5644828967` with `20` TEST batches. The prior protocol could therefore
  turn a real moderate benefit into an expensive inconclusive result.
- Promoted the protocol to `g4_solver_certified_v2` and made design power an
  executable invariant. Every formal plan now records effect target `|d_z|=0.5`,
  computed constituent-test power, and minimum power `0.8`; a configuration
  below that floor is rejected before scenario construction or any solve.
  Thirty-six TEST batches give power `0.8306650802`. This is explicitly a
  constituent-comparison planning calculation, not a guarantee for both
  baselines, the suite conjunction, or publication acceptance.
- TRAIN remains `20` scenarios and CALIBRATION remains `20 x 20`; only the
  untouched held-out TEST split expands to `36 x 20`. Each case now freezes
  `1140` disjoint factor rows, `1440-2160` TEST AC requests, at most `3760` OOS
  requests, a `65400 s` declared solver-wall bound, and a `72000 s` hard process
  timeout. The three-case suite totals are `3420` factor rows, at most `11280`
  OOS requests, and `196200 s` serial declared solver wall.
- Because no G4 execution had started, the underpowered V1 registrations were
  superseded without discarding empirical evidence. V2 fingerprints are
  `3faac22e...f2dda` for case5, `307bf3c9...d2e23` for case14, and
  `8f2db211...d8308b` for case30. The cross-instance suite fingerprint is
  `621d4543...3593b3`; its complete-evidence, strict-majority, and case30-anchor
  decision rule is unchanged.
- The formal protocol/suite/default-CLI regression passes `18` tests after the
  change, and the broader placement/G4/OOS/uncertainty/theory regression passes
  `78`. Coverage includes direct rejection of the old `20`-batch configuration
  and exact plan/resource reconstruction. No AC, SOCP, G3, or G4 solver
  workload was launched. Overall status remains
  `PARTIAL / NOT READY FOR TRANS`; the next implementation risk to remove
  before the compute window is loss of a long G4 run after process interruption.

## 2026-07-16 Plan A: Resumable Formal G4 Protocol V3

- Removed the remaining long-run persistence blocker without changing any
  mathematical or statistical knob. `MatpowerDROExperimentCheckpoint` now
  accepts only the exact solver-certified prefix of deterministic/SAA/DRO
  training policies. The CALIBRATION and TEST layers checkpoint only complete
  ordered `(batch, scenario, policy)` prefixes. TEST cannot exist before full
  training and CALIBRATION, and radius selection is recomputed from the frozen
  CALIBRATION rows rather than loaded as a trusted decision.
- A resumed OOS evaluation validates case/split/factor hashes, policy and tap
  identity, AC tolerances, worker/thread contract, row outcomes, and cost-gap
  certification before skipping any call. Cumulative accepted wall/work/failure
  counters are preserved. Tests show an interrupted three-batch run executes
  only the remaining AC calls and is identical to a fresh run in ordered rows,
  batch metrics, policy summaries, radius choice, and held-out assessments.
- Added atomic `pglib_g4_checkpoint_v1` envelopes bound to protocol ID and plan
  fingerprint, including a payload SHA-256. The formal runner now records a
  sealed checkpoint-file SHA-256 after every attempt, uses independent
  `attempt-NNN` logs, and permits `--resume` only under the exact frozen plan,
  Git/input hashes, Python/platform/core environment, and checkpoint path/hash.
  A timeout remains `PARTIAL`; no retry is automatic. Complete final artifacts
  can be audited without rerunning if the parent process stopped after output.
- The accepted restart unit is one training policy or one complete OOS batch.
  Under the frozen four-worker budgets, an interruption can lose at most the
  current `1800 s` training policy, a `1200 s` CALIBRATION batch, or a `900 s`
  TEST batch. Discarded process time remains visible in the attempt ledger and
  is not folded into the accepted-solve timing as if it never occurred.
- Promoted the still-unexecuted protocol to `g4_solver_certified_v3`, with the
  checkpoint version itself inside the plan fingerprint. The registered
  fingerprints are `1393cc06...30e44` for case5,
  `97d416b1...fbd64` for case14, and `fe709006...b6d9a` for case30; the suite
  fingerprint is `db480a53...f79d5f`. Sample sizes, power `0.8306650802`, solver
  limits, placements, zero tap cost, and the case30 anchor/majority rule are
  unchanged from V2.
- The expanded checkpoint, G4 protocol/suite, DRO/OOS, uncertainty, placement,
  Luo-budget, and theory-mainline regression passes `102` lightweight tests,
  including interruption/resume equivalence, no duplicate solver calls,
  plan/environment drift rejection, payload tampering, sealed-file tampering,
  and incomplete-checkpoint artifact rejection. All three registered plans and
  the suite reconstruct exactly; Python compilation passes. No AC, SOCP, G3,
  or G4 solver workload was launched. This closes the
  resumable execution mechanism, not empirical G4 evidence; overall status
  remains `PARTIAL / NOT READY FOR TRANS` until the registered G3 and all three
  formal G4 computations are executed and independently audited.

## 2026-07-16 Plan A: Root-First Same-Tree M Schedule

- Audited the negative case57/case118 pilots before launching the 60-run G3
  suite. B5 and M share the strengthened root relaxation, but the old M call
  spent the entire remaining Luo wall budget on one selected tap's spatial
  tree. B5 could return its root cut and open another master iteration, while M
  often returned the same root bound after fewer master iterations. Repetition
  cannot remove this structural disadvantage.
- Implemented the root-first schedule without changing the optimization model.
  Every M oracle stores the already solved AC/root state, exports a
  B5-equivalent root BNU/CGLP cut, and then continues that exact Kocuk tree. It
  does not restart the root and does not execute B5 inside M. A certified child
  partition adds a second spatial-refinement CGLP cut; an expired continuation
  leaves the root cut valid and the root-box coverage intact.
- Froze `spatial_continuation_wall_fraction=0.25`: after the root phase, only
  one quarter of the remaining oracle wall is available to the continued tree,
  while three quarters return to the Luo master. New result fields separate
  root/refinement cuts, root snapshots, root/branch solver work, and continuation
  exits. Formal G3 M rows are ineligible unless they contain a root cut, a real
  child branch, and a refinement cut.
- Refreshed the still-unexecuted G3 plans. Their fingerprints are
  `02c7bf8f...914840` for case30, `a789f25b...4eb59a` for case57, and
  `e6680a53...ac80b9` for case118. The cases, taps, scenarios, ambiguity set,
  zero PST cost, five-core/300-second budgets, comparators, repetitions, and
  positive-result decision rule are unchanged.
- Structural tests prove that the root solve is called once, its child budget
  is capped from post-root remaining wall, a timed-out child transaction keeps
  the parent partition, and one M oracle installs distinct root and spatial
  CGLP rows. Four real solver-backed B5/M case5 gates pass in `274.12 s`, and
  the real M row records both cut families and child branching. The combined
  Luo-budget, wall-budget, G3, publication, named-matrix, and theory regression
  passes `113` tests plus `116` subtests in `84.19 s`; compilation, exact suite
  reconstruction, and diff checks pass. No formal G3 result is claimed yet.
  The next action is a bounded real B5/M pilot; the full suite starts only if
  that pilot shows the intended root-throughput/refinement behavior.

## 2026-07-16 Plan A: Case30 No-Go Pilot And Scenario Preparation Acceleration

- Executed exactly one bounded case30 B5/M discrimination pair under the
  frozen five-scenario, five-core, zero-cost, `300 s` settings. Both rows were
  `PARTIAL` at the wall limit with the same LB `4203.7950255`, no finite UB,
  one master iteration, and ten scenario calls. M recorded ten root snapshots
  and two continuation-budget exits, but zero root-first CGLP cuts, zero
  branching oracles, and zero refinement cuts. The predeclared go gate failed,
  so the 60-run formal G3 suite was not launched.
- The artifact timing isolated the dominant bottleneck: M spent only
  `77.774 s` of batch wall in fixed-tap oracles, while five independent
  perspective-root/pOBBT contexts were built serially inside the same method
  wall. Most of the budget was therefore gone before the second selected tap
  could return a complete root cut. Increasing the campaign size or repeating
  this schedule would only replicate the failure.
- Parallelized scenario-local perspective-root and pOBBT preparation on the
  existing persistent spawn pool. Results are restored to declared scenario
  order, pOBBT retains one shared wave deadline, and the same declared worker
  and thread ceiling applies. Parent master, ambiguity, and CGLP work remains
  serial. No variable, constraint, cut, aggregation rule, or stopping
  certificate changed. Publication rows and the G3 auditor now name the full
  parallel stage explicitly.
- The focused Luo-budget, publication, G3, and spawn regression passes `69`
  tests plus `55` subtests. A solver-backed case5 two-scenario M smoke then
  returned a `PASS` M row with strict-Luo/integrated-Kocuk-Luo `PASS`, nonzero
  tap `(-2)`, three root-first cuts, six branching oracles, two refinement
  cuts, and no worker failure. Its top-level matrix remains `PARTIAL` because
  it is a single-method smoke, not publication evidence.
- Repeated only the bounded case30 B5/M pair after committing that scheduler.
  B5/M again stopped at `300.803/301.706 s` with the same LB and no UB. M did
  progress from zero to two branching oracles, but still emitted zero root and
  refinement cuts, so the formal go gate again failed and no campaign run was
  started. This second no-go artifact is retained; a third identical run would
  be blind repetition.
- The second row exposed a stricter implementation defect than preprocessing:
  all B5 leaves were dual-backed or solver-certified infeasible with zero
  missing leaves, but the Luo loop discarded their valid CGLP bundle whenever
  AC recovery lacked a finite incumbent. Lower-cut insertion is now independent
  of incumbent availability. A complete Kocuk frontier updates the master LB;
  a physically audited AC point independently updates the UB.
- Reordered each fixed-tap oracle to solve the strengthened Kocuk root first.
  A certified infeasible root now skips AC and supplies exact infeasibility.
  Otherwise its `(P_g,Q_g,v^2,theta)` solution is converted to a polar Gurobi
  warm start; AC recovery is feasibility-focused and stops after its first
  audited feasible point. This does not treat the point as globally optimal:
  it is only a valid incumbent UB, while Kocuk/CGLP supplies the LB.
- The new cut/UB separation, root-before-AC order, warm-start propagation,
  solution-limit status, and infeasible-root shortcut have focused unit
  coverage. Two real solver-backed case5 B5/M closure tests pass in `63.82 s`,
  including M root and refinement cuts with genuine branching. The broader
  AC/Kocuk/Luo/G3/publication/theory regression passes `171` tests plus `151`
  subtests. A final two-scenario spawn gate returns an M `PASS` row in
  `66.223 s`: nonzero tap `(-2)`, LB/UB gap `2.22e-7%`, three root cuts, six
  branching oracles, two refinement cuts, strict/integrated status `PASS`, AC
  balance residual `8.55e-12`, zero limit violation, and zero worker failure.
  The containing matrix remains `PARTIAL` because it intentionally contains
  only M and is not a publication comparator block.
- Overall status remains `PARTIAL / NOT READY FOR TRANS`. The next compute
  decision is not another unchanged case30 run. The corrected path must first
  pass the full lightweight regression and a bounded solver-backed gate. Only
  then may one newly fingerprinted case30 discrimination pair be considered;
  the registered G3 campaign still requires the original positive gate.

## 2026-07-16 Plan A: Declared Zero-Tap BNU Initialization

- Ran one deliberately M-only case30 diagnostic after the lower-cut/AC
  decoupling and root-to-AC warm start. It stopped `PARTIAL` at `300.876 s`
  with LB `4203.795025518763`, no finite UB, two master iterations, three
  evaluated tap vectors, 15 scenario calls, two exact no-goods, 15 root
  snapshots, two branching oracles, and four continuation-budget exits. Six
  leaves were dual-backed, seven were certified infeasible, five remained
  without dual rows, and no CGLP row was complete. The formal gate failed, so
  B5 and the 60-run G3 suite were not launched.
- The trace identifies an ordering problem rather than a reason to repeat the
  same workload: two master-selected vectors were globally infeasible, leaving
  the third vector too little wall for AC recovery. The case30 placement pilot
  already records a physically audited feasible all-zero AC point with zero
  direct PST cost. A single all-zero recourse evaluation is therefore a
  predeclared, evidence-based incumbent attempt rather than a blind search.
- Added an optional initial tap to the exact Luo loop. It is evaluated once
  before master selection through the same multi-scenario Kocuk root, spatial
  continuation, AC recovery, BNU/CGLP, and ambiguity aggregation. Valid lower
  cuts do not depend on AC recovery; an AC-feasible point only updates the UB;
  a globally infeasible point only adds an exact no-good. All later points are
  factorized-master selections, so the path does not enumerate the Cartesian
  tap domain and still charges exactly zero first-stage tap cost.
- Formal G3 now freezes `zero_tap_then_master`. The unexecuted plan
  fingerprints are `512404a2...db876` (case30),
  `0c290abc...b7d732` (case57), and `dcf215e2...b860b` (case118). Status remains
  `PARTIAL / NOT READY FOR TRANS`; implementation regression and one bounded
  post-change M gate must pass before any B5 pair or formal campaign begins.
- The implementation/protocol regression passes `114` tests plus `100`
  subtests, compilation succeeds, and all three G3 plans reconstruct from the
  refreshed suite. A separate 60-second B0 feasibility gate used the exact
  case30 five-scenario distribution and returned five physical `PASS` points.
  Its robust zero-tap UB is `8266.047715049295`, maximum balance residual is
  `9.290e-13`, and maximum limit violation is zero. The one-row matrix remains
  `PARTIAL` by design, but this direct feasibility evidence makes one bounded
  M-only post-change run a justified next experiment rather than a blind retry.
- The authorized M-only run recovered robust zero-tap UB
  `8266.047715049306` with balance residual `6.722e-13` and zero violation. It
  also produced two root-first CGLP rows, one spatial-refinement row, six
  branching oracles, 14 dual-backed and 15 certified-infeasible leaves, zero
  missing-dual leaves, and strict/integrated Kocuk-Luo `PASS`. The structural
  fixes therefore worked. The row still ended `PARTIAL` at `301.234 s`: LB
  remained `4203.795025518763`, gap was `49.1438%`, and the incumbent stayed at
  the all-zero tap. The declared nonzero/gap gate failed, so B5 and G3 were not
  started.
- Inspection of the accepted master rows isolated the remaining performance
  defect. The selected/complement BNU construction is valid and finite, but on
  every unvisited product-one-hot point it reverts to the global floor. With
  four 13-tap PSTs this behaves like pointwise progress over 28,561 vectors.
  Repetition or a larger node budget cannot fix that master geometry.
- Added a solver-backed global strengthening path under focused regression.
  Every evaluated vector may now anchor one factorized-perspective recourse
  solve per scenario with the retained global pOBBT rows. The link and pOBBT
  dual gradient gives an affine all-domain lower row, which is ambiguity-
  aggregated and installed alongside the exact Kocuk BNU/CGLP rows. No other
  tap vector is materialized or evaluated. This implementation is not yet
  frozen into formal G3; it must first retain the nonzero case5 closure and
  demonstrate actual LB movement in a bounded gate.

## 2026-07-16 Plan A: Perspective-Complement CGLP Gate

- The selected-perspective implementation retained the real two-scenario
  case5 closure: the M row passed at nonzero tap `(-2)`, with LB
  `15005.084596798788`, UB `15005.084630132067`, relative gap
  `2.2215e-7%`, six selected-perspective oracle rows, three aggregated rows,
  root and refinement CGLP cuts, audited AC residual `8.55e-12`, and zero limit
  violation. This established correctness and small-case usefulness before any
  larger retry.
- Exactly one five-scenario case30 M gate was then run for `300 s`. It retained
  finite robust zero-tap UB `8266.047715049306`, strict/integrated `PASS`, 51
  Kocuk nodes, three CGLP rows, and six selected-perspective oracle rows, but
  only one complete selected-perspective aggregation. The LB remained exactly
  `4203.795025518763`, the incumbent remained all-zero, and the gap remained
  `49.1438%`. The nonzero/LB-movement gate failed, so B5 and formal G3 were not
  launched.
- The failure is scheduling and master geometry, not an invitation to extend
  the wall limit. Perspective rows were attempted after each spatial tree, so
  later scenarios exhausted their oracle budget before a complete ambiguity
  bundle existed. Moreover, the Kocuk BNU/CGLP complement still used only the
  scalar network floor, discarding the global surface already certified by the
  perspective dual.
- The next bounded implementation now solves the selected-anchor perspective
  SOCP before the Kocuk tree and debits it from the same oracle budget. A valid
  selected-perspective affine row replaces the scalar floor on the unvisited
  product-simplex region inside the scenario CGLP; the scalar floor remains the
  fallback. Thus each accepted CGLP lifts the selected Kocuk leaf constants
  over a global solver-backed complement without enumerating any unvisited tap
  vector. The focused CGLP test proves strict improvement on every unvisited
  pure point of a three-tap domain, and the Luo/CGLP regression passes `39`
  tests plus `76` subtests in `508.94 s`; the wall-budget regression passes all
  `9` tests. A small solver-backed gate must pass before one final bounded
  case30 LB-movement diagnostic is eligible.
- The small gate retained nonzero case5 closure, but the one permitted case30
  diagnostic again failed the declared gate. It completed 11 of 15 selected-
  perspective scenario rows and two full ambiguity bundles, while strict and
  integrated Kocuk-Luo remained `PASS`; nevertheless the LB stayed exactly
  `4203.795025518763`, the incumbent stayed all-zero, and the gap stayed
  `49.1438%`. B5 and G3 were therefore not started. This rules out longer Kocuk
  trees as the next action: with four PST blocks, a selected-point affine lift
  can still fall below the global floor at vectors that differ in several
  coordinates.
- Added a disabled-by-default, budgeted perspective master prepass. After the
  declared initial full oracle, it repeatedly solves only the globally valid
  factorized perspective+pOBBT recourse at the current master vector, adds a
  complete ambiguity-aggregated dual row, and re-solves the same factorized
  master. It neither lists the Cartesian domain nor labels a prepass anchor as
  an AC/Kocuk evaluation. A round cap and a fraction of the remaining outer
  wall reserve bound its cost; incomplete bundles stop the prepass. The final
  selected vector still receives the complete Kocuk spatial/AC/Luo oracle.
  Focused tests prove that a prepass row moves the master before the expensive
  oracle, preserve all existing wall-budget behavior, and expose every extra
  conic call in publication work/cut ledgers. It remains experimental until a
  nonzero strict case5 gate and a bounded case30 LB gate pass.
- The solver-backed prepass case5 gate passed: nonzero tap `(-2)`, strict and
  integrated status `PASS`, LB/UB gap `2.2215e-7%`, AC balance residual
  `8.55e-12`, zero limit violation, two complete prepass bundles, and `42.55 s`
  total wall. This authorized one case30 discrimination run, not a campaign.
- The case30 run completed all six prepass rounds: 30 scenario perspective
  rows, six ambiguity-aggregated prepass rows, two selected-perspective master
  rows, two CGLP rows, 50 charged scenario calls, and strict/integrated `PASS`.
  Nevertheless its LB was `4203.7950254764`, numerically identical to the
  `4203.795025518763` global floor; the incumbent remained `(0,0,0,0)` and the
  gap remained `49.1438%`. This rejects the cut-throughput hypothesis. B5 and
  formal G3 remain blocked, and no longer wall or larger prepass is eligible.
- The next implementation problem is structural: the globally valid
  factorized-perspective affine underestimators collectively remain below the
  scalar floor at some multi-PST combinations. Progress now requires a stronger
  globally valid parametric second-stage/node relaxation or an equivalent
  master representation that preserves cross-device information. Repeating
  Kocuk trees, adding perspective anchors, or scaling the benchmark cannot
  address that lower-envelope defect.

## 2026-07-16 Exact Continuous-Perspective No-Go Gate

- Added a solver-backed diagnostic that keeps the complete five-scenario
  factorized perspective SOCP in one model while relaxing only the 52 PST
  selectors to their four product-simplex blocks. The same TV ambiguity
  epigraph is solved by CLARABEL, and the reported floor is reconstructed from
  constraint duals rather than trusted from the primal objective alone.
  Focused case5 tests cover every one of the nine pure two-PST vectors and also
  validate a fixed-local-tap conditional floor against all matching pure
  vectors.
- The bounded case30 diagnostic solved in `4.93 s`: primal
  `3752.9272297482685`, dual `3752.927226196181`, certified floor
  `3752.9272226340936`, and primal-dual gap `3.5521e-6`. This is
  `450.86780284230645` below the existing M lower bound
  `4203.7950254764`, a `10.7253%` regression relative to that bound.
- This is a decisive negative gate, not a reason to spend more. The 52
  single-selector conditional solves, another 300-second case30 run, B5, and
  G3 were not launched. The continuous extensive perspective relaxation loses
  too much cross-device strength at fractional selectors. The next eligible
  work is the theory-required all-`y` affine dualization of each Kocuk spatial
  leaf, with complete-recourse treatment for leaves infeasible at the current
  tap; pointwise anchor throughput remains ineligible.

## 2026-07-16 All-y Spatial-Leaf Parametric Closure

- Implemented the missing theory object `R_v(y)` for every Kocuk terminal
  spatial box. The leaf model keeps factorized PST copies, constant partition
  bounds, EC/AT, retained cycle rows, and global pOBBT rows. A nonnegative,
  penalized artificial violation variable softens the conic recourse rows, so
  a finite dual exists even when that leaf is infeasible at the incumbent tap.
  Any physical leaf solution remains feasible with zero artificial violation,
  which makes every extracted affine row globally valid for all PST vectors.
- Fixed-incumbent OBBT bounds are intentionally not copied into the all-`y`
  model. They remain legitimate Kocuk search accelerators but are not globally
  parametric. The implementation reports their selected-point closure
  difference rather than silently treating them as valid master coefficients.
- A real two-PST case5 tree produced eight terminal leaves, including two
  incumbent-infeasible leaves. All eight received solver-backed rows; the leaf
  CGLP closed the selected spatial lower bound within `3.33e-5`, its maximum
  certificate residual was `5.96e-8`, and exhaustive audit over all nine pure
  tap vectors confirmed that the CGLP row never exceeded the corresponding
  union-of-leaf Kocuk lower bound (tolerance `5e-4`).
- The complete bundle is now threaded through the actual Luo outer loop and
  publication accounting. A one-iteration integration gate installed one
  eight-leaf parametric CGLP with certificate residual `7.08e-10`; strict Luo
  and integrated Kocuk-Luo both reported `PASS`. Solver calls, artificial
  leaves, softened dual rows, failures, timeouts, and wall work are explicit in
  result and comparator ledgers. This proves the structural bridge, not the
  publication-scale result: a nonzero cost-free case5 closure gate is next,
  and case30 remains blocked until that gate passes.

## 2026-07-16 Formal Case5 Leaf-Parametric Gate Remains Partial

- The first two-scenario, cost-free, nonzero case5 formal run selected tap
  `(-2)`, closed LB/UB to `2.2215e-7%`, passed strict Luo and integrated
  Kocuk-Luo, and installed two all-leaf parametric master cuts. It nevertheless
  remained `PARTIAL`: among 42 attempted leaf dualizations, one certificate
  failed the absolute `1e-4` dual-gap audit. Fourteen accepted leaves used
  artificial complete recourse. Wall time was `137.46 s`.
- The cut already subtracts the full measured primal-dual gap. The audit was
  therefore corrected to accept each leaf independently when either its
  absolute gap is at most `1e-4` or its scale-normalized gap is at most `1e-9`;
  taking separate maxima before the logical OR was explicitly rejected. Seven
  all-leaf closure tests, 19 perspective tests, 37 publication-structure tests,
  and 30 matrix-entry tests passed after this change.
- The identical seeded protocol at commit `da9d9a0` again selected `(-2)`, with
  zero tap cost, PST branch 5 on a cycle, AC residual `8.55e-12`, zero limit
  violation, strict/integrated `PASS`, and the same closed LB/UB. It still had
  one certificate failure among 31 attempted leaf rows and therefore remained
  `PARTIAL`. The recorded global maxima were absolute gap `1.0253e-4` and
  relative gap `4.6791e-9`; because those maxima need not belong to the same
  leaf, they do not justify another tolerance change.
- Publication artifacts now retain each failed leaf's scenario, tap, leaf id,
  reason, fixed-node status, primal scale, absolute and relative dual gaps,
  artificial slack, and selected closure gap. One same-protocol diagnostic
  reproduction is the next eligible run. Case30 and all larger campaigns stay
  blocked until the case5 algorithm row has zero leaf solver, certificate, and
  timeout failures.
- The diagnostic reproduction at commit `612a05c` added a scale-relative
  safety deduction to every recourse row and used a `1e-8` relative audit. It
  still remained `PARTIAL`, now with two explicitly identified physical leaves
  at tap `(2)`: scenario draw 0 leaf 10 had absolute/relative gaps
  `1.6916e-3 / 8.3971e-8`, and draw 1 leaf 13 had
  `6.0102e-3 / 2.9960e-7`. Both had zero artificial slack. The selected tap,
  strict/integrated statuses, AC residual, limits, and final LB/UB were
  unchanged. This rules out treating the issue as only an artificial-objective
  scale threshold; the next change must improve failed-leaf dual numerics or
  conservatively refine them, not launch case30 or keep raising one global
  tolerance.

## 2026-07-16 Bounded Failed-Leaf Numerical Refinement

- A solver-backend pilot rejected blind replacement. On the same representative
  physical leaf, Gurobi QCP dual reconstruction had absolute gap `1.00e-3`
  versus Clarabel's `3.10e-5`, while high-accuracy SCS was inaccurate by
  hundreds of objective units. Clarabel equilibration was the only positive
  lever: a widened profile reduced the representative gap to `1.38e-6`.
- The leaf bundle now retries only a default solve that fails solely the dual-
  gap audit. Balanced and then wide equilibration reuse the identical all-`y`
  leaf SOCP, anchor, pOBBT rows, artificial penalty, and acceptance thresholds,
  all inside the existing 10-second per-leaf budget. The first fully certified
  row is retained; otherwise the best failed reconstruction remains excluded.
  Refinement solves, accepted refined leaves, and refinement solver failures
  are separately charged, and any refinement solver failure keeps the
  publication row `PARTIAL`.
- Focused regressions passed: 8 all-leaf tests, 19 perspective-validity tests,
  8 perspective-solver tests, 37 publication-structure tests, and 30 matrix
  entry tests. A mocked failing-to-passing leaf proves the bounded retry and
  accounting path rather than only testing profile options in isolation.
- Two direct reproductions of the previously failing `tap=(2)` scenario
  oracles both passed before authorizing another full run. Draw 0 certified all
  five leaves without retry, with maximum absolute/relative gap
  `2.60e-5 / 4.79e-10`. Draw 1 certified all five leaves after one balanced
  refinement; the refined row reached `1.36e-8 / 6.80e-13`. No solver failure,
  certificate failure, or timeout occurred. This authorizes one identical
  formal case5 gate; case30 remains blocked until that gate is positive.
- The formal run at `85505f5` remained `PARTIAL`, so the direct-oracle result
  was not overclaimed. It attempted 45 leaf rows and three numerical
  refinements; one leaf was successfully refined, but draw 0 leaf 13 at tap
  `(2)` still failed after both profiles. Its retained balanced profile had
  absolute/relative gap `1.6390e-3 / 8.1779e-8`, zero artificial slack, and
  `optimal_inaccurate` conic status. All physical, master, AC, and nonzero-tap
  metrics remained unchanged.
- Across the four formal case5 attempts, the largest observed failed-leaf
  relative gap is `2.9960e-7`. Continuing to add equilibration variants would
  chase timing-dependent spatial leaves. The next eligible correction is one
  explicit `1e-6` conic certificate tolerance, paired with an equally scaled
  downward safety deduction in every affine recourse row and matching reduced-
  accuracy solver tolerances. This is a fixed numerical contract, not another
  run-specific threshold; another formal run is ineligible until its validity
  and exhaustive pure-tap regressions pass.
- An equal `1e-6` extra safety deduction was tested and rejected before any
  experiment: although valid, it enlarged the selected leaf-CGLP closure error
  from roughly `3e-5` to `1.497e-2` and therefore weakened the main theoretical
  closure. The final contract accepts absolute gap `1e-4` or relative gap
  `1e-6`, deducts the full measured gap, and retains the prior independent
  `1e-8` scale safety margin. Clarabel's reduced gap and feasibility settings
  are explicitly tightened to the same `1e-6` quality contract.
- The observed worst formal failure (`6.0102e-3 / 2.9960e-7`) is now a direct
  regression input. All 16 leaf/solver tests and all 86 perspective-validity,
  publication-structure, and matrix-entry tests pass, including exhaustive
  pure-tap cut validity and selected CGLP closure. This authorizes one final
  same-protocol case5 run with high positive confidence; case30 is still
  blocked until the M row itself is `PASS`.

## 2026-07-16 Positive Formal Case5 All-Leaf Gate

- The identical two-scenario protocol at commit `734429c` finally produced a
  `PASS` M algorithm row. The report's top-level status remains `PARTIAL` only
  because this diagnostic intentionally omitted the exhaustive B1 truth row;
  it is not an algorithm failure.
- The cost-free PST is branch 5 on the case5 cycle, and M selected nonzero tap
  `(-2)`. UB/LB were `15005.084630132067 / 15005.084596798788`, relative gap
  `2.2215e-7%`, AC balance residual `8.55e-12`, and maximum limit violation
  zero. Strict Luo and integrated Kocuk-Luo both reported `PASS`, with no
  exhaustive truth or materialized Cartesian tap product in the active path.
- All 43 spatial leaves received accepted all-`y` rows, including 15 artificial
  complete-recourse leaves. Three leaf-parametric CGLP cuts entered the master;
  there were zero leaf solver failures, certificate failures, time limits,
  refinement attempts, and refinement solver failures. The maximum recorded
  relative dual gap was `5.52e-8`, well inside the declared `1e-6` contract
  rather than merely touching it.
- This closes the declared nonzero small-system gate and authorizes exactly one
  bounded case30 structural LB-movement diagnostic. It does not authorize B5,
  G3, repeated seeds, or larger cases unless that diagnostic moves the bound
  and preserves all strict certificate statuses.

## 2026-07-16 Negative Case30 All-y Cut-Strength Gate

- The authorized bounded diagnostic used one nominal case30 scenario, four
  13-position PSTs, zero tap, at most seven Kocuk nodes, and a 60-second oracle
  budget. The spatial oracle passed with LB/UB
  `8208.514738922415 / 8208.515471225459`. Its all-`y` bundle also passed all
  three leaves, including two artificial leaves, with no failures, timeouts, or
  refinements and maximum relative dual gap `1.52e-11`.
- Despite that clean certificate, the leaf CGLP recovered only
  `6786.950364316839` at the selected zero tap, a `1421.564374605576` loss from
  the Kocuk spatial LB. Its exact minimum over the four product-simplex blocks
  was `-38226.1923156109`, which is `41529.82785125432` below the scenario floor
  `3303.6355356434224`.
- This is a structural negative gate, not a runtime shortfall. The legal
  exclusion of fixed-`y` OBBT bounds removes most of the Kocuk node strength on
  case30, and the resulting affine slopes still collapse at cross-device tap
  combinations. The 5-scenario/300-second run, B5, and G3 were not launched.
- The theory plan explicitly permits node-local parameterized OBBT rows inside
  a constant spatial leaf box. That is now the only eligible implementation
  target: select the fixed-node OBBT improvements that matter, regenerate them
  as all-`y` dual rows on the same leaf box, use them only in that leaf's
  recourse dual, and rerun this strength gate before any heavy matrix.

## 2026-07-16 Node-Local pOBBT And Leaf Feasibility Closure

- Terminal spatial leaves now retain their fixed-tap OBBT solve. The
  leaf-parametric oracle selects only the largest material `c_ij/s_ij`
  improvements, resolves those targets in the same constant leaf box as
  all-`y` pOBBT dual rows, and injects them only into that leaf's recourse
  model. The real two-PST case5 audit validated every generated row at all nine
  pure tap vectors; the Luo path produced two attempts and two accepted cuts
  with no failure, rejection, or timeout.
- A larger bounded case30 retry showed that this tightening alone was not the
  missing closure mechanism. The feasible leaf remained near the spatial
  lower bound, but a fixed-zero-tap infeasible leaf with artificial slack
  `0.001794716` still supplied the lower CGLP anchor value. Raising the
  artificial penalty from `1e6` to `2e6` improved that one value but magnified
  the all-domain slopes and worsened global strength. Further penalty tuning
  was rejected before a heavy run.
- The implemented correction solves a second conic problem for each relevant
  fixed-tap-infeasible leaf: minimize its common artificial slack and extract
  the affine dual lower bound `phi_v(y)`. Since every physical point in that
  leaf has zero slack, `phi_v(y)<=0` is a valid node-specific first-stage
  region. A positive certified value excludes only that leaf at the current
  tap; it is not a global tap infeasibility claim. Required rows are counted,
  dual-audited, and must be complete before the all-leaf CGLP is eligible.
- On the two-PST case5 tree, both fixed-tap-infeasible leaves had positive
  certified margins and were excluded at the zero anchor. Direct Kocuk solves
  over all nine pure tap vectors found no feasibility-region violation. The
  existing selected CGLP closure and all-y validity tests remained passing.

## 2026-07-16 Case30 Feasibility-Region Strength Gate

- The repeated nominal case30 gate used four 13-position PSTs on branches
  `(0,17,26,4)`, zero tap, a seven-node cap, a 60-second spatial budget, and
  two node-local pOBBT targets. The three-leaf bundle passed. Both infeasible
  leaves received feasibility rows, with minimum certified anchor margin
  `7.80066e-4`; there were no solver, certificate, or timeout failures.
- The selected CGLP value became `8208.499865839798` against spatial LB/UB
  `8208.513143772238 / 8208.515471225433`. Thus the former `1421.56` anchor
  loss fell to `0.01328`. Product-simplex anchor centering reduced the maximum
  CGLP reconstruction residual from `2.54e-3` to `1.33e-9` without changing
  any row value on the first-stage domain.
- This is a positive selected-point closure result but a negative four-PST
  scale gate. The current CGLP row, plus 53 additional factorized-anchor CGLP
  objectives over the same leaf rows, improved only one of `28,561` pure tap
  vectors above the global floor. The master lower envelope therefore remained
  exactly `3303.6355356434224`. A 300-second four-PST run was not launched.
- The next heavy experiment is narrowed to the already audited case30
  two-PST, three-position domain on branches `(0,17)`. It has only nine pure
  first-stage points and an independent B1 reference selecting nonzero tap
  `(1,-1)`. Selected-point closure plus finiteness gives a high-confidence
  route to a positive exactness result; larger four-PST and G3 campaigns remain
  blocked until this controlled row closes.

## 2026-07-16 Controlled Case30 Two-PST Run And Hard-Recourse Gate

- The first authorized `B1+M` run used the nine-point domain on case30 branches
  `(0,17)`, cost-free taps `(-1,0,1)`, one nominal scenario, seven spatial
  nodes, two common CPU cores, and a 900-second Luo wall limit. Independent B1
  certified the unique nonzero truth tap `(1,-1)` at objective
  `8013.706667091434`. M found the same tap with objective
  `8013.706667091443`, AC balance residual `7.58e-13`, zero limit violation,
  and strict/integrated Kocuk-Luo status `PASS`.
- The run is nevertheless recorded as `PARTIAL`, not closure complete. It
  evaluated eight of nine points before the wall limit and stopped at LB
  `6660.201140401003`, UB `8013.706667091443`, gap `16.8898810865%`. No
  all-leaf parametric CGLP entered the master. Optional strengthening also
  reported 16 fixed-node OBBT failures, one global pOBBT timeout, and five
  node-local pOBBT failures; one required leaf bundle timed out. The committed
  artifact is
  `pglib_case30_pst2_comparators_leaf-feasibility-968a6bc-b1-m-core2-900s`.
- Diagnosis isolated the dominant defect: every leaf used finite-penalty
  complete recourse, even when its hard all-`y` recourse was feasible. The
  optimizer could exchange a tiny violation for lower operating cost, making a
  valid but weak selected-point row. Solved fixed-tap leaves now use hard
  recourse directly. A fixed-tap-infeasible leaf still starts with artificial
  recourse; a positive minimum-slack certificate supplies its local feasibility
  region, while a numerically zero margin triggers a hard-recourse replacement
  rather than retaining the weak artificial objective.
- A bounded truth-tap gate after this correction retained 31 global pOBBT rows
  and completed seven nodes/four leaves in `13.12 s` of leaf-bundle work. Its
  oracle LB/UB were `8013.705734400628 / 8013.706667091443`; the hard leaf row
  gave selected value `8013.702133`, and the full-leaf CGLP gave the same value,
  only `0.003601` below the spatial LB, with maximum reconstruction residual
  `8.57e-10`. Crucially, `supports_master=true`. Together with the finite
  nine-point domain and independent nonzero B1 truth, this authorizes one
  1200-second same-case closure run, not a larger campaign.
- OBBT and pOBBT auxiliary problems are optional valid strengthening: a failed
  auxiliary contributes no row and can slow convergence, but cannot invalidate
  retained bounds. Their failure and timeout counts remain visible without
  alone downgrading the algorithm row. Required leaf recourse, leaf feasibility,
  CGLP, AC, or worker-certificate failures still force `PARTIAL`.

## 2026-07-16 First 1200-Second Case30 Hard-Recourse Run Is Near-Closed Partial

- The authorized `B1+M` run at commit `8596883` terminated normally before the
  wall limit. B1 passed all nine points and certified nonzero truth `(1,-1)` at
  `8013.706667091434`. M independently evaluated all nine factorized master
  points, selected the same tap at `8013.706667091443`, and closed LB/UB to
  `8013.705921969928 / 8013.706667091443`, a `9.2981e-6%` gap. Its AC balance
  residual was `7.58e-13`, limit violation zero, and active path used neither
  exhaustive truth nor a materialized Cartesian selector product.
- This artifact remains `PARTIAL`. Two all-leaf parametric CGLP rows did enter
  the master, all 56 global pOBBT rows were retained, all ten required leaf
  feasibility regions were accepted, and all 27 frontier leaves had zero
  missing Kocuk duals. However, one leaf-parametric solver failure made strict
  Luo and integrated Kocuk-Luo `PARTIAL`; numerical proximity is not relabeled
  as closure.
- The aggregate counters localize that failure without another heavy run. All
  15 fixed-tap-infeasible leaves reached the minimum-slack solve; ten had a
  positive certified margin and remained valid artificial-recourse regions.
  The other five therefore attempted hard-recourse strengthening. With no
  feasibility solver/certificate/timeout failure and exactly one recourse
  solver failure, the sole failure occurred in that post-certificate hard
  replacement, after an audited complete-recourse row already existed.
- The theory mainline explicitly permits high-penalty artificial variables to
  guarantee complete recourse. Therefore the hard replacement is a strength
  improvement, not a validity prerequisite: on failure, retaining the already
  audited artificial row over the full product-simplex is mathematically valid
  and only potentially weaker. The next change must preserve that row, expose
  the optional hard-strengthening failure separately, and keep genuinely
  required recourse/feasibility failures strict. One focused regression and one
  same-protocol rerun are eligible; larger cases remain blocked.

## 2026-07-16 Optional Hard-Recourse Strengthening Fallback

- Implemented the theory-consistent fallback described above. A zero-margin
  fixed-tap-infeasible leaf still attempts hard all-`y` recourse; a fully audited
  hard dual replaces the artificial row, while solver, certificate, refinement,
  or time failure preserves the previously audited complete-recourse row. The
  latter remains valid on the full product-simplex and is weaker only in cut
  strength.
- Required leaf recourse and minimum-slack failures retain the original strict
  `PARTIAL` behavior. Optional hard-strengthening attempts, accepted cuts,
  solver/certificate/time failures, and refinements now have separate bundle,
  Luo-result, and publication-ledger counters and do not alter status by
  themselves.
- Fifteen real leaf-parametric tests pass, including a forced hard-solver
  failure that proves the artificial row and complete bundle survive. All 41
  publication-structure tests also pass and verify that the optional failure is
  visible without status laundering. Combined with the preceding all-nine-point
  numerical closure, this authorizes one identical `B1+M` 1200-second rerun.

## 2026-07-16 Positive Controlled Case30 Kocuk-Luo Closure

- The same `B1+M` protocol at commit `2f0d43b` is `PASS` at the artifact and
  both method-row levels. B1 again certifies nonzero truth `(1,-1)` with
  objective `8013.706667091434`. M independently selects `(1,-1)` with zero tap
  cost, UB `8013.706667091443`, LB `8013.705698956972`, gap
  `1.2080982e-5%`, AC balance residual `7.58e-13`, and zero limit violation.
  Strict Luo and integrated Kocuk-Luo both report `PASS`.
- The active M path uses six factorized one-hot variables, does not materialize
  the nine-point Cartesian product, and does not read exhaustive truth. It does
  eventually visit all nine pure points through nine master-selected
  iterations; this is a finite decomposition closure result, not a claim of
  sub-enumerative scaling.
- The solver-backed Kocuk side executes 39 spatial nodes and seven branching
  oracles. Its 24 terminal leaves split into 12 dual-backed and 12 certified
  infeasible leaves with zero missing leaves. Fourteen CGLP rows enter the
  master, including five complete all-leaf parametric rows. All 56 global pOBBT
  cuts are retained; ten of twelve minimum-slack attempts produce required and
  accepted feasibility regions, and both zero-margin leaves receive audited
  hard-recourse strengthenings.
- All required failure counters are zero: leaf recourse, leaf certificates,
  leaf timeouts, feasibility solver/certificate/time failures, refinement
  failures, and scenario-worker failures. Twenty-three fixed-node OBBT failures
  remain visible as omitted optional strengthening and do not invalidate any
  retained row.
- Artifact SHA-256 values are
  `9e81265d53d3e119d6f73acf1b354e6c1d6fc11612af095a3212e205b16a5b8e`
  for JSON and
  `91261a8b2bd83967dcd59ea66c2d1248a70e66fe223329d7181c67237925d42d`
  for Markdown. This closes the controlled single-scenario two-PST case30
  correctness/exactness gate. Transactions readiness remains `PARTIAL`: the
  next main evidence is multi-scenario/DRO scale and repeated comparative
  performance, not another small exactness rerun.

## 2026-07-17 G4 Training-Path Audit And Solver Contract V4

- Before launching the newly available heavy compute window, audited the exact
  command produced by every registered G4 plan. The V3 path still called M
  without all-leaf parametric cuts and with master-only initialization,
  31 spatial nodes, `0.5` pOBBT wall share, and a `300 s` AC recovery limit.
  It therefore did not execute the solver configuration that closed the
  controlled case30 Kocuk-Luo gate. Starting that campaign would have been a
  high-cost test of an obsolete path rather than current-algorithm evidence.
- Threaded the complete training solver contract through the DRO API, CLI,
  raw result, report, and resumable checkpoint identity. The contract now
  records zero-tap initialization, spatial continuation, perspective prepass,
  all-leaf parametric CGLP, complete-recourse penalty, node-local pOBBT target
  limit, and all wall fractions. Resume under a changed training algorithm is
  rejected instead of silently reusing an incompatible prefix.
- Promoted the still-unexecuted formal protocol to
  `g4_solver_certified_v4` with checkpoint schema
  `pglib_g4_checkpoint_v2`. All three plans freeze the positive controlled
  configuration: `zero_tap_then_master`, seven spatial nodes, pOBBT fraction
  `0.06`, continuation fraction `0.5`, leaf fraction `0.35`, artificial
  penalty `1e6`, zero leaf-local pOBBT targets, 60-second AC recovery, and a
  required spatial branching certificate. No scenario, radius, held-out
  sample, statistical rule, PST placement, tap domain, tap cost, or declared
  total wall budget changed.
- New plan fingerprints are `e5b39987...b813d0` (case5),
  `12b63849...12799a` (case14), and `73b3d396...931355` (case30); the suite
  fingerprint is `0c1c4462...ac0c2a`. All three registered plan-only
  reconstructions and the suite plan pass. The focused DRO/OOS/uncertainty/G4
  regression passes 44 tests. This is execution-path closure, not empirical
  G4 evidence.
- The compute go/no-go rule is now explicit. First run a separate-seed,
  small-batch `PILOT / NOT FORMAL` case5 experiment through the exact V4
  training path. It must return solver-certified strict/integrated PASS for
  every training policy, a nonzero selected tap, and a positive held-out risk
  direction without opening any formal TEST split. Only then is a controlled
  heavier case30 bridge or a formal registered run eligible. A PARTIAL row,
  identical SAA/DRO taps with no risk effect, or adverse held-out direction
  stops escalation rather than triggering a longer retry.

## 2026-07-17 Multi-Scenario Closure And G4 Compute Gate

- The bounded V4 case5 G4 pilot used a separate seed, four TRAIN scenarios,
  radii `0` and `0.1`, a `6 x 6` CALIBRATION split, and a `10 x 6` TEST split.
  Deterministic training passed, but the SAA and DRO rows were `PARTIAL` before
  the complete-recourse fallback below. More decisively, all three policies
  selected the same nonzero tap `(-1,1)`. There was therefore no possible
  policy-mediated DRO benefit on that pilot; it is negative go/no-go evidence,
  not a formal G4 result.
- Cheap case30 screens then evaluated random spatial samples and
  truth-independent PST-endpoint directional load modes with fixed-tap SOCP
  and bounded AC recovery. The physically complete AC screens retained the
  same tap across radii. One SOCP-only directional screen showed a nominal to
  robust tap change, but its winner margin was about `1e-8` and a 72-model AC
  check selected `(1,-1)` in every scenario. The current uncertainty family
  therefore fails the physical radius-driven tap-separation gate. The formal
  case30 G4 campaign was not launched.
- Two exploratory wrappers ended without usable evidence: one 30-second AC
  screen finished its solves but failed JSON serialization of nonfinite
  diagnostics, and one uncertainty-amplitude sweep did the same after exposing
  incomplete SOCP rows. Neither is cited as a result and neither was rerun.
- The exact case5 SAA failure was isolated to one fixed-tap-solved spatial leaf:
  hard all-`y` recourse failed numerically after the leaf already had a valid
  complete-recourse formulation. Fixed-solved leaves now try hard recourse
  first and, on solver failure or solver limit, retry the identical leaf box
  with the theory-permitted artificial complete-recourse model. A successful
  fallback remains a required valid row; the hard failure is visible only as
  an optional-strengthening failure. Sixteen leaf tests and 87 focused
  publication/Luo/budget tests pass after the change.
- The identical four-scenario SAA run at commit `693db10` is now fully `PASS`.
  It selects zero-cost nonzero tap `(-1,1)`, closes LB/UB to
  `13643.099322091191 / 13643.09936588606` with relative gap
  `3.21004e-9`, and reports strict Luo and integrated Kocuk-Luo `PASS`. Across
  nine master iterations it executes 36 branching scenario oracles, 240
  spatial nodes, 140 terminal leaves, 14 CGLP cuts, five all-leaf parametric
  master cuts, and 224 pOBBT rows. All required failure, missing-dual, and
  worker counts are zero; the single failed hard strengthening remains visible.
- An independent robust B1 audit solves all `9 x 4 = 36` fixed-tap AC models
  on the same scenario fingerprint. It gives complete coverage, unique truth
  tap `(-1,1)`, objective `13643.09936588606`, relative global gap
  `9.83205e-9`, and winner dominance margin `270.66960913896037`. The M AC UB
  equals the independent truth objective exactly. This closes the strict
  four-scenario correctness/exactness gate, but the artifact remains
  `DIAGNOSTIC` and Transactions readiness remains `PARTIAL`.
- The next main contradiction is now physical rather than algorithmic: produce
  a truth-independent congestion-stress scenario family that is AC-feasible,
  has materially different scenario-wise optimal taps, and changes the robust
  AC-optimal tap over a predeclared radius grid. Only a family passing those
  cheap all-tap AC gates may enter solver-heavy M training and held-out OOS.

## 2026-07-17 Positive Case30 Congestion-Stress AC Screen

- A DC mechanism pre-screen first rejected the existing `1 degree` case30
  setup: its tap winner stayed fixed across 1,494 total-load-preserving random
  profiles inside `[0.8,1.2]`. A narrow step-size study then located an AC
  crossover near `1.75 degrees`. This changes neither PST placement, the
  three-position discrete domain, zero tap cost, nor second-stage physics; it
  is a new pilot configuration and therefore cannot reuse the formal G4 label.
- The committed generator deterministically builds four distinct
  power-factor-preserving profiles from seed `2026071710`: nominal, one
  DC-preselected redistribution, its `0.95` interpolation, and an opposing
  redistribution. Every profile remains inside `[0.8,1.2]` and preserves total
  active load exactly. The selection is explicitly post-hoc pilot scope, not a
  held-out claim.
- The full AC screen evaluates all nine factorized tap vectors in all four
  scenarios. Its first 36-call, four-worker wave produced 35 physical
  incumbents; one `(-1,0)` row in profile A had no 10-second incumbent. A
  fingerprint-checked resume path was added and reran only that row for 30
  seconds. The final artifact records both attempts, 37 calls, `390.04 s` of
  solver work, `122.12 s` cumulative wall time, zero worker failures, and 36
  physically passing rows.
- Scenario winners contain `(1,0)` and `(1,-1)`. Full-L1 TV aggregation selects
  `(1,-1)` for radii `0`, `0.05`, and `0.1`, then nonzero `(1,0)` for radius
  `0.2`. Runner-up margins are `0.0316343`, `0.0207476`, `0.00986094`, and
  `0.0119125`, each above the frozen `0.005` screen threshold. The physical
  go gate is `PASS_FOR_SOLVER_HEAVY_PILOT`.
- Top-level status remains `PARTIAL`. These are time-limited AC incumbents with
  open global gaps, not certified AC tap identities, Kocuk-Luo training, or
  formal G4 evidence. The next authorized work is one full `rho=0` M run using
  the closed V4 solver path and the same four profiles. Only a strict and
  integrated `PASS` matching `(1,-1)` authorizes the `rho=0.2` M run.
- The JSON artifact is
  `pglib_case30_pst2_congestion_stress_ac_screen-s1710.json`, SHA-256
  `51969a513cfdacd1fbf8aa0f8e0b6475a3e32664cbd76cda11c153b1710a1650`.

## 2026-07-17 Case30 Rho-Zero Certificate-Budget Diagnosis

- The authorized four-scenario `rho=0` M pilot ran for `1799.60 s` with four
  workers and one solver thread per worker. It selected the screen-consistent,
  zero-cost nonzero tap `(1,-1)` and closed LB/UB to
  `7876.762877675805 / 7876.764081973764`, relative gap `1.52892e-7`, with
  `termination_reason=gap_tolerance` and strict Luo `PASS`.
- The main loop is substantive rather than a root or module smoke test: nine
  factorized master iterations generated 11 main-loop CGLP cuts over 186
  spatial nodes, 30 branching oracles, 115 terminal leaves, and 666 pOBBT rows.
  Forty-nine leaves are dual-backed and 66 are certified infeasible; there are
  zero missing leaves. Every required leaf-recourse, feasibility,
  certificate, timeout, missing-dual, and worker-failure counter is zero.
- The row remains honestly `PARTIAL`. The mandatory incumbent certificate was
  scheduled only after the main loop had consumed nearly all of the common
  1800-second deadline. Its four parallel scenario oracles received about six
  seconds, solved only one root node each, and could not meet the unchanged
  three-node/one-branch coverage gate. Thus
  `branching_certificate_status=PARTIAL` and
  `integrated_kocuk_luo_status=PARTIAL`; the numerical gap and strict Luo PASS
  are not mislabeled as full closure.
- Added an explicit finite-wall certificate reserve to the integrated solver.
  For reserve fraction `kappa`, all preparation and master/recourse work stops
  at `(1-kappa)T`, while the certificate receives the residual to the original
  outer deadline `T`. Default zero is backward compatible, and no mathematical
  cut, tolerance, or PASS requirement changed. A clock-controlled regression
  proves a `0.25` reserve caps the main oracle at 75 seconds and still supplies
  25 seconds to a genuine three-node certificate. The complete Luo plus
  congestion-stress test modules pass 38 tests in `600.977 s`.
- A phase-timing audit rejected the preliminary 300-second reserve before it
  consumed compute. The certificate's unchanged `0.35` leaf-parametric share
  would leave only 195 seconds for its spatial phase. On the identical
  incumbent, measured roots take `170.65-172.88 s`, the observed three-node
  spatial path takes about `240.40 s`, and the slowest complete seven-node
  spatial path takes about `311.60 s`. Leaf construction takes only
  `3.90-8.71 s`. The only authorized rerun therefore uses total wall `2300 s`,
  explicit reserve `500 s`, and the same `1800 s` main budget. This supplies
  `325 s` to the spatial certificate and `175 s` to leaf construction, each
  above its same-incumbent observation. The `rho=0.2` row remains blocked until
  the rerun reaches full strict/integrated `PASS`; no parameter sweep or blind
  compute escalation is authorized.
- Diagnostic artifact:
  `pglib_case30_pst2_congestion_stress_m_training-rho0p0-s1710.json`, SHA-256
  `1fe4f0b5bfce66a45ed37b574773bb3041b356667369e97cb6769d8ed59feaba`.

## 2026-07-17 Case30 Rho-Zero Integrated-Certificate Pass

- The timing-audited `1800+500 s` rerun confirms the scheduler repair. All four
  incumbent scenario oracles solve exactly three spatial nodes with one branch
  and complete box coverage. Their individual wall times are
  `140.88-141.52 s`; each has zero missing dual rows. The final branching
  certificate and `integrated_kocuk_luo_status` both report `PASS`, while
  strict Luo remains `PASS` and every required failure counter remains zero.
- The artifact is nevertheless correctly `PARTIAL`. Early scenario-batch
  variance leaves the final master point `(1,0)` only `11.13 s` and a repeated
  attempt only `4.54 s`. The master stops at the unchanged 1800-second deadline
  with LB/UB `7874.705822322671 / 7876.764081973764`, relative gap
  `2.61308e-4`, above the `1e-4` gate. It therefore cannot be called a complete
  algorithm row even though the Kocuk/Luo certificate surface is now closed.
- The two runs isolate the remaining budget quantitatively. Their first eight
  selected points are identical. The earlier closed-gap run gives the final
  `(1,0)` batch `19.93 s` and reaches LB `7876.762877675805`; this run reaches
  the same point later after a `72 s` increase in iteration two and a `22.7 s`
  increase in iteration three. This is deadline sensitivity at one final
  oracle, not a new cut, dual, worker, or physical failure.
- One decisive rerun is authorized with a 1950-second main budget and the
  already validated 500-second certificate reserve (`2450 s` outer limit).
  The additional 150 seconds exceeds the observed timing displacement and is
  expected to leave about 160 seconds at `(1,0)`, versus the 20 seconds already
  sufficient for closure. No solver tolerance, node limit, cut family,
  scenario, PST setting, or physical model changes. The `rho=0.2` row remains
  blocked until this one-run strict/integrated/numerical gate passes.
- Artifact:
  `pglib_case30_pst2_congestion_stress_m_training-rho0p0-certreserve500-s1710.json`,
  SHA-256
  `8e3eef41891ad5d66b58bac2418d39e6c6890ebda6beb89797f2cb4d02ae6529`.

## 2026-07-17 Case30 Rho-Zero One-Run Pilot Closure

- The decisive `1950+500 s` execution closes the nominal policy in one
  solver-backed run. It selects the zero-cost nonzero tap `(1,-1)`, matching the
  independent physical AC screen, and terminates by gap tolerance with LB/UB
  `7876.762416894293 / 7876.764081973764`, absolute gap `0.00166508`, and
  relative gap `2.11391e-7`.
- Strict Luo, the required Kocuk branching certificate, integrated Kocuk-Luo,
  and the algorithm row all report `PASS`. Each of the four incumbent scenario
  certificates solves three nodes and one branch with complete coverage. The
  maximum CGLP certificate residual is `1.146e-9`; all required leaf recourse,
  feasibility, certificate, timeout, missing-dual, and worker failure counts
  are zero.
- The active path executes nine distinct factorized master-selected points,
  194 main-loop spatial nodes plus 12 certificate nodes, 12 total CGLP cuts,
  123 terminal leaves, and 734 pOBBT rows. It neither materializes the Cartesian
  product nor imports exhaustive truth. The final `(1,0)` oracle receives
  `19.19 s`, quantitatively confirming the preceding deadline diagnosis.
- Total wall time is `2097.45 s`, including a `153.58 s` four-scenario final
  certificate. The runner's top-level status deliberately remains `PARTIAL`
  with `publication_status=PARTIAL_NOT_FORMAL_G4`: this is a post-hoc
  congestion-stress training pilot, not held-out or preregistered evidence.
  Its `pilot_closure_gate=PASS` now authorizes the same frozen solver path at
  `rho=0.2`; no other radius or formal TEST split is authorized yet.
- Artifact:
  `pglib_case30_pst2_congestion_stress_m_training-rho0p0-main1950-certreserve500-s1710.json`,
  SHA-256
  `0381b9a6f66341aee5306342319e95fbe34f7fb85a3348ac125617de03da3197`.

## 2026-07-17 Case30 Robust Pilot Cut-Handoff Diagnosis

- The first authorized `rho=0.2` run is an honest negative row. Strict Luo,
  integrated Kocuk-Luo, and the final four-scenario three-node branching
  certificate all report `PASS`, but the main loop reaches its 1950-second
  deadline at LB/UB `6676.502920190882 / 7879.647119755778`, gap `15.2690%`.
  Its incumbent remains `(1,-1)`, not the AC-screen candidate `(1,0)`, and one
  non-backing raw spatial leaf is missing a dual. Therefore the algorithm and
  pilot gates remain `PARTIAL`.
- This is not evidence that the robust policy cannot switch. The master visits
  all nine tap vectors, including `(1,0)`, but that oracle receives only
  `16.10 s` and returns no physical AC incumbent. The next master point repeats
  `(0,1)` with only `5.21 s`. The expected tap's screen objective
  `7879.635207298779` remains `0.011912457` below the current incumbent.
- The large residual gap is localized to the earlier `(0,1)` refinement. Its
  four raw Kocuk frontiers all have complete coverage, zero missing leaves, and
  valid dual or infeasibility certificates. Reconstructing their raw
  selected/complement CGLPs from the committed artifact gives scenario values
  only `1.01e-5-2.30e-5` below the spatial lower bounds, with zero CGLP
  multiplier residual. In contrast, the all-leaf CGLPs for the nominal and
  interpolated scenarios fall to roughly `6663.29/6682.42`; the existing
  selected-point audit correctly rejects them, but the implementation then
  drops the otherwise available raw refinement.
- Added a strict adaptive handoff: attempt the complete leaf-parametric CGLP
  first; if and only if it fails selected-point closure and the raw spatial
  frontier independently has complete coverage with zero missing dual leaves
  and rows, build and audit the raw Kocuk CGLP. An incomplete raw frontier still
  yields no cut. Fallback master cuts and backing scenarios carry explicit
  sources and counters. The complete 36-test Luo module passes in `683.934 s`.
- One bounded rerun is authorized with a 2100-second main phase and the already
  closed 500-second certificate reserve. The cut fallback should close the
  `(0,1)` hole, while the extra 150 seconds moves `(1,0)` beyond its 16-second
  no-incumbent limit. No model, uncertainty, solver tolerance, node limit, or
  physical parameter changes; another pure wall-time retry is not authorized.
- Artifact:
  `pglib_case30_pst2_congestion_stress_m_training-rho0p2-main1950-certreserve500-s1710.json`,
  SHA-256
  `91008f350b0d1196ce7fcba841083a41c94191936c4d963a9d9f202674f3db7d`.

## 2026-07-17 Case30 Robust Fallback Activation And Budget Rebalance

- The repaired 2100-second robust main phase installs five explicitly labeled
  raw-CGLP fallback master cuts backed by 14 scenario views. Their maximum CGLP
  certificate residual is `1.3215e-9`. The previously weak `(0,1)` point now
  has master value `8227.314026099064`, confirming that the strict handoff
  repaired the diagnosed cut hole.
- The global LB improves from `6676.502920190882` to `7851.433165070628`; gap
  falls from `15.2690%` to `0.358061%`. This is material positive movement but
  not closure. Strict Luo and integrated Kocuk-Luo remain `PARTIAL`, the
  incumbent remains `(1,-1)`, and the top-level pilot gate remains `PARTIAL`.
- The residual is now localized entirely at `(1,0)`. It is the ninth distinct
  master point, but early-batch variance leaves only `10.95 s`; all four AC
  recoveries return no incumbent and its root cut gives master value
  `7851.433165070628`. A subsequent unrecorded near-deadline repeat cannot
  generate a cut and creates the visible one leaf solver failure, one leaf
  timeout, and four missing leaves. No accepted CGLP row has a missing dual or
  failed multiplier certificate.
- The next action reallocates rather than increases total compute. The three
  completed final certificates consume `140.2`, `153.6`, and `162.8 s`; their
  maximum spatial portion is `157.8 s` and leaf portion `5.3 s`. Under the same
  2600-second outer budget, a 300-second reserve supplies 195 seconds to the
  spatial certificate and 105 seconds to leaf work, while moving 200 seconds
  into the main phase. This gives the expected tap about 210 seconds instead of
  11, with about 23% margin over the maximum measured certificate spatial time.
- One final pilot rerun is authorized at `2300+300 s`. This is a fixed budget
  rebalance based on three direct certificate measurements, not a larger wall
  limit or solver sweep. Any failure still remains negative evidence; no formal
  G4 run is authorized by an unclosed pilot.
- Artifact:
  `pglib_case30_pst2_congestion_stress_m_training-rho0p2-main2100-certreserve500-s1710.json`,
  SHA-256
  `7694532ad1baef2109211d2b3b64e7d5e7a18c8d67c2b83eb30f903447269178`.

## 2026-07-17 Cycle-SDP Failure Containment Before Final Robust Pilot

- The predeclared `2300+300 s` robust pilot was started only after competing
  heavy jobs had exited. It terminated after about 24 minutes without writing
  an artifact because CLARABEL raised an uncaught CVXPY `SolverError` in one
  optional Kocuk SEP(S) cycle-SDP separation call. This is lost compute and not
  a mathematical result, positive row, or completed pilot.
- The failure boundary is now narrow and explicit. SEP(S) retries a CLARABEL
  `SolverError` with SCS; if both SDP solvers raise, only that optional,
  uncertified support row is skipped. Existing SOCP, EC/AT, cycle-McCormick,
  pOBBT, retained PSD-certified SDP rows, spatial bounds, and partition leaves
  are unchanged. Data and modeling exceptions are not swallowed.
- Two counters, `cycle_sdp_solver_error_count` and
  `cycle_sdp_skipped_cycle_count`, propagate through the Kocuk cut loop,
  fixed-tap spatial BNB, scenario oracle, Luo result, and pilot artifact. They
  are reported as optional-strengthening diagnostics and do not weaken the
  existing required-zero dual, CGLP, recourse, timeout, or worker gates.
- Focused tests cover CLARABEL-to-SCS retry, all-solver omission, non-solver
  exception propagation, Kocuk accounting, and Luo aggregation. The final
  `rho=0.2` rerun remains the same one authorized `2300+300 s` budget rebalance;
  no model, physical parameter, tolerance, node limit, scenario, or gate has
  changed.
- A clean Kocuk/cycle-SDP/spatial-budget/Luo/stress regression passes all `138`
  tests and `58` subtests in `607.79 s`. A forced real fallback also raises on
  CLARABEL, solves the same support problem with SCS, retains one PSD-certified
  cut with minimum eigenvalue `9.9999999e-9`, and reports one solver error with
  zero skipped cycles.

## 2026-07-17 Contended 2300+300 Robust Pilot Audit

- The repaired `rho=0.2` run completes normally at commit `e4eaafb`; the prior
  cycle-SDP crash does not recur. It executes nine distinct factorized master
  points, 188 main spatial nodes plus 12 certificate nodes, 17 CGLP cuts, six
  raw-fallback master cuts backed by 21 scenario views, 820 pOBBT rows, and
  93,419 raw dual rows. Maximum CGLP residual is `1.18598e-9`; all required,
  missing-dual, worker, cycle-SDP error, and cycle-SDP omission counts are zero.
- Algorithm, strict Luo, integrated Kocuk-Luo, and the four three-node incumbent
  certificates all return `PASS`. LB/UB are
  `7879.270247198604 / 7879.647119755778`, absolute gap `0.3768725572`, relative
  gap `4.78286e-5`, and termination is the declared `1e-4` gap tolerance.
- The policy gate remains honestly `PARTIAL`. The final master selects the
  screen candidate `(1,0)`, but the incumbent remains `(1,-1)`. All four
  `(1,0)` Kocuk roots are dual-backed with complete coverage, but their common
  batch receives only `12.81 s`; about `10.7 s` is spent at each root and every
  AC recovery returns `WALL_TIME_LIMIT_NO_SOLUTION`. Thus no physical UB exists
  for the master candidate, and a `0.3769` epsilon gap cannot identify the tap
  across a screen margin of only `0.0119125`.
- This is not the intended clean test of the 200-second budget rebalance. A
  separate `run_bnu.py` process launched about two minutes after this run and
  overlapped its first 25 minutes. During overlap, the four scenario workers
  fell from roughly `99%` to `19-28%` CPU each. Iterations one and two took
  `503.47+602.29 s`, versus `348.81+515.49 s` in the preceding uncontended
  2100-second run: about `241.46 s` extra, already more than the added main
  budget. The process then exited and all workers returned to roughly `99%`.
- The artifact is intentionally named
  `pglib_case30_pst2_congestion_stress_m_training-rho0p2-main2300-certreserve300-contended-s1710.json`,
  SHA-256
  `54874955ba024f64ac1156e2a1a0e5d480103fe28b563a079eadd7f5ba42fd15`.
  One identical no-contention rerun is authorized. It changes no model, radius,
  scenario, tap, tolerance, node limit, solver setting, or total budget; renewed
  heavy contention aborts it instead of producing another policy claim.
- The first clean-repeat attempt followed that rule. It started at commit
  `88270ef` with no competing heavy process. After about 12 minutes a separate
  four-thread `run_bnu.py` direct probe started; it was detected within roughly
  49 seconds while using multiple CPU cores and substantial memory. The PST run
  was interrupted immediately with exit code `130`; its parent and four workers
  exited, and no JSON or temporary artifact was written. This aborted compute
  has no numerical or publication interpretation. The one authorized clean
  repeat remains pending a genuinely quiescent heavy-compute window.
- After that direct probe ended, the machine remained clear for two minutes and
  the same repeat was restarted at commit `6e8feaf`. About 6.4 minutes later a
  new four-thread `equalwall360` BNU run appeared; it was detected after roughly
  73 seconds. The PST run was again interrupted with exit code `130`, all four
  workers exited, and no output artifact exists. Three externally launched
  heavy jobs have now overlapped the robust pilot sequence, including the one
  completed contended row and these two aborted clean attempts. No further
  automatic restart is allowed until the separate `10_reabiliy` experiment
  chain is explicitly paused for the full PST window.

## 2026-07-17 Resource-Stable 2300+300 Robust Pilot

- After the separate BNU chain ended, the identical `rho=0.2`, `2300+300 s`
  pilot completed at commit `f0d2472`. Two pre-existing single-core Python
  jobs in the unrelated `22 ADRC` workspace remained constant on the 10-core
  host; the PST run used four one-thread scenario workers. One unrelated
  single-process pytest appeared near minute 38 and exited in under one minute
  without spawning a solver. Total active CPU demand never exceeded seven
  cores. The row is valid correctness evidence, but it is not used as an
  uncontended runtime-comparison claim.
- Algorithm, strict Luo, integrated Kocuk-Luo, and the incumbent branching
  certificate all return `PASS`. All required failure, missing-dual, worker,
  cycle-SDP error, and cycle-SDP omission counts are zero. The run closes at
  LB/UB `7879.633535764025 / 7879.647119755778`, absolute gap
  `0.013583991753`, relative gap `1.7239340e-6`, and the declared gap-tolerance
  termination after `2411.83 s`.
- The physical tap-identity gate remains honestly `PARTIAL`. The ninth and
  final factorized master point is the screened optimum `(1,0)`, and all four
  solver-backed scenario lower bounds are finite. Its parallel batch receives
  only `20.44 s`, however, so all four AC upper bounds are null and the physical
  incumbent stays at the runner-up `(1,-1)`. The latter is itself AC-feasible
  and nonzero, but its objective is `0.011912457` above the screened `(1,0)`
  solution, so it cannot satisfy the predeclared exact tap-identity gate.
- This isolates the remaining issue to wall-budget scheduling, not a missing K
  or Luo mathematical module. The three-node branching certificate uses only
  `118.92 s`, leaving about `188 s` of the 300-second reserve unused. Earlier
  completed certificate measurements peaked at `162.8 s`, while a preceding
  tap obtained finite AC upper bounds from a `56.61 s` batch. One same-total-
  budget rerun is therefore authorized at `2400+200 s`: it gives the final
  master candidate roughly 100 additional seconds while retaining about 23%
  reserve over the largest measured certificate runtime. No model, scenario,
  tap domain, physical parameter, tolerance, node limit, or total wall budget
  changes.
- Artifact:
  `pglib_case30_pst2_congestion_stress_m_training-rho0p2-main2300-certreserve300-s1710.json`,
  SHA-256
  `3ac504d6a83b8de08a2ea946240e0495da3acbf5880b0250211d41590f69e61a`.

## 2026-07-17 2400+200 Budget Reallocation Boundary

- The predeclared same-total-budget `2400+200 s` run completed without heavy
  external overlap. Algorithm, strict Luo, integrated Kocuk-Luo, the incumbent
  branching certificate, and every required-zero diagnostic again return
  `PASS`. LB/UB are `7879.633478394882 / 7879.647119755778`, with relative gap
  `1.7312147e-6` and gap-tolerance termination after `2477.82 s`.
- The exact physical tap gate remains `PARTIAL` for the same narrow reason. The
  final master again selects `(1,0)`, but its batch receives only `35.43 s` and
  all four AC upper bounds remain null, so `(1,-1)` stays incumbent. The added
  main budget was mostly absorbed by normal early-iteration runtime variation;
  for example iterations four through eight were collectively slower than in
  the 2300-second run.
- The certificate then needs only `92.58 s`, leaving about `122 s` of the outer
  budget unused. A third reserve split is not authorized: repeated static
  reallocation cannot ensure that stochastic early runtimes leave time at the
  final master point and would now be blind parameter chasing.
- The next implementation target is algorithmic and narrow. When the terminal
  master tap has complete dual-backed Kocuk lower rows but no AC upper rows, the
  solver will use a bounded part of the reserved outer budget for a parallel
  direct AC recovery at that one master-selected tap, using its existing root
  warm starts, before running the branching certificate on the resulting
  incumbent. This is continuation of the same Luo iteration, not tap
  enumeration, and it changes no model, cut, lower bound, scenario, or physical
  assumption. A new heavy run is allowed only after focused recovery-order,
  incumbent-update, and certificate-target tests pass.
- Artifact:
  `pglib_case30_pst2_congestion_stress_m_training-rho0p2-main2400-certreserve200-s1710.json`,
  SHA-256
  `ae213469fa07cb4f4b985afbd8bd76cbeece3f02ffd855ab07b63bcb8f2dfac0`.

## 2026-07-17 Final-Master AC Recovery Implementation

- The Luo solver now detects only the narrow terminal state seen in both
  robust pilots: the final master tap differs from the incumbent, has already
  been evaluated by every scenario Kocuk oracle, and retains one or more
  nonfinite AC upper rows. It does not inspect or enumerate any other tap.
- Before the final branching certificate, one parallel direct-AC batch is run
  at that master-selected tap using the existing scenario root warm starts. Its
  budget is capped by both the declared per-AC limit and 25% of the remaining
  outer wall. A row replaces the missing primal row only with finite objective,
  balance residual at most `1e-6`, and limit violation at most `1e-6`.
  Existing lower rows, CGLP cuts, final master LB, and ambiguity model are
  unchanged.
- A complete recovered scenario vector is aggregated over the same full-L1 TV
  ambiguity set and may improve the incumbent UB. The mandatory multi-node
  Kocuk certificate is then solved for that updated incumbent. This ordering
  prevents a successful recovery from inheriting a certificate for the stale
  runner-up tap.
- Focused tests cover residual wall debit, parallel scenario ordering, rejection
  of a physically invalid recovery row, recovery-driven incumbent replacement,
  and certificate targeting. The complete Luo budget/decomposition regression
  passes all `54` tests in `597.52 s`. A separate real two-process case5 spawn
  test serializes the new AC tasks, solves both rows, preserves scenario order,
  and passes in `0.931 s`.
- One solver-backed case30 rerun is authorized at the original `2300+300 s`
  split. The final direct AC batch can use at most 60 seconds, leaving at least
  240 seconds for a certificate whose largest completed historical runtime is
  `162.8 s`. This is a tested algorithmic continuation of the master-selected
  oracle, not another budget sweep. Until that artifact passes, the robust
  physical tap-identity gate remains `PARTIAL`.

## 2026-07-17 Robust Training Pilot Closure

- The authorized final run completed at commit `0a4cb39` under the unchanged
  `rho=0.2`, `2300+300 s`, four-worker, one-thread configuration. No heavy BNU,
  pytest, or solver chain overlapped it; one anonymous single-core process near
  minute 24 exited in under 20 seconds without children. The two already known
  single-core ADRC jobs remained constant on the 10-core host, so this artifact
  is used for correctness and closure, not a pristine runtime comparison.
- The predeclared pilot gate is `PASS`. The factorized master, recovered
  incumbent, and independent physical screen all select the same nonzero,
  zero-cost PST vector `(1,0)`. Final LB/UB are
  `7879.632714869898 / 7879.635207298779`, absolute gap `0.0024924289`,
  relative gap `3.16313e-7`, with `gap_tolerance` termination. Algorithm,
  strict Luo, integrated Kocuk-Luo, selected-tap physical status, and tap
  identity all return `PASS`.
- The ninth master oracle first produces four complete lower rows and no AC
  upper rows in `18.32 s`. The new final-master recovery then uses `8.65 s`
  wall and `24.48 s` summed work. All four rows terminate
  `SOLUTION_LIMIT_WITH_SOLUTION`; their objective vector exactly equals the
  independent screen vector, maximum balance residual is `1.106e-12`, and
  maximum limit violation is zero. The resulting robust UB exactly equals the
  screen objective `7879.635207298779`.
- The subsequent certificate targets the updated `(1,0)` incumbent, not the
  stale runner-up. Every scenario solves three nodes with at least one spatial
  branch and `PASS` box coverage. The certificate's selected-tap CGLP contains
  eight multiplier certificates, 4,151 raw dual rows, zero missing rows, and
  maximum residual `5.85715e-10`; certificate wall is `121.04 s`.
- The complete run contains nine master iterations, 196 spatial nodes, 18 CGLP
  cuts, six raw-fallback master cuts, 571 pOBBT rows, and 94,633 raw dual rows;
  overall maximum CGLP residual is `8.08541e-10`. Every required failure,
  timeout, missing-dual, and worker count is zero. One optional cycle-SDP
  solver error is recovered without skipping a cycle; the affected oracle
  retains complete coverage and zero missing rows.
- The artifact's outer `status` intentionally remains `PARTIAL` with
  `publication_status=PARTIAL_NOT_FORMAL_G4`: the training-pilot mathematical
  and physical gate is closed, but no held-out, repeated-seed, cross-instance,
  or formal G4 statistical claim has yet been executed.
- Artifact:
  `pglib_case30_pst2_congestion_stress_m_training-rho0p2-main2300-certreserve300-final-ac-recovery-s1710.json`,
  SHA-256
  `a1cbde86cc5e8ccd8791f3d36d914fd83b2fff5671d499c15e2d2ec74eda4d1d`.

## 2026-07-17 Formal-G4 Readiness Audit And Stress OOS Design Screen

- The positive four-scenario training closure does not authorize the old frozen
  G4 suite. The audit found four material mismatches: the old case30 plan uses
  a `1 degree` PST step rather than the validated `1.75 degrees`; it samples the
  generic graph-smoothed distribution rather than the mechanism-positive stress
  distribution; its DRO driver does not pass a branching-certificate reserve;
  and its OOS gate requires global nonconvex AC cost closure, whereas the
  case30 feasible incumbents retain large global gaps. In addition, the robust
  `(1,0)` tap coincides with the nominal deterministic tap, making the old rule
  of strict improvement over both SAA and deterministic logically impossible.
  Launching those fingerprints would therefore be blind compute.
- Added a split-capable stress distribution. Each 20-row set contains exactly
  five independently jittered samples around each of the four fixed pilot
  anchors. A sample is the `0.95/0.05` convex mix of its anchor and an
  independent bounded total-preserving profile. Every factor stays in
  `[0.8,1.2]`, total active load is unchanged, `Pd/Qd` share one bus factor,
  and separate seeds produce disjoint hashes. The anchor provenance explicitly
  records that this is a post-pilot operational stress distribution rather than
  an unconditional forecast-error model.
- A one-batch resource probe first established the numerical schedule. With
  `10 s` per fixed-tap AC solve, 37 of 40 rows were feasible; the three remaining
  rows all closed under a `30 s` retry. The candidate `(1,0)` reduced the batch
  `CVaR_0.95` by `0.08159` while increasing mean cost by only
  `3.87e-6`, so the predeclared 12-by-20 design split was authorized.
- The full design split completes 480 final physical rows. Thirty unresolved
  first-pass rows close under the same longer retry. Two feasible but visibly
  poor local incumbents initially create opposite 60-70 unit policy outliers.
  A direction-independent quality rule flags any same-scenario adjacent-tap
  difference above `1.0`, recomputes both taps, and keeps the lower physical
  incumbent for each tap. Four extra solves remove both flags; the final maximum
  pair difference is `0.351172`, maximum balance residual is `1.876e-12`, limit
  violation and worker failures are zero.
- The final screen is strongly positive for protocol redesign. All 12 batches
  favor `(1,0)` over SAA `(1,-1)` in conditional `CVaR_0.95`; the paired mean
  difference is `-0.083116`, 95% CI `[-0.088230,-0.078002]`, and paired
  `d_z=-10.326`. Pooled mean cost rises only `3.546e-6`, far below the 2% cap.
  The artifact remains honestly `PARTIAL`: none of the time-limited AC costs is
  globally certified, this is a design-CALIBRATION split, and
  `formal_g4_authorized=false`. Artifact:
  `pglib_case30_pst2_congestion_stress_oos_design_screen-cal12x20-s2026071811.json`,
  SHA-256
  `76d201d81aaaeb371bcbf6018f01c5c5456bf9434effa48a3a08b461af9c44e4`.
- The next heavy gate is not the 20-scenario formal run. First pass the
  branching-certificate reserve through the DRO execution surface, then run one
  eight-scenario solver-backed M pair at `rho=0` and `rho=0.2` on a fresh TRAIN
  seed. Only exact tap recovery plus algorithm/strict/integrated/certificate
  `PASS` authorizes formal protocol replacement and publication-scale compute.
- The reserve is now part of `DROTrainingSolverConfiguration`, checkpoint
  identity, `run_matpower_dro_experiment`, and the DRO CLI, and is passed
  unchanged to the Luo solver. The legacy frozen G4 command still resolves to
  zero reserve and remains blocked rather than being silently reinterpreted.
  The congestion-stress training runner now has an explicit distribution
  preflight mode bound to the committed design-screen hash; its default legacy
  four-anchor behavior and artifacts are unchanged. Thirty focused
  congestion/DRO/G4 tests pass before any eight-scenario solve is launched.

## 2026-07-17 Eight-Scenario Distribution Training: Rho Zero

- The first authorized eight-scenario M gate uses fresh TRAIN seed
  `2026071911`, exactly two independently jittered rows per fixed stress regime,
  four spawn workers with one solver thread each, and a `4700+500 s` main/
  certificate schedule. No other heavy Python, BNU, pytest, or solver workload
  overlaps it.
- The run closes in one attempt after `4880.28 s`. It selects the expected
  nonzero zero-cost tap `(1,-1)` with final master at the same point, LB/UB
  `7877.047928194493 / 7877.0491322429025`, absolute gap `0.00120405`, relative
  gap `1.52855e-7`, and `gap_tolerance` termination. The selected tap has a
  physical AC row in every scenario.
- Algorithm, strict Luo, integrated Kocuk-Luo, and the final branching
  certificate all report `PASS`. The run executes nine master iterations, 414
  main spatial nodes plus 24 certificate nodes, 19 CGLP cuts, 1,618 pOBBT rows,
  and 209,001 raw dual rows. The minimum certificate tree has three nodes; with
  eight scenarios, all certificate trees contribute exactly 24 nodes. Maximum
  CGLP residual is `3.069e-9`.
- Every required leaf recourse, feasibility, certificate, timeout,
  missing-dual, and worker failure count is zero. One optional cycle-SDP solver
  error is recovered with zero skipped cycles. The preflight gate is `PASS`, but
  the enclosing artifact remains `PARTIAL_NOT_FORMAL_G4` and
  `formal_g4_authorized=false` because this is a solver-scale TRAIN gate, not a
  frozen formal split.
- This exact closure authorizes the matching `rho=0.2` row under the same
  eight-scenario fingerprint and `4700+500 s` schedule. No 20-scenario or formal
  G4 run is yet authorized.
- Artifact:
  `pglib_case30_pst2_congestion_stress_distribution_m_training-n8-s2026071911-rho0p0-main4700-certreserve500.json`,
  SHA-256
  `2d07f79ef7329a9ec3504401211def5638540d8e840cdd501ab1762c7bfe905d`.

## 2026-07-17 Eight-Scenario Distribution Training: Rho 0.2 Diagnostic

- The matching `rho=0.2` run uses the identical eight-scenario fingerprint,
  four-worker execution, and `4700+500 s` schedule. It closes with algorithm,
  strict Luo, integrated Kocuk-Luo, physical selected-tap coverage, and final
  branching certificate all `PASS`; all required failure counts are zero.
- The policy preflight remains `PARTIAL`. The terminal master selects the
  expected `(1,0)` tap with LB `7879.911171565711`, but the incumbent remains
  `(1,-1)` with UB `7879.926437432068`. The relative outer gap is nevertheless
  only `1.937e-6`, so this is not a lower-bound or master-cut failure.
- The cause is isolated to terminal scenario index 4. At `(1,0)`, its Kocuk
  lower bound is `7871.706122`, while the local AC feasible incumbent is
  `7928.756160`, a gap above 57. The other seven terminal AC gaps are below
  `0.0015`. Existing final-master recovery runs only for nonfinite AC upper
  bounds, so it records `NOT_NEEDED` and cannot replace this finite but visibly
  poor incumbent.
- No 20-scenario or formal run is authorized. The next action is a narrow,
  direction-independent extension: retry terminal-master rows whose relative
  AC upper/lower gap exceeds the declared outer tolerance, retain a recovered
  row only when it is physical and strictly improves the incumbent, then rerun
  this exact `rho=0.2` fingerprint.
- Artifact:
  `pglib_case30_pst2_congestion_stress_distribution_m_training-n8-s2026071911-rho0p2-main4700-certreserve500.json`,
  SHA-256
  `6bf861f57eb39c76fcd7418fb879b8e8f7eaea54f1f3516fa7cb18e9b9808e90`.

## 2026-07-17 Finite Terminal-AC Quality Recovery

- Final-master recovery now uses the same relative-gap normalization as the
  outer Luo loop. A latest scenario row is flagged without tap-direction or
  answer-specific logic when its AC upper bound is missing/nonphysical, or when
  `max(0,U_s-L_s)/max(1,abs(U_s))` exceeds the declared outer tolerance.
- Only flagged scenarios are submitted. Missing-upper recovery keeps the fast
  first-feasible solve; finite-quality recovery removes `SolutionLimit=1` so
  the fixed-tap nonconvex AC solver can improve its incumbent within the
  residual reserve. A recovered row is merged only when it is physical and
  strictly improves the prior objective. Worse or invalid rows cannot overwrite
  a valid incumbent.
- Recovery diagnostics now record the trigger reason, requested scenario
  indices, and actually improved indices. An end-to-end two-scenario test proves
  that one finite bad row is selected alone, the improved robust upper bound
  switches the incumbent to the terminal master tap, and the subsequent spatial
  branching certificate targets that updated tap. Existing missing-upper,
  residual-budget, spawn ordering, and invalid-merge behavior remain covered.
- The two full Luo test modules pass 58 tests; their one spawn-process row is
  rerun outside the restricted sandbox after the sandbox denies macOS semaphore
  access. Thirty congestion-stress, DRO, CLI, and G4 protocol tests plus both
  eight-scenario artifact tests also pass. This authorizes only an exact repeat
  of the failed `rho=0.2` fingerprint.

## 2026-07-17 Rho 0.2 Quality-Recovery Repeat

- A direct 60-second probe on terminal scenario index 4 and tap `(1,0)` returns
  physical objective `7871.707523`, only about `1.8e-7` relatively above the
  Kocuk lower bound. Balance residual is `8.18e-13` and limit violation is zero,
  providing a positive mechanism check before the full repeat.
- The exact eight-scenario repeat confirms the mechanism. Final recovery flags
  only scenario 4, improves its objective from `7928.756160` to `7871.707523`,
  and switches both incumbent and final master to expected nonzero zero-cost tap
  `(1,0)`. LB/UB are `7879.911524 / 7879.912745`, relative gap is `1.550e-7`,
  strict Luo is `PASS`, and every selected-tap AC row is physical.
- Integrated status remains `PARTIAL`, so this is not closure. The certificate
  starts its own first-solution AC solve and again records `7928.756160` for
  scenario 4. Its spatial tree reaches seven nodes with complete box coverage
  but cannot close that artificial upper/lower gap; the other seven certificate
  scenarios pass. This isolates objective-bound reuse between recovery and the
  final certificate as the remaining certificate defect.
- One main-loop oracle at discarded tap `(-1,1)` reports one missing-dual leaf,
  but only its complete root-first CGLP enters the master. No active cut uses the
  incomplete refinement, `missing_dual_row_count=0`, and strict Luo is `PASS`.
  This is a nonbinding all-oracle diagnostic, not a cut-backing dual failure;
  the gate currently conflates the two and therefore also remains conservative.
- Artifact:
  `pglib_case30_pst2_congestion_stress_distribution_m_training-n8-s2026071911-rho0p2-main4700-certreserve500-quality-recovery.json`,
  SHA-256
  `db483b1e5822d7823004adc4035c9cd440667c5f2e03ebdd2c260b6d8d82a32e`.

## 2026-07-17 Certificate Incumbent Handoff

- A ceiling-only probe is negative: imposing the recovered objective ceiling
  without its primal point finds no feasible solution in 60 seconds. This rules
  out a blind objective-bound patch and confirms that the recovered AC state,
  not only its scalar objective, must cross the recovery/certificate boundary.
- Terminal recovery now converts every strictly improved physical AC result to
  a `MatpowerACOPFWarmStart`. The matching certificate scenario receives both
  that primal point and a ceiling equal to its known upper bound plus a small
  numerical margin. Other scenarios receive neither, so established certificate
  behavior is unchanged. The spatial solver accepts an explicit AC warm start
  and otherwise retains its existing Kocuk-root warm-start fallback.
- The two-stage AC probe succeeds exactly as intended: quality recovery obtains
  `7871.707523`; the certificate AC solve accepts the same point in `0.00034 s`
  with `SOLUTION_LIMIT_WITH_SOLUTION`, balance residual `7.40e-13`, and zero
  limit violation. A complete scenario-4 spatial certificate then passes at
  three nodes and one branch under the original seven-node cap, with box
  coverage `PASS`, LB/UB `7871.706218 / 7871.707523`, relative gap `1.657e-7`,
  and zero missing leaves. Increasing the node cap is unnecessary.
- The training gate's dual count is corrected by mathematical ownership. It now
  requires zero missing leaves among cut-backing oracles, which are exactly the
  oracles audited by strict Luo. All-oracle missing leaves remain reported as
  nonbinding diagnostics. Missing dual rows remain a hard zero requirement, and
  no incomplete optional refinement can enter the master.
- Ninety-eight focused Luo, wall-budget, stress-distribution, DRO, CLI, and G4
  tests pass. The single spawn-context row is denied only by the restricted
  sandbox's macOS semaphore policy and passes unchanged outside that sandbox.
- With the failed AC, full spatial certificate, and gate semantics each tested
  on the exact offending rows, one final repeat of the same eight-scenario
  `rho=0.2` fingerprint is authorized. No larger experiment is authorized.

## 2026-07-17 Eight-Scenario Robust Training Closure

- The final exact repeat passes the complete training gate in `4943.24 s`.
  Incumbent and final master both select expected nonzero zero-cost tap `(1,0)`.
  LB/UB are `7879.911426088642 / 7879.912745033903`, absolute gap is
  `0.00131895`, relative gap is `1.674e-7`, and termination is `gap_tolerance`.
- Final recovery flags only scenario 4, improves its physical AC objective to
  `7871.707523148211`, and records `PASS`. Exactly one recovery warm start and
  objective ceiling enter the certificate. Scenario 4 then passes at three
  nodes rather than stalling at seven; all eight certificate trees use three
  nodes, at least one branch, complete box coverage, zero missing leaves/rows,
  physical AC residuals below `1e-12`, and zero limit violation.
- Algorithm, strict Luo, integrated Kocuk-Luo, branching certificate, physical
  tap coverage, and distribution training preflight all report `PASS`. The run
  contains nine master iterations, 426 main plus 24 certificate spatial nodes,
  18 CGLP cuts, 1,780 pOBBT rows, and 205,650 raw dual rows. Maximum CGLP
  certificate residual is `1.298e-9`; every hard failure count is zero.
- One missing-dual leaf remains in the already identified unused refinement at
  discarded tap `(-1,1)`. It backs no cut, while cut-backing missing leaves and
  all missing dual rows are zero. It remains explicitly reported as a
  nonbinding diagnostic rather than being erased.
- This closes the paired eight-scenario TRAIN preflight: `rho=0` selects
  `(1,-1)` and `rho=0.2` selects `(1,0)`, both with full Kocuk-Luo and final
  spatial-certificate closure. The artifact still has top-level
  `PARTIAL_NOT_FORMAL_G4` and `formal_g4_authorized=false`; the next gate is to
  freeze the replacement formal protocol before any larger CALIBRATION/TEST
  execution.
- Artifact:
  `pglib_case30_pst2_congestion_stress_distribution_m_training-n8-s2026071911-rho0p2-main4700-certreserve500-incumbent-handoff.json`,
  SHA-256
  `0f1479c4f46d8e42a0111a613f8d5dafd082731e4a2f5c42fe0c6da37c019c7c`.

## 2026-07-18 Replacement Formal Protocol Freeze

- The old G4 registrations remain immutable and blocked. A separate
  `case30_stress_dro_formal_v1` protocol now binds the exact case30 network,
  cycle branches `(0,17)`, zero direct tap cost, three-position domains,
  `1.75 degree` PST steps, the committed physical/design screens, and the two
  fully closed eight-scenario Kocuk-Luo TRAIN artifacts by SHA-256.
- The fixed policies are SAA `(1,-1)` at `rho=0` and DRO `(1,0)` at `rho=0.2`.
  The exhaustive nominal physical screen also selects `(1,0)`, so deterministic
  versus DRO is an exact policy-identity statement rather than an impossible
  strict-superiority test or a second set of duplicate AC solves.
- Formal CALIBRATION is frozen at 20 independent batches by 20 scenarios from
  seed `2026072111`. Only physical/quality completion, mean-cost increase at
  most `2%`, and a strictly negative mean and paired 95% upper CI for batch
  `CVaR_0.95(DRO)-CVaR_0.95(SAA)` authorize TEST. A failed CAL gate terminates
  without consuming TEST.
- Held-out TEST is frozen at 36 by 20 from seed `2026073111`. Its paired design
  power is `0.830665` at `|d_z|=0.5`. The plan proves 1,120 formal factor hashes
  are unique and disjoint from the eight TRAIN rows and all 240 prior design
  rows. Mandatory first-pass work is 800 CAL plus 1,440 TEST AC solves.
- The OOS quality protocol is symmetric and predeclared: 10-second first pass,
  30-second physical/gross-pair retry, and 60-second recomputation of both
  policies on the union of their current empirical CVaR tails. Tail membership
  and any absolute pair difference above `1.0` iterate for at most three rounds;
  only lower physical incumbents survive. This supports a feasible-incumbent
  operational-cost claim, not a false global nonconvex AC-optimality claim.
- Batch-atomic checkpoints bind the plan fingerprint and git commit. The
  executor automatically advances to TEST only after positive CAL. Seven new
  protocol/quality tests and 30 existing congestion/DRO/G4 tests pass. Frozen
  plan fingerprint:
  `c7589a343e7ffb87c3558659ff51528bccd99d3f1a941423ba7da820e3592435`.

## 2026-07-18 Formal CALIBRATION And Held-Out TEST

- The frozen run starts from clean commit `ae89018`, uses no resume, and does
  not inspect TEST before CAL closes. CAL completes all 20 by 20 batches with
  physical and tail-quality status `PASS`, zero worker failures, and 866 total
  AC calls. All 20 batch `CVaR_0.95` differences favor DRO.
- CAL candidate-minus-SAA tail difference is `-0.08988295` on average with 95%
  CI `[-0.09497397,-0.08479193]` and `d_z=-8.26288`. Mean cost rises by only
  fraction `3.4590e-6`; maximum paired objective difference is `0.35416`,
  maximum balance residual is `1.7531e-12`, and limit violation is zero. This
  satisfies every frozen condition and alone authorizes TEST.
- The untouched 36 by 20 TEST then closes all 1,440 final AC rows and 1,598
  calls with zero worker failures. All 36 batch tail differences are negative.
  The paired mean is `-0.08501666`, 95% CI
  `[-0.08842715,-0.08160617]`, and `d_z=-8.43441`; mean-cost increase fraction
  is `3.5275e-6`. Maximum balance residual is `1.9228e-12`, limit violation is
  zero, and the final maximum paired difference is `0.35520`.
- Every final empirical tail row receives the symmetric 60-second quality
  treatment. Thirty-five TEST batches stabilize in one terminal round and one
  in two. The checkpoint recomputes exactly to the stored CAL/TEST summaries.
  Zero rows are globally cost-certified, so the result is correctly scoped as
  formal held-out physical-incumbent evidence rather than global nonconvex
  ACOPF optimality.
- Raw artifact:
  `pglib_case30_pst2_dro_stress_formal-v1-s2111-s3111.json`, SHA-256
  `8f910c4969135228e66564174eaec333d2fc4024e785c12b54cc83b11e95e283`.
  Full checkpoint SHA-256:
  `c9d7fa35cff482fff05e197f21805d65f2ea6334d2da2e3506af2c4c21625697`.
  Scenario-manifest SHA-256:
  `3da28e832e927bff802362176bc1b7d0f2b6b12634534f279f2c99592405d46d`.
- This closes the case30 stress-DRO held-out value gate. It materially improves
  the paper package but does not by itself close cross-case transfer,
  scenario-count sensitivity, method ablation, or repeated timing.

## 2026-07-18 Twelve-Scenario TRAIN Scale Gate

- A fresh TRAIN seed `2026080111` gives 12 balanced stress draws, three per
  regime. The all-nine-tap AC pre-screen solves 108 rows at 30 seconds and then
  recomputes `(1,-1)` and `(1,0)` on all 12 scenarios at 60 seconds. All rows
  are physical; maximum balance residual is `1.636e-12`, limit violation and
  worker failures are zero. At the only trained radii, `rho=0` selects
  `(1,-1)` with margin `0.025124` and `rho=0.2` selects `(1,0)` with margin
  `0.016717`. Screen SHA-256:
  `7ae8401167c8f80e6fc5ef2d41a9fccefe5132e73d2ae8f2901552ce33db1a83`.
- The first `rho=0` solver-backed run uses a `7400+800 s` main/certificate
  schedule. It selects expected `(1,-1)`, reaches gap tolerance with LB/UB
  `7876.6799807 / 7876.6815002` and relative gap `1.929e-7`, and reports
  algorithm, strict Luo, integrated Kocuk-Luo, physical selected-tap coverage,
  and branching certificate all `PASS`.
- The wrapper alone remains `PARTIAL` because its old derived counter reports
  one cut-backing raw-dual missing leaf. The offending discarded tap `(-1,1)`
  oracle has a complete four-region leaf-parametric bundle with status `PASS`;
  its active refinement cut has 27 CGLP certificates, zero missing dual rows,
  and the run-wide strict Luo gate passes. Thus this is a diagnostic ownership
  mismatch, not permission to ignore an incomplete cut.
- The counter now mirrors `_oracle_supports_cglp`: a raw missing leaf contributes
  only when no complete parametric bundle covers the frontier. The all-oracle
  raw count remains visible. Sixty-nine Luo/budget/artifact tests plus 53
  subtests pass, including explicit covered-versus-uncovered cases. One exact
  `rho=0` rerun is authorized; `rho=0.2` remains blocked until that wrapper gate
  also passes. Diagnostic artifact SHA-256:
  `047022b78bd1ec2fc09adbde0d1b1d9bcee05b49472cf8fb3b86bf10455fc94e`.
- The exact rerun passes the complete wrapper without exception. It selects
  `(1,-1)`, closes LB/UB at `7876.6801983 / 7876.6815002` with relative gap
  `1.653e-7`, and records algorithm, strict Luo, integrated Kocuk-Luo,
  selected-tap physical coverage, and branching certificate all `PASS`. Nine
  master iterations use 668 spatial nodes, 18 CGLP cuts, 2,489 pOBBT rows, and
  299,094 raw dual rows; all hard failure counts, missing dual rows, uncovered
  cut-backing leaves, and worker failures are zero. Wall is `7782.56 s`.
- Passing artifact:
  `pglib_case30_pst2_congestion_stress_distribution_m_training-n12-s2026080111-rho0p0-main7400-certreserve800-covered-parametric-accounting.json`,
  SHA-256
  `47a0918c6356e030e4a73394e875f1adc6e3005987fe00a002a02b7b897db4be`.
  This authorizes only the matching `rho=0.2` run on the same 12-row
  fingerprint and budget schedule.

## 2026-07-18 Native SOCP Cut Transfer

- The scale blocker is now stated narrowly: valid root/anchor cuts do not
  transfer enough lower-bound strength across PST combinations. A two-PST
  three-tap M diagnostic can visit 9/9 combinations, while the prior four-PST
  13-tap CGLP screen lifts only 1/28,561 combinations above the global floor.
  pOBBT row count is not treated as evidence of master strength.
- The chosen response preserves the Kocuk-Luo model. A new CLARABEL canonical
  dual selector reconstructs the affine parameter RHS, freezes the CVXPY/
  CLARABEL matrix-sign contract, resolves the native dual face, minimizes a
  block-gauge-centered coefficient Linf norm, and maximizes support at a
  declared reference. Stationarity, cone membership, anchor face, source dual,
  and a conservative numerical margin are audited. The baseline cut remains in
  every returned bundle.
- Root optimal-face Pareto rows are valid and can improve an unvisited reference
  by more than `2.23e5` in the minimal case5 diagnostic, but a root-only prepass
  still visits 9/9 taps because the root SOCP itself lies below the AC incumbent.
  This rules out claiming root Pareto selection alone as the scale mechanism.
- The implemented transfer mechanism reuses the completed Kocuk spatial leaf
  boxes. At each current master point it resolves the same parameterized
  complete-recourse SOCP in every inherited leaf, builds baseline and native
  selected all-`y` rows, and applies the ordinary Luo CGLP and ambiguity LP.
  It performs no AC solve, new spatial branch, or Cartesian tap generation.
- On the direct eight-leaf case5 partition, reference `(1,-1)` gives baseline/
  selected CGLP values `15021.8013477342 / 15021.801243005228`; all eight native
  rows pass. The existing test checks both CGLPs against all nine independent
  fixed-tap AC objectives while patching `tap_vectors()` to fail. Separate unit
  tests prove baseline retention, native KKT residuals, fractional-product-
  simplex validity, factorized M control flow, and the cut-transfer matrix.
- A real M integration run used one reference round after the `(0,0)` oracle.
  It solved eight inherited leaves in `2.1764 s`, installed one baseline
  partition-reference CGLP, and moved the master reference from `(1,-1)` to
  `(1,1)`. The one-round cap then allowed a second full oracle. Two native rows
  failed on that different inherited tree, and the run ended
  `PARTIAL / iteration_limit` with two of nine taps evaluated, LB/UB
  `14819.0219653 / 17551.8909208`. Strict and integrated structural checks pass,
  but this is not objective closure and is not a positive scale result.
- Experiment APIs now expose `partition_reference_max_rounds` through the
  publication matrix and DRO training paths. Result and publication ledgers
  distinguish reference rounds, master cuts, inherited-leaf SOCP solves,
  selection failures, and wall time; a failed enabled reference round forces
  overall `PARTIAL` even when a valid baseline cut is retained.
- Status remains `PARTIAL`. The next authorized run is one pre-screened nonzero
  4-PST x 3-tap or 3-PST x 5-tap gate with enough reference rounds to screen
  successive master points. It must match independent B1, pass every strict/
  integrated/AC/certificate audit, visit at most 30% of combinations, and carry
  the baseline/Pareto/inherited-partition transfer matrix. Hybrid MISOCP master
  embedding is deferred and must not be introduced unless this pure path fails
  the declared gate.

## 2026-07-19 Source-Anchor Pareto Correction

- The first inherited-partition implementation re-anchored every leaf SOCP at
  the current master point and then selected a reference dual at that same
  point. The baseline CGLP was useful, but the optimal-face selection was
  nearly degenerate: on the direct case5 partition its baseline/selected values
  were `15021.8013477342 / 15021.8012430052`. The active formulation now keeps
  that re-anchored complete-recourse baseline but moves Pareto selection back
  to the original Kocuk source anchor. Two native families target the current
  master point and the analytic product-simplex core.
- The dual selector is now lexicographic. Phase one minimizes the centered
  coefficient Linf norm; phase two maximizes reference support under an
  explicit one-percent near-minimum Linf cap. This removes the unbounded-ray
  failure caused by using only a tiny Linf penalty. CLARABEL
  `InsufficientProgress` is accepted only when its primal residual, dual
  residual, and primal-dual objective gap pass explicit numerical certificates.
  One previously rejected selector had residuals `1.55e-11 / 6.33e-14` and
  objective gap `1.25e-9`; all independent KKT, cone, face, cap, and margin
  audits still apply after recovery.
- On the eight-leaf case5 source partition, current/core selection now returns
  all rows with zero failures and remains valid against all nine independent AC
  objectives while `tap_vectors()` is patched to fail. The cut-transfer matrix
  now records both source-anchor families, their envelope, the re-anchored
  partition baseline, and the full transfer envelope rather than treating the
  old same-point selected row as the active Pareto family.
- A real one-scenario case5 M run starts at `(0,0)`, uses zero tap cost, and
  stops at gap tolerance after two full Kocuk/AC oracles and six inherited-
  partition reference rounds. It selects independent B1 truth `(-1,1)` with
  LB/UB `15004.650478549454 / 15004.650508221739` and relative gap
  `1.97754e-9`. The run installs 18 reference master cuts, performs 60 inherited
  leaf SOCP solves, and has zero selection and reference-round failures;
  algorithm, strict Luo, and integrated Kocuk-Luo statuses are `PASS`.
- This is minimal main-loop closure, not the formal transfer gate. Only `2/9`
  taps receive full oracles, but full-oracle plus pure reference points touch
  `8/9` of the tiny domain, and the separate final branching certificate was
  disabled for this bounded diagnostic. Status remains `PARTIAL / NOT
  SCALABLE`: the pre-screened 4-PST x 3-tap or 3-PST x 5-tap gate must keep both
  full-oracle and all-pure-reference coverage at or below 30%, match B1, pass
  every final certificate, and complete the registered ablation before any
  non-enumerative claim.

## 2026-07-19 Additive Fractional Reanchoring

- The remaining minimal-case weakness was successive screening at six pure
  master references. A pure product-simplex extension now re-anchors each leaf
  of the first complete inherited Kocuk partition at the analytic core and at
  every single-block face before another pure reference is requested: block
  `p` is fixed to level `k`, while all other PST blocks remain uniform. The
  family size is `1 + sum_p K_p`; it never constructs the `prod_p K_p` domain
  and contains no complete pure tap vector for multi-PST cases. The resulting
  native SOCP dual rows pass through the unchanged Luo CGLP and ambiguity
  aggregation.
- On the direct two-PST case5 partition, six block-face CGLPs produce a lower-
  bound envelope from `14961.075` to `15002.195` over all nine pure taps. They
  require no pure AC or spatial solve. The active implementation installs this
  additive family once from the first complete partition, retains the current-
  point baseline and both source-anchor Pareto families, and reports the
  fractional-cut and combined pure-touch counts explicitly.
- The same bounded real M run still selects independent truth `(-1,1)` with
  LB/UB `15004.650478549454 / 15004.650508221739` and relative gap
  `1.97754e-9`, while reference rounds fall from six to one. It uses two full
  oracles, 10 reference master cuts including seven fractional cuts, 45
  inherited-leaf SOCP solves, zero selection failures, and zero failed rounds.
  Full-oracle plus pure-reference coverage falls from `8/9` to `2/9`.
- A final `220 s` bounded rerun reserves 20% for the branching certificate and
  preserves the same tap, bounds, cuts, solves, and zero-failure counts. The
  three-node final branching certificate is `PASS`; maximum AC balance
  residual is `7.989e-12` and limit violation is zero. Algorithm, strict Luo,
  integrated Kocuk-Luo, branching, and AC checks therefore all close on the
  minimal system.
- This is a substantive transfer improvement but remains `PARTIAL` for the
  declared scale claim. At this node the minimal conservative pure-touch
  fraction was `2/9 = 22.2%`, but no 4-PST x 3-tap or 3-PST x 5-tap gate or
  registered ablation had run. The next section supersedes the ablation status;
  no hybrid master has been introduced.

## 2026-07-19 Registered Pure Transfer Ablation

- Added the solver-level `partition_transfer_mode` contract and threaded it
  through publication/small-case entry points. The four immutable rows are:
  original M `baseline` with no cross-tap partition transfer; `pareto` with the
  current-point baseline and original-anchor selected duals; `fractional` with
  the baseline and additive core/block-face re-anchors; and `full` with all
  families. They share the same `(0,0)` start, 420-second/12-iteration limit,
  Kocuk/Luo settings, and external B1 truth.
- The first draft incorrectly called repeated current-point re-anchoring the
  baseline. That row touched `9/9` through pure references and was rejected as
  an invalid comparator. The corrected baseline disables all inherited-
  partition transfer and closes only after nine full Kocuk/AC oracle calls in
  `330.731 s`.
- The immutable artifact
  `pglib_case5_pst2_partition_transfer_ablation.{json,md}` is `PASS`. All four
  rows select nonzero B1 truth `(-1,1)`, share LB/UB
  `15004.650461628215 / 15004.650508221739` and relative gap `3.105e-9`, and
  pass strict Luo and integrated Kocuk-Luo. Pareto needs two full oracles plus
  six pure references (`7/9`, `112.113 s`). Fractional and full need two full
  oracles plus one pure reference (`2/9`, `101.552/108.035 s`). Full therefore
  reduces full oracle calls from nine to two and conservative pure coverage
  from 100% to 22.2% without a Cartesian active path.
- The matched-source artifact
  `pglib_case5_pst2_matched_cut_transfer_matrix.{json,md}` excludes later-oracle
  rows from the source master and compares one partition baseline, two Pareto
  rows, and seven fractional rows against the same `(0,0)` cut pool. Both
  certificate and unvisited-strength statuses are `PASS`: fractional/full lift
  all `7/7` unvisited taps by `58.958` to `2256.805`, and all rows have zero
  violation against nine independent fixed-tap AC objectives.
- The Pareto family has no measurable marginal lift on these seven unvisited
  points (`0/7`). This negative ablation is retained rather than tuned away.
  The minimal gain is attributed to native SOCP core/block-face re-anchoring;
  Pareto remains solver-backed and available for the formal scale test but is
  not credited by the current evidence. Hybrid remains
  `NOT_RUN_THEORY_PURITY`.
- This closes the registered minimal ablation, not the publication-scale claim.
  A pre-screened 4-PST x 3-tap or 3-PST x 5-tap artifact must reproduce the
  <=30% coverage/oracle reduction, B1 match, matched-family matrix, strict/
  integrated/final branching/AC certificates, and formal ablation before the
  method can be called scalable.

## 2026-07-19 Native Dual-Feasible Core Transfer

- The prior source-optimal Pareto family was valid but remained weak away from
  its anchor. Tests over the real inherited case5 leaves showed that changing
  the normalized Linf weight did not remove this restriction. The main issue
  was therefore the source-optimal-face constraint, not pOBBT quantity, solver
  status handling, or a missing hybrid master.
- The active selector now keeps every source baseline row and adds a second row
  from the same native parameterized SOCP dual-feasible set. The new row keeps
  stationarity, dual-cone membership, and the source weak-duality upper cap but
  releases the source-support lower face, then maximizes support at the analytic
  product-simplex core with a normalized Linf tie term. Since the selector
  enters only the canonical RHS/objective offset, this dual feasible set is
  common to all `y`; the resulting affine row is globally valid. No second-
  stage physics, Kocuk partition, Luo CGLP, or first-stage master model changes.
- The original source-optimal selector and certified minimum-Linf baseline are
  retained for diagnostics. Any failed secondary objective is recorded as a
  fallback rather than hidden. The full partition round requires zero fallback,
  zero selection failure, and zero CGLP failure. The active source pool uses
  only one fractional core reference and no pure current-master reference
  sweep. The additive `1 + sum_p K_p` core/block-face re-anchor family remains
  unchanged.
- The regenerated matched-source artifact
  `pglib_case5_pst2_matched_cut_transfer_matrix.{json,md}` is `PASS`. It freezes
  the first `(0,0)` source master, contains one partition baseline, one native
  dual-feasible core row, and seven additive rows. The core row lifts `4/7`
  unvisited pure taps; fractional/full lift `7/7` by `58.958` to `2391.419`.
  All rows are below nine independent fixed-tap AC objectives, with maximum
  truth violation `0` and failures/selection failures/fallbacks `0/0/0`.
- The real M path terminates at gap tolerance after two of nine full Kocuk/AC
  oracles. It selects `(-1,1)`, exactly matching independent B1, with LB/UB/truth
  `15004.650461628215 / 15004.650508221739 / 15004.650508221732` and relative
  gap `3.105e-9`. Algorithm, strict Luo, and integrated Kocuk-Luo are all
  `PASS`; the active path does not materialize the Cartesian tap domain. Hybrid
  remains `NOT_RUN_THEORY_PURITY`.
- The earlier minimal four-mode ablation artifact is retained as historical
  source-face evidence and is not relabeled as the current selector ablation.
  Repeating it would add about eleven minutes of small-case evidence without
  addressing the scale blocker, so this node prioritizes the matched-source
  proof. A current-selector ablation and the pre-screened 4-PST x 3-tap or
  3-PST x 5-tap gate are still required. Until that gate matches B1, passes all
  strict/integrated/branching/AC certificates, and stays at or below 30% full
  and combined pure-tap coverage, status remains `PARTIAL / NOT SCALABLE`.

## 2026-07-19 Formal 4-PST x 3-Tap Truth Pre-Screen

- The first low-cost candidate, case5 with four PSTs on branches
  `(5,2,0,1)`, was rejected before any M run. Its network cycle rank is two,
  so four phase-shift decisions are not identifiable in independent cycle
  space. The exhaustive AC audit confirms the structural issue: all `81/81`
  tap rows are physical and the best value is nonzero, but three tap vectors
  survive the strict identity test. The artifact remains honestly `PARTIAL`;
  numerical retuning is not used to disguise equivalent controls.
- The replacement candidate is immutable PGLib v23.07 case14, whose cycle rank
  is seven. Zero-tap loading selects four cycle branches `(1,2,0,3)`, with
  endpoints `(1-5,2-3,1-2,2-4)`, and every tap domain is `(-1,0,1)` with zero
  direct tap cost. The independent B1 audit materializes all 81 combinations
  only for truth certification.
- The case14 B1 audit is `PASS`: all 81 AC rows pass physical checks, 70 are
  globally optimal within their solve limits and 11 retain bound-certifying
  time-limit incumbents. It certifies the unique nonzero tap
  `(-1,-1,1,1)` with truth `2176.139429978297`, global lower bound
  `2176.1394139893723`, relative gap `7.347e-9`, and winner-dominance margin
  `0.13789657`. Maximum balance residual is `6.783e-11` and maximum limit
  violation is zero.
- The B1 path exposed a resource-contract omission: the exhaustive AC solves
  did not inherit the declared comparison core budget and Gurobi auto-selected
  nearly all host cores. Deterministic B1 now passes an explicit AC solve option
  derived from the common resource profile and reports the actual thread cap.
  Sixty truth-audit/publication tests plus 37 subtests pass; the rerun measured
  about `399%` process CPU under a declared four-core budget.
- Evidence artifacts are
  `pglib_case5_pst4_comparators_transfer-pst4-tap3-b1-prescreen.{json,md}` and
  `pglib_case14_pst4_comparators_transfer-pst4-tap3-b1-prescreen.{json,md}`.
  The case14 benchmark wrapper is intentionally `PARTIAL` because this
  pre-screen contains B0/B1 but no algorithm row; its embedded B1 truth audit
  is `PASS`. This authorizes one bounded case14 M preflight compared against
  the frozen B1 evidence; placement is recomputed by the same predeclared
  zero-tap-only rule because strict reference loaders do not accept a
  B0/B1-only wrapper as a complete algorithm artifact. It does not yet
  establish the <=30% scale gate, final branching closure, transfer ablation,
  or scalable status.

## 2026-07-19 Case14 Pure-Transfer Scale Diagnostics

- The first bounded case14 M preflight kept the first-order perspective/pOBBT
  family and spent 45 full Kocuk/AC oracles plus 12 pure reference points. It
  ended `PARTIAL / wall_time_limit` at `(-1,-1,1,0)` with LB/UB
  `2162.421707448 / 2176.277341972`, relative gap `0.636667%`, and combined
  coverage `57/81 = 70.37%`. Strict Luo and integrated Kocuk-Luo passed, but
  this was behaviorally too close to enumeration and is retained as a negative
  scale result.
- A matched B1 transfer matrix isolated the problem. With only the original
  native core row, no dual lift occurred on 78 unvisited taps; current-master
  and core references improved a few targets, but first-order fractional
  re-anchors still left a median unvisited truth gap of about `23.96`. One pure
  reference is now spent per inherited Kocuk partition rather than sweeping one
  source tree, so reference points are distributed across new dual faces.
- The pure parameterized-SOCP hierarchy was raised from first to second order.
  For four three-level PST blocks this means 67 strictly fractional perspective
  anchors and `67 x 8 x 2 = 1072` pOBBT auxiliaries, not 81 pure tap vectors.
  All 1072 rows completed with zero pOBBT solver failure or time limit. At the
  12-oracle diagnostic, the unvisited median truth gap fell from `23.96` to
  `5.72` and the maximum fell from `38.53` to `25.89`; maximum B1 truth
  violation remained zero. This is a positive cut-strength result, not global
  closure.
- The resource-capped `990 s`, three-thread run reallocates the 30% gate to at
  most 18 full oracles and six pure references. It evaluates independent B1
  truth `(-1,-1,1,1)` at oracle 12 and finishes with exactly the same tap and
  AC objective: UB `2176.139429976732` versus truth `2176.139429978297`.
  Full-oracle coverage is `18/81 = 22.2%`; combined full/reference coverage is
  `24/81 = 29.6%`. Strict Luo, integrated Kocuk-Luo, no-Cartesian, pOBBT, AC
  validity, and matched-cut truth-violation checks pass.
- The same run is still `PARTIAL`. Its LB is only `2153.909300006`, leaving a
  `1.02154%` gap; final spatial branching certification was not run. Two source
  partitions also exposed canonical-versus-audited dual differences of
  `2.96e-4` and `1.87e-3`, only `1.4e-7` and `8.6e-7` relative to the recourse
  scale. The selector now uses the declared `1e-6` SOCP consistency scale and
  the lower canonical source support; stationarity, cone, weak-duality, and
  downward certification-margin audits remain unchanged.
- The next pure-theory strengthening extends the first inherited partition's
  exact fractional re-anchors from core plus single-block faces to all faces up
  to interaction order two. Its size is
  `1 + sum_p K_p + sum_{p<q} K_p K_q = 67` here. The implementation caps the
  order below the number of nontrivial PST blocks, so every point retains at
  least one fractional block and cannot become a pure Cartesian tap. These rows
  still come from the same complete-recourse leaf SOCPs, ordinary Luo CGLP, and
  ambiguity aggregation; no hybrid master or engineering no-good patch has
  been added. A heavy closure rerun is pending, so scalable closure and TPWRS
  readiness remain `PARTIAL`.

## 2026-07-19 Case14 Pure Master Closure

- The exact fractional re-anchor order is now declared independently of the
  perspective/pOBBT anchor order. It is still capped at `P-1`, so every exact
  reference retains at least one fractional selector block. The case14 closure
  keeps the 67 order-two perspective anchors and 1072 pOBBT rows while raising
  exact re-anchors from order two (67 rows) to order three (175 rows). No pure
  Cartesian tap, hybrid master, no-good cut, or extra AC reference is added.
- The order-two 18-oracle run improves LB from `2153.909300006` to
  `2165.596904103`, reducing the gap from `1.02154%` to `0.48446%`. The
  order-three 18-oracle run reaches LB `2176.133795342`; all 175 fractional
  rows complete, unvisited-strength passes, and the next master point is the
  independent B1 winner. It remains `PARTIAL / iteration_limit` because that
  winner has not yet been promoted from reference to full oracle.
- The predeclared one-step extension to 19 full oracles closes exactly as
  predicted. M selects unique nonzero truth `(-1,-1,1,1)` with LB/UB/truth
  `2176.139414713177 / 2176.139429976730 / 2176.139429978297`, relative gap
  `7.014e-9`, and termination `PASS / gap_tolerance`. It uses `19/81 = 23.46%`
  full oracles and `24/81 = 29.6296%` combined full/pure-reference taps; the
  truth tap was already a reference, so the nineteenth oracle does not raise
  combined coverage.
- Strict Luo, integrated Kocuk-Luo, matched B1 identity/objective, all 67
  perspective anchors, all 1072 pOBBT rows, all 175 exact fractional CGLP rows,
  no-Cartesian control flow, and unvisited-family strength pass. Reference,
  selection, fallback, pOBBT failure, pOBBT time-limit, and truth-violation
  counters are all zero. This is the first solver-backed non-enumerative master
  closure on the formal 4-PST x 3-tap scale gate.
- Overall status remains `PARTIAL / NOT READY FOR TRANS`. This run intentionally
  set `require_branching_certificate=false`; the final Kocuk spatial branching
  certificate must be integrated into the same immutable artifact, followed by
  a same-source baseline/current-core/order-two/order-three ablation that
  measures oracle reduction. No additional scenario or tap-domain sweep is
  authorized before those two major closure items.

## 2026-07-19 Case14 Integrated Final Certificate

- The matched-matrix schema now records and gates the final Kocuk spatial
  certificate and selected-tap AC audit. A run requesting those checks cannot
  report top-level `PASS` unless `branching_certificate_status=PASS` and every
  scenario has a physical selected-tap AC upper bound with residual and limit
  violation at most `1e-6`. Missing checks force `PARTIAL` in tests.
- The certificate-enabled order-two-perspective/order-three-reanchor run passes
  in one immutable artifact. It selects B1 truth `(-1,-1,1,1)` with LB/UB/truth
  `2176.139414209218 / 2176.139429976730 / 2176.139429978297`, relative gap
  `7.246e-9`, `19/81` full oracles, and `24/81 = 29.6296%` combined full/pure-
  reference taps. Strict Luo, integrated Kocuk-Luo, all cut audits, unvisited
  strength, no-Cartesian, and truth validity remain `PASS`.
- The final spatial certificate solves three Kocuk nodes, executes at least one
  branch, passes box coverage, and takes `86.474 s`. The selected-tap AC audit
  reports maximum balance residual `6.763e-11` and zero limit violation. Total
  four-core wall time is `2223.260 s`; all reference, selection, fallback,
  pOBBT failure, and pOBBT time-limit counters remain zero.
- This clears the integrated Kocuk-Luo/AC/30% closure gate. Overall TPWRS
  status remains `PARTIAL / NOT READY` until the formal family ablation proves
  the oracle reduction against baseline under the declared matched protocol.

## 2026-07-19 Case14 Pure-Family Ablation Closure

- The final ablation uses the same frozen case14 identity, four zero-cost
  cycle PSTs, order-two 67-anchor/1072-row pOBBT pool, B1 truth, `1e-8` gap
  tolerance, four-core resource cap, and 3600-second wall budget. Baseline,
  native current/core Pareto, and order-three fractional-only are isolated in
  separate solver runs; formal full is the immutable certificate-enabled row.
  Hybrid remains `NOT_RUN_THEORY_PURITY` and is not silently credited.
- Baseline and Pareto both finish all 24 declared oracle iterations at the B1
  tap but cannot certify it. Baseline LB/gap are `2153.797242097 / 1.026689%`;
  Pareto LB/gap are `2160.822839757 / 0.703842%`. Their strict Luo, integrated
  Kocuk-Luo, selected-tap AC, 67-anchor/1072-pOBBT, mode isolation, and
  no-Cartesian evidence checks pass with zero strengthening failure.
- Since baseline is still open after 24 calls, it needs at least 25 versus 19
  for full. The conservative oracle-reduction lower bound is therefore `24%`,
  above the predeclared `20%` materiality threshold. This comparison does not
  rely on a baseline timeout; all 24 iterations completed in `1394.138 s`.
- Fractional-only closes at the same 19 calls, tap, LB/UB, and `7.246e-9` gap as
  full. On the formal matched matrix it lifts all `57/57` unvisited taps, with
  minimum/median/maximum lifts `1.704593 / 12.413936 / 41.212309`. Pareto has
  measurable standalone strength: it raises the 24-call dynamic LB by
  `7.025598` and lifts `2/57` unvisited taps, but adds no conditional envelope
  or oracle-count gain over the fractional family. This null marginal result
  is retained rather than promoted into a paper claim.
- `pglib_case14_pst4_pure_transfer_ablation.{json,md}` is `PASS` and recommends
  `BASELINE_PLUS_ORDER3_EXACT_FRACTIONAL_REANCHOR` as the main scalable family.
  The declared case14 pure Kocuk-Luo transfer gate is now complete. Overall
  TPWRS readiness remains `PARTIAL`: standard-case breadth, runtime scaling,
  comparator statistics, and manuscript-level evidence still require work.
- The order controls are now threaded through the shared publication CLI,
  named-case wrapper, benchmark configuration, M solver call, and direct B2
  pOBBT builder. Future campaigns can predeclare the same perspective anchor
  order for B2 and M plus an M-only exact fractional re-anchor order; both are
  recorded in run metadata. Seventy-one publication/matrix tests plus 76
  subtests pass after this integration.

## 2026-07-19 Case30 Rho-0.2 Pure-Transfer Recovery Registration

- The next heavy row is selected from existing positive evidence rather than a
  new tap-domain search. On the frozen 12-scenario case30 TRAIN set, prior
  `rho=0.2` diagnostics already select the prescreened nonzero tap `(1,0)`,
  retain physical AC rows, and reach a sub-`1e-6` numerical gap. Their only
  blockers are leaf-parametric completeness or an exhausted final certificate
  reserve.
- The recovery keeps the identical `8200 s` outer budget, `7400 s` main phase,
  `800 s` final certificate reserve, four workers, and seven-node Kocuk limit.
  It adds exactly one `fractional` partition-reference round with order-one
  perspective and order-one exact re-anchors. Two three-level PST blocks give
  seven strictly fractional references; there is no pure-tap product, hybrid
  master, no-good cut, or added wall time.
- The case30 training runner now exposes and records these hierarchy controls.
  Partition reference, selection, and fallback counters join the hard-zero
  gate. The run is authorized only once at the frozen budget; failure remains
  `PARTIAL` and does not trigger an automatic retry. Sixteen congestion-stress
  and scale-screen tests pass after the runner change.

## 2026-07-19 Case30 Pure-Transfer Recovery Negative Result

- The one authorized fixed-budget run returns `PARTIAL` after `7873.606 s`.
  It selects `(1,-1)` rather than the hash-sealed screen tap `(1,0)`, with
  LB/UB `7170.905458994 / 7879.689286398` and an `8.995073%` relative gap.
  It visits all nine tap vectors, so its full-oracle/reference coverage is
  `9/9 = 100%` and it supplies no non-enumerative scale evidence.
- The mathematical validity chain does not fail. Strict Luo, integrated
  Kocuk-Luo, and the final three-node spatial branching certificate are
  `PASS`; the selected tap is AC physical with maximum balance residual
  `1.602e-12` and zero limit violation. The expected `(1,0)` tap is reached
  late, when all 12 scenario AC rows return `WALL_TIME_LIMIT_NO_SOLUTION`.
- Transfer strength is the binding failure. One partition round performs 67
  leaf solves in `80.712 s` and retains its baseline cut, but the exact all-
  scenario fractional family accepts zero master cuts and reports
  `fractional_reanchor_PARTIAL`. There are 2,477 pOBBT rows, 10 pOBBT failures,
  12 pOBBT time limits, and 12 leaf-parametric time limits. These counters force
  `PARTIAL`; cut validity is not promoted into a scalability claim.
- The compact committed evidence is
  `pglib_case30_pst2_congestion_stress_distribution_m_training-n12-s2026080111-rho0p2-main7400-certreserve800-fractional-face1-r1-summary.{json,md}`.
  The 109,815,380-byte raw JSON remains local and untracked with SHA-256
  `2dc468bf5ae7baa967371791930cda5891d25f3b7c64045b1fab957a668a5e36`.
  The registered no-retry rule remains binding: no unchanged rerun, added wall
  time, scenario sweep, or hybrid patch is authorized from this result.

## 2026-07-19 Native Gurobi OBBT And Reusable SOCP Workspaces

- Profiling the negative case30 run identified model construction, not the
  tiny factorized master, as the primary solver overhead. That run attempted
  16,798 ordinary OBBT targets and generated 2,477 pOBBT rows. The accelerated
  path therefore leaves the Luo/Kocuk mathematics unchanged and changes two
  realizations: ordinary fixed-tap OBBT is one native Gurobi convex-QCP model
  per spatial node with objective re-optimization, while each scenario pOBBT
  pool is one DPP-compliant CLARABEL SOCP with parameter updates.
- `GUROBI_NATIVE` does not call the CVXPY Kocuk-node builder for ordinary OBBT.
  It retains the same voltage/generator bounds, fixed-tap branch coefficients,
  edge SOCs, thermal limits, EC rows, AT envelopes, evaluated pOBBT rows, and
  power balances. Only cost epigraphs that do not restrict the c/s projection
  are eliminated. Every update uses an outward-displaced global Gurobi
  objective bound. The case30 runner uses four scenario workers and one Gurobi
  thread per worker, avoiding nested 16-thread oversubscription.
- Dual-producing pOBBT, Luo recourse, and Kocuk leaf-certificate solves remain
  on the audited CLARABEL SOCP path. A case30 root audit through CVXPY/Gurobi
  had an approximately `8.83e-2` primal-dual discrepancy and no acceptable
  complete dual, versus approximately `2.21e-6` for CLARABEL. Replacing those
  rows with raw Gurobi QCP duals would therefore weaken the proof chain and is
  explicitly rejected. The reusable pOBBT workspace preserves the existing
  strict dual audit rather than treating the number of generated rows as cut
  validity evidence.
- Focused performance gates are positive. On case5, 24 ordinary OBBT targets
  fall from `2.206 s` and 24 builds to `0.040 s`, one build, and 24 native
  re-optimizations. On a selected case30 16-target gate they fall from
  `9.895 s` to `0.275 s`. Reusable pOBBT pools give `6.06x` on case5 and
  `6.16x` on case30, each with one build, complete dual audits, and no failed
  cut.
- A bounded integrated case30 root gate uses the frozen 12-scenario seed
  `2026080111`, its maximum-aggregate-load scenario, screened tap `(1,0)`, one
  spatial node, eight cut rounds, a 300-second outer cap, and a 30-second AC
  cap. Native Gurobi completes all 164 OBBT targets with one build and 164
  re-optimizations in `39.495 s`; status, spatial coverage, leaf dual, and AC
  physics all pass, with LB/UB `7885.961751511 / 7885.962844190`, relative gap
  `1.386e-7`, maximum dual gap `1.642e-8`, AC balance residual `1.231e-12`, and
  zero limit violation. The CLARABEL control takes `112.280 s` and reaches 120
  OBBT targets/builds under the identical fixed OBBT sub-budget; it also passes
  with the same UB and LB `7885.961864537`. The native path therefore reduces
  root wall time by `64.8%` (`2.84x`) while completing 36.7% more OBBT targets.
- Main-phase spatial tolerance now defaults to
  `max(1e-7, outer_relative_gap_tolerance)` rather than an unconditional
  `1e-7`; the final branching certificate remains independently strict at
  `1e-6`. Seventy-two focused Kocuk/Luo/wall-budget/congestion tests pass.
  This is a validated performance milestone, not case30 decomposition closure:
  no unchanged 8,200-second rerun has been made, full-loop repeated timing is
  still pending, and the project remains `PARTIAL / NOT READY FOR TRANS`.

## 2026-07-19 Fractional Re-Anchor Workspace Recovery

- The failed case30 run built a fresh complete-recourse SOCP for every
  reference-leaf pair. Its first source batch contained 42 inherited leaves,
  so seven fractional references implied 294 exact recourse optimizations;
  only 67 finished before the old fractional round became `PARTIAL`.
- The mathematical family is unchanged, but each inherited leaf now owns one
  DPP-compliant complete-recourse workspace. Every reference-leaf optimization,
  dual audit, and CGLP aggregation remains present. On case5, 28 exact solves
  fall from 28 model builds and `4.254 s` to four builds, 28 re-optimizations,
  and `1.164 s` (`3.65x`), while all resulting CGLP rows remain below the
  independent AC values at all nine tap vectors.
- A frozen case30 failure scenario exposed three numerical failures among
  1,148 reused pOBBT tasks. Re-solving only the identical failed SOCPs freshly
  recovers all three under the same certificate audit: the pool is `PASS` with
  1,148 rows, four total builds, 1,148 re-optimizations, zero terminal failures,
  and maximum dual gap `9.728e-5` in `77.112 s`.
- The complete single-scenario transfer gate is positive. The pOBBT pool,
  one-node Kocuk tree, leaf-parametric certificate, and seven-reference
  re-anchor pool all pass in `124.260 s`. Kocuk closes at LB/UB
  `8208.401992064 / 8208.403229113` with relative gap `1.507e-7`; the AC point
  has balance residual `6.508e-13` and zero limit violation. The re-anchor pool
  performs seven solves with one model build and seven re-optimizations.
- This repairs the solver-completeness mechanism that failed in the old run
  and sharply reduces its spatial work, but it is not yet a 12-scenario outer
  decomposition result. The project remains `PARTIAL / NOT READY FOR TRANS`.
  The next admissible experiment is one iteration-capped frozen 12-scenario
  full-loop gate, not an unchanged long rerun or a scenario/tap sweep.

## 2026-07-20 Frozen 12-Scenario Two-Iteration Gate

- The preregistered two-iteration gate ran the frozen 12-scenario distribution
  at seed `2026080111`, radius `0.2`, four workers, native Gurobi ordinary OBBT,
  fractional pure-theory transfer, and an independent final branching
  certificate. It stopped only at the configured iteration limit after
  `572.418 s`; strict Luo, integrated Kocuk-Luo, the branching certificate, and
  selected-tap AC physics all pass.
- The active path evaluated `(0,0)` and then `(1,-1)` out of nine tap vectors;
  the final master next selected the still-unevaluated `(-1,1)`. The master LB
  rose from `6086.976310` to `6131.859944`, while the AC UB improved from
  `8216.815387` to `7879.689286`. This is direct cross-tap movement without a
  Cartesian-product oracle in the bounded run, but it is not a closure or
  scalability claim.
- Native OBBT completed 6,672 targets using 60 model builds and 6,672 objective
  re-optimizations over 60 spatial nodes. All 36 leaf-parametric bundles pass.
  Scenario-oracle wall/work were `257.832 / 983.692 s`, confirming useful
  four-worker concurrency.
- The gate remains `PARTIAL`. Its fixed 6% pOBBT allowance was only 270 seconds,
  or about 90 seconds per parallel wave. All 12 scenario pools hit that cap:
  10,342 pOBBT tasks completed, two ended as terminal solver failures near the
  deadline, and no complete seven-reference fractional family was admitted.
  The fractional round stopped after 33 re-optimizations and contributed zero
  master cuts; one ordinary partition baseline row remained valid.
- The raw 47 MB artifact remains local with SHA-256
  `7825a669f037bf7032825a1bd6c8f96130a0a74c5872040a661b292af52329bf`;
  only its compact summary is committed. Before the uncapped run, inherited-
  partition workspaces receive the same exact fresh-SOCP recovery already
  validated for pOBBT. The uncapped gate must allocate a sufficient pOBBT
  fraction and still requires zero terminal recovery, timeout, and partition
  failures. No result here is labeled closure complete.

## 2026-07-20 Uncapped Case30 Near-Closure Negative Certificate Result

- The first uncapped accelerated run used the frozen 12 scenarios, radius
  `0.2`, a 20% pOBBT allocation, four workers, and no iteration cap. It reached
  the expected nonzero tap `(1,0)` and terminated by the requested gap after
  eight master iterations and `1187.438 s`. LB/UB are
  `7879.670530239 / 7879.672569590`, only `2.039e-3` apart, with relative gap
  `2.588e-7`. Strict Luo and every selected-tap AC check pass.
- This is still `PARTIAL`, not closure. Three of 13,776 pOBBT tasks remained
  failed after the one-shot fresh retry. The first fractional family failed a
  dual-gap certificate at scenario draw 0 after 19 total partition solves and
  admitted zero fractional cuts. Consequently the active path evaluated eight
  of nine taps, and its one pure reference covered the ninth: behavior remained
  enumeration-like despite the numerically closed objective.
- The independent branching certificate solved at least three nodes in every
  scenario and produced a valid aggregate row, but one scenario did not close
  its seven-node spatial tree inside its per-wave certificate wall share. Its
  status and therefore integrated Kocuk-Luo remained `PARTIAL`; complete leaf
  coverage, dual rows, and AC physics were nevertheless present.
- Native Gurobi ordinary OBBT performed 18,520 target optimizations using 134
  persistent node models. Scenario oracle wall/work were
  `787.834 / 2972.932 s`. These timings justify one corrected run, not an
  unchanged retry: pOBBT fresh recovery now advances through the existing
  bounded equilibration profiles, partition dual-gap failures use the same
  exact numerical refinement, and the certificate receives a larger reserved
  wall share. Acceptance still requires zero terminal pOBBT/partition failures,
  a passing branching certificate, and materially fewer visited tap vectors.
- The 159 MB raw artifact remains local with SHA-256
  `3a752a75c6b6dbfb2ef6ed35fc57a0a1a35fe6683a15cbace88d5528fe2e98da`;
  only its compact negative-result summary is committed.

## 2026-07-20 Profile-Ladder Run And Bound-Certificate Correction

- The corrected profile-ladder run again reaches the screened nonzero tap
  `(1,0)` after eight master iterations, with LB/UB
  `7879.670470880 / 7879.672569590`, relative gap `2.663e-7`, and wall time
  `1230.741 s`. Strict Luo and AC physics pass. All 13,776 pOBBT
  re-optimizations now complete: 37 exact recovery attempts recover 34 rows,
  with zero terminal pOBBT failures or time limits.
- The run remains `PARTIAL`. One fractional partition row at draw 10 still
  fails its dual-gap certificate after 14 reused numerical refinements, so no
  fractional re-anchor family enters the master. The active path again uses
  eight full tap oracles plus one pure reference, covering all `9/9` vectors;
  it is therefore enumeration-like and provides no scalability claim.
- The final certificate isolates a separate numerical issue at draw 9: one
  CLARABEL leaf reported SOCP primal/dual values near `7860.155936`, while the
  physically audited AC incumbent was `7860.155326`. The discrepancy is only
  `7.75e-8` relative, but the old implementation incorrectly stored the conic
  primal objective as a minimization lower bound and then applied a fixed
  `1e-4` inversion check.
- The correction is theoretical rather than a relaxed gate. Kocuk nodes now
  use native Gurobi `ObjBound` or a complete audited conic dual reduced by the
  full primal-dual gap and explicit safety margin; there is no primal fallback.
  Certified-infeasible boxes carry `+inf`, missing-bound boxes carry `-inf`,
  and LB/UB inversion is accepted only inside the declared relative spatial
  tolerance. A reused partition row that still fails the unchanged audit is
  rebuilt only as the identical complete-recourse SOCP under a finite profile
  ladder.
- The 166,365,175-byte raw run remains local and untracked with SHA-256
  `80585489805d52e18030dbef444b6e95886b1f4c7761c4c8597272bf03087bd3`.
  The next experiment is one corrected frozen rerun. Acceptance still requires
  all strict/integrated/branching/physical gates, the screened optimum and
  value, zero required failures, and no more than 30% full tap-oracle visits.

## 2026-07-20 Exact Complete-Recourse Slack Scaling

- The bound-corrected frozen rerun makes strict Luo, integrated Kocuk-Luo,
  branching, and AC physics all pass at `(1,0)`, but remains `PARTIAL` because
  draw 10 rejects the fractional family on one complete-recourse dual gap. All
  other required failure counters are zero. The run still covers all nine taps
  through eight full oracles and one pure reference.
- A one-scenario replay isolates the failure without another full run. Several
  zero-slack fractional rows stop at relative gaps `1.10e-6` to `1.36e-6` under
  every existing equilibration profile. More aggressive interior-point step,
  presolve, direct-factorization, and regularization settings do not improve
  the gap; relaxing the `1e-6` audit is rejected.
- The source is the one-sided `1e6` artificial-recourse objective coefficient.
  The exact substitution `a_hat=sqrt(M) a` balances the same factor between the
  softened rows and objective. It changes no physical or first-stage variable,
  feasible point, objective value, penalty, dual selector derivative, or audit
  tolerance.
- Under the frozen draw-10 pOBBT pool and inherited leaf, all seven fractional
  rows then pass on their default solves with zero refinement. The maximum
  observed relative gap is `1.738e-9`, versus `1.361e-6` before scaling. Small-
  case tests independently retain valid cuts at all nine pure taps for both
  zero and positive artificial slack.

## 2026-07-20 Frozen Case30 Pilot Closure

- The first full rerun after exact slack scaling returns algorithm `PASS` and
  pilot closure `PASS` in `929.246 s`. It matches the sealed nonzero screen tap
  `(1,0)`, with LB/UB `7879.670470880 / 7879.672569590` and relative gap
  `2.663e-7`. Strict Luo, integrated Kocuk-Luo, the independent branching
  certificate, selected-tap AC physics, and every required zero-failure counter
  pass.
- The full seven-reference fractional family now enters the master: one
  partition baseline plus seven exact fractional re-anchor cuts are retained
  after 96 inherited-leaf solves. There are zero re-anchor refinements,
  failures, selection fallbacks, or time limits. The master closes in four
  iterations instead of eight, with 86 rather than 134 spatial nodes.
- Full oracle/reference coverage falls from `9/9` to `4/9 = 44.44%`; the full
  oracle path is `(0,0)`, `(1,1)`, `(1,0)`, `(1,-1)`. This is direct evidence
  that exact fractional transfer changes the master trajectory and halves full
  oracle calls. It is still above the preregistered 30% scalability threshold,
  so this row is labeled a complete two-PST pilot, not the four-PST scale gate.
- Native Gurobi ordinary OBBT performs 10,648 objective re-optimizations using
  86 persistent node models. All 13,776 pOBBT tasks complete with 49 builds and
  zero terminal failures. Scenario-oracle wall/work are
  `458.894 / 1700.233 s`, retaining effective four-worker concurrency.
- The 92,816,313-byte raw JSON remains local and untracked with SHA-256
  `f2025a29da0cc6e517bdc772c70e9ff3d1605b0fbc086946ad02363ce8bf1241`.
  Its compact summary is committed. The repository's independent case14
  four-PST truth and matched-transfer artifacts are the next scale audit; no
  additional scenario or small-domain sweep is authorized from this result.

## 2026-07-20 Current-Code Case14 Four-PST Closure

- The current solver stack reproduces the preregistered case14 `4 PST x 3 tap`
  gate over 81 possible first-stage vectors. All PST branches are on the meshed
  network, tap cost is zero, and the active Luo path never materializes or uses
  the Cartesian truth table. Independent B1 truth is used only after the solve
  to audit all cut-family values.
- The full method returns `PASS` at nonzero tap `(-1,-1,1,1)`, matching the B1
  objective `2176.139429978`. LB/UB are
  `2176.139426900 / 2176.139429977`, relative gap `1.414e-9`. Strict Luo,
  integrated Kocuk-Luo, three-node branching certificate, and selected-tap AC
  all pass; AC balance residual is `6.763e-11` with zero limit violation.
- The complete pure-theory hierarchy is active: 67 order-two perspective
  anchors, 1,072 pOBBT rows, six partition baselines, 12 native dual-feasible
  current/core rows, and all 175 order-three exact fractional re-anchors. There
  are zero pOBBT, reference, selection, fallback, or truth-validity failures.
  Hybrid engineering rows remain explicitly `NOT_RUN_THEORY_PURITY`.
- The algorithm calls full oracles at 19 distinct taps (`23.46%`). Including
  six pure references gives 24 distinct touches (`29.63%`), satisfying the
  preregistered 30% limit. Of the 57 untouched taps, the fractional envelope
  raises all 57 master lower bounds; the native dual-core family raises three.
  Maximum violation against independent B1 truth is zero.
- Native Gurobi ordinary OBBT performs 1,680 objective re-optimizations using
  26 persistent models and four threads. Total wall time is `230.672 s`, versus
  `2223.260 s` for the earlier certified CLARABEL realization, a `9.64x`
  current-code reproduction. The committed JSON SHA-256 is
  `65f3d0ddce308278b3d4c3fafe2202f0d2b3a01601b1ecfe41c1751aa41d1663`.

## 2026-07-20 Current-Code Case14 Pure-Transfer Ablation

- The frozen current-code ablation reruns baseline, native current/core Pareto,
  exact fractional re-anchor, and the full method with the same order-two
  perspective pool, initial tap, zero tap cost, native Gurobi OBBT, four
  threads, and independent B1 truth. The hybrid master remains deliberately
  `NOT_RUN_THEORY_PURITY`.
- Baseline and Pareto remain uncertified after 24 full oracles, with LBs
  `2153.797242097` and `2160.822839757`. Therefore baseline needs at least 25
  calls. Fractional-only and full both close at 19 calls with LB/UB
  `2176.139426900 / 2176.139429977`; this proves a conservative `24%` oracle
  reduction against the declared `20%` gate.
- Pareto is not empty: it raises the 24-oracle LB by `7.025598` and lifts
  `3/57` matched unvisited taps. It has no measurable conditional lift once
  exact order-three fractional rows are present. Fractional transfer lifts all
  `57/57` unvisited taps, with median lift `12.413935`, and is the family
  credited for scale closure.
- The aggregate status is `PASS_CASE14_PST4_PURE_TRANSFER_GATE`; it explicitly
  retains `TPWRS readiness = PARTIAL_REQUIRES_BROADER_EXPERIMENT_PROGRAM`.
  JSON SHA-256 values are `2bca6ebd...785de` (baseline),
  `2574ff77...e843` (Pareto), `28216a5d...d51` (fractional), and
  `8c6a9d35...fe32` (aggregate).

## 2026-07-23 Case14 Zero-Infeasible Pressure Continuation

- The case14 physical-case protocol now allows zero tap to be AC infeasible.
  This removes the zero-relative economic gate: a successful case must instead
  certify PST-enabled feasibility restoration, followed by the unchanged
  strict Luo, integrated Kocuk-Luo, spatial-branching, independent B2, gap, and
  nonenumeration gates.
- The first immutable screen holds weighted load level at `1.17`, fixes four
  zero-cost PSTs on branches `(0,1,2,7)`, and amplifies only the known draw-100
  spatial redistribution.  It queries 13 registered taps at seven pressure
  levels; the `13^4` Cartesian tap domain is neither built nor queried.
- The result is `NO_GO`, not closure.  At alpha `1.00`, all 13 registered taps
  pass original AC.  At every alpha from `1.04` through `1.24`, zero, the
  10-degree sentinel `(-3,-4,-1,-1)`, all eight one-step neighbors, and all
  three diagnostics return exact Gurobi `INFEASIBLE`.  There are no worker
  failures or timeout-based infeasibility claims.
- The scientific consequence is narrow: the chosen pressure ray crosses a
  sharp system-wide feasibility boundary inside `(1.00,1.04]`, but the coarse
  grid does not expose a PST-specific restoration window.  A paired fine-grid
  zero/sentinel threshold audit is the next justified cheap experiment; M is
  still unauthorized.
- The first fine-grid execution was rejected before interpretation because
  two-decimal profile names collided.  Its raw SHA-256 is
  `89b579ec...aa67d`; it is retained only as an invalid operational incident.
  Four-decimal identities and a duplicate-name hard check were committed
  before the unchanged preregistered grid was rerun.
- The corrected audit is positive.  Zero first returns exact `INFEASIBLE` at
  alpha `1.0100`; the 10-degree sentinel remains a physical AC point through
  `1.0175` and first becomes infeasible at `1.0200`.  Hence four registered
  pressure levels expose a real PST feasibility-restoration interval, with
  zero infeasibility based on terminal Gurobi status rather than timeout.
- A separately preregistered local audit fixed alpha `1.0125` before observing
  neighbor outcomes.  The sentinel and all eight one-step coordinate
  neighbors pass original AC, zero is infeasible, and there are zero worker
  failures.  This rules out a singleton feasible tap artifact.
- The factor-only formal scenario at alpha `1.01375`, weighted load scale
  `1.17`, and factor SHA-256 `499cc737...7ade5` is now frozen.  It contains no
  tap truth or objective and is the only scenario artifact authorized to
  enter a future M run.  Formal AC is the next gate; M remains unauthorized
  until that independent check passes.
- Before opening formal AC, the factor-only input was expanded to three
  independently frozen total-preserving scenarios with seed `2026072302`,
  nominal probabilities `1/3`, TV radius `0.1`, and scenario-set fingerprint
  `02fbe116...00bc`.  The jitter weight is only `0.002`, reflecting the narrow
  but already measured restoration interval rather than an arbitrary easy
  scenario.
- The formal AC gate returns `GO`.  Zero is exact `INFEASIBLE` in all three
  scenarios; the 10-degree sentinel passes all three at gaps
  `1.3350%`, `1.9663%`, and `1.9987%`; six local sentinel-neighborhood taps are
  robustly physical.  All hard checks pass and worker failures are zero.
- Only the factor-only scenario set and Boolean GO/hash artifact may enter M.
  The formal truth artifact, its robust taps, and all objectives are forbidden
  master inputs.  Source inspection confirms the frozen Luo path already
  handles an infeasible initial zero by adding the exact no-good and returning
  to the persistent factorized master.  A bounded order-two M preflight is now
  scientifically authorized; B2 remains unauthorized until M passes.
- The preregistered one-hour order-two M preflight consumed about 48 minutes
  of effective three-scenario parallel work, then exposed an empty selected
  tap to its post-benchmark AC audit.  The audit correctly rejected the
  zero-width vector, but the runner had not checkpointed the benchmark row, so
  no interval artifact was serialized.  The result is frozen as
  `PARTIAL_RESULT_NOT_SERIALIZED`, not retried or interpreted as closure.
- The empty incumbent identifies the next case bottleneck.  With zero removed,
  the factorized global-floor master deterministically proposes low-order taps
  such as `(-1,0,0,0)`, `(0,-1,0,0)`, and other one-coordinate moves.  The
  present formal case has a coordinated far feasible basin but apparently no
  early feasible anchor, so exact no-goods dominate before transfer cuts can
  activate.  The next authorized work is a cheap preregistered AC-width screen
  over that deterministic sequence near the zero-feasibility threshold, not a
  longer unchanged M burn.
- The registered width screen evaluates the first 32 factorized-master vectors
  plus the far sentinel at ten pressure levels in `[1.00775,1.01000]`.
  It returns `NO_GO`, but resolves the two competing effects.  At alpha
  `1.008`, zero is exact `INFEASIBLE`, `4/8`, `5/16`, and `10/31` postzero
  early vectors are AC feasible, and the far sentinel is physical.  Thus a
  first feasible anchor would be found quickly on this pressure level.
- The failed gate is economic separation: the far sentinel beats the best
  feasible early vector by only `0.8168%`, below the preregistered `2%`
  certificate margin.  Across the entire zero-infeasible grid the advantage
  falls from `0.8168%` to `0.7478%`.  Merely moving along the current pressure
  ray cannot yield both broad early feasibility and a certifiably far optimum.
  The next case-design search must change spatial pressure direction or PST
  placement; another M run on this ray is not authorized.
- The next registered screen keeps alpha `1.008` fixed and tests the three
  remaining placements that had independently shown at least five-percent
  far benefit before zero became infeasible.  Two placements pass every new
  gate.  Branches `(0,7,11,14)` give `2.413445%` far separation with `4/8`
  early taps feasible.  Branches `(0,2,5,9)` give `2.830293%`, with `4/8` and
  `5/16` early taps feasible, and are selected by the frozen ranking rule.
- The selected far tap is `(1,-4,3,1)`, so one PST is at `-10` degrees.  Its
  original-AC objective is `3295.237451`, versus `3391.218895` for the best
  feasible registered early-master tap.  Zero remains exact `INFEASIBLE`, all
  worker failures are zero, and no Cartesian tap table is queried.
- This is the first case14 design that simultaneously addresses both M
  failure modes: it supplies early physical anchors and a far objective
  advantage larger than the two-percent target.  The unopened formal profile
  is fixed at alpha `1.0081` with placement `(0,2,5,9)`; a fresh formal
  scenario set and formal AC gate must still pass before M V2 is authorized.
- The independently frozen V2 formal set uses seed `2026072303`, three
  total-preserving scenarios, and fingerprint `b92c3421...1367`.  Its formal
  AC gate returns `GO`: zero is infeasible in all three scenarios, the far tap
  is physical in all three, and five of the first sixteen postzero master taps
  are robustly feasible.  The first robust anchor appears at the second
  postzero vector `(0,-1,0,0)`.
- The far robust upper bound is `3296.023478`; the best registered early robust
  upper/lower bounds are `3391.984558/3385.935443`.  Observed far advantage is
  `2.829054%`, and the conservative lower-minus-upper dominance margin is
  `89.911965`.  Every registered formal gate passes with zero worker failures.
- M V2 is therefore justified rather than speculative.  It may read only the
  factor-only V2 scenario set and Boolean GO/hash artifact.  The V2 runner
  must checkpoint the benchmark before any selected-tap audit and must
  serialize a clean PARTIAL result if no incumbent exists.
- M V2 stops after about `269 s`, before `run_pglib_publication_benchmark`
  returns and therefore before the benchmark checkpoint can be written.
  Clarabel fails in parallel scenario-context preparation while constructing
  an order-two perspective root floor.  No master iteration, incumbent,
  interval, strict/integrated status, access fraction, or certificate exists;
  the run is `PARTIAL_STARTUP_FAILURE_NO_BENCHMARK`.
- The response is deliberately case-first.  No V6 selector, numerical
  fallback, solver replacement, or new cut is authorized.  The two placements
  `(0,2,5,9)` and `(0,7,11,14)` both passed the physical width/separation
  gates, so the next cheap screen applies the identical order-two V4
  perspective root floor to each training instance and retains only a
  numerically compatible placement.
- The preregistered compatibility screen retires all three V2 factor rows to
  training and evaluates both AC-positive placements sequentially under the
  unchanged default-Clarabel, order-two V4 root floor.  It expands no tap
  Cartesian product and reads no formal AC truth.
- The result is `NO_GO`.  Placement `(0,2,5,9)` has three solver failures.
  Placement `(0,7,11,14)` has two solver failures and one
  `SOLVER_WARNING`; the solved row's maximum dual gap is
  `1.105807e-3`, above the `1e-4` `PASS` threshold.  Total wall time is
  `1065.76 s`, and neither placement is selected.
- This rules out another M rerun on the current extreme pressure ray without
  changing the frozen architecture.  The next case screen must jointly require
  a physical far-tap mechanism, useful early-master feasible taps, and
  order-two root-floor compatibility before any fresh formal scenario set is
  frozen.
- A preregistered boundary AC screen then checks four lower-contrast points,
  three fixed PST placements, the first 16 post-zero deterministic master
  points, and one far sentinel per placement.  It performs 208 registered AC
  calls in `183.08 s`, with zero worker failures and no Cartesian expansion.
- Six candidates pass the joint AC gate.  The preregistered selection rule
  chooses the smallest contrast, then the strongest early-anchor separation:
  `alpha=1.0`, placement `(0,2,5,9)`, far tap `(1,-4,3,1)`.  Zero and far are
  physical; the far setting improves on zero by `5.3133196%` and on the best
  of the first 16 post-zero master points by `2.7421573%`.  Feasible early
  widths are `7/8` and `11/16`.
- This is a materially better M entry condition than either failed V2
  placement at `alpha=1.0081`: the far benefit exceeds the intended
  two-percent M gap and the master has many immediate physical anchors.  It is
  still `PARTIAL`; the next authorized expense is exactly one unchanged
  order-two root-floor solve for this selected training candidate.
- The selected root gate solves all `1067` order-two anchors in `383.81 s`
  with the default Clarabel path and no exception.  Its maximum audited dual
  gap is nevertheless `4.745172e-4`, so the frozen `1e-4` criterion assigns
  `SOLVER_WARNING` and the preregistered result is `NO_GO`.
- No weaker acceptance rule, numerical fallback, alternate solver profile, or
  second placement is introduced after seeing the result.  The high-contrast
  direction is closed.  The next case family will impose bounded bus-load
  multipliers before AC screening, then apply the same physical-width and
  order-two compatibility gates.
- The bounded structured funnel evaluates 112 profiles formed by seven
  target-bus groups, four total-load scales, and four transfer amplitudes.
  Every bus multiplier lies in `[0.45,2.5]`.  Stage 1 completes all 784
  zero/far AC calls in `613.65 s` with zero worker failures.
- It returns `NO_GO` before the early-master stage.  The largest far
  improvement over a feasible zero point is only `0.100182%`; where zero is
  certified infeasible, none of the six registered signed far sentinels is
  physical.  Therefore no retained candidate, root-floor call, or master run
  is made.
- This rejects smooth grouped redistribution, not bounded pressure in general.
  The next cheap family keeps the same multiplier limits but permits seeded
  bus-level spatial variation, which is the missing degree of freedom in the
  successful high-contrast profile.
- The seeded bounded-random sentinel screen retains 80 profiles from 256
  registered draws and completes all 560 zero/far AC calls in `558.61 s`,
  again with zero worker failures.  It also returns `NO_GO`: no far sentinel
  restores a zero-infeasible profile, and the best far improvement over a
  physical zero point is only `0.110748%`.
- Together the structured and random bounded screens show that a hard
  multiplier cap of `2.5` removes the case14 economic mechanism under the
  unchanged network and costs.  The next small family therefore preserves the
  known effective spatial pattern but clips and renormalizes only its extreme
  tails.  This directly searches for a physical-strength/dual-conditioning
  compromise rather than spending more calls on unrelated random profiles.
- The nine-profile tail-clipped funnel completes 63 AC calls in `54.29 s`
  with zero failures but retains no candidate.  All zero points remain
  physical, and the best far improvement is only `0.086513%` even at
  multiplier ratio `11.33`.  There is no useful clipping window between the
  bounded families and the original extreme economic profile.
- The zero-infeasible permission now changes the next target rather than the
  acceptance threshold.  Twenty-seven bounded-random profiles already have a
  certified infeasible zero point.  The next preregistered screen will test
  single-PST coordinate taps on the solver-compatible original placement,
  looking for a far coordinate tap that restores AC feasibility while all
  smaller coordinate taps remain infeasible.  Such a tap is naturally early
  in the factorized master and does not require Cartesian search.
- The coordinate restoration screen completes all `1323` fresh AC calls in
  `828.78 s` with zero worker failures.  Fresh zero remains exactly infeasible
  in every source profile, but none of the `27 x 48 = 1296` nonzero
  single-PST coordinate points is physical.  The result is `NO_GO`.
- This identifies the problem more sharply: the selected bounded
  zero-infeasible points are too far beyond the AC feasibility boundary, not
  merely equipped with the wrong signed sentinel.  The next screen will
  rescale total load along each fixed spatial pattern, locate a registered
  feasible-to-infeasible zero transition, and test coordinate restoration only
  at that boundary.
- The load-ratio ladder finds 24 preregistered boundaries where the preceding
  ratio is a complete physical zero solution and the current ratio is exactly
  zero-infeasible.  The ensuing `24 x 48 = 1152` coordinate solves again
  produce no physical nonzero tap.  All `1287` zero-plus-coordinate calls
  finish in `938.65 s` with zero worker failures.
- The bounded restoration question is now specifically multi-PST.  Before any
  random joint sampling, the next screen will apply the six signed joint far
  vectors already derived from loop-phase geometry to the 24 frozen
  boundaries.  This requires only 144 AC calls and preserves the
  no-Cartesian-search discipline.
- The joint-boundary sentinel screen completes all 144 AC calls in `94.18 s`
  with zero worker failures and zero physical restoration candidates.  Thus
  neither any single-PST coordinate tap nor any of the six signed
  geometry-derived joint far taps restores a bounded zero boundary.
- This freezes the current case-design campaign as `PARTIAL / NOT COMPLETE`.
  The extreme spatial profile supplies a material far-tap signal but misses
  the strict order-two dual gate; every numerically milder structured, random,
  clipped, and boundary-scaled family loses the PST-restorable mechanism.
  M, B2, and finalization are not authorized.
- More unguided profile or tap sampling is not the next main experiment.  A
  new case14 direction must be derived from an identified active-branch or
  generator-congestion sensitivity and must pass physical width and the
  order-two dual gate jointly before formal scenarios are frozen.
- A preregistered 46-call finite-difference screen now maps the actual
  case14 mechanism.  It completes in `40.53 s` with zero worker failures and
  ten valid central derivatives out of eleven positive-load buses; only the
  bus-3 negative perturbation crosses the zero-tap feasibility boundary.
- Thermal limits are not active: maximum loading is `75.80%` at zero and
  `84.91%` at the far tap.  Active constraints are bus-14 voltage minimum,
  bus-1/bus-8 voltage maxima, bus-3/bus-6 reactive maxima, and the bus-2
  reactive maximum under the far tap.  The far tap moves `12.39 MW` toward
  cheap bus 1 and `11.84 MW` away from expensive bus 2.
- Absolute far-benefit derivatives are led by bus 14 (`+2428.84`), bus 4
  (`-1562.99`), bus 9 (`+1421.15`), bus 2 (`-1314.01`), and bus 13
  (`+1099.23`).  The next profile family will lower bus-14 and bus-4 factors,
  raise the low bus-6 factor, and place the remaining active load at buses 9
  and 13.  This directly trades physical benefit against conic conditioning.

## 2026-07-20 Native OBBT On The Publication Entry Point

- The case14 diagnostic already used native Gurobi OBBT, but the common
  publication/G3 entry point did not expose that setting and therefore retained
  the CLARABEL rebuild default. The common API and CLI now thread
  `obbt_solver_name` and `obbt_solver_threads` into every Luo method; the CLI
  defaults to `GUROBI_NATIVE` with one thread per scenario worker.
- The immutable run configuration records both values. Ordinary OBBT therefore
  bypasses CVXPY and reuses one Gurobi convex-QCP model per spatial node in
  future publication runs. Dual-producing pOBBT, Kocuk leaf rows, and Luo CGLP
  rows deliberately remain on the audited CLARABEL SOCP path: the existing
  Gurobi QCP-dual audit gap is too large to preserve the strict cut certificate.
- This is solver plumbing only; no feasible set, master cut, tap cost, physical
  assumption, stopping gate, or certificate tolerance changes.

## 2026-07-20 Case14 Three-Scenario Transfer Pilot

- A two-tap AC risk screen first checks the frozen case14 four-PST placement
  under load multipliers `(0.98,1.00,1.02)`, nominal probabilities
  `(0.25,0.50,0.25)`, and full-L1 radius `0.1`. The known nonzero tap
  `(-1,-1,1,1)` is physical and improves every scenario; its robust AC value is
  `2180.813754`, versus `2182.762792` at zero tap.
- The authorized M-only run then closes in `386.077 s` at the same nonzero tap,
  with LB/UB `2180.813739151 / 2180.813754347` and relative gap `6.968e-9`.
  Strict Luo and integrated Kocuk-Luo are `PASS`; all three scenario workers
  complete, with 19 distinct full-oracle taps, 57 scenario oracles, 3,216
  pOBBT rows, six partition rounds, 12 Pareto cuts, and 175 exact fractional
  cuts. Native ordinary OBBT performs 4,560 objectives.
- Full-oracle plus pure-reference coverage is `25/81 = 30.86%`, one point above
  the original single-scenario 30% scale gate. The comparator wrapper remains
  `PARTIAL` because this pilot intentionally omitted B1 truth and the final
  branching certificate; it is positive evidence for multi-scenario transfer,
  not yet a complete publication row. Raw JSON SHA-256 is
  `0311130a0039c30caaa7a2be0da91dc645110b7835aa7563e5d8596cbcc1da51`.
- To close the independent truth audit without serially solving 243 nonconvex
  AC models, robust B1 now supports an ordered spawn-process pool for its
  mathematically independent per-tap-scenario tasks. Shared-total B0 budgets and
  injected test solvers remain sequential; the parallel path changes only the
  schedule and records its resource metadata.

## 2026-07-20 Case14 Three-Scenario B1 Truth Closure

- The first exhaustive 81-tap by three-scenario audit used four concurrent
  one-thread Gurobi models. It covered all 243 AC problems and recovered the
  expected nonzero incumbent `(-1,-1,1,1)` at `2180.813754347`, but only
  eliminated 17 rival taps: LB was `2150.378856511`, so the audit is correctly
  `PARTIAL`. Wall/work were `5186.099/20595.849 s`, with concurrency `3.971`.
- Two targeted screens then showed that Gurobi's internal nonconvex spatial B&B
  needs multiple threads: representative problems that exhausted 90 s with one
  thread closed to approximately `1e-8` gap in `10.1` and `17.3 s` with four
  threads. The rerun therefore used two concurrent models with four threads
  each, not more one-thread workers.
- The rerun is a strict B1 `PASS`: all 81 taps and 243 scenario AC models are
  covered; LB/UB are `2180.813736602 / 2180.813754348`, relative gap
  `8.137e-9`, all 80 rivals are eliminated, and winner dominance margin is
  `0.139872`. Wall/work are `3221.213/6416.270 s`; the certified tap remains
  `(-1,-1,1,1)`. JSON SHA-256 is
  `59ec1b3bbeeddc109d10de07f9ba8dca1199c6882d1af3094251930f59b16c89`;
  the failed one-thread-topology audit is retained as `PARTIAL` with SHA-256
  `6ba9aec90bf5b490395c8f26caf00a6a43e0c0ef6915a733f4f59e0e56312f1e`.
- A strict robust truth reference now reconstructs every scenario row and
  worst-case distribution, checks the B1 row and full Cartesian coverage, and
  matches all network/PST/scenario/ambiguity provenance. This permits the
  frozen PASS truth to be reused by the combined M certificate run without
  recomputing the 243 nonconvex AC models.

## 2026-07-20 Case14 Three-Scenario Combined Certificate

- The combined B1+M run reuses the sealed robust truth and returns top-level
  mathematical status `PASS`. B1 and M select the same nonzero zero-cost tap
  `(-1,-1,1,1)`. Their robust objectives are `2180.813754348` and
  `2180.813754347`, respectively; M closes at LB `2180.813739151` with relative
  gap `6.968e-9`.
- Strict Luo and integrated Kocuk-Luo are both `PASS`. The main loop uses 57
  scenario root oracles, and the independent final certificate solves nine
  spatial nodes, three per scenario, with complete coverage and one aggregated
  certificate CGLP row. Selected-tap AC physics pass in every scenario.
- The method uses 19 distinct full-oracle taps plus six distinct pure reference
  taps, or `25/81 = 30.86%`. This is one tap above the preregistered `30%`
  nonenumerative scale threshold. Therefore the mathematical closure is `PASS`,
  while the stronger publication-scale access claim remains `PARTIAL`; the run
  is not relabeled as a scalable nonenumerative closure.
- The committed raw/report pair is
  `pglib_case14_pst4_comparators_transfer-multiscenario3-combined-certificate-core4`
  with JSON SHA-256
  `b352e178f64c080decfcfa2ef5984d53a966a5232ce205948bcb5c8cdb15a8f9`.

## 2026-07-20 Solver Architecture Freeze And Validation Handoff

- An uncommitted diagnostic briefly tested direct native-Gurobi Kocuk child
  nodes and adaptive early oracle gaps. Although the branch phase became
  shorter, one numerical child left the final leaf-dual certificate incomplete
  and total wall time did not improve. That path is rejected rather than
  repaired into the publication method; all associated source and test changes
  were reverted before this freeze.
- The frozen integrated method uses native Gurobi only for ordinary OBBT model
  reuse. Kocuk root/child SOCP nodes, spatial branching, leaf-parameterized
  dual cuts, BNU/CGLP, and Luo aggregation remain on CLARABEL. B1 truth and B2
  may still use Gurobi as independent reference/comparator solvers. No physical
  equation, cut family, main gap tolerance, or certificate gate changes.
- Focused regression confirms one native OBBT model serves eight objective
  reoptimizations without entering the CVXPY fallback, and the pOBBT/Luo entry
  point still threads the native solver only into ordinary OBBT. The strict
  spatial/decomposition regression passes `50` tests plus `108` subtests. The
  next phase is case validation under this fixed architecture, not further
  solver work.
- Validation proceeds by information gain: first a bounded nonzero/physical
  pre-screen on a new meshed case and a three-level four-PST domain; only a
  positive screen authorizes the full M certificate. Independent truth is run
  only after the method closes. Case118 is attempted only after case57 shows
  that the same frozen configuration is viable. Repetitions begin only for
  closed rows, avoiding blind full-matrix compute.

## 2026-07-20 Frozen-Architecture Case Validation Preflights

- Case57 uses four cycle PSTs and domain `{-1,0,1}^4`. The prior B3 screen gives
  a physical positive candidate `(-1,0,0,0)` at `37582.439985`, below zero-tap
  `37589.338289`. The frozen M preflight is nevertheless `PARTIAL`: in 601.5 s
  it completes only the zero-tap oracle, with LB/UB
  `37371.747891 / 37589.338289` and `0.5789%` gap. That oracle's strict Luo and
  integrated Kocuk-Luo gates pass, but 185 inherited-leaf solves finish no
  complete reference round. A longer unchanged run and case118 are not
  authorized.
- Case30 uses the same four-PST three-level structure. Its prior B2 screen has
  physical nonzero candidate `(0,0,1,1)` at `8185.821276`, below zero-tap
  `8208.515471`. The frozen M preflight has much better throughput: 15 full
  oracles, six reference taps, all 193 transfer cuts, 1,072 pOBBT rows, and 209
  CGLP rows in 601.0 s. It finds physical nonzero incumbent `(1,-1,-1,1)` at
  `7991.709389`, with strict and integrated status `PASS`.
- Case30 still remains `PARTIAL`: LB is `7190.157421`, leaving `10.0298%` gap,
  and no final branching certificate or B1 truth is run. Combined access is
  already `21/81`; with six references charged, only three further full
  oracles fit the 30% gate. The preflight therefore does not justify a longer
  unchanged retry that is unlikely to close in three iterations.
- The consolidated artifact
  `results/experiments/frozen_solver_case_validation_matrix_v1.json/.md`
  records the two exact case14 closures and both bounded negative scale rows.
  Overall broader-case closure remains `PARTIAL`; this is a validation result,
  not a trigger to reopen the frozen solver architecture.

## 2026-07-20 Frozen Case14 Three-Scenario Repeatability

- Three end-to-end runs share the identical configuration hash
  `6b6765a0...d8f868`. Each independently executes the M master/oracle loop,
  all leaf/CGLP work, selected-tap AC checks, and the final nine-node spatial
  certificate; only the sealed independent B1 truth table is reused.
- All three are exactly identical in every algorithmic output: nonzero tap
  `(-1,-1,1,1)`, LB/UB `2180.813739151 / 2180.813754347`, relative gap
  `6.968e-9`, 19 master iterations, 60 scenario oracles, 66 total spatial
  nodes, 25 combined tap touches, strict Luo `PASS`, integrated Kocuk-Luo
  `PASS`, and physical AC `PASS`.
- M wall times are `385.587`, `362.283`, and `344.299 s`. Median is
  `362.283 s`, mean `364.057 s`, sample standard deviation `20.701 s`, and
  coefficient of variation `5.69%`. These are descriptive `n=3` reproducibility
  statistics, not a significance claim.
- The repeatability artifact is
  `results/experiments/frozen_case14_multiscenario3_repeatability_v1.json/.md`.
  Reproducibility is `PASS`, while the separate `25/81 = 30.86%` access gate
  and broader-case TPWRS readiness remain `PARTIAL`.

## 2026-07-20 Access-Metric Amendment And Five-Level Preflight

- The earlier `30%` tap-access threshold is retained as the historical
  preregistered target, but it is no longer treated as a binary correctness or
  publication gate. Mathematical `PASS` continues to depend only on valid
  lower and AC-feasible upper bounds plus the strict Luo, integrated
  Kocuk--Luo, final spatial, and physical certificates. Scale claims instead
  report the raw full-oracle and pure-reference fractions, their reduction
  relative to baseline, and the transfer ablation. A small excess such as
  `25/81 = 30.86%` is therefore acceptable evidence rather than an automatic
  failure; a much larger fraction must still be described as near-enumerative.
- The first wider-domain validation uses PGLib case14 with the strict zero-tap
  placement branches `(1,2,0)`, three cycle PSTs, five zero-cost levels
  `{-2,-1,0,1,2}`, and `125` possible tap vectors. The frozen M path closes in
  `587.382 s` at the nonzero tap `(-2,-2,1)`, with LB/UB
  `2175.825150191 / 2175.825164252`, relative gap `6.462e-9`, strict Luo,
  integrated Kocuk--Luo, the three-node final certificate, and AC physics all
  `PASS`.
- This row is not promoted into scale evidence. It evaluates `80/125` full
  tap vectors and touches `85/125 = 68%` after six pure references. Independent
  B1 truth has not been run, so its publication classification is
  `PARTIAL_WIDER_DOMAIN_VALIDATION` despite the internal M certificate. The
  immutable JSON SHA-256 is
  `7e0af2be7e26fe45ed79e47be9324fe9d5853c98b05a12ab37c91cfaab28c73f`.
- The next bounded discriminator is case14 with four PSTs and the same five
  levels (`625` vectors). Only an M preflight is authorized first; an exhaustive
  B1 audit is conditional on a positive lower-bound and access result.
- That four-PST preflight is now complete and remains `PARTIAL`. In
  `1203.403 s` it evaluates 52 full tap vectors and six pure references, so
  combined access is only `58/625 = 9.28%`. It finds the physical nonzero
  incumbent `(-2,-2,1,1)` at `2175.994869326`, installs 2,736 pOBBT rows, 671
  fractional re-anchor rows, 12 Pareto rows, and 741 CGLP rows, with strict Luo
  `PASS` and zero AC limit violation.
- Access is not the blocker: LB is `2154.637642261`, leaving a `0.981493%`
  gap. One leaf-parametric path reaches its wall limit, integrated Kocuk--Luo is
  `PARTIAL`, and the final spatial certificate is not reached. A 625-vector B1
  audit and an unchanged longer retry are not authorized. JSON SHA-256 is
  `98cc0ceb3c9a196aa8ca3477bb5fa1a28ef02dadf49e4ba14bd5dcec7867c857`.
- The consolidated pair
  `results/experiments/frozen_case14_wider_tap_validation_v1.json/.md` keeps
  both five-level rows at `PARTIAL_WIDER_DOMAIN_SCALING`: the three-PST row
  closes near enumeration, while the four-PST row has low access but an open
  global gap.

## 2026-07-20 Direct Global Discrete-AC Comparator Pilot

- The next experiment is chosen by manuscript evidence value rather than bus
  count. The dominant blocker is a mutually supported global discrete-AC
  comparator, so no additional case57/case118 or unchanged five-level M run is
  started.
- `matpower_discrete_acopf.py` adds an independent exact one-hot rectangular-
  voltage MIQCP. Binary-voltage product graphs activate one constant-angle AC
  branch quadratic per local PST level. It uses only `sum_p |T_p|` selector
  binaries, does not materialize the Cartesian tap product, and obtains its
  lower bound from Gurobi's nonconvex spatial solver. This comparator neither
  generates nor strengthens any M cut; the frozen Clarabel Kocuk/leaf/Luo path
  is unchanged.
- On PGLib case5 with one three-level PST, the direct model is globally optimal
  at nonzero tap `(-1)`, objective `15364.675343349`, and matches all three
  independent fixed-tap AC solves. Its fixed-nonzero-selector objective also
  matches the existing exact AC model within `1e-11`. Tests prohibit a call to
  `tap_vectors()` during this solve.
- A bounded case14 four-PST pilot starts from the already declared M/B1 tap
  `(-1,-1,1,1)`. Fixing those four selectors reproduces the existing AC
  objective `2176.139429978` within `4e-12` and passes the physical audit. With
  selectors free, four threads and a `120 s` limit, the direct MIQCP returns the
  same tap and objective, a solver lower bound `2176.040105578`, and relative
  gap `4.56425e-5` after 168,410 nodes. This is `PARTIAL`, but the positive and
  already narrow global-bound trajectory authorizes one reproducible formal
  run after the comparator code is committed; it does not authorize unrelated
  large-case experiments.

## 2026-07-20 Zero-Start Global Comparator Closure

- Comparator code and tests were frozen at commit `5179a5c` before the formal
  run. The tracked worktree is clean in the artifact; Gurobi is version 13.0.2
  on Apple M4, with four threads and seed zero.
- A first certificate initialized from the known M/B1 tap closes in `196.566 s`
  at relative gap `9.5073e-7`. Because that validates the lower bound but gives
  the direct solver the desired primal point, it is retained only as supporting
  evidence (`807a4a7e...13eb60`).
- The primary run instead initializes at `(0,0,0,0)`, whose independent AC
  objective is `2178.080428260`. The direct MIQCP then discovers the nonzero tap
  `(-1,-1,1,1)` without reading the M/B1 tap as a warm start and terminates
  Gurobi `OPTIMAL` after 470,182 nodes.
- The zero-start LB/UB are `2176.137467689 / 2176.139429978`, relative gap
  `9.0173e-7`. Its objective agrees with the proposed and exhaustive objectives
  within `1e-11`; maximum AC balance residual is `7.0225e-13` MVA and limit
  violation is zero. Direct runtime is `275.748 s`; total process wall including
  the `7.960 s` zero-tap initialization is `283.746 s`.
- All declared checks pass: global solver certificate, lower-bound order,
  expected tap and objective, nonzero zero-cost tap, no Cartesian
  materialization, and AC physics. Primary artifact SHA-256 is
  `f76fb3738433991b0853609c1bb28244241007dc5edce639c6ba226f58c0d7cb`.
- This closes the manuscript's deterministic mutually supported global
  discrete-AC comparator blocker. It does not solve the robust extensive form
  directly and does not change any Kocuk--Luo solver component. The remaining
  high-value computational blocker is a positive wider-domain or additional-
  network M certificate.

## 2026-07-20 Five-PST One-Percent Extension Benchmark

- The publication criterion is split after the user clarified that every
  extension need not close below `1e-6`. Core theorem evidence still requires
  all strict/integrated/spatial/AC certificates at tight tolerance. A scale row
  may instead pass the publication benchmark at gap `<=1%`, provided its M
  lower bound is solver-backed, its nonzero zero-cost incumbent is original-AC
  feasible, strict Luo validity passes, Cartesian taps are not materialized,
  raw access is reported, and an independent comparator agrees when used.
  Missing mandatory certificates keep the separate epsilon-global M label
  `PARTIAL`.
- The selected extension keeps PGLib case14 and adds the next zero-tap-loading
  cycle branch, giving PST branches `(1,2,0,3,4)`, 15 selector binaries, and
  `3^5=243` complete tap vectors. This raises the first-stage domain without
  changing network physics or solver architecture and was judged more likely
  to produce useful evidence than another case57/case118 attempt.
- Under a single `900 s`, four-core M run, the method selects the nonzero tap
  `(-1,-1,1,1,1)`. LB/AC-feasible UB are
  `2166.589282701 / 2175.825164252`, gap `0.424477%`; balance residual is
  `6.7626e-11` MVA and limit violation is zero.
- M evaluates 84 distinct full tap vectors (`34.57%`) and, with six pure
  references, touches 90/243 (`37.04%`). This is above the historical 30%
  target but is accepted and reported as moderate nonenumerative access rather
  than hidden or converted into a correctness failure. It installs 2,120 pOBBT,
  376 fractional-reanchor, eight Pareto, and 473 CGLP rows.
- Strict Luo is `PASS`. One leaf-parametric solve reaches its wall limit, so one
  dual leaf is missing; integrated Kocuk--Luo is `PARTIAL` and the final spatial
  certificate is not reached. The M row is therefore not called epsilon-global
  closure.
- Only after M ends, a zero-start exact direct MIQCP is run with 15 binaries and
  no Cartesian materialization. It independently discovers the same tap and
  objective `2175.825164253`, with solver LB `2175.607601994`, global gap
  `9.9991e-5`, 744,905 nodes, `521.199 s` direct runtime, and `524.397 s` total
  process wall. The M/direct objective difference is `1.573e-9`; its AC residual
  is `3.2845e-13` MVA with zero violation.
- Consolidated status is
  `PASS_PUBLICATION_BENCHMARK_AT_1PCT__PARTIAL_EPSILON_GLOBAL_M_CLOSURE` in
  `frozen_case14_pst5_one_percent_validation_v1.json/.md`. No further run is
  authorized for this case: extra decimal closure would not materially improve
  the paper claim.

## 2026-07-20 Objective-Gap Publication Policy Freeze

- The publication precision policy is now explicit. Core theorem-bearing small
  cases retain tight epsilon-global closure and every strict Luo, integrated
  Kocuk--Luo, spatial-cover, final-branching, and original-AC certificate.
- Breadth and extension rows may be positive at a solver-backed lower-bound to
  AC-feasible-upper-bound gap of at most `1%`. This threshold does not relax AC
  residuals, engineering limits, cut validity, or `PASS/PARTIAL` semantics.
- The five-PST `0.424477%` row already clears this publication tier. It will not
  be rerun simply to approach `1e-6`; further heavy computation is authorized
  only when it supplies a new evidence dimension or answers a concrete reviewer
  objection.

## 2026-07-20 Physical Interpretation And Reproducibility Freeze

- A two-point original-AC audit compares zero tap with the primary selected tap
  `(-1,-1,1,1)` without searching the tap domain or feeding information to M.
  Objectives are `2178.080428260 / 2176.139429978` and total active losses are
  `15.977136995 / 15.732090879 MW`, a `0.245046117 MW` (`1.5337%`) reduction.
- PST-branch active-flow changes are `+10.642476`, `+3.879006`, `-10.887522`,
  and `-10.973644 MW`: the taps reroute loop flow from branches 1--2 and 2--4
  toward 1--5 and 2--3. Maximum loading rises from `64.8076%` to `73.0514%`
  but remains feasible, so the mechanism is loss/cost reduction rather than
  peak-loading relief. Artifact status is `PASS_PHYSICAL_INTERPRETATION`, JSON
  SHA-256 `6e9538cf...922f95b`.
- The technical reproducibility manifest freezes commit
  `c12486b09de1fe12216d9aa892bc751eb506cdbd`, Apple M4 hardware and four-core
  budget, macOS 26.5.2, Python 3.12.7, Gurobi 13.0.2, CVXPY 1.9.2, Clarabel
  0.11.1, SciPy 1.18.0, exact package pins, seeds, tolerances, source hashes,
  solver ownership, and every manuscript-evidence hash.
- Manifest status is
  `PASS_TECHNICAL_REPRODUCIBILITY_PACKAGE__PARTIAL_PUBLIC_RELEASE_METADATA`.
  The remaining release inputs are author/affiliation/funding fields and a
  public repository URL; the remaining technical editorial work is the final
  reference/claim-integrity and independent reviewer audit.

## 2026-07-20 Reference-Integrity Correction

- DOI/Crossref metadata was checked for every DOI-bearing bibliography entry;
  cited non-DOI URLs resolve, and BibTeX reports no missing entry. The official
  publisher record confirms that the 2026 Yin--Charitopoulos article is volume
  5 despite inconsistent Crossref volume metadata, so the existing entry is
  retained.
- The search exposed two omitted close comparators: Jabr's 2025 TPWRS outer-
  approximation method for discrete ACOPF and McNamara et al.'s 2022 homotopy
  method for discrete ACOPF controls including adjustable transformers. Both
  are now cited and the novelty boundary explicitly states that this work is
  neither the first discrete ACOPF algorithm nor the first global certificate
  for discrete ACOPF.
- The Li--Grossmann generalized-Benders reference is upgraded from its 2019
  Optimization Online record to the final Journal of Global Optimization
  article, DOI `10.1007/s10898-019-00816-8`.
- The remaining novelty claim is deliberately narrower: solver-backed transfer
  of a covering spatial AC recourse partition into globally valid cuts over a
  factorized first-stage PST selector domain, with Luo aggregation and an
  anytime lower bound.

## 2026-07-20 Case57 Requested-Epsilon Closure

- The publication runner now exposes the Luo relative gap tolerance instead of
  hard-coding `1e-6` for B5/M. B3 keeps its historical `1e-3` comparator
  setting. Validation rejects nonfinite or out-of-range tolerances and records
  every nondefault epsilon in the artifact. The parameter-plumbing node is
  commit `3214c63`; `74` tests plus `82` subtests pass.
- The first case57 M run declared `epsilon=0.01`, reached LB/UB
  `37390.913560126 / 37600.524112907`, gap `0.557467%`, strict Luo `PASS`, and
  complete leaf coverage, but integrated status remained `PARTIAL`. The cause
  was isolated to the final branching-certificate helper, which still used a
  hard-coded spatial gap of `1e-6`; the artifact remains an uncommitted
  diagnostic and is not promoted into the paper.
- Commit `478ab0c` threads the same declared epsilon into the final Kocuk
  spatial optimality test. It does not change AC feasibility, engineering
  limits, conic-dual acceptance, CGLP residuals, leaf coverage, zero tap cost,
  or solver ownership. The Luo/spatial/publication regression passes `154`
  tests plus `212` subtests.
- The formal rerun uses PGLib v23.07 case57, four one-degree zero-cost PSTs on
  cycle branches `(7,6,10,8)`, domain `{-1,0,1}^4`, four cores, native reused
  ordinary OBBT, and the frozen Clarabel Kocuk/leaf/CGLP/Luo path. M selects
  nonzero `(0,1,1,1)` and closes at the same LB/UB and `0.557467%` gap in
  `845.919 s`.
- Every requested certificate passes: strict Luo, integrated Kocuk-Luo, the
  final three-node branching certificate, zero missing dual leaves, zero
  leaf-parametric failures, and original-AC residual/limit
  `5.565e-11 / 0`. M evaluates two distinct full-oracle taps; one additional
  integer reference gives `3/81 = 3.7037%` combined access. The artifact JSON
  SHA-256 is `87a68a69...80d2e2` and is committed at `919badf`.
- An independent Gurobi nonconvex MIQCP starts from the prior B3 candidate, not
  the M output. It selects `(-1,0,0,0)`, with LB/UB
  `37395.996618253 / 37582.439984830`, gap `0.496092%`, runtime `226.127 s`,
  AC residual `5.560e-11`, and zero violation. Its JSON SHA-256 is
  `b243d3a5...b8bc1e`.
- The intervals overlap and the two feasible objectives differ by `0.04812%`,
  but their taps differ. The permitted paper claim is therefore complete
  requested-epsilon M objective closure on a second network with low access,
  not exact tap identity, uniqueness, or broad scaling superiority.
- Case118 is not launched next. Its existing 13-position record fails to
  complete a first CGLP within 300 seconds, while the case57 result already
  fills the highest-value additional-network gap. More bus-count escalation
  would have lower expected publication value than consolidating this positive
  row into the manuscript and reproducibility manifest.
- The refreshed reproducibility manifest freezes evidence commit
  `919badf38b0b7e2972d9df05f02cc5891c9812a9`, adds both case57 artifacts and
  the PGLib case57 input, and passes every hash, semantic, environment, and
  solver-boundary check. JSON/Markdown SHA-256 values are
  `7e6750a3...fac1cc6 / 18cb6cf1...ad2fc1`.

## 2026-07-20 Case57 Matched Pure-Transfer Ablation

- The next heavy experiment targets the causal reviewer question exposed by
  the positive case57 row: whether its two full tap oracles result from
  inherited-partition transfer or merely from an easy instance. No case118
  escalation or new relaxation is introduced. The four rows retain the same
  case57 network, placement hash, four cycle PSTs, `{-1,0,1}^4` domain, zero
  tap cost, `epsilon=0.01`, 1,200-second cap, 31-node spatial setting,
  order-two perspective pool, reused four-thread Gurobi OBBT, and Clarabel
  leaf/CGLP/Luo path.
- An initial baseline diagnostic accidentally left ordinary OBBT at one thread.
  It is excluded from evidence. The formal baseline was rerun with the full
  row's four-thread OBBT setting; only transfer mode and its required reference
  rounds differ among the matched rows.
- Baseline, Pareto-only, fractional-only, and full all select `(0,1,1,1)` and
  return the identical LB/AC UB `37390.913560126 / 37600.524112907`, relative
  gap `0.557467%`. Every row passes strict Luo, integrated Kocuk-Luo, a final
  branching certificate, complete leaf accounting, and original-AC physics.
- Baseline uses three distinct full tap oracles in `914.071 s`. Pareto-only
  uses two in `837.109 s`; fractional-only uses three in `1015.458 s`; full
  uses two in `845.919 s`. Pareto and full therefore reduce expensive full
  oracle calls by `33.333%`; their observed wall reductions are `8.420%` and
  `7.456%`, respectively.
- Every mode still has three combined distinct tap touches. This is evidence
  that a fractional selector reference and its inherited leaf duals can
  replace one complete AC/Kocuk oracle, not evidence of fewer total touches.
  It must not be reported as a `3 -> 2` total-access reduction.
- Family isolation is exact: baseline has no cross-tap partition cuts;
  Pareto-only has one inherited baseline and two native current/core Pareto
  cuts; fractional-only has two inherited baselines and 175 exact fractional
  cuts; full has one baseline, two Pareto, and 175 fractional cuts. Thus
  case57 credits the native Pareto family, not fractional reanchoring.
- The cross-network interpretation is complementary rather than universal:
  case14 requires order-three fractional reanchoring to close in 19 full
  oracles while Pareto remains open after 24, whereas case57 Pareto closes in
  two and fractional-only needs three. Retaining both pure dual families is
  therefore empirically justified without a hybrid master.
- The aggregate artifact is
  `pglib_case57_pst4_pure_transfer_ablation_v1.json/.md`, status
  `PASS_CASE57_PST4_MATCHED_PURE_TRANSFER_ABLATION`. Aggregate JSON/Markdown
  SHA-256 values are `511892c0...fc58032 / 71ca821a...975d5a`; matched
  baseline/Pareto/fractional JSON hashes are
  `ed2a9610...bb5f32 / 1bb64cdd...bd180 / a83f6c13...1195b3`.
- The independent case57 MIQCP interval remains the comparator boundary. Its
  tap differs from M, so this ablation supports requested-epsilon objective
  closure and transfer-family attribution, not exact tap identity, uniqueness,
  or broad runtime superiority.
- The technical reproducibility manifest now freezes evidence commit
  `402c9feab28868c86f639417108f3097916dea83`, adds the aggregate and three
  matched source rows, and verifies 19 evidence files plus five support files.
  Its JSON/Markdown SHA-256 values are
  `1a5c7855...2445855 / c804674e...611fb2c`; every hash, semantic,
  environment, and solver-boundary check passes.

## 2026-07-20 Case57 Three-Scenario Compute Authorization

- The next experiment adds a genuinely new evidence dimension instead of more
  bus-count escalation: three-scenario TV-DRO recourse on case57 with four
  zero-cost cycle PSTs, `{-1,0,1}^4`, load multipliers
  `(0.98,1.00,1.02)`, nominal probabilities `(0.25,0.50,0.25)`, and full-L1
  TV radius `0.1`. Case118 remains unauthorized because it would answer a
  weaker reviewer question at much lower expected success probability.
- Before spending the heavy budget, a fixed three-tap original-AC screen checks
  only zero tap and the two taps already frozen by independent deterministic
  artifacts. It does not search the 81-vector domain. Zero tap is physically
  feasible with robust AC objective `37677.658232420`. The independent direct-
  MIQCP tap `(-1,0,0,0)` is feasible in every scenario and improves the three
  scenario objectives by `6.982178 / 6.898304 / 6.814066`, giving robust
  improvement `6.889807`. This is sufficient evidence that a nonzero robust
  physical signal exists.
- The deterministic M tap `(0,1,1,1)` is deliberately reported
  `INCOMPLETE`: its nominal AC solve did not find a feasible point within the
  60-second cap, while its two completed scenarios are both worse than zero.
  The aggregate audit is therefore `PARTIAL`; only the compute-authorization
  decision is `PASS_PHYSICAL_PRESCREEN`. No robust optimum, closure, or tap
  uniqueness is claimed.
- The artifact firewall is binding: no screened tap, objective, bound, or AC
  point may initialize, warm-start, bound, or cut the M run. The heavy method
  starts from `master_selected_only`; the screen authorizes compute and nothing
  else.
- The first screen invocation completed all solver work but rejected nonfinite
  values during strict JSON serialization. A second invocation wrote JSON but
  its Markdown renderer rejected the honest null from the incomplete solve.
  Both failures were isolated to serialization; the solver result was not
  changed or selectively rerun. Recursive finite-value conversion and null-safe
  rendering now preserve the incomplete row explicitly.
- The screen artifact is
  `pglib_case57_pst4_multiscenario3_two_candidate_ac_screen_v1.json/.md`, with
  JSON/Markdown SHA-256 values
  `f24b6288...9b231a2 / 0e2e2336...56b26dc`. Status is
  `PASS_PHYSICAL_PRESCREEN`; the complete Kocuk--Luo run remains pending.
- The frozen heavy protocol uses M only, three scenario workers under a four-
  core cap, one Gurobi thread per reused ordinary-OBBT model, Clarabel for all
  Kocuk spatial nodes, leaf duals, CGLP, and Luo aggregation, 31 spatial nodes,
  a 3,600-second Luo budget, 60 seconds per AC oracle, and declared outer/final
  relative gap `1%`. It retains the pure full-transfer families, order-two
  perspective anchors, order-three fractional reanchors, six reference rounds,
  and leaf-parametric cuts. No hybrid master is introduced.
- A positive row requires a nonzero tap, strict Luo `PASS`, integrated
  Kocuk--Luo `PASS`, at least nine final spatial nodes across the three
  scenarios, a branching certificate, zero missing leaves and leaf failures,
  original-AC residual and limit violation at most `1e-6`, and a valid
  LB/AC-UB gap at most `1%`. Cartesian truth information is forbidden.
  Full-oracle and combined access are reported transparently; `30%/40%` remain
  scale targets rather than mathematical-validity gates.

## 2026-07-20 Case57 Three-Scenario First M Result And Recovery Gate

- The frozen 3,600-second M run completed as `PARTIAL`, not closure. It reaches
  solver-backed LB `37506.445597784` after seven master iterations and 55
  Kocuk spatial nodes. Strict Luo is `PASS`, all 38 frontier leaves are either
  dual backed or certified infeasible, and no scenario worker fails.
- The run evaluates seven full tap vectors and six pure partition references;
  overlap leaves eight combined distinct taps, `8/81 = 9.8765%`. It installs
  3,216 pOBBT rows, 175 fractional-reanchor rows, six Pareto rows, 198 CGLP
  rows, and 25,967 leaf-parametric dual rows. Thus the factorized transfer path
  is active and strongly nonenumerative; cut generation is not the immediate
  blocker.
- No evaluated tap obtains finite original-AC upper bounds in all three
  scenarios under the 60-second recovery cap. Consequently M has no incumbent
  tap or UB, integrated Kocuk--Luo is `PARTIAL`, the final certificate is not
  attempted, and no objective gap or physical claim exists. Three late leaf
  bundles also reach their wall limits. Artifact JSON/Markdown SHA-256 values
  are `27a517bc...bc9f37d / 00f89026...3943bb`.
- This isolates the next action to incumbent recovery rather than more cut
  engineering: the valid LB is already only `0.4544%` below the independently
  screened zero-tap robust AC objective. A finite physical incumbent would put
  the outer requested gap below `1%`; the missing link is AC recovery, not a
  weak lower bound.
- One solver-resource recovery run is authorized. It changes only the outer
  wall from `3600` to `7200 s` and the per-scenario original-AC recovery cap
  from `60` to `300 s`. It retains `master_selected_only`, the exact scenario
  definition, placement, zero tap cost, pure transfer families, Gurobi reused
  OBBT, Clarabel Kocuk/leaf/CGLP/Luo ownership, 31-node spatial setting, and
  every mathematical and physical tolerance. No screened tap or AC point is
  supplied. This is an isolated solver-recovery test, not an unchanged retry.
- The recovery result is positive only under the original preregistered gates:
  nonzero tap, finite physical UB, gap at most `1%`, strict and integrated
  `PASS`, at least nine final spatial nodes with branching, zero missing leaves
  and leaf failures, and all original-AC checks at `1e-6`. Otherwise it remains
  `PARTIAL`, and no third unchanged M run is authorized.

## 2026-07-20 Case57 Three-Scenario M Closure

- The isolated recovery succeeds in `2157.915 s`, well before the expanded
  outer wall. M selects the nonzero zero-cost tap `(0,1,1,-1)` and returns
  solver-backed LB/AC UB `37460.154498136 / 37682.229531378`, relative gap
  `0.589336%`. Termination is the declared `1%` gap, not wall time.
- The full mathematical chain passes: strict Luo `PASS`, integrated
  Kocuk--Luo `PASS`, three branching oracles in the final nine-node covering
  certificate, one certificate CGLP cut, zero missing leaves, zero leaf-
  parametric failures, and original-AC residual/limit
  `5.586e-11 / 0` across the selected tap's three recourse scenarios.
- The active algorithm evaluates exactly one full tap and no distinct pure
  reference, so combined access is `1/81 = 1.2346%`. It does not materialize
  the Cartesian domain or use truth information. The 3,216 pOBBT and 175 exact
  fractional-reanchor rows lift the first master point enough that one complete
  three-scenario oracle plus final certification closes the requested gap.
- The artifact's outer status is mechanically `PARTIAL` because this comparator
  runner assigns top-level `PASS` only when a B1 truth row is present in the
  same artifact. The M row itself is `PASS` under every preregistered closure
  gate. This distinction must be retained in the paper and manifest until an
  independent comparator is added.
- JSON/Markdown SHA-256 values are
  `8008cd6d...8e98f9 / 6128bb01...20c800`. The failed 60-second run remains
  frozen as a negative solver-budget boundary; it is not overwritten or
  excluded.
- No further M rerun is authorized. The next high-value computation is an
  independent shared-selector three-scenario B2 direct-disjunction comparator
  with the identical uncertainty definition and no M tap, bound, cut, or AC
  warm start. It may support interval/objective agreement at the declared
  publication precision; exact tap agreement is tested rather than assumed.

## 2026-07-20 Case57 Robust B2 Numerical Isolation

- The first B2 invocation completes its scenario pOBBT preparation but CVXPY's
  default Gurobi MIQCP path raises `SolverError` before returning an incumbent.
  No artifact or scientific result is produced. A 120-second no-pOBBT
  reproduction exposes the native status: the QCP barrier reaches a root bound
  near `37410`, then all 161 discrete nodes end in `Numeric error` with zero
  integer solutions. This is a solver algorithm failure, not infeasibility.
- Two unsuccessful diagnostics test tighter barrier convergence and generic
  numeric focus; both retain the same failure and are not promoted. The
  decisive isolated change is Gurobi `MIQCPMethod=1`, its solver-backed outer-
  approximation algorithm. On the identical no-pOBBT model it finds an integer
  incumbent and valid bound in `5.03 s`, stopping at `0.5793%` under the
  requested `1%` gap. This establishes a high-confidence basis for one B2
  rerun rather than another blind attempt.
- The direct comparator now exposes its own relative-gap tolerance end to end
  instead of silently forcing `min(requested,1e-9)`. Gurobi receives the
  declared value, `MIQCPMethod=1`, and `MIPFocus=1`; feasibility, integrality,
  and optimality tolerances remain `1e-8`. The selected discrete tap is still
  recovered and audited in the original nonconvex AC equations, so the OA
  MISOCP incumbent is not treated as physical truth.
- This correction is confined to independent B2. It does not alter the M
  master, Kocuk spatial tree, Clarabel dual leaves, CGLP, Luo aggregation,
  pOBBT mathematics, tap cost, uncertainty set, or any certificate tolerance.
  The rerun remains fully firewalled from M.

## 2026-07-20 Case57 Robust Comparator Interval And Stage Freeze

- The isolated B2 rerun uses Gurobi's solver-backed MIQCP outer-approximation
  path with the preregistered `1%` direct gap. It completes one factorized
  shared-selector MISOCP plus three fixed-tap AC audits in `859.491 s`, with 12
  binaries and no materialized Cartesian tap vectors.
- B2 selects nonzero zero-cost tap `(0,-1,-1,1)`, returns LB/physical robust UB
  `37617.225759567 / 37678.118897885`, and closes its requested interval to
  `0.161614%`. Maximum AC balance residual is `5.5735e-11`; limit violation is
  zero. It uses three scenario AC calls under the four-core resource ceiling.
- M and B2 intervals overlap on
  `[37617.225759567,37678.118897885]`. Their feasible robust objectives differ
  by `4.110633`, or `0.01091%`; taps differ. This supports objective-interval
  agreement at the declared precision, not exact tap identity or uniqueness.
- The B2 row remains strictly `PARTIAL`: at least one scenario recovery returns
  a valid physical incumbent without the exact `OPTIMAL` status required by
  the comparator gate. No B1 truth exists. The result must not be called strict
  B2 closure even though the solver bound, requested gap, and AC physics pass.
- The consolidated artifact
  `pglib_case57_pst4_multiscenario3_requested_epsilon_closure_v1.json/.md` has
  status
  `PASS_M_CLOSURE_AND_REQUESTED_EPSILON_COMPARATOR_INTERVAL__PARTIAL_STRICT_B2_AC_STATUS`.
  It freezes M's `0.589336%` strict/integrated/final/AC closure with `1/81`
  access together with B2's overlapping `0.161614%` physical interval. Its
  JSON SHA-256 is `38a256b2...4bee9`; the B2 source JSON SHA-256 is
  `269981f0...16b93`.
- The raw evidence is committed at
  `f4c8b7d98816dc4ef79809c0d7d710bb40f1562a`. No further one-degree case57
  expansion or repetition is authorized in this task. The entire
  `{-1,0,1}`, one-degree layer is frozen as
  `ONE_DEGREE_TAP_THEORY_CLOSURE_ONLY`: it proves the mathematical connection
  and nonenumerative execution, not representative far-tap physical value.
- The physical-scope correction is moved to a separate task: 13 positions,
  `2.5` degrees per step, `[-15,15]` degrees, zero tap cost, and a preregistered
  load/congestion stress that preserves zero-tap feasibility. A positive row
  requires a materially far nonzero optimum, benefit over zero larger than the
  certified objective gap, and strict Luo, integrated Kocuk--Luo, final spatial
  coverage/branching, original-AC, independent-comparator, and nonenumeration
  certificates all `PASS`. Otherwise it remains `PARTIAL`.
- The refreshed technical reproducibility manifest freezes evidence commit
  `f4c8b7d98816dc4ef79809c0d7d710bb40f1562a`, verifies 24 evidence files and
  five support files, and adds a semantic gate that accepts M closure while
  requiring strict B2 and realistic far-tap claims to remain withheld. Its
  JSON/Markdown SHA-256 values are
  `78359bfa...15c80e / 87023bdc...fcdc3`; all hashes, environment checks, and
  declared semantic checks pass.

## 2026-07-20 Preregistered 13-Position Physical M Result: Partial

- This is a distinct Git-branch physical-evidence protocol, not a continuation
  or reinterpretation of the frozen one-degree theory rows. It uses PGLib
  v23.07 case30, two predeclared PSTs on cycle branches `(0,17)`, thirteen
  zero-cost positions per PST, `2.5` degrees per step, and range `[-15,15]`
  degrees. The sealed prescreen establishes the authorized zero-feasible
  congestion-stress setting without disclosing prescreen tap/objective data to
  M.
- The firewalled M experiment completes naturally as `PARTIAL_M_PHYSICAL`.
  It selects far tap `(4,3)`, produces an original-AC-feasible selected point
  in every one of the four scenarios (maximum residual `3.2745e-11`, zero limit
  violation), and passes its explicit three-node spatial-branching certificate.
  These are subchecks only, not a closure label.
- Mandatory closure gates fail: the M interval is
  `[6061.622813745491, 6832.6777518021]` with `11.284813%` gap; strict Luo and
  integrated Kocuk--Luo are `PARTIAL` after wall-time termination; and the M
  path reaches `100/169 = 59.1716%` full-tap access, above the preregistered
  near-enumeration limit of fewer than `84/169`. The run also logs one
  perspective-OBBT solver failure and time limits in five leaf-parametric,
  five leaf-feasibility, and seven hard-recourse-strengthening routines.
- The independent B2 comparator and finalizer are deliberately not launched.
  They cannot retroactively correct the failed M strict/gap/nonenumeration
  gates, and this preregistration authorizes neither a tuned retry nor a
  post-hoc gate change. Raw M artifacts and the execution log are retained;
  this branch is frozen at `PARTIAL / NOT COMPLETE` and supports no realistic
  far-tap-value or scalable nonenumerative-closure claim.

## 2026-07-21 Physical Closure V2 Pure-Transfer Preregistration

- A new Git branch, `codex/pst-13tap-physical-closure-v2`, starts from frozen
  V1 commit `7cb66ba4`. The network, two cycle-branch PSTs, 13-position domains,
  `2.5`-degree step, `[-15,15]`-degree range, zero tap cost, four congestion
  scenarios, ambiguity set, solver ownership, and all final certificates are
  unchanged.
- The main V1 failure has a concrete configuration cause. Its effective run
  retains `partition_reference_max_rounds=0` and
  `fractional_reanchor_interaction_order=None`; consequently the supposedly
  full method installs zero inherited-baseline, zero native Pareto, and zero
  exact fractional-reanchor master rows. The observed `100/169` access therefore
  does not test the complete pure transfer family.
- V2 activates only existing theory: `partition_transfer_mode=full`, six
  reference rounds, native current-master/product-simplex-core dual selection,
  and strict-fractional order one. For two 13-level PST blocks, `P-1=1` gives
  exactly `1+13+13=27` fractional re-anchor rows. Perspective anchors remain
  order one so the full two-block Cartesian product is never introduced.
- A two-iteration, 1800-second pilot is frozen before execution. Heavy M is
  authorized only if strict/integrated statuses pass, the complete transfer
  family appears without failures or timeouts, combined access is at most
  three, the pilot reaches a bounded gap/LB gate, and transferred rows lift at
  least 60% of 20 or more unvisited preregistered targets with median lift at
  least five and maximum lift at least 25 objective units.
- The pilot exposes only Boolean authorization and hashes to heavy M. A pilot
  `NO_GO` ends this branch as `PARTIAL`; a `GO` permits one 7200-second heavy M
  run. B2 and final benefit checks remain blocked until every heavy M gate
  passes. No post-hoc parameter change or automatic retry is authorized.
- Pilot attempt `PILOT-0` completes its solver work but fails before artifact
  creation because an intermediate infinite incumbent in the iteration trace
  is incompatible with strict `allow_nan=False` JSON serialization. No tap,
  bound, lift matrix, or GO/NO_GO gate is retained, so this is operational
  `SERIALIZATION_FAILURE_NO_RESULT`, not scientific evidence. A report-only
  recursive conversion of nonfinite trace values to JSON `null` is covered by
  regression testing; all solver controls remain byte-for-byte unchanged. The
  pilot is not automatically retried, and heavy M remains unauthorized.

## 2026-07-21 Physical Closure V2 Transfer Pilot Result

- After explicit user authorization, `PILOT-1` reran the byte-for-byte frozen
  solver protocol with only the tested report serializer changed. It completed
  normally in `487.0713297079783 s`, wrote strict JSON/Markdown/Boolean-gate
  artifacts, and returned `NO_GO` rather than an operational failure.
- The master selected `(0,6)` and `(-1,6)`. Each selected vector had at least
  one AC-infeasible scenario, so the strict Luo path correctly added an
  infeasibility no-good and did not enter feasible recourse. Consequently the
  intended full pure-transfer path had no eligible anchor: exact fractional,
  inherited baseline, and native Pareto row counts were `0/0/0`.
- The run retained LB `6048.796213368589`, produced no feasible incumbent or
  finite gap, and ended at the two-iteration cap with strict Luo and integrated
  Kocuk-Luo both `PARTIAL`. It touched only `2/169` joint taps, materialized no
  Cartesian product, used no exhaustive truth, and recorded zero worker, leaf,
  reference-selection, certificate, timeout, or fallback failures.
- All 24 unvisited preregistered transfer targets had zero lift. Thus the
  transfer-family activation, transfer-strength, finite-gap, and closure gates
  fail even though the access, lower-bound fraction, nonenumeration, and
  failure-free gates pass.
- Per the preregistered decision rule there is no heavy retry: heavy M, B2, and
  finalization remain `NOT AUTHORIZED`. V2 is frozen as
  `PARTIAL / NOT COMPLETE`; this result does not support realistic far-tap
  value or scalable nonenumerative closure.

## 2026-07-21 Physical Closure V3 Feasible-Anchor Preregistration

- V2 isolated a trigger-order failure rather than a negative transfer-strength
  result: both selected points were scenario-AC-infeasible, so the algorithm
  never formed a feasible Kocuk leaf partition from which baseline, Pareto, or
  fractional global rows could be derived.
- A new branch, `codex/pst-13tap-feasible-anchor-v3`, freezes the existing Luo
  `initial_tap_vector` path at `(0,0)`. The original physical prescreen already
  certified this zero-cost baseline as original-AC-feasible in all four frozen
  scenarios. After that first recourse query, the 13-by-13 factorized master is
  unrestricted; this is initialization, not tap fixing or a physical patch.
- No hybrid master, surrogate, changed scenario, changed objective, loosened
  certificate, or solver migration is introduced. Gurobi remains ordinary
  OBBT/AC only; Clarabel remains responsible for Kocuk nodes, leaf parametric
  SOCP duals, and Luo aggregation.
- The two-iteration V3 pilot preserves the V2 strength gates and adds an exact
  zero-first-path check. It must produce exactly 27 fractional rows, baseline
  and native Pareto rows, strict/integrated `PASS`, broad lift over at least 20
  unvisited registered targets, bounded gap/access, and zero failure counters.
  `NO_GO` again forbids heavy M; there is one pilot invocation and no retry.
- The V2 artifact has a reporting-only erratum: it displayed six partition
  reference rounds because theory defaults overwrote the pilot value during
  serialization, while the actual call used the registered pilot value one.
  V3 builds, asserts, invokes, and serializes one explicit effective
  configuration object so this discrepancy cannot recur.
- Registration SHA-256:
  `a800fd186000516d89634191be493e322aa9c50b7ef415601ea1c3f9da66ebc1`.
  Pilot, heavy M, B2, and finalizer are currently `NOT RUN / NOT AUTHORIZED`.

## 2026-07-21 Physical Closure V3 Pilot Result

- The one frozen V3 pilot completed normally in `1644.616855 s` and returned
  `NO_GO`. Its artifact correctly records the effective one-round pilot
  configuration, resolving the V2 reporting ambiguity.
- The zero-first hypothesis succeeded at the path-activation level. `(0,0)`
  produced UB `8215.306207099226`, strict Luo `PASS`, integrated Kocuk-Luo
  `PASS`, one baseline row, and one native Pareto row. The next master point
  `(-3,6)` was AC-infeasible and was excluded by a valid no-good.
- Combined selected/reference access was `3/169`; no Cartesian product or
  exhaustive truth was used. Worker, leaf solver, leaf certificate, and leaf
  timeout failures were all zero.
- The remaining blocker is now specific. The congestion-nominal fractional
  re-anchor exhausted its time limit, the current-master reference family was
  incomplete, and native selection used ten fallbacks. Hence exact
  fractional/baseline/Pareto counts were `0/1/1`, not `27/>=1/>=2`.
- The one accepted transfer row was extremely strong at its touched reference
  `(0,6)` (`+9685.620804584134`) but had zero lift at every one of 23 unvisited
  registered targets. LB remained `6048.796213380776`, giving a
  `26.371628%` gap.
- This is stronger diagnostic evidence than V2 but not cut-transfer or physical
  closure. V3 is frozen `PARTIAL / NOT COMPLETE`; heavy M, B2, and finalizer
  remain `NOT AUTHORIZED`. Any next protocol must target solver-backed
  fractional/reference dual completion and cross-point cut geometry, not add a
  hybrid master, alter physics, or merely increase iterations.

## 2026-07-21 Physical Closure V4 Dual-Completion Preregistration

- V3 isolated two concrete solver-backed blockers: four fractional scenario
  pools shared one sequential wall budget, and ten native weighted dual
  selections fell back to valid but weak min-Linf rows. It nevertheless proved
  the zero-first feasible anchor, strict Luo, integrated Kocuk-Luo, and bounded
  `3/169` access paths.
- V4 changes only execution of existing mathematics. Independent scenario
  fractional pools now run concurrently under one deadline. A weak certified
  `reference_dual_feasible` fallback is retried in the same built SOCP with the
  existing `reference_then_linf` source-optimal KKT Pareto selector. Baseline
  rows remain mandatory; an uncertified recovery retains the original valid
  fallback and records a failure.
- The physical case, scenarios, 13 positions, 2.5-degree step, `+/-15`-degree
  range, zero tap cost, factorized master, Kocuk spatial B&B, Luo CGLP, Gurobi
  OBBT, Clarabel leaf duals, tolerances, and zero-first policy are unchanged.
  Hybrid/B2 master embeddings, surrogates, Cartesian materialization, and
  exhaustive truth remain forbidden.
- The one-shot pilot keeps the V3 two-iteration/1800-second scope and four-core
  budget. Its stronger gate requires four effective fractional workers,
  exactly 27 fractional rows, complete baseline/Pareto families, no remaining
  fallback or recovery failure, broad unvisited lift, strict/integrated pass,
  bounded gap/LB/access, and all nonenumeration certificates.
- Registration SHA-256:
  `ae753a65beaf45bee9960f3786c5170c6d96310a84118df636a9e75bd9fb615b`.
  Pilot is `NOT RUN`; heavy M remains `NOT AUTHORIZED` pending Boolean `GO`.

## 2026-07-21 Physical Closure V4 Pilot Result

- The sole authorized V4 invocation completed normally in `1287.362949 s` and
  returned `NO_GO`; no retry was launched. It evaluated `(0,0)` and `(4,4)`,
  used reference `(6,5)`, and touched only `3/169` distinct pure taps.
- The principal V3 timeout blocker is closed. Four effective scenario workers
  completed all 27 exact order-one fractional re-anchor rows with 36 model
  builds and 504 workspace reoptimizations. No re-anchor recovery/refinement,
  leaf solver/certificate/time-limit, or worker failure was recorded.
- Cross-tap strength is now directly positive rather than inferred from row
  counts. `19/23 = 82.61%` unvisited registered targets were lifted; median
  lift was `3639.353924` and maximum lift was `26550.914829`. Strict Luo,
  integrated Kocuk-Luo, the LB fraction, access, and nonenumeration gates all
  passed.
- Same-model KKT Pareto recovery attempted seven V3-style weak fallbacks and
  certified all seven, leaving zero final fallbacks and zero recovery failures.
  However, two native selections failed earlier at
  `scaling_min_linf_not_solved`, one for each current/core reference family.
  Neither complete family could be aggregated, so Pareto master-row count was
  zero and the reference-round/selection gates failed.
- `(4,4)` was scenario-AC-infeasible, so zero tap remained the incumbent. The
  interval `[6058.215875377309, 8215.306207099226]` had `26.256968%` gap,
  failing the registered 20% pilot gate despite strong transfer away from the
  positive-positive weak region.
- Artifact SHA-256 is
  `afcf3f295b57b1cdf1e6f62e8995978168c3bbf48ccf91f0a91490df65a72a88`.
  V4 is frozen `PARTIAL / NOT COMPLETE`; heavy M, B2, and finalizer remain
  `NOT AUTHORIZED`. This result supports exact fractional-transfer and native
  fallback-recovery subclaims only, not complete physical closure.

## 2026-07-21 Final Physical V4-Path Preregistration

- The user superseded the pilot authorization rule and explicitly authorized a
  final rerun. Theory and solver ownership are frozen at the V4 implementation;
  the uncommitted V6 feasibility/selector prototype was discarded and no new
  selector, fallback, hybrid master, surrogate, physical equation, or tolerance
  is introduced.
- V4 is selected because its solver-backed order-one fractional family lifted
  `19/23` unvisited targets with median `3639.353924` and maximum
  `26550.914829`, while strict Luo and integrated Kocuk-Luo both passed. Its
  zero Pareto-row count is retained as a diagnostic rather than reused as an
  artificial hard gate.
- The final M budget is `21600 s` with four scenario workers, six V4 reference
  rounds, zero-first initialization, 31-node Kocuk oracles, and a 25% final
  branching-certificate reserve. B2 receives `3600 s` pOBBT plus `14400 s`
  direct factorized MISOCP time; original-AC audits receive `900 s/scenario`.
- Exactly six scientific gates are frozen: far M tap, fresh original AC,
  strict Luo, integrated Kocuk-Luo, factorized nonenumeration, and conservative
  zero-to-M benefit strictly larger than the M `UB-LB` certificate width.
  Pareto/fractional/baseline counts, access fraction, historical 30% access,
  one-percent attained gap, M/B2 tap agreement, and interval overlap are
  report-only diagnostics.
- The independent B2 runner reads no M artifact and receives no M tap. The
  finalizer alone combines M and B2, reruns fresh AC for zero/M/B2 taps, and
  evaluates benefit versus certified width.
- Machine registration SHA-256:
  `63bbe1790725bb0404ba2635ec21e1c6fdecb51b484e8d3dc09ae153f4a09962`.
  M, B2, and finalizer were `PREREGISTERED / NOT YET RUN` at this node.

## 2026-07-21 Final Physical V4-Path M Result

- The preregistered M invocation completed naturally in `6975.771641 s` and
  is retained as `PARTIAL_FINAL_M_V4`; no V6 selector/fallback, hybrid master,
  surrogate, Cartesian selector, or exhaustive-truth input was used.
- M selected the far tap `(4,0)` and closed its factorized master interval to
  `[6721.195620286526, 6721.195815958056]`, a `2.911261e-6%` relative gap and
  certificate width `0.0001956715305`. It touched `38/169` joint taps, installed
  27 fractional, six baseline, and ten Pareto rows, and passed the independent
  three-node spatial branching certificate. The Pareto count and access ratio
  remain diagnostics only.
- The original-AC point is physically feasible in all four scenarios: maximum
  power-balance residual is `3.2742e-11` and maximum limit violation is zero.
  However, three scenario solves reached the frozen 900-second audit limit
  with wide lower bounds, so the preregistered one-percent AC-audit gate is
  false even though all recovered points pass the physical equations.
- The decisive failure is certificate completeness rather than optimization
  gap. Strict Luo and integrated Kocuk--Luo are both `PARTIAL`. The run records
  two partition-reference failures, three native selection failures, two
  leaf-parametric time limits, two leaf-feasibility time limits, and incomplete
  hard-recourse strengthening under its allocated leaf budgets. It does retain
  zero missing dual leaves, 174 dual-backed leaves, 133 accepted required
  leaf-feasibility cuts, and a passing final branching certificate, but these
  subchecks do not override the strict aggregate status.
- The M artifact therefore passes only far selection and factorized
  nonenumeration among the five M-stage scientific checks. Per the frozen
  execution sequence, it is committed unchanged before the independent B2 and
  finalizer are run. Neither later stage may retroactively relabel this M result
  as complete.

## 2026-07-21 Final Physical V4-Path Independent B2 Result

- The firewalled B2 run completed its scientific work without opening M,
  receiving an M tap, reading exhaustive truth, or materializing 169 joint tap
  selectors. Its 26 binaries retain the two independent 13-level one-hot
  blocks and zero direct tap cost.
- The direct factorized relaxation selected `(4,-5)` and returned lower bound
  `6658.032258411287` after `1366.972521 s`, but it found no AC-feasible upper
  bound. A fresh four-scenario original-AC recovery then proved this selected
  tap robust infeasible, with every scenario returning `INFEASIBLE` rather than
  a time-limited absence of an incumbent.
- The independent zero-tap audit recovered a physically valid point with
  residual `1.2329e-12` and zero limit violation, but its robust interval
  `[6052.498379745544,8215.306207099242]` did not close to one percent under
  the frozen 900-second-per-scenario limits. Consequently the strict B2
  interval, zero-audit, and selected-audit checks fail; nonenumeration, worker,
  and zero-cost checks pass. The artifact is
  `PARTIAL_FINAL_B2_V4 / NOT COMPLETE`.
- JSON and Markdown artifacts were written before a report-only terminal
  failure: the final console summary rejected the infinite upper bound under
  `allow_nan=False`. The frozen source hash is left unchanged and the expensive
  solver work is not repeated merely to repair stdout formatting. The raw log
  records this operational serializer failure explicitly.

## 2026-07-21 Final Physical V4-Path Finalizer Result

- The frozen finalizer first stopped before any AC solve because its helper
  passed three taps to the library's one-tap-only `BASELINE` audit mode. The
  frozen file and registration hash were not changed. The logged recovery
  invocation replaced only that runtime label with the library's existing
  multi-tap `TRUTH` mode; it solved the same zero, M, and B2 taps with the same
  original-AC equations, 900-second per-tap-scenario budgets, four workers,
  one solver thread per worker, tolerances, and six scientific gates.
- The fresh audit confirms physical feasibility of zero and M `(4,0)` with
  residuals at most `3.2742e-11` and zero limit violation. It independently
  reconfirms B2 `(4,-5)` as robust infeasible in all four scenarios. Neither
  feasible tap closes its original-AC lower bound to one percent: zero has
  `[6039.371736042709,8215.306207099242]` and M has
  `[4512.3712669438055,6721.195815958052]` under the frozen audit budget.
- The preregistered conservative benefit is therefore
  `6039.371736042709 - 6721.195815958052 = -681.824079915343`, versus the M
  certificate width `0.000195671530491`. The benefit gate fails. This does not
  assert that the feasible M point is more expensive than the feasible zero
  point; it states only that the required lower-versus-upper global certificate
  is absent.
- Final scientific checks are: far tap `PASS`, factorized nonenumeration
  `PASS`, original AC `FAIL`, strict Luo `FAIL`, integrated Kocuk--Luo `FAIL`,
  and benefit over certified gap `FAIL`. Integrity also records the already
  partial M/B2 statuses and missing finite B2 upper bound. M/B2 taps disagree,
  their intervals do not overlap, M access is `38/169`, and the ten Pareto rows
  remain diagnostics only.
- The final status is
  `PARTIAL_13TAP_FINAL_PHYSICAL_V4_EVIDENCE / NOT COMPLETE`. The V4 transfer
  path has supplied strong cross-tap and nonenumeration evidence, but this
  final case does not support a strict realistic-PST physical-value closure or
  a complete Transactions claim. No post-hoc solver, selector, fallback,
  threshold, or physical-model change is made.

## 2026-07-21 Case30 Original-AC Benefit-Certificate Preregistration

- The generic final AC audit failed to prove benefit because three zero-tap
  scenario lower bounds remained weak. The registered benefit inequality does
  not require a one-percent solution of the complete zero-tap optimum: it is
  sufficient to prove that zero tap cannot attain the selected feasible M
  objective plus a margin larger than the frozen M certificate width.
- A post-M validation-only certificate is therefore frozen before execution.
  It fixes zero tap in each of the four original scenarios and asks the exact
  nonconvex AC solver whether any solution exists below
  `6821.195815958052 = U_(4,0)^AC + 100`. Every scenario must return the global
  infeasibility status `OBJECTIVE_CEILING_SET_INFEASIBLE`.
- The run uses 300 seconds per scenario, four workers, one thread each, and the
  unchanged final physical inputs. It performs no tap search, reruns no M/B2
  method, changes no cut, and cannot feed information back into the completed
  algorithms.
- A pass proves a conservative original-AC benefit lower bound strictly above
  100, versus M width `0.000195671530491`. It does not repair the final run's
  strict Luo, integrated Kocuk--Luo, B2, or six-gate aggregate status.

## 2026-07-21 Case30 Original-AC Benefit-Certificate Result

- The preregistered validation completed in `1.251115 s`; the four parallel
  scenario solves used `3.973354` solver-work seconds. Every fixed-zero-tap
  original nonconvex AC model returned
  `OBJECTIVE_CEILING_SET_INFEASIBLE` at the common ceiling
  `6821.195815958052`. There were no worker failures or feasible points below
  the ceiling.
- Since every scenario optimum is strictly above the common ceiling, every
  admissible probability vector in the frozen TV ambiguity set gives a
  zero-tap robust objective above that ceiling. The selected `(4,0)` original-
  AC upper bound is `6721.195815958052`; hence the conservative physical
  benefit lower bound is strictly greater than `100`.
- This lower bound is `511060.55` times the frozen M certificate width
  `0.000195671530491`. Far selection, zero and selected physical feasibility,
  zero tap cost, all-scenario global ceiling infeasibility, worker integrity,
  and benefit-over-width checks all pass.
- Status is `PASS_CASE30_13TAP_ORIGINAL_AC_BENEFIT_CERTIFICATE`. This resolves
  the independent physical-benefit subclaim that the generic full-gap AC audit
  could not certify. It does not alter the M execution, repair strict Luo or
  integrated Kocuk--Luo, close B2, or retroactively relabel the original final
  six-gate artifact.

## 2026-07-21 TPWRS Evidence and Claim Audit

- A read-only manuscript audit now maps every requirement from the PST
  DistFlow note, Kocuk spatial SOCP branch-and-cut, Luo-Mehrotra decomposition,
  and the parameterized-OBBT mathematical mainline to its implementation,
  tests, and frozen evidence. The report is
  `docs/reviews/2026-07-21-tpwrs-evidence-and-claim-audit.md`.
- The audit finds no missing mathematical-mainline module. Complete case14 and
  case57 evidence exercises the factorized master, original-AC upper oracle,
  Kocuk spatial lower oracle, covering leaf dual rows, scenario CGLP,
  worst-distribution aggregation, and final master as one solver-backed loop.
  The realistic 13-position row remains partial because its strict Luo and
  integrated Kocuk-Luo gates did not complete under the frozen run.
- The new original-AC benefit certificate makes the manuscript's existing
  statement that the 13-position benefit is uncertified stale. The permitted
  replacement is narrow: the zero-to-selected benefit is strictly greater
  than 100 and exceeds the M width, while strict Luo, integrated Kocuk-Luo,
  B2, and the original six-gate finalizer remain partial.
- The novelty audit identifies two nearest-prior-art strands that must be added
  before submission: Phan-Ghosh's 2014 two-stage nonconvex stochastic ACOPF
  outer approximation and Lan et al.'s 2021 stochastic AC-OTS generalized
  Benders method. Neither invalidates the narrow contribution based on
  selector-affine Kocuk leaf rows and a Luo scenario CGLP, but omitting them
  creates an avoidable reviewer objection.
- The preregistered finalizer source remains byte-for-byte frozen at hash
  `f81ec41345f58617d76455ae4f0a9e75de514fdd970433233ad8bd517ec40038`.
  Its one-tap-only `BASELINE` label does not reproduce the logged multi-tap
  `TRUTH` execution. A separate release erratum must preserve the immutable
  registration while making that one semantic correction auditable; it is not
  folded into this theory/evidence-audit commit.
- The 260-test theory/code surface initially returned 257 passes and three
  stale-mock failures after the native reusable perspective-OBBT architecture
  replaced per-objective model construction. The tests now target the reusable
  workspace and its Clarabel recovery path; the affected file passes 20 tests
  and 194 subtests. The finalizer/theory/claim/readiness/perspective regression
  set passes 52 tests and 219 subtests with the preregistered hash restored.
- Decision: do not authorize another heavy experiment. The next leverage is
  manuscript claim repair, missing-prior-art positioning, release-manifest
  refresh, and independent power-system/methodology/adversarial review.

## 2026-07-21 Revision 2 Claim Integration and Release Erratum

- Revision 2 now states the E14 split scope consistently in the abstract,
  contribution list, dedicated 13-position subsection, breadth table,
  limitations, conclusion, asset register, and revision log. The independent
  original-AC ceiling certificate supports benefit strictly above `100`, more
  than `5.11e5` M widths, while strict Luo, integrated Kocuk--Luo, and B2
  corroboration remain `PARTIAL`.
- Added Phan--Ghosh's two-stage stochastic nonconvex ACOPF outer approximation
  and Lan et al.'s stochastic AC-OTS generalized-Benders method to the
  introduction, positioning table, and bibliography. The claim remains narrow:
  factorized discrete PST selectors receive globally valid rows from a
  covering Kocuk spatial AC leaf family through Luo convexification.
- The manuscript compiles to a 12-page PDF with no undefined citations,
  undefined references, or overfull boxes. Claim-scope, benefit-certificate,
  finalizer, readiness, and release tests pass.
- A broader solver-backed mainline regression covering strict Luo, spatial
  branching and cover, leaf parameterization, and factorized CGLP passes 150
  tests and 241 subtests in 695.03 seconds. One existing Clarabel accuracy
  warning remains non-fatal; no test fails.
- The preregistered finalizer remains untouched at SHA-256 `f81ec413...40038`.
  A hash-sealed erratum entry point changes only the non-overwriting output
  path and `audit_kind="BASELINE"` to `audit_kind="TRUTH"`; a source-equivalence
  test rejects any additional change. This is release-only and changes no
  theory, solver, gate, or experiment result.
- The refreshed technical reproducibility manifest freezes commit
  `fe1c58d5b941d765f059eb45cf084d3987efc202`, verifies 28 evidence files and
  10 support/protocol files, and records E14 as
  `PASS_PHYSICAL_BENEFIT_AND_NONENUMERATION__PARTIAL_STRICT_METHOD_CLOSURE`.
  JSON/Markdown SHA-256 values are
  `319605bb487684abcb6f13152057341048bd8039f4e7389098ab82fe1ff708df`
  and `cd353979926ea1daaed25e916a0594a1ebaef5fce381a6e048d382fa26607457`.
- Commits `44c9590` and `fe1c58d` preserve the manuscript revision and release
  erratum as separate reviewable nodes. No additional heavy optimization run
  was required.

## 2026-07-21 TPWRS Three-Lens Internal Review

- A final internal adversarial review examined the frozen package through
  power-system, global-optimization, and claim-evidence lenses. The report is
  `docs/reviews/2026-07-21-tpwrs-three-lens-internal-review.md`; it is explicitly
  an internal simulation rather than an independent external peer review.
- No remaining P0 mathematical, physical-model, or claim-scope defect was
  found. The complete case14/case57 evidence supports the central method, while
  E14 remains split: far-tap AC feasibility, certified benefit, and 38/169
  access are positive; strict Luo, integrated Kocuk--Luo, and B2 corroboration
  remain `PARTIAL`.
- The manuscript now uses consistent ambiguity-set notation, a proper minimum
  operator, the sealed `fe1c58d` evidence commit, PGLib objective-cost units,
  and explicit single-period/base-topology/synthetic-scenario limitations.
- The final IEEEtran build is 12 pages with no undefined citation/reference,
  duplicate definition, or overfull box. Key result and boundary pages were
  visually inspected. The focused release/manuscript regression passes 14
  tests; the previously recorded broad mainline remains 150 tests plus 241
  subtests passed.
- The next leverage is external human review and release metadata, not another
  heavy optimization run. Author, affiliation, funding, conflict, public
  repository, and clean-checkout reproduction fields remain submission tasks.

## 2026-07-21 Clean-Clone Release Reproduction

- A local `--no-hardlinks` clone at commit `04e7653d` was created outside the
  working tree. It contains Git history and all committed files but none of the
  source worktree's untracked experiment outputs, caches, or local virtual
  environment.
- From that clone, the manifest builder returned
  `PASS_TECHNICAL_REPRODUCIBILITY_PACKAGE__PARTIAL_PUBLIC_RELEASE_METADATA` and
  regenerated the exact sealed JSON and Markdown hashes
  `319605bb...708df` and `cd353979...7457`; the clone remained Git-clean.
- The clean clone passed 35 release/claim tests plus 7 subtests. A separate
  solver-backed mainline run passed 154 tests and 417 subtests in 692.24 seconds
  with the one recorded non-fatal Clarabel accuracy warning. This run exercises
  the Luo loop, factorized CGLP, leaf parameterization, Kocuk spatial solver,
  pOBBT validity, and perspective bridge without reoptimizing a publication
  case.
- The manuscript built from the clean clone to a 12-page letter-size PDF. Its
  final log contains no undefined citation/reference, duplicate definition, or
  overfull box. No source, evidence, or manuscript claim changed during this
  reproduction.
- The audit exposed a genuine public-release usability gap: no top-level README
  identified the environment, fast manifest gate, solver-backed gate,
  manuscript command, status boundary, or heavy-run policy, and pytest was not
  separately pinned. `README.md`, `requirements-test.txt`, and focused guard
  tests now supply that release surface without changing the frozen scientific
  architecture or evidence manifest.
- Because the manifest builder deliberately rechecks the exact M4 hardware,
  Git history, and solver versions, it is not the right first command on an
  arbitrary reviewer machine. A standard-library-only, read-only verifier now
  checks both sealed manifest hashes, all 38 frozen files, semantic statuses,
  and the E14 split boundary while explicitly making no current-platform
  reexecution claim. Missing evidence files are covered by a negative test.
- The local clean-clone action is complete. It must be repeated from the final
  public remote after the user supplies repository metadata and a license.
- After release commit `cb30f7b`, a second no-hardlink clean clone verified the
  new public surface itself. The portable verifier passed under `/usr/bin/python3`,
  the exact-environment builder regenerated the same JSON hash, 39 release
  tests plus 7 subtests passed, and `git status --short` remained empty. This
  second pass used only files committed at `cb30f7b`; the earlier 154-test
  solver-backed run need not be repeated because the release commit changed no
  solver, model, test target, data input, or evidence record.

## 2026-07-21 Public Repository Hygiene Audit

- The current tree's largest blob is `104263806` bytes, just below 100 MiB, but
  the internal Git history contains prior JSON blobs of `167115348`,
  `166365175`, and `166350441` bytes. A direct full-history GitHub push is
  therefore not a valid release plan even though the checked-out tree passes
  all technical gates.
- Git LFS is not installed. Rewriting the internal history would change commit
  identifiers and was neither necessary nor authorized. The selected
  non-destructive path is a separate one-root-commit public snapshot while the
  internal branch preserves the complete research audit trail.
- Three current-tree intermediate JSON files above 65 MB are not referenced by
  the frozen evidence/support manifest, stress protocol, final aggregate,
  source, or tests. They are registered for omission from the public snapshot.
  Two similarly large SAA/DRO training artifacts are retained because the
  preregistered protocol and held-out result name them directly.
- No credential value was found. All committed Gurobi license-ID fields are
  null; no WLS secret, private key, API key, password, or license file is
  tracked. Frozen comparator evidence and raw logs do retain benign
  `/Users/jielv/...` provenance strings, which are disclosed rather than
  silently rewritten.
- The complete findings, exact file sizes/hashes, official hosting references,
  release-snapshot boundary, and pending owner decisions are in
  `docs/public_release_hygiene.md`.

## 2026-07-21 Public Release Snapshot Candidate

- Created `codex/public-release-snapshot` at root commit
  `e0e738939faa1e7f9ed428ad61c2e87afd750a24` without switching or rewriting the
  research branch. Its source tree is internal commit `86186a41`; the tree diff
  contains exactly the three registered intermediate-file exclusions.
- The branch has one commit and 875 files. Its largest blob is `67298330` bytes,
  and no frozen evidence/support file is omitted. A network-style
  `--no-local --single-branch` clone has a 42.21 MiB Git pack and a 473 MiB
  checkout, with no internal oversized history transferred.
- In that clone, the standard-library portable verifier returned
  `PASS_FROZEN_ARTIFACT_INTEGRITY`; 39 release tests plus 7 subtests passed; the
  manuscript built to 12 pages with no final undefined citation/reference,
  duplicate definition, or overfull box. The clone remained Git-clean.
- The exact manifest builder was intentionally not presented as a public-
  snapshot gate because its `freeze_commit_exists` check requires the preserved
  internal ancestry. The checked-in manifest itself and all 38 frozen files are
  still byte-for-byte verified by the portable path.
- The candidate has not been pushed. Public URL, license, author/funding
  metadata, and acceptance of the disclosed inert local-path provenance remain
  owner decisions.

## 2026-07-22 Case14 Four-PST 13-Position Physical Attempt

- Frozen case14 V2 uses public PGLib v23.07 data, PST branches `(0,1,2,7)`,
  four factorized 13-position zero-cost selectors, and three held-out load-
  redistribution scenarios. The formal original-AC gate passes at zero and at
  far sentinel `(-3,-4,-1,-1)`. Its observed robust improvement is
  `5.6606286377%`, with conservative benefit `185.1746933354`.
- V2 M ran for about 5.3 hours but failed only at HiGHS selector decoding after
  an integer value exceeded the generic `1e-7` interface tolerance by solver-
  scale roundoff. V3 preregistered the sole numerical change: decode at
  `1e-5`, then immediately re-encode an exact one-hot point. Targeted master
  and scenario-process tests pass; no cut, scenario, physics, or solver
  architecture changed.
- The V3 M artifact is `PARTIAL_CASE14_FINAL_M_V4`: selected tap `(0,0,0,0)`,
  lower/upper bounds `2409.3497848662/3271.2919170128`, gap `26.3486767312%`,
  and wall termination after 539 master iterations. Strict Luo, original AC,
  and factorized nonenumeration pass; integrated Kocuk-Luo, far selection, and
  the two-percent gap gate fail. Combined access is `545/28561` (`1.9082%`).
  The run adds 531 exact no-goods but no accepted Pareto or fractional-
  reanchor master row, so behavior remains dominated by weak transfer.
- A post-M diagnostic did not inject any result back into the master. For the
  frozen far sentinel, plain SOCP and Kocuk roots are feasible in every formal
  scenario. Full Kocuk callback roots pass with gaps `0.4356%`, `0.3364%`, and
  `0.4057%`. Rebuilding each exact M context yields 4,240 valid pOBBT rows per
  scenario and PASS for the selected perspective cut, spatial cover, original
  AC recovery, and leaf-parametric dual bundle. The M failure is therefore an
  unvisited-far-tap/cross-tap-strength failure, not a false infeasibility or
  AC/SOCP model mismatch.
- Independent B2 remains firewalled from M and training truth. Its factorized
  MISOCP terminates optimal at `(4,0,3,-5)` with lower bound
  `3026.3782747181`, but fresh original AC proves that tap infeasible in all
  three scenarios. It has no finite upper bound and is correctly serialized
  as `PARTIAL_CASE14_FINAL_B2_V4`. The trailing console summary then rejects
  the infinite value under strict JSON; the evidence files had already been
  written and retain the partial result.
- The frozen finalizer cannot aggregate the two failed rows because its known
  `BASELINE` audit label rejects a multi-tap audit. No final PASS artifact is
  produced. Even without that packaging step, mandatory M, integrated, gap,
  and B2 checks have already failed. This attempt is frozen as
  `PARTIAL / NOT COMPLETE` and cannot support a case14 13-position closure
  claim.

## 2026-07-22 Order-Two Performance Stabilization

- The authorized order-two training preflight was interrupted after roughly
  three hours before it wrote an artifact. Four 13-position selector blocks
  produce 1,067 order-zero/one/two anchors and 85,360 pOBBT objectives for the
  40 default branch variables. The old batch loop copied an ever-growing tuple
  after every solve, so result accumulation alone was quadratic.
- Commit `793f9cd6` replaces that hot accumulator with a list while preserving
  the public immutable tuple result. A 100,000-item callback check completes in
  about 0.004 seconds and preserves order and counts.
- Commit `2e21448a` partitions anchors deterministically across independent
  spawn processes. Each worker builds one reusable Clarabel SOCP and
  reoptimizes its assigned objectives; task results are restored to the exact
  serial order. On a controlled case14 order-two, one-variable slice, one
  worker took 91.0186 seconds and four workers took 31.5325 seconds (2.8865x).
  Both solved all 2,134 tasks with zero failures and the same maximum audited
  dual gap. B2 preprocessing receives the same stagewise core budget.
- The Luo factorized HiGHS master now has one persistent native model. Product
  one-hot rows are built once; certified master cuts and exact AC-infeasibility
  no-goods are appended; primary and deterministic tie-break objectives are
  switched in place. A 500-round structured case14 master check gives one
  build, 1,000 reoptimizations, identical taps and bounds, and 1.1934x speedup
  over repeated SciPy/HiGHS construction. A harder synthetic master showed no
  speed claim, so persistence is treated as removal of rebuild overhead rather
  than a universal solver-speed claim.
- These changes do not alter PST physics, scenarios, pOBBT inequalities, Luo
  aggregation, Kocuk spatial branching, or the factorized nonenumeration
  domain. The interrupted V2 preflight remains without an artifact. A new
  hash-sealed execution amendment is required before rerunning it.
- That amendment is now frozen at
  `experiments/case14_13tap_v4_order2_training_v3_performance_preregistration.json`
  with SHA-256
  `8a050c1313bb18524bb80c38a8bf32417e47508960c37f4acaf30fbdbf54068e`.
  It preserves every original training gate and records the interrupted V2,
  three implementation commits, exact source hashes, and the controlled
  speed/equivalence measurements. V3 remains training-only; failure forbids
  opening the independently held formal scenarios, B2, or finalization.
- The sealed V3 rerun completed in `14021.5344` seconds and wrote artifacts
  with JSON/Markdown SHA-256 values `782f25fc...745b` and
  `26888d0c...6fa4`. The live row confirms that all three lifecycle changes
  were exercised: pOBBT requested and used four workers for all 85,360 rows,
  the master was built once for 23 logical solves and 46 in-place
  reoptimizations, and no scenario worker failed.
- The training gate is nevertheless `PARTIAL_ORDER2_TRAINING_NO_GO`. M selects
  `(0,0,0,0)` with lower/upper bounds
  `2420.8264103172/3272.6399912703`, a `26.028331%` gap, 21 distinct touches
  out of 28,561, 19 exact AC-infeasibility no-goods, two branching oracles,
  and 47 main-loop spatial nodes. Original AC and factorized nonenumeration
  pass; far selection, five-percent benefit, strict Luo, integrated
  Kocuk-Luo, and the two-percent gap gate fail.
- Fixed-tap scenario oracles consume `11983.2907` seconds, about `85.5%` of
  total M wall time. The requested Python accumulation, pOBBT scheduling, and
  master-rebuild bottlenecks are therefore removed and evidenced, but the
  remaining dominant cost and the weak cross-tap lower bound are algorithmic,
  not another master lifecycle defect. Per the preregistration, formal rows,
  B2, and finalization remain unopened.
- A post-run editorial/methodology/adversarial delta review is recorded in
  `docs/reviews/2026-07-22-case14-order2-delta-review.md`. It finds no
  contradiction with the current manuscript because realistic-range strict
  closure is already disclosed as partial. The failed training row remains in
  the development ledger rather than being promoted into the paper or frozen
  release manifest. No unchanged retry, order-three pOBBT expansion, formal
  scenario, B2, or finalizer run is authorized under this branch.

## 2026-07-22 External Review Handoff

- `docs/reviews/tpwrs_external_review_packet.md` now gives independent power-
  systems and global-optimization reviewers one auditable reading path through
  the manuscript, literature mainline, certificate chain, evidence hierarchy,
  claim boundaries, and fast release verifier.
- The packet names concrete review questions and requires every objection to
  identify a claim/equation/table, authoritative evidence, severity, and the
  smallest valid repair. It does not treat an internal review as independent
  evidence and does not authorize a heavy rerun without a specific unsupported
  manuscript claim.
- Every named theory and evidence path was checked in the current worktree.
  The standard-library portable verifier again returned
  `PASS_FROZEN_ARTIFACT_INTEGRITY`, with all 38 frozen hashes and the exact
  split claim passing; it makes no current-platform solver reexecution claim.
- No manuscript, frozen evidence artifact, manifest, source model, solver
  architecture, or public-release snapshot changes in this handoff.

## 2026-07-22 Manuscript QA and Claim Locator

- The local manuscript PDF had been older than its tracked TeX source. It was
  regenerated with the documented `latexmk` command to 12 letter-size pages.
  The PDF remains an intentionally ignored build artifact; the review packet
  now says this explicitly instead of implying that the binary is committed.
- All 12 rendered pages were inspected. Equations, Algorithm 1, Tables I--VIII,
  two-column transitions, references, headers, and footers have no clipping,
  overlap, or unreadable content. The final log has no undefined citation or
  reference, duplicate label, overfull box, or LaTeX warning.
- One genuine wording mismatch was repaired: zero tap is now described as a
  neutral feasible starting point rather than as being allowed only at
  initialization. This aligns Algorithm 1 with the factorized zero-cost tap
  domain and does not change any model, solver path, artifact, or result.
- The external-review packet now maps every mathematical link from the PST
  DistFlow note, Kocuk spatial theory, Luo--Mehrotra decomposition, and the
  immutable implementation mainline to exact manuscript equations/pages,
  code modules, tests, and frozen evidence tiers. Every listed path exists.
- The abstract, contribution list, experiment-scope discussion, and conclusion
  were cross-checked. They consistently separate complete core closure and
  declared-epsilon case57 closure from the PARTIAL realistic-range case30 row,
  and they make no broad-scaling, exact-case57-tap, or globally certified
  held-out-cost claim. No heavy experiment was rerun.

## 2026-07-22 Case57 13-Position Experiment Design

- The next experiment is chosen to fill one specific paper-level gap: no
  current row simultaneously has a representative `13 x 2.5 degree` PST range
  and complete strict Kocuk--Luo closure. The existing case30 row supplies the
  physical half only; the case14/case57 three-level rows supply the strict
  method half only.
- The selected target is case57 with two zero-cost cycle PSTs and 13 positions
  each. Case57 is preferred because its frozen three-level deterministic and
  robust rows show the strongest transfer, closing with two and one full
  oracles. With two PSTs, order-one block-face references are already `D-1`
  interaction order, unlike the failed four-PST order-two case14 attempt.
- Training is an original-AC-only screen over preregistered total-controlled
  load redistributions toward the bus12 expensive-generation corridor. It may
  select the formal pressure center and branch placement, but no training tap,
  objective, bound, or AC state may enter the formal M run.
- The training GO gate requires zero-tap feasibility, a physically feasible
  tap of at least 10 degrees, at least 5% objective improvement, at least 50 MW
  of cheap-generation increase and expensive bus12-generation decrease, a
  20 MVA top-corridor flow change, and zero worker failures. Failure stops the
  campaign rather than triggering a case14 retry.
- The frozen registration is
  `experiments/case57_13tap_training_preregistration.json`, SHA-256
  `424102d5...e7f0e`. A PASS will authorize a separate formal preregistration
  for independent three-scenario DRO, one-percent M closure, strict Luo,
  integrated Kocuk--Luo, original AC, factorized nonenumeration, and an
  independent post-M comparator. It is not itself closure evidence.

## 2026-07-23 Case57 13-Position Training V1 Result

- The frozen V1 screen completed in `2300.7643` seconds: 72 pressure profiles,
  29 zero-tap feasible profiles, 452 original-AC calls, four cycle-independent
  pair candidates, 116 evaluated pair/tap rows, and zero worker failures.
- The registered result is `NO_GO`. No row passes every physical gate, so V1
  does not authorize a formal M run. The result remains training-only and no
  tap, objective, bound, or AC state is released to a master.
- A short-horizon row at profile
  `structured_target03_scale1.0500_amp0.2500`, branches `(21,6)`, and tap
  `(-4,0)` appeared to improve the zero incumbent by `7.7239%`, reduce bus12
  generation by `69.73 MW`, and move `119.60 MVA` on a top-loaded branch. It
  failed the preregistered cheap-generation gate.
- A necessary 300-second matched original-AC diagnostic then showed why the
  row must not be promoted: the improved zero-tap incumbent is
  `40079.016078`, below the far-tap incumbent `40110.749349`. Their respective
  global gaps remain `3.5670%` and `5.9053%`, but the feasible comparison alone
  reverses the apparent short-screen benefit. V1's 12-second zero solves were
  adequate for feasibility and placement signals, not for economic ranking.
- The next screen must therefore preserve the 10-degree and 5% gates while
  replacing independent cold starts with load-continuation and matched warm-
  start confirmation. Merely deleting the failed generation gate or launching
  M on the apparent V1 winner is forbidden.

## 2026-07-23 Case57 Continuation Training V2 Freeze

- V2 is a scientific correction to AC incumbent comparability, not a relaxed
  success definition. It retains the 10-degree far threshold, 5% objective
  improvement, 50 MW economic redispatch, 20 MVA flow-transfer threshold, and
  zero-worker-failure gate.
- The cycle-independent placement `(21,22)` is frozen from V1's second-ranked
  pair. The pressure path holds total load at scale `1.05` and moves load
  toward buses `(9,10,11,12,13)` at amplitudes `0.25,0.50,0.75,1.00`.
- Zero-tap AC solutions are solved by load continuation, candidate taps are
  warm-started from their matched zero profile, and the best apparent pair is
  cross-warm-started for 300 seconds in both directions before any GO decision.
  The economic gate uses positive generation increases at cheap buses 1/8 and
  displacement at expensive bus12; it no longer assumes both cheap generators
  must increase simultaneously.
- The frozen V2 registration is
  `experiments/case57_13tap_continuation_training_v2_preregistration.json`,
  SHA-256 `e6e66185...eca6e`. Three protocol tests pass. Only a complete V2 GO
  may open an independent three-scenario formal registration.

## 2026-07-23 Case57 Continuation Training V2 Result

- V2 completed in `3602.0516` seconds with zero worker failures and returned
  `NO_GO`. All four load-continuation profiles produced feasible zero and far
  incumbents, but every matched far candidate was more expensive than zero.
- The best row is profile `scale1.05/amp0.25`, branches `(21,22)`, tap
  `(-4,-1)`. Its confirmed objective is `40110.178908`, versus
  `40079.016078` at zero, a `-0.07775%` improvement. At stronger amplitudes the
  far disadvantage ranges from `0.135%` to `0.811%`.
- The far tap does create physical redistribution: bus8 generation rises
  `11.28 MW`, bus12 generation falls `8.39 MW`, and a top-loaded branch changes
  `71.29 MVA`. The economic displacement is simply too small and loss effects
  dominate. Thus the missing ingredient is not a stronger AC solve or a more
  permissive gate; this case57 pressure family lacks a genuine far-tap value
  mechanism.
- Per the preregistration, no case57 formal M, B1/B2, or finalizer is opened.
  The next highest-probability experiment is instead a deterministic strict-
  closure isolation of the already frozen case30 13-position physical family.
  Its `congestion_profile_a` selected-tap AC row already closes to `0.3938%`,
  while the four-scenario aggregate's strict failure is caused by only two
  reference/leaf time limits. This directly tests whether scenario breadth,
  rather than realistic tap range, caused the missing Kocuk--Luo certificate.

## 2026-07-22 Case30 Profile-A Deterministic Isolation Freeze

- The next run is a controlled certificate experiment, not another pressure
  search. It reuses the already frozen case30 network, cycle placement
  `(0,17)`, zero tap cost, `13 x 13` domain, and the existing
  `congestion_profile_a` factor row. No line, generator, cost, topology, load
  factor, PST location, or tap physics is changed.
- The experiment asks one narrow question left unanswered by the robust V4
  result: can the same pure Kocuk--Luo path close strict Luo, integrated
  Kocuk--Luo, final spatial branching, original AC, and factorized
  nonenumeration together once the four-scenario leaf-dual burden is removed?
  A pass diagnoses scenario breadth as the earlier missing-certificate source;
  a failure rejects realistic-range strict closure on this path.
- This row is deliberately not presented as held-out validation, four-PST
  scalability, or multi-scenario DRO evidence. Profile A was selected because
  its prior fixed-tap original-AC row reached a `0.393845%` gap while the other
  three rows remained above `45%`. The old selected tap, bounds, benefit
  artifact, and all discrete truth remain firewalled from the new M call.
- The preregistered gates are: M gap at most `0.5%`, a tap of at least `10
  degrees`, strict Luo PASS, integrated Kocuk--Luo PASS, final spatial PASS,
  selected-tap original AC at most `0.5%`, zero direct tap cost, no worker
  failure, and combined full-oracle/reference access at most `50%` without
  Cartesian materialization or exhaustive truth. Pareto count is diagnostic.
- The frozen protocol is
  `experiments/case30_13tap_profile_a_deterministic_preregistration.json`,
  SHA-256 `0df5dec9...adf2f`. M receives `7200 s` and four cores; its selected
  original-AC audit receives `1200 s`. If any M gate fails, the artifact is
  frozen as PARTIAL and no benefit/comparator stage runs. Only a complete M
  pass may open separately preregistered benefit and independent-comparator
  stages.
- The first invocation stopped before model construction or solver startup at
  resource-profile validation: the runner supplied `comparison_core_budget=4`
  together with redundant explicit Luo worker/backend/thread values, which the
  API forbids. No output artifact was created and no result was observed.
- Execution amendment V2, SHA-256 `2d985ae3...aac53`, removes only those three
  redundant call arguments. The existing resource manager derives the same
  registered effective profile from one active scenario and four cores:
  one sequential Luo worker, four AC threads, and four pOBBT workers. Every
  physical input, mathematical module, budget, firewall, and acceptance gate
  remains unchanged before the corrected run.

## 2026-07-22 Case30 Profile-A Deterministic Isolation Result

- The corrected frozen run completed M in `4899.3262 s` and the fresh selected-
  tap original-AC audit in `1200.6398 s`. The JSON/Markdown SHA-256 values are
  `5479e2b3...0364` and `f0355110...f631`.
- The selected tap is `(4,0)`, i.e. `(10 degrees,0 degrees)`. M certifies
  `[6726.843487,6727.221116]`, a `0.005613%` relative gap. The fresh original-
  AC audit certifies `[6720.007028,6727.221116]`, a `0.107237%` gap, with
  physical residuals passing.
- Strict Luo, integrated Kocuk--Luo, the final Kocuk spatial certificate, the
  far-tap gate, original AC, zero tap cost, zero worker failures, and
  factorized nonenumeration all pass. The method touches 39 of 169 combined
  full-oracle/reference tap vectors (`23.08%`), builds the persistent master
  once for 43 logical solves and 86 reoptimizations, and uses all four pOBBT
  workers.
- The preregistered overall status is nevertheless
  `PARTIAL_DETERMINISTIC_M_NO_GO`. Its only failed hard gate is
  `benchmark_method_status`: the row remains `PARTIAL` because two of six
  optional partition-reference constructions failed. Leaf-parametric time
  limits fall from two in the four-scenario run to zero, but the two reference
  failures persist.
- This isolates the previous deficit more sharply: scenario breadth caused
  the leaf-dual time-limit failures, while it did not cause the remaining
  reference-transfer failures. The experiment therefore supplies strong
  diagnostic evidence but not a clean realistic-range closure row. Per the
  frozen stopping rule, no benefit certificate, B1/B2 comparator, or finalizer
  is run and the result is not promoted into the manuscript's complete tier.

## 2026-07-23 Case30 Alternative-Placement Funnel Freeze

- The next case experiment targets the only failed gate in the deterministic
  13-position row rather than changing pressure magnitude or solver theory.
  Branch 0, the saturated cheap-bus1/expensive-bus2 corridor, remains fixed.
  Its partner is varied over seven placements selected deterministically from
  the pre-AC zero-tap loading rank after excluding cycle-rank-dependent pairs:
  `(0,17)`, `(0,26)`, `(0,4)`, `(0,6)`, `(0,5)`, `(0,2)`, and `(0,24)`.
- The physical question is whether the known far-tap profile-A mechanism can
  survive a better-conditioned second PST placement. The computational
  question is whether six full V4 reference rounds then complete with zero
  partition-reference failures and zero leaf-parametric time limits. Theory,
  solver ownership, the `13 x 13` factorized domain, 2.5-degree step, and zero
  tap cost are unchanged.
- TRAIN first evaluates only 16 preregistered axial/corner taps per placement,
  then cross-warm-start confirms the best three pairs. Its AC gate requires a
  tap of at least 10 degrees, at least 1% incumbent improvement, cheap bus1
  generation increase, expensive bus2 generation decrease, a 10-MVA flow
  transfer, physical feasibility, and zero worker failures. It is a funnel,
  not discrete truth.
- Only the first two AC-passing pairs receive a 1,800-second reference
  preflight. A clean preflight requires all six reference rounds, zero
  reference failures, positive fractional transfer rows, zero leaf timeouts,
  zero worker failures, and at most 50% combined tap access. Pareto count
  remains diagnostic.
- A formal TEST factor is already fixed independently of all training outputs:
  `0.95 * profile_A + 0.05 * nominal`, factor SHA-256
  `1ce62550...ae039`. If a placement passes, formal M may read only that pair
  and factor row; TRAIN taps, objectives, bounds, states, master points, and
  cuts remain forbidden. If no pair passes, formal M is not opened.
- The frozen registration is
  `experiments/case30_13tap_alternative_placement_funnel_preregistration.json`,
  SHA-256 `68be00ee...a68587`. Five protocol tests pass. No mathematical model
  document changes because this is a case/placement split under the already
  frozen model.

## 2026-07-23 Case30 Alternative-Placement Funnel V1 Result

- V1 completed in `3877.2616 s` with zero AC worker failures. Three placements
  pass every original-AC training gate: `(0,2)`, `(0,4)`, and `(0,5)`. Their
  matched best tap is `(4,0)` and the matched feasible objective falls from
  `8225.796719` at zero to `6727.221116`, an `18.2180%` incumbent
  improvement. Cheap bus1 generation increases `52.04 MW`, expensive bus2
  generation falls `47.09 MW`, and the largest top-corridor flow change is
  `60.20 MVA`.
- The two preregistered reference preflights expose complementary rather than
  identical failures. Placement `(0,2)` completes all six rounds with zero
  partition-reference failures, 27 fractional rows, and `52/169` combined
  touches, but one leaf-parametric time limit leaves strict and integrated
  status PARTIAL. Placement `(0,4)` has zero leaf-parametric time limits and
  strict/integrated PASS with `43/169` touches, but one partition-reference
  construction fails.
- Consequently V1 is frozen `NO_GO`; no formal holdout M is opened. JSON and
  Markdown SHA-256 values are `ad78a5c1...9b031` and
  `ed1dca69...8158b`. This is stronger than another undifferentiated failure:
  placement changes can independently remove either the reference defect or
  the leaf timeout, so neither is universal to the 13-position domain.
- The third AC-confirmed pair `(0,5)` was fixed in the original candidate list
  but excluded from V1 reference work solely by the preregistered top-two cap.
  A separate continuation may test exactly this one unused pair under the
  unchanged preflight settings. It may not relax a gate, reuse training cuts,
  or reopen `(0,2)`/`(0,4)` with more time.

## 2026-07-23 Case30 Alternative-Placement Funnel V2 Freeze

- V2 tests exactly one case-design question left by V1: whether the unused
  third AC-confirmed placement `(0,5)` combines `(0,2)`'s zero reference
  failures with `(0,4)`'s zero leaf timeouts. The pair was fixed in V1's
  original candidate list, ranks third among AC-confirmed rows, and has never
  received a reference preflight.
- Every V1 preflight control is byte-for-byte repeated: 1,800 seconds, 2% gap,
  seven spatial nodes, four cores, Gurobi reusable ordinary OBBT, six full V4
  reference rounds, order-one perspective/fractional rows, Clarabel
  Kocuk/leaf/CGLP, 30% leaf budget, and the 50% combined-access ceiling.
- No V1 tap, bound, master point, cut, or formal holdout truth enters V2. A
  pass still authorizes only a separate formal preregistration; a failure ends
  this placement campaign without more time or candidates.
- The V2 registration is
  `experiments/case30_13tap_alternative_placement_funnel_v2_preregistration.json`,
  SHA-256 `44eac69d...c5e4c`. Four protocol tests pass.
- The first V2 invocation stopped before registration loading, case access, or
  solver startup because direct script execution did not place the repository
  root on Python's module path. No output was created. Execution amendment
  SHA-256 `036cc5df...bdcb5` adds only that import path before loading the
  already frozen V1 helper; every scientific and resource control is unchanged.

## 2026-07-23 Case30 Alternative-Placement Funnel V2 Result

- V2 returns `GO_FORMAL_PREREGISTRATION` in `1660.5247 s`. Placement `(0,5)`
  completes all six full V4 reference rounds with zero partition-reference
  failures, zero selection failures, zero leaf-parametric time limits, 27
  fractional rows, and zero scenario-worker failures. Combined access is
  `47/169 = 27.81%`.
- The preflight row itself is clean: benchmark status PASS, strict Luo PASS,
  integrated Kocuk--Luo PASS, one persistent master build, four pOBBT workers,
  and a `1.968765%` interval. This is the first case-design row in the
  realistic 13-position program to combine clean reference transfer and leaf
  accounting without changing theory or solver ownership.
- JSON/Markdown SHA-256 values are `2c3061f1...7ca07` and
  `b1d9c460...d851b`. The selected holdout input remains placement `(0,5)` and
  factor `1ce62550...ae039`; no formal solve has been run.
- One important case issue remains before spending the 7,200-second formal
  budget: the TRAIN preflight incumbent is `(3,1)`, only `7.5 degrees` on the
  largest PST, despite the coarse original-AC screen's `(4,0)` far candidate.
  Thus placement conditioning is solved, but the frozen holdout is unlikely to
  satisfy the 10-degree paper gate. GO authorizes formal preregistration; it
  does not require a low-probability formal run.
- The next high-value case step is therefore pressure continuation on the
  clean `(0,5)` placement, using preregistered extrapolations of the same
  total-load profile to push the actual M-selected tap beyond 10 degrees while
  retaining zero-tap feasibility and clean reference/leaf certificates. No
  solver or model change is justified by V2.

## 2026-07-23 Case30 Pressure-Continuation AC Preregistration

- The remaining case bottleneck is now isolated: placement `(0,5)` gives a
  clean unchanged-V4 reference/leaf path, but its TRAIN M tap `(3,1)` reaches
  only `7.5 degrees`. Running the already frozen weaker holdout would therefore
  spend 7,200 seconds on a low-probability far-tap claim.
- The pressure continuation changes only the permitted load distribution. For
  frozen profile-A factors `f_i^A`, candidate rows obey
  `f_i(alpha) = 1 + alpha (f_i^A - 1)` for
  `alpha in {1.2, 1.4, 1.6, 1.8}`. Because profile A redistributes but does not
  change total load, every continuation row retains `283.4 MW`; topology,
  line data, generators, costs, `(0,5)` placement, 13 positions, and zero PST
  cost remain unchanged.
- Original AC first checks zero feasibility, then evaluates 45 frozen axial
  and directional-ray taps rather than 169 Cartesian vectors. A candidate
  must have a physical tap of at least four indices, at least `5%` improvement
  over zero, at least `0.5%` improvement over the best sampled inner tap, and
  the preregistered congestion-transfer diagnostics. Only the top two pressure
  rows receive cross-warm 300-second confirmation.
- A GO authorizes exactly one separately preregistered unchanged-V4 TRAIN M
  preflight. It is not M closure. The future formal TEST factor is already
  determined by `alpha_TEST = 1 + 0.98(alpha_TRAIN - 1)`; all four possible
  hashes are frozen. No AC-screen or TRAIN-M tap, objective, bound, state,
  master point, or cut may enter the formal master.
- Preregistration SHA-256 is `09934f4a...d32e3`; runner SHA-256 is
  `e75b7ed0...e4d89`. Four protocol tests pass before execution.

## 2026-07-23 Case30 Pressure-Continuation AC Result

- The preregistered funnel completed in `716.67 s` with zero worker failures
  and returned `NO_GO`. All four zero taps are original-AC physical. No M
  preflight or formal holdout was opened.
- Every pressure retains a strong physical PST mechanism: the sampled far tap
  `(4,-1)` improves over zero by `18.17--18.23%`, increases cheap bus-1
  generation by about `52 MW`, decreases expensive bus-2 generation by about
  `47.1 MW`, and moves up to `55.6 MVA` on the highly loaded branches.
- The decisive failure is not benefit or feasibility. The sampled inner tap
  `(3,1)` remains cheaper than `(4,-1)` by `0.513--0.518%`. Increasing alpha
  from `1.2` to `1.8` makes that margin slightly worse. Hence the profile-A ray
  is locally aligned with the inner/far boundary and more scalar pressure on
  this ray is not a rational use of M compute.
- JSON/Markdown SHA-256 values are `11f7234a...f6e3` and
  `b156d66c...709e`. The next case-design step must change the spatial pressure
  direction, not its scalar magnitude. A preregistered fixed-tap AC
  sensitivity stage can estimate the gradient of
  `C_AC(4,-1) - C_AC(3,1)` under total-load-preserving bus transfers; only a
  direction that reverses this margin should receive an unchanged-V4 M
  preflight.

## 2026-07-23 Case30 Spatial-Sensitivity AC Preregistration

- Define the TRAIN contrast
  `g(f) = C_AC(f,(4,-1)) - C_AC(f,(3,1))`. At each of the 21 positive-load
  buses, move a fixed `2.834 MW` (one percent of total load) to that bus while
  removing the same amount pro rata from every other loaded bus. The frozen
  one-sided score is `[g(f + delta d_i) - g(f)] / delta`; the minimum-score bus
  is selected without manual intervention.
- At the selected recipient, transfer exactly `5, 10, 15, 20%` of total load
  from all other loaded buses pro rata. Every row retains `283.4 MW`, applies
  the same local multiplier to Pd and Qd, and leaves topology, branches,
  generators, costs, PST placement `(0,5)`, 13-position physics, and zero PST
  cost unchanged.
- A transfer must first make fixed far `(4,-1)` beat fixed inner `(3,1)` by
  `1%` while preserving at least `5%` benefit over zero. Only then is the same
  frozen 45-vector non-Cartesian probe opened. GO additionally requires the
  best sampled far tap to beat the best sampled inner tap by `0.5%`, the
  congestion-transfer mechanism, physical AC rows, and zero worker failures.
- GO authorizes one separate unchanged-V4 TRAIN M preflight, not closure. The
  TEST rule is frozen as
  `f_TEST = f_A + 0.98(f_TRAIN - f_A)`; its exact hash must be committed in a
  new formal preregistration before use. Sensitivity and TRAIN outcomes are
  forbidden formal-master inputs.
- Preregistration SHA-256 is `407c3ec5...f4c1b`; runner SHA-256 is
  `b3fc9a3b...eb65c`.

## 2026-07-23 Case30 Spatial-Sensitivity AC Result

- The frozen funnel completed in `517.43 s`, with zero worker failures, and
  returns `GO_M_PREFLIGHT_PREREGISTRATION`. The deterministic sensitivity rule
  selects bus 2: its far-minus-inner slope is `-4.4691` objective units/MW,
  materially below second-ranked bus 5 at `-1.2089`.
- Pro-rata transfers of `10, 15, 20%` of total load to bus 2 all pass the fixed
  contrast gate. The frozen ranking selects `20% = 56.68 MW`; its factor hash
  is `0b129086...7385e`. Zero remains original-AC physical.
- In the 45-vector non-Cartesian probe, best far `(4,0)` has objective
  `6533.6604`, while best sampled inner `(3,1)` has `6809.2070`: a `4.0467%`
  far-over-inner margin. The far tap improves over zero by `21.8803%`, moves
  cheap/expensive generation by `+63.03/-57.32 MW`, and changes a top loaded
  branch by `62.96 MVA`.
- This margin is large enough to justify one unchanged-V4 TRAIN M preflight;
  it is still AC TRAIN evidence, not a discrete optimum or formal closure.
  JSON/Markdown SHA-256 values are `37680645...53efc` and
  `16c93f3e...d4fa2`.

## 2026-07-23 Case30 Spatial-Sensitivity M Preregistration

- Exactly one TRAIN M preflight is authorized on placement `(0,5)` and factor
  `0b129086...7385e`. The scenario-set fingerprint is
  `0253fcfa...1d124`. The master receives neither AC-screen tap rankings nor
  states; it sees only the frozen factor row and public network.
- Solver ownership and V4 settings are unchanged from the clean V2 row:
  1,800 seconds, `2%` gap, seven spatial nodes, four cores, Gurobi-native
  ordinary OBBT, Clarabel Kocuk/leaf/CGLP, six full reference rounds,
  fractional reanchoring, leaf parametric cuts, and one persistent master.
- GO requires the benchmark row, strict Luo, and integrated Kocuk--Luo all to
  PASS; an M-selected tap of at least four indices; six clean reference rounds;
  no leaf time limit or worker failure; positive fractional rows; at most 50%
  combined access; four effective pOBBT workers; and independent zero/selected
  original-AC rows within `2%`. AC benefit must exceed both `5%` and the M
  certification gap.
- The exact future TEST factor is already frozen before TRAIN M by
  `f_TEST = f_A + 0.98(f_TRAIN-f_A)`: factor SHA-256
  `dccdd345...fc320`, scenario-set fingerprint `2a0ff99b...1d2be`.
  It is forbidden to execute in this stage and cannot receive TRAIN M outputs.
- Preregistration SHA-256 is `1982298b...acad6`; runner SHA-256 is
  `52cf1ebc...839db`.

## 2026-07-23 Case30 Spatial-Sensitivity M Preflight Result

- The 20% transfer M preflight terminates on the frozen gap rule in
  `1545.23 s` and selects far tap `(4,0)`. Its interval is
  `[6404.0866, 6533.6604]`, gap `1.98317%`, and combined access
  `42/169 = 24.85%`. One persistent master build, 44 logical solves, 88
  reoptimizations, four effective pOBBT workers, and zero scenario-worker
  failures confirm the frozen performance architecture.
- Independent original AC passes at zero and `(4,0)`, with residuals below
  `8e-13`, audit gaps below `2%`, and a `21.8803%` benefit. The benefit is
  materially larger than the M certification gap. Thus the far-tap physical
  case-design bottleneck is solved at this TRAIN factor.
- The row is nevertheless `NO_GO`: one partition-reference construction and
  two reference selections fail; one leaf-parametric solve and one required
  leaf-feasibility solve report solver failure. Strict Luo, integrated
  Kocuk--Luo, and benchmark status are therefore PARTIAL. No formal input is
  released by the runner.
- JSON/Markdown SHA-256 values are `9b5d2f21...c5e30e` and
  `449daaf8...2e8a7`. The next case step should not change solver settings or
  add time. The already frozen 10% and 15% bus-2 transfers both passed the
  fixed far-over-inner AC gate and are closer to the numerically clean
  profile-A row. A continuation should first apply the same 45-tap AC probe,
  then grant only the lowest transfer with a material sampled far margin one
  unchanged-V4 M preflight.

## 2026-07-23 Case30 Lower-Transfer AC Continuation Preregistration

- Eligibility is limited to the previously frozen and fixed-contrast-passing
  bus-2 transfers `10%` and `15%`; the failed 20% M row cannot introduce a new
  factor. Both receive the same 45-vector non-Cartesian AC probe and cross-warm
  zero/far/inner confirmation.
- A row needs at least `5%` zero-to-far benefit, `2%` sampled far-over-inner
  margin, the same congestion-transfer diagnostics, physical AC, and zero
  worker failures. Selection deliberately prioritizes the lowest passing
  transfer, not the largest margin, to move toward the already clean profile-A
  reference/leaf path.
- Both possible future TRAIN scenario fingerprints and 0.98-shrunk TEST factor
  hashes are frozen before execution. GO authorizes one unchanged-V4 M
  continuation only; this stage cannot run M or formal TEST.
- Preregistration SHA-256 is `a5a4554f...8f207`; runner SHA-256 is
  `512b9136...a716f`.

## 2026-07-23 Case30 Lower-Transfer AC Continuation Result

- The continuation completes in `645.07 s` with zero worker failures and
  returns `GO_M_CONTINUATION_PREREGISTRATION`. The 10% transfer is rejected by
  the frozen materiality gate: its sampled far-over-inner margin is `1.8770%`,
  just below the required `2%`.
- The selected 15% transfer has zero objective `8322.6387`, best far `(4,0)`
  objective `6561.2743`, and best inner `(3,1)` objective `6770.8578`. Its
  far-over-inner margin is `3.0954%`, zero-to-far benefit `21.1635%`, and top
  branch-flow change `62.19 MVA`.
- TRAIN factor SHA-256 is `2d66e6e2...3ebee6`; its future unchanged-V4
  scenario-set fingerprint is `85de6dfe...0b37c`. The already frozen TEST row
  is share `14.7%`, factor `e5ec3634...3c95e`, fingerprint
  `be1ee9b4...67c4`. It remains unexecuted.
- JSON/Markdown SHA-256 values are `ab912617...8da89` and
  `1e66c849...1b8ed`. Exactly one unchanged-V4 M continuation is now
  justified; no additional pressure or solver tuning is authorized.

## 2026-07-23 Case30 15% Transfer M Continuation Preregistration

- Exactly one M continuation is frozen at TRAIN share `15%`, factor
  `2d66e6e2...3ebee6`, scenario-set fingerprint `85de6dfe...0b37c`.
  Solver ownership and every V4 setting remain identical to the 20% run:
  1,800 seconds, 2% gap, seven nodes, four cores, Gurobi ordinary OBBT,
  Clarabel Kocuk/leaf/CGLP, six full reference rounds, leaf cuts, and persistent
  master.
- All prior hard gates remain: far tap, benchmark/strict/integrated PASS,
  clean references and leaf timing, AC, benefit above certified gap, and at
  most 50% combined access. No extra time, solver change, or third transfer is
  allowed after this row.
- Formal share `14.7%` remains frozen and unexecuted. Preregistration SHA-256
  is `d42af2b9...d181c`; runner SHA-256 is `d511a275...424bf`.
- The first invocation stopped before benchmark registration because the
  TRAIN scenario-set fingerprint retained the earlier AC artifact hash in its
  provenance. No solver started and no output was created. A frozen execution
  amendment changes only that provenance fingerprint to `39f886bc...1fca5`
  and the validating runner hash to `5c921663...0e5b5`; factor, physics,
  configuration, budgets, gates, and formal input are unchanged.

## 2026-07-23 Case30 15% Transfer M Continuation Result

- The corrected run completes in `1886.08 s` and selects far tap `(4,0)` with
  interval `[6510.4804, 6561.2743]`, gap `0.77415%`, and combined access
  `44/169 = 26.04%`. Strict Luo and integrated Kocuk--Luo both PASS. The run
  uses one persistent master, four effective pOBBT workers, and has zero
  scenario-worker failures.
- Original AC is physical at zero and `(4,0)`; the selected tap improves the
  objective by `21.1635%`, far above the certified M gap. Thus the case now
  simultaneously demonstrates a far PST decision, sub-1% M interval, core
  strict/integrated theory, AC consistency, and nonenumeration.
- The preregistered aggregate gate remains `NO_GO`. One partition-reference
  construction and two reference selections fail, leaving benchmark status
  PARTIAL despite strict/integrated PASS. In addition, the independent
  selected-tap AC audit is physical but reaches only `8.65%` gap at its frozen
  300-second limit, above the required `2%`.
- JSON/Markdown SHA-256 values are `de1ba2f2...ceb400` and
  `cef9cb7b...84fbe`. The formal 14.7% TEST factor remains unopened. Per the
  frozen stopping rule, no more transfer selection, time expansion, or solver
  change is made in this campaign.

## 2026-07-23 Case30 Dual-Recipient AC Funnel Preregistration

- A new case-direction campaign targets concentration rather than scalar
  transfer size. Frozen sensitivity ranks bus 2 first and bus 5 second. Each
  candidate sends 75% of transferred MW to bus 2 and 25% to bus 5, removing
  the same total pro rata from all other loaded buses. Total load remains
  `283.4 MW`; network, generation, costs, PST placement, taps, and zero cost
  are unchanged.
- Candidate shares are `12.5%` and `15%`. Their maximum multipliers are
  `2.0914` and `2.3363`, versus about `2.83` for the single-recipient 15% row.
  Both receive the same 45-vector AC probe and confirmation. GO requires a
  `2.5%` sampled far-over-inner margin, at least 5% benefit, physical mechanism,
  and zero worker failures; the lowest passing share wins.
- Formal 0.98-shrunk hashes for both candidates are frozen and unexecuted. GO
  can authorize one unchanged-V4 M only. Preregistration SHA-256 is
  `d9be34b6...57730`; runner SHA-256 is `13632801...efbf5`.
- The AC solves completed, but result serialization stopped while validating a
  formal-holdout scenario-set provenance fingerprint. No result artifact was
  created and no M was opened. This case30 direction is paused rather than
  amended because the research focus has moved to the newly broadened case14
  design in which zero-tap feasibility is no longer required.

## 2026-07-23 Case14 Q/V-Directed AC Funnel Result

- The preregistered 27-profile funnel completes all `54` zero/far AC calls in
  `36.42 s` with zero worker failures. It returns `NO_GO`, so no early-master,
  root-floor, M, B2, or finalizer work is opened.
- Six profiles are physical at both taps. The best far-over-zero improvement is
  `3.2501%` at multiplier ratio `10.14`; the lowest-ratio physical endpoint is
  ratio `6.49` with `1.7609%` improvement. The other 21 profiles are infeasible
  at both zero and the registered far tap, and therefore provide no
  zero-infeasible restoration candidate.
- Artifact SHA-256 is `38a9942e...342a5`. The result is
  `PARTIAL / NOT COMPLETE`. The next diagnostic will preregister exactly two
  unchanged order-two Clarabel root-floor solves, at the maximum-benefit and
  minimum-ratio endpoints, to test numerical compatibility before spending on
  another physical family.

## 2026-07-23 Case14 Q/V Endpoint Order-2 Preregistration

- Exactly two physical training endpoints are frozen: maximum AC benefit
  (`3.2501%`, ratio `10.14`) and minimum positive-load multiplier ratio
  (`1.7609%`, ratio `6.49`). No other AC row may enter this screen.
- Both use the unchanged V4 order-two perspective root floor, default
  Clarabel, core weight `0.35`, and strict maximum dual-gap threshold `1e-4`.
  There is no fallback, selector change, new cut family, or formal scenario.
- A positive endpoint may guide one new physical-family preregistration only;
  `NO_GO` freezes this Q/V family and forbids M/B2/finalizer runs.
  Preregistration SHA-256 is `00f4da75...d5da7`; runner SHA-256 is
  `8b5125aa...a727d`.

## 2026-07-23 Case14 Q/V Endpoint Order-2 Result

- Both preregistered endpoints return `SOLVER_FAILURE` under the unchanged
  Clarabel order-two root path. The maximum-benefit endpoint runs `275.84 s`;
  the minimum-ratio endpoint runs `215.26 s`. Each raises
  `PerspectiveSolverFailure` from a Clarabel `SolverError`, before a finite
  floor or dual-gap certificate is available.
- The aggregate result is `NO_GO` after `491.12 s`. Lowering the
  positive-load multiplier ratio from `10.14` to `6.49` does not improve
  strict numerical compatibility, so multiplier ratio alone is not the
  governing condition.
- Artifact SHA-256 is `7cfe4d16...c3ee4`. The Q/V-directed family is frozen
  `PARTIAL / NOT COMPLETE`; M, B2, formal scenarios, and finalization remain
  unauthorized. Another random or interpolation screen is not justified under
  the frozen solver architecture.

## 2026-07-23 Case14 Active-Congestion Design Audit

- Added a training-only DC OPF support model with original case14 generator
  costs/bounds, branch ratings and transformer ratios. PST phase variables are
  allowed only on declared branches within `+/-15 deg`; the support also rounds
  candidate shifts to the physical `2.5 deg` grid.
- The audit exposes the physical bottleneck. At the original `259 MW` total
  load, cheap bus 1 supplies the entire DC demand, so spatial redistribution
  cannot create a material cost benefit until a thermal limit binds. The
  zero-feasible interval contains at most about `0.4 MW` of expensive bus-2
  dispatch in the diagnostic grid, yielding only `0.265%` benefit.
- The useful mechanism is instead zero-infeasible thermal restoration. A
  focused diagnostic finds rounded four-PST vectors that restore DC feasibility
  at positive-load multiplier ratios down to about `7.17`; this is materially
  milder than the retired Q/V anchor. These are design diagnostics, not formal
  evidence.
- The next preregistered funnel will use the already order-two-executed
  all-cycle placement `(0,1,2,7)` and the physically direct comparator
  `(0,1,4,8)`. It will require original-AC restoration and inward-tap width
  before spending one strict order-two root solve.

## 2026-07-23 Case14 Active-Congestion Funnel Preregistration

- The frozen DC grid contains `630` total-preserving profiles: six recipient
  sets, 21 transfer shares from `0.2` to `0.7`, and five total-load scales from
  `1.1` to `1.3`. Exactly two predeclared all-cycle placements are evaluated,
  for `1260` continuous four-PST LPs; the `13^4` tap product is never expanded.
- For each scale and placement, only the lowest-ratio rounded fixed-tap DC
  restoration candidate is retained. At most ten candidates receive four AC
  calls each: zero, 50% inward, 75% inward, and far.
- AC passage requires certified zero infeasibility, a physical far tap of at
  least 10 degrees, at least one physical inward tap, at least 90% far branch
  loading, and zero worker error. Only a passing candidate authorizes one
  unchanged strict order-two root.
- Preregistration SHA-256 is `68bd808b...ad0e2`; runner SHA-256 is
  `0030da14...87485`. This remains training-only and `PARTIAL / NOT COMPLETE`.

## 2026-07-23 Case14 Active-Congestion Funnel Result

- The DC stage evaluates all `630` profiles and `1260` placement LPs, finding
  `65` rounded fixed-tap restoration points and retaining nine representatives.
  The AC stage completes `36` calls in `18.11 s` with zero worker failures.
- Every retained profile has the same decisive outcome: zero, both inward
  points, and the far tap are all exactly `INFEASIBLE` in original AC. Thus the
  DC thermal-restoration boundary sits outside the AC Q/V-feasible region; no
  PST vector in this registered set restores the full physics.
- The result is `NO_GO`; artifact SHA-256 is `13e85108...2e9f5`. No root floor,
  M, B2, formal scenario, or finalizer is authorized.
- The next active-congestion screen must approach the same thermal boundary
  from its DC-feasible interior, retain only profiles with high zero loading
  and material rounded-tap flow relief, and then ask whether original AC
  economics survives. Continuing farther along the zero-infeasible ray is
  ruled out.

## 2026-07-23 Case14 Interior Thermal-Boundary Preregistration

- The new grid approaches the rejected thermal ray from its DC-feasible side:
  four recipient sets, nine transfer shares, five load scales, and four frozen
  placement/tap vectors. It contains `180` profiles and at most `720` fixed-tap
  LPs, never the `13^4` tap product.
- Retention requires zero DC loading at least `90%` and a far-tap reduction of
  at least three percentage points. At most ten scale-placement rows receive
  zero, 50%-inward, 75%-inward, and far original-AC solves.
- Economic passage requires at least `5%` objective improvement, `85%` zero AC
  loading, two percentage points of AC peak-branch relief, and inward width.
  Restoration passage remains allowed only with certified zero infeasibility,
  physical far/inward taps, and at least `85%` far loading.
- Preregistration SHA-256 is `4a1b2ca6...feec6`; runner SHA-256 is
  `07fd3627...28f11`. A positive row authorizes one strict order-two root only.

## 2026-07-23 Case14 Interior Thermal-Boundary Result

- The DC stage evaluates `180` profiles, executes `288` eligible fixed-tap LPs,
  identifies `90` boundary candidates, and retains nine representatives. The
  AC stage completes `36` calls in `18.73 s` with zero worker failures.
- Despite zero DC loading between `90.1%` and `99.5%` and registered far-tap
  DC relief between `3.2` and `6.5` percentage points, every zero, inward, and
  far original-AC solve is exactly infeasible. The remote recipient sets cross
  the Q/V boundary before the thermal mechanism becomes AC usable.
- The result is `NO_GO`; artifact SHA-256 is `0550061e...eea72`. No order-two
  or master work is authorized.
- A final physically distinct same-factor P/Q direction is justified by load
  composition: recipients `(3,5)` have low reactive-to-active demand and lie
  on the 1-2-5 loop. A design diagnostic finds signed tap
  `(-4,-6,-6,-1)` on `(0,1,4,8)` with multiplier ratios `2.37-6.94`,
  zero DC loading `80.8%-99.8%`, and relief up to `16.3` points. This local
  low-Q corridor, not another remote-load interpolation, is the next screen.

## 2026-07-23 Case14 Low-Q Local-Corridor Preregistration

- Twelve exact profiles are frozen before AC: one low-ratio interior point and
  one approximately 85%-95%-loaded boundary point at each total-load scale
  `1.05-1.30`. Every profile transfers load only toward buses `(3,5)`.
- Placement `(0,1,4,8)` and far tap `(-4,-6,-6,-1)` are fixed from the signed
  DC relief diagnostic. Each profile already has at least `80%` zero DC loading
  and five percentage points of fixed-tap relief.
- The 48-call AC gate keeps the five-percent economic requirement and adds
  80% zero loading plus five points of same-branch relief; the allowed
  zero-infeasible route still requires far/inward feasibility and 75% far
  loading. A positive row authorizes one strict order-two root only.
- Preregistration SHA-256 is `43535813...0b1af`; runner SHA-256 is
  `2d37b8c1...b4659`. `NO_GO` freezes further same-factor P/Q case14 load
  reconstruction.

## 2026-07-23 Case14 Low-Q Local-Corridor Result And Freeze

- All 12 frozen profiles and all `48` zero/inward/far original-AC calls finish
  in `4.30 s` with zero worker failures, but every call is exactly
  `INFEASIBLE`. No economic or restoration row exists.
- This includes mild interior points: the lowest-ratio retained row is `2.70`
  with `83.5%` zero DC loading and `77.5%` far loading. Thus the previous
  failure is not explained solely by extreme ratios, remote recipients, or
  high recipient Q/P.
- Artifact SHA-256 is `57ec053c...a5fe1`; result is
  `PARTIAL / NOT COMPLETE`. No order-two root, M, B2, formal scenario, or
  finalizer is authorized.
- The common-P/Q, unchanged-network case14 reconstruction campaign is now
  frozen. Three distinct mechanisms have been tested: Q/V economics fails
  strict order two; remote thermal pressure loses AC feasibility; local low-Q
  thermal pressure also loses AC feasibility. Further case14 sampling would
  repeat a closed contradiction rather than strengthen the paper.

## 2026-07-23 Publication Evidence Reallocation

- The negative case14 13-position campaign does not weaken the already complete
  three-position case14 theory rows. Those remain the deterministic and robust
  exactness evidence for strict Luo, integrated Kocuk--Luo, spatial coverage,
  B1 agreement, and nonenumeration.
- The realistic-range claim is reassigned to the strongest current case30
  artifact, `case30_13tap_transfer_reliability_m_continuation_v1.json`: tap
  `(4,0)`, `0.774%` M interval, strict/integrated PASS, physical original AC,
  `21.16%` zero-to-selected improvement, and `44/169 = 26.04%` combined access.
- This is still not called complete realistic-range closure. Benchmark method
  status is PARTIAL because one partition-reference construction and two
  reference selections fail; there is no B1/B2 or formal holdout closure.
  The external-review packet now states this stronger but still bounded claim
  instead of the stale statement that strict/integrated evidence is absent.
- No new heavy solve is authorized by this bookkeeping step. The next
  experiment, if pursued, must target the single remaining realistic-range
  aggregate-status deficit rather than reopen case14 or repeat physical
  screening.

## 2026-07-23 Case30 Dual-Recipient Campaign Audit And Execution Amendment

- Repository and evidence review confirms that the case14 four-PST,
  13-position same-P/Q reconstruction direction is closed as a negative
  case-design result. Reopening its Q/V, remote-thermal, or low-Q corridor
  screens would repeat already frozen work.
- The unique highest-value experiment is case30 `(0,5)`, two PSTs and 13
  positions, using the preregistered 75/25 bus-2/bus-5 transfer. It directly
  targets the one reference-construction and two reference-selection failures
  in the strongest realistic-range row while preserving total load, power
  factors, network data, zero PST cost, Luo--Mehrotra, Kocuk, pOBBT, dual-cut
  rules, and solver ownership.
- The previous dual-recipient attempt completed its AC work but stopped before
  serialization. Reproduction without AC shows that only the 12.5% FORMAL
  scenario-set provenance fingerprint is wrong: its factor SHA-256 remains
  `5e0801b1...04b25`, while the correct fingerprint is
  `2823c212...df7985`. The 15% fingerprint is already correct.
- Added a frozen execution amendment and a 12-hour decision-gated campaign
  specification. The correction changes no factor, candidate, tap, budget,
  gate, firewall, or physics. The next action is the corrected frozen AC
  funnel; only a complete GO may authorize one separately frozen unchanged-V4
  TRAIN M row.
- The publication case gate is additionally fixed before corrected execution:
  the physical domain is 13 positions at `2.5` degrees per step, at least one
  selected PST must reach index four (`10` degrees), original-AC improvement
  must be at least `5%`, final gap at most `1%`, and benefit at least five
  times the certified gap. The clean `(3,1)` profile-A row is therefore
  diagnostic only and is removed from the campaign backup queue.

## 2026-07-23 Case30 Dual-Recipient AC Result And M Freeze

- The corrected frozen AC funnel finishes in `517.6513 s` with zero worker
  failures and returns `GO_M_PREREGISTRATION`. Both registered shares pass;
  the lowest-share rule selects `12.5%`.
- Its confirmed far tap is `(4,0)`, exactly `10` degrees. It improves zero tap
  from `8378.3579` to `6643.5078`, or `20.7063%`, and beats sampled inner
  `(3,1)` by `2.6535%`. Cheap bus-1 generation rises `59.857 MW`, expensive
  bus-2 generation falls `54.377 MW`, and the largest top-loaded-branch change
  is `62.109 MVA`. All fixed-tap states are original-AC physical.
- JSON/Markdown SHA-256 values are `a3de76e6...665f51` and
  `2b060b9f...bdd5d`. The result is `TRAINING_AC_ONLY_NOT_M_CLOSURE`; it is
  neither a discrete optimum nor a Luo/Kocuk certificate.
- Exactly one unchanged-V4 TRAIN M preflight is frozen: 1,800 seconds, 2% gap,
  seven spatial nodes, four cores, six partition-reference rounds, Gurobi
  ordinary OBBT, Clarabel Kocuk/leaf/CGLP, persistent master, and no Cartesian
  tap materialization. A 1,200-second fresh selected-tap AC audit follows.
  GO additionally requires zero reference/selection failure, zero missing
  dual leaves, zero leaf time limits, far tap, at least 5% benefit, benefit at
  least five times the M gap, and at most 50% combined access.
- M preregistration SHA-256 is `880d83db...fa5b371`. FORMAL share `12.25%`,
  factor `5e0801b1...04b25`, and fingerprint `2823c212...df7985` remain
  unopened and firewalled from every TRAIN result.

## 2026-07-23 Case30 Dual-Recipient M Result And Formal Checkpoint Support

- The frozen M preflight returns `NO_GO` after `1680.07 s`. It selects far tap
  `(4,0)` and terminates on the 2% TRAIN gap rule with interval
  `[6516.644389,6643.507828]`, gap `1.909585%`.
- Strict Luo and integrated Kocuk--Luo pass; missing dual leaves and
  leaf-parametric time limits are zero. Fresh zero/selected original-AC rows
  pass within 2%, retain `20.7063%` benefit, and give benefit/gap ratio
  `10.843`. Combined access is `45/169 = 26.63%`.
- Benchmark method status remains PARTIAL because two partition-reference
  constructions and two reference selections fail, with one fallback. This
  is the exact repeated blocker; none of the strong physical or interval
  diagnostics overrides it. FORMAL dual-recipient input remains unopened.
- JSON/Markdown SHA-256 values are `05aaa6dd...a09577` and
  `4ef4ef82...4f03a`. The next preregistered queue item is the independent
  single-recipient 14.7% FORMAL backup, not another TRAIN pressure search.
- A proposed core progress callback was rejected before commit because it
  changed frozen solver-module hashes and invalidated prior protocol locks.
  The core files were restored byte-for-byte. The 4-hour formal runner will
  instead use an external read-only monitor thread to atomically snapshot
  already completed Luo iterations/oracles without changing the master, cuts,
  solver, branch decisions, stopping rules, or any frozen module hash.

## 2026-07-23 Case30 14.7% FORMAL Backup Preregistration

- This is the single highest-value registered task after the dual-recipient M
  `NO_GO`. It tests whether the separately frozen `14.7%` FORMAL factor can
  preserve the existing far-tap/material-benefit signal while removing the
  aggregate reference defect. It does not reopen case design or tune pressure.
- The compute is justified by the independent TRAIN predecessor only at the
  campaign-selection level: it selected `(4,0)`, improved original AC by
  `21.16%`, and reached a `0.774%` strict/integrated interval. None of that
  TRAIN tap, objective, bound, cut, oracle, checkpoint, or state is an input to
  the FORMAL runner. The formal factor was frozen before the TRAIN outcome.
- The FORMAL factor SHA-256 is `e5ec3634...3c95e` and its independently
  reconstructed scenario fingerprint is `2f451772...f69e`. The physical
  domain is exactly 13 positions, `2.5` degrees per position, on placement
  `(0,5)`, with zero direct tap cost and unchanged network data.
- Registered budget: one `14,400 s`, four-core M call at `1%` gap, 31 spatial
  nodes, six full-transfer reference rounds, and a 20% final-certificate
  reserve, followed by independent `1,200 s` zero/selected original-AC audits.
  The read-only atomic checkpoint records the latest completed iteration,
  LB/UB/gap/tap, AC status, touch/oracle/spatial counts, missing dual leaves,
  reference defects, elapsed wall, and certificate state.
- Success requires method/strict/integrated/final-certificate PASS, ordered
  sub-1% LB/UB, zero reference/selection/fallback/missing-dual/leaf-time-limit
  defects, physical sub-1% original AC, at least a 10-degree selected shift,
  at least 5% AC improvement, benefit/gap at least five, no Cartesian truth,
  and combined access at most 50%. Any failed gate is
  `PARTIAL_FORMAL_M_NO_GO`; no gate relaxation or continuation is allowed.
- Preregistration SHA-256 is
  `46bde564e1143d111f18df0242551247a9a0078533be9d4330095016fc720315`;
  runner SHA-256 is
  `fa84884860d8552021627b2eb61549e819dfe6b947a8f95ce733e842de5a3267`.
  No FORMAL result existed when these hashes were frozen.

## 2026-07-23 Case30 FORMAL Optimizer-Role Execution Amendment

- The first FORMAL launch failed in publication-scenario validation before any
  master, oracle, OBBT, spatial, or AC solve. No M result exists and no
  computation-derived information can have entered a retry. The failure
  checkpoint SHA-256 is `b0dadc64...cef65`.
- Cause: repository optimization inputs accept scenario roles `TRAIN` and
  `INTEGRATION`; role `TEST` is reserved for out-of-sample evaluation. Existing
  independent publication optimization uses `INTEGRATION`.
- A frozen amendment changes only the optimizer-interface role encoding from
  `TEST` to `INTEGRATION`. The scientific role remains FORMAL. Factor
  `e5ec3634...3c95e`, every bus multiplier, network/PST physics, budget,
  solver, reference/dual/certificate rule, AC gate, and TRAIN firewall are
  unchanged. The corrected optimizer-manifest fingerprint is
  `106e85e3...6d98ce`.
- Amendment SHA-256 is `ef5a3fa4...fbd975`; corrected runner SHA-256 is
  `8b13e7fd...488dc4`. This is an input-interface correction, not a rerun after
  observing any optimization outcome.

## 2026-07-23 Case30 14.7% FORMAL Backup Result

- The corrected firewalled FORMAL run completes two Luo iterations. The latest
  frozen progress snapshot at `240.30 s` has incumbent `(5,-6)`, interval
  `[5985.384228,7377.643990]`, gap `18.8713%`, two evaluated taps, four
  combined taps, two oracles, two spatial nodes, and zero missing dual leaves.
- It already has one partition-reference construction failure and two
  selection failures. These counters are cumulative and the frozen hard gate
  requires both to stay zero. FORMAL PASS is therefore mathematically
  unattainable regardless of later tap or gap; the snapshot was persisted and
  the process stopped at `308.55 s` instead of spending the remaining four-hour
  budget.
- Status is `PARTIAL_FORMAL_M_NO_GO_EARLY_STOP`. Strict/integrated final
  status, the final spatial certificate, sub-1% closure, and zero/selected
  original-AC audits were not established. The far `(5,-6)` incumbent is
  diagnostic only and is not described as proof of PST value.
- This reproduces the same blocker family as the dual-recipient TRAIN row,
  which had two construction failures, two selection failures, and one
  fallback. The failure is therefore cross-profile, not a one-off AC-screen or
  short smoke artifact. It satisfies the registered under-12-hour campaign
  exception for a reproduced blocker, but it does not complete the case or
  project.
- Raw snapshot SHA-256 is `c67a845f...06655a`; terminal checkpoint SHA-256 is
  `5e2acdd9...3b47df`. No formal output from the runner existed, so the
  adjudication JSON/Markdown explicitly records every unrun gate as `NOT_RUN`
  or `NOT_ESTABLISHED`.
- Campaign manifest SHA-256 is `fd5075b8...4f07f1b`. It freezes the AC funnel,
  dual-recipient M, single-recipient FORMAL attempt, protocol/factor
  fingerprints, raw progress artifacts, unrun certificate/AC/comparator rows,
  early-stop basis, and Git commit chain. Campaign status is
  `CAMPAIGN_STOPPED_ON_REPRODUCED_REFERENCE_BLOCKER`, not complete.

## 2026-07-23 Same-Factor Reference-Blocker A/B Freeze

- Git topology corrects the preliminary rollback hypothesis: V5 and the
  final/public path diverge from common commit `483fba0`. The theory-preserving
  certified-source scaling implementation at `f18c1b9` was tested only on its
  experimental branch, froze NO_GO at `49ed56b`, and was never merged. It will
  not be restored or cherry-picked blindly.
- The tracked V4 result supplies exact prior reasons:
  `incomplete_reference_family:current_master`,
  `incomplete_reference_family:product_simplex_core`,
  `current_master:scaling_min_linf_not_solved`, and
  `product_simplex_core:scaling_min_linf_not_solved`. Its result SHA-256 is
  `afcf3f29...72a88`.
- The current publication wrapper preserved only failure counts for the new
  single-recipient FORMAL factor. Therefore one bounded development
  reproduction is frozen on exactly that factor and placement `(0,5)`: method
  M, 13 positions at `2.5` degrees, two iterations, zero target gap, 900-second
  wall stop, four cores, 31 spatial nodes, six full-transfer references, leaf
  parametric rows enabled, sequential one-scenario execution, and no final
  certificate or AC claim.
- The current arm authorizes the V5 detached-worktree counterfactual only if
  both failure counts and all four reason strings exactly match V4 while
  missing dual leaves remain zero. A different reason or timeout stops the A/B
  immediately.
- The V5 arm, if authorized, uses the same factor and budget. It passes only
  with strict/integrated PASS and zero reference, selection, fallback, missing
  dual leaf, and missing dual row defects. Any
  `source_seed_reference_not_solved` freezes V5 as rejected. A pass would
  authorize review/tests, not merge and not paper evidence.
- Protocol SHA-256 is
  `31f99dfec2aa8f8755112be3e113d97dc2232aaf0ad4c0e79d5321bf7ea7923d`;
  current runner SHA-256 is
  `53405ab91c99ebea1533f95f7bb84ecd5343c6bac553b298e727c058d437c5fe`.
  No diagnostic output existed at freeze time.

## 2026-07-23 Same-Factor Current-Arm Result

- The frozen current arm stops normally after `230.682 s` and two iterations.
  It returns `HYPOTHESIS_FALSIFIED_OR_DIFFERENT_FAILURE`, so the protocol's V5
  counterfactual is not authorized and was not launched.
- The row is PARTIAL at incumbent `(5,-6)`, interval
  `[5985.384228,7377.643990]`, and gap `18.8713%`. Strict Luo and integrated
  Kocuk--Luo pass; missing dual leaves/rows, reference construction failures,
  reference selection failures, and fallbacks are all zero.
- Only one reference round and three distinct oracle/reference taps are
  touched, or `3/169 = 1.775%`; the Cartesian product is not materialized and
  exhaustive truth is not read. These are diagnostic performance facts, not a
  correctness certificate.
- The far incumbent does not close the case. Final spatial certification and
  original-AC audits were deliberately not run, and the interval is far above
  the publication gate.
- The reason mismatch has a concrete control-flow qualification: an explicit
  two-iteration limit skips the post-second-iteration pure-reference round,
  while the unbounded FORMAL wrapper may build that reference before another
  oracle. The current arm also used a zero target gap, 900-second internal
  wall, and no certificate reserve rather than the FORMAL wrapper's one
  percent, 14,400 seconds, and 20 percent reserve. Thus it does not disprove
  the recorded FORMAL defects; it closes only this preregistered V4-cause A/B.
- Result/checkpoint SHA-256 values are
  `ec408fca...6b94fc9` and `a2231c35...5dd9912`. Both artifacts are immutable;
  status remains development-only PARTIAL/NO_GO.

## 2026-07-23 Control-Flow-Complete Reference Reason Capture Freeze

- The first A/B is not retried or retuned. Its V5 decision stays closed. A new
  diagnostic addresses the newly isolated observability gap: the two-iteration
  limit prevents the second post-iteration pure-reference round that the
  unbounded FORMAL control flow reached.
- The minimum control-flow delta is preregistered: three Luo iterations and
  restored `1%` main-oracle tolerance. Network, factor, placement `(0,5)`,
  13 positions at `2.5` degrees, zero tap cost, method M, 31 spatial nodes,
  six full-transfer references, Gurobi ordinary OBBT, Clarabel leaf/CGLP,
  four cores, and the information firewall remain unchanged.
- Budget is 1,200 internal seconds with a 30-second checkpoint. Final
  branching certification is deliberately disabled; this is a reason capture,
  not a closure attempt.
- Success means exactly two pure-reference rounds, zero missing dual
  rows/leaves, and either a clean path or complete count-consistent
  construction/selection/fallback reason arrays. Timeout or fewer rounds is
  `CAPTURE_INCOMPLETE`, with no continuation.
- The result has no authority to launch V5, change the algorithm, or reopen
  FORMAL. Protocol SHA-256 is
  `1fa2f7af...f6b3b33a`; runner SHA-256 is
  `b57a5f5e...2c46dcc6`. No output existed at freeze time.

## 2026-07-23 Reference Reason-Capture Result

- The frozen run stops normally after `233.182 s`, three Luo iterations, and
  exactly two pure-reference rounds. It touches five distinct
  oracle/reference taps (`2.959%` of 169) without Cartesian materialization or
  exhaustive truth.
- The second round reproduces the V4 blocker exactly: one round-level
  construction failure contains incomplete `current_master` and
  `product_simplex_core` families; both family selectors report
  `scaling_min_linf_not_solved`. Missing dual rows/leaves remain zero and
  strict/integrated status passes.
- Automated status is strictly `CAPTURE_INCOMPLETE`, not PASS. The frozen gate
  required reason-list length to equal the round-level failure count; one
  failed round legitimately emits two family-level construction reasons. This
  schema mistake is documented but not repaired after observing the output.
- The incumbent remains `(5,-6)` with interval
  `[5985.384228,7377.643990]` and `18.8713%` gap. The third proposed tap
  `(4,6)` is original-AC infeasible and receives a no-good row. No final
  spatial certificate or independent AC audit is claimed.
- Historical audit closes duplicate repair work: V5 at `f18c1b9` already used
  a certified source dual only as scaling. Its frozen pilot at `49ed56b`
  consumed the seed six times but still failed
  `source_seed_reference_not_solved`, generated zero unvisited-target lift,
  and stayed NO_GO. The named V6 branch points to the same commit.
- Result/checkpoint SHA-256 values are
  `6899e8fc...64cb591` and `754a04c3...d1ee5a`. V5, an algorithm change, and
  a FORMAL rerun remain unauthorized. The exact repeated selector failure is a
  genuine recorded blocker, not a completed case.

## 2026-07-23 Reference-Blocker Campaign Manifest

- Final status is `CAMPAIGN_STOPPED_ON_REPRODUCED_SELECTOR_BLOCKER`, with
  claim scope `PARTIAL_NO_GO_NOT_CASE_CLOSURE`. Case and project completion are
  explicitly false.
- The gate matrix keeps original AC and final spatial certification `NOT_RUN`,
  the formal interval at `18.8713%`, and reference/selection zero-defect gates
  FAIL. Strict/integrated and `5/169` access facts remain diagnostic only.
- The under-12-hour exception is used because the exact selector failure is
  reproduced on old V4 and the new factor, while the closest theory-pure V5
  response is already NO_GO and V6 adds no implementation. More formal M,
  comparators, ablations, or factor swaps through the same path would be
  knowingly low-value compute.
- Any future formal reopening requires a selector numerical reformulation
  distinct from V5, solver-backed failure injection, all-pure-tap validity,
  and same-factor two-reference zero-defect regression before a newly frozen
  protocol.
- Manifest SHA-256 is
  `bcd0be44d8239e88c87b8c4d4cbb7caeff4a7025743701723f232d4edaf3c527`.
  The manifest pins raw JSON/checkpoint hashes, protocol/result commits, the
  publication gate matrix, V4/V5/V6 history, firewall, nonenumeration facts,
  and the untouched unrelated untracked workspace scope.

## 2026-07-24 Case30 Selector Numerical Trace Freeze

- The campaign resumes at the only unresolved causal question rather than
  repeating V5 or launching another FORMAL M. The frozen reason capture proves
  that both `current_master` and `product_simplex_core` fail at
  `scaling_min_linf_not_solved`, but the retained artifact lacks Clarabel raw
  status, residual, objective-gap, iteration, and matrix/scale fields.
- One instrumentation-only replay is frozen on the identical case30 factor,
  placement `(0,5)`, 13 positions at `2.5` degrees, zero tap cost, one-percent
  main gap, three Luo iterations, 1,200-second wall, four cores, 31 spatial
  nodes, six full-transfer rounds, leaf-parametric rows, sequential
  one-scenario execution, and zero-first initialization.
- The wrapper forwards every selector and Clarabel argument by identity and
  returns the unchanged solver result. It records only matrix/RHS/objective,
  dual and stationarity scales, raw status, residuals, objective gap,
  iterations, and the repository's existing certification decision. It does
  not replace a row, change a tolerance, alter LB/UB, query truth, or touch the
  FORMAL information firewall.
- `TRACE_COMPLETE_REPRODUCED_BLOCKER` requires exactly the two frozen family
  failures, complete phase evidence for each, two reference rounds, and zero
  missing dual rows/leaves. Any drift is archived as
  `TRACE_INCOMPLETE_OR_DRIFT`; neither status is an algorithm or case PASS.
- The expected cost is approximately four minutes from the prior replay. This
  cheap diagnostic is worth running because it gates any later four-to-six-
  hour task; the hard stop is 1,200 seconds with no retry.
- Protocol SHA-256 is
  `f9c704891381bfae27258352e64436daf8b98f4c19307d1dd0356e4cd3ff1d4d`;
  runner SHA-256 is
  `7542070c5f8f503c85ab7c0536207f48086afb91a942c4ce765f73faa1bb5d48`.
  No trace output existed at freeze time.

## 2026-07-24 Case30 Selector Numerical Trace Result

- The escalated local-solver invocation finishes normally after `234.413 s`.
  The first sandboxed launch failed before any solve iteration because macOS
  denied the process-pool system-limit query; it produced no result and is
  treated only as an infrastructure start failure.
- Registered status is `TRACE_COMPLETE_REPRODUCED_BLOCKER`. Exactly two
  pure-reference rounds execute; the same `current_master` and
  `product_simplex_core` `scaling_min_linf_not_solved` failures recur, every
  failed phase has complete numerical evidence, and missing dual rows/leaves
  remain zero. The observer reports that it altered no solver input.
- Both failures arise from the same reference-independent scaling LP:
  `6126 x 5883`, `238363` nonzeros, coefficient scale `14756.754`, maximum
  dual/stationarity scale `167155.131`, and matrix nonzeros from
  `1.08e-21` to `1.102`. Clarabel stops at 231 iterations with
  `NumericalError`; primal/dual residuals are `2.607e-13` and `2.952e-13`,
  but the primal/dual objective gap is `5.747e-5` and the selector vector
  reaches `4.055e8`.
- The first reference round provides the control: its same phase returns
  `InsufficientProgress`, but explicit residual and objective checks certify
  it (`1.245e-8` objective gap, `2.835e-10` primal residual), and both weighted
  reference phases then solve. Therefore status-string handling is not the
  cause, and accepting the failed second-round point would require an
  unjustified relaxation of the existing objective-gap certificate.
- The numerical evidence supports only a preregistered exact lexicographic
  reformulation: optimize reference support on the unchanged dual-feasible
  set without the Linf epigraph, then minimize Linf on the certified
  reference-optimal face. This is distinct from failed V5's one-shot weighted
  epigraph solve and does not authorize tolerance relaxation, fallback, or
  FORMAL.
- The M row remains PARTIAL at `(5,-6)`, interval
  `[5985.384228,7377.643990]`, `18.8713%` gap, and `5/169` combined touches.
  Strict/integrated status passes, but final spatial certificate and
  independent original-AC audit remain absent.
- Result/checkpoint SHA-256 values are
  `c1420023...c2b0` and `93d53881...14d`. Case and project completion remain
  false.

## 2026-07-24 Exact Reference-First V7 Development Freeze

- V7 is frozen before implementation against trace SHA-256
  `c1420023...c2b0` and base commit `295ce50`. It changes only the existing
  `reference_dual_feasible` implementation; no new selector order, physical
  equation, master rule, tolerance, penalty, or fallback is allowed.
- Phase 1 uses the certified canonical source dual only for deterministic
  scaling, removes the Linf epigraph, keeps the source weak-duality upper cap,
  omits the source-tightness lower face as before, and maximizes reference
  support without a weighted objective. An uncertified solve returns PARTIAL
  with no row.
- Phase 2 rebuilds the same dual-feasible program with the existing centered
  Linf epigraph, fixes reference support within the existing explicit
  tolerance, and minimizes Linf. An uncertified phase or failed existing audit
  returns PARTIAL with no row and no fallback.
- This is not V5: V5 retained one weighted reference-plus-epigraph solve after
  source scaling. V7 separates the primary support LP from the secondary
  epigraph exactly and does not reuse or merge the rejected branch.
- Implementation GO requires forced-failure behavior, no-epigraph phase
  ordering, source-face-release semantics, case5 all-pure-tap and fractional
  validity, nonenumerative construction, all existing selector tests, and no
  modification of Luo, leaf, perspective caller, Kocuk, network, or physical
  files.
- Even implementation GO cannot release FORMAL. A separately frozen
  same-factor case30 replay must execute two pure-reference rounds with
  strict/integrated PASS and zero construction, selection, fallback, recovery,
  or missing-dual defects.

## 2026-07-24 Exact Reference-First V7 Implementation Gate

- Commit `50e32c0` implements only the registered
  `reference_dual_feasible` change. The first selector phase has no Linf
  epigraph and optimizes reference support on the unchanged dual-feasible set;
  the second phase minimizes centered Linf under an explicit reference-support
  cap. The certified source dual and primary dual are used only for numerical
  scaling.
- The old preliminary minimum-Linf scaling phase, weighted
  reference-plus-Linf objective, and secondary fallback are absent from this
  path. No selector order, certificate tolerance, physical equation, master
  rule, direct tap cost, or heuristic penalty is added.
- Forced primary failure returns PARTIAL with no coefficients, constant, or
  fallback. The simple transfer problem still leaves the source-optimal face
  when reference support requires it.
- The two-PST case5 row is valid at all nine pure tap pairs and the fractional
  product-simplex core. Construction runs with `tap_vectors()` patched to
  fail, so the validation truth loop is outside the row builder and cannot be
  mistaken for enumeration in the algorithm.
- There are 102 logical related tests: 23 focused selector/protocol/artifact
  tests plus 79 leaf/Luo tests. All pass. The 79-test run initially reports
  one sandbox-only `SC_SEM_NSEMS_MAX` permission error after 78 passes; the
  identical spawn round-trip test passes outside the sandbox in `0.640 s`.
- The only changed core file is
  `matpower_perspective_dual_selection.py`, SHA-256
  `df6eb986...e328e`. All preregistered forbidden core files are unchanged.
- Status is `IMPLEMENTATION_GATE_PASS_FORMAL_NOT_AUTHORIZED`. The same-factor
  case30 two-reference solver-backed gate remains mandatory; case and project
  completion are false.

## 2026-07-24 V7 Same-Factor Two-Reference Regression Freeze

- The next task is the minimum solver-backed gate on the exact factor that
  produced V4 and current-code failures. It asks whether V7 returns four
  certified selections: `current_master` and `product_simplex_core` in each of
  two pure-reference rounds.
- The network, factor, placement `(0,5)`, 13 positions at `2.5` degrees, zero
  tap cost, one frozen scenario, information firewall, method M, 31 spatial
  nodes, Gurobi OBBT, Clarabel leaf/CGLP, six full-transfer rounds,
  leaf-parametric rows, one-percent target, zero-first initialization, and
  1,200-second wall are unchanged.
- A read-only observer records each returned selection and passes the identical
  object back to Luo. Success requires four PASS selections with certified
  reference-first and minimum-Linf phases, no fallback/recovery, exactly two
  rounds, zero construction/selection/fallback/recovery/missing-dual counts,
  strict/integrated PASS, and both nonenumeration flags.
- Expected cost is approximately four minutes. Any failed gate freezes
  `V7_REFERENCE_REGRESSION_NO_GO` with no retry. PASS authorizes only freezing
  a separate four-to-six-hour FORMAL protocol; it is not case closure.
- Protocol SHA-256 is
  `ad950c553cc93c94f493c2d9af679316eb9f66c4e09bbd127b5c484ade9851e1`;
  runner SHA-256 is
  `78ab0cdc94c6cf9d5f030423084f8bb9bf3f63401aab7e9cb52f0d4457103479`.
  No regression output existed at freeze time.

## 2026-07-24 V7 Same-Factor Two-Reference Regression Result

- The frozen regression finishes normally in `227.044 s` and returns
  `V7_REFERENCE_REGRESSION_PASS`. Both reference families execute in both
  rounds, for exactly four observed selections.
- All four selections have certified `optimal` reference-first and minimum-
  Linf phases. The largest primary objective gap is `8.14e-11`, largest final
  selector objective gap `7.57e-11`, largest stationarity relative residual
  `3.88e-10`, and largest cone relative residual `3.96e-9`. No selection uses
  fallback or recovery.
- Construction, selection, fallback, recovery-failure, missing-dual-leaf, and
  missing-dual-row counts are all zero. Strict Luo, integrated Kocuk--Luo, and
  both nonenumeration checks pass.
- The observer returns the unchanged selection objects. Combined
  oracle/reference access is `5/169 = 2.959%`; this remains a performance
  fact, not a certificate.
- The underlying three-iteration M row is still PARTIAL: incumbent `(5,-6)`,
  interval `[5985.384228,7377.643990]`, gap `18.8713%`, and third proposal
  `(4,6)` original-AC infeasible. No final spatial certificate or independent
  original-AC audit is present.
- PASS authorizes only freezing a new bounded FORMAL protocol. It does not
  authorize an unfrozen run and is not case closure.
- Result/checkpoint SHA-256 values are
  `65027b90...8057d` and `30e997d0...d7730c`.

## 2026-07-24 V7 FORMAL Boolean Release Gate

- A minimal gate exposes only the V7 regression protocol/result hashes,
  selector hash, Boolean gate outcomes, and authority. It contains no tap,
  LB, UB, gap, cut, selection record, checkpoint, or optimizer state.
- The FORMAL wrapper may read this gate to verify that protocol freezing is
  authorized. The FORMAL master may not read the regression result itself.
- Authority stops at `FORMAL_PROTOCOL_FREEZE_AUTHORIZED`; an unfrozen run,
  case closure, and project completion remain false.

## 2026-07-24 Firewalled Case30 V7 FORMAL Freeze

- The formal factor is embedded in a sanitized protocol. Runtime does not load
  the regression result, earlier FORMAL protocol/result, TRAIN artifacts, AC
  screens, or any Cartesian truth. It reads only the Boolean/hash gate,
  sanitized FORMAL factor, physical protocol, public network, and frozen code.
- The registered task has 14,400 seconds for M: 11,520 main seconds and 2,880
  final-certificate seconds. Zero and selected original-AC audits each have a
  1,200-second limit. Maximum task wall is 16,800 seconds.
- PASS requires method/strict/integrated/final-spatial PASS, an ordered
  sub-one-percent interval, a tap at least four indices or 10 degrees from
  zero, exactly six clean reference rounds, zero missing dual rows/leaves,
  clean CGLP/master/leaf/worker audits, positive fractional rows, no more than
  50-percent combined access, nonenumeration, both original-AC audits, at least
  five-percent AC improvement, and benefit at least five times the certified
  gap.
- The physical domain remains 13 zero-cost positions at `2.5` degrees. Initial
  tap is protocol-fixed `(0,0)` and comes from no prior execution.
- Any cumulative reference/fallback/recovery/missing-dual or enumeration
  defect is an irreversible early-stop condition. Otherwise the fixed wall
  decides. No continuation or retuning occurs in this invocation.
- A PASS queues an equal-budget B2 comparator; NO_GO enters the registered
  comparator/case14 backup branch according to the failed gate.
- The first launch attempt stopped before solver construction because the
  sanitized wrapper changed fingerprinted scenario-generator labels while
  expecting the predecessor optimizer fingerprint. It produced no master,
  tap, cut, bound, checkpoint, or AC result and therefore is neither a FORMAL
  observation nor a case NO_GO. The exact predecessor generator name and
  FORMAL selection-scope label were added to the sanitized protocol, and a
  reconstruction test now requires both the factor and full optimizer
  scenario-set fingerprints before any solve can begin.
- Refrozen FORMAL runner SHA-256:
  `166a67dcc4321a08ecd94e171853c146a7201db0091d9802b1a9782da8fb5d62`.
  Refrozen preregistration SHA-256:
  `b24ad8bcccf94783c2dc28fbb725672b45d891f33063d7d2d6db8d029a4952ba`.
  Protocol/release/regression tests remain only a launch gate and are not
  evidence that the FORMAL case has closed.

## 2026-07-24 Firewalled Case30 V7 FORMAL Result

- The refrozen runner passes the sanitized-factor and complete optimizer-
  fingerprint gates and enters the solver without reading regression, TRAIN,
  predecessor-FORMAL, AC-screen, or Cartesian truth state.
- At `1048.514 s`, after five evaluated taps and five reference rounds, the
  registered irreversible stop fires. The checkpoint has one
  `baseline_cglp_failure` and six `current_master` selection failures: three
  `reference_first_not_solved` and three `reference_selector_not_solved`.
  Fallback, recovery-failure, missing-dual-leaf, and missing-dual-row counts
  remain zero.
- A single SIGINT is sent. The runner archives
  `FORMAL_INTERRUPTED_PARTIAL_NO_GO`; no complete M result, final spatial
  certificate, or post-M original-AC audit exists. The last incumbent
  `(5,-6)` and interval `[5987.125037,7377.643990]` with `18.8477%` gap are
  diagnostic only and cannot establish PST value or closure.
- Access remains nonenumerative at `10/169 = 5.917%`, but this is only a
  performance fact. The run fails the reference-zero-defect and gap gates
  before the far-tap and AC-benefit gates can be adjudicated.
- This fifth-round V7 failure is not the old
  `scaling_min_linf_not_solved` blocker and has not been reproduced under V7.
  It therefore cannot justify the under-12-hour campaign exception. The same
  formal case will not be rerun or tuned, and its comparator is unauthorized;
  the campaign proceeds to the independent case30 dual-recipient FORMAL
  backup audit.
- Raw result/checkpoint/summary SHA-256 values are
  `58c910a2...80b2`, `a657ae34...87af`, and `c243226c...30a`.
  The monitor-snapshot CSV SHA-256 is `322c53c6...7377` and explicitly states
  that it is not a complete internal solver trajectory.

## 2026-07-24 Dual-Recipient Case30 V7 FORMAL Backup Freeze

- The next queue item is the independently frozen dual-recipient FORMAL factor
  at total-load share `12.25%`. It sends load toward buses 2 and 5 with
  fixed weights `0.75/0.25`; its factor SHA-256 is
  `5e0801b1...04b25`. The optimizer encoding is `INTEGRATION`, with corrected
  full scenario-set fingerprint `2a5f702b...573f9`.
- This is not a rerun of the stopped single-recipient factor. Its maximum
  multiplier is `2.0669` rather than `2.7869`, and the factor was frozen
  before any TRAIN outcome. The FORMAL runtime receives only the sanitized
  multiplier row, Boolean/hash gate, public physical protocol/network, and
  frozen code.
- Runtime source tests forbid loading either dual-recipient TRAIN result, the
  predecessor FORMAL result/protocol, AC-screen state, or Cartesian truth.
  The Boolean gate contains only hashes, Booleans, and authority; it contains
  no taps, bounds, gaps, cuts, failure reasons, objective values, or AC state.
- Budget and scientific conjunction are unchanged: `14,400 s` M with
  `2,880 s` certificate reserve, two `1,200 s` AC audits, sub-one-percent
  gap, exactly six clean reference rounds, final spatial PASS, at least one
  `10`-degree tap, at least `5%` AC improvement, benefit at least five times
  certified gap, zero defects, and no more than `50%` combined access.
- Six backup-specific protocol tests and all predecessor result/protocol tests
  pass. Protocol, runner, and Boolean-gate SHA-256 values are
  `5d839fbc...e0111`, `a5e7d019...f9913`, and
  `3e2c936b...e3a46`. This is a launch freeze, not completion evidence.

## 2026-07-24 Dual-Recipient Case30 V7 FORMAL Backup Result

- The firewalled backup enters the solver and completes four oracles and four
  reference rounds. At `317.678 s`, its irreversible stop condition fires:
  two construction failures and three selection failures. The detailed
  reasons are incomplete `current_master`/`product_simplex_core` families,
  one `current_master:reference_first_not_solved`, and two
  `product_simplex_core:dual_cone_residual` failures.
- A single SIGINT archives
  `DUAL_RECIPIENT_FORMAL_INTERRUPTED_PARTIAL_NO_GO`. Fallback, recovery-
  failure, missing-dual-leaf, and missing-dual-row counts are zero, but they
  cannot repair the already failed zero-reference-defect conjunction.
- The terminal incumbent `(3,6)` is far, but the interval
  `[6061.143461,7270.445987]` has `16.6331%` gap. Only `8/169 = 4.734%`
  combined taps were touched. These are diagnostic/performance facts:
  final spatial certification and both original-AC audits were not run, so no
  physical-benefit or closure claim follows.
- Raw result/checkpoint/summary SHA-256 values are
  `e63e476e...d641`, `7025d593...6c0a`, and `c2057855...6bba`.
  The explicitly partial monitor CSV SHA-256 is `6f9ba00d...18a9`; the
  adjudication manifest SHA-256 is `f1c3d7d6...4d51`.

## 2026-07-24 Cross-Factor V7 Campaign Stop

- The publication-fatal blocker family is now reproduced on two independent,
  pre-frozen FORMAL factors: a later reference round makes the exact six-round
  zero-defect conjunction unattainable. Both contain
  `current_master:reference_first_not_solved`.
- The exact reason multisets are not identical and are not mislabeled as such.
  The single-recipient factor fails at round five with baseline-CGLP and
  current-master reference-first/selector reasons; the dual-recipient backup
  fails at round four with incomplete families plus current-master
  reference-first and product-core dual-cone reasons. This is also distinct
  from the pre-V7 `scaling_min_linf_not_solved` pathology.
- The under-12-hour exception is used only after the primary and registered
  independent backup both hit their frozen early stops. Same-case comparators
  require FORMAL PASS and are unauthorized. The case14 four-PST 13-position
  Q/V, remote-thermal, and local-low-Q mechanisms are already frozen negative;
  reopening them would repeat closed work. No high-value registered task
  remains, and no open-ended tuning or factor search is started.
- Campaign manifest V2 is
  `CAMPAIGN_STOPPED_ON_CROSS_FACTOR_V7_REFERENCE_BLOCKER`, SHA-256
  `ea5e3fe6...bc0d9`. It labels all original-AC/final-spatial/comparator rows
  `NOT_RUN` or unauthorized and explicitly keeps case/project completion
  false.

## 2026-07-24 V7 Later-Round Numerical Trace Freeze

- The campaign does not treat the prior `PARTIAL_NO_GO` rows as project
  completion. The remaining decision-critical contradiction is that V7 passes
  two reference rounds in its frozen regression but loses certified
  reference rows at rounds four or five on two independent FORMAL factors.
- One post-FORMAL development trace is frozen on the cheaper dual-recipient
  factor. It changes no solver argument or return value and may read only the
  sanitized factor protocol, public network/physical protocol, and hash-locked
  code. It may not read either FORMAL result/checkpoint/trajectory, any TRAIN
  result, or Cartesian tap truth.
- The task is bounded at five Luo iterations, `1,200 s`, four cores, 31
  spatial nodes, and no final-certificate phase. Its value is to retain the
  raw Clarabel status, residual, objective-gap, matrix/scale summaries, and
  returned postsolve cone audit for the actual later-round failures before
  any algorithm change is considered.
- Success requires at least four reference rounds, at least one
  `current_master:reference_first_not_solved` and one
  `product_simplex_core:dual_cone_residual`, complete phase evidence, and zero
  missing dual leaves/rows. A different or incomplete trace is archived as
  drift; there is no retry or tolerance change.
- Protocol and identity-observer runner SHA-256 values are
  `2529dc23...e2c5` and `a0ba8101...96f3`. Six protocol, firewall, fingerprint,
  realistic-PST, phase-label, and adjudication tests pass. This is a diagnostic
  freeze only; it cannot establish FORMAL closure or PST benefit.

## 2026-07-24 V7 Later-Round Numerical Trace Result

- The first launch is rejected by the macOS sandbox while querying
  `SC_SEM_NSEMS_MAX`, before any Luo iteration. The identical frozen command
  is then run once outside the sandbox; this is an environment relaunch, not
  a solver retry or a changed experimental arm.
- The trace finishes normally in `303.739 s` with four reference rounds. It
  exactly supplies the required later-round evidence: one
  `current_master:reference_first_not_solved` and two
  `product_simplex_core:dual_cone_residual` failures. Every failed phase is
  recorded, and missing dual leaves/rows remain zero.
- The current-master primary program is `6107 x 5917` with 20,472 nonzeros.
  Clarabel returns `DualInfeasible`; the repository does not certify it, and
  the selector vector reaches `3.367e8`. Because V7 intentionally omits the
  source-optimal lower face, this is consistent with primal unboundedness, but
  no independently verified recession ray exists and no mathematical
  unboundedness theorem is claimed.
- For the product-simplex core, both conic phases satisfy the repository
  solver-field rule. The reconstructed dual nevertheless has relative cone
  residual `1.2524e-6` and absolute residual `1.6279e-2`, while the unchanged
  audit limit is `1e-7`. The row remains invalid; the tolerance is not relaxed.
- These two mechanisms do not justify a scale-equivalent V7 repair. Restoring
  the source-optimal face would change the registered V7 feasible set and
  reopen an older bottleneck. No selector, fallback, projection, penalty, or
  uncertified row is introduced.
- The underlying optimization row is `PARTIAL`: incumbent `(3,6)`, interval
  `[6061.143461, 7270.445987]`, gap `16.6331%`, and combined access
  `9/169 = 5.325%`. Strict/integrated statuses pass, but final spatial and
  original-AC certificates are absent.
- Raw result/checkpoint/adjudication SHA-256 values are
  `5d386317...8f9bd`, `a93201da...8471`, and `379735b3...0990`. The next
  admissible task is a separately frozen baseline-only strict-Luo preflight
  with zero reference rounds from launch, not an in-run fallback.

## 2026-07-24 Baseline-Only Strict-Luo Preflight Freeze

- The preflight is a separate algorithmic arm with
  `partition_reference_max_rounds=0` and transfer mode `baseline` from launch.
  It does not conditionally recover from V7 and never invokes the optional
  selector. Native full-oracle Kocuk leaves, valid leaf duals, CGLP rows,
  ordinary/parameterized OBBT, the persistent factorized master, and original
  AC physics are unchanged.
- It reuses the consumed `12.25%` factor only as development input. Runtime
  source cannot load its prior FORMAL/trace/TRAIN results, the trace
  adjudication, or the unused holdout. The initial tap is the protocol-fixed
  zero vector.
- M is capped at 20 iterations and `1,800 s`; two post-M fixed-tap original-AC
  audits are capped at `600 s` each. GO requires strict/integrated PASS, zero
  dual/CGLP/leaf/worker defects, gap at most `5%`, a tap at least four indices
  from zero, both AC audits passing, at least `5%` AC improvement, benefit at
  least twice the current preflight gap, and no more than `20%` access without
  enumeration.
- A GO only authorizes a new freeze. The queued factor is the exact
  `14.70%` dual-recipient FORMAL holdout, SHA-256
  `74b75b4a...911e1`, frozen in the original AC-funnel protocol before any M
  outcome and absent from repository results at this checkpoint. Its execution
  remains forbidden until the full preflight gate passes.
- Protocol, runner, and gate-module SHA-256 values are
  `2112afc4...ebff7`, `3a4a6038...23762`, and
  `6a03abc3...1dc4f`. Six protocol, firewall, configuration, scenario-identity,
  invocation, and gate tests pass. This is a launch freeze, not evidence of
  case closure.

## 2026-07-24 Baseline-Only Strict-Luo Preflight Result

- The run reaches its exact 20-iteration stop in `485.614 s`. No optional
  reference round is attempted. Strict Luo, integrated Kocuk--Luo, CGLP,
  final-master, missing-dual, leaf-parametric, worker, tap-cost,
  nonenumeration, and access gates all pass.
- The selected tap `(2,6)` is far from zero. Independent original-AC audits
  pass at zero and selected taps with objectives `8374.994330` and
  `6965.187798`; the improvement is `16.8335%`, and the largest balance
  residual is `3.31e-11` MVA with zero limit violation. The physical case is
  therefore not rejected.
- The algorithmic gate fails. The interval is
  `[6061.143461,6965.187798]`, gap `12.9795%`, and benefit/gap is only
  `1.2969`. The LB reaches `6059.080505` at iteration 6, remains exactly there
  through iteration 18, and gains only `2.063` afterward. Combined access is
  `20/169 = 11.834%`; the behavior is not close to enumeration.
- Only `gap_at_most_preflight_limit` and
  `benefit_to_gap_ratio_preflight` fail. This is
  `BASELINE_ONLY_PREFLIGHT_NO_GO`, not a near-zero or small-benefit failure.
  The unused `14.70%` holdout remains forbidden, and no same-factor retry or
  retuning is authorized.
- The evidence isolates missing valid cross-point lower-bound transfer as the
  remaining mechanism. One existing-family `fractional` transfer ablation is
  admissible: it uses direct fractional/current-master reanchored valid rows
  while `include_source_reference=false`, so the V7 Pareto selector is absent.
  No same 13-position/single-scenario case30 fractional-only result exists;
  old case30 fractional artifacts use a different 3-position, 12-scenario
  training problem and do not close this question.
- Raw result/checkpoint/adjudication SHA-256 values are
  `57a7a60d...96853`, `e734fb27...29173`, and `17e795f0...717dc`.
  Case/project completion remain false.

## 2026-07-24 Fractional-Only Transfer Preflight Freeze

- The only next experiment is the registered middle arm between baseline-only
  lower-bound stagnation and V7 selector failure. It uses the existing
  `fractional` partition-transfer family from launch, with exactly six
  reference rounds and order-one product-simplex/block-face/current-master
  reanchoring. Existing mode semantics set `include_source_reference=false`;
  therefore the Pareto/source-reference selector is outside this arm.
- An identity observer wraps `select_conic_kkt_reference_cut` without changing
  its return value. GO requires the observed call count to be exactly zero,
  positive fractional and current-master baseline rows, zero Pareto rows, and
  zero reference-construction, selection, fallback, or recovery defects.
  Reanchor solver-recovery attempts, recovered rows, and failures must also
  all remain zero.
- The factor is the already consumed `12.25%` development factor. Runtime may
  rebuild it from its sanitized protocol but cannot load baseline/V7/TRAIN
  results, taps, bounds, cuts, checkpoints, or the unused `14.70%` holdout.
  The initial vector remains the protocol-fixed `(0,0)`.
- The M budget is 20 iterations or `1,800 s`, followed only by the two
  registered `600 s` original-AC audits. In addition to clean Luo--Kocuk,
  dual, CGLP, master, leaf, and worker accounting, GO requires gap at most
  `5%`, a tap at least four positions (`10` degrees) from zero, at least
  `5%` original-AC improvement, benefit/gap at least two, access at most
  `20%`, and no Cartesian materialization or exhaustive truth.
- GO authorizes only a separate freeze of the pre-frozen independent `14.70%`
  FORMAL holdout; its execution remains forbidden here. NO_GO archives the
  exact failed gates with no same-factor rerun, tolerance change, or tuning.
- Protocol, runner, and gate SHA-256 values are
  `72ced1d4...cc1dc`, `5275414a...bed91`, and
  `13b04f18...c6fc0`. Seven hash-lock, factor-identity, solver-invocation,
  selector-observer, firewall, realistic-PST, and conjunction tests pass.
  This is a preflight launch freeze, not case closure.

## 2026-07-24 Fractional-Only Transfer Preflight Result

- The run naturally reaches 20 iterations in `967.070 s`. Six fractional
  reference rounds produce 27 fractional rows and six current-master baseline
  rows. Pareto rows and observed Pareto-selector calls are both zero, and
  reference construction, selection, fallback, and selection-recovery defects
  are all zero.
- The stricter reanchor-recovery gate nevertheless fails: the direct
  reanchoring path makes one solver-recovery attempt and accepts one recovered
  row. No tolerance is relaxed after the run, and this is not relabeled as a
  clean transfer path.
- Strict Luo, integrated Kocuk--Luo, final-master/CGLP, missing-dual,
  leaf-parametric, worker, tap-cost, and nonenumeration checks otherwise pass.
  Combined access is `26/169 = 15.385%`; no Cartesian tap truth is
  materialized.
- The selected tap `(4,2)` is not near zero. Original-AC audits pass at zero
  and selected taps with objectives `8374.994330` and `6733.858821`,
  respectively. The improvement is `19.5957%`, the largest balance residual
  is `3.52e-11` MVA, and the maximum limit violation is zero. The physical
  case remains scientifically interesting.
- The bound evidence is still a NO_GO. The final interval is
  `[6065.593761,6733.858821]`, with `9.92395%` gap. The benefit/gap ratio is
  `1.97458`, below the preregistered factor-of-two threshold. The LB rises
  only from `6062.991227` after iteration 6 to `6065.593761` after iteration
  20. Even if the forbidden recovery were ignored, both bound gates fail.
- Exact failed gates are
  `gap_at_most_preflight_limit`,
  `benefit_to_gap_ratio_preflight`, and
  `reanchor_recovery_never_used`. Hence the unused independent `14.70%`
  FORMAL holdout remains forbidden; there is no same-factor retry, retuning,
  tolerance relaxation, or new selector repair.
- Raw result/checkpoint/adjudication SHA-256 values are
  `6f3076bb...1bc05`, `453a5e08...6b508`, and
  `3dc80e51...c4966`. Thirteen protocol/artifact tests pass. This is
  `FRACTIONAL_ONLY_PREFLIGHT_NO_GO`, not case or project completion.

## 2026-07-24 Case30 Campaign Manifest V3 Stop

- Manifest V3 supersedes, but does not modify, V2. It joins two independently
  frozen FORMAL V7 failures, the later-round numerical trace, the clean
  baseline-only bound NO_GO, and the fractional-only bound/recovery NO_GO.
- The blocker has two separately bounded layers. First, V7 cannot complete the
  required six clean reference rounds on either independent FORMAL factor.
  Second, removing the Pareto selector preserves strong far-tap AC value but
  leaves `12.98%` and `9.92%` gaps in the two registered selector-free arms;
  the stronger arm also violates its zero-reanchor-recovery gate.
- This does not prove that no future mathematical method can close case30.
  It proves that no currently registered, theory-pure, firewalled route can
  release the unused `14.70%` holdout. Running it now would violate the
  preregistered information firewall, while comparator/repeat rows are
  unauthorized and the case14 physical backup mechanisms are already frozen
  negative.
- The campaign therefore uses the explicit under-12-hour exception for a
  reproduced and documented true blocker. No open-ended tuning, new selector,
  tolerance relaxation, factor search, or compute burn merely to fill time is
  started.
- Manifest V3 status is
  `CAMPAIGN_STOPPED_ON_REPRODUCED_REFERENCE_AND_BOUND_BLOCKERS`; publication
  scope remains `PARTIAL_NO_GO_NOT_CASE_CLOSURE`. Its SHA-256 is
  `fb7232e0...b82a7c`.

## 2026-07-24 Case30 Four-Scenario Spatial Backup AC Freeze

- A repository-wide evidence audit excludes three tempting but invalid
  continuations. The unselected `15%` dual-recipient candidate is not a
  preregistered backup because the frozen funnel selects the lowest passing
  transfer share. The older 12-scenario case30 row closes numerically but
  selects `(1,0)` and has strict/OBBT defects. The case14 four-PST 13-position
  FORMAL M row spends `21973 s`, selects zero, leaves `26.35%` gap and a
  partial final certificate; its independent far B2 tap is original-AC
  infeasible. None is reopened.
- One new backup is frozen before any new AC or M solve. Four equal-probability
  scenario rows are generated once around the already frozen `12.5%`
  dual-recipient TRAIN physical direction:
  `0.95 * anchor + 0.05 * bounded total-preserving draw`. Seed
  `2026072409`, every factor row, its SHA-256, and scenario fingerprint
  `af363d57...be8c` are embedded. Resampling after seeing AC or M is
  forbidden. All rows preserve `283.4 MW`; each bus uses the same multiplier
  for P and Q.
- Physics remains two zero-cost PSTs on branches `(0,5)`, exactly 13 indices
  `-6,...,6`, `2.5` degrees per index, with the public network, generators,
  costs, and limits unchanged. The AC compatibility gate solves all four
  scenarios at zero `(0,0)`, the predeclared far sentinel `(4,0)`, and inner
  sentinel `(3,1)`. GO requires all 12 original-AC rows physical and within
  `1%`, zero worker failures, at least `5%` conservative zero-to-far
  improvement, and at least `2%` conservative far-over-inner margin.
- The future M arm is also fixed before AC but has no execution authority yet.
  It is baseline-only strict Luo with solver-backed Kocuk leaves,
  parameterized OBBT, valid leaf-dual CGLP rows, no optional reference rounds,
  no selector/fallback, a zero initial tap, four cores, and `18000 s` total
  wall with `3600 s` reserved for the final spatial certificate. Formal PASS
  additionally requires a sub-`1%` interval, a tap at least four indices from
  zero, at least `5%` original-AC benefit, benefit/gap at least five, all
  dual/CGLP/leaf/worker/physical gates, and at most `30%` combined tap access.
- The future M process may read only the embedded scenario rows, public
  network/model files, and a separately hash-locked sanitized Boolean release
  gate. It may not read the AC result, any prior TRAIN/FORMAL optimizer state,
  the unused `14.70%` holdout, or Cartesian truth. Six focused protocol,
  identity, physics, hash-lock, firewall, and conjunction tests pass.
  Preregistration SHA-256 is `cfd9ac1c...6282dc`. This is a launch freeze, not
  AC evidence, M evidence, case closure, or project completion.

## 2026-07-24 Case30 Four-Scenario Spatial Backup AC NO_GO

- The frozen AC gate completes normally in `344.623 s` with zero worker
  failures. All four zero-tap rows and all four far `(4,0)` rows are physical
  and close within the registered `1%` tolerance. Their robust intervals are
  `[8286.475368,8368.839615]` and `[6582.239111,6645.778866]`,
  respectively, certifying a conservative `19.6048%` zero-to-far
  improvement. The row therefore does not reject material PST value.
- The gate nevertheless returns `NO_GO`. At the inner sentinel `(3,1)`,
  scenario `draw00` reaches the `300 s` limit with a physical incumbent
  `6818.218982`, lower bound `5638.124582`, and `17.3080%` gap. The other
  three inner rows close within `1%`. Because the registered rule requires
  all 12 rows complete, no robust inner lower bound and hence no certified
  far-over-inner margin exists.
- The incomplete row's incumbent-only comparison suggests `2.5291%`
  far-over-inner improvement, but it is retained strictly as a diagnostic.
  It cannot replace the missing lower-bound certificate, and the runner does
  not compute either registered benefit conjunction after completeness
  fails.
- The sanitized release gate is
  `NO_GO_FORMAL_M_FORBIDDEN`. The same seed is not retried, its time limit and
  gap gate are not changed, scenarios are not resampled, and the pre-frozen
  five-hour M template is not executed. This is an AC-certification blocker,
  not a formal Luo--Kocuk result.
- Raw result, release gate, and adjudication SHA-256 values are
  `305daf68...bd81`, `e4ea0a83...c1a64`, and `7ed686c5...f8517`.
  Manifest V4 adds this blocker to the V3 reference/bound chain and remains
  `PARTIAL_NO_GO_NOT_CASE_CLOSURE`; its SHA-256 is
  `790c9725...3b575`. No registered high-value case14/case30 row remains
  executable without violating a frozen release gate or repeating a negative
  physical mechanism.

## 2026-07-24 Theory And Independent-Network Blocker Audit

- The remaining lower-bound mechanisms were checked against the two source
  papers and the current implementation rather than inferred from option
  names. Luo Algorithm 1 plus Kocuk spatial branch-and-cut, ordinary/local
  OBBT, globally valid pOBBT rows, all-`y` complete-recourse leaf supports,
  CGLP aggregation, and final spatial certification are already implemented.
  A longer Kocuk tree can tighten one selected tap, but it does not repair the
  reproduced cross-tap master-envelope stagnation.
- Perspective master prepasses are closed prior work, not an unused switch.
  The case30 discrimination run completed six rounds, 30 scenario rows, and
  six ambiguity-aggregated rows while leaving LB at
  `4203.7950254764`, gap `49.1438%`, and the incumbent at zero. Re-enabling
  that prepass on a consumed factor would repeat a negative mechanism rather
  than test a new Luo--Mehrotra object.
- The maximum strictly fractional re-anchor hierarchy is also exhausted for
  the active two-PST, 13-position problem. The nonenumerative cap is
  `r_f <= P-1 = 1`, giving exactly `1+13+13=27` rows; the frozen
  fractional-only arm generated all 27. Raising the order to two would fix
  both PST blocks and create all `13*13=169` pure vectors. That is the
  forbidden Cartesian domain, not an admissible strengthening.
- Luo Algorithms 3--4 remain a possible future research program, but not an
  executable continuation. They require a complete finite parametric and
  cone-supporting cut oracle for the second-stage MICP. Existing pOBBT and
  all-`y` leaf rows are globally valid members of that broad idea, but do not
  constitute the paper's complete projection/supporting-inequality oracle or
  its finite-convergence chain for the PST--AC spatial model. A legitimate
  implementation needs a new mathematical mapping, validity proof, tests, and
  preregistration; the paper itself warns that the pure cut implementation may
  grow exponentially. No such method is claimed or launched here.
- Independent-network screening provides no hidden heavy backup. The existing
  realistic case57 two-PST rows use 13 positions at `2.5` degrees but both
  physical TRAIN campaigns are `NO_GO`. The legacy case118 four-PST row uses
  only `1` degree per position; moreover, its best B2 incumbent improves the
  zero objective `97213.607395` to `96744.317427`, only `0.482741%`, below
  the frozen `5%` value gate. The legacy case57/case118 scale artifacts
  therefore cannot support the realistic-range claim.
- Manifest V5 hash-locks the theory sources and every decision-critical
  artifact. It keeps the unused `14.70%` holdout unread, the four-scenario M
  forbidden, case/project completion false, and the under-12-hour exception
  tied only to reproduced and repository-audited blockers. The next
  scientifically eligible route must be a genuinely independent frozen case
  family or a newly proved Algorithm 3--4 mapping; neither currently exists as
  an executable protocol. Manifest V5 SHA-256 is
  `d0fd84ad...984aaa5`.

## 2026-07-24 Certified Optimal Cut Separation DEVELOPMENT Freeze

- The earlier blocker audit is narrowed rather than erased. Before changing
  cases or proposing a new cut family, the current task is to maximize support
  at the frozen case30 challenger `(5,-3)` inside the exact existing
  inherited-leaf all-`y` SOCP-dual/ordinary-CGLP family.
- Code audit confirms that `reference_dual_feasible` already removes the
  source-face lower restriction and first solves the full conic-dual
  reference-support objective. The missing layer was a solver-backed upper
  bound and a partition-level proof that the selected CGLP row is optimal in
  that family.
- A pure product-simplex challenger makes the layered calculation equivalent
  to the joint conic/LP separator: the CGLP value is the minimum over leaf
  regions containing the extreme point, and independent leaf dual feasible
  sets can be maximized separately. Clarabel's primary primal row supplies a
  feasible support, its conic dual objective supplies the support upper bound,
  and the ordinary CGLP supplies the globally valid aggregate row.
- A new deterministic separator rejects any selector fallback, recovery row,
  penalty tuning, fractional challenger, missing leaf certificate, failed
  stationarity/cone/weak-duality/CGLP audit, or excessive optimality gap. It
  never calls `tap_vectors`. Forty relevant solver-backed regression tests
  pass in `81.543 s`.
- The mandatory case5 strength ablation gives
  `S_old=15004.029880406415` and
  `[S*_L,S*_U]=[15004.029880406415,15004.030030415826]`.
  Its certified lift interval is only `[0,0.000150009411]`; the master
  envelope does not decrease. This is explicitly
  `PASS_CERTIFICATE_ONLY_NO_MATERIAL_CUT_LIFT`: the old production row is
  already family-optimal to numerical tolerance.
- The case30 protocol freezes
  `E=6065.593761424793`, `T=6397.165880054511`,
  `L_sp=6758.672137374275`, the consumed `12.25%` factor fingerprints,
  no FORMAL holdout read, and the rule that strength increases only if
  `S*_L>E`. It also requires separate production support `S_old`, family
  interval, lift interval, master-lift interval, residuals, global validity,
  and expressivity/separation loss intervals.
- The historical fractional-only result and checkpoint do not serialize the
  exact iteration-20 inherited leaf bounds, cycle rows, local pOBBT rows,
  feasibility rows, and production leaf cuts. Re-running the already completed
  fixed-`y` Kocuk solve to reconstruct them is explicitly forbidden. Missing
  the exact snapshot yields only
  `PARTIAL_NUMERICAL_BLOCKER_MISSING_INHERITED_PARTITION`, never a theory
  conclusion.
- Encoding changes remain behind the certified-insufficiency decision gate.
  One-hot and complete cumulative/unary encodings are linearly invertible for
  one PST; scalar or logarithmic-bit affine rows are a subfamily of one-hot
  affine rows. A 13-by-13 joint selector is a forbidden 169-combination
  materialization. Only a nonenumerative, globally valid physics-aware
  interacting/cycle-aggregate cut with strict separation from the additive
  one-hot family would be eligible after `S*_U<T` is certified.

## 2026-07-24 Case30 Optimal-Separation Input Gate Result

- The hash-locked DEVELOPMENT input gate verifies the historical iteration-20
  facts exactly: challenger `(5,-3)`, current master envelope
  `6065.593761424793`, and fixed-`y` spatial lower bound
  `6758.672137374275`.
- Six explicit historical candidates were audited: the fractional-only result
  and checkpoint, dual-recipient V7 result and checkpoint, and later-round
  trace result and checkpoint. All exist and are SHA-256 recorded. None
  contains a complete leaf record with `leaf_id`, `partition_bounds`,
  production cut, and the local rows needed to rebuild the inherited CGLP.
  The complete persisted partition-record count is zero.
- The gate therefore returns
  `PARTIAL_NUMERICAL_BLOCKER_MISSING_INHERITED_PARTITION`. It launches no leaf
  conic solve, no CGLP, no fixed-`y` Kocuk reconstruction, no B2 diagnostic,
  and no new case. `S_old`, `S*_L`, `S*_U`, both lift intervals, all case30
  residuals, and the strength-increase flag remain null.
- This is a state-retention blocker, not evidence that the family is weak or
  strong. Neither `S*>=T` nor `S*<T` is claimed, and the encoding/new-family
  branch remains closed. Result SHA-256 is
  `cb207171...04bc7f02`.

## 2026-07-24 Existing Phase-Shift Identity Claim Correction

- The physical angle aggregate is not a missing variable or a new
  strengthening candidate. `literature/phase_shifter_DistFlow.md` lines
  52--62 have defined the tap-specific one-hot phase-angle sum since commit
  `87ef9c6`, together with the typical `[-15 deg,15 deg]` range and
  `2.5 deg` resolution.
- The current code implements the same identity. `PSTDevice.shift_deg(k)`
  returns `k*step_deg`; `_pst_branch_flows` builds each local tap flow using
  the corresponding fixed-angle branch admittance; `_local_copy_links` and
  the aggregate equations sum those local copies under the selector. Thus at
  a pure point the implemented physics already has
  `delta_p = Delta_p sum_k k y_p,k`.
- Introducing a separately named `delta_p` and the same affine equality would
  only rename an existing affine image. A linear row
  `a_p + b_p delta_p` maps to
  `beta_p,k = a_p + b_p Delta_p k`, a structured subfamily of the general
  one-hot affine rows. It cannot strengthen the current master or LP
  relaxation by itself and must not be reported as a new cut mechanism.
- The frozen optimal-separation protocol and its input-gate result are not
  rewritten. A hash-locked, zero-computation amendment records this claim
  correction; the `S_old` versus certified `S*` ablation, thresholds, missing
  partition blocker, and all solver decisions remain unchanged.
- Only after a certified `S*_U<T` may a genuinely new theory branch be
  considered: a proved sin/cos or branch-flow envelope strictly tighter than
  the existing local-tap perspective relaxation, or a nonenumerative
  cross-PST/cycle interaction lift. The forbidden 13-by-13 joint selector and
  all 169 combinations remain excluded.

## 2026-07-24 Case30 Exact-Partition Git-Object Recovery Audit

- A final read-only recovery pass searched all 575 commits reachable from all
  refs, 20 local branches, one remote-tracking branch, the empty stash, and
  the sole worktree. No historical `case30_13tap` JSON contains persisted
  partition bounds or a complete leaf record.
- Six case30 JSON objects elsewhere in reachable history do contain complete
  leaf records. All six are from the unrelated congestion-stress campaign:
  PST branches `[0,17]`, scenario fingerprint `0cb03171...`, and taps limited
  to `{-1,0,1}`. They cannot substitute for the frozen `[0,5]`, 13-position,
  `(5,-3)` iteration-20 partition with fingerprint `2a5f702b...`.
- `git fsck --full --unreachable --no-reflogs` exposed 195 unreachable blobs.
  Only one contains the text `partition_bounds`; it is an earlier
  protocol-shaped object listing required fields, not leaf records. No
  unreachable JSON combines complete partition data with PST branches
  `[0,5]`.
- The independent hash-locked recovery artifact therefore records
  `PARTIAL_NUMERICAL_BLOCKER_CONFIRMED_AFTER_GIT_OBJECT_RECOVERY_AUDIT`.
  `S_old`, `S*_L`, `S*_U`, and cut-strength classification remain undefined.
  No solver, fixed-`y` reconstruction, CGLP, B2, new case, or tap product was
  launched. The only authorized continuation remains loading and
  identity-checking an already-existing externally supplied exact snapshot.

## 2026-07-24 Case30 Independent B2 Global-LB Diagnostic Freeze

- With exact-partition recovery exhausted, the preregistered second-priority
  question is now executable without repeating either completed fixed-`y`
  Kocuk solve: can the existing factorized B2 relaxation prove
  `LB >= 6397.165880054511` on the already consumed `12.25%` DEVELOPMENT
  factor?
- This fills only the unvisited-tap/base-selector evidence gap. It cannot
  replace the frozen challenger calculation, so it produces no `S_old`,
  `S*_L`, `S*_U`, expressivity loss, separation loss, or conclusion about the
  inherited leaf-dual/CGLP family.
- The physical and discrete inputs are unchanged: public case30, PST branches
  `(0,5)`, zero tap cost, 13 positions `-6,...,6`, and `2.5 deg` per position.
  B2 uses two independent one-hot blocks with 26 binaries. It records the
  analytical cardinality 169 but neither materializes the Cartesian tap list
  nor invokes B1.
- The computation is worth one bounded run because either endpoint is
  decisive. A final global best bound at least the threshold establishes that
  the base factorized relaxation can support the 5% target; any feasible B2
  relaxation incumbent below the threshold proves that B2's own optimum lies
  below it. An interval still straddling the threshold is `PARTIAL`, with no
  retry, retune, or adaptive search.
- The hash-locked budget is 10,800 seconds total: `1800 s` pOBBT,
  `8400 s` MISOCP, `300 s` optional AC recovery, `300 s` overhead, four
  threads, and relative MIP gap `1e-4`. The registered Gurobi `BestBdStop` is
  `6397.166880054511`, allowing an exact early stop after the LB question is
  answered. Native solver logs and 30-second checkpoints persist LB, incumbent,
  gap, nodes, stage, and certificate state.
- The information firewall excludes every M result/checkpoint/tap/cut/oracle/
  LB/UB/state, old UB cutoff, warm start, TRAIN truth, exhaustive tap audit,
  and the unused `14.70%` holdout. The runner reconstructs the consumed factor
  from its sanitized source protocol and verifies factor and scenario
  fingerprints before solving.
- A bound-only PASS is deliberately supported: if `BestBdStop` fires before
  the first incumbent, the final Gurobi best bound is archived, while
  benchmark and AC fields remain null and the row is explicitly not a
  complete comparator. A case5 solver-backed trigger smoke reproduced this
  path with final bound `14941.4176891` and no incumbent; a normal case5 smoke
  retained the existing B2 result and generated a parser-compatible log.
- The parser, protocol, firewall, solver-option threading, factorized-model,
  and publication-benchmark regressions pass `66/66` tests. Two legacy
  direct-disjunction assertions were made invariant to numerically tied tap
  representatives by checking the selected tap's fixed-root LB rather than
  an arbitrary exact tap identity; no solver model, objective, constraint, or
  stopping rule changed.
- Protocol:
  `experiments/case30_13tap_b2_global_lb_diagnostic_preregistration.json`,
  SHA-256 `a5f577f3...112c5b4`. It is frozen before the heavy solve and grants
  no authority for a new cut family, new case, FORMAL holdout, case closure,
  or project completion.

## 2026-07-24 Case30 Independent B2 Global-LB Result

- The first direct launch with only `PYTHONPATH=src` failed before import and
  produced no artifact. The corrected restricted-sandbox launch then failed
  in `0.002 s` with multiprocessing `EPERM`, before pOBBT, model construction,
  or Gurobi. Its null-bound JSON/checkpoint/hash are retained under the
  `prelaunch_sandbox_attempt1` name rather than overwritten or presented as a
  scientific run.
- The identical frozen command then ran outside the restricted sandbox
  without changing any input or budget. It completed in `453.375 s` with no
  runtime error. The native MISOCP used four threads, 26 binary selectors, 123
  quadratic constraints, and no MIP start; it explored 492 nodes in `30.06 s`
  and stopped by `USER_OBJ_LIMIT`.
- The final B2 relaxation interval is
  `[6431.118356809845,6624.412570414]`. Its lower endpoint exceeds the frozen
  five-percent target `6397.165880054511` by `33.952476755334`, so the exact
  registered decision is `PASS_B2_GLOBAL_LB_AT_LEAST_TARGET`. All factor,
  scenario, 26-selector, non-Cartesian, final-summary, and runtime-state
  identity checks pass.
- The run injects 4,428 parametric-OBBT rows and records analytical tap
  cardinality 169 without materializing any tap-pair list. After the firewall
  closes, comparison to the archived M envelope gives
  `6431.118356809845-6065.593761424793=365.524595385052`. Hence B2's base
  global layer can support the target although the current M envelope cannot.
  This does not decide inherited-family expressivity versus separation loss
  because `S*` remains unavailable.
- The full comparator is still `PARTIAL`. B2 selects `(2,-2)` and its original
  AC recovery is physical—objective `7814.576653761906`, balance residual
  `6.316997e-13` MVA, zero limit violation—but the physical LB/UB gap is
  `17.703560%`. Neither a valid AC point nor a threshold LB is a strict B2,
  Luo, Kocuk--Luo, spatial-certificate, or case closure.
- The native log is preserved with two numerical warnings: matrix
  coefficients span `1e-13` to `8e3`, and the best incumbent has maximum
  constraint violation `6.7893e-05` versus requested feasibility tolerance
  `1e-8`. Gurobi's final best bound supplies the frozen automatic PASS, while
  the incumbent warning does not become a hidden success. A single
  predeclared same-model `NumericFocus=3` robustness repeat is the next
  campaign item; no parameter search or changed mathematics is authorized.
- Raw result/log/checkpoint SHA-256 values are
  `bb5643f2...29a9f9`, `4bf5a740...ac585`, and
  `d69d32a2...f4c39f`. The adjudication is
  `PASS_REGISTERED_B2_THRESHOLD__PARTIAL_FULL_COMPARATOR__NUMERICAL_ROBUSTNESS_AUDIT_REQUIRED`,
  SHA-256 `9250ac28...aa6576`. Case/project completion remain false.

## 2026-07-24 Case30 B2 One-Shot Numerical-Robustness Freeze

- The next campaign item changes no mathematical object. An optional
  `NumericFocus` argument is threaded to Gurobi and omitted by default; the
  frozen repeat sets it exactly once to `3`, the documented numerical-effort
  setting motivated by the reproduced coefficient-range and incumbent
  violation warnings.
- The success conjunction is stronger than the first automatic gate:
  `LB>=6397.165880054511`, final native summary, logged `NumericFocus=3`,
  identical model fingerprint `0x8551307b`, no fatal numerical marker, and,
  when an incumbent exists, maximum logged constraint violation at most
  `1e-6`. A failure of any numerical gate is `PARTIAL`, not a retuning
  invitation.
- Network, consumed `12.25%` factor, `(0,5)` placement, two 13-position
  one-hot blocks, `2.5 deg` step, zero tap cost, pOBBT, 26 selectors, target,
  `BestBdStop`, `1800/8400/300 s` stage budgets, four threads, and all
  non-Cartesian checks remain identical. Runtime cannot open the first B2
  result/log/tap/bound, any M state, or the `14.70%` holdout; it receives no
  warm start or old cutoff.
- A real case5 B2 smoke accepts `NumericFocus=3` and records native model
  fingerprint `0xbd7c9d5d`, final summary, no fatal numerical marker, and no
  constraint-violation warning. Its LB is `14999.714960158924`; the smoke is
  compatibility evidence only.
- All 72 relevant protocol/parser/factorized-model/publication regressions
  pass. The consumed first protocol still checks its historical hashes and
  allows only the two explicit post-result production-file drifts needed for
  the optional numeric parameter; its original protocol and result are not
  rewritten.
- Frozen protocol:
  `experiments/case30_13tap_b2_numeric_robustness_preregistration.json`,
  SHA-256 `8e685110...5567ae9`. It authorizes one solve and explicitly forbids
  another solver-setting arm, new case, new cut family, FORMAL execution, or
  any case/project completion claim.

## 2026-07-24 Case30 B2 Numerical-Robustness Result

- The one authorized repeat finishes in `142.269 s` with no runtime error.
  It reconstructs 4,428 pOBBT rows and the identical 5,828-row, 706-column,
  26-binary, 123-QC model fingerprint `0x8551307b`; no tap-pair product or MIP
  start is present.
- Gurobi logs `NumericFocus 3`, explores 385 nodes in `7.43 s`, and stops by
  the same registered `BestBdStop`. Its final interval is
  `[6601.649489201996,8671.503937462]`, placing the LB
  `204.483609147485` above target. There is no fatal numerical marker and no
  maximum-constraint-violation warning, so every numerical and identity gate
  passes: `PASS_B2_NUMERICAL_ROBUSTNESS_AT_LEAST_TARGET`.
- The first and repeat LBs differ because both terminate as soon as the
  scientific threshold is crossed. Their minimum corroborated LB is
  `6431.118356809845`, still `33.952476755334` above target. Same model
  fingerprint, pOBBT-row count, selector count, factor hash, and scenario
  fingerprint rule out a mathematical-formulation change.
- The repeat selects relaxation tap `(-6,-6)`, but original AC recovery
  returns no finite UB, balance residual, or limit audit. This is not a
  physically useful far-tap result. The complete B2 comparator remains
  `PARTIAL`, and neither the first `(2,-2)` AC-feasible row with `17.70%` gap
  nor this failed far-tap recovery closes B2 or supports a PST-benefit claim.
- The diagnostic classification is now
  `B2_BASE_LAYER_SUFFICIENT_FOR_THRESHOLD__INHERITED_CUT_FAMILY_LAYER_UNRESOLVED`.
  B2 clears `T` while the current M envelope does not, but `S_old`,
  `[S*_L,S*_U]`, expressivity loss, and implementation/separation loss remain
  null because the exact inherited partition was never persisted.
- Raw result/log/checkpoint SHA-256 values are
  `ee707655...bf543`, `8ead06cd...e00d1`, and
  `63844cc8...04fbf`. The combined adjudication is
  `PASS_B2_THRESHOLD_NUMERICALLY_CORROBORATED__PARTIAL_FULL_B2_COMPARATOR__S_STAR_BLOCKED`,
  SHA-256 `1c45b574...faef1e`.
- The registered queue is exhausted without violating a gate: no second
  solver-setting arm, adaptive pair reference, new-case recomputation before
  `S*`, new cut family, or FORMAL holdout is authorized. The under-12-hour
  exception is therefore invoked on reproduced evidence, not convenience:
  both allowed B2 questions terminated by success, while the higher-priority
  `S*` calculation remains blocked by a repository-wide audited missing
  iteration-20 partition snapshot.

## 2026-07-24 Case30 13-Position Campaign Manifest V6

- Manifest V6 supersedes V5 without changing an older protocol, result,
  firewall, release decision, or claim. It hash-locks the three theory
  sources, phase-identity correction, case5 `S_old`/`S*` ablation, case30
  missing-partition gate and Git-object recovery audit, both B2 protocols and
  raw results/logs/checkpoints, both adjudications, 72-test record, and nine
  Git commits.
- Final diagnostic state:
  `PARTIAL_S_STAR_INPUT_BLOCKER__PASS_B2_THRESHOLD_NUMERICALLY_CORROBORATED__NOT_CASE_CLOSURE`.
  The B2 base layer is not below the 5% target, but inherited-family
  expressivity versus implementation/separation loss remains undecidable.
- The only eligible next input is an already-existing exact iteration-20
  partition snapshot matching public case30, branches `(0,5)`, scenario
  fingerprint `2a5f702b...`, and challenger `(5,-3)`, with complete node and
  production dual/CGLP state. It may be identity-checked and passed to the
  frozen separator; it may not be recreated by rerunning completed fixed-`y`
  work.
- The final joint suite passes `73/73`: 72 protocol/parser/model/publication
  regressions plus the manifest hash-and-claim integrity test.
- The queue contains no executable high-value task consistent with all
  current gates. A second numeric arm, adaptive pair reference, case
  recomputation before `S*`, new encoding, 169-selector lift, unproved
  interaction cut, and FORMAL holdout are all forbidden or paused.
- The campaign therefore uses the preregistered under-12-hour exception on a
  reproduced true blocker after two solver-backed success stops, not after a
  smoke test and not to avoid an active process. No heavy solver process is
  running; no low-value compute is started to fill time.
- Manifest:
  `results/experiments/case30_13tap_campaign_manifest_v6.json`, SHA-256
  `2d627a35...90ba73`. Formal case closure and project completion remain
  false.

## 2026-07-24 Case30 Common-Core \(S^\star\) Bracketing Freeze

- The exact inherited partition and production CGLP row remain absent, so
  `S_old` still cannot be reconstructed and the completed fixed-`y` Kocuk
  solve remains forbidden. A read-only follow-up also confirms that the
  historical summary omitted the hard-versus-complete fallback counters;
  therefore the exploratory hard-common-core value cannot be promoted as
  historical-family evidence.
- A partition-independent alternative is now proved. Remove all pOBBT,
  box-dependent EC/AT, and cycle rows from the root parameterized perspective
  model while retaining the unchanged \(10^6\) complete-recourse penalty and
  all base physical/link rows. Every active inherited hard or complete leaf
  is a tightening of this common core at the pure challenger. Combined with
  the product-simplex extreme-point CGLP identity, any certified common-core
  support is a lower bound on `S*`. The archived fixed-`y` spatial minimum
  `L_sp=6758.672137374275` is the corresponding upper bound.
- This uses optimal-value dominance, not zero-extension of a root dual.
  A generic nested-box audit found that recomputed child AT rows do not imply
  the root AT row (observed violation up to about `0.00416`), so AT remains
  excluded. Newly regenerated pOBBT rows also remain excluded because they
  are not the missing historical rows.
- The implementation exposes diagnostic EC/AT switches on complete-recourse
  and reference-selection construction only; both default to `True`, leaving
  production behavior unchanged. Case5 tests verify that the EC/AT-free
  common core lower-bounds every hard/complete leaf and the already certified
  exact separator. A reference-first test verifies the new switch reaches the
  canonical conic selector with no fallback/recovery.
- The exploratory compatibility preflight is disclosed in the protocol. Its
  explicit selected support is `6386.134006773299`, common-core upper bound
  `6386.140549307577`, scaled stationarity residual
  `1.26615e-11`, and scaled cone residual `1.44910e-9`; it uses no fallback or
  recovery. This is above the current envelope by `320.540245348506` but
  below target by `11.031873281212`, so it does not authorize integration.
- The archived run is preregistered as a transparent reproducibility repeat
  with a 300-second cap, no retry, no pOBBT regeneration, no fixed-`y`
  reconstruction, no CGLP without the exact partition, no tap Cartesian
  product, no new case, and no theory-family change. If the certified
  interval still straddles `T=6397.165880054511`, the mandatory result is
  `PARTIAL_NUMERICAL_BLOCKER_S_STAR_INTERVAL_STRADDLES_TARGET`.
- Ten targeted protocol/model/leaf tests pass. One test command initially
  named a nonexistent test method and raised `AttributeError` before that
  test executed; the invocation was corrected to the existing exact
  separator test, which passed. No solver/model failure was retried or
  hidden.
- Frozen protocol:
  `experiments/case30_common_core_sstar_bracketing_preregistration.json`,
  SHA-256 `e0be0530...c7922eb`. Case and project completion remain false.

## 2026-07-24 Case30 Common-Core \(S^\star\) Bracketing Result

- The single frozen reproducibility run finishes in `0.758 s`; no retry or
  parameter change occurs. It launches one common complete-recourse SOCP and
  one reference-first conic dual selection. It launches no fixed-`y` Kocuk
  solve, inherited-partition reconstruction, ordinary inherited CGLP, B2,
  new case, or tap Cartesian product.
- Every identity and residual gate passes. The selected all-\(y\) row has
  certified support `6386.134006773299`, reference-first upper bound
  `6386.140549307577`, scaled stationarity/cone residuals
  `1.2661478e-11/1.4490991e-9`, zero weak-duality and row-value residual, and
  no fallback/recovery. The baseline conic primal/dual gap is
  `6.16837e-08`.
- The common complete-recourse solution records artificial slack
  `0.0013939064522720073` under the unchanged `1e6` penalty. This is not
  hidden and is not called an original-AC feasible point; it is exactly the
  preregistered weaker lower-bound model that covers both possible hard and
  complete historical active-leaf rows.
- The certified pointwise bracket is
  `[S*_L,S*_U]=[6386.134006773299,6758.672137374275]`. It proves at least
  `320.540245348506` support headroom above the current master envelope
  `E=6065.593761424793`, but remains `11.031873281212` below the target at
  its lower endpoint. The interval width is `372.538130600976`
  (`5.5120%`) and straddles `T=6397.165880054511`.
- `S_old` and the lift interval versus the old production partition CGLP
  remain explicitly null. The pointwise max-with-row envelope is
  nondecreasing, but no master reoptimization or Luo integration is run.
  Therefore the result is family-strength headroom, not an implemented cut
  enhancement and not the required complete `S_old` versus exact `S*`
  ablation.
- Expressivity loss lies in `[0,372.538130600976]`; implementation/separation
  loss relative to `E` lies in
  `[320.540245348506,693.078375949482]`. Neither endpoint classification is
  decisive: current-family sufficiency and structural insufficiency both
  remain unproved.
- The exact status is
  `PARTIAL_NUMERICAL_BLOCKER_S_STAR_INTERVAL_STRADDLES_TARGET`. This does not
  authorize optimal-separator integration, a new cut family, a new encoding,
  adaptive pair references, new-case computation, FORMAL work, case closure,
  or project completion.
- Raw result/checkpoint SHA-256 values are
  `cd2a43aa...e3a83a5` and `f9bf4e83...add2c1`. The only exact unblocker
  remains an already-existing inherited partition snapshot that also recovers
  `S_old`; no reconstruction solve is allowed.
- The complete relevant regression set contains 66 tests. Sixty-four pass in
  the first restricted-sandbox run. The parallel OBBT test alone hits macOS
  `SC_SEM_NSEMS_MAX` `EPERM` before creating its process pool and passes when
  rerun unchanged outside the restricted sandbox. The phase-identity artifact
  test initially compared its frozen 80f54ce-era code hash against the new
  diagnostic-only source hash; it now verifies the immutable historical Git
  blob and the continued presence of the current phase-shift symbols, then
  passes. Thus the final relevant record is `66/66`; neither event is a
  solver/model retry or a rewritten historical artifact.

## 2026-07-24 Case30 Campaign Manifest V7

- V7 inherits the complete V6 protocol, evidence, information firewall, and
  claim boundary without alteration. It adds only the archived common-core
  \(S^\star\) bracket and its decision gate. V6 remains immutable.
- The exact V7 status is
  `PARTIAL_S_STAR_CERTIFIED_BRACKET_STRADDLES_TARGET__S_OLD_MISSING__PASS_B2_THRESHOLD_NUMERICALLY_CORROBORATED__NOT_CASE_CLOSURE`.
- The frozen quantities are
  `S_old=null`,
  `[S*_L,S*_U]=[6386.134006773299,6758.672137374275]`,
  `S*_L-E=320.540245348506`, and
  `T-S*_L=11.031873281212`. Hence family-support headroom above the current
  envelope is certified, but the interval crosses the 5% target and the
  production old-versus-optimal lift remains unknown.
- The result does not authorize integration, a new cut family, adaptive pair
  references, new encoding work, new-case recomputation, or FORMAL access.
  It also does not support either `family sufficient` or `family
  structurally insufficient`.
- The only eligible next input is an already-existing exact iteration-20
  inherited-partition snapshot with leaf bounds/identifiers, local rows,
  production dual/CGLP rows and certificates, and hard-versus-complete
  recourse metadata. Repeating the completed fixed-\(y\) Kocuk work to
  reconstruct it remains forbidden. If no such snapshot exists, the campaign
  remains PARTIAL.
- The high-value registered queue is otherwise exhausted. The less-than-12h
  stop uses the preregistered true-blocker exception; no open-ended tuning,
  scenario search, or compute burn was launched to fill time, and this is not
  a completion claim.
- Manifest:
  `results/experiments/case30_13tap_campaign_manifest_v7.json`, SHA-256
  `e3060a6830c7f0cf23850b83d712f56f3c059bed8d36718c9fe367557935aa22`.
  Its integrity test raises the final relevant verification record from
  `66/66` to `67/67`. A process audit found no relevant heavy solver running
  at freeze.

## 2026-07-28 Revised Case14 Zero-Infeasible Scope

- The new case14 physical case is no longer required to be feasible at zero
  tap. Exact zero-tap `INFEASIBLE` is an admissible physical outcome; timeout,
  missing incumbent, or worker failure is not accepted as an infeasibility
  certificate. PST direct tap cost remains zero.
- This relaxation had already been explored under common P/Q load factors.
  Those runs showed that the Q/V boundary generally removes both zero and
  nonzero AC feasibility before the intended active-congestion restoration
  mechanism becomes usable. Repeating the same factor family is therefore not
  authorized by the new scope.
- The next preregistered case-design funnel isolates active-power congestion:
  active demand follows the frozen total-preserving transfers, while reactive
  multipliers use `1 + eta * (mP - 1)` for predeclared elasticities
  `eta in {0.75, 0.5}`. This changes case data only; lines, costs, limits,
  topology, AC/PST equations, Kocuk, Luo, cuts, and solver ownership remain
  unchanged.
- Four all-cycle placements, 630 active profiles, and at most 2,520 DC LPs
  are registered. Only two DC-restoration candidates per placement receive
  original-AC checks, for at most 64 AC calls. The `13^4 = 28561` tap product
  is metadata and is not expanded.
- GO requires exact zero infeasibility, a physical far tap of at least ten
  degrees, at least one physical inward tap, at least 85% far branch loading,
  and at least 2% far-over-best-inward cost advantage. This replaces the
  undefined zero-relative benefit test with a feasible-alternative comparison.
  GO authorizes one unchanged Clarabel order-two root only; M, B2, formal
  scenarios, and finalization remain closed.
- The protocol regression passes `4/4`. Preregistration and runner are
  `experiments/case14_13tap_zero_infeasible_active_p_funnel_preregistration.json`
  and
  `experiments/run_case14_13tap_zero_infeasible_active_p_funnel.py`.

## 2026-07-28 Case14 Active-P Funnel Result

- The frozen funnel completes 630 active profiles, finds 15 rounded DC
  restoration rows, retains eight candidates across four cycle placements,
  and finishes all 64 original-AC calls in `81.31 s`. There are zero worker
  failures and no Cartesian tap expansion.
- The result is `NO_GO`. At both preregistered reactive elasticities
  `eta=0.75` and `eta=0.5`, every zero, inward, and far point terminates
  exactly `INFEASIBLE`. The lowest retained active multiplier ratio is
  `7.1692`; every retained row occurs at total active-load scale `1.30`.
- Therefore halving the reactive response is not enough to expose overlap
  between the DC PST-restoration region and original-AC feasibility. No
  order-two root, M, B2, formal scenario, or finalizer is released.
- Result SHA-256 is `8a52a30d...81366a`. One cheap endpoint bracket remains
  scientifically interpretable: reuse the eight frozen candidates at
  `eta in {0.25, 0.0}` to distinguish an active-only mechanism from complete
  absence of AC restoration. It requires no new DC search and must be
  preregistered separately before execution.
- That endpoint bracket is now frozen. It reuses exactly the eight immutable
  profiles, placements, and far taps, executes at most 64 AC calls, and keeps
  the same inward-width, loading, and 2% far-over-inward gates. It cannot
  invoke DC search, M, B2, formal scenarios, or Cartesian tap construction.
- The endpoint result is also `NO_GO`: all 64 calls finish in `69.95 s` with
  zero worker failures, but zero, both inward taps, and far are exactly
  `INFEASIBLE` for all eight profiles at both `eta=0.25` and `eta=0`.
  Therefore reactive growth is not the remaining obstruction at active scale
  `1.30`; even fixed base reactive demand does not restore original AC.
- Result SHA-256 is `b38c7bff...3a3248`. The only remaining targeted question
  for these immutable directions is the paired original-AC threshold along
  active scale: whether the far tap becomes feasible at a higher active scale
  than zero. A frozen scale ladder can answer this without new profile or tap
  search; no unchanged-scale retry is justified.
- The paired ladder is now preregistered at active scales `0.90` through
  `1.25` in steps of `0.05`, with original reactive demand fixed. Stage 1 uses
  at most 128 zero/far AC calls; only a same-scale zero-infeasible/far-physical
  row opens two inward calls, for at most 16 more. The known all-infeasible
  scale `1.30` is not repeated.
- The ladder returns `NO_GO` after all 128 stage-1 calls in `192.62 s`, with
  zero worker failures and no stage-2 calls. For every frozen direction, zero
  is physical through active scale `1.00`. The far tap is physical only
  through `0.95` in the best directions and is already infeasible at `1.00`.
  At scales `1.05` and above, both are infeasible.
- The threshold ordering is therefore opposite to the required restoration
  mechanism: `s_max_far <= 0.95 < 1.00 = s_max_zero`. Allowing zero
  infeasibility does not rescue these case14 active-pressure profiles because
  the registered far PST shifts lose AC feasibility before zero does.
- Result SHA-256 is `ed46245c...fc52f6`. The active-pressure family is frozen
  `PARTIAL / NOT COMPLETE`; no order-two root, M, B2, formal scenario, or
  finalizer is authorized. Further scaling, reactive interpolation, or reuse
  of these taps would repeat a closed mechanism.

## 2026-07-28 Case14 Original-AC Direction Preregistration

- The scale ladder closes the DC-derived tap vectors, not every possible PST
  direction on the selected physical profile. The next and final targeted
  case14 screen therefore derives tap direction from original AC rather than
  adding another load family.
- The lowest-ratio frozen active profile is selected before new AC outcomes.
  Original reactive demand is fixed. Three zero-tap points refine the boundary
  inside `(1.00,1.05)`; the smallest exact-infeasible registered scale becomes
  the immutable stress point.
- Each of the 19 cycle branches receives `-1` and `+1` tap probes at the
  feasible scale `1.00` and the selected stress scale: 76 finite-difference
  AC calls. A frozen ranking selects four distinct branches/signs. The only
  combined vectors are cumulative widths `1..4` and amplitudes `1..6`, adding
  24 calls. Together with the three boundary calls, the total is at most 103;
  `13^4` is never constructed.
- GO retains the existing physical-width standard: exact zero infeasibility,
  a physical vector with at least one 10-degree tap, a physical same-width
  inward point, at least 85% branch loading, and 2% cost dominance over the
  best inward point. Exactly one unchanged Clarabel order-two root is released
  only after GO. M, B2, and formal scenarios remain closed.

## 2026-07-28 Case14 Original-AC Direction Result

- The zero boundary is physical at active scales `1.0125` and `1.0250` and
  exactly infeasible at `1.0375`; the latter is therefore the frozen stress
  point. All 76 cycle-branch/sign finite-difference calls and all 24 cumulative
  combinations finish with zero worker failures.
- No `+/-1` direction is physical at the stress point. The reference ranking
  selects branches `(9,6,7,14)` with signs `(1,1,-1,-1)`, but every cumulative
  width/amplitude vector is also exactly infeasible at `1.0375`. The result is
  `NO_GO`; no order-two root or decomposition run is opened.
- This closes the coarse stress point but leaves one sharply defined interval:
  zero loses feasibility inside `(1.0250,1.0375]`. A final fixed-candidate
  ladder over that interval can compare the zero and 24 already selected
  combination thresholds without any new placement, sign, load, or tap search.
- Result SHA-256 is `386c9a17...943588`. Status remains
  `PARTIAL / NOT COMPLETE`.
- That final ladder is now preregistered at scales
  `(1.0275,1.0300,1.0325,1.0350)`. Each scale evaluates zero and the exact 24
  frozen cumulative vectors, for 100 AC calls total. The same far/inward,
  loading, and 2% dominance gate applies; `NO_GO` freezes this case14 family.

## 2026-07-28 Case14 AC Threshold Result And Freeze

- All 100 registered calls finish in `79.87 s` with zero worker failures.
  Zero remains physical at `1.0275` and `1.0300`, then is exactly infeasible
  at `1.0325` and `1.0350`.
- At the two zero-feasible scales, only the one-branch, one-step vector is
  physical; it is neither a 10-degree far tap nor economically separated.
  At both zero-infeasible scales, all 24 fixed vectors are exactly infeasible.
  No restoration row and no inward stage exist.
- The final threshold evidence therefore closes the active-pressure and
  original-AC-direction family: every registered far vector loses feasibility
  no later than zero. Allowing zero-tap infeasibility does not create a usable
  case14 restoration example under this unchanged network and cost data.
- Result SHA-256 is `17983c5f...c9a3e3`. Status is
  `PARTIAL / NOT COMPLETE`; strict order two, M, B2, formal scenarios, and
  finalization were correctly not run. Further case14 load scaling, reactive
  interpolation, or tap-direction sampling is not authorized.

## 2026-07-28 Case5 Four-PST 13-Position Preregistration

- The case14 route is physically closed, so the next experiment changes
  network rather than tuning the failed profile. Case5 is selected because its
  complete three-position B1 prescreen already shows a four-PST nonzero
  direction with roughly 14.5% zero-to-best cost reduction, while the network
  has only five buses, six cycle branches, and a transparent cheap-generation
  transfer mechanism.
- The realistic case keeps original case5 loads, lines, generation, costs, and
  topology. Four zero-cost PSTs occupy previously frozen cycle branches
  `(5,2,0,1)`, each with 13 positions, `2.5` degrees per step, and range
  `+/-15` degrees.
- Five directions are frozen from the earlier unresolved B1 winner set and
  its two active components. Amplitudes `1..6` plus zero require only 31
  original-AC calls; the `13^4=28561` domain is not constructed.
- GO requires a physical 10-degree far tap, at least 5% improvement over
  physical zero, at least 2% advantage over a physical same-direction inward
  point, 80% branch loading, and 20 MVA loop-flow redistribution. Only GO
  releases one unchanged Clarabel order-two root compatibility solve.

## 2026-07-28 Case5 Four-PST Physical Funnel Result

- All 31 preregistered original-AC calls finish in `1.63 s` with zero worker
  failures and without constructing the `13^4` tap product. Zero is physical
  with objective `17551.8909`.
- Case5 has a real PST mechanism, but it is concentrated at small phase
  shifts. Tap `(-1,0,0,0)` gives the best screened objective `15008.9170`,
  a `14.49%` improvement at only `2.5` degrees. Tap `(0,0,-2,0)` still
  improves zero by `13.22%` at `5` degrees. Every registered vector containing
  a `10`-degree tap is either nonphysical or improves zero by less than the
  frozen `5%` gate, and every such vector loses to its inward comparator.
- The frozen result is therefore `NO_GO / PARTIAL`, not a realistic-range
  closure result. No order-two root, M, B2, formal scenario, or finalizer is
  released. Artifact SHA-256 is
  `4d0f718d333163b68e87770ee9c5eba6f2c470ade8fba08c2abda3c74984b574`.
- The archived field `maximum_absolute_flow_change_mva` is a two-element
  branch-end tuple rather than the intended scalar maximum. This is a
  diagnostic serialization defect in the frozen runner. It cannot affect the
  `NO_GO`: every amplitude `>=4` row already fails physicality or the
  zero-improvement gate before the short-circuited flow-change comparison.
  The artifact is retained unchanged; any future protocol must use a new
  runner version rather than rewriting this result.
- Four PSTs on a five-bus network span only two independent cycle coordinates.
  The three inherited one-step winners are physically equivalent up to this
  redundancy. The next cheap screen must therefore rank cycle signatures and
  require that the minimum-infinity-norm tap representation itself reaches
  four steps. Merely selecting a redundant vector with one large coordinate
  would manufacture a nominal far tap without a far physical phase shift.

## 2026-07-28 Case5 Canonical Far-Signature DC Preregistration

- The next screen works on the exact two-dimensional quotient
  `s=Ck`, not on the `13^4` tap product. Analytic elimination of two tap
  coordinates yields 769 feasible cycle signatures: 205 have canonical
  distance below four and 564 require at least one four-step tap in every
  equivalent representation.
- A direct persistent Gurobi DC model evaluates a frozen 150-profile load
  grid. Total load scales are `0.8..1.2`; every original load bus remains
  strictly positive while bus-4 share and the bus-2/bus-3 split vary. Lines,
  topology, generator limits, costs, and zero PST cost remain unchanged.
- A profile passes only if its best canonical-far signature improves feasible
  zero by at least 5%, beats the best canonical-near signature by at least
  2%, and reaches 80% branch loading. This is deliberately stronger than
  finding one attractive far vector: it proves that coordinate redundancy
  cannot explain the far result.
- The maximum workload is `150*769=115350` reused five-bus LP solves, with
  four workers. It is a cheap TRAIN case-design filter, not B1 truth and not
  a master oracle. GO authorizes only a separately preregistered original-AC
  check; NO_GO closes this case5 load family without spending an order-two or
  decomposition budget.

## 2026-07-28 Case5 Canonical Far-Signature DC Result

- The full frozen quotient screen completes `115350` direct Gurobi LP solves
  in `4.51 s`. All 150 profiles and all 769 signatures are accounted for;
  the tap Cartesian product is never constructed.
- No profile has a canonical-far global winner. Three high-transfer profiles
  are DC infeasible for every signature; in each of the other 147 rows, the
  best signature has canonical distance below four. Even the least unfavorable
  far row is `17.64%` more expensive than the best near signature and `12.27%`
  more expensive than zero; hence this is not a threshold miss.
- The result is `NO_GO / PARTIAL`. It closes the frozen case5 spatial-load
  family and confirms that its strong `14.49%` PST effect is intrinsically a
  small-angle mechanism under the realistic 2.5-degree discretization. No AC
  continuation, order-two root, M, B2, or finalizer is authorized.
- Artifact SHA-256 is
  `ec41db635b98586c0c258abf462d0886418b72a8664d6c5c515eaa6995706600`.
  The next case-design step must return to case14 with a genuinely different
  restoration construction; neither another case5 load interpolation nor a
  redundant far tap can repair this mechanism.

## 2026-07-28 Case14 Total-Q-Preserving Reactive-Spatial Preregistration

- The next case14 family starts from the already positive active-power
  mechanism on placement `(0,2,5,9)` and far tap `(1,-4,3,1)`. That training
  row has `5.31%` far-over-zero benefit, `2.74%` far-over-early benefit, and
  broad early-master AC feasibility, but its unchanged-P/Q order-two root
  returned a dual-gap warning. The bottleneck is therefore conditioning, not
  another unidentified tap direction.
- Active load keeps the same total `303.03 MW` and is evaluated at contrasts
  `1.0000`, `1.0040`, and `1.0081`. For each active profile, reactive
  multipliers interpolate between the active spatial pattern and a uniform
  multiplier at elasticities `0,0.25,0.5,0.75,1`; the uniform center is
  computed so total reactive demand is exactly unchanged. This alters case
  data only, not AC equations, lines, costs, limits, topology, PST cost, cuts,
  or solver ownership.
- Each of the 15 profiles evaluates zero, the fixed 10-degree far tap, and the
  immutable first 16 postzero factorized-master vectors: 270 original-AC calls
  total, no Cartesian product. Zero is explicitly allowed to be exactly
  infeasible.
- Passage requires a physical far tap, at least `4/8` and `5/16` feasible
  early anchors, 2% far-over-best-early advantage, 75% loading, and either
  exact zero infeasibility or 5% improvement over physical zero. Elasticity
  one is a control only because its strict root warning is already frozen.
- A GO freezes at most two candidates for a separate unchanged-Clarabel
  order-two screen: the least Q redistribution and the maximum Q smoothing.
  No M, B2, formal scenario, or finalizer is authorized by this AC stage.

## 2026-07-28 Case14 Reactive-Spatial Funnel Result

- All 270 original-AC calls finish in `423.02 s` with zero worker failures.
  Three rows pass the physical/economic gate, but all three are the unchanged
  `eta=1` controls. They reproduce the known outcomes: at active contrasts
  `1.0000` and `1.0040`, far improves physical zero by `5.31%` and `5.53%`;
  at `1.0081`, zero is exact infeasible and far beats the best early anchor by
  `2.83%`.
- Every total-Q-preserving smoothed row `eta<=0.75` keeps all 16 early taps
  physical and about 90% far loading, but eliminates the economic mechanism.
  Far-over-zero benefit is below `0.075%`, and far never materially beats the
  best early tap. This is not an AC-feasibility failure or a loose threshold:
  smoothing releases the Q/V-induced expensive generation that made PST
  redispatch valuable.
- Since `eta=1` is control-only after its already frozen strict-root warning,
  no row is root-eligible. The exact result is `NO_GO / PARTIAL`; no order-two
  solve, M, B2, formal scenario, or finalizer is opened.
- Artifact SHA-256 is
  `fd7cf1a6a5bd11112692c7115cef45249096cad10b1911c5b38aa446e009b183`.
  Global reactive smoothing is now closed. A further case14 design, if
  justified, must alter only the specific active/Q/V bottleneck buses rather
  than smoothing the entire reactive pattern.

## 2026-07-28 Case14 Sensitivity-Derived P/Q Direction Preregistration

- The frozen central-derivative map specifies one nonrandom five-bus
  direction. Common P/Q multipliers fall by `0.50` at bus 4 and `0.39` at
  bus 14. Their reactive changes cancel exactly because base demands are
  `-3.9` and `5.0 Mvar`. The resulting `29.711 MW` active reduction is added
  only as active demand at buses 6, 9, and 13 in shares `0.2/0.5/0.3`.
  Therefore both total P and total Q are unchanged.
- This direction follows the pre-existing sensitivity signs: bus 4 has a
  negative far-benefit derivative, buses 6/9/13 have positive derivatives,
  bus 6 removes the smallest anchor multiplier, and bus 14 is the active
  lower-voltage bottleneck. It is distinct from the rejected global reactive
  smoothing family.
- Two active contrasts (`1.0000`, `1.0081`) and direction scales
  `0,0.25,0.50,0.75` yield eight profiles. Zero, far `(1,-4,3,1)`, and the
  first 16 postzero master taps require 144 original-AC calls. Scale zero is a
  control and cannot release another root solve.
- The same physical-width/economic gate applies, and zero may be exact
  infeasible. A GO selects at most the smallest positive change and the
  minimum-multiplier-ratio row for separate unchanged-Clarabel order-two
  tests. No M or formal scenario can run from AC evidence alone.

## 2026-07-28 Case14 Sensitivity-Derived P/Q Direction Result

- All 144 registered original-AC calls finish in `241.78 s` with zero worker
  failures. The two unchanged `t=0` controls reproduce the known positive
  feasible-zero and exact-zero-infeasible mechanisms. No positive direction
  scale passes.
- At `t=0.25..0.75`, every zero, far, and all 16 early taps are physical and
  far loading rises from about `86%` to `89%`. Thus the targeted direction
  improves physical width. It simultaneously reduces far-over-zero benefit to
  `1.77%-1.85%` and far-over-best-early advantage to `1.13%-1.20%`, below the
  fixed `5%/2%` economic gates.
- The multiplier ratio improves only from `14.45` to `13.33` at alpha
  `1.0000` and from `14.96` to `13.80` at alpha `1.0081`. This is not enough
  conditioning relief to justify sacrificing more than half of the economic
  separation.
- The result is `NO_GO / PARTIAL`; no strict root, M, B2, formal scenario, or
  finalizer is opened. Artifact SHA-256 is
  `5516f35f1f6037649be9f1f2de3809b42df0ab0de1912c1847f2b03f3a0ec312`.
- Together with the global-Q result, this closes the evidence-backed case14
  redesign queue under unchanged line, generation, cost, topology, model, and
  solver architecture. The material far-tap mechanism is inseparable from the
  extreme Q/V regime that fails the strict root gate; milder profiles become
  physically broad but economically weak. More interpolation is not the main
  experiment.

## 2026-07-28 Publication Evidence Gap And RTS-24 Admission

- The current positive evidence is complementary but not yet concentrated in
  one realistic-range row. Case57 closes strict/integrated three-scenario M at
  `0.5893%` with `1/81` access and has a matched transfer ablation, but uses
  only three one-degree positions. Case30 supplies a physical 13-position
  far-tap row with about `20.7%` benefit and `26.6%` access, but its formal
  aggregate reference path remains `PARTIAL`. The highest-value missing row is
  therefore one independent network that combines 13 positions, a material
  far tap, original AC, strict/integrated closure, and nonenumeration.
- Further case14 interpolation and unchanged case30/case57 pressure searches
  are rejected because their mechanism families are already frozen negative.
  The IEEE RTS-24 case is admitted as a new independent candidate: it has
  explicit corridor structure and heterogeneous generation costs while
  remaining substantially cheaper than case57/case118 for Kocuk spatial
  certification.
- The immutable PGLib-OPF v23.07 input
  `pglib_opf_case24_ieee_rts.m` is imported from the official source. Its
  SHA-256/Git-blob identities are
  `5d4fc2d4...3063374 / 00b024c2...8ba7c`; the parsed network has 24 buses,
  33 generators, 38 branches, cycle rank 15, and 32 eligible rated
  nontransformer cycle branches.
- One original-AC zero-tap baseline closes at the requested `1%` gap with
  objective `63352.2025`, residual `3.64e-12`, zero limit violation, and
  maximum loading `93.29%` on branch 9. This is a compute-admission diagnostic,
  not a selected physical case or master input.
- A cheap linearized-cost DC design audit evaluates 360 total-preserving load
  profiles without tap Cartesian expansion. It finds 72 zero-infeasible
  profiles, 38 restored by bounded continuous cycle shifts, and 728 rounded
  two-PST fixed-tap restorations. The least-contrast family uses load scale
  `1.15`, transfers `10%` of donor load to buses `(3,4,5,6)`, has multiplier
  ratio `1.6869`, and contains hundreds of independent two-PST 13-position
  restoration candidates, many with fixed-DC maximum loading `97.5%`.
- This is strong positive prior only. The next mandatory step is a frozen
  original-AC funnel over predeclared independent branch pairs and the full
  directional amplitude ladder. Zero may be exactly infeasible; passage then
  requires a physical tap of at least ten degrees that either restores
  feasibility beyond all physical near taps or materially dominates the best
  physical near tap. No DC tap, objective, or state may initialize M.

## 2026-07-28 RTS-24 Restoration AC Funnel Preregistration

- Six cycle-independent branch pairs are frozen from the DC admission audit:
  `(1,20)`, `(5,18)`, `(7,17)`, `(8,37)`, `(3,23)`, and `(4,17)`.
  Their complete directional amplitude paths `1..6` are fixed before any new
  original-AC outcome; no pair, sign, or tap may be substituted after launch.
- The active profile is fixed at scale `1.15` and 10% transfer to buses
  `(3,4,5,6)`. Reactive elasticity is tested only at `1`, `0.5`, and `0`.
  Three zero solves plus 108 path solves give a hard maximum of 111 original-
  AC calls, four workers, one thread each, 90 seconds per call, and 2% solver
  gap. The `13^2=169` product remains metadata and is not expanded.
- A physical-zero row needs at least 5% far-tap benefit and 2% dominance over
  the best physical near point. An exact-zero-infeasible row needs a physical
  far point and either no physical near point or the same 2% near dominance.
  Every accepted far point must reach 10 degrees and 85% loading. Timeout or
  unresolved zero status is never treated as infeasibility.
- GO releases one separately preregistered unchanged-Clarabel order-two root
  only. It does not release M directly. Screened taps, objectives, bounds,
  DC states, and AC states are forbidden future master inputs.
- Preregistration/runner SHA-256 values are
  `4cca3c98...1fee4c / 2fd7dbe2...8aee6c`; five protocol tests pass.

## 2026-07-28 RTS-24 Restoration AC Funnel Result

- The frozen funnel completes all 111 original-AC tasks in `664.70 s` with
  zero worker failures and no Cartesian tap expansion. It returns `NO_GO`.
- Zero tap is exactly `INFEASIBLE` at all three reactive elasticities.
  Across the 108 nonzero path calls, 107 are also exactly `INFEASIBLE`; the
  remaining call reaches Gurobi status 9 without a physical incumbent. Thus
  there are zero physical near points and zero physical far points.
- This is not evidence against the selected cycle placements. Total active
  demand at scale `1.15` is `3277.5 MW`, only `127.5 MW` below aggregate
  generation nameplate before AC losses. The DC admission model omitted
  losses and therefore overstated the feasible restoration margin.
- No order-two root, M, B2, formal scenario, or finalizer is released. The
  exact next question is a bounded original-AC scale threshold on the same
  six endpoints: determine whether any far endpoint remains physical above
  the zero-tap feasibility threshold. If far fails no later than zero, this
  RTS-24 family is frozen negative; no broader tap or placement search follows.
- Result JSON/Markdown SHA-256 values are
  `3ff035e0...5347cb / 4cf4ad98...72264`.

## 2026-07-30 RTS-24 AC Threshold Ladder Preregistration

- The scale-1.15 failure is treated as a lossless-DC admission error, not as a
  reason to search new placements. The follow-up reuses exactly the same six
  endpoint pairs and changes only the common active-load scale.
- Scales `(1.000,1.025,1.050,1.075,1.100,1.125,1.140)` and reactive
  elasticities `(0.5,0)` are frozen. Each scale/elasticity evaluates zero and
  the six immutable endpoints, for exactly 98 original-AC calls. Scale `1.15`
  is not repeated.
- GO requires either exact zero-infeasible/far-physical restoration or at
  least 5% far-over-physical-zero improvement, plus 85% loading and zero
  worker failures. GO releases only the already frozen six-point path for the
  selected endpoint; NO_GO closes this RTS-24 transfer family without adding
  positions, directions, interpolation, or decomposition runs.
- Preregistration/runner SHA-256 values are
  `20d7e300...8b5caa / b48155ad...f1e506`; five active protocol checks pass
  and the result check is correctly skipped before execution.

## 2026-07-30 RTS-24 AC Threshold Ladder Result

- The first invocation exited during Python import because the repository root
  was absent from `PYTHONPATH`; it created no model or solver result. The same
  frozen runner then executed with `PYTHONPATH=src:.`. No scientific input,
  source hash, or gate changed.
- All 98 registered original-AC calls finish in `788.40 s` with zero worker
  failures. The result is `GO_DIRECTIONAL_PATH_AC`.
- At scale `1.025` and reactive elasticity `0.5`, zero tap terminates exactly
  `INFEASIBLE`, while endpoints for pairs `(7,17)`, `(8,37)`, and `(3,23)`
  are original-AC `OPTIMAL` and physical. Every accepted endpoint reaches a
  binding branch loading. The preregistered tie rule selects pair `(3,23)` and
  endpoint `(6,4)`, i.e. `15/10` degrees, with objective `69480.0646`.
- The same selected endpoint remains physical at elasticity zero and, at
  scale `1.05`, returns one physical time-limit incumbent. At scales `1.075`
  and above it is no longer physical. This establishes a nonempty AC
  restoration interval rather than a single unexplained solve.
- No order-two root or master is released yet. The only authorized follow-up
  is the already fixed path
  `(1,1),(2,1),(3,2),(4,3),(5,3),(6,4)` at scale `1.025`, elasticity `0.5`.
  The zero and endpoint rows are inherited from this immutable artifact; only
  the five missing path points need new AC solves.
- Result JSON/Markdown SHA-256 values are
  `c994c4f9...9a86cb / 8891809c...f053`.

## 2026-07-30 RTS-24 Directional Path AC Preregistration

- The threshold-selected identity is frozen without reranking:
  branches `(3,23)`, scale `1.025`, reactive elasticity `0.5`, and endpoint
  `(6,4)`. The path is exactly
  `(1,1),(2,1),(3,2),(4,3),(5,3),(6,4)`.
- The threshold artifact already contains the exact-infeasible zero and
  physical endpoint. Only the five missing path points are solved, so this is
  a targeted scientific completion rather than a repeated seven-call screen.
- GO requires a physical point of at least 10 degrees and either no physical
  near point or at least 2% far-over-near objective advantage, with 85%
  loading and zero worker failures. GO releases one separately frozen
  unchanged-Clarabel order-two root only; M remains closed.
- Preregistration/runner SHA-256 values are
  `3fe3d053...a3b62e / 81067364...d3e94`; four active protocol checks pass and
  the result check is correctly skipped before execution.

## 2026-07-30 RTS-24 Directional Path AC Result

- All five missing path calls complete in `90.14 s` with zero worker failures.
  Together with the two inherited rows, the result is
  `GO_STRICT_ORDER2_ROOT`.
- Amplitude one `(1,1)` is exactly infeasible. Amplitudes two through four
  return Gurobi status 9 without a physical incumbent; they are unresolved,
  not certified infeasible. Amplitudes five `(5,3)` and six `(6,4)` are
  original-AC `OPTIMAL` and physical.
- The best physical path point is `(5,3)`, corresponding to `12.5/7.5`
  degrees, objective `68776.6815`, solver gap `1.999%`, residual
  `3.58e-12`, zero material limit violation, and a binding branch limit.
  Zero remains exact infeasible.
- The AC funnel therefore supplies strong far-tap compute prior but does not
  claim that every unmaterialized or unresolved near tap is AC infeasible.
  That question belongs to the factorized master and solver-backed Kocuk
  certification. No screened tap or state may initialize it.
- Result JSON/Markdown SHA-256 values are
  `51cd8d98...735994 / ca445934...60dd2`. The sole next stage is one
  unchanged-Clarabel order-two root compatibility solve on the fixed case and
  placement; M remains closed until that root passes.

## 2026-07-30 Case14 Zero-Infeasible Partition Design

- The new case14 scope explicitly permits zero tap to terminate original AC
  exactly `INFEASIBLE`. A timeout, missing incumbent, worker failure, or DC
  result is not an infeasibility certificate. The physical value claim becomes
  feasibility restoration plus comparison against physical near and
  deterministic early-master taps; PST direct tap cost remains zero.
- A deterministic design audit exhausts all nonempty proper partitions of the
  eleven positive-load buses and transfer shares `0.1,...,0.7`. It keeps total
  active demand unchanged and caps the positive-load multiplier ratio at six.
  At common scale one, all `12,616` admissible profiles remain zero-tap DC
  feasible, so redistribution alone is insufficient.
- A loadability audit then compares zero tap with continuous phase control on
  every eligible cycle branch. Across `379,069` DC solves with zero solver
  failures, `264` profiles have at least one-percent continuous-PST
  loadability gain. Simply retaining the four largest shifts gives no fixed
  four-PST restoration row; that representation is invalid because branch
  phase shifts are redundant in cycle space.
- The corrected training projection uses one direct Gurobi MILP to minimize
  the cycle-projection `L-infinity` residual over at most four integer taps,
  with at least one tap of magnitude four. It does not change the formal
  Kocuk-Luo model. All `264` sparse projections solve, and three fixed
  four-PST candidates restore DC feasibility. They share placement
  `(6,12,15,17)`, whose four branches are all on cycles.
- Six-point path refinement selects the total-preserving transfer that sends
  `60%` of donor active demand to buses `(3,11)`. Its positive-load multiplier
  ratio is `4.9765`. Zero, the best near path point, and far
  `(5,-5,-2,-5)` have DC loadability lower bounds `1.34082`, `1.46582`, and
  `1.53424`; the far boundary is `4.6677%` above the stronger zero/near
  boundary. At the frozen stress `1.48977`, zero and all three same-direction
  near taps are exact DC infeasible, while the far tap is fixed-DC optimal at
  `99.19%` loading.
- This is positive case-design prior only. It does not establish original AC,
  a globally far optimum, strict Luo, integrated Kocuk-Luo, or
  nonenumeration. The `13^4=28561` domain remains metadata and is never
  constructed.

## 2026-07-30 Case14 Partition Original-AC Preregistration

- The independently frozen original-AC ladder keeps placement
  `(6,12,15,17)`, the spatial partition, and far direction fixed. It evaluates
  fifteen active scales from `1.0` through `1.5` and reactive elasticities
  `(0.5,0.25,0)`, using
  `mQ_i = 1 + eta (mP_i - 1)`. Zero and far require exactly 90 stage-one
  solves with four workers, one solver thread each, a 60-second limit, and a
  two-percent gap.
- A restoration row requires exact zero infeasibility, a physical far
  solution, and at least `85%` loading. At most two frozen rows proceed to the
  six-point path and the first sixteen deterministic postzero master taps,
  adding at most 42 AC calls.
- Final training passage requires a physical tap of at least ten degrees,
  two-percent far dominance over any physical near point and the best physical
  early point, at least `2/8` and `4/16` feasible early points, and zero worker
  failures. Passage releases only one separately preregistered unchanged
  Clarabel order-two root. M, B2, formal scenarios, and finalization remain
  forbidden until their preceding gates pass.
- Seven protocol checks pass, with the result check skipped before execution.
  Current status is `PARTIAL / NOT COMPLETE`, not case14 closure.

## 2026-07-30 Case14 Partition Original-AC Result

- All 90 frozen stage-one original-AC calls finish in `16.10 s` with zero
  worker failures. No row passes the restoration gate, so the runner correctly
  makes zero stage-two calls and returns `NO_GO`.
- At reactive elasticity `0.5`, zero tap is physical at active scale `1.0`
  and exactly infeasible from `1.05` onward. At elasticities `0.25` and `0`,
  zero remains physical through `1.05` and is exactly infeasible from `1.10`
  onward. The fixed far tap `(5,-5,-2,-5)` is exactly infeasible at every
  registered scale and elasticity, including scale `1.0`.
- Thus the positive DC ordering is not an AC restoration mechanism: the
  large phase direction loses AC feasibility before zero does. This is a
  physical rejection, not a timeout, loose gap, or compute failure.
- The exhaustive-partition sparse-cycle family is frozen
  `PARTIAL / NOT COMPLETE`. No path completion, order-two root, M, B2, formal
  scenario, or finalizer is authorized. Result SHA-256 is
  `d5881dfe92bfaa331b1fb93a4457b60e08a84d43ece528802354bc0f555e57b8`.
- Further case14 work must derive the tap direction from original AC
  feasibility itself rather than another DC phase approximation. Allowing
  zero infeasibility remains valid, but does not excuse a far tap that fails
  before zero.

## 2026-07-30 Case14 Localized-Q14 AC Preregistration

- The next family is derived from original-AC voltage behavior rather than
  DC. On the unchanged base case and placement `(0,2,5,9)`, far tap
  `(1,-4,3,1)` raises bus-14 voltage from about `1.0211` to `1.0226` while
  remaining physical. A bounded coarse training probe places the common
  zero/far reactive-feasibility transition between bus-14 Q multipliers six
  and eight.
- The fine ladder is frozen at Q14 factors
  `(6.25,6.5,6.75,7,7.25,7.5,7.75)`. Active demand and every other reactive
  demand remain at the original PGLib values. Four zero-cost PSTs retain
  13 positions at 2.5 degrees on cycle branches; no Cartesian tap product is
  built.
- Stage one needs exactly 14 original-AC calls. If and only if zero is exact
  infeasible while the fixed ten-degree far tap is physical at at least 75%
  loading, the smallest such Q factor releases the four-point direction and
  first sixteen deterministic postzero master points, for at most 19 new
  calls.
- Passage requires a physical far point and either no physical near point or
  two-percent far-over-near dominance. It releases one unchanged Clarabel
  order-two root only. M, B2, formal scenarios, and finalization remain
  closed. Five protocol checks pass; current status is
  `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case14 Localized-Q14 AC Result

- All 14 registered original-AC calls finish in `12.86 s` with zero worker
  failures. No restoration row exists, so stage two makes zero calls and the
  frozen result is `NO_GO`.
- At Q14 factors `6.25`, `6.5`, and `6.75`, both zero and far are physical.
  At factor `7.0` and every larger registered factor, both terminate exactly
  `INFEASIBLE`. Hence the far tap does not outlive zero across the unresolved
  coarse-bracket interval.
- Far loading at the three physical points is only `72.62%`, `71.56%`, and
  `69.96%`; it also misses the predeclared 75-percent congestion gate. No
  timeout or numerical ambiguity affects the conclusion.
- Result SHA-256 is
  `2ca7cba1a59e8eab6d13ddaadb3783805bff7f24abd085ca43e11bbfee2900ae`.
  The localized-Q14 family is frozen `PARTIAL / NOT COMPLETE`; no additional
  Q14 interpolation, path solve, root, M, B2, or finalizer is authorized.
- Combined with the exhaustive active-partition result, allowing zero
  infeasibility expands the admissible case set but does not by itself create
  a valid case14 restoration mechanism. Further case14 tuning is no longer
  the highest-value experiment; the positive RTS-24 physical path should
  receive the next solver-backed compatibility gate.

## 2026-07-30 RTS-24 Factorized-Root Semantic Correction

- The physical-path artifact's `GO_STRICT_ORDER2_ROOT` text was inherited from
  the four-PST case14 template. It is retained as immutable historical data
  but does not authorize order two for RTS-24.
- RTS-24 has two 13-level selector blocks. Order one gives one uniform core
  plus 13 anchors for each block, exactly 27 solver-backed SOCP rows. Order
  two adds all `13 x 13 = 169` joint pure-level anchors, so it materializes the
  full tap product inside the root pool and violates the frozen
  nonenumeration rule.
- The separately preregistered compatibility gate therefore fixes
  `anchor_interaction_order=1`, `core_weight=0.35`, default Clarabel, and the
  unchanged `1e-4` audited dual-gap threshold. Passage additionally requires
  selector width 26, block sizes `(13,13)`, exactly 27 anchors and cuts, and
  no Cartesian expansion.
- No screened tap, objective, bound, DC state, or AC state enters this solve.
  A GO releases only a separately preregistered full M run. A NO_GO freezes
  RTS-24 at the numerical root gate; neither outcome is itself decomposition
  closure.

## 2026-07-30 RTS-24 Factorized-Root Result

- The frozen gate solves all 27 order-one perspective SOCP anchors in
  `14.72 s`. It returns selector width 26, block sizes `(13,13)`, exactly
  27 cuts, and no Cartesian expansion. The nonenumeration gate therefore
  passes.
- The root floor is `58630.8976`, but the maximum audited dual objective gap
  is `2.063634e-3`. At least one cut is `optimal_inaccurate`; the aggregate
  root status is `SOLVER_WARNING`, above the unchanged `1e-4` strict
  threshold.
- The combined result is `NO_GO / PARTIAL`: structural factorization passes,
  strict solver-backed dual certification fails. No fallback, alternate
  numerical profile, weaker threshold, M, B2, or finalizer is introduced.
- Result SHA-256 is
  `d7c6b5fe68fb9d3a57a2405e65c0af2bf185b8487126558a6e69b94cd833105e`.
  RTS-24 now supplies positive original-AC far-restoration evidence but not a
  strict decomposition entry point.
- The highest-value next case is the already numerically stable case57
  family: first test whether its proven three-position Kocuk-Luo closure can
  support a 13-position, 2.5-degree far-tap physical mechanism before any
  large M run.

## 2026-07-30 Case14 Targeted-P/Q Boundary Continuation Preregistration

- The user-directed case14 scope keeps exact zero-tap infeasibility admissible.
  Rather than repeat the rejected partition or localized-Q14 families, the
  new screen reuses the frozen AC-sensitivity direction that previously
  expanded physical deterministic early-master taps from `5/16` to `16/16`.
- The prior direction experiment stopped at active contrast `1.0081`, where
  positive direction scales kept zero, far, and all sixteen early taps
  physical but left only about `1.2%` far-over-early benefit. The new
  discriminator changes only that already defined contrast and measures
  whether zero loses AC feasibility before the fixed far tap
  `(1,-4,3,1)`.
- Four direction scales and twelve predeclared contrasts give 48 profiles.
  Stage one evaluates only zero and far, exactly 96 original-AC calls. For
  each direction scale, only its first exact-zero-infeasible/far-physical row
  may receive the first sixteen deterministic postzero master taps, so stage
  two adds at most 64 calls. The `13^4=28561` domain is metadata only.
- Passage requires at least `4/8` and `5/16` physical early taps, a
  ten-degree physical far tap at 75% loading, and at least `2%`
  far-over-best-early objective advantage. A timeout or missing incumbent is
  unresolved, never zero infeasibility.
- GO authorizes one separately preregistered unchanged-Clarabel order-two
  root only. M, B2, formal scenarios, finalization, and transfer of screened
  taps or AC states remain forbidden. Four active protocol checks pass and
  the result check is skipped before execution; status remains
  `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case14 Targeted-P/Q Boundary Continuation Result

- All 96 stage-one original-AC calls finish with zero worker failures. The
  registered continuation finds genuine feasibility separation rather than a
  simultaneous collapse: at direction scale `0.25`, zero first becomes
  exactly infeasible at contrast `1.0300` while far `(1,-4,3,1)` remains
  physical at `83.54%` loading. A second same-direction row at `1.0350` and
  one scale-`0.50` row at `1.0500` confirm that the interval is not a single
  solver accident.
- The runner correctly evaluates early taps only at the first retained row
  for each direction scale, adding 32 calls. At `(alpha,t)=(1.0300,0.25)`,
  far objective `3338.6820` beats the best physical early tap
  `3429.0842` by `2.6363%`, so the objective-separation gate passes.
- The frozen result remains `NO_GO`: only `3/8` and `4/16` early taps are
  physical, one below each predeclared width threshold. The scale-`0.50`
  row has only `1/8` and `1/16`. No strict root or M is authorized.
- The preceding registered contrast `1.0275` has physical zero and far,
  whereas `1.0300` has exact-infeasible zero, physical far, and a one-anchor
  width miss. This isolates one legitimate cheap follow-up: preregister a
  fine contrast ladder strictly inside `(1.0275,1.0300)`, retaining only its
  first exact-zero-infeasible row. It is not a new direction, tap, placement,
  solver profile, or relaxed gate.
- Result runtime is `112.86 s`; SHA-256 is
  `031610862b6ab878a20c75f43af52703fb538cbdc157eb9c47dd3a597d2b5f1c`.
  Status remains `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case14 Targeted-P/Q Fine-Boundary Preregistration

- The final refinement freezes direction scale `0.25` and nine contrasts
  `1.02775,...,1.02975`, all strictly inside the measured
  `(1.0275,1.0300)` zero-feasibility transition. No new load direction,
  placement, tap vector, early sequence, gate, physical model, or solver
  setting is introduced.
- Stage one needs exactly 18 zero/far original-AC calls. Only the smallest
  exact-zero-infeasible/far-physical point may receive the immutable first
  sixteen postzero taps, adding at most 16 calls. Thus the complete decision
  costs at most 34 case14 AC solves and never constructs the 28,561-point tap
  product.
- The unchanged passage gate is `4/8`, `5/16`, at least two-percent
  far-over-best-early advantage, 75% far loading, and zero worker failures.
  GO releases one separately preregistered Clarabel order-two root only;
  strict root, M, B2, formal scenarios, and finalization remain unopened.
- Four active protocol tests pass and the result check is skipped before
  execution. This is a bounded boundary audit, not post-hoc gate weakening;
  status remains `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case14 Targeted-P/Q Fine-Boundary Result

- All 18 stage-one and 16 stage-two original-AC calls finish in `56.75 s`
  with zero worker failures. Every fine-grid point has exact-infeasible zero
  and physical far, so the frozen smallest-alpha rule selects
  `(alpha,t)=(1.02775,0.25)`.
- The selected ten-degree far tap `(1,-4,3,1)` is physical at a `1.9066%`
  solver gap, objective `3298.5720`, and `83.90%` maximum loading. Zero tap
  terminates exactly `INFEASIBLE`.
- Exactly `4/8` and `5/16` deterministic postzero taps remain physical.
  Their best objective is `3389.9841`, giving the far tap a `2.6965%`
  advantage. Thus every predeclared physical-width, loading, objective, gap,
  and worker gate passes without weakening a threshold.
- The training result is `GO_ORDER2_ROOT_PREREGISTRATION`, not case closure.
  It authorizes exactly one separately frozen unchanged-Clarabel order-two
  compatibility root. Screened objectives, taps, bounds, and AC states remain
  forbidden root/master inputs; M, B2, formal scenarios, and finalization are
  still closed.
- Result SHA-256 is
  `6f7910ad81c408def8f0bb184723ee4674a667984094072d623b9360cf3eb5b7`.
  Status remains `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case14 Targeted-P/Q Order-2 Root Preregistration

- A factor-only training root profile is frozen from the selected load
  factors. It contains four branch indices and independent active/reactive
  multipliers, but no screened tap truth, objective, AC state, bound, or
  master incumbent.
- The one authorized root uses the unchanged pure V4 path: default Clarabel,
  core weight `0.9`, interaction order two, and maximum audited dual gap
  `1e-4`. There is no fallback, alternate numerical profile, solver change,
  new cut family, case change, or threshold weakening.
- Four 13-position selector blocks imply width 52 and exactly
  `1 + 4*13 + C(4,2)*13^2 = 1067` solver-backed anchors/cuts. This is strictly
  below the `13^4=28561` pure tap product, which remains unmaterialized.
- GO requires exact structural counts, finite floor, root status `PASS`, and
  the strict dual-gap threshold. It releases only a new independently frozen
  factor-only formal scenario set. M, B2, formal AC truth, and finalization
  remain closed. Four active protocol checks pass; current status is
  `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case14 Targeted-P/Q Order-2 Root Result

- The sole frozen order-two gate returns `PerspectiveSolverFailure` after
  `9.69 s`; the wrapped cause is a default-Clarabel `SolverError`. No finite
  floor, complete 1067-anchor pool, or dual-gap certificate is produced.
- Consequently structural, strict-dual, and noncartesian-result gates all
  fail. The factor-only firewall is respected: the root receives no screened
  tap, objective, bound, AC state, or master incumbent.
- The result is `NO_GO / PARTIAL`, despite the preceding physical GO. No
  fallback, alternate profile, solver replacement, weakened threshold,
  formal scenario, M, B2, or finalizer is authorized. This is not a
  Kocuk-Luo closure.
- The case-design conclusion is now sharper: allowing zero infeasibility does
  expose a real case14 AC-restoration interval with a far economic advantage,
  but that interval still does not overlap the frozen strict order-two conic
  compatibility region. Repeating contrast interpolation cannot fix a solver
  failure that occurs before the floor is formed.
- Result SHA-256 is
  `26d6bfd13a2d575c4a4b647c1267ff09745520c0fad85b7add9e875d0f3f3d06`.
  Status remains `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case14 Targeted-P/Q Conditioning Bridge Preregistration

- One final case14 bridge directly targets the observed contradiction rather
  than modifying Clarabel. It keeps the successful targeted active profile,
  direction scale `0.25`, placement `(0,2,5,9)`, far tap `(1,-4,3,1)`, and
  every physical/economic gate fixed.
- Reactive multipliers alone are mildly conditioned by
  `qbar + eta*(q-qbar)` for `eta=(0.9,0.95,0.975,0.99)`, with `qbar` chosen
  so every profile preserves total reactive demand exactly. Seven frozen
  contrast values only remeasure the zero/far boundary after conditioning.
  Lines, generators, costs, topology, PST cost, equations, cuts, and solver
  ownership are unchanged.
- The 28 profiles require exactly 56 zero/far original-AC calls. Only the
  first restoration row per elasticity may receive the immutable first
  sixteen postzero taps, so stage two adds at most 64 calls. No tap Cartesian
  product is built.
- Selection prioritizes the strongest smoothing that retains exact
  zero-infeasible far restoration, `4/8` and `5/16` early width, 75% loading,
  and two-percent far-over-early advantage. GO releases one separately frozen
  unchanged-Clarabel order-two root only.
- This is the final registered case14 interpolation family under the frozen
  architecture. NO_GO at its AC or root gate closes further case14 tuning.
  Four active protocol checks pass; status remains
  `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case14 Targeted-P/Q Conditioning Bridge Result

- All 56 stage-one and 48 released stage-two original-AC calls finish in
  `88.08 s` with zero worker failures. Three elasticities expose an
  exact-zero-infeasible/physical-far row; the strongest smoothing
  `eta=0.90` never does so on the registered grid.
- Conditioning preserves the far economic signal but moves its restoration
  boundary beyond the broad early-anchor region. At `eta=0.95`, the first
  retained row has `0/8` and `0/16` physical early taps. At `eta=0.975` it
  has `1/8` and `1/16`.
- The closest row is `eta=0.99`, contrast `1.035`: far is physical at
  `83.58%` loading and beats the best physical early tap by `2.6321%`, but
  only `3/8` and `4/16` early taps remain physical. It repeats the exact
  one-anchor miss of the unsmoothed coarse boundary rather than creating a
  strict-root-ready case.
- The frozen result is `NO_GO / PARTIAL`. Per the predeclared final-stop rule,
  no finer elasticity/contrast interpolation, root retry, fallback, M, B2,
  formal scenario, or finalizer is authorized.
- The case14 conclusion is now evidence-backed: permitting zero infeasibility
  creates a real far-tap AC restoration and economic mechanism, but every
  tested attempt to improve conic conditioning either loses early-master
  width or still fails the unchanged order-two root. Result SHA-256 is
  `3bc265ea17ae4da33bd2c9a2102168482190f9d08f0c7aafa547b4d966824c33`.
  Overall case14 13-position closure remains `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case57 Four-PST Congestion-Migration AC Preregistration

- Case14 is now frozen after the user-authorized zero-infeasible search:
  it supplies a real far-tap AC restoration mechanism but not an unchanged
  Clarabel root. The next case therefore targets the missing conjunction
  rather than repeating case14 interpolation.
- The new case57 screen reuses branches `(7,6,10,8)`, exactly the four-cycle
  placement that already closes strict and integrated Kocuk-Luo on the
  frozen three-position case57 row. Each PST now has 13 zero-cost positions
  at `2.5` degrees per step; the `28,561` combinations remain metadata only.
- A cheap DC discriminator shows why the old case57 continuation failed:
  rescaling its weak direction can provide only about `1.3%` continuous-PST
  value. The replacement direction preserves total load at scale `0.9` but
  migrates demand toward buses `(12,13,16,17)`, where zero tap strands
  expensive bus-12 generation behind the branch-10 corridor constraint.
- Three amplitudes `(1.25,1.30,1.35)` are frozen. Their primary rounded
  four-PST candidates have DC improvements `5.546%`, `5.835%`, and `6.091%`.
  Only six precomputed far taps are admitted; there is no tap scan. At most
  nine initial and six matched-confirmation original-AC calls may run.
- GO requires physical zero and far AC points, at least `5%` incumbent
  improvement, at least `1%` certified interval separation
  \(L_0-U_F\), a far tap, at least two nonzero PSTs, material cheap-to-expensive
  generation transfer, 90-percent zero loading, and zero worker failures.
  The least severe passing amplitude is selected.
- A GO releases only a separately preregistered factor-only strict root.
  Screened tap, objective, bound, and AC state cannot enter that root or any
  future master. M, B2, formal scenarios, and finalization remain closed.
  Four active protocol tests pass; the result test is skipped before
  execution. Status remains `PARTIAL / NOT COMPLETE`.
- The first invocation stopped before constructing an AC model because the
  runner had imported the prior two-PST helper and hit its correct
  169-vector arity assertion. No AC call or result artifact was produced.
  The runner was amended to construct the registered four-PST study directly,
  and its frozen hash was updated before re-execution. Case data, candidates,
  solver settings, gates, and information firewalls are unchanged.

## 2026-07-30 Case57 Four-PST Congestion-Migration AC Result

- The frozen run uses seven of the maximum fifteen original-AC calls and
  finishes in `540.42 s` with zero worker failures. Zero tap is physical at
  amplitudes `1.25` and `1.30`; the `1.35` zero solve reaches its time limit
  without an incumbent and is unresolved rather than declared infeasible.
- None of the four released edge-tap attempts obtains an AC-feasible
  incumbent within `90 s`. Therefore no profile crosses the predeclared
  three-percent confirmation-release gate, no confirmation solve runs, and
  the result is correctly `NO_GO / PARTIAL`.
- This is not evidence that the congestion mechanism is absent. The
  amplitude-`1.25` zero point is exactly physical, while the far attempts
  return finite lower bounds but no incumbent. The failure is specifically
  an original-AC feasibility-initialization boundary at simultaneous
  `15`-degree taps, not a negative objective comparison.
- The result SHA-256 is
  `31328d762a42dffc7c0c5599c6679dde244f8399fd0a063f43a310072c687bf7`.
  No strict root, formal scenario, M, B2, or finalizer is authorized.

## 2026-07-30 Case57 Interior-Path AC Preregistration

- One final discriminator targets the measured failure mode without changing
  the case or solver. It keeps the least severe amplitude `1.25`, the same
  factors and four PST branches, and walks the single monotone path
  `(0,0,0,0)` to `(-5,0,-5,-5)` one tap at a time.
- The 12.5-degree target retains the same `5.546%` DC dispatch improvement as
  the rejected edge point, while its DC maximum loading falls from `99.91%`
  to `97.61%`. This directly tests whether the prior no-incumbent result was
  caused by simultaneous boundary initialization rather than a missing
  physical mechanism.
- At most five sequential path solves and two matched confirmations may run.
  The first nonphysical step terminates the path. There is no second path,
  alternate tap, Cartesian scan, solver fallback, or threshold change.
- The original `5%` incumbent, `1%` certified-separation, physical,
  generation-transfer, loading, far-tap, and worker gates remain unchanged.
  GO releases only a separately registered factor-only root; NO_GO freezes
  this case57 pressure direction. Four active protocol tests pass and the
  result test is skipped before execution. Status is
  `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case57 Interior-Path AC Result And Sign Audit

- The path completes taps `-1`, `-2`, and `-3` with physical original-AC
  incumbents, then the `-4` point reaches `90 s` without an incumbent. Four
  calls finish in `360.14 s` with zero worker failures; no confirmation,
  root, M, B2, or finalizer is released.
- More importantly, the physical path falsifies the preregistered DC-to-AC
  sign mapping. Bus-12 expensive generation rises from `473.26 MW` at
  `(-1,0,-1,-1)` to `500.90 MW` at `(-3,0,-3,-3)`, while objective also
  rises. The path is moving against, not toward, the screened congestion-rent
  release.
- Direct linearization of the unchanged AC branch admittance gives
  `P_ij = b(theta_i-theta_j-phi) + o(phi)`, identical to the DC helper's
  phase sign. The prior rule that negated DC shifts was therefore wrong; its
  apparent support came from loose-gap legacy AC incumbents.
- Result SHA-256 is
  `a694b0937e205aadb8f4cb31518d665d40b7d2dd8589ea27df08a3036f188e84`.
  It is frozen `PARTIAL / NO_GO` for the registered negative path. Because
  the candidate itself was created by a sign error, this is a protocol
  correction boundary rather than evidence against the physical case.

## 2026-07-30 Case57 Sign-Corrected AC Preregistration

- The correction freezes the analytically consistent path
  `(1,0,1,1),...,(5,0,5,5)`. It changes only tap signs relative to the
  rejected path; magnitudes, profile, placement, AC solver, wall budgets,
  economic gates, physical gates, and information firewall are identical.
- The corrected path starts only from the independently physical zero state.
  No wrong-sign AC state may warm it. At most five path and two matched
  confirmation calls are allowed, with termination at the first missing
  physical incumbent.
- The terminal tap remains 12.5 degrees on three PSTs and retains the frozen
  DC prediction: `5.546%` improvement and `97.61%` maximum loading. It is the
  sole scientifically admissible test of the selected direction.
- GO still releases only a separately preregistered factor-only root. NO_GO
  freezes the case57 pressure direction. Four active protocol tests pass,
  including a direct branch-admittance derivative check; the result test is
  skipped before execution. Status remains `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case57 Sign-Corrected AC Result

- The corrected path again completes exactly three physical points and stops
  at the 10-degree `(+4,0,+4,+4)` point without an incumbent. Four calls
  finish in `360.15 s` with zero worker failures; the 12.5-degree target is
  never reached and no matched confirmation runs.
- The available path incumbents do not support the DC economic prediction:
  objectives increase from `35475.23` at `+1` to `35665.92` at `+3`, and
  their solver gaps remain `5.67%` to `7.18%`. These loose incumbents are not
  used as truth, but they provide no reason to override the physical stop.
- The frozen result is `NO_GO / PARTIAL`, SHA-256
  `696abe650f6642558a61a5c3623cbcb86e40f922343456c45b70bfcb2fe0581a`.
  Per the final-stop rule, no further path, candidate pool, longer AC solve,
  fallback, root, M, B2, or finalizer is authorized for this pressure
  direction.
- Case57 still contributes its existing strict/integrated three-position
  Kocuk-Luo closure, but this new 13-position congestion-migration family
  does not add the required far-tap physical row. It remains
  `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case39 Three-PST DC Admission Preregistration

- The next case targets the missing conjunction rather than retuning a
  frozen negative family. Official PGLib-OPF v23.07 `case39_epri` is added
  unchanged (SHA-256
  `83a1a6ec49c9a0533b51e928f6bd95b93aea745a620e5123bedcd88f716c286b`):
  39 buses, 46 branches, cycle rank eight, and heterogeneous linear
  generation costs.
- This row is designed to bridge the completed case30 two-PST realistic
  result and the case57 four-PST three-position closure. It uses three
  zero-cost PSTs, each with 13 positions at 2.5 degrees per step, so the
  formal domain would contain 2,197 tap vectors without constructing that
  product during training.
- The deterministic load family moves fixed total P and Q toward hop
  neighborhoods of the six most expensive generators. Four load scales and
  six redistribution amplitudes are frozen; no random profiles, line edits,
  cost edits, generator-limit edits, or topology edits are allowed.
- The cheap DC gate first requires at least 5.5% all-cycle potential. It then
  greedily selects three cycle-space-independent PST branches, performs only
  two coordinate sweeps over the 13 individual taps, and requires a
  ten-degree tap, 5% fixed-DC benefit, 85% loading, rank three, and a
  minimum singular value of 0.15.
- This is case-design evidence only. A GO can release at most three rows to
  a separately frozen original-AC training screen; it cannot release a
  strict root or master. DC taps, objectives, bounds, and states are barred
  from every future Kocuk root and Luo master. Six protocol tests pass
  (one result test is skipped before execution). Status remains
  `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case39 Three-PST DC Admission Result

- The deterministic audit generates 428 valid fixed-total-load profiles and
  completes 2,646 small DC solves in `2.59 s`. Zero is DC feasible for 318
  profiles; 12 pass the all-cycle potential gate and 11 pass every fixed
  three-PST gate. Only 753 coordinate tap solves are used, and the 2,197
  tap product is never constructed.
- The six retained rows predict `7.280%` to `16.454%` fixed-DC improvement,
  all at 100% maximum loading and all with a 10- or 15-degree tap. Their
  placements have cycle-projection singular values `0.2380` to `0.3951`.
- The strongest row uses placement `(0,12,35)`, tap `(-4,-1,6)`, and a
  fixed-DC improvement of `16.454%`. The next two rows predict `13.100%`
  and `9.644%`, leaving a substantial cushion above the five-percent AC
  publication gate.
- The result is `GO_PREREGISTER_ORIGINAL_AC`, SHA-256
  `d84fa6c6eef5a9901b24fce4fd35c9e717a4768fa21f9e57185a118ba5944eb5`.
  It is still only DC training and does not release a root or master.

## 2026-07-30 Case39 Original-AC Preregistration

- Exactly the first three frozen DC rows are admitted. Their placements are
  `(0,12,35)`, `(7,18,39)`, and `(1,2,20)`; no post-AC profile, branch, or
  tap substitution is allowed.
- Each row receives zero, far, and one inward fixed-tap original-AC solves.
  At most two rows with physical far and inward points and at least 3%
  preliminary improvement receive matched 300-second zero/far
  confirmations. The maximum is 13 AC calls, with a 1% requested solver
  gap and no Cartesian scan.
- GO requires physical zero, inward, and at least 10-degree far points,
  5% incumbent improvement, 1% lower-bound separation, at most 2% zero/far
  solver gaps, 80% loading, and material cheap-to-expensive generation and
  branch-flow transfer.
- A GO releases only selected load factors and PST placement to a new
  factor-only unchanged Clarabel order-two root. The screened tap,
  objective, bounds, and AC states remain forbidden root/master inputs.
  Ten combined case39 protocol tests pass; the AC result test is skipped
  before execution. Status remains `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case39 Original-AC Result

- The zero-tap first stage terminates all three preregistered profiles as
  exact original-AC `INFEASIBLE` in `12.74`, `16.59`, and `13.46 s`, with
  zero worker failures. The frozen gate requires physical zero, so no far,
  inward, or confirmation call is released.
- The run therefore stops after 3 of the maximum 13 AC calls and `16.72 s`
  wall time. It performs no Cartesian tap scan, strict root, M, B2, formal
  scenario, or finalization.
- This falsifies the strong DC prior without spending the heavy budget:
  DC thermal feasibility omitted the voltage/reactive restrictions that
  invalidate these concentrated-load rows in original AC. The predicted
  `9.6%` to `16.5%` value is not AC evidence.
- The immutable result is `NO_GO / PARTIAL`, SHA-256
  `6fe48cac572fbdf9a91ff11fe8586ec4e751ead7cd88d8776c19bdc250e54abc`.
  Per the preregistered stop rule, this case39 pressure family is frozen;
  no lower-ranked row, tap substitution, root, or master is authorized.
  The four active AC protocol tests pass.

## 2026-07-30 Official Case57 API Four-PST AC Preregistration

- The next candidate removes the custom-load ambiguity entirely. It imports
  unchanged official PGLib-OPF v23.07
  `pglib_opf_case57_ieee__api` from the Active Power Increase benchmark
  group (SHA-256
  `cebfab0abc5daff48b1d58cb9026d11d018e389941c9853c1398d464990e0b76`).
  No project-side load, line, generator, cost, or topology change is made.
- Its zero-tap DC objective is `33896.88` at 100% loading. Allowing bounded
  phase shifts on all cycle branches lowers it by `12.722%`, creating a
  much stronger prior than the rejected custom case57 direction.
- Two and only two four-PST routes are frozen. `strict_transfer` reuses the
  exact prior strict/integrated placement `(7,6,10,8)` and predicts `5.603%`
  value at `(-6,-6,-6,-6)`. `physical_greedy` uses the deterministic
  rank-four placement `(1,15,17,51)` and predicts `12.298%` at
  `(-5,4,2,-6)`. Their cycle-space minimum singular values are `0.4336`
  and `0.3530`.
- One common zero, two far, and two inward original-AC calls run first.
  Passing routes receive one common zero and matched far confirmations, for
  at most eight AC calls. GO retains the prior strict placement whenever it
  passes; otherwise the stronger route may proceed.
- The unchanged 5% incumbent, 1% interval-separation, 2% solver-gap, 80%
  loading, generation-transfer, branch-flow, far-tap, and worker gates
  remain. A GO releases only official case identity and placement to a
  separate factor-only order-two Clarabel root. Five protocol tests pass
  (one result test skipped). Status is `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Official Case57 API Four-PST AC Result

- The common zero point is original-AC physical with objective `36242.46`,
  but its 180-second lower bound leaves an `8.13%` gap. The strict-placement
  inward tap `(-3,-3,-3,-3)` is also physical, objective `35747.22`, with
  a `7.97%` gap.
- Neither registered far tap produces an AC incumbent within 180 seconds.
  The greedy route's inward point also has no incumbent. These are unresolved
  feasibility states, not proofs of AC infeasibility, but the frozen gate
  requires physical far and inward points.
- No confirmation is released. The run stops after five of eight possible
  calls in `360.75 s`, with zero worker failures and no Cartesian tap scan,
  strict root, M, B2, formal scenario, or finalizer.
- The result is `NO_GO / PARTIAL`, SHA-256
  `fd3b173b416f2a041db02ceb71f4e536c2be6fed507f7830125cd372f4cf1217`.
  The official API case supplies a stronger DC mechanism and physical zero
  than the custom migration case, but not the required far AC admission
  under the registered direct-jump routes. No path fallback or root retry is
  authorized. All five protocol tests pass.

## 2026-07-30 Official Case118 API Two-PST AC Preregistration

- The strongest remaining official admission candidate is unchanged PGLib
  v23.07 `pglib_opf_case118_ieee__api` from the Active Power Increase group
  (SHA-256
  `8a2c3bc2f086181a67d786b93397477189563d3c5615fc47c7df063f5a64a7ef`).
  It has 118 buses, 186 branches, cycle rank 69, and no project-side case
  modification.
- Unlike the earlier four-PST base-case118 attempt, this design uses only two
  independent PSTs on branches `(36,50)`. The 13-position domain has 169
  vectors, and a future order-two root would require only 196 anchors rather
  than 1,067.
- The deterministic DC discriminator is unusually strong: all-cycle value
  is `25.971%`; fixed tap `(4,-4)` at exactly 10 degrees gives `15.347%`;
  inward `(2,-2)` still gives `7.713%`. The placement has cycle-projection
  minimum singular value `0.4919` and reaches 100% loading.
- One zero and parallel far/inward original-AC screens receive 300 seconds.
  A physical pair with at least 3% preliminary benefit receives matched
  600-second zero/far confirmations. The maximum is five AC calls.
- GO retains the unchanged 5% incumbent, 1% interval, 2% gap, 80% loading,
  200 MW expensive-bus-12 displacement, 200 MW replacement generation,
  branch-flow, physical, far-tap, and worker gates. It releases only official
  case identity and placement to a separately frozen unchanged Clarabel
  root. Five tests pass (one result test skipped). Status is
  `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Official Case118 API Two-PST AC Result

- All five authorized original-AC calls complete in `1201.37 s` with zero
  worker failures. Zero, inward `(2,-2)`, and far `(4,-4)` all have physical
  incumbents. The far incumbent objective `232355.27` improves the best zero
  incumbent `249614.52` by `6.914%`.
- The matched global bounds do not support that apparent benefit. The best
  zero lower bound is only `176308.68`; zero/far incumbent gaps remain
  `29.37%` and `31.25%`, and the certified far advantage is `-22.45%`.
- The physical mechanism is directionally correct but misses two frozen
  magnitude gates: expensive bus-12 generation falls `175.14 MW` versus the
  required 200 MW, and the largest top-congested-branch flow change is
  `22.86 MVA` versus 30 MVA. Replacement generation rises `213.68 MW`.
- The result is therefore `NO_GO / PARTIAL`, SHA-256
  `20fb910a585524004d594bd94181eef9d7b2c4dcc09d9f2e4fdf3ff313f0335b`.
  It proves a real 118-bus far-tap AC mechanism, but not the registered
  economic certificate. No strict root, M, B2, or finalizer is authorized;
  all five protocol tests pass.

## 2026-07-30 Case57 API Reduced Two-PST Physical Preregistration

- The case118 result exposes a role error in the case admission funnel, not a
  theory change: requiring an external fixed-tap nonconvex Gurobi solve to
  close the final global interval before Kocuk runs duplicates the proposed
  method's certification role. Original AC should certify physics and provide
  feasible upper bounds; unchanged Kocuk-Luo must certify the final lower
  bound, two-percent gap, and economic separation.
- A new, distinct case57 API design uses only PST branches `(1,15)`, whose
  rank-two cycle projection has minimum singular value `0.5109`. Its
  169-vector realistic domain is not expanded, and a future order-two root
  requires 196 anchors.
- The frozen far tap `(-4,3)` reaches 10 degrees and predicts `11.286%` DC
  value; inward `(-2,2)` predicts `7.228%`. The unchanged official benchmark
  receives no project-side case modification.
- The AC gate requires physical zero, inward, and far points, at least 5%
  apparent incumbent improvement, at most 10% admission gaps, 80% loading,
  and material bus-12 displacement, replacement generation, and branch-flow
  transfer. Passing releases only case identity and placement to the
  unchanged no-fallback Clarabel order-two root.
- Final requirements are not relaxed: strict Luo, integrated Kocuk-Luo,
  original AC, independent truth, nonenumeration, benefit above certified
  gap, and M gap at most 2% must all pass. Five tests pass (one result test
  skipped). Status is `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case57 API Reduced Two-PST Physical Result

- The fresh common zero is physical at objective `36242.46` and a `7.62%`
  admission gap. Inward `(-2,2)` is also physical at objective `34669.38`,
  but its gap is `10.44%`.
- The registered 10-degree far tap `(-4,3)` reaches 300 seconds without an
  incumbent. Therefore no apparent far benefit, physical mechanism gate, or
  matched confirmation can be evaluated.
- The run stops after three of five possible calls in `600.72 s`, with zero
  worker failures and no Cartesian expansion, root, M, B2, or finalizer.
- The result is `NO_GO / PARTIAL`, SHA-256
  `4ee918bfe5e314f6b8d1f2c82ec463f6740727f77c0400977a03e9654b81cbb0`.
  Reducing four PSTs to two and the future root to 196 anchors does not
  remove case57's far-tap AC admission failure. This official case57 API
  direction is now frozen without a path or alternate-tap fallback. All
  five protocol tests pass.

## 2026-07-30 Official Case118 API One-PST AC Preregistration

- The user-authorized case14 zero-infeasible rule has already been exercised:
  it found a real far-tap restoration interval, but no overlap with the frozen
  strict Clarabel root. Case14 therefore remains frozen rather than receiving
  another interpolation campaign.
- The next case separates the two publication scale axes. The completed
  case30 row supplies the multi-PST 13-position combinatorial evidence; this
  row asks whether an unchanged official 118-bus network can supply a
  tractable strict and integrated closure.
- Official `pglib_opf_case118_ieee__api` is unchanged. One zero-cost PST is
  placed on cycle branch `36` (`8-30`) with 13 positions, `2.5` degrees per
  position, and range `[-15,15]` degrees. The far and inward AC screen points
  are `6` and `3`; no tap product or alternate candidate is screened.
- Cheap DC admission predicts `9.591%` value at the 15-degree far point and
  `5.030%` at the inward point. The same-network physical zero state from the
  frozen two-PST artifact is reused exactly as an incumbent and warm start;
  it supplies no final lower bound or benefit certificate.
- Two parallel 300-second original-AC calls are authorized. GO requires
  physical inward and far points, at least 5% apparent incumbent improvement,
  at least 95% zero and 80% far loading, 100 MW bus-12 displacement and
  replacement, 10 MVA top-corridor flow change, and zero worker failures.
- A GO releases only official case identity and branch `36` to a separately
  frozen unchanged-Clarabel order-one root. Its 14 anchors are one uniform
  and thirteen fractional core points, not thirteen fixed-tap oracle calls.
  Formal Luo scenarios, M, B2, and finalization remain closed. The final
  benefit, strict/integrated, AC, and nonenumeration gates are unchanged;
  four active protocol tests pass and the pre-run result test is skipped.
  Status is `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Official Case118 API One-PST AC Result

- Both authorized 300-second original-AC solves return physical incumbents
  with zero worker failures. The 15-degree far point has objective
  `238024.56`; inward tap `3` has objective `241019.81`. Their residuals are
  below `7.8e-11` MVA and all audited limit violations are zero.
- Relative to the frozen same-network zero incumbent `249614.52`, the far
  improvement is `4.6431%`, below the preregistered 5% gate. The far point is
  fully loaded and displaces `120.32 MW` of bus-12 generation with
  `131.89 MW` replacement, but its largest change among the ten zero-loaded
  corridors is only `6.18 MVA`, below the 10 MVA gate.
- The result is therefore `NO_GO / PARTIAL`, not a near-pass promoted after
  observation. It stops after exactly two new AC calls and `300.45 s`, with
  no tap enumeration, strict root, formal scenario, M, B2, or finalizer.
- Result SHA-256 is
  `4ba0487ce45392c667da9f3fb4cc77899d97f8433f58ea13b01127ba7c4ca367`.
  The one-PST reduction is frozen. It shows that the physically strong
  118-bus mechanism needs the previously admitted second PST; the next
  credible route is a compute-gated strict root for that already physical
  two-PST placement, not another single-branch AC search.

## 2026-07-30 Official Case118 API Two-PST Order-One Root Preregistration

- The already frozen two-PST AC artifact established physical zero, inward,
  and far points and more than 5% apparent benefit. Its old NO_GO required
  external nonconvex Gurobi to duplicate Kocuk-Luo's final lower-bound role;
  the later frozen role correction removes that admission error without
  weakening any final certificate.
- The root receives a new factor-only profile containing only official case
  identity, branches `(36,50)`, two 13-position domains, `2.5` degrees per
  position, and zero direct tap cost. It contains no screened tap, objective,
  bound, AC state, master incumbent, or formal scenario.
- Before spending the 196-anchor order-two budget, unchanged Clarabel runs
  the complete order-one set: one uniform plus `2*13` block-core anchors,
  totaling 27 fractional cuts versus 169 fixed-tap vectors.
- GO requires all 27 cuts, a finite floor, the existing `1e-4` strict-dual
  criterion, exact selector structure, and zero fixed-tap oracle calls. It
  releases only a separately frozen order-two root, never M directly.
- Any failure freezes the case118 root route. No fallback solver, numerical
  profile, screened anchor, formal scenario, M, B2, or finalizer is allowed.
  Four active protocol tests pass; the result test is skipped. Status remains
  `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Official Case118 API Two-PST Order-One Root Result

- Unchanged default Clarabel constructs all 27 registered fractional cuts and
  a finite floor `182746.7841` in `72.29 s`. Selector width `26`, block sizes
  `(13,13)`, cut count, anchor count, and the 27-versus-169 non-Cartesian
  structural gate all pass with zero fixed-tap oracle calls.
- The root reports both `optimal` and `optimal_inaccurate` anchor solves. Its
  maximum reconstructed primal-dual objective difference is `0.0478254`,
  above the preregistered absolute `1e-4` gate, so the strict-dual predicate
  fails and the 196-anchor order-two root is not released.
- This run is frozen `NO_GO / PARTIAL`, SHA-256
  `5a246cf3e10e1e3219860661b64e7331763d1350d86cfc60fae20ab117c30519`.
  It does not run a fallback, alternate profile, order two, formal scenario,
  M, B2, or finalizer.
- The failure is scale-specific rather than a conic construction failure:
  each recourse cut already subtracts its full reconstructed gap plus the
  frozen scale-aware safety margin, and the existing Kocuk and leaf
  certificates accept the same absolute-or-relative dual criterion. A
  separate preregistration is required before auditing that pre-existing
  relative criterion; this frozen absolute-gate result is not relabelled.

## 2026-07-30 Case118 Order-One Scale-Aware Dual Preregistration

- The absolute-only NO_GO remains immutable. A distinct rerun is registered
  because the frozen Kocuk node and leaf parametric certificates already use
  `absolute <= 1e-4 OR relative <= 1e-6`; those constants predate this
  case118 result and are not fitted to it.
- The exact same factor-only profile, 27 anchors, core weight `0.9`, default
  Clarabel options, recourse equations, dual reconstruction, cut coefficients,
  safety margin, and floor LP are retained. No core solver code is changed.
- The audit records both absolute and scale-normalized gaps. Every cut must
  pass the pre-existing disjunction, remain conservative at its own anchor,
  have a solved status, and reproduce the complete 27-cut structure.
- The cut constant already subtracts the full observed primal-dual difference
  plus `1e-8` relative and absolute safety. The relative branch changes only
  certificate quality classification, not cut validity or support.
- A GO releases only a separately preregistered 196-anchor order-two root.
  No fallback, alternate profile, formal scenario, M, B2, or finalizer is
  authorized. Three active protocol tests pass; the result test is skipped.
  Status remains `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case118 Order-One Scale-Aware Dual Result

- The unchanged 27-anchor run exactly reproduces floor `182746.7841`, the
  same `0.0478254` maximum absolute gap, and the complete selector structure
  in `74.54 s`. No fallback, alternate profile, or fixed-tap oracle is used.
- Maximum scale-normalized gap is `2.6081e-7`, below the pre-existing
  `1e-6` Kocuk/leaf threshold. All 27 cuts pass; zero cuts are rejected.
- Every certified row is conservative at its own anchor. The largest
  normalized dual dominance is `-1.0003e-8`, and the smallest explicit
  certification margin is `0.0018340`.
- The result is `GO_ORDER2_ROOT_PREREGISTRATION`, SHA-256
  `7fba9488f34023cdbb2262be034824b30b747a8da354405a442998bd59099839`.
  It remains `PARTIAL / NOT COMPLETE`: only a separately frozen 196-anchor
  root is released, not a formal scenario or Luo master. All four protocol
  tests pass.

## 2026-07-30 Case118 Two-PST Order-Two Root Preregistration

- The 27-anchor gate passes all scale-aware dual and anchor-conservatism
  checks. Its `74.54 s` runtime projects approximately `541 s` for the
  complete 196-anchor family, so this is a bounded experiment with a strong
  positive prior rather than a blind heavy run.
- The order-two family is exactly `1 + 2*13 + 13^2 = 196` fractional
  product-simplex anchors at core weight `0.9`. None is a one-hot fixed-tap
  oracle, and no screened tap, objective, bound, or AC state enters.
- Default Clarabel, recourse equations, dual reconstruction, full-gap safety
  shift, and the pre-existing `absolute <= 1e-4 OR relative <= 1e-6`
  criterion are unchanged. No fallback or alternate numerical profile is
  allowed.
- GO requires all 196 cuts, finite floor, solved statuses, zero rejected
  scale-aware cuts, and anchor conservatism. It releases only independent
  formal scenario preregistration, never M directly.
- Any failure freezes the 118-bus route. Formal scenarios, M, B2, finalizer,
  and fixed-tap Cartesian expansion remain forbidden. Three active protocol
  tests pass; the result test is skipped. Status remains
  `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case118 Two-PST Order-Two Root Result

- The complete interaction run stops after `110.70 s` when default Clarabel
  raises `SolverError` on an order-two anchor. The failure occurs before a
  complete 196-cut pool or finite order-two floor is formed.
- This is not the scale-aware quality issue from order one: the solver fails
  before a cut can be certified. Structural and scale-aware dual gates both
  fail, while no screened tap or fixed-tap oracle is used.
- The frozen result is `NO_GO / PARTIAL`, SHA-256
  `1b80da2bab76496269e1993a3791d048fa7369b6e6064f9517f3095303a32db1`.
  No alternate profile, solver, fallback, formal scenario, M, B2, or
  finalizer is run. All four protocol tests pass.
- The evidence boundary is now precise: official 118-bus case data support a
  real two-PST far-tap AC mechanism and a healthy complete order-one conic
  root, but not the frozen complete order-two interaction path. It cannot be
  reported as a large-system Kocuk-Luo closure.

## 2026-07-30 Case30 Profile-A Publication-Gap Audit

- The negative case14/case118 campaigns are frozen; another network or
  numerical-profile search is not the highest-value experiment. The existing
  case30 profile-A row already supplies the missing 13-position algorithmic
  core on branches `(0,17)`: two independent factorized selector blocks,
  tap `(4,0)` or ten degrees, strict Luo `PASS`, integrated Kocuk--Luo
  `PASS`, final spatial certificate `PASS`, `0.005613%` gap, selected-tap
  original AC `PASS`, and `39/169` combined fixed-tap access.
- Its raw wrapper is `PARTIAL` solely because two optional partition-reference
  constructions failed. This is not re-labelled inside the immutable result.
  The profile-A preregistration already states that Pareto-row count is
  diagnostic only, and the later project-wide solver policy likewise does not
  make an unavailable strengthening row a correctness failure. All accepted
  rows retain their solver-backed dual and CGLP certificates.
- The remaining publication evidence is therefore narrow: an independent B2
  comparator on the identical factor, followed by a zero-versus-selected
  original-AC benefit certificate. Re-running M, opening a new case, or tuning
  the selector would spend compute on a secondary issue.

## 2026-07-30 Case30 Profile-A Independent B2 Preregistration

- The new B2 protocol reads only the public case30 network, frozen branches
  `(0,17)`, two 13-position domains at `2.5` degrees per step, and the frozen
  profile-A factor. It may not read the completed M artifact, selected tap,
  bounds, cuts, spatial partition, checkpoint, AC state, or any Cartesian
  truth.
- The existing factorized B2 model is unchanged. Gurobi-native reusable pOBBT,
  the factorized 26-binary MISOCP, and original-AC recovery receive four
  cores, respective limits of `1800/3600/1200` seconds, `NumericFocus=3`,
  and a two-percent comparator gap. The 169-point product is analytical only
  and is never materialized.
- PASS requires a finite ordered interval within two percent, a physical
  selected-tap AC row, factorized selector identity, zero tap cost, and zero
  worker failures. B2 far-tap choice and pOBBT failure count are diagnostics,
  not changes to the M theorem. A failed run remains `PARTIAL` and may not be
  retried or retuned.
- The frozen protocol is
  `experiments/case30_13tap_profile_a_b2_preregistration.json`. Four protocol
  tests cover hashes, physical/scenario identity, factorization, and the M
  information firewall. Case and project completion remain false before
  execution and post-B2 benefit finalization.
- The first file-path invocation stopped before imports completed with
  `ModuleNotFoundError: No module named 'experiments'`; no model, solver log,
  output, or scientific result existed. The frozen execution amendment changes
  only repository-root bootstrap and runner identity checks. It preserves every
  physical, mathematical, solver, budget, gate, and firewall field and
  authorizes exactly one corrected run.

## 2026-07-30 Case30 Profile-A Independent B2 Result

- The corrected frozen run builds the intended factorized model: 26 binaries,
  123 quadratic constraints, model fingerprint `0xdedaad05`, four Gurobi
  threads, `NumericFocus=3`, and no M warm start or Cartesian tap table.
- The MISOCP explores `2427` nodes and `79181` simplex iterations in
  `8.67 s`, then terminates `NUMERIC` with no incumbent. The logged best bound
  `6681.52864811` is diagnostic only; no finite B2 interval or original-AC
  recovery can be claimed.
- The result is
  `PARTIAL_CASE30_PROFILE_A_INDEPENDENT_B2_NUMERIC_ERROR`, artifact SHA-256
  `69312594...f0f6a2f`, solver-log SHA-256 `bd6158c8...ebd8ad`.
  Per the frozen stop rule, no retry, retuning, warm start, alternative solver,
  or M injection is authorized.
- This closes the B2 comparator attempt, not the positive M row. The next
  useful task is the separately preregistered post-M zero-versus-selected
  original-AC benefit certificate. It can complete the physical-value claim
  without changing M; B2 remains explicitly `PARTIAL`.

## 2026-07-30 Case30 Profile-A Benefit Preregistration

- The immutable profile-A M row selects `(4,0)` with selected-tap AC upper
  bound `6727.2211164` and M interval
  `[6726.8434870,6727.2211164]`, width `0.3776293`. Strict Luo,
  integrated Kocuk--Luo, final spatial, selected AC, far tap, zero cost, and
  `39/169` nonenumeration gates already pass.
- A single post-M zero-tap original-AC ceiling solve is frozen at
  `7081.2853856 = 6727.2211164/(1-0.05)`. Solver-certified infeasibility of
  that set proves strict relative improvement above five percent and an
  absolute benefit above `354.0643`, over 900 times the M certificate width.
  The prior zero-tap profile-A row is used only to establish physical
  feasibility.
- The solve receives four Gurobi threads, 300 seconds, and a two-percent
  target. No fallback, second ceiling, M rerun, tap change, cut injection,
  numerical-profile change, or B2 completion claim is allowed.
- The frozen protocol and runner are
  `experiments/case30_13tap_profile_a_benefit_preregistration.json` and
  `experiments/run_case30_13tap_profile_a_benefit_certificate.py`.
  Four protocol tests pass. This artifact can establish physical value but
  does not retroactively make the independent B2 comparator complete.

## 2026-07-30 Case30 Profile-A Benefit Result

- The single frozen zero-tap ceiling solve terminates
  `OBJECTIVE_CEILING_SET_INFEASIBLE` in `1.01 s`; there is no fallback or
  second threshold.
- Therefore zero-tap optimum exceeds `7081.2853856`, while the selected
  `(4,0)` AC upper bound is `6727.2211164`. The strict relative improvement
  is above `5%`, and the absolute lower bound `354.0642693` is `937.60` times
  the `0.3776293` M interval width.
- All eleven gates pass: zero and selected AC feasibility, strict/integrated
  Luo--Kocuk, final spatial certificate, ten-degree tap, factorized
  nonenumeration, zero tap cost, and benefit above both thresholds. The
  artifact is `PASS_CASE30_PROFILE_A_BENEFIT_CERTIFICATE`, SHA-256
  `95eaa8d6...1279c15`.

## 2026-07-30 Case30 Profile-A Finalizer Preregistration

- The no-solver finalizer hash-locks the immutable M, benefit, B2, and source
  protocols. It does not rewrite the raw M `PARTIAL` status. Instead it audits
  the intended frozen profile-A policy: accepted dual/CGLP, strict Luo,
  integrated Kocuk--Luo, and final spatial certificates are hard gates, while
  unavailable optional Pareto/reference strengthening is diagnostic.
- Core closure additionally requires the exact case identity, ten-degree
  zero-cost tap, M and AC gaps below `0.5%`, zero missing dual leaves, selected
  and zero original AC, more than five-percent certified benefit, and at most
  `50%` access. The independent B2 numerical failure is checked and retained
  as a separate `PARTIAL` comparator.
- A passing finalizer may claim complete deterministic two-PST 13-position
  Kocuk--Luo/AC/nonenumeration core evidence. It may not claim B2 agreement,
  four-PST 13-position closure, large-network closure, robust multi-scenario
  closure, or project/manuscript completion.

## 2026-07-30 Case30 Profile-A Final Evidence

- The hash-locked finalizer passes all 13 core checks. The result is
  `PASS_CASE30_PROFILE_A_CORE_CLOSURE__B2_COMPARATOR_PARTIAL`, artifact
  SHA-256 `f18e4112...b2f2cee`.
- The complete core row is now explicit: case30, PST branches `(0,17)` on
  cycles, two independent 13-position blocks, zero tap cost, selected tap
  `(4,0)` or ten degrees, interval
  `[6726.8434870,6727.2211164]`, `0.005613%` gap, strict Luo `PASS`,
  integrated Kocuk--Luo `PASS`, final spatial `PASS`, selected and zero
  original AC, and strict benefit above `5%`.
- Nonenumeration is solver behavior rather than an anchor count:
  `39/169 = 23.08%` fixed tap vectors are accessed and the Cartesian product
  is never materialized. The absolute benefit lower bound `354.0643` is
  `937.60` times the M width.
- The independent B2 comparator is not hidden or repaired: it remains
  `PARTIAL_NUMERIC_ERROR` with no incumbent. Hence the paper may use case30 as
  a complete deterministic realistic-range Kocuk--Luo/AC core row, but may not
  claim same-factor B2 agreement. Project completion remains false.
- The joint profile-A evidence suite passes `28/28` tests. Historical source
  hashes for the immutable M run are verified against freeze commit `2f1b9b5`
  when later solver development changed the current worktree copy; no old
  protocol or result artifact is rewritten.

## 2026-07-30 Robust Case30 Certificate-Provenance Audit

- The strongest next publication experiment is not another low-prior case14
  interpolation or a blind case118 run. The frozen four-scenario case30 V4
  row already selects `(4,0)`, closes the M interval to
  `[6721.1956203, 6721.1958160]`, passes its three-node branching
  certificate, has zero missing dual leaves, and touches only `38/169`
  combined tap vectors.
- Its raw strict/integrated statuses are `PARTIAL` even though all accepted
  CGLPs have complete raw-dual coverage. The audit locates a provenance
  mismatch: when an optional leaf-parametric attempt was incomplete, the
  CGLP correctly used the complete raw frontier, but the accepted cut kept
  the original oracle record carrying the irrelevant timeout. The strict
  checker then rejected that record rather than the dual rows actually used.
- `_build_supported_scenario_cglp_cut` now normalizes only this case to the
  existing raw-CGLP oracle view and labels the source as raw fallback. It
  does not alter a coefficient, objective, partition, solver, tolerance,
  selector, or accept an incomplete parametric cut. Complete parametric and
  ordinary raw paths are unchanged.
- A focused three-test regression passes. The complete Luo/leaf-parametric
  suites produce `81` passes and one macOS semaphore sandbox failure; that
  single multiprocessing test passes separately outside the sandbox, giving
  all `82` logical tests plus `179` subtests green.
- This correction creates a high-positive-prior route to the missing
  multi-scenario 13-position closure. A fresh immutable V4 reproduction is
  required; the historical artifact remains unchanged and `PARTIAL`.

## 2026-07-30 Robust Case30 V4 Replication Preregistration

- A single fresh M execution is frozen on the original four-scenario case30
  physical protocol: branches `(0,17)`, two zero-cost 13-position PSTs,
  `2.5` degrees per position, range `[-15,15]`, equal nominal probabilities,
  and total-variation radius `0.1`.
- All V4 numerical controls are unchanged: 21,600-second Luo budget,
  one-percent target, 31 spatial nodes, order-one perspective and fractional
  anchors, full transfer with six optional reference rounds, Gurobi-native
  ordinary OBBT, Clarabel Kocuk/leaf/CGLP, four scenario workers, and the
  zero-tap-first policy. There is no hybrid, new selector, fallback, warm
  start, or historical M input.
- PASS requires strict and integrated statuses, a three-node branching
  certificate, zero missing dual leaves, selected-tap original-AC physics in
  all four scenarios, a far tap of at least ten degrees, a one-percent M
  interval, zero cost/failures, and no more than `50%` combined access.
  Optional reference and Pareto diagnostics do not override these gates.
- This row is designed to add the one missing conjunction: realistic
  13-position physics and strict multi-scenario Luo closure in the same run.
  It does not claim B2 agreement, a fresh robust zero-tap benefit, four PSTs,
  large-network closure, or project completion.
- The frozen registration hash is
  `6c28ed384b35e454ff909cb90fd70a8add72522eccaa6452d4a2c1b51e655ebf`;
  all four protocol tests and the physical/scenario dry validation pass.

## 2026-07-30 Robust Case30 V4 Replication Result

- The single frozen run completes without worker failure. M consumes
  `8039.87 s`; the independent four-scenario selected-tap AC audit adds
  `601.66 s`.
- It exactly reproduces `(4,0)` and
  `[6721.195620286526, 6721.195815958056]`, with
  `0.0000029113%` gap. Strict Luo, integrated Kocuk--Luo, and the three-node
  branching certificate all return `PASS`.
- The proof contains 170 dual-backed and 363 certified-infeasible leaves,
  zero missing dual leaves, 60 CGLP cuts, and over one million
  leaf-parametric dual rows. All four fresh original-AC scenario points are
  physical with residual below `3.3e-11` and zero limit violation.
- The factorized master keeps 26 binaries, never materializes the 169-vector
  product, reads no historical M/B2/truth artifact, and accesses
  `38/169 = 22.49%` combined vectors.
- The generic benchmark row remains `PARTIAL` solely because three optional
  reference constructions failed; this was preregistered as diagnostic.
  Every strict dual, spatial, AC, gap, and nonenumeration hard gate passes, so
  the frozen case status is `PASS_CASE30_ROBUST_V4_CORE`. A fresh robust
  zero-tap benefit and independent B2 remain explicitly unclaimed.
- Artifact SHA-256 is
  `ebe72e5808ea480fb6308eea510e3ba5126003adfa3924809d6c570b3e5c4b1f`.
  Ten protocol/result/provenance tests pass.

## 2026-07-30 Case30 Publication-Evidence Finalizer Preregistration

- A no-solver finalizer hash-locks the robust core, its protocol, the
  deterministic profile-A final evidence, its M artifact, and its finalizer
  protocol. It verifies that both rows use the same case, branches `(0,17)`,
  13-position domain, `2.5`-degree step, zero cost, and selected tap `(4,0)`.
- It additionally proves that profile A is one of the four frozen robust
  scenarios. The deterministic row supplies the certified `>5%` physical
  value; the robust row supplies strict/integrated/spatial/AC/nonenumeration
  closure. These claims are combined without pretending that the robust row
  has a fresh zero-tap benefit.
- B2 partial status, optional-reference diagnostics, lack of four-PST
  13-position closure, and lack of large-network closure remain explicit.
  The frozen finalizer registration hash is
  `3944cf893281592cb2b0ef3a8280df6bb8abd94a4375d45037833a10490021a2`;
  all three protocol tests pass.

## 2026-07-30 Case30 Combined Publication Evidence

- The no-solver finalizer passes all 16 hard checks. Profile A is
  hash-verified as one of the four robust scenarios; both rows share the
  exact network, PST placement, 13-position domain, `2.5`-degree step, zero
  direct cost, and selected tap `(4,0)`.
- The resulting evidence pair now supports a clean paper statement:
  deterministic profile A proves a ten-degree choice and `>5%` original-AC
  value, while the four-scenario row proves strict/integrated Kocuk--Luo,
  branching, AC physics, and `38/169` factorized nonenumeration on the same
  physical setting.
- Status is
  `PASS_CASE30_DETERMINISTIC_VALUE_AND_ROBUST_CORE__B2_PARTIAL`.
  Artifact SHA-256 is
  `a90462e1f370f85f5cdc9e582861b865078581a517149917d657d52617ffc393`.
- The boundary remains explicit: no fresh robust zero-tap benefit,
  independent B2 agreement, four-PST 13-position closure, large-network
  closure, or project/manuscript completion is claimed.

## 2026-07-30 Case14 Zero-Infeasible Strict Bridge Preregistration

- The user-authorized case definition now permits zero tap to terminate
  exactly `INFEASIBLE`. The claim is therefore AC feasibility restoration
  plus dominance over the best robustly feasible deterministic near tap; no
  percentage improvement over an undefined zero objective is used.
- This does not repeat the rejected case14 partition, localized-Q,
  active-scale, targeted-P/Q, or conditioning families. It returns to the
  root-compatible placement `(0,1,2,7)` and the pre-existing alpha `1.00825`
  training row, which has a physical ten-degree far tap
  `(-3,-4,-1,-1)`, `4/8` and `5/16` early-master width, and about `0.808%`
  far-over-best-early value.
- A new held-out seed `2026073007` with jitter weight `0.0005` is frozen
  before formal execution. The generated factor-only scenario artifact may
  be read by a later master; AC outcomes, taps, objectives, bounds, and states
  may not.
- The compute gate is deliberately staged. First run exactly 54 original-AC
  solves at a `0.2%` gap for zero, the first sixteen postzero master points,
  and the far sentinel in three scenarios. Passage requires exact zero
  infeasibility, robust far physics, `4/8` and `5/16` width, at least `0.6%`
  observed far advantage, and a strictly positive early-lower-minus-far-upper
  margin.
- Only an AC pass releases three unchanged default-Clarabel order-two roots.
  Each must return 1067 certified anchors/cuts, selector width 52, maximum
  audited dual gap at most `1e-4`, and strict nonenumeration relative to
  28,561 combinations. A double pass authorizes only a separate V4 M
  preregistration with a `0.5%` target; M, B2, and finalization remain closed.
- Runner/preregistration SHA-256 values are
  `1beb95260c37c6af2ec84144194fb04c35f0fcb61fb58b11e97125e6387d3b4d /
  587a38657ac60da88ef12a63fabe6a684d2b23b4516f5293acb75b2052bc7870`.
  Current status is `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case14 Zero-Infeasible Strict Bridge V1 Result

- All 54 preregistered original-AC calls finish in `46.87 s` with zero
  worker failures. The far tap is physical in all three scenarios at
  `83.77%-83.86%` maximum loading, and exactly the same five deterministic
  early taps are robustly physical, satisfying `4/8` and `5/16`.
- The far robust upper bound beats the best early robust upper bound by
  `0.8197%`. More importantly, the best early robust lower bound exceeds the
  far robust upper bound by `23.8638`, so the economic ordering is
  solver-backed rather than an artifact of incumbent gaps.
- The frozen V1 AC gate returns `NO_GO` solely because it required zero tap
  to be exact infeasible in all three scenarios. The anchor scenario is exact
  `INFEASIBLE`; both jitter scenarios are solved physical. Every other
  physical, width, loading, dominance, cost, and worker check passes. The
  preregistered runner correctly does not execute any order-two root.
- For a common first-stage decision, one enforced infeasible scenario is
  already sufficient to make zero absent from the robust feasible set. The
  all-scenario condition was therefore stronger than the mathematical model,
  not a requirement of Luo or Kocuk. V1 remains immutable `NO_GO`; a separate
  semantic-correction preregistration may reuse only its hash-locked AC
  certificate and factor-only scenario artifact to authorize the unchanged
  root.
- Scenario/result/GO artifact SHA-256 values are
  `28c5d91c1cd1b096f155c3aee04a75333e2d1617ac25146669e933e14620d5f0 /
  30ee2cc3a54557716307f68895148913195cb2a7e413786db704b1eb503b12bf /
  de6751d47cced42cb9670abf32487219de1f99c043efef045429347fe688ee96`.
  No M, B2, or closure claim is released.

## 2026-07-30 Case14 Corrected Robust-Feasibility Root Preregistration

- V1 is retained byte-for-byte as `NO_GO`. A separate V2 registration applies
  the model-correct condition: because the four PST decisions are common to
  all scenarios, one exact-infeasible enforced scenario is sufficient to
  exclude the all-zero first-stage vector.
- V2 verifies before solving that the sole false V1 predicate is the
  all-scenarios-zero condition, all three zero rows are resolved without
  worker failure, at least one is exact `INFEASIBLE`, every other V1 AC gate
  is true, and the frozen scenario file contains no screened tap, objective,
  bound, state, or master information.
- The only numerical work is the previously unopened unchanged root:
  three default-Clarabel order-two solves, expected 1067 anchors/cuts each,
  selector width 52, dual gap at most `1e-4`, no fallback, and no Cartesian
  expansion. The root receives only the factor-only scenario artifact.
- A pass releases only a separate V4 M preregistration with a `0.5%` target.
  Runner/preregistration SHA-256 values are
  `5e0f75327a70e5009c4ad9b39c1c553b0cdd5ea9f18f88069bc9bb01d86cd471 /
  2339f9fadd5cf00c50350d30fc717e6b7dfbe49caa5ceefb0b5712265d997419`.
  Current status remains `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case14 Corrected Robust-Feasibility Root Result

- Every semantic-correction check passes: V1 remains immutable `NO_GO`, its
  root was not executed, only the overstrong all-scenario-zero predicate was
  false, all zero rows are resolved, the anchor proves exact infeasibility,
  and the root reads only the factor-only scenario artifact.
- All three default-Clarabel solves form finite floors with exactly 1067
  anchors/cuts, selector width 52, four 13-level blocks, and no Cartesian
  expansion. Structural and nonenumeration gates pass.
- The anchor and first jitter roots return `PASS`, with maximum audited dual
  gaps `7.2314e-5` and `6.1789e-5`. The second jitter root returns
  `SOLVER_WARNING`: its gap is `2.18292e-4`, above the frozen `1e-4`
  threshold.
- The registered result is therefore `NO_GO / PARTIAL`. No fallback,
  alternate seed, numerical profile, threshold weakening, M, B2, or
  finalizer is opened. Allowing zero infeasibility solved the physical case
  design problem but did not create complete overlap with the strict
  order-two Clarabel region.
- Result/GO SHA-256 values are
  `2c1bce0bc510d0d32fd8c25f1219044addf00949c8f9ffba9f34608c16d10e39 /
  43f2f83f3a0f017fad8677cb4605d694e036f4f0ebc800bf64c587367ff2fe2a`.
  Case14 4-PST by 13-position closure remains `PARTIAL / NOT COMPLETE`.

## 2026-07-30 TPWRS Case-Evidence Matrix

- The current immutable evidence was reorganized by scientific claim rather
  than chronology. Complete rows now cover exact four-PST identity on case14,
  robust strict/integrated closure on case14 and case57, causal transfer
  ablations, and deterministic plus four-scenario 13-position closure on
  case30.
- The matrix identifies network scale as the primary remaining reviewer risk:
  the largest complete strict/integrated row has 57 buses. Four-PST by
  13-position closure and the case30 B2 comparator remain secondary
  boundaries because their constituent algorithmic factors are already
  closed in separate rows.
- A scale-isolation experiment was therefore designed on official case118
  rather than reopening the frozen case14 numerical boundary.

## 2026-07-30 Case118 Three-Level Scale Gate

- The preregistered training gate uses four cycle PSTs on branches
  `(105,162,104,154)`, physical angles `{-6,0,+6}` degrees, zero direct cost,
  and 81 analytical first-stage combinations. It runs 13 factorized
  order-one root anchors and six immutable fixed-tap original-AC points; it
  makes no master call and never expands the Cartesian product.
- All 13 Clarabel root cuts solve and pass the existing Kocuk
  absolute-or-relative dual criterion. The root floor is `93312.8565953`,
  maximum relative dual gap is `2.4359e-7`, and all selector and
  nonenumeration counts are exact.
- The physical/economic admission gate fails. The best resolved nonzero point
  is `(-6,6,6,-6)` with objective `98376.8109378`, which is `1.1965%` worse
  than the physical zero objective `97213.6073951`. The root-to-best-nonzero
  interval is `5.1475%`, just above the frozen `5%` threshold. Two other
  registered points return no incumbent within 120 seconds; they are not
  treated as infeasible.
- Status is `NO_GO / PARTIAL`. The sparse route is frozen without candidate
  additions, longer AC solves, threshold changes, M, B2, or finalization.
  The result localizes the failure to the sparse physical domain, not to the
  factorized 118-bus root. Artifact SHA-256 is
  `a62bb1c119eb508cd73ef4b952129db344b5193b8c37d3e52f138212a5ad0dfd`.

## 2026-07-30 Case118 Full-Domain Trajectory Preregistration

- A distinct 1800-second gate restores the complete four-PST by 13-position
  domain on the same official case118 placement. This is not a retry of the
  sparse domain and does not reinterpret its `NO_GO`.
- Positive prior is limited but concrete: the pre-existing B2 row reaches
  `0.411%` at a physical nonzero tap, while the old 300-second M row ends at
  `3.842%` after only one oracle and before any CGLP. The new gate therefore
  asks whether unchanged V4 produces a complete strict cut chain and a
  materially improving bound trajectory.
- Passage requires strict and integrated `PASS`, at least one CGLP, zero
  missing dual leaves, physical nonzero AC, no Cartesian expansion, lower
  bound at least `95000`, and gap at most `2.5%`. A pass would release only a
  separately frozen one-percent formal M with a final branching certificate.

## 2026-07-30 Case118 Trajectory Execution Amendment

- The first entry attempt stops before any solver, master, AC call, or output
  because the resource API forbids combining `comparison_core_budget=4` with
  explicit worker/backend/thread arguments.
- The immutable V1 protocol and runner are retained. A V2 execution amendment
  removes only the redundant explicit arguments. Existing resource logic
  deterministically derives the same registered one sequential worker and
  four AC threads from one active scenario and the four-core budget.
- No model, domain, solver, cut family, tolerance, wall budget, firewall, or
  decision gate changes.

## 2026-07-30 Case118 Full-Domain Trajectory Result

- The amended single execution finishes in `1802.86 s`. It selects the
  physical nonzero tap `(-6,-6,6,-6)` with interval
  `[94660.6917638,98635.6693312]`, or `4.02996%`.
- The algorithmic chain is real rather than a root smoke test: strict Luo and
  integrated Kocuk--Luo both pass; 74 CGLPs use 8 dual-backed leaves with zero
  missing leaves; the selected AC residual is `7.86e-11` with zero limit
  violation. It uses 5 complete oracle vectors and 10 combined vectors out
  of 28,561.
- The registered compute gate nevertheless fails because the gap exceeds
  `2.5%` and the lower bound `94660.69` is below `95000`. No final branching
  certificate was requested in this training trajectory. One optional
  partition reference, five ordinary OBBT attempts, and one selected-
  perspective attempt time out or fail, while accepted strict rows remain
  complete.
- The recorded `master_reused=false` is a nonbinding diagnostic caused by
  comparing logical solves with lower-level reoptimizations. The binding
  persistence condition, one master model build, passes. It does not change
  the `NO_GO`, which already follows from both substantive bound gates.
- The complete case118 direction is frozen without a longer formal run,
  threshold weakening, B2 rerun, or finalizer. Gate/full/report SHA-256 values
  are
  `202b135d246689600dbbe2f550643a64363480bd918fa2b407ddaeef1405894d /
  3e3dbf47d8a1a79a9191939e01de03f6837062df016a53b30da129972299b590 /
  86dcddd9ac011b4b170dbaae11db3cc91d3b54413dfb761b88cb93e21bf9cf85`.

## 2026-07-30 Case14 Fresh Two-Scenario Bridge Preregistration

- The revised user scope explicitly permits exact zero-tap infeasibility.
  This changes physical case admission only; the four zero-cost PSTs, 13
  positions at 2.5 degrees, original AC equations, Kocuk construction, Luo
  aggregation, cuts, and solver ownership remain unchanged.
- Existing case14 evidence already proves the relevant physical mechanism:
  the frozen ten-degree tap `(-3,-4,-1,-1)` restores AC feasibility at the
  anchor and dominates the robustly feasible early-master points. The prior
  three-scenario root gate produced two strict roots and one held-out
  `2.183e-4` dual-gap warning. Repeating load interpolation is therefore not
  the principal experiment.
- One bounded new bridge pairs the frozen anchor with exactly one fresh
  held-out draw from seed `2026073011`, selected by index before its factors
  or outcomes are opened. The two-scenario ambiguity set has nominal
  probabilities `(0.5,0.5)` and total-variation radius `0.1`.
- The original-AC gate makes exactly 36 calls: zero, the immutable first 16
  postzero factorized-master points, and the far sentinel in both scenarios.
  It accepts zero only as a resolved physical point or exact infeasibility
  certificate and requires the common first-stage zero vector to be excluded
  by at least one scenario. Far physics, `4/8` and `5/16` early width, 75%
  loading, and solver-backed near dominance remain mandatory.
- Only AC PASS opens two unchanged Clarabel order-two roots. Each must return
  1067 cuts, exact 52-selector structure, and maximum audited dual gap at most
  `1e-4`, without constructing 28,561 tap combinations. A double PASS
  authorizes a separately preregistered pure-V4 M run with a one-percent
  target; it is not closure by itself.

## 2026-07-30 Case14 Fresh Two-Scenario Bridge Result

- The only registered execution completes in `793.58 s` and returns
  `GO_M_PREREGISTRATION`. All 36 original-AC calls resolve with zero worker
  failures. The anchor exactly excludes zero; the new held-out row resolves
  zero physically. This is precisely the revised common-first-stage
  zero-infeasible admission, not a failed zero solve.
- The frozen ten-degree tap is physical in both scenarios at loading ratios
  `0.837671` and `0.838336`. Exactly five of the first sixteen deterministic
  postzero points are robustly physical. The far tap beats the best robust
  near upper bound by `0.814782%`, and the solver-backed conservative margin
  is `23.844108`.
- Both unchanged Clarabel order-two roots pass. Each produces exactly 1067
  cuts on 52 selectors without Cartesian materialization. Maximum audited
  dual gaps are `7.23145e-5` and `6.49912e-5`, both below `1e-4`.
- Scenario/result/GO SHA-256 values are
  `8d3be71f8af39934993248d8b72d1476ed78422d9e6c2bf761fdb32ba61208c6 /
  afb5fedbf2f084515e9c8947c5a41ff6b8060885917caae894b98669d5afb654 /
  4f2fe3d38683ed63ae0c0ba50d7dac54d5bb91c4205d2789bbc4882a95ee8aa9`.
  The result remains `PARTIAL / NOT COMPLETE`; only a separately frozen M
  run is now authorized.

## 2026-07-30 Case14 Fresh M Trajectory Preregistration

- A historical case14 four-PST M row ended at a large gap before the current
  persistent-master, reused-Gurobi-OBBT, and complete-transfer implementation.
  The strict bridge is now positive, but that does not by itself justify a
  six-hour run. A one-hour complete-M trajectory is therefore the registered
  compute discriminator.
- The trajectory reads only the factor-only two-scenario artifact and the
  boolean/hash GO gate. It cannot open the bridge AC/root result, training
  truth, screened far tap, prior M/B2 artifact, or Cartesian tap product.
- The solver architecture remains pure V4: full transfer for six rounds,
  order-one perspective and fractional reanchors, reused native-Gurobi
  ordinary OBBT, and Clarabel Kocuk/leaf/CGLP/Luo. It uses four cores,
  3600 seconds, a one-percent internal target, 31 spatial nodes, and no final
  branching certificate.
- Passage requires a selected tap of at least ten degrees, gap at most 10%,
  strict and integrated PASS, at least one CGLP, a complete dual frontier,
  physical AC, no worker failure, one persistent master build, and at most
  50% combined tap access. GO releases only a separately preregistered
  six-hour formal M with a final branching certificate; trajectory state
  cannot be transferred.

## 2026-07-30 Case14 Fresh M Trajectory Execution Incident

- The full frozen solver budget completes and writes the immutable benchmark
  and report before the V1 postprocessor fails. The completed M row has no
  incumbent and therefore an empty `tap_vector`; the expression
  `max(abs(tap))` raises `ValueError` while constructing the gate.
- This is a postprocessing defect, not a solver crash. The benchmark records
  3601.13 seconds, 235 master iterations, 472 scenario calls, and 236
  distinct tap vectors. It has finite lower bound `2407.2188` but no upper
  bound, no selected tap, strict/integrated status `PARTIAL`, zero CGLP cuts,
  and two missing dual leaves. A formal run is substantively ineligible
  regardless of the gate-writing exception.
- A V2 postprocessing-only amendment is frozen. It cannot rerun a solver or
  rewrite the benchmark/report; it maps an empty tap and null upper-bound,
  gap, and AC fields to failed original checks and writes a new V2 gate.
  Benchmark/report SHA-256 values are
  `105048ad71e705a7f5f1dbecccfd85548323037c9454ea52f20f386e5f7d0d0e /
  8d0aff395911c4d55d98e8ca5073da215e3d9d8127c20bdb36bfb983b2b117f1`.

## 2026-07-30 Case14 Fresh M Trajectory NO-GO

- The V2 postprocessor applies the original gates to the immutable result and
  writes `NO_GO`. Failed checks are finite interval, gap, far selection,
  strict Luo, integrated Kocuk-Luo, complete CGLP, complete dual frontier,
  and original AC. No formal M, B2, or finalizer is authorized.
- The trajectory preserves the structural controls: one master build, zero
  worker failures, factorized selectors, and only `236/28561 = 0.8263%`
  combined tap access. Those facts do not constitute nonenumerative closure
  because the run has no incumbent and uses 235 individual feasibility
  no-goods while producing no CGLP.
- The principal blocker is now isolated. The physical/root bridge proves a
  robustly feasible far region exists, but a common zero-infeasible scenario
  deprives the unchanged M path of an initial upper bound; its current
  feasibility information does not transfer strongly enough to locate that
  region within the bounded run.
- V2 gate SHA-256 is
  `f9a6998ee2c24e3d932b61d6639213722cd0fac14ad5b292ae68bac89ff5b5b3`.
  Status remains `PARTIAL / NOT COMPLETE`. Extending the same trajectory to
  six hours would repeat one-at-a-time exclusion rather than address the
  demonstrated blocker.

## 2026-07-30 Case14 Deterministic Causal-Ablation Preregistration

- The next experiment does not search another load or tap. It keeps the sole
  fresh draw `formal_seed2026073011_draw01`, whose row index was fixed before
  AC/root outcomes, and removes only the zero-infeasible anchor from the
  scenario set.
- This is the direct causal test suggested by the two-scenario NO-GO. The
  deterministic M must solve zero afresh and receives no precomputed zero,
  far tap, objective, bound, AC state, trajectory state, or Cartesian truth.
  The network, four cycle PSTs, 13 positions, 2.5-degree step, zero cost,
  pure-V4 transfer path, Gurobi/Clarabel ownership, and all cuts are unchanged.
- A bounded 1800-second trajectory uses four cores and the same substantive
  gates: at most 10% gap, selected tap at least ten degrees, strict and
  integrated PASS, at least one CGLP, zero missing dual leaves, physical AC,
  one master build, and at most 50% combined access.
- GO would authorize only a separately preregistered six-hour deterministic
  M with a final branching certificate. NO-GO would show that four-by-thirteen
  master strength remains the blocker even after restoring an initial finite
  upper bound.

## 2026-07-30 Case14 Deterministic Causal-Ablation Result

- The immutable 1800-second run returns `NO_GO`, but it cleanly separates the
  two blockers. A physical zero incumbent exists immediately, so strict Luo,
  integrated Kocuk-Luo, 58 CGLPs, the complete leaf-dual frontier, and
  original AC all pass. There are zero missing leaves and zero worker
  failures.
- The global interval remains weak: M retains tap `(0,0,0,0)` with
  `[2407.14654,3481.61721]`, or `30.8613%`. It executes three master
  iterations and three oracle calls, and touches only six distinct vectors.
  The far-selection and ten-percent trajectory gates fail.
- Therefore the zero-infeasible anchor explains the preceding absence of an
  incumbent, but removing it does not solve the four-PST by 13-position
  master-strength problem. The binding publication boundary is cross-tap
  lower-bound migration: a complete local dual/CGLP chain still does not lift
  unvisited far taps enough to move the master away from zero.
- Benchmark/report/gate SHA-256 values are
  `e1db4eaa78e4979c31dc3948bae0274106a7e65181ccb05a0e74ed5435a40b9b /
  2628f1888043e8d0abad2c4a679756df2f756f00b83a30d694c32c2eb2edca6f /
  08a06497caea7acaaf06f6168fdab7502ed01ab698e2564f58b45c56031257f2`.
  No six-hour formal M, B2, or finalizer is authorized.

## 2026-07-30 Case14 Revised-Scope Freeze

- The user-authorized zero-infeasible freedom has now been exercised through
  physical screening, independent held-out scenario generation, strict
  order-two roots, a two-scenario M trajectory, and a deterministic causal
  ablation. It improves the physical case design but does not produce a
  four-PST 13-position closure.
- No further case14 load interpolation, selector fallback, solver change,
  longer trajectory, B2, or finalizer has positive preregistered support.
  The paper keeps complete case30 realistic-range core evidence and reports
  case14 as a mechanistically localized boundary.
- The manuscript compiles to 12 pages without overfull boxes or undefined
  references. `experiments/verify_tpwrs_release.py` still returns
  `PASS_FROZEN_ARTIFACT_INTEGRITY` with all eight checks true; the immutable
  V1 release manifest remains a historical freeze while E15--E17 in the
  asset register record post-freeze evidence.

## 2026-07-30 Case14 Causal Boundary Elevated into Main Results

- The manuscript now states explicitly what the revised case14 experiment
  contributes beyond the positive case30 closure and the partial case118
  scale row. The fixed physical/root gate rules out a poor far-tap design and
  invalid conic roots; the paired M trajectories then separate
  feasible-island discovery from cross-tap lower-bound migration.
- The two immutable trajectory rows are included in the main boundary table:
  the zero-infeasible pair touches 236 vectors without an incumbent or CGLP,
  while the retained fresh scenario restores strict/integrated/AC PASS and
  58 CGLPs after six combined touches but remains at a `30.861%` interval.
  Both remain visibly `PARTIAL`.
- The same causal statement is synchronized in the contribution list,
  limitations, and conclusion. The compact integration preserves the
  12-page manuscript; visual inspection of pages 9--11 shows no clipping,
  overlap, or unreadable table content, and the log has no overfull box,
  undefined reference, or undefined citation.

## 2026-07-30 Post-Case14 Compute Decision

- The case inventory was re-audited before authorizing another experiment.
  There is no remaining candidate with both required pieces of positive
  prior: an independently screened original-AC far-tap mechanism and an
  unchanged factorized conic root.
- The failure modes are already localized rather than merely underfunded:
  case57 fails confirmed far-tap AC value, RTS-24 fails its strict root,
  case39 fails original-AC admission, case14 fails four-PST cross-tap
  migration, and case118 fails the complete interaction root or final gap.
- Consequently no heavy M, B2, finalizer, longer trajectory, or additional
  interpolation is authorized. A future case may enter only after passing
  both cheap gates without sending screened tap truth into M. Until then,
  claim/integrity review has higher expected publication value than more
  solver time.

## 2026-07-30 New Case14 Zero-Admissible Root-Order Preregistration

- The user reopens new case14 design with zero-tap feasibility optional.
  Exact original-AC `INFEASIBLE` is admissible; timeout, missing incumbent,
  and worker failure remain unresolved. Lines, generator data and costs,
  topology, four zero-cost PSTs, 13 positions, Kocuk, Luo, cuts, and solver
  ownership are unchanged.
- This does not repeat the previous physical-only interpolation. That
  trajectory touched 236 vectors without an incumbent because its feasible
  island did not align with the actual cut-bearing master. The new
  discriminator freezes the 32 taps ranked by the unchanged 53-cut
  order-one perspective root before opening any AC label.
- A 21-point interpolation between the frozen physical-zero fresh row and
  exact-zero-infeasible anchor first locates the smallest registered
  restoration boundary. Only that row receives the 32 root-ranked AC checks.
  The complete bound is 75 original-AC calls and no Cartesian expansion.
- GO requires a physical root-ranked point within the first eight, at least
  8/32 physical ranked taps, at least two ten-degree far taps, material
  loading, and solver-backed far-over-near ordering. It authorizes only a
  separately preregistered held-out formal scenario and unchanged AC/order-two
  gate. M, B2, and finalization remain forbidden at this training stage.
- The preregistration is
  `experiments/case14_13tap_zero_infeasible_root_order_boundary_preregistration.json`;
  all three protocol tests pass. Status remains
  `PARTIAL / NOT COMPLETE`.

## 2026-07-30 New Case14 Root-Order Screen Result

- All 42 boundary AC calls resolve with zero worker failures in a total
  `57.73 s` run. Zero is physical through interpolation weight `0.30` and
  terminates exactly `INFEASIBLE` from `0.35` onward. The ten-degree sentinel
  remains physical throughout; at the retained `0.35` row its maximum loading
  is `83.8103%`.
- The unchanged order-one root forms exactly 53 cuts on four 13-level blocks,
  but returns `SOLVER_WARNING`: maximum audited dual objective gap is
  `2.18618e-4`, above the frozen `1e-4` gate.
- The runner therefore does not construct or AC-test the 32 root-ranked taps.
  This is the intended firewall and stop rule, not missing data. No formal
  scenario, M, B2, or finalizer is authorized.
- Status is `NO_GO / PARTIAL`. Result SHA-256 is
  `3220fa4bb85c7986bf2fa5b895690d38705e1d2102d2fce0ab30b0f1d3e04232`.

## 2026-07-30 Case14 Zero-Infeasible Root Atlas Preregistration

- The first root-order screen failed only at its strict order-one root. A
  bounded atlas now distinguishes a local warning from incompatibility across
  the complete already certified zero-infeasible interval.
- The `w=0.35` root is reused unchanged. Exactly thirteen new default-Clarabel
  roots are registered at `w=0.40,0.45,...,1.00`, for at most 689 anchor
  solves. No boundary AC call is repeated.
- The smallest strict weight, selected before any ranked AC label is opened,
  may evaluate 32 root-master ranks plus the frozen sentinel. No strict root
  means immediate `NO_GO`; a ranked-gate failure also stops before a formal
  scenario or M.
- The model, thresholds, solver ownership, four-PST 13-position domain, and
  zero tap cost are unchanged. Six combined protocol tests pass. Status
  remains `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case14 Root Atlas Execution Amendment

- V1 terminates after the roots and before ranked AC while adding the first
  strict root to its diagnostic persistent master. It writes no result
  artifact, so the incident is neither GO nor NO-GO.
- Diagnosis at `w=0.40` confirms a strict unchanged root: 53/53 cuts and
  maximum dual gap `1.54986e-5`. Every raw value is finite and moderately
  scaled. The defect is the training runner's direct row wrapper.
- The existing production `_initial_master_cuts` path accepts the same root,
  solves the persistent master optimally, selects `(0,0,-6,0)` after excluding
  zero, and reports zero cut violation.
- V1 and its incident remain immutable. A separately frozen V2 reruns the
  complete atlas and substitutes only the production deterministic Luo
  aggregation. Profiles, roots, gates, thresholds, AC protocol, solvers, and
  firewalls are unchanged. Nine combined protocol tests pass before rerun.

## 2026-07-30 Case14 Root Atlas V2 Result

- V2 completes in `273.55 s`. Twelve of thirteen new order-one roots are
  strict; the predeclared first is `w=0.40`, with 53/53 cuts and maximum dual
  gap `1.54986e-5`. Root numerical compatibility is therefore not the current
  blocker.
- The production factorized master ranks exactly 32 taps without Cartesian
  expansion. Every rank fixes PST 3 at `-6`; all 32 original-AC solves return
  exact `INFEASIBLE`, with zero worker failures. The frozen sentinel
  `(-3,-4,-1,-1)` remains physical at objective `3295.3508`.
- The result directly explains the earlier no-incumbent trajectory: the
  root lower-bound basin and physical restoration island are disjoint. This
  is a case-design problem, not insufficient wall time and not a reason to
  weaken the strict dual gate.
- Status is `NO_GO / PARTIAL`; no held-out scenario, order-two gate, M, B2,
  or finalizer is authorized. Result SHA-256 is
  `ef9bc003dc5018a813e5e8e824741fc260bd5791e6e6320329a13fd865f4bb3a`.

## 2026-07-30 Case14 Bus-3 Corridor Alignment Preregistration

- The root atlas identifies a concrete case-design mismatch: branch-2
  `-15°` dominates the root ordering, but current load at bus 3 is suppressed
  and every point on that ranked face is AC-infeasible.
- The new mechanism moves a registered share of active demand from all other
  positive-load buses to load-only bus 3 while preserving total active demand
  before a common total scale. This makes the root-preferred bus-2-to-bus-3
  PST direction physically meaningful without changing network or algorithm.
- A 25-profile DC grid costs 50 LPs and retains at most four rows. Only strict
  53-cut roots freeze their first 16 AC-blind master ranks; at most 76
  original-AC calls can follow.
- GO requires early root-ranked AC feasibility, physical `-15°` root face,
  far loading, and solver-backed five-percent zero or two-percent near-tap
  value. It authorizes only an independent formal scenario, not M.
- Six focused protocol tests pass. Status remains
  `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case14 Bus-3 Corridor Alignment Result

- The 50 registered DC LPs finish in `0.036 s`. The root-aligned
  `(0,0,-6,0)` face is feasible only at the least stressed profile
  `(scale,transfer)=(1.10,0.10)`, where it reaches `97.696%` loading but has
  no cost advantage over zero.
- At every stronger transfer or load scale the root face is DC-infeasible.
  All profiles with infeasible zero also have infeasible root face. Thus
  moving demand toward bus 3 strengthens the wrong-sign saturation rather
  than creating a restoration corridor.
- No candidate reaches the predeclared retention stage, so zero Clarabel
  roots and zero original-AC calls run. This is a high-value cheap NO-GO,
  not missing downstream evidence.
- Status is `PARTIAL / NO_GO`; no formal scenario or M is authorized. Result
  SHA-256 is
  `7fb44408fd866dc222c6c918ebcdefbbe74e6c1b97efdb2d81cde7e0658f5114`.

## 2026-07-30 Case30 Profile-A Physical Mechanism Preregistration

- The independent pre-submission review finds no mathematical P0. Its sole
  domain-level P1 is that the realistic-range case proves value without
  explaining the congestion, loop-flow, loss, and redispatch mechanism.
- The repair freezes exactly two sequential original-AC solves on profile A:
  zero and the already certified selected tap `(4,0)`, corresponding to
  `(0°,0°)` and `(10°,0°)` on cycle branches 0 `(1-2)` and 17 `(12-15)`.
- No tap search, M/B2 rerun, spatial tree, CGLP, or cut construction is
  allowed. The independent objective-ceiling certificate remains the sole
  authority for the greater-than-five-percent claim.
- Each solve has four threads, 600 seconds, and a two-percent gap target.
  Physical balance/limits, generation-loss identity, at least 5 MW
  redispatch, and at least 5 MVA branch-flow change are mandatory.
- Two focused protocol tests pass. Status remains
  `PARTIAL / NOT COMPLETE` before execution.

## 2026-07-30 Case30 Profile-A Physical Mechanism Result

- The exactly two registered original-AC solves both pass. Zero returns
  objective `8225.796719`, gap `1.9680%`; `(4,0)` returns objective
  `6727.221116`, gap `1.9377%`. Both have zero limit violation and the
  selected maximum balance residual is `3.2742e-11`.
- The `+10°` first PST relieves its binding bus-1--2 branch from `100%` to
  `93.912%` loading and redirects flow through bus 1--3--4: branch 1 rises
  from `53.540%` to `93.145%`, and branch 3 from `56.346%` to `98.452%`.
- The lower-cost bus-1 generator rises by `52.042 MW` to its `271 MW` limit;
  the higher-cost bus-2 unit falls by `47.090 MW`. Losses increase by
  `4.952 MW`, so congestion-relieving redispatch, not loss reduction, is the
  physical source of the cost improvement. The second PST stays at zero and
  changes branch-17 active flow by only `0.799 MW`.
- The feasible-incumbent objective difference is `18.218%`, reported only as
  interpretation. The independent objective-ceiling artifact remains the
  authority for certified benefit greater than five percent.
- Status is `PASS_CASE30_PROFILE_A_PHYSICAL_MECHANISM`, claim scope is
  `POST_M_FIXED_TAP_ORIGINAL_AC_PHYSICAL_INTERPRETATION_ONLY`, and no result
  enters M, B2, a cut, or tap selection. Result SHA-256 is
  `861527a887cf3ccfacbff4ae240f1ffd1cea95b03fd307985f89d3365c30d953`.

## 2026-07-30 Revision-2 Reproducibility Freeze

- Preserve the existing V1 manifest byte-for-byte as the E1--E14 base.
- Build a separate V2 extension over E15--E18, including positive case30
  closure/mechanism evidence and negative case14/case118 boundaries.
- Freeze the current manuscript, asset register, evidence matrix, mathematical
  model, project log, revision log, and independent review at one git commit.
- The V2 verifier must revalidate V1, all V2 hashes, and exact PASS/PARTIAL
  semantics. It does not execute a solver and does not claim public release.

## 2026-07-30 Case14 Zero-Infeasible Root-Placement Preregistration

- The new case14 row no longer requires zero-tap original-AC feasibility.
  Exact `INFEASIBLE` is admissible; timeout, missing incumbent, and worker
  failure remain unresolved. This changes only case admission and claim
  language, not the two-stage model, network, costs, topology, four zero-cost
  PSTs, 13-position domain, Kocuk, Luo, cuts, or solver ownership.
- Prior evidence isolates the useful next discriminator. On the original
  placement, a strict 53-cut production root ranks 32 exact AC-infeasible
  taps while a far sentinel is physical. Two alternative all-cycle placements
  already have physical far sentinels, early physical width, and 2.41--2.83%
  far-over-near separation, but have never received the successful V4
  order-one production-root test.
- The frozen screen builds one 53-anchor root for each placement. Only a
  strict root opens 24 AC-blind ranked taps plus zero and the registered far
  sentinel, for at most 52 original-AC calls and no Cartesian expansion.
- If zero is physical, the old five-percent value rule remains. If zero is
  exactly infeasible, the row instead needs a physical root-ranked far tap,
  at least two-percent solver-backed advantage over feasible root-ranked near
  taps, early physical rank, physical breadth, and material loading.
- A GO authorizes only a separately preregistered independent factor-only
  formal scenario and unchanged AC/root gate. M, B2, and finalization remain
  forbidden at this stage. Seven protocol tests pass; status is
  `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case14 Zero-Infeasible Root-Placement Result

- Both alternative placements produce strict 53-cut order-one roots in about
  19 seconds each. Maximum dual-objective gaps are `1.8094e-5` for
  `(0,2,5,9)` and `1.9197e-6` for `(0,7,11,14)`.
- Placement `(0,2,5,9)` breaks the diagnosed root/physics basin mismatch.
  Zero is exact AC-infeasible, rank 4 is the first physical far tap, and 6 of
  24 AC-blind root ranks are physical far taps. The best is `(2,-6,6,1)` at
  objective `3273.8871`, AC gap `0.3284%`, and `95.079%` maximum loading.
  The preregistered far sentinel is also physical. There are zero worker
  failures.
- The frozen result is still `NO_GO`: no physical near tap appears in the
  first 24 ranks, so the preregistered two-percent far-over-near comparison is
  undefined. Exactly two checks fail: the near comparator and the resulting
  claim mode. This result cannot be relabeled after execution.
- The second placement remains mismatched: its registered far sentinel is
  physical, but none of its first 24 root-ranked taps is physical.
- The next admissible experiment is not a longer run or a relaxed reread of
  this artifact. It is a separately frozen new factor-only row on placement
  `(0,2,5,9)`, with feasibility restoration as the zero-infeasible claim.
  Its AC/root gate must pass before any M. Artifact SHA-256 is
  `6c6f5fec5f0391329f4ac163725d56cd51fd8371e691e4b94df8a6904a03a68f`.

## 2026-07-30 Case14 Fresh Restoration Gate Preregistration

- A new factor-only integration row is frozen before any formal root, AC, or
  master call. Seed `2026073001` applies bounded `0.05%` log-jitter around the
  selected TRAIN anchor while preserving total active load. Its factor hash is
  `b3056dda...7cc8`; it contains no tap or solver truth.
- Placement `(0,2,5,9)`, four zero-cost 13-position PSTs, the network, line
  data, costs, topology, Kocuk, Luo, cuts, and solver ownership are unchanged.
- The gate forms one strict 53-cut order-one root and opens zero plus exactly
  24 AC-blind root ranks. Exact zero infeasibility plus a physical far rank is
  now the feasibility-restoration claim; no percentage benefit against zero
  or an unavailable near tap is asserted. A zero-feasible outcome would still
  need the old solver-backed five-percent value rule.
- PASS additionally requires a physical far tap by rank 8, at least four
  physical ranked far taps, material loading, and no unresolved AC outcome.
  Only then may a separately preregistered deterministic M receive the factor,
  placement, domain, and unchanged V4 settings. Formal gate truth remains
  firewalled. Seven protocol tests pass; status is
  `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case14 Fresh Restoration Gate Result

- The fresh factor preserves the positive mechanism. Its 53-cut production
  root is strict with maximum dual-objective gap `1.7533e-5`; zero is exact
  original-AC infeasible.
- Rank 4 is the first physical tap and is already far. Six of the first 24
  AC-blind ranks are physical, all six are far, and the best is
  `(2,-6,6,1)` with objective `3286.5756` and `94.959%` maximum branch
  loading.
- All 25 original-AC outcomes are resolved as physical or exact infeasible,
  with zero worker failures. Every frozen gate passes in `42.36 s`.
- Status is `PASS_FORMAL_RESTORATION_GATE`; it authorizes only a separately
  preregistered deterministic M. It is not itself strict Luo, integrated
  Kocuk--Luo, gap, branching, or nonenumeration closure. Artifact SHA-256 is
  `c720cc7e950604f281f7263f17a2570784d65439f07ab8dd57863b8c7cc436d0`.

## 2026-07-30 Case14 Restoration Deterministic M Preregistration

- M may read only a boolean/hash GO token, the frozen fresh factor, placement
  `(0,2,5,9)`, four factorized 13-position domains, and unchanged V4
  order-one settings. It does not parse the formal gate result and receives
  no screened tap, rank, objective, bound, state, cut, or dual row.
- The run receives 7200 seconds and four cores with a two-percent target.
  Gurobi remains limited to reusable ordinary OBBT and original AC; Clarabel
  remains responsible for Kocuk spatial nodes, leaf duals, Pareto selection,
  CGLP, and Luo aggregation. No selector, fallback, cut family, or physical
  model changes.
- PASS requires a far tap, finite ordered interval within two percent, strict
  Luo, integrated Kocuk--Luo, final spatial certificate, complete dual
  frontier, CGLP, independent selected-tap AC, persistent master, and
  factorized access at most `50%` of 28561 analytical vectors.
- Because zero is exactly infeasible, the result may claim feasibility
  restoration and certified optimization over feasible taps, but no
  percentage benefit relative to zero. Independent B2 remains a separate
  post-M stage. Six protocol tests pass; status is
  `PARTIAL / NOT COMPLETE`.

## 2026-07-30 Case14 Restoration Deterministic M Result

- M selects far tap `(2,-6,5,1)`. Its independent original-AC audit is
  physical and closes at objective `3259.303307`; strict Luo, integrated
  Kocuk--Luo, final spatial branching, CGLP, complete dual frontier,
  persistent master, zero worker failures, zero tap cost, and factorized
  nonenumeration all PASS.
- The run touches `657/28561 = 2.3003%` of analytical tap vectors, forms 98
  CGLPs and 4240 pOBBT rows, and has 47 dual-backed plus 705
  certified-infeasible leaves with zero missing leaves.
- The mandatory gap fails. After 651 master iterations and 652 oracle calls,
  the interval is `[2375.618105, 3259.303307]`, gap `27.1127%`, at the frozen
  wall limit. Aggregate benchmark status is consequently PARTIAL.
- The cut accounting isolates the remaining mechanism: 613 pointwise
  infeasibility no-goods dominate, while 53 fractional reanchors and 98 CGLPs
  do not transfer enough lower bound across unvisited taps; Pareto count is
  zero. Case design solved the missing-incumbent/root-AC-basin problem but not
  global cross-tap lower-bound migration.
- Status is `PARTIAL_CASE14_RESTORATION_M_NO_GO`. The preregistered stop rule
  forbids an unchanged retry, B2, or finalization. No zero-relative percentage
  benefit is claimed because zero is exact infeasible. JSON/Markdown SHA-256
  values are `5134d360...9c57b` and `43daecab...d305`.

## 2026-07-31 Revision-3 Evidence and Claim Freeze

- The historical readiness ledger still treated early case54 smoke tests and
  an obsolete case30 pilot as publication blockers. It has been replaced by a
  structured Revision-3 registry that reads both Markdown and nested JSON
  statuses and requires accepted evidence, not merely a `complete` label.
- Required technical evidence now comprises theory-mainline closure, complete
  deterministic and robust case14 three-level rows, deterministic and robust
  case57 requested-epsilon rows, paired case30 13-position core evidence, the
  case30 physical mechanism, and the matched transfer ablation. Every required
  binding is accepted.
- The case14 four-PST 13-position restoration M, case118 trajectory, and
  independent case30 B2 comparator are retained as explicit nonblocking
  `PARTIAL` boundaries. The case14 row is recorded at
  `[2375.618105,3259.303307]`, `27.1127%`, with all core certificates passing;
  it is not relabeled as closure.
- The generated readiness verdict is
  `technical_evidence_ready__submission_metadata_pending`. This means the
  bounded technical evidence is ready for author review, not that affiliation,
  funding, repository URL, or submission packaging is complete.
- The claim-integrity registry now binds every positive and limitation claim
  directly to its authoritative artifact and scans the manuscript for the
  case30 B2, four-PST 13-position, case118/large-network, and case14 restoration
  boundaries. The regenerated readiness and claim audits both report `PASS`;
  13 focused unit tests pass.
- No theory, physical model, cut family, selector, fallback, or solver
  ownership changes were made. The next action is a hash-sealed Revision-3
  reproducibility extension and full regression/LaTeX verification, not
  another unchanged heavy trajectory.

## 2026-07-31 Case30 Four-PST Compatibility Screen V1

- The first bounded case30 extension uses branches `(0,4,5,17)`, four
  zero-cost 13-position PSTs, and the known TRAIN-only profile A. The
  placement has cycle-projection rank four; `(0,2,4,5)` was rejected before
  registration because its projection rank is only three.
- The preregistered screen permits exact zero-tap infeasibility, but never
  treats a timeout or missing incumbent as infeasible. It allows one strict
  53-anchor order-one root followed by at most 26 original-AC calls and
  forbids M, B2, finalization, or Cartesian expansion.
- The root formed all 53 cuts and the expected 52-selector structure in
  `31.95 s`, but its maximum dual-objective gap was `1.5067e-4`. This exceeds
  the frozen `1e-4` strict threshold, so the root status is `SOLVER_WARNING`.
  The stop rule correctly opened zero AC calls.
- Status is `PARTIAL_TRAINING_ONLY_NOT_CLOSURE / NO_GO`. The threshold is not
  relaxed after execution. The scientific outcome is only that this
  placement is numerically incompatible with the strict production root
  under the frozen protocol; it says nothing about its AC feasibility or
  economic value. Preregistration/result SHA-256 values are
  `e4ddf9a2...fccec` and `e3b1d8eb...dfa47`.

## 2026-07-31 Case30 Four-PST Compatibility Screen V2

- V2 is the preregistered final placement check, not a relaxed V1 rerun. It
  changes only the full-rank branch tuple to `(0,2,4,17)`; the profile,
  53-anchor order-one root, `1e-4` dual threshold, 24 AC-blind ranks,
  original-AC protocol, physical/value gates, and zero-cost 13-position
  domains are identical.
- The strict root passes with floor `3438.860713` and maximum dual-objective
  gap `1.6924e-5`. Zero is physical, and the registered `(4,0,0,0)`
  (`+10` degrees on branch 0) sentinel is physical at objective
  `6727.221116`, below the zero objective.
- Nevertheless, all 24 production-root-ranked vectors terminate exact
  original-AC `INFEASIBLE`. There are zero physical ranked points, zero
  unresolved outcomes, and zero worker failures. Thus case30 reproduces the
  root-versus-AC-feasible-basin mismatch independently of the case14 pressure
  construction.
- Status is `PARTIAL_TRAINING_ONLY_NOT_CLOSURE /
  NO_GO_FINAL_PLACEMENT_SCREEN`. No formal scenario, M, B2, finalizer,
  numerical relaxation, or V3 placement search is authorized. The result
  strengthens the diagnosis that the unresolved 4-PST x 13-position barrier
  is cross-tap/global-feasible-region transfer, not missing physical PST
  benefit or insufficient wall time. Preregistration/result SHA-256 values
  are `29518657...fcaf8` and `b675310b...84340`.

## 2026-07-31 PST Cycle-Space Identifiability Audit

- Before opening another heavy case, the reported PST placements are audited
  with the active-network cycle projector
  `I - A^T (A A^T)^dagger A`. Selector-device count is now separated from
  independent cycle-space rank, and reported far taps are canonicalized over
  their in-domain gauge-equivalent discrete vectors.
- The positive case30 two-PST placement is full rank and `(4,0)` remains a
  canonical `10`-degree tap. Both deterministic and robust case57 four-PST
  placements are rank four. The case118 four-PST boundary placement is also
  rank four.
- The primary case14 four-selector placement is rank three, while its
  five-selector breadth placement is also rank three. Their optimization,
  B1/MIQCP, Kocuk--Luo, and AC certificates remain valid, but the rows are
  selector-scaling evidence rather than four/five independent actuator
  directions. Raw access denominators are retained with this disclosure.
- The case14 causal sentinel `(-3,-4,-1,-1)` canonicalizes from raw
  `10` degrees to `(0,-1,-1,-1)` at `2.5` degrees. The restoration gate point
  `(2,-6,6,1)` canonicalizes from raw `15` degrees to `(2,0,0,1)` at
  `5` degrees. M's `(2,-6,5,1)` canonicalizes to `(2,-1,0,1)`, also
  `5` degrees. These PARTIAL rows remain nonzero feasibility/certificate
  diagnostics but no longer support far-tap claims, and selector symmetry
  prevents attributing their lower-bound failure solely to cut transfer.
- Removing the zero canonical coordinate releases the targeted bridge
  placement `(0,2,9)`, rank three with three devices, and tap `(2,-1,1)`.
  Its feasibility on the audited factor follows from exact gauge
  equivalence. A new independent factor and unchanged solver-backed run are
  still mandatory before any closure claim. Audit/preregistration SHA-256
  values are `67e45d76...49f1b` and `e49cccc1...e0fd7`.

## 2026-07-31 Case14 Full-Rank 3-PST Bridge Preregistration

- The new case14 protocol no longer requires zero tap to be AC feasible.
  It also does not force zero tap to be infeasible: a physical zero-tap row
  or an exact solver-backed infeasibility certificate is admissible, while a
  timeout or missing incumbent remains unresolved and fails the gate.
- The bounded TRAIN-only compatibility gate fixes the audited full-rank
  placement `(0,2,9)`, three independent PSTs, 13 positions at `2.5` degrees
  per step, zero direct tap cost, one unchanged 40-anchor Clarabel root, and
  at most 22 parallel original-AC calls. The analytical domain size is 2197
  and cannot be materialized.
- The canonical `(2,-1,1)` sentinel is a preregistered physical positive
  prior, not master input and not a far-tap claim. A GO only authorizes a
  separately preregistered TRAIN M preflight; screened taps, ranks,
  objectives, states, cuts, dual rows, and warm starts remain firewalled.
- This compatibility gate claims neither zero-relative benefit nor formal
  closure. A later formal scenario must distinguish infeasibility restoration
  from objective improvement according to its independently resolved zero-tap
  outcome. Preregistration/runner SHA-256 values are
  `ed1c6cee...df3a7` and `ec42c892...bb90`.

## 2026-07-31 Case14 Full-Rank 3-PST Bridge V1 Result

- The frozen `(0,2,9)` gate completes in `29.265 s`. Its unchanged order-one
  root passes with all 40 anchors/cuts, selector width 39, floor
  `2376.393662`, and maximum dual-objective gap `1.67e-6`.
- Original AC exactly classifies every requested point with no worker failure:
  zero is infeasible, while the registered canonical `(2,-1,1)` sentinel is
  physical at objective `3259.303307` and relative gap `0.6135%`.
- None of the first 20 AC-blind production-root ranks is physical. They all
  place the second coordinate at `-6`, whereas the known physical sentinel
  uses `-1`. Consequently there is no first physical rank, no breadth, no
  candidate objective, and no meaningful root-to-physical interval.
- Status is `PARTIAL_TRAINING_ONLY_NOT_CLOSURE / NO_GO`; M, B2, finalization,
  formal-factor generation, threshold relaxation, and Cartesian expansion
  remain forbidden. The result independently confirms root/AC feasible-island
  mismatch after selector-gauge removal.
- Among the original four restoration branches `(0,2,5,9)`, only
  `(0,2,9)` and `(0,5,9)` are three-column full-rank bases. The only bounded
  next check is therefore a separately preregistered compatibility gate for
  `(0,5,9)`; it is an exhaustive basis check, not an open placement search.
  Result SHA-256 is `51a7d9fe...f4e3`.

## 2026-07-31 Case14 Full-Rank 3-PST Bridge V2 Preregistration

- V2 fixes `(0,5,9)`, the only remaining full-rank three-branch basis of the
  parent restoration placement. Exhaustive removal ranks are `(2,3,3,2)`;
  the other rank-three basis `(0,2,9)` is the immutable V1 NO_GO.
- The cycle-projected columns of parent branches 2 and 5 agree within
  `1.45e-15`, so V1 and V2 have the same factorized physical tap domain under
  equal coordinates. This controls AC physics while testing whether the
  unchanged branch-local relaxation representation changes root/AC overlap.
- The zero-tap rule remains broadened but strict: physical or exactly
  infeasible is accepted; unresolved is not. The same 40-cut Clarabel root,
  first 20 AC-blind ranks, 22-call Gurobi cap, physical breadth, root-gap,
  loading, sentinel, zero-cost, and firewall gates are retained.
- A GO can release only a separately preregistered TRAIN M preflight. A
  NO_GO closes further basis checks on this parent placement; no V3,
  Cartesian search, fallback, formal factor, M, B2, or finalizer is
  authorized. Preregistration/runner SHA-256 values are
  `932597b4...6d0bb` and `a735b29a...08c21`.

## 2026-07-31 Case14 Full-Rank 3-PST Bridge V2 Result

- The final `(0,5,9)` basis gate completes in `29.328 s`. The exhaustive
  basis ranks remain `(2,3,3,2)`, and its projection-equivalence residual to
  the parent canonical forcing is `1.44e-15`.
- The unchanged root passes with all 40 cuts, floor `2137.060003`, and
  maximum dual-objective gap `2.3321e-5`. As in V1, every one of its first 20
  AC-blind ranks fixes the second PST at `-6`.
- Original AC resolves all 22 points with no worker failure: zero is exactly
  infeasible, the `(2,-1,1)` sentinel is physical at objective
  `3259.303307`, and all 20 root-ranked vectors are exactly infeasible.
- Status is `PARTIAL_TRAINING_ONLY_NOT_CLOSURE /
  NO_GO_FINAL_EQUIVALENT_BASIS`. The two full-rank bases therefore give the
  same substantive no-overlap result; the parent restoration pressure is
  closed without V3, M, B2, finalization, or a threshold change.
- The next case14 design must use a genuinely different full-rank physical
  placement/pressure pair whose root-preferred extreme direction is itself
  AC feasible. Recombining the same gauge-equivalent branches or extending
  wall time cannot address this measured mismatch. Result SHA-256 is
  `2c9006e2...7ae6e`.

## 2026-07-31 Case14 New Full-Rank Placement Admission Preregistration

- The next discriminator separates placement geometry from pressure design.
  It first tests unchanged base load, where zero must be physical, and asks
  whether a strict production root already ranks a broad original-AC
  feasible extreme-tap basin. Only a passing placement may receive a later
  root-aligned congestion pressure.
- A topology-only scan covers all 969 triplets of the 19 cycle branches; 823
  have projection rank three. Four placements are frozen without load or
  solver truth: `(4,8,12)` is the global conditioning optimum with minimum
  singular value `0.619800`; `(0,8,12)` retains the direct cheap-source
  branch; `(1,3,18)` spans source, upper and lower corridors; `(1,7,19)`
  reaches the deep network loop.
- Each placement receives at most one unchanged 40-cut Clarabel root and, if
  strict, zero plus eight AC-blind root ranks. The complete cap is 160 conic
  anchors and 36 original-AC calls with four one-thread Gurobi workers; no
  pressure search or 2197-point Cartesian expansion occurs.
- Admission requires at least `6/8` physical ranks, at least two multi-active
  ten-degree ranks, a best ranked point no more than one percent worse than
  zero, root gap at most 35 percent, resolved AC outcomes, and zero direct
  tap cost. A GO releases pressure design only, not M.
- The future stressed case retains the user-authorized zero rule: zero may be
  physical or exactly infeasible. Screened taps, objectives, bounds, states,
  roots, cuts, and warm starts remain forbidden master inputs.
  Preregistration/runner SHA-256 values are
  `0b0b4c8d...b3ab2e` and `8f6a9fc6...cb4f0`.

## 2026-07-31 Case14 New Full-Rank Placement Admission Result

- All four base-load roots are strict, each with 40 cuts and maximum audited
  dual gap below `2.19e-5`. All 36 original-AC calls resolve with zero worker
  failures in `78.534 s`.
- Three placements reproduce the old mismatch: none of their first eight
  root ranks is AC physical. The direct-source placement `(0,8,12)` is
  qualitatively different: all `8/8` root ranks are physical, multi-active,
  and at least ten degrees. Its best is `(1,6,6)` with maximum loading
  `76.63%`.
- The frozen gate nevertheless returns `NO_GO`. At base load the best ranked
  point costs `2241.876534` versus zero `2178.080428`, a `2.9290%`
  degradation, and its root interval is `50.0753%`, above the registered
  35-percent ceiling. These two failures cannot be relaxed post hoc.
- This result removes one major uncertainty: a genuinely full-rank
  three-PST 13-position placement can have broad production-root/original-AC
  overlap. The remaining case-design problem is to create genuine congestion
  value in that direction and materially strengthen the root floor, not to
  add wall time or search another gauge basis.
- Status remains `PARTIAL / NOT COMPLETE`; the registered candidate family
  receives no stressed root or M. Result SHA-256 is
  `b824d9d3...26670`.

## 2026-07-31 Case14 Source-Loop Pressure Preregistration

- The base candidate family remains immutable NO_GO. A distinct placement
  `(1,8,12)` is frozen for the next discriminator: branch 1 is the alternate
  source-loop edge from cheap bus 1, while branches 8 and 12 control the
  upper/lower network transfers. Its three cycle-space columns are full rank
  with minimum singular value `0.612545`.
- Two load-transfer families are fixed from branch orientation rather than a
  screened tap. `lower_import` increases demand at buses `(9,13,14)` and
  uses negative downstream phase extremes; `upper_return` increases demand
  at buses `(3,4)` and uses positive extremes. The source PST alone receives
  a 13-point coordinate sweep.
- The deterministic DC prefilter evaluates 55 profiles with at most 770 LPs
  and retains at most three factors. It admits either three-percent
  zero-feasible DC value or exact-zero-infeasible DC restoration at material
  loading; no 2197-point tap product is built.
- Each retained factor receives one unchanged 40-cut root and at most ten
  original-AC calls. A GO requires early and broad physical root ranks,
  three multi-active far points, loading, root gap at most 40 percent, and
  either exact-zero-infeasible AC restoration or a solver-backed
  greater-than-five-percent zero-feasible value certificate.
- A GO authorizes only an independently jittered factor-only formal gate.
  No DC/root/AC tap, objective, state, bound, cut, dual row, or warm start may
  enter M. Preregistration/runner SHA-256 values are
  `2a89019b...74204` and `620b7632...6eb87`.

## 2026-07-31 Case14 Source-Loop Pressure Result

- The complete registered DC stage finishes in `0.444 s` after exactly 770
  LPs. No factor reaches DC admission, so the runner correctly opens zero
  Clarabel roots and zero original-AC calls.
- Fifty of 55 zero-tap DC rows are feasible. Across all of them, the best
  fixed-PST relative improvement is at most `6.05e-16`, numerical zero.
  Five rows have infeasible zero, but none has a feasible fixed-PST
  coordinate point. Thus neither value nor restoration exists in the frozen
  pressure box.
- The structural explanation is explicit: the maximum registered scale
  `1.30` keeps total DC demand just below the `340 MW` capacity of the cheap
  bus-1 generator (`340/259 = 1.31274`). With no losses in the screening
  model, the expensive bus-2 unit need not be displaced, so a phase shift
  cannot create generation-cost value even when branch loading reaches
  `98.35%`.
- Status is `PARTIAL / NO_GO`; no root, AC, formal scenario, M, B2, or
  finalizer is authorized from this artifact. One bounded DC-only extension
  immediately above the known generator-capacity threshold is scientifically
  admissible; it changes the load regime rather than weakening a gate.
  Result SHA-256 is `d8ddcf32...74715`.

## 2026-07-31 Case14 Dispatch-Threshold DC Preregistration

- The bounded extension is tied to an immutable network threshold rather than
  a post-hoc objective. Official base active demand is `259 MW`; cheap bus-1
  capacity is `340 MW`; therefore lossless DC first requires expensive
  generation above scale `1.3127413`.
- Five scales `1.325,...,1.425` are frozen immediately above that threshold.
  The same source-loop placement `(1,8,12)` and the same oriented
  lower-import/upper-return mechanisms are retained, while amplitudes are
  reduced to avoid simply extending the known infeasible tail.
- Exactly 50 profiles receive zero plus a 13-point source-coordinate DC
  sweep, at most 700 LPs. The value, restoration, loading, far-tap,
  active-device, retention, zero-cost, and non-Cartesian gates are unchanged
  from V1.
- This is DC-only. A GO may release a separately preregistered root/AC gate
  on at most three retained factors; it cannot release M or transfer screened
  taps/objectives to a master. Preregistration/runner SHA-256 values are
  `f02f508d...bc1e1` and `3db6367f...be137`.

## 2026-07-31 Case14 Dispatch-Threshold DC Result

- The complete above-threshold grid finishes in `0.446 s` after exactly 700
  DC solves. All 50 zero-tap rows are feasible, but none passes the unchanged
  three-percent value/restoration gate; no root or AC call is opened.
- All 25 lower-import fixed-extreme searches are infeasible. All 25
  upper-return searches have a feasible fixed point and reach loading as high
  as `99.46%`, yet their maximum objective improvement is only
  `2.18e-15`, numerical zero.
- Crossing `340/259` makes expensive generation mandatory but does not by
  itself make it replaceable: PSTs cannot reduce the residual output imposed
  by total demand. Value requires an additional spatial congestion that holds
  cheap generation below its capacity and can be relieved by phase control.
- Status is `PARTIAL / NO_GO`; the hand-directed source-loop route is closed
  without root, AC, formal scenario, M, B2, or finalization. The next
  scientifically distinct screen must let continuous DC identify the binding
  corridor and greedily choose a rank-three placement before discrete
  coordinate refinement. Result SHA-256 is `b4d27b2c...d66b5`.

## 2026-07-31 Case14 Greedy Congestion DC Preregistration

- The new screen no longer prescribes a PST placement or phase signs. For
  each load profile, continuous phase control on all 19 cycle branches must
  first show a replaceable congestion signal: at least three-percent value,
  expensive generation, cheap-generator headroom, and at least `5 MW` cheap
  generation recovery, or exact-zero-infeasible restoration.
- A deterministic three-stage greedy rule then adds the objective-best
  cycle-space-independent branch, requiring rank three. The continuous
  solution is rounded to `2.5`-degree taps and refined by two 13-point
  coordinate sweeps; the 2197-point product is never constructed.
- The pressure family has four physically distinct target sets, six scales
  from `1.0` to `1.4`, and five amplitudes, exactly 120 profiles. The total
  cap is 16,200 small DC LPs.
- A retained row needs at least five-percent fixed-DC value and `5 MW` cheap
  recovery, or fixed-tap restoration, plus 80-percent loading, a multi-active
  ten-degree tap, rank three, conditioning at least `0.2`, and a placement
  different from the three exact failed placements.
- This remains DC-only. A GO releases a separate original-AC/root gate on at
  most six rows, never M directly. Preregistration/runner SHA-256 values are
  `92bcdce9...649a1e` and `94fc5a5b...eb969`.

## 2026-07-31 Case14 Greedy Congestion DC Result

- The complete 120-profile screen terminates in `0.180 s` after exactly 240
  LPs: one zero-tap and one continuous all-cycle solve per profile. The
  preliminary gate rejects every row, so no greedy placement, discrete
  coordinate refinement, strict root, original AC call, or downstream
  certificate stage is opened.
- Zero and continuous all-cycle DC are feasible for every profile. Even when
  ideal continuous phase control is allowed on all 19 cycle branches, the
  largest objective improvement is only `1.33e-15` and the largest cheap-unit
  generation recovery is `3.98e-13 MW`, both numerical zero.
- This is stronger than failure of a particular three-PST placement: within
  the registered common-P/Q load family, the official case14 ratings do not
  create replaceable active-power DC congestion. More coordinate search,
  different phase signs, or a larger DC grid cannot create the missing
  economic mechanism.
- Status is `PARTIAL / NO_GO`. The next scientifically distinct case14
  screen must target an AC mechanism already present in this network:
  voltage/reactive feasibility or loss reduction under common P/Q load
  scaling. It must remain a training-only gate and cannot alter the frozen
  Kocuk-Luo solver architecture. Result SHA-256 is
  `838a98e7...a65e82`.

## 2026-07-31 Case14 Root-Aligned AC Gate Preregistration

- The next gate does not invent another load family. It reuses only the
  factor direction from the frozen high-contrast case14 row that measured
  `5.313%` original-AC value, while discarding its old taps, objectives,
  states, bounds, roots, and cuts.
- The factor is paired with `(0,8,12)`, the new cycle-rank-three placement
  whose eight base-load production-root ranks were all original-AC physical.
  Five fixed continuation weights from `0.85` through `1.005` test whether
  removing the fourth gauge-redundant selector makes the known AC mechanism
  compatible with the unchanged order-one Clarabel root.
- Each strict root contributes only its first 12 AC-blind master ranks plus
  zero, for at most 200 conic anchors and 65 one-thread Gurobi AC calls. The
  2197-point product is metadata only and is never constructed.
- GO requires a strict dual audit, early and broad multi-active far physical
  ranks, at least 75-percent loading, root gap at most 45 percent, and either
  five-percent value over physical zero or exact-zero-infeasible restoration.
  GO releases only a separate independent formal-factor preregistration, not
  M. Runner SHA-256 is `c76d6282...39f96`.

## 2026-07-31 Case14 Root-Aligned AC Gate Result

- All five unchanged order-one roots are strict: each has 40 anchors and 40
  cuts, and the maximum audited dual gap is `4.779e-5`. The complete gate
  finishes in `107.96 s` with 65 original-AC calls and zero worker failures.
- Zero is physical at every continuation weight. In contrast, all 60 AC-blind
  root-ranked nonzero vectors are terminal Gurobi `INFEASIBLE`. At the first
  four weights the root fixes the two downstream selectors at `(-6,-5)` and
  only changes the source selector; the highest weight has the same downstream
  pair in a different source-coordinate order.
- The controlled recombination therefore fails for a physical, not numerical,
  reason. Removing the redundant fourth selector repairs strict-root
  compatibility, but the high-contrast pressure flips the root-preferred
  extreme direction away from the broad base-load AC basin. There is no first
  physical rank, far objective, root-to-physical interval, or admissible
  formal center.
- Status is `PARTIAL / NO_GO`; no formal scenario, M, B2, finalizer, or
  Cartesian expansion is authorized. Together with the all-cycle continuous
  DC no-go, this closes the two evidence-backed case14 routes under the frozen
  common-P/Q model: active-congestion value is absent, while the known AC
  value direction is root/physics disjoint. Result SHA-256 is
  `dd3376c9...2efa46`.

## 2026-07-31 Revision 4 Case-Evidence Consolidation

- A publication-level audit finds no remaining heavy experiment with both
  required positive priors: a material original-AC far-tap mechanism and a
  strict factorized root whose AC-blind ranks overlap a physical basin.
  Launching another case14 M or random pressure search would therefore violate
  the registered stopping evidence rather than improve publication strength.
- The mathematical-model document now resolves the full-rank bridge instead
  of ending at its candidate status. The evidence matrix replaces the stale
  bridge authorization with the measured V1/V2, all-cycle DC, and root-aligned
  AC NO-GO boundaries.
- The manuscript limitation paragraph now reports the full-rank three-PST
  diagnosis without weakening the positive case30 and case57 claims or
  promoting a training failure to a universal impossibility theorem.
- Revision 4 keeps the solver, cuts, PST physics, zero-cost convention, and
  every immutable result unchanged. The technical manuscript compiles
  successfully; 21 focused claim/artifact tests pass before the evidence
  manifest stage.

## 2026-07-31 Case30 Three-PST 13-Position Bridge Gate

- A post-freeze evidence audit found one scientifically distinct bridge that
  had not been tested: case30 branches `(0,5,17)`, three independent
  zero-cost PSTs, 13 positions, and the already frozen profile A. The
  placement has cycle-space rank three and minimum singular value `0.5`;
  source pairs `(0,17)` and `(0,5)` already had positive Kocuk-Luo evidence.
- The experiment was preregistered before execution with one 40-anchor
  Clarabel root, 20 AC-blind factorized-master ranks, and at most 22
  one-thread Gurobi fixed-tap AC calls. A separate factor-only formal scenario
  was reserved before the screen, and no training tap, objective, bound,
  state, cut, or dual row was allowed downstream.
- Attempt 1 exposed no scientific result: the reused rank helper initialized
  exclusions with a four-dimensional case14 zero vector. The incident was
  frozen with zero AC calls and no output. A committed execution amendment
  changed only that exclusion to the registered three-dimensional zero;
  thresholds, solvers, ranking, placement, profile, and call budgets remained
  unchanged.
- The corrected root passes with 40 cuts, floor `3606.232350`, and maximum
  dual-objective gap `4.692e-6`. Of 20 AC-blind ranks, 10 are physical and all
  10 are multi-active far taps; the first rank is physical. Nine ranks are
  exact infeasible, one is unresolved, and all four workers complete without
  failure.
- The best multi-active far point is `(6,-6,0)` at objective `7136.299293`
  and loading `0.9707`. Against the physical-zero lower bound
  `7411.217955`, its conservative improvement is only `3.7095%`, below the
  frozen `5%` gate. It is also `6.0809%` worse than the registered
  single-active ten-degree sentinel, above the frozen `5%` degradation cap.
  Exactly these two gates fail.
- Status is `PARTIAL_TRAINING_ONLY_NOT_CLOSURE / NO_GO`. The protocol forbids
  the reserved formal gate, M, B2, finalizer, another placement, or threshold
  relaxation. This result repairs the earlier root/AC-overlap diagnosis at
  three devices but shows that the additional active direction does not
  preserve material value. Result SHA-256 is
  `0065d17d...b07a5af`.
