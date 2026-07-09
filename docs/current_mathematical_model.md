# Current Mathematical Model

Status: PARTIAL / NOT COMPLETE

This document records the mathematical model that is currently implemented in
the repository. It is intentionally scoped to the current code state and does
not claim Transactions-ready closure.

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
`pst_recourse_matrix_parametric_status:
PST_RECOURSE_MATRIX_ROWS_EXPORTED_NOT_CGLP_INTEGRATED`, plus
`integrated_benders_kocuk_luo_status: PST_RECOURSE_MATRIX_PARAMETRIC_FAIL` and
`active_ring_kocuk_luo_solver_backed_closure_status:
INTEGRATED_KOCUK_LUO_GATE_FAIL`. The strict two-stage chain is therefore
visible, but the active Kocuk-Luo closure gate is deliberately not passed:
raw PST rows now export tap-domain coefficient snapshots for the
PST-dependent recourse matrix `W(y)`, but selected-tap CGLP node cuts do not
yet use those rows as valid global recourse-matrix parametric cuts. The report
also records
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
`master_visited_taps: 13/13`, and `master_visited_all_taps: True`, so the
integrated gate rejects the current run first on PST recourse-matrix
parameterization, before any full-domain visitation claim could be used as
closure evidence.
The active ring report uses solver-backed Kocuk callback-policy second-stage
calls and records `second_stage_oracle_status: PASS`. The Benders closure gate
now also requires `second_stage_scenario_kocuk_status: PASS`, computed over
every finite-support scenario oracle rather than only the first oracle kept in
the iteration summary. The active Luo
finite-support recourse is non-degenerate, with
`scenario_load_multipliers: (0.998, 1.002)` and distinct scenario cut values.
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
gate returns `PST_RECOURSE_MATRIX_PARAMETRIC_FAIL`, not `PASS`. The strict and integrated gates now
also inspect the cut pool directly and reject any cut whose `row_mode` or
`source` is a post-hoc fallback, so a supplied PASS status string or zero
fallback count cannot reintroduce enumeration-backed rows into the strict
two-stage claim. The Benders report now also records
`active_ring_kocuk_luo_solver_backed_closure_status:
INTEGRATED_KOCUK_LUO_GATE_FAIL` as the active-ring executable Kocuk-Luo
solver-backed closure gate. It also records
`second_stage_branching_certificate_status`,
`second_stage_branching_certificate_solved_nodes`, and
`second_stage_branching_certificate_gap`, so the multi-node Kocuk spatial BNB
certificate is attached to the actual two-stage recourse trace rather than
only to a standalone Kocuk report. `Status: PARTIAL` and
`theory_closure_status: NOT_FULL_KOCUK_LUO_SYMBOLIC_CLOSURE` remain the
theory-level status until the complete Kocuk branch-and-cut family and
Luo-Mehrotra symbolic multiplier-row master cuts are implemented.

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
(v_sq, c, s, theta, abs_theta_1, abs_theta_2, vdev, loss)
```

The fixed-tap AC solve supplies incumbent feasible upper bounds. It now uses
one slack bus plus `bus_count - 1` voltage-angle and voltage-magnitude pairs,
so the same physical AC recourse can supply upper bounds for 3-bus and
larger RingACCase cycle demos. The lifted SOCP relaxation supplies
solver-backed lower bounds and dual information for cut provenance.

## Kocuk-Style Solver-Backed Spatial BNB

For each fixed tap, the oracle solves lifted SOCP nodes over spatial boxes in
the `c_ij / s_ij` variables. The implemented loop contains:

- solver-backed SOCP node solves;
- local lower bounds and feasible AC upper bounds;
- spatial branching over lifted trigonometric boxes;
- leaf tracking and box coverage evidence;
- Kocuk edge-minor EC rows from the Type-1 minor equality outer approximation;
- Kocuk all-simple-cycle SEP(M) McCormick separation cuts for RingACCase cycles;
- Kocuk all-simple-cycle SEP(M_C^D) discretized McCormick separation cuts;
- Kocuk all-simple-cycle SEP(S) SDP separation cuts for RingACCase cycles;
- Kocuk cycle-family scheduler audit over detected simple cycle families;
- Kocuk optimization-based OBBT bound tightening for local `c_ij/s_ij` boxes;
- Kocuk dual-based OBBT improvement from solver-backed box-bound dual rows;
- a dynamic AT envelope cut loop before branching.

Each fixed-tap lifted SOCP node now includes four Kocuk edge-minor EC rows per
branch, using Proposition 3.5 of the Kocuk paper with the current local
`c_ij / s_ij` spatial bounds and the implemented voltage-square bounds. These
rows strengthen the Type-1 minor equality relaxation beyond the base edge SOC
cone.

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

The ring oracle also exposes `KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY`, a
single solver-backed callback profile that enables the implemented Kocuk
components together: optimization-based OBBT, dual-based OBBT row reuse,
dynamic AT-envelope callbacks, discretized SEP(M_C^D), SEP(S), and the
combined SEP(M_D,S) cycle callback before spatial branching. The current ring
validation report runs this policy directly on the nonzero-tap ring demo. The
cycle callback scheduler now detects supported oriented simple cycles,
records the branch-index/sign map for each edge, and routes SEP(M), SEP(S), and
SEP(M,S) rows back into the same SOCP node coordinates. Reports expose
`three_cycle_callback_scheduler`, `detected_three_cycles`, and
`scheduled_three_cycles`. A separate SDP-cycle scheduler counts the supported
all-simple-cycle family used by SEP(S); reports expose
`sdp_cycle_callback_scheduler`, `detected_sdp_cycles`, and
`scheduled_sdp_cycles`. A unified Kocuk cycle-family scheduler then counts all
detected simple cycle families in the demo topology, the subset covered by the
implemented simple-cycle SDP and simple-cycle McCormick callback families, and the
remaining unsupported cycles. The solver-backed tests now include a 4-bus
ring whose only simple cycle has length 4; the all-simple-cycle scheduler
detects it, schedules it, and separates both SEP(M) McCormick and SEP(S) SDP
cuts inside the spatial BNB oracle. The tests also include a 4-bus chorded
meshed case with two triangular cycles and one four-cycle; the same
solver-backed callback policy schedules all detected simple cycles and reports
`KOCUK_GENERAL_MESHED_SIMPLE_CYCLE_CALLBACK_SCHEDULER` under
`kocuk_cycle_topology_scope`;
reports expose `kocuk_cycle_family_scheduler`,
`kocuk_cycle_topology_scope`,
`supported_kocuk_cycle_family_lengths`, `detected_kocuk_cycle_families`,
`scheduled_kocuk_cycle_families`, and
`unsupported_kocuk_cycle_families`.

The Kocuk SEP(M) cycle-McCormick loop solves the paper's separation problem
(36) for every detected simple cycle in the RingACCase topology. The separator
uses a chain-product McCormick lift of the oriented cycle product, adds
violated affine rows back into the same SOCP node model, and records
`cycle_sep_cuts` and `max_final_cycle_sep_violation` in the reports.

The Kocuk discretized SEP(M_C^D) slice implements the paper's box partition
construction (24) for the same all-simple-cycle SEP(M) family. Selected `c_ij/s_ij`
dimensions are bisected into a finite collection of local boxes; the separator
then enforces one common `(alpha, beta)` cut to be valid for every local
McCormick polyhedron `M_C(box_d)`, which is equivalent to separating from
`conv(union_d M_C(box_d))` using the paper's separation model (36).

The Kocuk SEP(S) cycle-SDP loop solves the paper's SDP separation problem for
all detected simple-cycle minors by separating the current lifted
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
all-simple-cycle SEP(M) slices, all-simple-cycle SEP(S) slices, a combined
SEP(M,S) slice, all-simple-cycle SEP(M_C^D) discretized slices,
optimization-based and dual-based OBBT slices, and an AT-envelope cut slice.
These implemented pieces are now wired through a single ring callback policy
with detected oriented simple-cycle scheduling and supported SDP-cycle family
scheduling plus the unified all-simple-cycle scheduler for the demo topology.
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
It is still not a complete
Kocuk-paper branch-and-cut closure beyond RingACCase topology because
arbitrary-network callback integration for general networks, plus the
Luo symbolic closure, remain open.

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
needed before multiplier assembly. These rows and audits move the
implementation closer to Luo-Mehrotra multiplier-row cuts, but they are
not yet a complete symbolic parametric master-cut system.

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

## Remaining Mathematical Gaps

The current model remains PARTIAL / NOT COMPLETE for two reasons:

1. The Kocuk oracle has solver-backed spatial BNB, Type-1 edge-minor EC rows,
   all-simple-cycle SEP(M) McCormick cuts, all-simple-cycle SEP(S) SDP cuts,
   combined SEP(M,S) cuts, all-simple-cycle SEP(M_C^D) discretized cuts,
   optimization-based OBBT, dual-based OBBT row reuse, and dynamic AT envelope
   cuts wired through `KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY`. The cycle
   scheduler detects the demo's oriented simple cycle and the supported SDP
   cycle family, recording `detected_three_cycles == scheduled_three_cycles == 1`
   and `detected_sdp_cycles == scheduled_sdp_cycles == 1`; the unified
   `kocuk_cycle_family_scheduler` records
   `detected_kocuk_cycle_families == scheduled_kocuk_cycle_families == 1` and
   `unsupported_kocuk_cycle_families == 0` for this demo topology. A separate
   solver-backed callback-policy regression covers a chorded 4-bus meshed
   topology and reports `KOCUK_GENERAL_MESHED_SIMPLE_CYCLE_CALLBACK_SCHEDULER`.
   This is still not a generic complete branch-and-cut callback loop over
   arbitrary non-RingACCase AC network models and every Kocuk strong cut
   family.
2. The Luo-Mehrotra loop has a real master, second-stage oracle, CGLP cuts, raw
   dual rows, raw PST multiplier contribution, raw PST symbolic master-row
   candidates, raw affine multiplier contribution, raw affine symbolic
   constant-row candidates, raw conic symbolic support-row candidates, and
   leaf-level raw symbolic multiplier candidates with fixed-leaf objective
   reconstruction audits. Selected-tap raw symbolic multiplier node cuts now
   feed the BNU scenario-node CGLP with a scenario-node CGLP
   multiplier-certificate residual, the BNU tap-domain audit records whether
   the CGLP union covers only the selected tap or the full finite tap domain,
   the BNU leaf-union audit records all solved selected-tap leaves and any
   missing solver-dual rows before CGLP projection,
   the BNU partition audit records the Kocuk spatial leaf-box cover status,
   volume gap, and depth for that scenario-node union,
   the active report deliberately does not use the finite-domain selector
   bundle or all-tap BNU audit as the main closure path,
  `raw_symbolic_coverage` records that the
  fixed-leaf raw affine/SOC recourse-row export covers every solver dual row
  before node-row assembly, `fixed_leaf_symbolic_multiplier_closure_status: PASS`
  gates the active master cuts on that row ledger plus symbolic multiplier
  count/residual checks, and
  `raw_multiplier_row_ledger_closure_status: PASS` gates the same active cuts
  on the raw multiplier-row ledger for PST-parametric, non-SOC affine, and
  SOC/conic source rows and checks the scenario raw multiplier-row ledger for
  every finite-support scenario CGLP cut,
  `complement_floor_certificate_status: PASS` gates the complement-floor BNU
  cuts on the extra CGLP certificate row required to protect unvisited tap
  regions in each finite-support scenario,
  `pst_recourse_matrix_parametric_status:
  PST_RECOURSE_MATRIX_ROWS_EXPORTED_NOT_CGLP_INTEGRATED` records the current
  main blocker: selected-tap raw PST rows now carry full tap-domain `W(y)`
  coefficient snapshots, but those coefficients are not yet integrated into a
  valid global BNU/CGLP cut for unvisited taps,
  `active_ring_kocuk_luo_solver_backed_closure_status:
  INTEGRATED_KOCUK_LUO_GATE_FAIL` records that the active-ring Kocuk-Luo
  solver-backed trace is not accepted under that blocker, while
  complement-before-sweep selected-tap cut repair, disabled post-hoc AC-sweep
  fallback, and direct rejection of any post-hoc fallback `row_mode` or
  `source` remain enforced, `second_stage_branching_certificate_status: PASS`
  attaches a multi-node Kocuk callback-policy spatial BNB certificate to the
  active nonzero-tap Benders recourse, the numerical Benders gap closes on the
   nonzero-tap ring demo, every actual master cut is gated by
   `master_solver_backed_cut_status: PASS`, the strict two-stage chain is
   gated by `strict_luo_decomposition_status: PASS`, and the Benders driver also has Luo-Mehrotra
   worst-case probability aggregation over finite-support ring PST
   recourse scenarios. The code still lacks a
   complete symbolic parametric multiplier-row system generated from every raw
   AC/SOCP constraint multiplier together with the full Kocuk branch-and-cut
   family.

Until both gaps are closed and verified on the nonzero-tap ring demo, the
project must remain labeled PARTIAL / NOT COMPLETE.
