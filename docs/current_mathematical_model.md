# Current Mathematical Model

Status: IMPLEMENTED SMALL-CASE GATES PASS; PUBLICATION PROGRAM PARTIAL

Scope: active `RingACCase` closure plus standard PGLib/MATPOWER case5 and
case14 transfer/exactness gates

Publication Readiness: PARTIAL

This document records the mathematical model that is currently implemented in
the repository. It is intentionally scoped to the current code state and does
not claim Transactions-ready publication readiness.

## Theory Sources

- Luo-Mehrotra two-stage conic decomposition:
  `literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md`
- Kocuk lifted AC/SOCP spatial branch-and-cut theory:
  `literature/Kocuk-等-2018-Matrix-minor-reformulation-and-SOCP-based-spatial-branch-and-cut-method-for-the-A.md`
- PST physical patch:
  `literature/phase_shifter_DistFlow.md`
- Local theory mainline:
  `literature/codex_implementation_plan_parametric_obbt_acopf.md`

The only physical patch relative to the theory mainline is that the PST tap is
a first-stage discrete decision and the selected PST tap enters the
second-stage AC/SOCP recourse equations.

## First-Stage Master

The master problem uses a finite tap domain `T` and one-hot binary variables
`y_t`:

```text
sum_{t in T} y_t = 1
y_t in {0, 1}
eta >= global_floor
```

The current master objective is:

```text
min eta
```

PST tap position has no direct first-stage cost in the active physical model;
the tap only changes the second-stage AC/SOCP recourse through the fixed-tap
physics.

The master receives recourse lower-bound cuts of the form:

```text
eta >= alpha + sum_{t in T} beta_t y_t
```

The active ring and meshed experiments now also initialize `eta` with a
solver-backed parametric perspective floor. For the PST-dependent lifted state
`x = (v_sq, c, s)`, the auxiliary SOCP introduces disaggregated variables
`z_t = y_t x` and the exact one-hot perspective links

```text
x = sum_{t in T} z_t
l_j y_t <= z_tj <= u_j y_t
sum_{t in T} W_t z_t = fixed-load balance
```

while all tap-independent edge-SOC, EC, AT, voltage, and objective rows remain
on `x`. Thus the recourse matrix is fixed and the tap dependence is confined
to affine right-hand-side link rows. Solving this relaxation at interior simplex
anchors exports solver-dual affine recourse cuts valid at every one-hot tap.
Four core-point cuts (uniform plus one biased interior point per tap) are combined
into a certified all-tap floor before the discrete master starts. The bias is
configurable; the strict chorded-mesh gate uses `0.99` while remaining inside the
simplex, so no discrete AC or spatial oracle is called for an unvisited tap. The same model can
solve lower/upper objectives for selected `c_ij/s_ij` variables and export
affine `ParametricOBBTCut` rows; one-hot validity is checked against independent
fixed-y perspective solves.

This is a globally valid perspective-SOCP/pOBBT bridge and does not call an
unvisited AC or Kocuk spatial oracle. Its all-tap recourse floor is active in
the Benders master. A selective pool of lower/upper pOBBT rows for the PST
branch `c_ij/s_ij` coordinates is also active: the rows are passed through
fixed-tap OBBT, every Kocuk spatial node, and the raw Luo multiplier export.
For distinct load scenarios, the perspective floor and pOBBT pool are generated
from that scenario's own recourse model; the scenario floors are then aggregated
over the Luo total-variation ambiguity set before entering the master.
Their `R y + Q x >= rhs` signs are reconstructed explicitly in the symbolic
master row, and the selected-leaf dual objective reconstruction remains closed.
The current pool covers the PST branch coordinates only, and the resulting
relative master gap is still far above the publication gate, so this remains
an improvement milestone rather than full publication-scale parameterized
Kocuk-Luo closure.

### Direct B2 And Root-Only B5 Comparators

The standard comparator path now contains a genuine direct finite-disjunction
model B2. It solves one Gurobi MISOCP, not one conic model per tap. For every
tap vector `t`, binary selector `y_t` and disaggregated lifted state `z_t`
satisfy

```text
sum_t y_t = 1,                 y_t in {0,1}
l_j y_t <= z_tj <= u_j y_t
x = sum_t z_t
```

and the tap-dependent branch-flow/balance coefficients multiply `z_t` inside
the same extensive formulation. Voltage, generator, edge-SOC, thermal, EC,
AT, convex generation-cost epigraph, and optional coupled pOBBT rows remain in
that one model. B2 then calls the nonconvex ACOPF only for the MISOCP-selected
tap to obtain a feasible UB. Its root MISOCP LB is valid but need not identify
the AC-optimal tap; exhaustive B1 values never enter B2.

The implemented Luo ablations are now defined without overlap:

```text
B3 = plain SOCP root oracle
B4 = Kocuk spatial oracle without perspective/pOBBT
B5 = M-strength root oracle with perspective/pOBBT and no child nodes
M  = Kocuk spatial oracle with perspective/pOBBT
```

B4 and M no longer receive the old first-visit one-node override: their active
main-loop oracle may build the spatial tree immediately. B5 always stops at
the strengthened root. Main-loop nodes/CGLP cuts, optional closure-certificate
nodes/cuts, root-only oracles, and branching oracles are reported separately.
The forced three-node certificate remains available for the dedicated theory
gate, but is disabled in performance comparisons so certificate overhead
cannot masquerade as algorithmic work.

This is a Benders-style master, not an upfront objective table over all taps.
The active ring Benders validation now uses a BNU/CGLP cut pool generated only
from master-selected second-stage oracles: each selected tap sends the PST
recourse to the solver-backed Kocuk oracle, the solved Kocuk leaf exports raw
symbolic multiplier node rows into the Luo-Mehrotra scenario-node CGLP, and the
same iteration also inserts two master-selected tap-set BNU cuts assembled from
the tap oracles already chosen by the master: an all-domain raw-symbolic
tap-set row and a complement-floor safety row for still-unvisited tap regions.
The resulting rows are enforced as `eta >= alpha + beta^T y`. The trace records
`bnu_connection_status`, `oracle_call_policy`, and `bnu_cuts_drive_master`,
plus `cglp_cuts_drive_master` and `validated_fallback_cut_count`, making the
active connection explicit. The active no-direct-tap-cost report has
`cglp_cuts_drive_master: True`, `bnu_cuts_drive_master: True`, and
`validated_fallback_cut_count: 0`, plus
`master_solver_backed_cut_status: PASS` and
`fixed_leaf_symbolic_multiplier_closure_status: PASS`, plus
`raw_multiplier_row_ledger_closure_status: PASS`, plus
`scenario_raw_multiplier_row_ledger_status: PASS`, plus
`complement_floor_certificate_status: PASS`, plus
`strict_luo_decomposition_status: PASS`, plus
`pst_recourse_matrix_parametric_status: PASS`, plus
`integrated_benders_kocuk_luo_status: PASS` and
`active_ring_kocuk_luo_solver_backed_closure_status: PASS`. The strict
two-stage chain and active Kocuk-Luo closure gate now pass together: raw PST
rows export tap-domain coefficient snapshots for the PST-dependent recourse
matrix `W(y)` and active master cuts use them through fixed-region CGLP rows.
The report also records
`second_stage_branching_certificate_status: PASS` certifying a multi-node
Kocuk callback-policy spatial BNB run on the reported nonzero tap, with
`second_stage_oracle_min_solved_nodes: 3` and
`oracle_call_policy: MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION`; it
uses a zero-cost center-first tie rule only among equal cut-only master
vertices.
The trace also
audits tap-domain coverage with `bnu_tap_status`, `bnu_taps`,
`bnu_covered_taps`, and `bnu_missing_taps`, so the report distinguishes the
selected-tap BNU rows, the master-selected tap-set BNU rows, and
finite-domain all-tap local-region CGLP mode.
It also
audits the selected-tap BNU leaf union with `bnu_leaf_status`, `bnu_leaves`,
`bnu_dual_leaves`, and `bnu_missing_leaves`, so every solved selected-tap
Kocuk leaf is counted before the CGLP handoff and any missing solver-dual row
would be visible. It also carries the Kocuk spatial leaf partition certificate
into the BNU trace with `bnu_partition_status`, `bnu_partition_leaves`,
`bnu_partition_gap`, and `bnu_partition_depth`, matching Luo-Mehrotra's
requirement that the branch-and-cut leaf nodes form the union used by the
scenario-node epigraph CGLP. The no-direct-tap-cost demo Benders trace closes
the numerical gap with `best_tap = reported_solution_tap = -1`. The active
two-scenario run records
`finite_domain_selector_bundle_status: NOT_USED`, `first_selected_tap: 0`,
`master_visited_taps: 2/3`, and `master_visited_all_taps: False`, so the
active Kocuk/Luo closure is not a finite-domain selector-bundle enumeration.
The active ring report uses solver-backed Kocuk callback-policy second-stage
calls and records `second_stage_oracle_status: PASS`. The Benders closure gate
now also requires `second_stage_scenario_kocuk_status: PASS`, computed over
every finite-support scenario oracle rather than only the first oracle kept in
the iteration summary. The active Luo
finite-support recourse is non-degenerate, with
`scenario_load_multipliers: (0.999, 1.001)` and distinct scenario cut values.
The active cut pool also adds total-variation extreme probability companion
rows from the same scenario CGLP rows; these are valid Luo probability-support
rows and are part of the active closure cut pool.
The result object also retains every per-scenario second-stage oracle in
`scenario_oracles`, and the report records `second_stage_scenario_oracle_count`
plus scenario-oracle status, Kocuk callback-policy status, and solved-node
summaries, so the Luo aggregation row is backed by the actual scenario recourse
solves rather than by only the first scenario's oracle trace. The report also
records
`scenario_cut_oracle_lower_status`,
`scenario_cut_oracle_lower_slack_range`, and
`scenario_cut_oracle_lower_violation_max`, checking the direct Luo link
`scenario cut value <= scenario oracle lower bound` before worst-case
probability aggregation. It now also records
`scenario_raw_multiplier_row_ledger_status`, so every finite-support scenario
CGLP cut must carry its own raw multiplier-row ledger before the aggregated
master cut can pass the solver-backed certificate. The active report also
records `complement_floor_certificate_status`, so every complement-floor
certificate must include the extra complement-floor CGLP row in each
finite-support scenario before it can protect still-unvisited tap regions.
The active report does not run the finite-domain BNU audit sidecar. This keeps
the current main evidence focused on the master-selected BNU/CGLP connection
rather than an all-tap auxiliary certificate. This is still not a full
Kocuk/Luo closure proof.
The cuts are still not the complete Luo-Mehrotra symbolic multiplier-row cut
system.

The ring report now separates three gate statuses. `benders_gap_closed` records whether
the numerical master-oracle gap is closed on the demo trace, whether all
scenario second-stage Kocuk/coverage oracle gates pass, and whether every
master cut has the solver-backed symbolic CGLP certificate recorded by
`master_solver_backed_cut_status: PASS`.
`fixed_leaf_symbolic_multiplier_closure_status: PASS` is the current
fixed-leaf symbolic multiplier-row gate: every active master cut must close the
raw affine/SOC recourse-row export, raw solver-row coverage,
source/projected/replaced/unaccounted row ledger, candidate/node-cut counts,
CGLP certificate, and raw residual checks before the numerical Benders gap can
be recorded as closed.
The companion `raw_multiplier_row_ledger_closure_status: PASS` gate checks the
raw multiplier-row ledger for every active cut: PST-parametric source rows have
PST multiplier rows, non-SOC affine recourse rows have affine multiplier rows,
SOC/conic recourse rows have symbolic support rows, no raw recourse solver row
is uncovered, no symbolic projection row is unaccounted, and the raw constraint
inventory reconstructs the dual objective within tolerance. This is the main
Luo multiplier-row closure now added for the active ring demo. Under
finite-support recourse aggregation, the same gate also checks the scenario raw
multiplier-row ledger statuses, covered counts, and uncovered counts for every
scenario CGLP cut, so the aggregated cut is not certified by only the first
scenario. This is not a claim of arbitrary-network global symbolic
multiplier-row closure.
`strict_luo_decomposition_status`
records whether the strict two-stage Luo-Mehrotra chain is closed on the
active ring demo: master-only first-stage variables, master-selected recourse
calls, solver-backed second-stage oracles, CGLP/BNU cuts, finite-support
worst-case aggregation, and final master cut enforcement.
`integrated_benders_kocuk_luo_status` records the narrower executable
connection gate: strict Luo status, master-selected oracle policy, BNU/CGLP
master rows, zero fallback rows, no finite-domain selector bundle, nonzero PST
solution on the ring, no all-tap master visit, and solver-backed scenario
Kocuk oracle status must all hold together. In the current active report this
gate returns `PASS`. The strict and integrated gates now
also inspect the cut pool directly and reject any cut whose `row_mode` or
`source` is a post-hoc fallback, so a supplied PASS status string or zero
fallback count cannot reintroduce enumeration-backed rows into the strict
two-stage claim. The Benders report now also records
`active_ring_kocuk_luo_solver_backed_closure_status:
PASS` as the active-ring executable Kocuk-Luo
solver-backed closure gate. It also records
`second_stage_branching_certificate_status`,
`second_stage_branching_certificate_solved_nodes`, and
`second_stage_branching_certificate_gap`, so the multi-node Kocuk spatial BNB
certificate is attached to the actual two-stage recourse trace rather than
only to a standalone Kocuk report. `Status: COMPLETE` and
`theory_closure_status: KOCUK_LUO_TWO_STAGE_AC_PST_CLOSURE` record the active
ring PST two-stage closure.

## Second-Stage AC/SOCP Recourse

For a selected tap `t_hat`, the subproblem fixes:

```text
y_{t_hat} = 1
y_t = 0 for t != t_hat
```

The fixed tap enters the PST branch angle relation from the DistFlow patch. In
the lifted AC/SOCP node model, branch variables include voltage-square terms,
lifted cosine/sine variables, angle variables, absolute angle-envelope
variables, voltage deviation terms, and loss variables. The active recourse
vector audited in the raw row export is:

```text
(v_sq, c, s, theta, abs_theta[1:n], vdev, loss)
```

The fixed-tap AC solve supplies incumbent feasible upper bounds. It now uses
one slack bus plus `bus_count - 1` voltage-angle and voltage-magnitude pairs,
so the same physical AC recourse can supply upper bounds for 3-bus and
larger RingACCase cycle demos. The AC and SOCP objectives both include angle
deviation for every non-slack bus, voltage deviation over every non-slack bus,
and loss over every branch. The lifted SOCP relaxation supplies solver-backed
lower bounds and dual information for cut provenance.

For the standard MATPOWER path, recourse additionally contains generator
variables `(P_g,Q_g)` and minimizes

```text
sum_g f_g^P(P_g) + sum_g f_g^Q(Q_g),
```

where the second sum is present when MATPOWER supplies `2*n_g` cost rows.
Generator rectangular bounds, PQ capability lines, dispatchable-load constant
power factor, bus shunts, and branch thermal limits are enforced. For branch
`i-j`, with MATPOWER transformer admittance blocks evaluated at
`phi_ij = angle_ij + step_ij*t_hat`, the lifted flow equations are

```text
P_ij = baseMVA*(Re(Yff)*c_ii + Re(Yft)*c_ij + Im(Yft)*s_ij)
Q_ij = baseMVA*(-Im(Yff)*c_ii - Im(Yft)*c_ij + Re(Yft)*s_ij)
P_ji = baseMVA*(Re(Ytt)*c_jj + Re(Ytf)*c_ij - Im(Ytf)*s_ij)
Q_ji = baseMVA*(-Im(Ytt)*c_jj - Im(Ytf)*c_ij - Re(Ytf)*s_ij).
```

Bus balance equates generated power minus fixed demand to incident branch flow
and shunt injection. The conic relaxation imposes
`c_ij^2+s_ij^2 <= c_ii*c_jj`; the independent rectangular ACOPF imposes the
corresponding voltage products exactly and supplies the feasible UB. PST tap
cost remains exactly zero in both models.

## Kocuk-Style Solver-Backed Spatial BNB

For each fixed tap, the oracle solves lifted SOCP nodes over spatial boxes in
the `c_ij / s_ij` variables. The implemented loop contains:

- solver-backed SOCP node solves;
- local lower bounds and feasible AC upper bounds;
- spatial branching over lifted trigonometric boxes;
- leaf tracking and box coverage evidence;
- Kocuk edge-minor EC rows from the Type-1 minor equality outer approximation;
- Kocuk SEP(M) McCormick separation cuts over the selected cycle family;
- Kocuk SEP(M_C^D) discretized McCormick separation cuts over that family;
- Kocuk SEP(S) SDP separation cuts over that family;
- deterministic fundamental-cycle-basis scheduling for scalable meshed runs,
  with all-simple-cycle scheduling retained only for small regression cases;
- Kocuk optimization-based OBBT bound tightening for local `c_ij/s_ij` boxes;
- Kocuk dual-based OBBT improvement from solver-backed box-bound dual rows;
- a dynamic AT envelope cut loop before branching.

Each fixed-tap lifted SOCP node includes four Kocuk edge-minor EC rows on a
nondegenerate `c_ij/s_ij` box, using Proposition 3.5 of the Kocuk paper. When
valid OBBT fixes one component exactly, the two voltage-side rows are paired
with a valid one-dimensional norm secant instead of dividing by a zero box
width. The matching AT envelope becomes one certified constant upper and one
constant lower plane. Thus an OBBT-fixed branch remains solver-active rather
than disabling EC/AT or crashing the node model.

The dynamic AT envelope cut loop solves the relaxed node, separates violated
arctangent-envelope cuts, re-solves the node, and records `cut_solves`,
`separated_cuts`, and `max_final_cut_violation`.

The Kocuk optimization-based OBBT slice solves the bound-tightening SOCP
subproblems from Sect. 3.8.1 for each ring branch variable
`c_ij` and `s_ij`, using the same fixed-tap lifted SOCP constraint system as
the node relaxation. When enabled, the tightened local box is used for the node
SOCP and subsequent EC/AT/SEP rows, while the spatial coverage certificate
continues to track the original branch boxes. Reports record
`obbt_bound_tightening`, `obbt_problems`, `obbt_improved_bounds`, and
`max_obbt_improvement`.

The Kocuk dual-based OBBT slice implements the Sect. 3.8.2 improvement step on
the same OBBT subproblem solves. For each solved lower/upper `c_ij/s_ij`
subproblem, the code separates the c/s box-bound dual-objective contribution
from the remaining dual objective constant, then re-evaluates the target bound
with the tightened box. Reports expose `obbt_dual_improvement`,
`obbt_dual_rows`, `obbt_dual_improved_bounds`,
`max_obbt_dual_improvement`, and `max_obbt_bound_dual_abs`. If the recomputed
dual update is below the numerical threshold, it is reported as
`KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT`, not as closure evidence.

The oracle exposes `KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY`, a
single solver-backed callback profile that enables the implemented Kocuk
components together: optimization-based OBBT, dual-based OBBT row reuse,
dynamic AT-envelope callbacks, discretized SEP(M_C^D), SEP(S), and the
combined SEP(M_D,S) cycle callback before spatial branching. The current ring
validation report runs this policy directly on the nonzero-tap ring demo. The
cycle callback scheduler records the branch-index/sign map for every selected
cycle and routes SEP(M), SEP(S), and SEP(M,S) rows back into the same SOCP node
coordinates. Small regression cases may select every simple cycle. Meshed
experiment cases use a deterministic spanning-tree fundamental cycle basis,
whose cardinality is `|E|-|V|+components` on the current simple graph, avoiding
factorial all-simple-cycle enumeration. A unified Kocuk cycle-family audit counts detected, scheduled,
and unsupported cycles. The 4-bus chorded case has three simple cycles but a
two-cycle fundamental basis; the active experiment schedules that basis and
reports `KOCUK_CONFIGURED_CYCLE_BASIS_FAMILY_SCHEDULER`. This means every
cycle in the configured basis is supported; it does not mean every simple
cycle was scheduled. The Kocuk paper explicitly uses a limited cycle set and
a fixed cycle basis for most instances. The all-simple mode
remains covered by the original three-cycle regression. Reports expose
`kocuk_cycle_family_scheduler`,
`kocuk_cycle_topology_scope`,
`supported_kocuk_cycle_family_lengths`, `detected_kocuk_cycle_families`,
`scheduled_kocuk_cycle_families`, and
`unsupported_kocuk_cycle_families`.

The Kocuk SEP(M) cycle-McCormick loop solves the paper's separation problem
(36) for every selected cycle. The cycle is triangulated into Kocuk Type-2
triangle minors and Type-3 quadrilateral minors, introducing bounded artificial
chords when required. Every bilinear minor term receives a McCormick envelope;
the Type-2 equations retain their diagonal voltage-square products. The
separator projects a valid affine row in edge `c/s` and bus `v_sq` coordinates
back into the SOCP node and records `cycle_sep_cuts` and
`max_final_cycle_sep_violation`. This voltage-aware construction replaces an
earlier chain-product prototype that became invalid after OBBT tightened the
edge boxes.

The Kocuk discretized SEP(M_C^D) slice implements the paper's box partition
construction (24) for the same selected SEP(M) family. Selected `c_ij/s_ij`
dimensions are bisected into a finite collection of local boxes; the separator
then enforces one common `(alpha, beta)` cut to be valid for every local
McCormick polyhedron `M_C(box_d)`, which is equivalent to separating from
`conv(union_d M_C(box_d))` using the paper's separation model (36).

The Kocuk SEP(S) cycle-SDP loop solves the paper's SDP separation problem for
the selected cycle minors by separating the current lifted
`(c_ij, s_ij, v_i)` point from the cycle SDP cone. Violated affine support rows
are injected back into the same SOCP node model, and the reports record
`cycle_sdp_sep_cuts`, `cycle_sdp_supported_cycle_family`,
`cycle_sdp_supported_cycle_lengths`, and `max_final_cycle_sdp_sep_violation`.

When both cycle separators are enabled, the node callback records Kocuk
SEP(M,S): the same relaxed node point is separated from both `M_C^D` and `S_C`,
the two resulting affine row families are injected into the same SOCP node, and
the reports record `cycle_ms_sep_cuts` and
`max_final_cycle_ms_sep_violation`.

This is Kocuk-style solver-backed spatial BNB with integrated Type-1 EC rows,
selected-cycle SEP(M) slices, selected-cycle SEP(S) slices, a combined
SEP(M,S) slice, selected-cycle SEP(M_C^D) discretized slices,
optimization-based and dual-based OBBT slices, and an AT-envelope cut slice.
These pieces are wired through one callback policy with all-simple regression
and fundamental-cycle-basis scheduling modes.
The fixed-tap solver now supports an unbudgeted `max_nodes=None` mode that
continues spatial branching until the requested lower/upper gap closes; the
active Benders report uses this mode and records `second_stage_oracle_status`.
It also supports a certificate mode with `min_solved_nodes`, used by the active
Benders report to keep branching under the same Kocuk callback policy even
when the root node already closes the numerical gap tolerance.
The solver-backed spatial BNB report also includes a fixed-tap branching
certificate on the same nonzero ring tap, with
`branching_certificate_status`, `branching_certificate_solved_nodes`,
`branching_certificate_leaves`, and `branching_certificate_gap` showing that
the implementation can close a genuine multi-node spatial tree rather than
only a root relaxation.
The gap-closure gate now rejects non-finite bounds and reversed lower/upper
bounds instead of accepting them through floating-point comparisons. The
implementation remains scoped to the `RingACCase` fixed-injection physical
model; a standard ACOPF network model and large-case callback integration are
publication-stage work.

## Luo-Mehrotra Cut Connection

The current Benders loop connects the first-stage master and second-stage
oracle through CGLP cuts. For solved spatial leaves, the implementation exports
audited SOCP dual objective rows and builds perspective leaf-epigraph rows:

```text
eta >= theta_leaf * y_t
```

In finite-domain mode, each tap gets local one-hot leaf regions before the
CGLP projection, producing cut coefficients over the full one-hot vector.
The ring Benders driver can also copy the same fixed-tap physical recourse
over a finite scenario support and aggregate the resulting scenario cuts with
the Luo-Mehrotra worst-case probability LP. This is a mathematical aggregation
step only; it does not add another physical patch beyond the PST tap.

The implementation now carries the following raw solver provenance into the
Benders cut/report trace:

- raw PST balance dual rows;
- raw PST loss epigraph dual rows;
- raw PST finite-domain `W x >= r - T y` rows;
- raw PST finite-domain multiplier contribution;
- raw PST symbolic master-row candidates under the solver dual convention,
  replacing the same-source fixed-y affine rows by `lambda * (T y - r)`;
- raw affine recourse rows for non-SOC solver constraints;
- raw affine multiplier contribution;
- raw affine symbolic constant-row candidates of the form `lambda * b`;
- raw SOC conic recourse rows;
- raw conic symbolic support-row candidates from SOC dual vectors applied to
  `SOC(t, x)`;
- leaf-level raw symbolic multiplier candidates assembled from the PST,
  affine, and conic symbolic pieces;
- raw symbolic multiplier node cuts that feed either the selected-tap BNU
  scenario-node CGLP or the finite-domain CGLP over fixed-tap local regions;
- finite-domain local-region CGLP now receives the full raw symbolic
  multiplier-node affine expression and raw constant from each fixed-tap BNU
  leaf, not a collapsed value-only selector row;
- row-level raw symbolic projection audit fields `raw_symbolic_source_rows`,
  `raw_symbolic_projected_rows`, `raw_symbolic_replaced_rows`,
  `raw_symbolic_unaccounted_rows`, and `raw_symbolic_projection_status`,
  proving that every raw PST, affine, and conic symbolic source row is either
  projected into the node cut or explicitly replaced by the PST-parametric row
  before the CGLP projection;
- BNU tap-domain audit fields `bnu_tap_status`, `bnu_taps`,
  `bnu_covered_taps`, and `bnu_missing_taps`, distinguishing selected-tap
  BNU cuts from finite-domain all-tap local-region CGLP cuts;
- a driving master-selected tap-set BNU/CGLP cut-pool mode that accumulates
  only the tap oracles already chosen by the master, projects their full raw
  symbolic multiplier-node rows through one all-domain CGLP union, pairs that
  row with the selected-tap raw-symbolic CGLP cut for strength at the current
  master point, and also adds a separate complement floor region instead of
  solving the full tap domain upfront;
- complement-floor certificate status, requiring every active complement-floor
  cut to carry the extra CGLP certificate row (`dual_row_count + 1`) in every
  finite-support scenario before it can cover unvisited tap regions;
- for finite-support Luo-Mehrotra scenario recourse, that tap-set BNU
  accumulation is scenario-local: each scenario stores only its own
  master-selected fixed-tap oracles and projects its own accumulated leaf
  regions before worst-case probability aggregation;
- finite-domain BNU sidecar and selector-bundle fields remain implemented as
  optional acceleration/audit paths, but the active report records
  `finite_domain_selector_bundle_status: NOT_USED`;
- selected-tap BNU leaf-union audit fields `bnu_leaf_status`, `bnu_leaves`,
  `bnu_dual_leaves`, and `bnu_missing_leaves`, proving whether all solved
  selected-tap Kocuk leaves have solver-dual rows before the CGLP projection;
- selected-tap BNU spatial partition audit fields `bnu_partition_status`,
  `bnu_partition_leaves`, `bnu_partition_gap`, and `bnu_partition_depth`,
  carrying the Kocuk leaf-box partition certificate into the same CGLP trace;
- scenario-node CGLP multiplier-certificate residuals for selected-tap BNU and
  finite-domain local-region projections;
- raw symbolic multiplier objective reconstruction audit against the solver
  dual objective;
- raw symbolic multiplier objective gap after same-source PST/affine
  replacement;
- master cut-row audit fields `master_cut_rows`, `master_active_cuts`,
  `master_cut_viol`, and `master_min_cut_slack`, which evaluate the current
  master solution against all previously generated CGLP/Benders rows;
- final master cut-row audit fields `final_master_cut_rows`,
  `final_master_active_cuts`, `final_master_cut_viol`, and
  `final_master_min_cut_slack`, which apply the same row-enforcement audit to
  the final master solve that provides the reported Benders lower bound;
- final master solution-identity fields `final_master_selected_tap`,
  `final_master_eta`, and `final_master_y`, which expose the actual one-hot
  lower-bound master solution and verify that the reported lower bound equals
  `final_master_eta` because PST tap position has no direct cost;
- fixed-leaf raw AC/SOCP multiplier coverage status, counting whether every
  solver constraint with a dual has been exported as a raw affine or SOC
  recourse row before symbolic multiplier node-row assembly;
- full raw constraint inventory and dual objective reconstruction gap.
- worst-case probability aggregation metadata for finite-support scenario cuts.

The raw PST finite-domain multiplier contribution applies solver multipliers to
the exported `W x >= r - T y` rows. Each raw PST row now also carries the
tap-domain coefficient snapshots for the PST-dependent recourse matrix `W(y)`;
the selected-tap coefficient snapshot is checked against the fixed-tap row, and
the report aggregates `raw_pst_recourse_matrix_parametric_rows`,
`raw_pst_recourse_matrix_coefficient_l1`, and
`max_raw_pst_recourse_matrix_selected_residual`. The raw PST symbolic
master-row candidates then expose the corresponding master-side affine pieces
using the solver dual objective convention `lambda * (T y - r)`. In the
leaf-level raw symbolic multiplier candidate, these PST parametric pieces
replace their same-source fixed-y affine constants instead of being added a
second time.
In selected-tap BNU mode, the resulting raw symbolic multiplier node cut from
the selected Kocuk leaf feeds the Luo-Mehrotra scenario-node CGLP directly
without calling auxiliary fixed-tap oracles for every tap, and the same
scenario-node CGLP solve now exports a multiplier-certificate residual
reconstructing the reported master cut from those BNU node rows. The BNU audit
also records the tap-domain status, the number of taps covered by the CGLP
node union, the number of solved selected-tap leaves, the number with solver
dual rows, and the missing-dual count; the all-covered selected-tap state is
reported as
`SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC`, which is
still selected-tap evidence rather than a full finite-domain parametric
closure. The same selected-tap BNU row now includes the spatial leaf partition
status, partition leaf count, volume gap, and maximum depth from the Kocuk
oracle's box-cover certificate. This proves that the CGLP handoff is backed by
a spatial leaf partition for the current second-stage tree, but it is still not
the complete arbitrary-network Kocuk callback family. The active report also
runs finite-domain local-region CGLP once as a non-driving sidecar audit over
the whole tap domain, reporting all-tap BNU coverage and certificate residuals
without using those sidecar rows as master cuts. In finite-domain local-region mode,
the same raw symbolic multiplier node-cut construction feeds the finite-domain
CGLP after fixed-tap local-region normalization as full raw affine
multiplier-node rows; it no longer collapses each leaf to a scalar selector
value before CGLP projection. Their raw constants and raw values are audited at
the source spatial leaves before projection.
The active code now uses a non-upfront-enumeration master-selected tap-set BNU
cut pool: each iteration reuses only previously selected tap oracles, projects
their raw symbolic leaf rows as an all-domain tap-set CGLP row, and also adds
one complement floor region for taps not yet selected by the master. This is
still partial because full finite-domain all-tap closure is not used as the
active proof.
For finite-support scenario recourse, the same mode keeps a separate selected
tap oracle history for each scenario case before scenario cut aggregation, so
scenario-local BNU rows are not mixed across load scenarios.
The row-level raw symbolic projection audit now records how many raw PST,
affine, and conic symbolic source rows exist at the leaf, how many are
projected into the node cut, how many same-source affine rows are replaced by
PST-parametric rows, and whether any source row remains unaccounted before the
CGLP handoff.
At the master layer, every generated cut is inserted as an explicit
`eta >= cut(y)` row. The trace now records how many such rows are present when
the master is solved, how many are active at the current one-hot solution, the
maximum row violation, and the minimum slack. This closes the previous evidence
gap between "cut generated" and "cut enforced by the master MILP", but it is
still not the complete symbolic parametric multiplier-row system.
The zero-cost tap tie rule is now also solver-backed: the master first solves
the true lower-bound MILP and then solves a second MILP constrained to the same
lower-bound face to choose the deterministic center-first representative. This
does not add a physical tap cost and no longer scans every tap candidate in
Python to choose the master solution.
The Benders report additionally records whether the selected-tap BNU/CGLP rows
drive those master rows (`bnu_cuts_drive_master`), whether the generated
CGLP/Benders rows drive those master rows (`cglp_cuts_drive_master`), how many
post-hoc fallback rows were needed (`validated_fallback_cut_count`), and
whether every actual master cut passes the solver-backed symbolic CGLP
certificate (`master_solver_backed_cut_status`), and
whether the active master/recourse/cut/aggregation chain satisfies the strict
two-stage Luo-Mehrotra gate (`strict_luo_decomposition_status`), and
whether the oracle calls follow master-selected taps rather than an upfront
full-domain enumeration (`oracle_call_policy`).
Cut acceptance in the active path now first uses the solver-backed symbolic
CGLP certificate: dual-row count, CGLP multiplier residual, raw symbolic node
reconstruction gap, Kocuk leaf partition status, missing-dual count, raw
AC/SOCP row coverage, and per-scenario CGLP certificate count/residual rows
must pass. For finite-support Luo aggregation, the gate also checks the
aggregated lower-bound slack formed with the same worst-case probability row as
the master cut. If a selected-tap raw CGLP certificate is insufficient, the
active no-selector path generates the complement-floor CGLP row before any
tap-domain AC sweep, and strict solver-backed validation disables the
post-hoc AC-sweep fallback. The all-tap AC sweep remains only as a legacy
fallback outside the active proof path that connects BNU rows to the master.
The reported Benders lower bound comes from a final master solve after all
generated cuts are added; that solve now carries the same cut-row count,
activity, violation, minimum-slack audit, selected tap, eta, and one-hot
`y` vector under the `final_master_*` fields. The feasible PST output remains
the incumbent field `reported_solution_tap`, not necessarily the lower-bound
master's selected tap after the gap has already closed.
The raw affine multiplier contribution applies solver multipliers to every
exported non-SOC affine recourse row. The raw affine symbolic constant-row
candidates expose the `lambda * b` pieces for affine rows that do not carry a
first-stage technology coefficient. The raw conic symbolic support-row
candidates expose the support pieces obtained by applying SOC dual vectors to
the exported `SOC(t, x)` row representation. The leaf-level raw symbolic
multiplier candidates assemble the PST, affine, and conic symbolic pieces at a
fixed spatial leaf; the raw symbolic multiplier objective reconstruction audit
records the resulting gap to the solver dual objective. The raw multiplier-row
ledger records the count of raw PST-parametric, non-SOC affine, and SOC/conic
source rows covered by multiplier rows, plus any uncovered count; the active
demo requires this count to close with zero uncovered rows before the Benders
gap can be accepted. The scenario raw multiplier-row ledger repeats that gate
for every finite-support scenario CGLP row before worst-case aggregation. The
Benders trace now
also records `raw_symbolic_coverage`; the current fixed-leaf gate reports
`FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC` when every
solver dual row at the selected leaf has a raw affine or SOC recourse-row
export. This is different from `raw_unexported_rows`: that inventory column
counts solver rows that have not been exported as PST-parametric
`W x >= r - T y` rows, whereas `raw_recourse_unexported` and
`raw_symbolic_coverage` audit the fixed-leaf raw AC/SOCP recourse-row export
needed before multiplier assembly. These rows and audits form the active
Kocuk/Luo closure certificate surface for the ring PST demo.

## Demo Case Requirement

The current acceptance demo is a small ring AC case with the PST branch located
on the ring. The best tap is `-1`, and the zero tap is feasible but worse. This
matters because a zero optimal tap would not verify the physical PST
optimization behavior requested for this project.

Authoritative evidence:

- `results/validation/ring_ac_pst_validation.md`
- `results/validation/ring_solver_backed_spatial_bnb.md`
- `results/validation/ring_benders_decomposition.md`
- `results/validation/theory_mainline_pst_closure.md`

## Remaining Publication Gaps

The minimal active ring closure remains `PASS`. The 4-bus chorded-mesh gate now
also passes: the active two-scenario path evaluates taps `(0,-1)`, matches the
zero-cost nonzero AC tap `-1`, and certifies `LB=5.685686e-4`,
`UB=5.685943e-4`, and a `0.00453%` relative gap. The synthetic result is not a
publication-scale algorithmic claim.

The first standard-network transfer gate now also passes on immutable
`PGLib-OPF v23.07 pglib_opf_case5_pjm` data. The MATPOWER layer preserves bus
loads and shunts, all generator P/Q bounds and costs, PQ capability curves,
dispatchable-load power factor, branch charging, transformer ratio/shift,
thermal limits, angle-limit sentinel semantics, and inactive equipment. A PST
is placed before optimization on minimum-rated cycle branch `4-5`; its seven
positions are `(-3,...,3)`, its step is one degree, and its direct cost is zero.
The external AC audit and B3/B4/B5/M all select tap `-2`:

- B1 AC truth: `15004.650508222`;
- B2 direct MISOCP selects `-3` with `0.097524%` LB/AC-UB gap;
- B3 plain-SOCP Luo: `0.032886%` final gap;
- B4 Kocuk-Luo without pOBBT: `9.85e-8%` final gap;
- B5 and M with perspective/pOBBT: `1.70e-7%` final gap.

B3/B4/B5/M use the integer master and only call its selected tap; B1 is not read
by their active path. Every fixed-tap conic row has a finite dual, the spatial
leaf cover feeds the local BNU, and the resulting scenario CGLP row returns to
the same master. The standard seven-tap run nevertheless visited all seven
taps. With certificate work disabled, M naturally branches in five of seven
oracles and processes `17` main-loop nodes versus B5's seven roots. M and B5
still end at the same bound, while M takes `68.47 s` versus B5's `31.98 s`.
It is therefore a correctness/transfer and active branch-path result, but not
evidence of pruning or runtime advantage. Authoritative raw and rendered evidence is in
`results/experiments/pglib_case5_comparators.json` and
`results/experiments/pglib_case5_comparators.md`.

The second standard exactness gate now passes on immutable
`PGLib-OPF v23.07 pglib_opf_case14_ieee` data (SHA-256
`bd5c568621de65e4b0922317010868bc7fa94173807faa10ea8fdbbe77c28106`).
The predeclared placement rule uses only the zero-tap AC solution: among rated
nontransformer cycle edges it ranks `max(S_ij,S_ji)/RATE_A` and selects branch
index `1` (`1-5`). With seven one-degree positions and zero direct tap cost:

- B1 AC truth selects tap `-2`, objective `2177.013687795`;
- B2 solves one direct finite-disjunction MISOCP, selects tap `-3`, and reports
  valid `LB=2175.704406020`, `UB=2177.069859180`, gap `0.062720%`;
- B3 selects tap `-2` and closes at `0.060134%`;
- B4, B5, and M select tap `-2` and close near `5e-7%`.

All seven methods pass their own solver and physical gates. B3/B4/B5/M each
visit all seven tap vectors. B4 and M are allowed to branch in the active loop,
but case14 closes every oracle at its root (`branching_oracles=0`), so M and B5
have the same bound and this case supplies no branching or pruning benefit.
The authoritative artifacts are
`results/experiments/pglib_case14_comparators.json` and
`results/experiments/pglib_case14_comparators.md`.

The first multi-PST correctness gate also passes on case5. The same zero-tap
loading rule selects cycle branches `(5,2)` before optimization. Two PSTs with
domains `(-1,0,1)` create nine tap vectors; B1 and B3/B4/B5/M select nonzero
vector `(-1,1)` at objective `15004.650508222`. M naturally branches in eight
oracles and closes near `2.35e-7%`, but it visits all nine vectors and takes
`114.88 s` versus B5's `50.96 s`. B2 retains a `14.540740%` gap. This proves
that the physical, master, Kocuk, and Luo code paths accept multiple PSTs; it
does not prove decomposition advantage. Evidence is in
`results/experiments/pglib_case5_pst2_comparators.json/.md`.

The open gates are:

1. **Transfer breadth.** The standard path has passed `case5_pjm` and
   `case14_ieee` with one PST. `case9` is not in PGLib v23.07 and cannot count
   toward this gate. The next strict case is `case30_ieee`, followed by
   stressed variants, nontrivial transformers, and larger multi-PST domains
   without changing the mathematical path.
2. **Algorithmic benefit.** With perspective core weight `0.99`,
   the master floor is `5.685621e-4`; sixteen selective pOBBT rows per scenario,
   `32` in the two-scenario run, remain active through Kocuk/Luo. The strict
   absolute tolerance is `5e-7`, the angle branching tolerance is `1e-8`, and a
   separate certificate processes at least three spatial nodes. This closes the
   demo without visiting tap `+1`. On both standard cases M visits all seven
   taps; case14 needs no child spatial node and M is not faster than its
   root-only B5 ablation. The two-PST case5 gate also visits all nine vectors
   and is slower than B5. No decomposition-performance claim is supported yet.
3. **Uncertainty evidence.** The two multipliers `(0.999, 1.001)` and total
   variation radius `0.4` are an integration test only. A publication claim
   needs documented uncertainty construction, calibrated ambiguity radii, and
   out-of-sample risk comparisons.
4. **Scale and remaining comparators.** The complete B0-B5-M surface is now
   implemented, including one-model B2 and root-only B5. The current standard
   master still uses one binary per Cartesian tap vector, so its width grows as
   the product of device-domain sizes. Replacing that publication blocker with
   a factorized per-PST encoding, then running component ablations, 4+ PSTs,
   repeated timing, larger domains, and anytime LB/UB records remains open.

The experiment design and current checkpoint are recorded in
`docs/superpowers/specs/2026-07-11-trans-power-systems-experiment-design.md`
`results/experiments/meshed_topology_gate.md`, and
`results/experiments/pglib_case14_comparators.md`. Until these four gates close,
the correct publication status is `PARTIAL / NOT READY FOR TRANS SUBMISSION`.
