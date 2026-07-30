# Current Mathematical Model

Status: IMPLEMENTED CORE AND CASE57 1%-EPSILON M GATES PASS; STRICT ROBUST B2 AND PUBLICATION PROGRAM PARTIAL

Scope: active `RingACCase` closure plus the factorized PGLib/MATPOWER case5
one- and two-PST gates, the case14 transfer/exactness gate, the case30
budgeted B0+B2/B5 runs, four/six-PST three-tap scaling, four-PST 13-tap
anytime diagnostics, the case57 four-PST three-tap deterministic and
three-scenario requested-epsilon Kocuk-Luo certificates, the strict case30
Scheme-A B1 truth certificate, the
controlled case30 two-PST all-leaf Kocuk-Luo exactness gate, and the
shared-selector two-scenario case5 TV-DRO implementation and robust B0/B1
truth gates, the independent four-scenario case5 Kocuk-Luo/AC truth gate,
plus the implemented spatial TRAIN/CALIBRATION/TEST and
resource-audited held-out G4 experiment pipeline and the previously registered
case5/case14/case30 G4 suite (not executed and now blocked pending protocol
replacement), and the
resource-audited all-scenario Luo oracle scheduler with a
stagewise common-core B2/Luo comparison protocol, plus a frozen repeated-run G3
campaign and paired claim-aligned B2-B5 cross-instance decision rule (not yet
publication-scale executed)

Publication Readiness: PARTIAL

This document records the mathematical model that is currently implemented in
the repository. It is intentionally scoped to the current code state and does
not claim Transactions-ready publication readiness.

Current realistic-range boundary (2026-07-23): the strongest case30 two-PST,
13-position TRAIN row has a `0.774%` interval, strict Luo PASS, integrated
Kocuk--Luo PASS, physical original AC, and `44/169` combined access, but its
aggregate method row remains PARTIAL because one partition-reference
construction and two reference selections fail. The case14 four-PST,
13-position same-P/Q reconstruction direction is frozen after three negative
case-design mechanisms and is not an open experimental target. The active
campaign changes only the case30 load-distribution input through a
preregistered total-load-preserving dual-recipient row; no selector, fallback,
penalty, cut family, or physical equation is changed.

The realistic-range experiment domain is fixed at 13 positions separated by
`2.5` degrees (`-15` to `+15` degrees). A paper-admissible realistic-range row
must not close near zero: at least one selected PST must have absolute tap
index four (`10` degrees). It must also show at least `5%` original-AC
improvement, certify at most `1%` final gap, and have improvement at least five
times that gap. These are case-evidence materiality gates, not modifications
to the Luo--Mehrotra master, Kocuk spatial relaxation, pOBBT, or dual cuts.

The dual-recipient AC funnel now passes at the lowest frozen share `12.5%`:
fixed far tap `(4,0)` is physical, improves zero tap by `20.7063%`, and beats
the best sampled inner tap by `2.6535%`. This is AC case-design evidence only.
Exactly one unchanged-V4 TRAIN M preflight is frozen; no discrete optimum,
FORMAL result, B2 comparison, or realistic-range closure follows from the AC
screen.

That TRAIN M preflight is now `NO_GO`. It selects `(4,0)` and reaches a
`1.9096%` interval with strict/integrated PASS, missing dual leaves zero,
physical AC, `20.7063%` benefit, and `45/169` combined access, but two
partition-reference constructions and two reference selections fail and one
fallback occurs. Benchmark status is therefore PARTIAL and the
dual-recipient FORMAL factor remains unopened.

Long FORMAL runners may use an external read-only monitor thread to snapshot
the active Luo frame's already completed iteration and oracle records. This
keeps the frozen `matpower_luo.py` and benchmark hashes unchanged. The monitor
persists incumbent tap, AC statuses, evaluated/reference touch counts, oracle
and spatial-node counts, missing dual leaves, reference failures, elapsed
wall, and certificate state; it writes no solver or mathematical state and
cannot resume or influence the solve.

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

## Theory-To-Code Map

| theory item | active code modules |
| --- | --- |
| Luo first-stage master, all-scenario oracle scheduling, scenario cuts, CGLP, ambiguity aggregation, and outer loop | `matpower_luo_master.py`, `matpower_cglp.py`, `luo_mehrotra_decomposition.py`, `matpower_luo.py`, `matpower_luo_support.py` |
| Kocuk lifted SOCP, EC/AT and cycle separation, OBBT, spatial branching, and terminal box cover | `matpower_socp.py`, `matpower_kocuk.py`, `matpower_cycle.py`, `matpower_obbt.py`, `matpower_native_obbt.py`, `matpower_spatial_bnb.py` |
| Mainline parameterized perspective, native canonical-SOCP dual-face selection, and pOBBT rows `R y + Q x >= s` | `parametric_obbt.py`, `matpower_perspective.py`, `matpower_perspective_dual_selection.py`, `matpower_perspective_anchors.py`, `matpower_perspective_solver.py` |
| All-`y` spatial-leaf hard/complete recourse dual rows, inherited-partition reference separation, feasibility regions, full-leaf CGLP, transfer matrix, and registered ablation | `matpower_leaf_parametric.py`, `matpower_cut_transfer.py`, `matpower_partition_transfer_ablation.py`, `matpower_perspective.py`, `matpower_cglp.py`, `matpower_luo.py` |
| PST first-stage selector and tap-dependent second-stage AC/SOCP coefficients | `matpower_network.py`, `matpower_socp.py`, `matpower_acopf.py`, `matpower_direct_disjunction.py` |
| Independent exact discrete-PST AC comparator, used only for mutually supported global-solver validation | `matpower_discrete_acopf.py`, `experiments/run_discrete_acopf_comparator.py` |
| Ring terminal closure for raw dual rows, BNU/CGLP, Kocuk spatial BNB, and strict Luo connection | `ring_socp_node.py`, `ring_socp_duals.py`, `ring_spatial_bnb.py`, `ring_benders_cglp.py`, `ring_benders_decomposition.py` |
| Deterministic and robust B0/B1 global-AC reference certificates | `pglib_truth_audit.py`, `pglib_robust_ac_audit.py`, `pglib_truth_reference.py` |
| Common B0-B5/M experiment surface, named cases, artifacts, and CLI | `pglib_publication_benchmark.py`, `pglib_small_case_matrix.py`, `experiments/run_pglib_small_case_matrix.py` |
| Predeclared G3 repetitions, artifact/resource audits, B2-B5 paired statistics, and claim-aligned cross-instance majority gate | `pglib_g3_campaign.py`, `experiments/run_pglib_g3_campaign.py`, `experiments/assess_pglib_g3_suite.py`, `experiments/pglib_g3_suite.json` |
| Power-factor-preserving spatial scenarios, immutable split manifests, and common scenario resolution | `matpower_uncertainty.py`, `matpower_direct_disjunction.py`, `matpower_luo.py`, `pglib_publication_benchmark.py` |
| Fixed-tap OOS AC recourse, paired inference, radius calibration, frozen protocol/auditor, cross-instance G4 aggregation, and execution drivers | `matpower_oos_evaluation.py`, `matpower_dro_experiment.py`, `pglib_g4_protocol.py`, `pglib_g4_suite.py`, `experiments/run_pglib_dro_oos.py`, `experiments/run_pglib_g4_protocol.py`, `experiments/assess_pglib_g4_suite.py`, `experiments/pglib_g4_suite.json` |

The detailed executable checklist remains in
`results/validation/theory_mainline_pst_closure.md`; this table identifies the
driving modules rather than treating isolated envelope or smoke tests as the
algorithmic closure.

## Factorized First-Stage Master

For PST devices `p in P`, each with local tap domain `T_p`, the active standard
case master uses one local binary per device and tap:

```text
y_{p,k} in {0, 1}
sum_{k in T_p} y_{p,k} = 1                    for every p in P
n_y = sum_{p in P} |T_p|
eta >= global_floor
min eta
```

There is no direct tap term in the objective. PST tap position has exactly zero
first-stage cost; it changes value only through second-stage AC/SOCP physics.
Generated recourse rows have factorized width:

```text
eta >= alpha + sum_p sum_{k in T_p} beta_{p,k} y_{p,k}.
```

The PST phase shift is already an affine image of the same selector:

\[
\theta_p(y)=\sum_{k\in T_p}y_{p,k}\theta_{p,k}
           =\Delta_p\sum_{k\in T_p}k\,y_{p,k}.
\]

This is an existing physical identity, not a proposed strengthening. The
DistFlow note has specified the tap-specific one-hot phase-angle sum, the
typical \([-15^\circ,15^\circ]\) range, and \(2.5^\circ\) resolution since
commit `87ef9c6`. The implementation is equivalent:
`PSTDevice.shift_deg(k)=k*step_deg`; each local perspective copy uses the
branch admittance at that fixed angle, and the local flows are summed under
the one-hot links. At a pure selector point this is exactly
\(\theta_p=\Delta_pk\).

Integral product-one-hot points are in bijection with complete PST tap vectors.
The selector is encoded as `factorized_per_pst_one_hot`, and its width is the
sum of local domain sizes rather than their product. Cartesian product is materialized only by B1.
This applies to deterministic and robust exhaustive truth and narrowly scoped
small-domain audit tests. B2-B5/M
construct neither variables, cuts, floors, anchors, nor stopping limits from
that product.

## Independent Direct Discrete-AC Comparator

The publication comparison path now also has an independent, exact nonconvex
MIQCP formulation. It is not part of M and exports no cut, dual row, bound, or
incumbent to the Kocuk--Luo algorithm. For each PST `p`, local tap `k`, and
rectangular endpoint-voltage component `x` with finite bounds `[l,u]`, it uses

```text
x_{p,k} = y_{p,k} x
l y_{p,k} <= x_{p,k} <= u y_{p,k}
x-u(1-y_{p,k}) <= x_{p,k} <= x-l(1-y_{p,k}).
```

Because `y` is binary, these four linear rows are the exact binary-continuous
product graph. For a PST branch, the exact rectangular AC branch-flow
quadratics are written separately at each constant tap angle and summed:

```text
P_ij = sum_k P_ij,k(e_i,p,k, f_i,p,k, e_j,p,k, f_j,p,k),
Q_ij = sum_k Q_ij,k(e_i,p,k, f_i,p,k, e_j,p,k, f_j,p,k).
```

At a one-hot solution, all inactive local voltages are zero and the selected
quadratic is exactly the existing fixed-tap AC equation. Thus no trigonometric
approximation and no complete tap-vector disjunction is introduced. The model
has `sum_p |T_p|` binaries and never calls `tap_vectors()`; its Cartesian count
is reported only as a denominator. Gurobi `NonConvex=2` supplies the incumbent,
global `ObjBound`, and spatial MIQCP termination status. The returned voltage
and generation point is independently re-audited through the fixed-tap AC
physics.

This comparator has a deliberately narrow role. A `PASS` requires Gurobi
`OPTIMAL`, the requested global gap, a finite ordered lower bound, the AC
physical audit, zero tap cost, a nonzero selected tap, and agreement with the
declared reference tap/objective when supplied. A time-limited incumbent is
reported as `PARTIAL` even if it agrees with M. Fixed-selector tests establish
objective/physics equivalence with `solve_fixed_tap_acopf`; a case5 test also
matches the independent B1 optimum while monkey-patching Cartesian tap
materialization to fail. This comparison does not alter the frozen rule that
Kocuk spatial nodes, leaf-parametric SOCP duals, BNU/CGLP, and Luo aggregation
remain on the audited Clarabel path.

The formal deterministic comparator uses the primary case14 four-PST,
three-level model and begins from the zero-tap AC point, not from the proposed
tap. With 12 selector binaries, four threads, and Gurobi 13.0.2, it discovers
`(-1,-1,1,1)` and terminates `OPTIMAL` after 470,182 spatial nodes. Its
solver-backed interval is `[2176.1374676887244, 2176.139429978306]`, with
relative gap `9.0173e-7`; the objective agrees with M/B1 within `1e-11` and the
AC audit gives `7.0225e-13` MVA maximum balance residual and zero limit
violation. Direct-solver time is `275.748 s`; total process wall including the
independent `7.960 s` zero-tap AC initialization is `283.746 s`. The artifact
is `pglib_case14_pst4_direct_discrete_acopf_comparator_zero_start_v1.json`,
SHA-256 `f76fb3738433991b0853609c1bb28244241007dc5edce639c6ba226f58c0d7cb`.
This closes the deterministic mutually supported global-solver comparison; it
does not claim a direct extensive-form solution of the three-scenario DRO
model.

## Factorized Perspective Recourse And pOBBT

The network state `x` remains shared. For PST `p` on branch `(i_p,j_p)`, only
the four tap-dependent lifted branch variables are copied at each local tap:

```text
z_{p,k} = (z_vi_{p,k}, z_vj_{p,k}, z_c_{p,k}, z_s_{p,k})
l_{p,r} y_{p,k} <= z^r_{p,k} <= u_{p,r} y_{p,k}
sum_{k in T_p} z^r_{p,k} = x^r_p             for r in {vi,vj,c,s}
f_p = sum_{k in T_p} A_{p,k} z_{p,k}.
```

All tap-independent voltage, generator, edge-SOC, EC, AT, angle, thermal, and
cost rows remain on the shared state. Hence the formulation has four local
scalar copies per local PST tap, not one whole-network copy per complete tap
vector. At a pure product-one-hot point, the selected local copy equals the
shared branch state, every other copy is zero, and the recourse is exactly the
existing fixed-tap SOCP model. Fractional points remain a valid relaxation.

Perspective anchors form a bounded-order factorized hierarchy. Order one is
the former additive set: one product-uniform anchor plus one locally biased
anchor for each PST tap, hence `1 + sum_p |T_p|` anchors. Order `r`
additionally biases all selected levels in
each block subset of size at most `r`, for
`1 + sum_{s=1}^r sum_{|S|=s} prod_{p in S}|T_p|` anchors. Every biased weight
is strictly below one, so even higher-order anchors remain fractional and no
Cartesian pure tap vector is formed. Solver duals yield scenario recourse cuts

```text
Q_w(y) >= alpha_w + sum_p sum_k beta_{w,p,k} y_{p,k}.
```

The factorized anchor set supplies the initial master floor, but it does not
contain Cartesian pure combinations. At every evaluated tap vector, the active
Luo path therefore solves one additional factorized perspective recourse SOCP
per scenario at that pure anchor, with all retained global pOBBT rows. Its link
and pOBBT duals generate a globally valid selected-perspective cut of the same
affine form. This solve is scheduled before the selected tap's Kocuk spatial
tree, and its elapsed time is debited from the same scenario-oracle wall budget.
The ambiguity oracle aggregates these rows and installs them next to, not
instead of, the Kocuk leaf BNU/CGLP cut. This gives one solver-backed global row
per selected point without materializing any other tap vector; local
Kocuk/CGLP rows still provide the exact selected-point closure needed by the
finite Luo argument.

Variable-level parametric OBBT rows retain the globally valid form

```text
R y + Q x >= s.
```

Here `R` has factorized width. Every fixed-tap Kocuk node evaluates these rows
through `encode(tap)`. A bound obtained only after fixing one incumbent tap is
not promoted to a global pOBBT row.

Each pOBBT auxiliary SOCP is an optional strengthening problem. A CLARABEL
`SolverError` or non-solved status is classified as a solver failure: that
single row is omitted, previously certified rows are retained, and attempted,
retained, and failed counts remain auditable. Modeling/input errors and dual
audit errors are not swallowed. B2 reports pOBBT preprocessing in its total
method wall time and accepts a separate direct-pOBBT wall limit. For B5/M, let
`D` be the Luo outer deadline and let `rho in (0,1)`, with default `rho=0.5`.
After every scenario perspective floor is available, all scenario pOBBT pools
share the single preprocessing budget

```text
Delta_pobbt,total = max(epsilon, rho (D - current_time)).
```

The remaining preprocessing budget is divided equally among the scenarios not
yet started; unused time rolls forward, but no later scenario receives a new
fraction of the full Luo residual. Thus increasing scenario count does not
geometrically consume the time reserved for recourse.

Before every auxiliary problem the implementation checks the residual batch
time, debits model-construction time before the conic solve, and passes the
remaining duration to CLARABEL. Therefore pOBBT cannot start another auxiliary
after expiry and leaves the `(1-rho)` portion of the post-floor residual budget
for the Luo master/AC/Kocuk oracle path. Solver return and interface overhead
may cause the measured wall time to exceed the requested boundary slightly.
CVXPY maps both Clarabel `MaxTime` and `MaxIterations` to `user_limit`; the
implementation therefore calls it a wall expiry only when the measured batch
deadline has also elapsed. An earlier `user_limit` is recorded as a numerical
solver failure rather than mislabeled as a timeout.

For a required final Kocuk branching certificate under a finite Luo wall limit
`T`, the implementation may reserve a fraction `kappa in [0,1)`. With solver
start time `t_0`, the two deadlines are

```text
D_main  = t_0 + (1-kappa) T,
D_outer = t_0 + T.
```

Scenario preparation, global pOBBT, perspective prepasses, and all
master-selected recourse iterations share `D_main`. If the terminal master tap
has already been evaluated and has complete scenario lower rows but one or more
missing AC upper rows, the solver first applies one bounded final-master AC
recovery batch at that same tap. It reuses the recorded Kocuk root warm starts
and receives at most

```text
Delta_AC,final = min(T_AC, 0.25 max(0,D_outer-current_time)).
```

This batch does not enumerate another tap, generate a cut, or alter any lower
bound. A recovered row replaces the missing upper row only when its objective
is finite and both its AC balance residual and limit violation are at most
`1e-6`. The resulting robust feasible objective may update the incumbent.
The incumbent's scenario-wise branching-certificate batch then receives the
actual remaining outer residual and therefore certifies the updated incumbent,
not the stale pre-recovery tap. The default `kappa=0` preserves the original
scheduler because no reserved residual normally remains after `D_main`.
A positive reserve changes only this bounded primal-recovery/certificate
schedule; it changes no AC/SOCP equation, lower-bound row, CGLP aggregation, tap
cost, or `PASS` tolerance.

The JSON cut-family ledger records numerical failures as
`perspective_obbt_solver_failure` and budget expiry as
`perspective_obbt_time_limit`. On expiry, every already certified pOBBT row is
retained and every unstarted or unfinished row is omitted. This only weakens
the relaxation; it cannot invalidate a retained lower bound or cut. Therefore
fixed-node OBBT, global pOBBT, and node-local pOBBT failures or time limits stay
visible in the ledger but do not by themselves downgrade an otherwise complete
algorithm row. Missing required leaf recourse, feasibility, CGLP, or physical
AC certificates still make the row `PARTIAL`.

## Product-Simplex BNU/CGLP And Luo Aggregation

The theory-aligned leaf-parametric path uses the complete spatial frontier,
not only leaves that are feasible at the incumbent tap. For a terminal
partition box `B_v` that is solved at the selected tap, it directly solves the
hard factorized perspective recourse

```text
Q_v(y) = min f(x)
         s.t. hard product-copy links and x in B_v,
              conic, balance, cycle, and pOBBT rows.
```

Its audited dual supplies the strongest available physical leaf row at the
anchor without allowing a finite artificial penalty to trade a small violation
for lower operating cost. If the fixed-tap Kocuk node is solver-certified
infeasible, the path first constructs the complete-recourse model

```text
phi_v^M(y) = min f(x) + M rho_v
             s.t. hard product-copy links and x in B_v,
                  g_i(x,y) <= rho_v,
                  -rho_v <= h_j(x,y) <= rho_v,
                  ||u_l(x,y)||_2 <= t_l(x,y) + rho_v,
                  rho_v >= 0.
```

Every real AC point in `B_v` is feasible with `rho_v=0`, so
`phi_v^M(y)` is a lower relaxation of that leaf's physical recourse for every
product-one-hot `y`. The artificial variable guarantees finite recourse even
when the leaf is infeasible at the incumbent tap. A solver-audited dual at
`y^k` therefore yields

```text
phi_v^M(y) >= R_v^T y + S_v
```

for every first-stage tap vector. A separate minimum-slack dual then decides
whether the artificial row may be restricted by a positive-margin leaf
feasibility region. If that margin is numerically nonpositive, no exclusion is
valid; the implementation attempts the hard all-`y` leaf recourse and replaces
the artificial objective row only when its dual passes the full audit. This
hard solve is optional strengthening: on solver, certificate, or time failure,
the already audited complete-recourse row remains valid on the full
product-simplex and is retained. The optional failure stays visible in the
ledger but does not make the bundle incomplete. These are the required Luo node
rows. The model
includes the leaf's constant spatial partition box, EC/AT rows, retained cycle
rows, and global pOBBT rows. It deliberately excludes fixed-`y^k` OBBT bounds:
those bounds may accelerate the Kocuk search node but are not valid
coefficients of an all-`y` CGLP. Their resulting selected-point bound
difference is reported as a diagnostic, never used as a validity test.

All terminal boxes, including incumbent-infeasible and solver-frontier leaves,
must produce finite, dimensionally valid dual rows whose audited absolute gap
is at most `1e-4` or audited relative gap is at most `1e-6`. The affine row
itself subtracts the full measured primal-dual gap plus the safety margin
`1e-8 max(1, |p|, |d|) + 1e-8` from the reconstructed dual objective. Thus the
mixed acceptance test handles objective scale while the row installed in the
master is more conservative than the raw dual reconstruction. Only a complete
`PASS` bundle enters the full-leaf CGLP. Every leaf uses the same
product-simplex first-stage region, so no selected/complement patch is needed:

```text
conv union_v { (eta_w,y): eta_w >= R_v^T y + S_v,
                            y in product-simplex }.
```

Clarabel's reduced-accuracy gap, feasibility, infeasibility, and kappa/tau
ratio tolerances are explicitly aligned at `1e-6` (with absolute gap
`1e-4`), rather than leaving its much looser reduced defaults implicit. The
quality threshold and solver stopping contract therefore use the same declared
scale, while the full measured gap is still deducted from each retained row.

If the default Clarabel solve fails only this dual-gap audit, the same leaf
model is re-solved inside its existing 10-second leaf budget with, in order,
balanced and wide equilibration profiles. The physical formulation, tap
anchor, partition box, pOBBT rows, and acceptance tolerances do not change.
The first profile that passes the full certificate is retained; otherwise the
best failed reconstruction remains a reported certificate failure and cannot
enter the CGLP. Refinement solves, accepted refined leaves, and refinement
solver failures are charged separately in the publication ledger.

The complete-recourse slack uses an exact diagonal variable scaling. For
penalty `M`, the implementation substitutes `a_hat=sqrt(M) a`, so the softened
rows contain `a_hat/sqrt(M)` and the objective contains `sqrt(M) a_hat`.
Eliminating `a_hat` recovers exactly `M a`; the feasible set, lexicographic
penalty, dual affine row, and reported physical slack are unchanged. This
balances the `M=1e6` coefficient between constraints and objective instead of
placing the full factor in one objective coefficient.

An incomplete bundle cannot enter this CGLP. Even a complete leaf-parametric
bundle is only a candidate: its CGLP must reproduce the selected spatial lower
bound within the declared closure tolerance. If it does not, the candidate is
rejected. The implementation may then use the raw Kocuk selected/complement
CGLP only when that same spatial frontier independently has `coverage=PASS`,
zero missing dual leaves and rows, and a complete partition into dual-backed or
certified-infeasible leaves. The raw candidate must pass the identical CGLP
multiplier, selected-point, dimension, and finite-value audits before insertion;
otherwise no refinement row is installed. Accepted fallback rows and their
backing scenario views are labeled and counted explicitly. Thus the fallback
changes cut construction, not the lower-bound validity or strict Luo gate.
Publication accounting still marks any required leaf solver failure,
certificate failure, or time limit as `PARTIAL`. Optional OBBT strengthening
failures only omit the uncertified row. The all-leaf path remains an explicit
experiment option; its nonzero case5 and bounded case30 gates are recorded in
the project log.

The continuous first-stage region is the product-simplex defined by nonnegative
selectors and one equality per PST block. For selected pure vector `k^*`, the
two exact regions used by the selected-point CGLP are:

```text
fixed:       y_{p,k_p^*} = 1                  for every p
complement:  sum_p y_{p,k_p^*} <= |P| - 1.
```

The complement is the convex hull of all product-one-hot pure points except the
selected vector. If the selected-anchor perspective dual row passes its solver,
dimension, anchor, dual-gap, and selected-point dominance audits, that globally
valid affine row is used on the complement. The resulting CGLP combines the
Kocuk leaf constants at the selected vector with a solver-backed lower surface
over every unvisited vector. If that row is unavailable, the independent
scenario floor remains the conservative fallback. Both constructions avoid
listing unvisited tap vectors, and the global floor remains active in the
master in either case.

An optional, default-zero-round perspective prepass accelerates this same
factorized master without changing its variables. After the declared initial
full oracle, the current
master-selected pure vector may be sent only to the factorized perspective+
pOBBT recourse SOCPs. A complete all-scenario dual bundle is ambiguity-
aggregated, added to the master, and the master selects the next anchor. The
prepass stops at its declared round cap, at its fixed fraction of the remaining
outer wall budget, on an incomplete bundle, or when the selector no longer
moves. These anchors are master-generated rather than enumerated; they do not
count as AC/Kocuk evaluations. Every conic call and its parallel work remains
in the publication ledger. The subsequent selected vector still enters the
full Kocuk spatial tree and AC recovery, so the strict Luo CGLP and physical UB
paths are unchanged.

### Native SOCP Dual-Feasible And Inherited-Partition Separation

The active strengthening path remains inside the Kocuk-Luo mathematics; it
does not add a direct-disjunction or hybrid MISOCP master. Write one
parameterized leaf SOCP in CLARABEL canonical form as

```text
phi_v(y) = min  c^T x + d_0 + d^T y
           s.t. A x + s = b_0 + B y,  s in K.
```

Its dual affine support is

```text
g_z(y) = d_0 + d^T y - (b_0 + B y)^T z
A^T z + c = 0,  z in K*.
```

`matpower_perspective_dual_selection.py` extracts `A,b_0,B,c,d_0,d`
directly from the CVXPY CLARABEL canonical parameter program. It checks the
canonical sign convention against the actual solver matrices, resolves the
source canonical SOCP, and rejects selector-dependent canonical matrices or
unsupported cone families. Consequently the dual feasible set

```text
D = {z : A^T z + c = 0, z in K*}
```

is common to every first-stage selector `y`. Every `z in D` therefore defines
a globally valid all-`y` lower row `g_z(y) <= Q_v(y)` for that inherited leaf.
The source solve supplies a tight baseline `z_v^a` at `y^a`; that row is never
replaced.

The perspective-root and parameterized OBBT hierarchy is indexed by an
interaction order `r`. It contains the product-simplex core and every anchor
that assigns weight `rho in (1/K_p,1)` to one selected level in each block of a
set `S`, `1 <= |S| <= r`, while all blocks outside `S` remain uniform. Hence

```text
N_anchor(r) = 1 + sum_{s=1}^r sum_{S: |S|=s} prod_{p in S} K_p.
```

All anchors are strictly fractional because `rho < 1`; no pure tap vector is
generated. For each requested continuous variable and each lower/upper sense,
the same native SOCP dual construction supplies a globally valid affine pOBBT
row. The case14 order-two configuration has `N_anchor(2)=67` and 1072 pOBBT
rows for eight variables and two senses.

The earlier Magnanti-Wong-style selector stayed on the source-optimal face,

```text
max  g_z(y^ref) - eps ||alpha_bar(z)||_inf
s.t. z in D,
     Q_v(y^a)-tau <= g_z(y^a) <= Q_v(y^a)+tau,
```

where `alpha_bar` is the block-gauge-centered coefficient vector. This is
valid, but on the real case5 leaves the source face is too restrictive: changing
the Linf weight does not generate useful broad transfer.

The active pure-theory transfer rows release only the source-support lower
face while retaining native SOCP stationarity, cone feasibility, and the
source weak-duality upper cap:

```text
max  g_z(y^ref) - eps ||alpha_bar(z)||_inf
s.t. z in D,
     g_z(y^a) <= Q_v(y^a)+tau.
```

The reference set contains the current master point `y^r` and the analytic
product-simplex core `y^c`. This is not a hybrid master or an external
envelope: both rows are dual solves of the same parameterized leaf SOCP. They
may trade tightness at `y^a` for support at their references, while the retained
baseline preserves source closure. The master receives
`max{g_{z_v^a}(y),g_{z_v^r}(y),g_{z_v^c}(y)}` through separate valid rows.
With zero tie weight, exact strong conic duality recovers the best leaf lower
row at its reference; the implemented normalized tie weight gives a certified
near-maximal form without a new AC solve or spatial branch.

Before reference optimization, a native conic phase computes a numerically
stable minimum-Linf representative and scaling. The reference objective then
uses a small normalized Linf tie term. If the secondary reference solve cannot
be certified, the implementation may return the certified minimum-Linf row,
but records an explicit fallback. Canonical and constraint-audited source duals
must agree within `max(2e-4,1e-6*scale)`; the lower canonical, audited, and
primal support defines the numerical source face. A larger difference fails
the selection. An enhanced partition round is `PASS` only when fallback count,
selection-failure count, and CGLP-failure count are all zero. Every accepted row
is independently audited for stationarity, dual-cone membership, source weak
duality, finite coefficients, and a conservative downward certification
margin.

The separator reuses a completed Kocuk continuous partition whose leaf boxes
`B_v` cover the root domain and are independent of the first-stage tap. It now
keeps three active mathematical families:

1. a complete-recourse baseline re-anchored at the current master point `y^r`;
2. native dual-feasible current-master and core-reference rows selected from
   each original Kocuk leaf dual set and combined over the inherited partition;
3. complete-recourse baselines re-anchored at the core and at factorized block
   faces of order at most `r_f`: every block in `S` is one-hot and every block
   outside `S` remains uniform.

The exact fractional re-anchor family has

```text
N_face(r_f) = 1 + sum_{s=1}^{r_f} sum_{S: |S|=s} prod_{p in S} K_p,
r_f <= P-1.
```

The `P-1` cap leaves at least one selector block fractional, so no complete
pure tap or Cartesian domain is generated. Order one recovers the former
`1 + sum_p K_p` family. The perspective/pOBBT anchor order and exact
fractional re-anchor order are declared separately: case14 keeps 67 order-two
perspective anchors and raises only the exact re-anchor family to the maximum
strictly fractional order three, giving 175 rows. All leaf rows retain the
same cycle constraints and global/local parameterized OBBT rows. The ordinary
Luo CGLP and the same ambiguity aggregation produce separate master
inequalities:

```text
eta >= sum_w pi_w^base g_w^base,r(y)
eta >= sum_w pi_w^dual-current g_w^a->r(y)
eta >= sum_w pi_w^dual-core g_w^a->c(y)
eta >= sum_w pi_w^core g_w^core(y)
eta >= sum_w pi_w^(S,k_S) g_w^(S,k_S)(y),
       for 1 <= |S| <= r_f and every k_S.
```

No reference round creates an AC solve, a new Kocuk spatial branch, or a
Cartesian tap product. At most one pure current-master reference is used per
new Kocuk source partition; the core and block-face references are fractional.
The compatibility mode name `pareto` denotes the baseline plus this
dual-feasible current/core family; reports identify each row source
explicitly so it is not confused with the older source-face selector:

```text
baseline   = original master-selected M oracles, no partition transfer;
pareto     = baseline + native dual-feasible current/core references;
fractional = baseline + bounded-order core/block-face re-anchors;
full       = baseline + both native dual and fractional families.
```

The current matched-source artifact freezes one successful `full` run at its
first `(0,0)` source oracle and excludes all later-oracle rows. It records one
partition baseline, one native dual-feasible core row, and seven additive
re-anchor rows. The core row raises `4/7` unvisited pure-tap master bounds; the
additive and full envelopes raise `7/7`, by `58.958` to `2391.419`. Every value
is below nine independent fixed-tap AC objectives, with maximum truth violation
`0`. Selection failures, solver fallbacks, and failed reference rounds are all
zero. Hybrid status is `NOT_RUN_THEORY_PURITY`.

The same minimal real M path starts at `(0,0)`, terminates at gap tolerance
after two full Kocuk/AC oracles, and selects nonzero truth tap `(-1,1)`. Its
LB/UB/truth are `15004.650461628215 / 15004.650508221739 /
15004.650508221732`, with relative gap `3.105e-9`. Algorithm, strict Luo, and
integrated Kocuk-Luo statuses are `PASS`; the active path visits `2/9` taps,
never materializes the Cartesian domain, and matches independent B1 truth.
The earlier certificate-reserved minimal run also passed the final three-node
branching and AC balance/limit checks.

The older four-mode minimal ablation artifact predates the current/core
dual-feasible selector and remains historical evidence for the source-face
diagnosis; it is not relabeled. The formal scale candidate is PGLib case14 with
four zero-cost PSTs on cycle branches `(1,2,0,3)`. Independent B1 certifies the
unique nonzero tap `(-1,-1,1,1)`, objective `2176.139429978297`, lower bound
`2176.1394139893723`, and relative gap `7.347e-9`; all 81 AC rows are physical.
The rejected case5 four-PST candidate remains a structural negative because its
cycle-rank-two topology yields three equivalent optimal controls.

With order-two fractional perspective anchors, 1072 pOBBT rows, six pure
references, and an 18-oracle cap, the first case14 scale run finds the B1 tap
at oracle 12 and returns AC UB `2176.139429976732`, but its order-one exact
re-anchor LB is only `2153.909300006`. Raising exact re-anchors to order two
improves the LB to `2165.596904103`; raising them to the maximum strictly
fractional order three improves the 18-oracle LB to `2176.133795342` and makes
the B1 tap the next master-selected oracle.

The otherwise identical 19-oracle order-three run is the first scale master
closure. It selects the unique B1 tap `(-1,-1,1,1)` and reports LB/UB/truth
`2176.139414713177 / 2176.139429976730 / 2176.139429978297`, relative gap
`7.014e-9`, `19/81` full oracles, and `24/81 = 29.6296%` combined full/pure-
reference touches. All 67 perspective anchors, 1072 pOBBT rows, 175 exact
fractional CGLP rows, native-dual selections, and inherited-partition CGLPs
complete with zero failure, time limit, or fallback. Strict Luo, integrated
Kocuk-Luo, independent-truth identity, unvisited-family strength, and
no-Cartesian gates pass with maximum truth violation zero. This is a genuine
non-enumerative master closure. The formal rerun also requires the final
spatial certificate and selected-tap AC audit in the same immutable matrix.
It remains `PASS` with LB/UB/truth `2176.139414209218 /
2176.139429976730 / 2176.139429978297`, relative gap `7.246e-9`, the same
`19/81` full and `24/81` combined taps, a three-node Kocuk certificate with an
actual spatial branch, AC residual `6.763e-11`, and zero limit violation. The
artifact cannot pass if either certificate is absent. Publication status is
still broader than this one case gate. The current native-OBBT realization
independently reproduces the same gate with LB/UB
`2176.139426899938 / 2176.139429976730`, relative gap `1.414e-9`, identical
`19/81` full and `24/81` combined taps, and wall time `230.672 s` instead of
`2223.260 s`. Its 1,680 ordinary OBBT objectives use 26 persistent native
Gurobi models; all conic-dual layers remain on their audited SOCP path.

The current-code pure-family ablation passes: baseline and native current/core
Pareto both remain uncertified after 24 full oracles, at respective LBs
`2153.797242097` and `2160.822839757`, while fractional-only and full close
after 19 at LB `2176.139426900`. Baseline thus needs at least 25 calls, proving
a conservative `24%` oracle reduction against the declared `20%` gate. Pareto
raises the 24-oracle LB by `7.025598` and lifts `3/57` matched unvisited taps,
but adds no conditional envelope or oracle-count gain once the order-three
fractional family is present. The latter lifts `57/57` unvisited taps with
median `12.413936` and is therefore the credited source of scale closure. The
recommended main family is the retained baseline plus order-three exact
fractional re-anchors; current/core rows remain an honestly reported secondary
ablation. The hybrid master remains `NOT_RUN_THEORY_PURITY`.

Both hierarchy orders are threaded through the common publication benchmark
and CLI, not only the case14 diagnostic runner. The same perspective order is
also sent to the direct B2 pOBBT pool, so future method comparisons cannot give
M a stronger root hierarchy while silently leaving B2 at order one. The
resolved orders are stored in immutable run configuration metadata.

The code also exposes a diagnostic continuous perspective floor. It replaces
the binary product-one-hot selector by its product-simplex relaxation and
solves all active scenario recourse models together:

```text
L_CP = min_{y in product-simplex} max_{p in P} sum_w p_w phi_w^persp(y).
```

The value reported to the master side is reconstructed from the CLARABEL
constraint duals, reduced by the audited primal-dual gap and a numerical
margin. Optional constraints `y_{p,k}=1` produce pure-master-valid conditional
floors. Neither the global nor conditional form is currently active in B5/M.
The five-scenario case30 gate returned `L_CP=3752.9272226340936`, with dual gap
`3.5521e-6`, while the existing M master already had
`4203.7950254764`. Therefore this continuous extensive relaxation is strictly
weaker at the target scale and is retained only as a solver-backed diagnostic;
it does not authorize conditional-floor preprocessing or a larger run.

The effective recourse support is

```text
Omega_Pi = {omega: there exists pi in Pi with pi_omega > 0}.
```

Only scenarios in `Omega_Pi` are instantiated. At zero TV radius, a scenario
with zero nominal probability is therefore inactive; at positive radius it
remains active because probability mass can move to it. If the independent
nonconvex AC solver returns a global `INFEASIBLE` proof for the selected vector
`k^*` in any active scenario, the master instead receives the exact discrete
feasibility cut

```text
sum_p y_{p,k_p^*} <= |P| - 1.
```

This no-good row removes only the proven-infeasible complete first-stage
design; it changes no AC/SOCP physics and does not enumerate the remaining
Cartesian domain. A time limit, an inactive zero-support scenario, or any other
no-incumbent status is not treated as design infeasibility and cannot generate
this row. Proven-infeasible active oracle calls remain in work metrics but are
excluded from CGLP dual-completeness checks.
For finite-support scenarios, each scenario keeps its own solver-backed Kocuk
leaf rows and factorized CGLP cut. The existing worst-case probability LP then
aggregates those scenario cuts over the declared total-variation ambiguity set
before the resulting row is installed in the master:

```text
Theta(y) = max_{pi in Pi} sum_w pi_w (alpha_w + beta_w^T y).
```

The direct B2 comparator now uses the same two-stage scenario definition rather
than solving a different deterministic problem. One first-stage selector `y`
is shared by every active scenario, while each scenario has an independent
recourse state and independent local PST copies:

```text
y in product_p {one-hot(T_p)}
x_w, z_w in X_w(y)                           for w in Omega_Pi
q_w >= f_w(x_w)                              for w in Omega_Pi.
```

Thus B2 contains one set of selector binaries and `|Omega_Pi|` continuous
AC/SOCP recourse blocks. It never creates a scenario-specific tap decision.
With `p^0` denoting the normalized nominal mass on the active support, the
implemented ambiguity set is

```text
Pi = {pi >= 0: 1^T pi = 1, ||pi - p^0||_1 <= epsilon}.
```

The repository parameter called `total_variation_radius` is exactly the full
L1 probability-distance budget `epsilon`. This matches Luo-Mehrotra equation
(53), `sum_w |pi_w-p^0_w| <= d_TV`; it is not the alternative
`0.5 ||pi-p^0||_1` convention. B2 embeds the strong LP dual of the worst-case
expectation directly in its single MISOCP:

```text
min  a + sum_w p^0_w lambda_w + epsilon gamma
s.t. a + lambda_w >= q_w                     for w in Omega_Pi
     -gamma <= lambda_w <= gamma              for w in Omega_Pi
     gamma >= 0,                              a, lambda free.
```

At `epsilon=0`, this reduces exactly to the nominal expected recourse cost and
the implementation uses that expression directly. A nominal-zero scenario is
removed only at zero radius. At positive radius it remains in the extensive
form because adversarial mass can move to it. This support rule is identical
to the Luo path.

### Bus-Wise Spatial Load Scenario Contract

The production uncertainty interface is no longer limited to one scalar load
multiplier for the whole network. Let `A` be the adjacency matrix of the active
network graph and `D` its degree matrix. For declared smoothing weight
`lambda in [0,1)` and integer smoothing depth `s`, the implemented generator
forms

```text
H = (1-lambda) I + lambda D^(-1/2) A D^(-1/2),
T = H^s,
R_b = T_b / ||T_b||_2,
C = R R^T.
```

`C` is symmetric positive semidefinite with unit diagonal. If `G_w` is one
network-wide standard normal draw and `Z_w` is a zero-mean Gaussian vector with
covariance `C`, the bus-wise load factor is

```text
log m_{b,w} = sigma_g G_w + sigma_l Z_{b,w}
              - 0.5 (sigma_g^2 + sigma_l^2),
m_{b,w} = clip(exp(log m_{b,w}), m_min, m_max).
```

The same factor scales active and reactive demand at one bus:

```text
P^d_{b,w} = m_{b,w} P^d_b,
Q^d_{b,w} = m_{b,w} Q^d_b.
```

This preserves each bus power factor. It changes no branch, generator, voltage,
cost, or PST data. In particular, PST tap remains the sole added first-stage
discrete physical decision and the selected tap enters every scenario AC/SOCP
recourse model exactly as before. The per-scenario aggregate load multiplier is
stored only as a compact reporting statistic; B0-B5/M consume the complete
bus-factor row and never reconstruct a spatial scenario from that scalar.

Every scenario set has role `TRAIN`, `CALIBRATION`, `TEST`, or `INTEGRATION`, a
fixed RNG seed and generator configuration, case/PST provenance, normalized
nominal probabilities, one SHA-256 for each bus-factor row, and a SHA-256 over
the complete manifest. Validation reconstructs every scenario from the base
case and rejects any non-load mutation or `Pd/Qd` scaling mismatch. The same
manifest object is passed to robust B0/B1, shared-selector B2, and every
scenario-local B3-B5/M oracle. Legacy uniform-scalar scenarios remain supported
for old artifacts, but they cannot be combined with or override a bus-profile
manifest. Optimization entry points accept only `TRAIN` or `INTEGRATION` roles;
`CALIBRATION` and `TEST` manifests are accepted only by fixed-policy evaluation.

### Held-Out AC Recourse And G4 Decision Rule

For a learned first-stage policy `h` with fixed tap vector `k_h`, every
independent calibration or test scenario solves a fresh nonconvex fixed-tap
ACOPF. No second-stage dispatch is carried between scenarios. A row is
`AC_FEASIBLE` only when its objective is finite and both the power-balance and
limit audits meet the declared tolerances. A solver-certified physical
`INFEASIBLE` result is recorded separately from `UNRESOLVED`; a timeout or
missing incumbent is never relabeled as physical infeasibility.

Physical feasibility and operating-cost certification are separate. An
`AC_FEASIBLE` row may enter a mean, VaR, CVaR, or calibration cost cap only when
the nonconvex ACOPF is solver `OPTIMAL`, or when it supplies a finite global
lower bound and both its reported and independently reconstructed relative gaps
meet the declared `tau_AC` tolerance:

```text
0 <= U_AC-L_AC <= tau_AC max{|U_AC|,1}.
```

A time-limited physical incumbent with a larger or unauditable global gap
remains recorded as physically feasible, but its cost is uncertified and is
excluded from all cost statistics. Any such row makes the complete calibration
or test evaluation `PARTIAL`, so solver effort cannot create an artificially
favorable held-out cost comparison.

For batch `r` with `N_r` scenarios, the primary safety statistic is

```text
F_{h,r} = (number proven AC infeasible + number unresolved) / N_r.
```

Proven-infeasibility rate, unresolved rate, power-balance violation rate, and
voltage/thermal limit-violation rate are also reported separately. Mean,
worst, empirical VaR, and empirical CVaR are conditional on AC-feasible rows;
the failure rates prevent a policy with missing high-cost rows from appearing
artificially cheap. With empirical point mass `1/N` and tail mass `1-alpha`,
CVaR is the probability-weighted average of the worst `1-alpha` mass, including
the fractional boundary observation when needed.

All policies use the exact same ordered batch manifests, which enforces common
random numbers. For a declared batch metric `M`, inference uses paired
differences

```text
d_r = M_{DRO,r} - M_{baseline,r},
CI = mean(d) +/- t_{1-a/2,R-1} sd(d) / sqrt(R),
d_z = mean(d) / sd(d).
```

Before any formal G4 execution, the number of TEST batches is power-calibrated
for the same upper-confidence-bound rule. If the true standardized paired
difference is `-delta`, the rejection probability under the noncentral-t model
is

```text
pi(n,delta) = F_nct(-t_{0.975,n-1}; n-1, -delta sqrt(n)).
```

The frozen design uses `delta=0.5` and requires at least `0.8` power for each
constituent paired comparison. At `n=20`, `pi=0.5644828967`, which is rejected
as underpowered. At the selected `n=36`, `pi=0.8306650802`. This is a planning
calculation for each comparison, not a guarantee that both baselines, the
cross-instance suite, or a journal decision will be positive.

The OOS AC schedule is independent of the mathematical policy comparison.
Requests are ordered by `(batch, scenario, policy)` and executed in consecutive
waves using `W_OOS` spawn-process workers and `H_OOS` Gurobi threads per worker.
The declared concurrent solver-thread ceiling is therefore

```text
C_OOS = W_OOS H_OOS.
```

A persistent pool is reused within each CALIBRATION or TEST evaluation, and
results are restored to the original request order before any paired statistic
is formed. Worker exceptions propagate instead of becoming favorable missing
rows. Raw output records requested/effective workers, backend, threads, complete
evaluation wall time, summed solver work, work/wall ratio, and failure count.
The one-worker path remains the sequential reference. This scheduling layer
changes no scenario, tap, AC equation, radius decision, or statistical rule.

The radius is selected only on `CALIBRATION` batches. Candidate radii are first
screened by the predeclared mean-cost cap relative to radius-zero SAA on the
scenario rows that are AC feasible under both policies; this avoids rewarding
the baseline for missing a difficult scenario. Among
eligible candidates, the rule minimizes lexicographically (i) mean AC failure
rate, (ii) mean conditional CVaR at level `0.95`, and (iii) radius. Thus ties
return the smallest radius and cannot manufacture a DRO claim. The `TEST`
manifests are factor-row-disjoint from training and calibration and are not
opened until the radius is fixed.

On the held-out test set, G4 passes only when the paired upper confidence bound
for `DRO - baseline` is strictly below zero. AC failure rate is the declared
metric unless both policies have zero failures in every batch; only then does
the rule fall back to conditional CVaR. The selected DRO policy must pass this
rule against both radius-zero SAA and the deterministic policy. Every trained
policy must itself be a solver-certified strict Kocuk-Luo `PASS`, all feasible
calibration and test costs must pass the global AC gap audit, and at least one
component of the selected positive-radius PST tap vector must be nonzero.
Statistical benefit with an all-zero selected tap is therefore `PARTIAL`, not a
PST-validation result. Otherwise the artifact says `NO_DRO_BENEFIT`;
insufficient batches, unresolved AC rows, or uncertified costs say `PARTIAL`.
No load-shedding variable or penalty has been added to the physical model.

The formal execution is restartable without changing that experiment. A DRO
checkpoint may contain only a continuous solver-certified prefix of the
training order `deterministic, rho=0, rho=0.05, rho=0.1, rho=0.2`. CALIBRATION
and TEST checkpoints may contain only complete ordered batch prefixes in the
same `(batch, scenario, policy)` order used by the fresh run. A TEST prefix is
invalid until every training policy and the full CALIBRATION evaluation are
present. On restart, every cached row is checked against the frozen case, PST
domains, split and factor hashes, policy/tap identity, tolerances, resource
contract, AC outcome, and cost-certification rule before any missing solve is
issued. Radius selection is recomputed from the complete cached CALIBRATION
rows; no radius decision or TEST-derived choice is trusted from the
checkpoint.

The `pglib_g4_checkpoint_v2` envelope binds the protocol ID, exact training
solver configuration, and plan
fingerprint and hashes the complete checkpoint payload. Writes use atomic file
replacement. The formal runner also seals the resulting checkpoint-file hash
after every process attempt. `--resume` is accepted only with the exact frozen
plan, Git commit, tracked-input hashes, Python/platform/resource environment,
and checkpoint path/hash. Attempts have separate logs and remain in one
ledger. Thus completed training policies and completed OOS batches are never
re-solved. An interruption can discard only the currently running training
policy (at most its `1800 s` budget) or one OOS batch (at most `1200 s` for
CALIBRATION and `900 s` for TEST under four workers); discarded attempt time is
retained in the runner ledger rather than hidden from reported campaign time.
This is execution persistence only: samples, equations, cuts, solver budgets,
radius calibration, and held-out inference are unchanged.

Formal G4 evidence is pre-registered as a three-instance suite rather than a
mutable command or the first favorable run. The frozen protocol version is
`g4_solver_certified_v4`; its three plans are:

| case | PST cycle branches | tap domains | plan fingerprint |
| --- | --- | --- | --- |
| PGLib case5 | `(5,2)` | `(-1,0,1)^2` | `e5b39987...b813d0` |
| PGLib case14 | `(1)` | `(-3,-2,-1,0,1,2,3)` | `12b63849...12799a` |
| PGLib case30 | `(0,17)` | `(-1,0,1)^2` | `73b3d396...931355` |

Every PST is on a cycle and has zero tap cost. The case5 and case14 placement
references come from existing complete benchmark artifacts, but a strict
information firewall exposes only case identity, eligible branches, sorted
zero-tap loading scores, the selected branches, and the B0 row. The B0 row must
be a truth-independent, zero-tap, zero-cost solver `PASS` with physical audits
and reconstructed global gap at most `1e-6`. B1 and truth fields are never used
to choose or alter G4 placement; mutation tests verify that they cannot change
the selected branches. Case30 retains its independently predeclared audited
pilot reference.

All three protocols share exactly one statistical, solver, and resource
contract. The M training path now freezes the configuration that passed the
controlled case30 closure: `zero_tap_then_master`, seven spatial nodes,
all-leaf parametric CGLP, leaf wall fraction `0.35`, continuation fraction
`0.5`, pOBBT wall fraction `0.06`, zero leaf-local pOBBT targets, and the
`1e6` complete-recourse penalty. Every artifact records this full solver
configuration, every checkpoint binds it, and the G4 auditor rejects any
drift. The statistical contract uses radii `(0,0.05,0.1,0.2)`, `CVaR_0.95`,
paired `95%` intervals, fixed seeds, required integrated spatial-branching
certificates, and separate four-worker/one-thread training and OOS stages.
Each generated split contains
`20` TRAIN rows, `20 x 20` CALIBRATION rows, and `36 x 20` TEST rows, for
`1140` unique factor rows. Each protocol requires `1600` calibration ACOPFs
and `1440-2160` TEST ACOPFs, for at most `3760`; its declared solver-wall sum is
`65400 s` inside an independent `72000 s` process timeout. The suite therefore
freezes `3420` unique factor rows, at most `11280` OOS AC requests, and a serial
declared solver-wall upper bound of `196200 s`.

The suite fingerprint is
`0c1c44626d837d2f48020f0d1d095c8fec6fbf47b4b76fe2015ccf72f3ac0c2a`.
All three artifacts must be complete and audit-eligible. Only then is suite G4
`PASS` when at least two protocols pass and the case30 anchor is one of them.
Two favorable small cases with a negative case30 anchor produce
`NO_DRO_BENEFIT`; any missing, partial, fingerprint-mismatched, or otherwise
ineligible protocol keeps the suite `PARTIAL`. Thus neither cherry-picking nor
dropping a difficult instance can close the gate.

Each protocol runner regenerates its plan before execution, rejects a
registration/fingerprint mismatch, requires every formal input to be Git
tracked, a clean tracked worktree, and the declared core budget, records
implementation/input hashes and process peak memory, refuses output collisions,
and stamps the protocol ID and plan
fingerprint into both raw result and scenario manifest. Its post-run auditor
checks exact case/PST/tap/cost identity, split fingerprints, training Kocuk-Luo
statuses, branching evidence, OOS resource and cost-certification contracts,
calibration decision, nonzero selected tap, and both held-out confidence rows.
It also requires a complete checkpoint contract and exact training,
CALIBRATION, and TEST checkpoint row counts. A timeout or failed attempt stays
`PARTIAL` and can be resumed explicitly; it is never relabeled as completed.
The suite assessor rebuilds and revalidates every registered plan before
reading the expected artifacts and applies the immutable anchor/majority rule.
`--plan-only` performs all deterministic input construction and writes nothing.
These controls freeze the experiment; they are not empirical G4 evidence.

The factorized MILP master contains only `y_{p,k}` and `eta`, the block one-hot
equalities, the safe floor, and accumulated aggregated cuts. It decodes the
integral selector directly. There is no product-derived iteration cap. The
default wall budget is 1800 seconds; an explicit `None` requests the unbounded
exact mode. Every exit is auditable as `gap_tolerance`, `iteration_limit`,
`wall_time_limit`, `oracle_incomplete`, `repeated_master_point_no_progress`, or
`master_infeasible`. `oracle_incomplete` means that a second-stage call did not
return complete box coverage and a finite, gap-audited raw-dual row set, so no
CGLP cut is installed from that call. `termination_reason` preserves that
pre-certificate exit cause. A subsequent
solver-backed final certificate may still close the certified gap after an
iteration, wall-time, or repeated-point stop; final `PASS` is decided from the
final certified gap and solver status, not from the stop token alone.

The second-stage oracle remains the fixed-tap solver-backed Kocuk spatial
branch-and-cut solver with terminal-leaf box coverage. The master-selected tap
alone enters that oracle. Independent fixed-tap nonconvex ACOPF recovery is
unchanged and supplies the feasible upper bound and physical residual audit.

### Resource-Audited All-Scenario Oracle Schedule

Luo-Mehrotra Algorithm 1 requires the second-stage problem for every active
scenario at the current first-stage point. Parallel execution therefore does
not screen, sample, prioritize, or omit scenarios. Let `S = |Omega_Pi|`, let
`W` be the requested process count, and define

```text
W_eff = min(W, S).
```

The active scenarios are partitioned into consecutive waves of at most
`W_eff` scenarios. If wave `r` starts at time `t_r`, the oracle-batch deadline
is `D_o`, and `K_r` waves remain, every task in that wave receives

```text
tau_r = max(0, D_o - t_r) / K_r.
```

Unused wall time rolls into later waves. With `W=1`, this is the original one
shared sequential scenario budget. With `W>=S`, every scenario starts in one
wave under the same residual outer deadline. A deadline reached before a wave
starts creates explicit incomplete oracle rows and cannot generate a CGLP cut.
The absolute wave deadline is carried into each worker, so process startup and
task serialization are debited before the AC/Kocuk solver receives its local
wall limit.

The implementation uses a persistent `spawn` process pool, because independent
solver environments are safer than sharing one Gurobi environment across
threads. The pool is sized to `W_eff`, not merely the requested ceiling. Each
worker receives an explicit AC Gurobi thread count, with default one. Worker
exceptions propagate and terminate the run rather than being relabeled as a
mathematical `PARTIAL` result. Completed oracles are always restored to the
declared scenario order before worst-case probability optimization and cut
aggregation, so worker completion order cannot change the master sequence.

For every iteration and final branching certificate, the artifact records
batch wall time, summed scenario-oracle work time, effective workers, and
worker failures. The run-level concurrency diagnostic is

```text
scenario_oracle_concurrency_ratio
    = summed scenario-oracle work / summed oracle-batch wall.
```

This is a utilization diagnostic, not a speedup claim. Startup, serialization,
and master work can make it smaller than one on tiny cases. The scenario-local
perspective-root and pOBBT preparation now uses the same persistent process
pool before the fixed-tap AC/Kocuk batches. Preparation results are also
restored to declared scenario order. Scenario pOBBT retains one shared stage
deadline: concurrent tasks receive the same absolute wave deadline, rather
than multiplying the declared wall budget by the worker count. Parent master,
ambiguity, and CGLP work remains serial. This scheduling layer changes no
first-stage variable, ambiguity set, recourse equation, Kocuk node, CGLP row,
aggregation rule, or stopping certificate.

### Stagewise Common-Core Comparison Protocol

Timed B2-versus-Luo comparisons declare one positive integer core budget `C`.
For `S` active scenarios, the common scenario-stage allocation is

```text
W_C = min(C, S),
H_C = max(1, floor(C / W_C)),
W_C H_C <= C.
```

B2 sets Gurobi `Threads=C` for its one extensive-form MISOCP. Its subsequent
selected-tap AC recovery uses `W_C` process workers and `H_C` Gurobi threads
per worker. Every B3-B5/M scenario-local perspective-root/pOBBT preparation
wave and fixed-tap AC/Kocuk batch uses the same `W_C,H_C` worker ceiling.
These stages do not overlap, so B2's maximum declared concurrent solver-thread
count is

```text
max(C, W_C H_C) = C,
```

and every Luo scenario wave uses at most `W_C H_C <= C`. Parent-process master,
ambiguity, and CGLP work is retained and timed but is not multiplied by
scenario workers. B2 pOBBT retains its own budget; Luo scenario-pOBBT retains
one shared wall deadline while independent scenario tasks execute under the
common worker ceiling.

Supplying `comparison_core_budget` is mutually exclusive with manual Luo
worker/backend/thread overrides. Without it, B2 defaults to one MISOCP thread
and one sequential one-thread AC worker, while Luo retains its explicit manual
resource settings. JSON and Markdown record `C`, primary solver threads,
parallel stage, backend, requested/effective workers, threads per worker,
batch wall, summed work, concurrency ratio, and worker failures. This protocol
changes only scheduling and solver resources; it adds no decision variable,
cost, uncertainty, or power-flow equation.

### Predeclared G3 Campaign And Decision Rule

A G3 instance campaign contains one excluded warm-up for every method and at
least three timed repetitions. A seeded base permutation of
`(B2,B3,B4,B5,M)` is frozen before execution; repetition `r` uses its cyclic
shift, so each repetition contains every method exactly once while method
position changes deterministically. Every method is launched in an isolated
process with the same study/scenario arguments and common-core protocol.
Supporting BLAS/OpenMP thread pools are fixed to one. A hard process timeout
must exceed the largest declared method wall budget by at least 30 seconds.

For comparator `j` and timed repetition `r`, define the paired improvements

```text
Delta_gap(j) = median_r(gap_{j,r} - gap_{M,r}),
Delta_wall(j) = median_r((time_{j,r} - time_{M,r}) / time_{j,r}),
Delta_oracle(j) = median_r(N_{j,r} - N_{M,r}).
```

Here `time` is the artifact's complete method wall, including declared
preprocessing; external process wall is retained as a secondary audit. Positive
values favor M. Before any result is run, the current campaign freezes
`0.01` percentage point as the minimum gap improvement, `5%` as the minimum
wall speedup, and one call as the minimum scenario-oracle reduction. A wall
claim also requires gap noninferiority within `0.01` percentage point. An
oracle claim requires both that gap condition and wall noninferiority within
`5%`. Scenario-oracle counts are internal decomposition work units and are not
comparable with B2's extensive-form solve, so only gap or wall can establish a
positive M-versus-B2 result. An instance is `POSITIVE` only if every required
timed repetition pair is eligible and M has at least one admissible positive
metric against each of B2-B5. Thus losing to the direct formulation or to
root-only B5 cannot support the full-method claim, even if M beats the other
decomposition ablations.
Otherwise a complete instance is `NEGATIVE`; missing or ineligible evidence is
`PARTIAL`.

Eligibility is checked from raw artifacts rather than process return codes
alone. Each artifact must match the frozen case, dataset, PST count and cycle
placement, tap domains, scalar/spatial scenario definition, ambiguity radius,
method wall budgets, and exact derived `W,H` allocation. The active path must
retain factorized selectors and may neither use exhaustive truth nor materialize
the Cartesian tap-vector domain. The audit also requires zero tap cost, finite
and mutually consistent LB/UB/gap, a finite AC-feasible incumbent, residuals at
most `1e-6`, no worker failure, raw method and external process wall times, and
the timed command's measured maximum resident set size. Every run records the
git commit, hashes of the runner, matrix driver, campaign spec, and referenced
placement artifact, Python/solver versions, hardware, command,
stdout/stderr hashes, and artifact hash. Failed runs are never retried
automatically. A failed warm-up blocks timed runs; a later `--resume` executes
only run IDs absent from the atomically updated state ledger and refuses a
changed plan, environment, commit, or tracked input.

One positive instance remains `NOT_COMPLETE_SINGLE_INSTANCE`. The formal G3
suite requires at least three unique predeclared nontrivial campaigns, no
missing or partial campaign, and

```text
positive_instance_count >= floor(instance_count / 2) + 1.
```

The frozen suite contains four-PST, 13-tap case30, case57, and case118
campaigns with five scalar scenarios and the same 300-second/five-core
protocol. Each campaign records `(B2,B3,B4,B5)` as its immutable required
comparators. Their plan fingerprints are fixed in `pglib_g3_suite.json`; the
suite assessor rejects a changed fingerprint, rereads and reaudits every raw
timed artifact, verifies each immutable execution state and a common
code/solver environment, recomputes the claim-aligned paired report, and
applies the majority rule only to complete eligible evidence. Thus no single
case, and no result that loses to B2 or any required ablation, can be converted
into Transactions-level G3 closure. This layer changes no optimization model
or physical equation.

### Direct B2 And Root-Only B5 Comparators

The standard comparator path contains a genuine direct factorized finite-
disjunction model B2. It solves one Gurobi MISOCP, not one conic model per tap
or per complete tap vector. It uses the same shared block binaries `y_{p,k}`
and scenario-local four-variable copies `z_{w,p,k}`:

```text
sum_{k in T_p} y_{p,k} = 1,                  y_{p,k} in {0,1}
l_{w,p,r} y_{p,k} <= z^r_{w,p,k} <= u_{w,p,r} y_{p,k}
sum_{k in T_p} z^r_{w,p,k} = x^r_{w,p}       for every active w.
```

The tap-dependent branch-flow/balance coefficients multiply `z_{w,p,k}` inside
the same extensive formulation. Voltage, generator, edge-SOC, thermal, EC,
AT, convex generation-cost epigraph, and optional coupled pOBBT rows remain in
that one model. In deterministic mode, B2 then calls the nonconvex ACOPF once
for the MISOCP-selected tap. In multi-scenario mode, it fixes that same selected
tap in every active scenario ACOPF and computes the robust AC upper bound from
the resulting scenario objectives using the same ambiguity set. Its root
MISOCP LB is valid but need not identify the AC-optimal tap; exhaustive B1
values never enter B2.

B2 accounts for three distinct wall budgets: pOBBT preprocessing, the direct
MISOCP, and fixed-tap AC recovery. `direct_time_limit_seconds` controls only
the MISOCP and `direct_ac_time_limit_seconds` controls only AC recovery; the
low-level solver requires the AC budget explicitly, while the publication CLI
uses a visible `60 s` default. A fixed-budget publication row declares all
three limits and reports their combined measured wall time. This prevents one
nominal direct limit from being spent once by the MISOCP and a second time by
AC recovery.

For multi-scenario B2, the AC recovery limit is one total wall budget shared
across all active scenarios. Recovery uses the same consecutive-wave,
absolute-deadline, declared-order protocol as the Luo scenario scheduler;
unused time rolls forward and expired scenarios become explicit unsolved rows.
The pOBBT limit is likewise one total preprocessing budget. A separate pOBBT
pool is built from each active scenario's own load-scaled network, and its
remaining budget is divided among the pools not yet started. The direct model
receives those rows only in the matching scenario block. Structural work
therefore scales as
`4 |Omega_Pi| sum_p |T_p|` local PST copies while retaining only
`sum_p |T_p|` shared selector binaries.

### Scenario-Consistent B0 And Strict Robust B1

B0 and B1 use the same active scenario support and full-L1 ambiguity set as
B2-B5/M. For fixed tap vector `k` and active scenario `w`, the global ACOPF
solver supplies, when available,

```text
L_{k,w} <= Q_w(k) <= U_{k,w}.
```

The robust bounds for that tap are computed separately:

```text
R_lower(k) = max_{pi in Pi} sum_w pi_w L_{k,w}
R_upper(k) = max_{pi in Pi} sum_w pi_w U_{k,w}.
```

The maximizing distributions for the lower and upper rows may differ; reusing
one probability row for both is not valid in general. If any active scenario
is globally `INFEASIBLE` at `k`, then the robust value of `k` is infinite,
because that scenario can carry positive mass by the definition of
`Omega_Pi`.

Robust B0 evaluates only the all-zero tap vector. Its AC solves share one total
wall budget across active scenarios, with unused time rolled forward, and its
reported objective is `R_upper(0)`. This is a physically audited zero-tap
baseline, not a truth certificate.

Robust B1 exhaustively evaluates every complete tap vector only on a declared
small domain. Each tap-scenario ACOPF receives the declared per-call time limit.
Its global bounds are

```text
LB_B1 = min_k R_lower(k)
UB_B1 = min_k R_upper(k).
```

A unique truth tap `k*` is reported only when every tap has a valid global
domain bound, the relative `LB_B1/UB_B1` gap closes, every active scenario at
`k*` passes the physical audit, and every rival tap satisfies

```text
R_lower(k) > R_upper(k*) + tau_sep
```

or is robust-infeasible. Thus neither a feasible incumbent nor a few closed
tap-scenario solves can be labeled robust truth. The implementation records
per-scenario solver/physical rows, separate worst-case probability rows,
coverage, surviving taps, dominance margin, actual AC calls, and the budget
policy in the B0/B1 audit artifacts.

The publication runner records declared and active scenario counts, scenario
names, definition kind, aggregate reporting multipliers, normalized nominal
probabilities, radius, full-L1 convention, generator configuration, factor-row
hashes, and the scenario-set fingerprint. Nondefault scenario runs now support B0-B5/M
under one manifest. Deterministic precomputed B0/B1 evidence is rejected
for such a run rather than silently reused against a different objective. B1
remains a small-domain external truth comparator; it is not part of the
non-enumerative algorithmic path. The spatial generator, split validation,
calibration rule, paired statistics, end-to-end G4 runner, registered plan
fingerprints, cross-instance suite rule, and post-run eligibility audits are
implemented; no
publication-scale spatial/OOS artifact has been executed yet, so G3/G4 benefit
remains unestablished.

The executable case5 implementation gate uses load multipliers `(0.98,1.02)`,
nominal probabilities `(0.5,0.5)`, full-L1 radius `0.2`, one zero-cost PST on a
cycle branch, and taps `(-1,0,1)`. The solver-backed shared-selector B2 result
selects nonzero tap `(-1,)`, audits that same tap in both AC scenarios, and
returns LB `15119.585900759492`, robust AC UB `15496.027026897147`, gap
`2.429275%`, final probabilities `(0.4,0.6)`, maximum AC balance residual
`4.578e-12`, and zero limit violation. This is a formulation gate, not a
publication-scale performance result.

On the same case5 topology with taps `(-2,0,2)`, robust B1 evaluates all six
tap-scenario ACOPFs for load multipliers `(0.98,1.02)`, nominal probabilities
`(0.5,0.5)`, and full-L1 radius `0.2`. It closes complete global coverage and
unique tap identity at nonzero tap `(-2,)`: LB `15124.49763751859`, UB
`15124.497732394666`, and relative gap below `1e-6`. Robust B0 audits the same
two scenarios at zero tap and returns UB `17683.548165564145`. This is the
solver-backed scenario-consistent reference gate for the multi-scenario
comparators, not a scale result. Raw and rendered evidence is in
`results/experiments/pglib_case5_comparators_tv2-rho20-b0-b1-truth.json/.md`.

A separate two-draw bus-profile gate uses the spatial manifest fingerprint
`34f046c64f37f7fe9b19dcc9954c1138124e777192f88d378fd7025bd16ba895`.
Shared-selector B2 solves the actual nonuniform scenario blocks, selects
nonzero tap `(-1,)`, and returns `PASS` with LB `15000.572603598592`, robust
AC UB `15233.240976828094`, two optimal AC rows, maximum balance residual
`4.6951e-12`, and zero limit violation. A 30-second M plumbing run uses the
same two scenario names in four Kocuk-Luo oracle calls and 12 spatial nodes;
its strict Luo and integrated statuses pass, but its overall result remains
`PARTIAL / wall_time_limit` at tap `(0,)` with `13.8898%` gap. Therefore the
spatial manifest is solver-active in both direct and decomposition paths, while
only B2 closes this small integration solve and neither row is a G4 experiment.

The first solver-backed scheduler gate uses two spatial scenarios with manifest
fingerprint
`8579d45359e78390c8b416e0f9d036136609a7f1a384c4ddb19bb804291aac19`.
For B3, one-worker sequential and two-worker `spawn` runs produce exactly the
same nonzero tap `(-2,)`, LB `14999.88094008029`, UB
`15005.084630132067`, `0.0346795%` gap, three master iterations, six scenario
oracles, and three CGLP cuts. Oracle-batch wall falls from `7.123 s` to
`4.552 s` in this single paired run; this is implementation equivalence and a
low-resource timing gate, not repeated-runtime G3 evidence. On the same
manifest, the full two-worker M row with a required branching certificate
returns `PASS`: strict Luo `PASS`, integrated Kocuk-Luo `PASS`, nonzero tap
`(-2,)`, LB `15005.084596798788`, UB `15005.084630132067`, eight scenario
oracles, 36 spatial nodes including six certificate nodes, and zero physical
limit violation. The publication matrix itself remains `PARTIAL` because this
algorithm-only gate deliberately omits the independent B1 reference row.

The implemented Luo ablations are now defined without overlap:

```text
B3 = plain SOCP root oracle
B4 = Kocuk spatial oracle without perspective/pOBBT
B5 = M-strength root oracle with perspective/pOBBT and no child nodes
M  = B5-equivalent root cut followed by same-tree Kocuk continuation
```

B4 receives no first-visit one-node override. B5 always stops at the
strengthened root. M now retains that exact root solve as an explicit BNU/CGLP
cut before using the same root state for spatial branching. It neither restarts
the root, repeats physical AC recovery, nor calls B5 as a hidden second solver.
At each fixed tap, the strengthened Kocuk root is solved first. A certified
infeasible root proves AC infeasibility and skips recovery. Otherwise its
`(P_g,Q_g,v^2,theta)` point supplies a polar warm start to a
feasibility-focused AC solve that stops after its first physically audited
incumbent. This incumbent is only an upper bound; no local or global optimality
is inferred. For selected
tap `y^k` and scenario `w`, let the strengthened root dual bound be
`q^R_w(y^k)` and the terminal spatial partition bound be `q^S_w(y^k)`. The
master receives

```math
\eta \ge \alpha_R^k + (\beta_R^k)^\top y,
\qquad
\eta \ge \alpha_S^k + (\beta_S^k)^\top y
\quad\text{when at least one child split is certified}.
```

Both rows are independent Luo-Mehrotra CGLP certificates. The root row is the
same mathematical row available to B5; the second row uses the certified leaf
partition of the continued Kocuk tree. Thus spatial work cannot erase the root
progress even when the continued tree reaches its local budget. A complete
dual-backed lower row enters the master even if AC recovery has not yet found
an incumbent; AC availability controls only the upper-bound update.

For the formal G3 schedule, after the root/AC-recovery phase completes with remaining
oracle time `T_rem`, the same-tree continuation receives the predeclared share

```math
T_{branch}=\rho_c T_{rem},\qquad \rho_c=0.25.
```

The unused `0.75 T_rem` returns to the Luo master loop for another selected-tap
root pass. This is an execution schedule only: the first-stage PST variables,
zero tap cost, scenario AC equations, ambiguity set, node relaxations, and
spatial partition remain unchanged. A formal M row is G3-eligible only when it
records a root snapshot/root cut, a genuine child branch, and a spatial
refinement cut. Main-loop nodes/CGLP cuts, optional closure-certificate
nodes/cuts, root-only oracles, branching oracles, root/branch solver work, and
continuation-budget exits are reported separately.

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
rather than an all-tap auxiliary certificate. The installed solver-backed rows
close the declared small-case Kocuk-Luo multiplier/certificate gate; this is not
a claim of universal arbitrary-network coverage or publication-scale benefit.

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

For a selected tap vector `k_hat`, the subproblem fixes every local block:

```text
y_{p,k_hat_p} = 1
y_{p,k} = 0 for k != k_hat_p
```

The registered G3 implementation performs one declared all-zero tap recourse
evaluation before the first master-selected evaluation. This is an initial BNU
point, not a tap-domain search: it solves the same scenario AC/SOCP recourse,
passes every accepted dual row through the same CGLP and ambiguity aggregation,
and uses an audited AC point only as an incumbent upper bound. After this one
point, every oracle tap is selected by the factorized master. No Cartesian tap
vector is materialized, and no direct first-stage tap cost is introduced.

The fixed tap enters the PST branch angle relation from the DistFlow patch. In
the lifted AC/SOCP node model, branch variables include voltage-square terms,
lifted cosine/sine variables, angle variables, absolute angle-envelope
variables, voltage deviation terms, and loss variables. The active recourse
vector audited in the raw row export is:

```text
(v_sq, c, s, theta, abs_theta[1:n], vdev, loss)
```

The fixed-tap AC solve supplies incumbent feasible upper bounds. In the
MATPOWER Kocuk-Luo path, the SOCP root precedes AC recovery and warm-starts it;
the first audited AC-feasible point is sufficient for a valid UB. A missing AC
incumbent cannot suppress a complete solver-backed lower cut. The ring path
uses one slack bus plus `bus_count - 1` voltage-angle and voltage-magnitude
pairs, so the same physical AC recourse can supply upper bounds for 3-bus and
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

A minimization-node primal objective is not itself a mathematical lower bound.
The Kocuk tree therefore uses the following audited source hierarchy. A finite
native Gurobi `ObjBound` is retained directly. Otherwise a solved CLARABEL node
must have a dual value for every modeled row and must satisfy absolute gap at
most `1e-4` or relative gap at most `1e-6`; its tree bound is

```text
q_LB = q_dual - |q_primal-q_dual|
       - 1e-8 max(1,|q_primal|,|q_dual|) - 1e-8.
```

No primal fallback is allowed. A node without either source has lower bound
`-inf`, while a solver-certified infeasible node represents an empty box and
has lower bound `+inf`. The AC upper bound and conic lower bound may invert only
inside the declared relative tree-gap tolerance (with an absolute floor of
`1e-4`); a larger inversion remains a certificate failure. The result records
the lower-bound source and deducted margin for every leaf.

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

### Solver Realization Of OBBT

The accelerated ordinary OBBT path changes the solver realization, not the
Kocuk feasible set. For fixed tap `y`, spatial box `B`, and the retained
parameterized rows `R y + Q x >= s`, let `F_K(y,B)` denote the same lifted
SOCP/EC/AT feasible region used by the fixed-tap node. For every target
`x_j in {c_ij,s_ij}`, ordinary OBBT computes

```text
l_j^+ = max{l_j, inf{x_j : x in F_K(y,B)}}
u_j^+ = min{u_j, sup{x_j : x in F_K(y,B)}}.
```

`GUROBI_NATIVE` constructs `F_K(y,B)` directly as one continuous convex QCP,
without CVXPY, and then changes only the linear objective for all lower/upper
targets. One model is built per spatial node and is re-optimized for every
target. Convex edge SOCs use the radius/difference representation, thermal
limits use convex quadratic rows, and all voltage, generator, power-balance,
EC, AT, and evaluated pOBBT rows are unchanged. The quadratic generation-cost
epigraph variables are omitted only in this c/s projection: each such epigraph
is unbounded above and appears in neither the OBBT objective nor another
physical constraint, so existentially eliminating it leaves the projection
onto `(v,pg,qg,c,s,theta)` exactly unchanged.

The common publication matrix and G3 command surface exposes this choice as
`obbt_solver_name` and `obbt_solver_threads`; its executable CLI defaults to
`GUROBI_NATIVE` and one thread per scenario worker. Both values are written to
the immutable run configuration, so a timed artifact cannot silently fall back
to the CVXPY rebuild path or oversubscribe a declared core budget.

Independent robust B1 truth uses the same fixed-tap nonconvex AC model at every
tap-scenario pair. Under the per-tap-scenario budget these solves are mutually
independent, so the publication entry point may distribute them over a declared
spawn-process pool. Tap-major result ordering, individual solver gaps, physical
audits, and the robust objective/identity test are unchanged; worker count,
backend, threads per worker, wall time, and summed solver work are recorded.
Once such an audit passes, it may be frozen and reused by a later comparator
run. The loader reconstructs every scenario result, recomputes every robust tap
row and the full-L1 worst-case aggregation, checks exact Cartesian coverage and
the PASS B1 row, and then matches network, PST, tap-domain, scenario, probability,
and ambiguity-radius provenance before bypassing live AC enumeration. A
benchmark-level `PARTIAL` caused solely by a B1-only method set is not confused
with a partial truth audit: the embedded audit itself must be a strict PASS.

The bound update uses Gurobi's global `ObjBound`, displaced outward by an
absolute-plus-relative numerical margin. A primal incumbent is never used as
a lower bound for minimization or an upper bound for maximization. Under a
wall limit, a finite outward-displaced objective bound remains a valid partial
OBBT update; otherwise that target is left at its incoming box bound. A native
solver failure falls back visibly to the existing CLARABEL formulation rather
than silently accepting an uncertified number.

The dual-producing layers remain distinct. Ordinary OBBT needs valid objective
bounds but no selector derivative, so native Gurobi is sufficient. Perspective
pOBBT and Luo/Kocuk leaf rows need complete, audited conic duals to form global
`y`-affine cuts. They therefore retain the CLARABEL canonical SOCP path. The
pOBBT pool now builds one DPP-compliant parameterized SOCP per scenario and
changes its selector and objective parameters across all anchor/variable/sense
solves; it does not rebuild one CVXPY model per cut. Kocuk generation-cost node
solves and final leaf dual certificates also remain on the audited SOCP path.
Thus the implementation is not claimed to be globally CVXPY-free, and raw
Gurobi QCP duals are not substituted for Luo cut certificates.

### Frozen Solver Boundary

The publication solver architecture is frozen at this boundary. Native Gurobi
is used inside the integrated Kocuk-Luo method only for ordinary OBBT: one
convex-QCP model is built for each spatial node and reused across all `c/s`
lower- and upper-bound objectives. Kocuk root and child node relaxations, the
complete spatial tree, leaf-parameterized SOCP dual rows, BNU/CGLP, and Luo
scenario aggregation continue to use the already audited CLARABEL path. The
frozen path does not expose a hybrid Gurobi spatial-node mode and does not
replace the declared main-oracle gap by an adaptive schedule.

Gurobi remains independently admissible for the B1 nonconvex AC truth audit and
the B2 direct-disjunction comparator; those are comparator/reference solvers,
not sources of Kocuk-Luo leaf-dual rows. This boundary changes no feasible set,
cut family, aggregation rule, zero tap cost, or PST physics. The declared outer
epsilon is threaded consistently to both main and final spatial optimality
gaps; AC, conic-dual, CGLP, and coverage tolerances remain independent. Further
solver migration is outside the current experiment phase; subsequent changes
are restricted to case data, frozen resource budgets, and validation metadata.

### Access Metrics Versus Mathematical Status

The historical case14 transfer study preregistered `30%` as a scale target for
both full-oracle taps and the union of full-oracle plus pure-reference taps.
That percentage is not part of the mathematical certificate. A Kocuk--Luo row
is `PASS` exactly when its valid master lower bound, original-AC feasible upper
bound, strict Luo checks, integrated leaf/CGLP checks, final spatial cover, and
physical residual audit close at the declared tolerance. Tap-access fractions
are reported separately to diagnose behavior between strong transfer and
finite-domain enumeration.

For later experiments the `30%` value is therefore a reference target rather
than a hard binary gate. Small excesses are interpreted together with absolute
oracle counts, baseline reduction, cut-transfer lift, wall/work time, and
domain size. Large fractions remain negative scalability evidence even when
the solver-backed mathematical row passes. This reporting change modifies no
master, oracle, cut, tolerance, or stopping equation.

The same parameterization is used for exact inherited-partition re-anchors.
For each completed Kocuk leaf `v`, the implementation builds one DPP-compliant
complete-recourse SOCP `P_v(y)` and updates only its selector parameter for all
fractional references. Hence `N_v N_r` mathematical recourse optimizations are
still solved and audited, while the number of canonical model builds falls
from `N_v N_r` to `N_v`. Their leaf dual rows are aggregated by the unchanged
CGLP; model reuse neither drops a reference nor replaces a Luo cut.

CLARABEL can exceptionally reject a long-lived parameterized solve even when
the identical freshly canonicalized SOCP is numerically acceptable. Such a
pOBBT or inherited-partition re-anchor task is retried once as that exact fresh
problem, under the original deadline and tolerances, and is accepted only after
the original primal-dual audit passes. Recovery attempts, recovered rows, and
terminal failures are reported separately. An unrecovered task keeps the pool
incomplete; recovery is not a relaxed solve or a substitute cut.

If the default fresh pOBBT solve still fails numerically, the same SOCP is
retried under the bounded CLARABEL equilibration profiles already used by the
leaf-certificate path. Likewise, a solved partition re-anchor whose dual gap
fails the unchanged certificate threshold is re-optimized at the same anchor
under those profiles. If a reused re-anchor still fails, the same finite
profile ladder is repeated on a freshly canonicalized copy of that identical
SOCP. This is model-state recovery, not a new cut family. No profile changes
the feasible set, objective, selector reference, or audit threshold. A row
enters the CGLP only after the ordinary certificate passes; otherwise the
entire reference family remains incomplete.

Main-loop spatial accuracy is matched conservatively to the requested outer
accuracy. Unless explicitly overridden,

```text
epsilon_main = max(1e-7, epsilon_outer),
```

instead of the former unconditional `1e-7` solve at every master iteration.
The independent final branching certificate still uses `1e-6`. Every partial
tree lower bound and every accepted cut remains solver-backed and valid; the
looser main-phase tolerance can weaken progress but cannot raise a lower bound
invalidly. No hybrid master, heuristic cut, or additional physical assumption
is introduced by these solver controls.

The oracle exposes `KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY`, a
single solver-backed callback profile that enables the implemented Kocuk
components together: optimization-based OBBT, dual-based OBBT row reuse when
the selected OBBT backend supplies audited box duals,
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
The SEP(S) support problem is optional strengthening, not the fixed-tap Kocuk
node itself. A CVXPY `SolverError` from CLARABEL therefore triggers one SCS
retry. If every SDP solver raises, only that uncertified support row is omitted;
the existing convex relaxation, retained certified rows, spatial lower bound,
and box partition remain valid. Non-solver model or data exceptions still
propagate. Every retained SDP row passes the explicit PSD eigenvalue repair and
audit, while `cycle_sdp_solver_error_count` and
`cycle_sdp_skipped_cycle_count` remain visible from the Kocuk cut loop through
the spatial result and Luo artifact. These optional counters do not replace or
relax the required missing-dual, CGLP, leaf-recourse, or worker-failure gates.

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
the intended non-enumerative active proof; full finite-domain processing remains
an external audit path rather than a prerequisite for closure.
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
gap between "cut generated" and "cut enforced by the master MILP" for the
declared small-case closure surface.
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
The ring SOCP node solver requests CLARABEL absolute-gap, relative-gap, and
feasibility tolerances of `1e-10` with at most 500 iterations. This is a
numerical realization of the existing certificate requirement: the accepted
raw-dual gap cap remains `min(requested_tolerance, 1e-7)`, and tightening the
solver does not enable the prohibited post-hoc AC-sweep fallback. An exception
or non-solved CLARABEL status advances to the next installed conic solver; an
unsolved node is returned only after all configured solver candidates fail.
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

## Formal Validity And Convergence Contract

This section states the proof contract for the integrated method. It separates
three claims that must not be conflated:

1. every accepted pOBBT/CGLP row is a globally valid lower-bounding row;
2. a finite or interrupted Kocuk tree with a complete frontier is an anytime
   global lower-bounding oracle, but need not be tight;
3. Luo-Mehrotra finite outer convergence applies only when every selected-point
   scenario oracle is globally exact and the generated scenario cuts are tight
   there.

The first two are invariants of the budgeted implementation. The third is a
conditional exact-mode theorem. A numerical run may still prove global
epsilon-optimality without satisfying the finite-convergence assumptions when
its independently valid lower and upper bounds close the declared gap.

### Integrated Two-Stage Problem

Let `P` be the fixed set of PST devices, let `T_p` be the finite tap set of PST
`p`, and let `n_y = sum_p |T_p|`. The first-stage domain is

```math
Y=\left\{y\in\{0,1\}^{n_y}:\sum_{k\in T_p}y_{p,k}=1
\quad\forall p\in P\right\}.
```

For scenario `omega`, the selected taps enter the second-stage branch
admittance/phase coefficients through

```math
t_p(y)=\sum_{k\in T_p} k y_{p,k},
\qquad
\phi_p(y)=\phi_p^0+\Delta\phi_p t_p(y).
```

At an integral one-hot point this is exactly one fixed PST position. There is no
coefficient of `y` in the objective. With `F_omega^AC(y)` denoting the physical
nonconvex AC feasible set and `f_omega(x)` the operating cost, define the
extended-value recourse function

```math
Q_\omega(y)=
\inf\{f_\omega(x):x\in F_\omega^{AC}(y)\},
\qquad \inf\varnothing=+\infty.
```

For a compact ambiguity set `Pi` on the finite scenario support, define

```math
\Omega_\Pi=\{\omega:\max_{\pi\in\Pi}\pi_\omega>0\},
```

```math
\mathcal Q(y)=
\max_{\pi\in\Pi}\sum_{\omega\in\Omega_\Pi}
\pi_\omega Q_\omega(y),
\qquad
z^*=\min_{y\in Y}\mathcal Q(y).
```

If one active scenario is globally infeasible at `y`, then
`mathcal Q(y)=+infinity`: by the definition of `Omega_Pi`, an admissible
distribution can assign that scenario positive mass. This is why a globally
certified scenario infeasibility may remove the complete tap vector, while a
timeout or missing incumbent may not.

### Validity Assumptions

The anytime lower/upper-bound claim uses the following assumptions.

- **V1, finite exact selector.** `Y` is the finite product-one-hot set above,
  and the PST tap has zero direct first-stage cost.
- **V2, physical embedding.** For every integral `y`, the factorized
  perspective model reduces to the same fixed-tap SOCP equations and the
  independent AC recovery uses the same selected tap and scenario data.
- **V3, bounded spatial domain.** Every fixed-tap Kocuk oracle starts from a
  constant bounded root box. Its current terminal frontier covers that root
  box; an incomplete split retains its certified parent.
- **V4, valid node relaxation.** Edge-SOC, EC, AT, SEP, thermal, angle, OBBT,
  and inherited rows outer-approximate the physical AC set in the node box.
  A pOBBT row is reused across first-stage points only when its dual certificate
  proves the global affine form `R y + Q x >= s`. A fixed-`y` OBBT constant may
  be used inside that fixed-tap tree but is never promoted to a global row.
- **V5, dual feasibility.** Every exported affine/SOC multiplier row is
  dual-feasible under the recorded conic convention. Weak duality is sufficient
  for validity. Every non-infeasible frontier leaf must be dual-backed; a leaf
  without an audited dual makes the complete scenario oracle ineligible for
  CGLP export. Missing, non-finite, or unaudited dual rows are not exported. A
  scenario CGLP candidate enters the master only after its leaf-plus-complement
  certificate identities and counts reconstruct the intended region union, all
  coefficients, objectives, multipliers, and residuals pass the numerical
  audit, and its value at the selected point does not exceed the certified
  scenario-oracle lower bound. If a fixed-`y` leaf needs artificial recourse,
  a separate minimum-slack dual must either certify the leaf-local region in
  Lemma 3 or show that its certified anchor margin is numerically nonpositive;
  fixed-`y` infeasibility alone is never promoted to an all-`y` claim.
- **V6, ambiguity oracle.** `Pi` is nonempty and compact, probabilities are
  nonnegative and sum to one, and every probability vector used for aggregation
  belongs to `Pi`.
- **V7, physical incumbent and infeasibility discipline.** An upper-bound row
  is accepted only from an AC-feasible point that passes the balance and limit
  audits. A no-good row is accepted only from a solver-global `INFEASIBLE`
  result for an active scenario.

Exact finite outer convergence additionally requires:

- **E1, exact master.** Every first-stage master is solved globally over `Y`.
- **E2, exact scenario oracle.** At each selected `y^r`, every active scenario
  recourse is solved globally and its terminal conic relaxations satisfy strong
  duality, so the scenario CGLP row is tight at `y^r`.
- **E3, exact ambiguity maximization.** The worst-case probability problem is
  solved exactly at `y^r`.
- **E4, zero cut inexactness.** No numerical safety displacement remains in the
  mathematical cut, or its displacement is explicitly included in the target
  outer tolerance.

These are the PST specialization of Luo-Mehrotra Theorem 2.1 and Remark 2.3.
Artificial leaf recourse supplies finite node duals, while Lemma 3 prevents an
artificial-only leaf from lowering the physical selected-point disjunction.
A globally infeasible active scenario is handled by the exact extended-value
no-good mechanism in V7; unresolved recourse does not satisfy E2. Kocuk
Algorithm 2 supplies the fixed-tap spatial global-bounding oracle, subject to
the node-validity and spatial-exhaustiveness conditions stated below.

### Lemma 1: Factorized Perspective Exactness At Integral Taps

For PST `p`, local copied branch variables satisfy

```math
\ell_{p,r}y_{p,k}\le z^r_{p,k}\le u_{p,r}y_{p,k},
\qquad
\sum_{k\in T_p}z^r_{p,k}=x^r_p.
```

At any `y in Y`, every unselected copy is zero and the unique selected copy
equals `x_p`. Therefore

```math
\sum_{k\in T_p}A_{p,k}z_{p,k}=A_{p,k_p}x_p,
```

which is exactly the fixed-tap SOCP coefficient block. Conversely, every
fixed-tap SOCP point embeds by assigning the shared branch state to the selected
copy and zero to all other copies. Hence the formulation is exact on integral
product-one-hot points. Because the perspective model is convex and contains
every such embedding, its fractional projection contains the convex hull of the
fixed-tap SOCP sets and is a valid relaxation. It is not asserted to equal that
convex hull.

### Lemma 2: Global Validity Of Parameterized OBBT Rows

Write one conic relaxation in the convention

```math
A x \succeq_K b-B y.
```

For the lower-bound problem on component `x_j`, let
`lambda in K^*` be any dual-feasible vector satisfying
`A^T lambda=e_j`. For every primal-feasible `(x,y)`, conic weak duality gives

```math
x_j=e_j^T x=\lambda^T A x
\ge \lambda^T(b-B y).
```

This is an affine global lower bound on `x_j` and can be written as
`R y + Q x >= s`. The upper row follows from a dual-feasible certificate with
`A^T lambda=-e_j`. Dual feasibility alone proves global validity; strong
duality is needed only to make the row tight at the anchor where the auxiliary
OBBT problem was solved. Consequently, omitting a failed pOBBT auxiliary merely
weakens the relaxation. Replacing the affine right-hand side by its value at
one fixed incumbent would destroy global validity and is prohibited.

### Lemma 3: Solver-Backed Parametric Feasibility Region For One Spatial Leaf

Fix a constant Kocuk spatial box `B_v`. In the all-`y` perspective leaf model,
keep selector-copy links and the bounded variable domain hard, and soften the
aggregate conic, balance, cycle, and pOBBT rows with one common
`rho_v >= 0`. Define

```math
\rho_v^*(y)=\min\{\rho_v:(x,y,\rho_v)\in\mathcal R_v^{\rho}\}.
```

At the selected pure point `y^r`, a solver-backed conic dual of this
minimum-slack problem gives an affine lower bound

```math
\phi_v^r(y)=a_v^{r\top}y+b_v^r\le\rho_v^*(y).
```

Every physical recourse point in `B_v` satisfies all softened rows with
`rho_v=0`. Therefore its first-stage point necessarily belongs to

```math
V_v^r=\left\{y\in\prod_p\Delta(T_p):\phi_v^r(y)\le0\right\}.
```

If the certified value `phi_v^r(y^r)` is positive, `V_v^r` excludes the
current point from this leaf only. It does not declare `y^r` globally
infeasible, and it makes no claim that the leaf is infeasible for every `y`.
If the minimum slack is numerically zero, no exclusion row is installed. In
that case the implementation attempts an audited dual from the hard all-`y`
leaf recourse to strengthen selected-point closure. If that optional solve
fails, the complete-recourse dual below remains the valid node row.

Let `g_v^r(y)` be the affine dual lower bound from the penalized
complete-recourse leaf objective `f_omega(x)+M rho_v`. For every physical leaf
point, the same point with `rho_v=0` is feasible in the artificial model, so

```math
g_v^r(y)\le f_omega(x)
\qquad\text{for every physical }(x,y)\text{ in }B_v.
```

Hence the node epigraph term

```math
\{(\eta,y):y\in V_v^r,\ \eta\ge g_v^r(y)\}
```

is valid for the physical recourse union. A fixed-tap-solved leaf first uses
the same epigraph construction with the hard-recourse dual and the full
product-simplex region. If that hard all-`y` solve fails or reaches its solver
limit, the implementation retries the identical constant leaf box with the
penalized complete-recourse model. A successfully audited fallback row is
valid by the same `rho_v=0` embedding argument above; the failed hard solve is
retained as an optional-strengthening failure and does not become a required
recourse failure. A fixed-tap-infeasible leaf without a positive certified minimum-slack
margin likewise retains the full region. Its artificial objective row is
replaced only by a successfully audited hard-recourse dual; otherwise the
artificial row remains. Every
positive-margin row must have a solved conic status, finite coefficients, an
accepted absolute-or-relative dual gap, and a strictly positive certified
anchor margin. A missing required row makes the all-leaf bundle ineligible
rather than silently falling back to raw fixed-`y` evidence.

Affine selector rows are stored in anchor-centered form. In each PST block,
subtract `s_p=sum_k a_{p,k} y^r_{p,k}` from every block coefficient and add
`s_p` to the constant. Since `sum_k y_{p,k}=1`, this leaves the affine function
unchanged on the whole product-simplex domain while removing large constant
cancellation from the CGLP certificate.

### Proposition 1: Kocuk Frontier And Scenario-CGLP Validity

Fix iteration `r`, selected point `y^r`, and scenario `omega`. Let `B_0` be the
Kocuk root box and let `L_omega^r` be the current terminal frontier. Partition
that frontier into dual-backed leaves `L_{omega,D}^r` and solver-certified
infeasible leaves `L_{omega,I}^r`. Under V3 and V5 there is no third class, and

```math
B_0=\bigcup_{v\in L_\omega^r}B_v,
```

with disjoint interiors. For each dual-backed leaf, dual feasibility supplies a
lower row `ell_{omega,v}^r(y)` for `v in L_{omega,D}^r` that is valid on the
fixed-selector region containing `y^r`; a leaf in `L_{omega,I}^r` contains no
physical recourse point. Let `q_omega^floor` be a globally valid scenario
floor. The two types of first-stage CGLP regions are

```math
V_{\rm fix}(y^r)=\{y\in\prod_p\Delta(T_p):
y_{p,k_p^r}=1\ \forall p\},
```

```math
V_{\rm comp}(y^r)=\left\{y\in\prod_p\Delta(T_p):
\sum_p y_{p,k_p^r}\le |P|-1\right\}.
```

The complement is the convex hull of every pure product-one-hot point except
`y^r`. Consider the union of leaf epigraph regions plus the complement floor:

```math
\mathcal D_\omega^r=
\bigcup_{v\in L_{\omega,D}^r}
\{(\eta,y):y\in V_{\rm fix}(y^r),
\eta\ge\ell_{\omega,v}^r(y)\}
\ \cup\
\{(\eta,y):y\in V_{\rm comp}(y^r),
\eta\ge q_\omega^{\rm floor}\}.
```

For `y=y^r`, every physical AC optimizer lies in some covered spatial leaf and
cannot lie in a solver-certified infeasible leaf, so its epigraph point belongs
to one dual-backed leaf region by weak duality. Every other `y in Y` belongs to
the complement and its recourse is no smaller than the global floor. Thus the
true recourse epigraph over all pure first-stage points is contained in
`D_omega^r`. Any CGLP inequality valid for
`conv(D_omega^r)` is therefore a globally valid scenario estimator

```math
\widehat Q_\omega^r(y)=\alpha_\omega^r+
(\beta_\omega^r)^T y\le Q_\omega(y)
\qquad\forall y\in Y.
```

The active all-leaf parametric construction strengthens this fallback union.
It replaces each fixed-selector leaf term by the all-`y` affine row
`g_v^r(y)` and, when Lemma 3 supplies a positive certificate, its node-specific
region `V_v^r`. Any physical recourse optimizer belongs to one covered spatial
box and satisfies that box's feasibility region, so the true epigraph remains
contained in the resulting union. At `y^r`, a certified artificial-only leaf
is removed from that leaf's region while every physical feasible leaf remains.
The CGLP therefore cannot select a low-penalty artificial leaf merely because
its penalized row lies below the physical spatial lower bound. The exported row
must additionally close the selected oracle bound within the declared
absolute-or-relative conic tolerance; otherwise it is not admitted to the
master.

This proves validity for a partial tree only when its retained frontier still
covers the root box. Partial depth does not prove tightness. If E2 holds, the
minimum dual-backed terminal-leaf lower bound equals `Q_omega(y^r)` and the
selected-point CGLP is tight:

```math
\widehat Q_\omega^r(y^r)=Q_\omega(y^r).
```

Replacing a parent by valid nested children cannot lower the exact tree bound,
but individual projected affine cuts need not dominate their predecessors
coefficient by coefficient.

### Proposition 2: Fixed-Distribution Luo Aggregation

Let `pi^r` be any feasible distribution in `Pi`. By Proposition 1 and
nonnegativity of probabilities,

```math
\sum_\omega\pi_\omega^r\widehat Q_\omega^r(y)
\le
\sum_\omega\pi_\omega^r Q_\omega(y)
\le
\max_{\pi\in\Pi}\sum_\omega\pi_\omega Q_\omega(y)
=\mathcal Q(y).
```

Therefore the fixed-probability aggregate is a valid master cut even when
`pi^r` was obtained by maximizing the partial-tree lower estimates. If all
scenario rows are tight at `y^r` and `pi^r` is an exact maximizer of their
values, then it is also a maximizer of the true scenario recourse values and
the aggregate row is tight at `y^r`.

### Proposition 3: Global Bounds And Anytime Monotonicity

Let `C_r` be the set of accepted aggregate cuts and let `N_r` be the set of
tap vectors excluded by exact active-scenario infeasibility. The master is

```math
L_r=\min_{y\in Y\setminus N_r,\eta}
\{\eta:\eta\ge\underline q,
\eta\ge c(y)\ \forall c\in C_r\}.
```

Propositions 1-2 and V7 imply `L_r <= z^*`. If `U_omega(y)` is an audited
AC-feasible scenario objective, then

```math
U(y)=\max_{\pi\in\Pi}\sum_\omega\pi_\omega U_\omega(y)
\ge\mathcal Q(y)\ge z^*.
```

The incumbent `U_r=min_{j<=r} U(y^j)` is therefore a global upper bound. Adding
valid cuts or exact no-goods makes `L_r` nondecreasing, while adding feasible
incumbents makes `U_r` nonincreasing. Time limits, node limits, and omitted
pOBBT rows do not invalidate these inequalities; they can only prevent bound
closure. An incomplete Kocuk frontier or dual inventory contributes no CGLP
row. Missing AC recovery blocks only the incumbent UB, not an otherwise
complete lower row.

### Theorem 1: Conditional Finite Luo Outer Convergence

Under V1-V7 and E1-E4, the master-selected Kocuk-Luo algorithm terminates after
finitely many outer iterations with a globally optimal PST tap vector.

An optional single declared initialization point does not alter this result. It
adds at most one pre-master oracle iteration and only valid cuts, an exact
no-good, and/or a feasible incumbent. The ordinary master-selected sequence
then starts from that strengthened master. If the initial point later appears
as a master optimum, it is handled by the same repeated-point certificate as
any other selected point; it is not used to enumerate the finite domain.

To see this, consider a selected `y^r`. If an active scenario is globally
infeasible, the exact no-good removes `y^r`, so it cannot recur. Otherwise E2-E3
and Proposition 2 produce a cut tight at `y^r`, and the same scenario solves
supply the true robust value as a feasible upper bound. If a feasible `y^r`
recurs, its accumulated tight row forces the master value at that point to
`mathcal Q(y^r)`. Since the repeated point is master-optimal,

```math
L_r\ge\mathcal Q(y^r)\ge U_r,
```

while Proposition 3 gives `L_r<=z^*<=U_r`; all inequalities are equalities and
the algorithm terminates. Every nonterminal iteration therefore selects a new
element of finite `Y` or permanently excludes one. Infinite iteration is
impossible. If all points are excluded, the master instead certifies global
infeasibility.

The deterministic center-first tie solve does not alter this proof: it is
constrained to the same optimal `eta` face and adds no tap cost. This theorem is
the exact-oracle Luo-Mehrotra statement specialized to the product-one-hot PST
domain; it is not a claim that a budgeted partial Kocuk tree is exact.

### Proposition 4: Kocuk Epsilon Termination Scope

For a fixed tap and scenario, suppose in addition that (i) every conic node is
solved globally, (ii) bisection is spatially exhaustive so every infinite branch
has vanishing nonconvex box diameter, (iii) the EC/AT/SEP relaxation is
consistent, meaning its lower-bound error converges uniformly to zero as that
diameter vanishes, and (iv) a finite physical incumbent exists. Then Kocuk
best-bound spatial branching closes any strictly positive requested global gap
after finitely many nodes. This is the standard epsilon-global scope of a
bounded spatial branch-and-bound method.

Exact zero-gap finite termination is not asserted for a continuous spatial
tree. `max_nodes=None` removes the artificial node cap, but exactness still
depends on the conic solver, the spatial consistency assumptions, and the
requested positive tolerance. A finite budget returns the current valid tree
bound and coverage certificate, not an exact-oracle declaration.

### Corollary: Numerical Epsilon Certificate

The implemented dual rows subtract their audited primal-dual discrepancy and a
small safety displacement. Let the resulting selected-point scenario
underestimation be `delta_{omega,r} >= 0`. The aggregate cut remains valid, but
its selected-point shortfall can be as large as

```math
\delta_r=\max_{\pi\in\Pi}
\sum_\omega\pi_\omega\delta_{\omega,r}.
```

Thus E4 and the exact finite-termination proof do not apply literally when
`delta_r>0`. Nevertheless, Proposition 3 is enough for a rigorous numerical
certificate. If the final audited bounds satisfy

```math
0\le U-L\le\varepsilon\max\{|U|,1\},
```

then the reported physical AC incumbent is globally epsilon-optimal for the
declared discrete-PST problem. This conclusion does not require the last
partial-tree cut to be tight. If the inequality is not met, the result remains
`PARTIAL` regardless of structural `strict_luo_status` or
`integrated_kocuk_luo_status` fields.

### Proof-Obligation-To-Code Map

| proof obligation | theory source | implementation modules | acceptance condition |
| --- | --- | --- | --- |
| finite zero-cost product-one-hot `Y` and exact tie-face master | Luo-Mehrotra Algorithm 1; local mainline Sects. 1.1 and 7 | `matpower_network.py`, `matpower_luo_master.py` | one binary block per PST, `min eta`, no tap objective term |
| discrete tap enters second-stage phase/admittance coefficients | PST DistFlow patch only | `matpower_network.py`, `matpower_socp.py`, `matpower_acopf.py` | selected tap is fixed in each scenario AC/SOCP block; no additional physical patch |
| integral perspective exactness and fractional relaxation | local mainline Sects. 1.1 and 9.8 | `matpower_perspective.py`, `matpower_direct_disjunction.py` | selected copies equal shared state; no Cartesian selector variables |
| globally valid dual pOBBT rows | local mainline Sects. 2.2-2.4, 9.2-9.3, and 9.7 | `parametric_obbt.py`, `matpower_perspective.py`, `matpower_perspective_solver.py` | dual-audited `R y + Q x >= s`; failed rows omitted |
| pOBBT use inside fixed-tap Kocuk nodes | local mainline Sects. 3, 8.4, and 9.9 | `matpower_kocuk.py`, `matpower_spatial_bnb.py` | global rows evaluated through `encode(tap)`; local constants stay local |
| lifted SOCP, EC/AT/SEP, OBBT, best-bound spatial tree, and root-box cover | Kocuk Sects. 3.8 and 4, Algorithms 1-2 | `matpower_kocuk.py`, `matpower_cycle.py`, `matpower_obbt.py`, `matpower_spatial_bnb.py` | finite valid node LB, AC UB, complete retained frontier |
| leaf dual rows, fixed/complement BNU regions, and scenario CGLP | Luo-Mehrotra Props. 2.1-2.3 | `matpower_cglp.py`, `matpower_luo.py` | fallback construction retains every frontier region; identities/counts and finite numerical certificates pass before insertion |
| all-`y` leaf rows and parametric minimum-slack regions | Luo-Mehrotra node epigraph CGLP plus local mainline Sects. 9.4-9.7 | `matpower_perspective.py`, `matpower_leaf_parametric.py`, `matpower_cglp.py` | artificial rows remain lower bounds; a separate conic dual proves each leaf-local `phi_v(y)<=0` region, positive rows exclude only that leaf, and selected-point closure is audited |
| native SOCP dual-feasible current/core selection and bounded-order inherited-partition re-anchors | Luo-Mehrotra node CGLP plus conic weak/strong duality on the existing Kocuk partition | `matpower_perspective_dual_selection.py`, `matpower_leaf_parametric.py`, `matpower_luo.py`, `matpower_cut_transfer.py`, `matpower_partition_transfer_ablation.py` | source baseline retained; common dual-feasible set certified; at most one pure reference per source partition; hierarchy capped below full block order; case14 order-two pOBBT plus order-three exact re-anchors closes at B1 truth with 19/81 full and 24/81 combined taps, final spatial/AC certificates PASS, and a 24% baseline oracle-reduction lower bound; no hybrid master, AC solve, new spatial branch, or Cartesian generation in a reference round |
| finite-support ambiguity maximization and fixed-probability aggregation | Luo-Mehrotra Prop. 2.4 | `luo_mehrotra_decomposition.py`, `matpower_luo_support.py`, `total_variation.py`, `matpower_luo.py` | feasible probability row from the declared full-L1 set |
| physical UB and exact infeasibility no-good extension | Luo complete-recourse assumption plus the stated extended-value extension | `matpower_acopf.py`, `matpower_luo.py` | AC residual/limit audit; no-good only on global `INFEASIBLE` |
| exact finite outer convergence versus partial-tree anytime scope | Luo-Mehrotra Theorem 2.1 and Remark 2.3; local mainline Sect. 9.10 | `matpower_luo_master.py`, `matpower_luo.py`, `matpower_luo_support.py` | final master re-solve plus physical incumbent; `PASS` only at gap tolerance |

The allowed claim language is therefore precise. The repository implements a
solver-backed Kocuk-Luo-pOBBT decomposition with valid anytime global bounds and
an exact-mode finite outer-convergence theorem. A completed run with a closed
audited LB/UB gap is a numerical global epsilon certificate. A finite-depth or
time-limited tree may support validity and performance claims, but it may not be
called an exact Luo oracle or finite-convergence evidence. The frozen 300-second
G3 campaigns are algorithmic anytime comparisons, not proofs of Theorem 1.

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

## Verified Standard-Case Evidence

The minimal ring theory closure and the factorized standard-case architecture
are separate from publication readiness. The ring closure remains `PASS`, and
the factorized selector, perspective recourse, pOBBT injection, product-simplex
CGLP, Luo master, fixed-tap Kocuk oracle, and selected-tap AC recovery have all
passed their small-case correctness gates. This is correctness/architecture
closure, not evidence that the method scales or wins on runtime.

The authoritative two-PST case5 artifact uses zero-cost three-position PSTs on
cycle branches `(5,2)`. Its selector width `6` versus analytical Cartesian domain `9`
is recorded explicitly, and B2-B5/M report no active Cartesian materialization.
B1 and B3/B4/B5/M all choose `(-1,1)` with AC truth objective
`15004.650508221732`; the B1/B3/B4/B5/M winning-row maximum AC balance
residual is `2.274e-12`; the maximum over all comparator rows is `7.989e-12`
(attained by B0/B2). Every maximum limit violation is zero. B4 takes about
`800.76 s` and M about `889.81 s`; all Luo variants visited `9/9` tap vectors.
B2 chooses `(0,0)` with a `14.54074%` valid LB/AC-UB gap. These runs are
negative runtime evidence: they prove factorized construction and exact
small-case selection for B3/B4/B5/M, but not pruning, speed, or scaling benefit.
Raw and rendered evidence is in
`results/experiments/pglib_case5_pst2_comparators.json/.md`.

The refreshed case14 factorized regression has selector width `7` and an
analytical seven-point domain. B1 and B3/B4/B5/M choose tap `-2` with truth
objective `2177.013687794859`; the B1/B3/B4/B5/M winning-row maximum AC balance
residual is `5.105e-13`; the maximum over all comparator rows is `8.119e-13`
(attained by B2). Every maximum limit violation is zero. B2 chooses `+2` with a
`0.230083%` valid LB/AC-UB gap. Every Luo variant visits `7/7` taps, and M has
no branching oracle, so case14 proves transfer and exactness but no spatial-
branching benefit. Evidence is in
`results/experiments/pglib_case14_comparators.json/.md`.

The budgeted case30 pilot now exists at
`results/experiments/pglib_case30_pst2_comparators_pilot.json/.md`. It is
deliberately `PARTIAL`: the configured `300 s` zero-tap placement solve returned
`TIME_LIMIT_WITH_SOLUTION`, and its physically audited feasible incumbent, not
a global placement truth, ranked cycle branches `0` (`1-2`) and `17` (`12-15`).
The audit records relative gap `0.12360365177220077%`, runtime
`300.00731587409973 s`, balance residual `8.909199090190844e-13`, and zero
limit violation. B0 reuses that solve without an extra model solve at tap
`(0,0)`, with UB/objective `8208.515471225433` and LB `8198.369446346713`.

B2 builds one factorized model with selector width `6` versus analytical domain
`9`, no Cartesian materialization, `24` local copies, `7` anchors, and `56`
pOBBT cuts. Its LB is `6662.150917039288`; selected-tap AC recovery returns the
same feasible UB `8208.515471225433`, but is time-limited, so the row remains
`PARTIAL` at `18.838541%` gap. The reported `(0,0)` is only an incumbent
recovery point, not an optimal-tap assertion. There is no nonzero result and no
exactness claim: strict case30 exactness and B1 remain open. The two budgeted
rows therefore count as negative scale evidence, not case30 closure.

The referenced case30 B5 anytime run is recorded at
`results/experiments/pglib_case30_pst2_comparators_referenced-b5.json/.md`.
It reuses the audited placement artifact, uses the factorized selector without
materializing the nine tap vectors, and evaluates six root-only Kocuk-Luo
oracles. It returns the nonzero feasible incumbent `(1,-1)` with AC UB
`8013.706667091434`, balance residual `5.288e-13`, and zero limit violation.
Relative to the audited zero-tap feasible incumbent `8208.515471225433`, this
is a `2.373253%` feasible-cost improvement. The global LB is
`6658.844322714258`, leaving a `16.906812%` gap at `wall_time_limit`; the
iteration-bound wall check records `1068.422 s` against the requested `900 s`.
The run applies `56` parameterized OBBT cuts and attempts `984` node OBBT
subproblems, of which `12` CLARABEL solves fail numerically. Each failure keeps
the original valid bound rather than accepting an unsafe tightening, and the
row is therefore explicitly `PARTIAL`. This is genuine nonzero-PST anytime
evidence, not tap optimality, case30 exactness, or runtime scalability closure.
It is not an exactness claim.

The external B1 audit now treats every fixed tap vector separately. For each
`t` in the finite audit domain it records a solver-backed AC lower bound
`L_t`, a physically audited feasible upper bound `U_t` when available, solver
status, runtime, and physical residuals. The exhaustive audit certificate is

```text
L_B1 = min_t L_t,
U_B1 = min_t U_t,
gap_B1 = (U_B1 - L_B1) / max(|U_B1|, 1).
```

Let `k` be the tap with the best physically audited incumbent `U_k`, let
`tau_sep >= 0` be the absolute tap-separation tolerance, and define

```text
S_survive = {k} union {t != k : L_t <= U_k + tau_sep}.
```

An epsilon-closed objective value requires complete tap coverage and
`gap_B1 <= epsilon`. A strict unique tap identity separately requires
`S_survive = {k}`, equivalently `L_t > U_k + tau_sep` for every rival tap.
The top-level `truth_tap_vector` and `truth_objective` are populated only when
both certificates hold. Thus a small global objective gap cannot be mislabeled
as a discrete tap-identity proof; conversely, rival-bound dominance can prove
the tap identity before the winner's continuous AC objective interval closes.

The next refinement uses solver termination targets without changing this
mathematical model. For a rival tap, the counterexample set is

```text
F_t(U_k + delta) = {x in F_t : cost_t(x) <= U_k + delta},
delta > tau_sep.
```

Define the fixed-tap extended-value optimum as
`z_t = inf {cost_t(x) : x in F_t}`, with `inf(empty) = +infinity`.
Gurobi may apply the same threshold as an objective `Cutoff` or add the convex
objective-ceiling row explicitly. A global infeasibility proof for
`F_t(U_k + delta)` certifies that no AC-feasible point exists at or below the
ceiling and hence `z_t > U_k + delta`. This certificate intentionally does not
distinguish an infeasible original fixed-tap problem from a feasible one whose
optimum exceeds the ceiling; either case rigorously eliminates the rival tap.
On any nonfinal no-incumbent exit, the restricted model's `ObjBound` is capped
at the objective ceiling before it is reused as an original-problem lower
bound: above-ceiling bounds on an empty restricted set must not overstate the
unknown unrestricted optimum. For the winner, `BestBdStop` targets the declared
objective gap.
`MIPFocus=3` and `OBBT=3` are optional bound-search settings, not additional
constraints or a physical patch. A `USER_OBJ_LIMIT` row is accepted as domain
coverage only when the requested bound target caused the exit and the returned
`ObjBound` is finite. A requested `CUTOFF` exit likewise certifies only that no
solution beats the predeclared cutoff. An `OBJECTIVE_CEILING_SET_INFEASIBLE`
exit records the ceiling as a valid lower bound on the fixed-tap extended-value
optimum, without asserting that the unconstrained fixed-tap AC set is feasible.
None of these exits is treated as a feasible AC incumbent without a separately
audited solution.

The first budgeted case30 B1 sweep is stored at
`results/experiments/pglib_case30_pst2_comparators_referenced-b1-60s.json/.md`.
All nine tap vectors return physically valid `TIME_LIMIT_WITH_SOLUTION` rows.
The best feasible candidate is `(1,-1)` with UB `8013.706667091434`; the global
LB is `7997.908006444755`, leaving `0.197145%` gap against the declared `0.1%`
tolerance. Therefore top-level truth remains null and the artifact is
`PARTIAL`. The six tap vectors whose first tap is `-1` or `0` have lower bounds
above the best UB and are rigorously excluded. Only `(1,-1)`, `(1,0)`, and
`(1,1)` remain for longer targeted refinement.

The first targeted refinement is stored at
`results/experiments/pglib_case30_pst2_truth_refinement_300s.json/.md`. It
reuses the six parent lower bounds and reruns only the three `(+1,*)` taps for
`300 s` each. Candidate `(1,-1)` remains best with the same AC UB, while its
LB improves to `8003.141655940064`; the combined full-domain gap becomes
`0.131837%`. The objective-value certificate remains above the `0.1%`
threshold. The strict identity survivor set is still
`{(1,-1),(1,0),(1,1)}` because the two rival LBs remain below the best UB;
the winner dominance margin is `-9.262335708112914`. Truth therefore remains
null. More bus-count scaling is premature: the immediate numerical work is to
raise both rival bounds above the best UB and close the winner's own objective
gap, not merely reduce the aggregate gap by `0.031837` percentage points.

The Scheme-A refinement now admits a second rigorous bound source from the
fixed-tap Kocuk relaxation. Every Kocuk node is a convex conic relaxation of
the same fixed-tap AC problem. When Gurobi terminates that node as `OPTIMAL`,
the implementation records the native solver `ObjBound`, not the conic primal
objective and not an approximately reconstructed CLARABEL dual. For a spatial
leaf partition `L_t`, the fixed-tap bound is

```text
L_t^K = min {ObjBound_l : l in L_t},
```

where a Gurobi-proven infeasible leaf contributes `+infinity`. The bound is
eligible for the truth audit only when the leaf boxes exactly cover the root
box and every leaf is either Gurobi `OPTIMAL` with a finite native bound or
Gurobi `INFEASIBLE`. Independent valid evidence is aggregated by

```text
L_t = max(L_t^AC, L_t^K),    U_t = min(U_t^AC feasible incumbents).
```

This aggregation changes neither the physical model nor the cost-free PST
decision. It only replaces weaker fixed-tap lower bounds with stronger
solver-backed ones. The case30 Scheme-A runner uses root cut-loop bounds for
`(1,-1)` and `(1,1)`, and a seven-node spatial partition for the harder rival
`(1,0)`. On this strict truth path, SEP(S) coefficients are zero-cleaned,
diagonally shifted, and eigenvalue-checked before attachment. Approximate
CLARABEL-derived SEP(M) and discretized SEP(M) rows are disabled because their
Farkas multipliers are not yet independently certified; they remain available
to non-truth algorithmic ablations only. Box coverage is checked in normalized
root coordinates, so a tiny absolute root volume cannot make an empty or
incomplete leaf set pass.

The committed closure artifact is
`results/experiments/pglib_case30_pst2_truth_closure_scheme-a.json/.md` on
baseline `74ea3b3a1e0f26299353f50b8eddab324f322c0d`. It reports `PASS`, unique
cost-free tap `(1,-1)`, AC UB `8013.706667091434`, global LB
`8013.465954414474`, and gap `0.003003762016%` against the declared `0.1%`
threshold. The strict rival dominance margin is `1.267126572830`; both complete
domain coverage and unique tap identity are true. This closes case30 B1 tap
truth, but it does not by itself close the B0-B5-M performance matrix or
publication-scale evidence.

The publication matrix can consume this committed certificate through
`--truth-reference-artifact`. The loader recomputes the B1 audit from all nine
tap rows, requires exact network/PST/domain/tap-step identity, verifies the
zero tap-cost convention and strict Scheme-A/Kocuk provenance, and records the
artifact SHA-256 in the run configuration. The B1 comparator retains the
historical nine-tap oracle count and certification runtime, but it does not
rerun the nine AC models. Live B1 time-limit or gap-tolerance overrides are
rejected rather than silently ignored; audit embedding remains an explicit
recorded option. This is an experiment-reuse mechanism only: B3, B4, B5, and M
still execute their own factorized master, AC/SOCP recourse, dual-row/CGLP
aggregation, pOBBT, and spatial-node paths.

The first equal-requested-budget case30 ablation is stored at
`results/experiments/pglib_case30_pst2_comparators_referenced-b345m-300s.json/.md`.
Each active method receives a `300 s` outer request, `60 s` AC-oracle limit,
and at most seven spatial nodes. B5 and M both reach the certified nonzero tap
`(1,-1)` after two of nine tap vectors; B3 visits five vectors and returns
`(1,0)`, while B4 completes one seven-node oracle and remains at `(0,0)`.
At this horizon B5 and M have the same LB `6345.415166779451` and gap
`20.817976%`; M's child spatial nodes do not yet improve the master bound.
The run also exposes a budget-control defect: an active Kocuk/OBBT oracle is
not interrupted by the outer gate, so requested `300 s` rows take `1032.434 s`
for B4 and `1324.216 s` for M. Fair repeated timing and larger-scale runs
therefore require residual wall-budget propagation into the conic/OBBT oracle,
not merely more cases under the current soft outer stop.

That defect is now repaired in the implementation. The residual outer budget
is propagated through fixed-tap AC recovery, Kocuk node solves, cut-loop
resolves, OBBT targets, and spatial child nodes. A call that starts after the
deadline is represented as unsolved (`+inf` UB, `-inf` LB, no dual row), while
an in-flight solver call receives only the remaining solver time. Cut-loop and
spatial updates are transactional: a time-limited candidate cut is not
committed, and an incomplete child split retains its last certified parent box.
Consequently the terminal leaves still form the exact root-box partition, and
only leaves with complete coverage and finite audited dual rows may enter the
Luo-Mehrotra CGLP. Exact infeasibility remains a valid pruning certificate.

The focused case30 budget checks are stored at
`results/experiments/pglib_case30_pst2_comparators_budgeted-b4-60s.json/.md`
and
`results/experiments/pglib_case30_pst2_comparators_budgeted-m-60s.json/.md`.
With a `60 s` outer request, B4 terminates at `60.820 s` and M at `60.077 s`;
both report `wall_time_limit`, preserve one certified root leaf, install one
dual-backed main-loop CGLP cut, and remain honestly `PARTIAL`. The small excess
is solver-call/bookkeeping overhead rather than another unbounded OBBT solve.
These checks validate budget control, not comparative performance. The
equal-budget `300 s` B3/B4/B5/M matrix was therefore rerun before drawing any
scaling conclusion.

That corrected case30 ablation is now recorded in four independently flushed
artifacts:

```text
Method  tap       LB             AC UB          gap (%)    wall (s)
B3      (1,0)     0.000000       8014.989013    100.000000  300.049
B4      (0,0)     0.000000       8208.515471    100.000000  300.469
B5      (1,-1)    6345.415167    8013.706667     20.817976  300.156
M       (1,-1)    6345.415167    8013.706667     20.817976  300.992
```

The paths are
`results/experiments/pglib_case30_pst2_comparators_corrected-b3-300s.json/.md`,
`results/experiments/pglib_case30_pst2_comparators_corrected-b4-300s.json/.md`,
`results/experiments/pglib_case30_pst2_comparators_corrected-b5-300s.json/.md`,
and
`results/experiments/pglib_case30_pst2_comparators_corrected-m-300s.json/.md`.
All four rows terminate honestly as
`PARTIAL / wall_time_limit`. B3 evaluates five selected taps. B4 installs one
valid main-loop CGLP cut and records two oracle calls, including one branching
oracle; its final strict and integrated statuses are `PARTIAL`. B5 and M each
evaluate two taps, find the strictly certified zero-cost truth tap `(1,-1)`,
and return identical LB, UB, and gap. M creates no child node within this
budget, so it provides no spatial-bound or runtime benefit over root-only B5
on case30. This is the main algorithmic result of the corrected ablation, not
a closure claim.

The first controlled scaling layer keeps the same case30 network and expands
the first-stage design to four zero-cost PSTs on cycle branches
`(0,17,26,4)`, with endpoints `(1-2,12-15,10-21,2-5)`. The three-tap local
domains define `3^4 = 81` joint designs, while the factorized master uses only
`12` selector binaries. The immutable placement/B0+B2 pilot is
`results/experiments/pglib_case30_pst4_comparators_scale-pst4-pilot-300s.json/.md`;
the fully accounted B2 timing row is
`results/experiments/pglib_case30_pst4_comparators_scale-pst4-b2-accounted-300s.json/.md`;
the equal-budget strengthened rows are
`results/experiments/pglib_case30_pst4_comparators_scale-pst4-b5-300s.json/.md`
and
`results/experiments/pglib_case30_pst4_comparators_scale-pst4-m-300s.json/.md`.

```text
Method  tap            LB             AC UB          gap (%)   wall (s)
B0      (0,0,0,0)      8198.122237    8208.515471      0.126615  300.007
B2      (0,0,1,1)      6662.157818    8185.821276     18.613446  406.389
B5      (-1,-1,-1,-1)  5644.676130    8433.759603     33.070464  300.304
M       (-1,-1,-1,-1)  5625.416540    8433.759603     33.298828  301.007
```

B2 uses `48` local PST copies, `13` additive anchors, and `208` parameterized
OBBT rows; it finds a physically feasible nonzero design that improves the
zero-tap AC objective, but its `18.61%` gap is not an optimality certificate.
Its method wall includes about `105 s` of pOBBT preprocessing before the direct
MISOCP/AC path; the old pilot row is placement provenance, not the corrected
performance timing.
B5 completes two root-only master iterations. M spends the same horizon on one
three-node branching oracle, completes only one master iteration, and returns
a lower LB and larger gap than B5. Thus spatial branching is genuinely active
at four PSTs, but its opportunity cost dominates its bound benefit in this
configuration. No four-PST truth audit exists, so all non-B0 scaling claims are
strictly anytime `PARTIAL` evidence.

The next layer expands the same protocol to six zero-cost PSTs on cycle
branches `(0,17,26,4,3,1)`. The first stage has `18` selector binaries for
`3^6 = 729` joint designs, `72` local copies, and `19` additive anchors. Its
placement pilot is
`results/experiments/pglib_case30_pst6_comparators_scale-pst6-pilot-300s.json/.md`.
The fully accounted direct row and outer-budget Luo rows are
`results/experiments/pglib_case30_pst6_comparators_scale-pst6-b2-accounted-300s.json/.md`,
`results/experiments/pglib_case30_pst6_comparators_scale-pst6-b5-300s.json/.md`,
and
`results/experiments/pglib_case30_pst6_comparators_scale-pst6-m-300s.json/.md`.

```text
Method  tap                   LB             AC UB          gap (%)   wall (s)
B2      (-1,-1,-1,1,1,0)      6662.139846    8579.329185     22.346611  539.840
B5      (-1,-1,-1,-1,-1,1)    5139.527255    8433.759603     39.060069  300.125
M       (-1,-1,-1,-1,-1,1)    5139.527255    8433.759603     39.060069  301.085
```

Of `456` requested pOBBT auxiliaries, `455` produce certified rows and one
CLARABEL solve fails; all three artifacts expose that `455+1` ledger. B2's
total wall includes roughly `237.6 s` of pOBBT preprocessing plus its direct
MISOCP/AC work. Under the strict `300 s` Luo outer budget, B5 and M each have
time for only one root oracle and one master cut; M never reaches a child node,
so both return identical bounds. Their strict Luo status is `PASS`, while the
integrated status and overall row remain `PARTIAL`. None of the six-PST rows
has an exhaustive truth audit, and none improves the zero-tap AC incumbent;
the result identifies preprocessing amortization as the active scaling
bottleneck rather than establishing solution-quality benefit.

### Case57 strict spatial scaling result

The next immutable PGLib layer uses `pglib_opf_case57_ieee` from v23.07
(SHA-256 `aa3b48f7cbaade2afd69cb3790ef72be981db8494dcef9277bee460f754bdb22`).
It has 57 buses, 80 branches, cycle rank 24, and four zero-cost PSTs on cycle
branches `(7,6,10,8)`. Thirteen local taps give 52 one-hot binaries and an
analytical Cartesian domain of `13^4 = 28,561`; the active path does not
materialize those products. The placement/B0 input is the physically audited
60-second feasible-incumbent pilot, not a global placement or tap truth.

The case57 run exposed and repaired four strict Kocuk implementation issues.
For a cycle `C`, all rows and columns outside its real/imaginary bus indices are
zero in the SEP(S) dual matrix. Therefore

```math
M_C(\alpha)\succeq0
\iff
M_C(\alpha)[I_C,I_C]\succeq0,
\qquad |I_C|=2|C|.
```

The solver now enforces that exact active principal block and reuses a DPP
parameterized, solver-backed SDP separation workspace across cut rounds. The
spatial tree stops only on the global bound criterion, time, or node budget;
the arctangent residual selects the Kocuk branch line but is not an additional
optimality stopping test. Every child inherits its parent's SEP(M), SEP(M_D),
and SEP(S) rows, performs local OBBT only on the parent line's one-hop electrical
neighborhood, and generates new cycle cuts only on cycles containing the parent
line. Node time is divided as 25% for optional OBBT strengthening and 75% for
node solves, separation, and branching. Every completed OBBT bound remains
solver certified; an expired strengthening batch cannot invalidate the node.

The formal 300-second M artifact is
`results/experiments/pglib_case57_pst4_comparators_scale-pst4-tap13-m-strict-inherit-local-budget25-rho25-300s.json/.md`.
It selects nonzero cost-free tap `(6,6,-6,6)`, returns AC UB
`37809.84772860147`, LB `36394.42865112216`, gap `3.743519645%`, AC balance
residual `5.566e-11`, and zero limit violation. The active Luo loop contains
one six-node branching oracle, two terminal leaves for its accepted partial
tree, and one solver-backed main-loop CGLP row. A second root-only oracle starts
but does not complete before the wall limit, so strict Luo, integrated status,
and the overall artifact remain `PARTIAL`; this is not a global tap-optimality
claim. Earlier root-only B5/M rows attain the same lower bound and gap, while
B3 finds a better feasible UB `37582.43998483023`. Thus case57 closes the
larger-network spatial-tree execution gap but still supplies negative G3
algorithmic-benefit evidence.

The same-code, same-placement 300-second ablation is now complete for B4, B5,
and M. B4 creates one seven-node spatial oracle but, without pOBBT, evaluates
only zero tap and retains LB zero. Root-only B5 completes two master/oracle
iterations and selects `(5,6,-6,6)` with UB `37784.65314549362`, LB
`36394.61658012074`, and gap `3.678839025%`. It is better than M by
`25.194583108` in UB, `0.187928999` in LB, and `0.064681` percentage points in
gap. Reducing B5's pOBBT share from `0.25` to `0.15` cuts retained pOBBT rows
from 56 to 32 but leaves the tap, two iterations, UB, LB, and gap exactly
unchanged. Budget-share tuning therefore stops here: the active case57
bottleneck is root SOCP/AC and master throughput, not pOBBT preprocessing.

The controlled B2 row separates `75 s` pOBBT, `165 s` MISOCP, and `60 s` AC
limits. Its measured combined wall is `222.974 s`; it selects cost-free nonzero
tap `(6,6,-3,-6)`, returns physical AC UB `37722.37543428651`, solver-backed
LB `37529.66195088319`, gap `0.510873139%`, AC residual `5.543e-11`, and zero
limit violation. That historical artifact was labeled `PARTIAL` under the
former conservative accounting because pOBBT expired after retaining 66 valid
cuts, not because the direct MISOCP or physical audit failed. Under the current
validity-based policy, that optional expiry remains visible but does not alone
downgrade a complete row. B2 is
strictly better than both B5 and M in UB, LB, gap, and wall time on this case.
An earlier diagnostic applied the same nominal `225 s` limit independently to
MISOCP and AC and consumed `422.434 s`; it is retained as an overshoot pilot and
is ineligible for the fixed-budget table. Thus the 13-position case57 row gives
negative decomposition and negative spatial-branching benefit under its fixed
budget. It remains a boundary row, not the final three-level publication result
below.

The later publication case keeps the same case57 network and cycle branches but
uses the standard three-level domain `{-1,0,1}^4`, four one-degree zero-cost
PSTs, and declared outer epsilon `0.01`. The factorized M path does not
materialize the 81-vector Cartesian product. It selects nonzero `(0,1,1,1)`
with solver-backed LB/AC-feasible UB
`37390.91356012621 / 37600.52411290724`, relative gap `0.557467%`, and
termination `gap_tolerance`. Only two distinct full-oracle taps are evaluated;
one additional integer reference gives `3/81 = 3.7037%` combined access.

This row is a complete requested-epsilon M certificate: strict Luo and
integrated Kocuk-Luo are `PASS`, the final independent spatial certificate
branches and closes in three nodes, missing dual leaves and leaf-parametric
failures are zero, and selected-tap AC balance/limit metrics are
`5.565e-11 / 0`. Ordinary OBBT uses the frozen reused Gurobi model; Kocuk
nodes, leaf duals, CGLP, and Luo aggregation remain on Clarabel. The benchmark
wrapper itself remains `PARTIAL` only because this M-only artifact contains no
B1 truth row; that wrapper status is not used to erase the internal M PASS.

An independent one-hot voltage-disaggregation nonconvex MIQCP starts from the
prior B3 candidate, not the M output. It returns nonzero `(-1,0,0,0)`,
LB/UB `37395.996618253084 / 37582.43998483017`, and relative gap
`0.496092%`, with physical AC residual `5.560e-11` and zero violation. Its tap
differs from M's tap. The two solver-backed intervals overlap and the feasible
objectives differ by `0.04812%`; therefore the permitted claim is additional-
network requested-epsilon objective closure, not exact tap identity or a
unique optimum.

The matched pure-transfer ablation holds every physical, numerical, and solver
ownership choice fixed and changes only the inherited-partition transfer mode.
All four rows select `(0,1,1,1)`, return LB/AC UB
`37390.91356012621 / 37600.52411290724`, close at `0.557467%`, and pass strict
Luo, integrated Kocuk-Luo, the final spatial certificate, and original-AC
checks. Their complete-oracle/combined-touch/wall triples are:

```text
baseline:   3 / 3 /  914.071 s
Pareto:     2 / 3 /  837.109 s
fractional: 3 / 3 / 1015.458 s
full:       2 / 3 /  845.919 s
```

Family isolation is exact. Baseline has no transferred partition rows;
Pareto-only has one inherited baseline and two native current/core Pareto rows;
fractional-only has two inherited baselines and 175 exact fractional rows; full
has one baseline, two Pareto, and 175 fractional rows. Thus case57 credits
native Pareto transfer with replacing one of three expensive full AC/Kocuk
oracles, a `33.333%` reduction. It does not reduce the three combined distinct
tap touches. Case14 supplies the complementary result: fractional-only closes
in 19 full oracles while Pareto remains open after 24. The implemented full
method therefore retains both pure dual families without a hybrid master and
without claiming either family universally dominates.

### Case57 three-scenario one-degree theory-closure result

The same factorized case57 selector is coupled to three second-stage recourse
blocks with load multipliers `(0.98,1.00,1.02)`, nominal probabilities
`(0.25,0.50,0.25)`, and a full-L1 total-variation radius of `0.1`. The four
PSTs remain on cycle branches `(7,6,10,8)`, have zero first-stage cost, and use
the one-degree three-level domain `{-1,0,1}^4`. A two-candidate original-AC
screen established zero-tap feasibility and authorized computation, but its
tap, objectives, bounds, and AC points were firewalled from M.

The frozen 3,600-second run is an informative `PARTIAL` boundary: it produces
valid LB `37506.445597784`, strict Luo `PASS`, 55 spatial nodes, 198 CGLP rows,
and 25,967 leaf-dual rows, but no all-scenario AC incumbent under the 60-second
recovery cap. The isolated recovery changes only the AC cap to `300 s` and the
outer wall to `7200 s`. It closes in `2157.915 s` at nonzero tap
`(0,1,1,-1)`, with solver-backed LB/AC-feasible robust UB
`37460.154498136 / 37682.229531378` and relative gap `0.589336%`. Strict Luo,
integrated Kocuk--Luo, all original-AC checks, and the final nine-node covering
certificate with three branching oracles pass. Missing dual leaves and leaf
failures are zero. M evaluates one complete tap vector and no distinct pure
reference, hence combined access is `1/81 = 1.2346%`; neither Cartesian truth
nor Cartesian materialization is used.

The independent shared-selector B2 comparator uses one factorized
direct-disjunction MISOCP, 12 binaries, reused pOBBT, and Gurobi's solver-backed
MIQCP outer-approximation mode. It selects `(0,-1,-1,1)` and returns LB/physical
AC UB `37617.225759567 / 37678.118897885`, a `0.161614%` interval. Its AC
residual is `5.5735e-11` and limit violation is zero. The B2 and M certified
intervals overlap and their feasible robust objectives differ by `0.01091%`,
but their taps differ. B2 remains `PARTIAL` under the strict comparator label
because not every scenario recovery returned the required exact `OPTIMAL`
status. Thus the closed claim is M's requested-epsilon solver-backed
Kocuk--Luo chain plus an independent requested-epsilon physical comparator
interval, not B1 truth, strict B2 closure, exact tap identity, or uniqueness.

This entire one-degree case57 layer is frozen as
`ONE_DEGREE_TAP_THEORY_CLOSURE_ONLY`. It demonstrates the mathematical
connection and nonenumerative execution, but it is not physically
representative far-tap PST evidence. The physical correction is deliberately
outside this stage: a separate task must use 13 positions, `2.5` degrees per
step, range `[-15,15]` degrees, a preregistered zero-feasible load/congestion
stress, a materially superior far tap whose benefit exceeds the certified
gap, and strict Luo, integrated Kocuk--Luo, AC, and nonenumeration certificates
all marked `PASS`.

That single-scenario scale crossover has now been executed on official PGLib
v23.07 `case118` (118 buses, 186 branches, cycle rank 69, source SHA-256
`b1af0833849040c04babc3700631cff0d9afa66b79c5d3e13ae79bdf516cec78`).
The audited zero-tap placement pilot fixes four cost-free PSTs on cycle branches
`(105,162,104,154)` with the same 13-position domains and 52 factorized
binaries. Under the controlled `75/165/60 s` pOBBT/MISOCP/AC budget, B2 selects
nonzero `(-6,4,-6,-3)` and returns physical UB `96744.3174271635`, LB
`96346.42854298954`, gap `0.411278817%`, AC residual `1.335e-11`, and zero
limit violation in `230.859 s`. B5 and M each exhaust the 300-second outer
budget in their first root-only oracle at `(-6,6,6,-6)`, with UB
`98376.81093785404`, LB `94596.97276545968`, and gap `3.842204414%`; neither
produces a CGLP row or a spatial child. B4, without pOBBT, reaches a five-node
branching oracle but evaluates only zero tap and retains LB zero. Thus removing
pOBBT restores tree throughput but destroys useful global first-stage bounds,
while retaining it leaves too little root-oracle throughput. The predeclared
single-scenario bus-scale crossover is rejected, not merely inconclusive.

This result changes the next main experiment. Bus count alone cannot create a
decomposition advantage when there is only one recourse block. Further
case57/case118 share tuning is stopped. The next decisive gate is the actual
two-stage setting: common-random-number multi-scenario recourse and TV-DRO,
with the same shared zero-cost first-stage PST selector, solver-backed
scenario-local Kocuk oracles, Luo aggregation, and a fair shared-selector
direct comparator.

## Controlled Case30 Factorized Kocuk-Luo Closure

The committed artifact
`results/experiments/pglib_case30_pst2_comparators_complete-recourse-2f0d43b-b1-m-core2-1200s.json/.md`
is the first non-ring PGLib gate in which the full factorized path is marked
`PASS` against an independent B1 reference. The immutable case is PGLib v23.07
case30 with two cost-free PSTs on cycle branches `(0,17)` and local tap domains
`(-1,0,1)`. B1 certifies the nonzero truth tap `(1,-1)` at
`8013.706667091434`. M selects the same tap at `8013.706667091443`, with LB
`8013.705698956972`, gap `1.2081e-5%`, AC balance residual `7.584e-13`, and
zero limit violation.

The M row has strict Luo and integrated Kocuk-Luo status `PASS`. It executes
nine factorized master iterations, seven branching oracles, 39 spatial nodes,
and a complete 24-leaf frontier with zero missing dual leaves. Fourteen CGLP
cuts enter the master, including five full-leaf parametric cuts. All 56 global
pOBBT rows are retained; all ten required minimum-slack feasibility regions and
both optional hard-recourse strengthenings pass. Required leaf recourse,
certificate, feasibility, timeout, and worker failure counts are zero. The M
active path neither imports exhaustive truth nor materializes the Cartesian tap
product.

On this nine-point instance the factorized master eventually selects all nine
pure points. This is finite master-driven decomposition, not upfront Cartesian
enumeration, but it is also not evidence that the visit count scales
sub-enumeratively. The gate establishes controlled correctness and exactness;
it does not establish runtime superiority or publication-scale scalability.

## Four-Scenario Case5 Kocuk-Luo/AC Truth Gate

The separate-seed four-scenario case5 diagnostic uses two zero-cost PSTs on
cycle branches `(5,2)`, tap domains `(-1,0,1)^2`, and scenario fingerprint
`48ff05b8...0bfd`. The factorized M path is solver-backed and does not import
truth or materialize the Cartesian tap product. It terminates with strict Luo
and integrated Kocuk-Luo status `PASS`, selects nonzero tap `(-1,1)`, and
closes LB/UB to `13643.099322091191 / 13643.09936588606`, a relative gap of
`3.21004e-9`.

The run executes nine master iterations, 36 branching scenario oracles, 240
spatial nodes, and a complete 140-leaf frontier. It installs 14 CGLP cuts,
including five all-leaf parametric master cuts, and retains 224 pOBBT rows.
All required leaf recourse, certificate, time, feasibility, missing-dual, and
worker failure counts are zero. One hard all-`y` solve fails and is explicitly
recorded as optional strengthening; the audited complete-recourse fallback
keeps the required row valid and the strict status closed.

An independent robust B1 audit solves all `9 x 4 = 36` fixed-tap AC recourse
models. It reports complete coverage, a closed objective gap, and the unique
truth tap `(-1,1)` with objective `13643.09936588606`; the winner dominance
margin is `270.66960913896037`. Thus the decomposition AC upper bound equals
the independent truth objective on the identical scenario fingerprint. The M
artifact remains labeled
`DIAGNOSTIC_REPRODUCTION_NOT_PUBLICATION_EVIDENCE`: this closes the strict
multi-scenario correctness gate, not the preregistered G4 held-out DRO-benefit
gate.

## Case30 Congestion-Stress Physical Screen

The original case30 `1 degree` spatial-load protocol did not change the
physical AC-optimal tap over radii `(0,0.05,0.1,0.2)`, so its formal G4 run
remains blocked. A bounded pilot now tests a different, explicitly post-hoc
stress configuration before any Kocuk-Luo training: the same zero-cost PSTs
remain on cycle branches `(0,17)` with the same three local positions, while
their physical step is `1.75 degrees`. Four distinct power-factor-preserving
load profiles stay in `[0.8,1.2]` and preserve total active load exactly. They
were selected by a DC pre-screen and are not formal TEST data.

The resumable fixed-tap AC screen covers all `4 x 9 = 36` physical combinations
using 37 calls: 35 rows passed in the first 10-second wave, one unresolved row
was retried alone for 30 seconds, and all final rows have balance and limit
residuals at most `1e-6`. Scenario-wise incumbent winners include both `(1,0)`
and `(1,-1)`. Under the full-L1 TV convention, the incumbent matrix selects
`(1,-1)` at radii `0`, `0.05`, and `0.1`, then `(1,0)` at radius `0.2`; the
four runner-up margins are approximately `0.0316`, `0.0207`, `0.00986`, and
`0.0119`, all above the predeclared `0.005` screen threshold.

This artifact is deliberately `PARTIAL`: the nonconvex AC global gaps are not
closed, tap identity is not certified, the profile selection is a pilot, and
the formal G4 plan still uses `1 degree`. It authorizes only two solver-backed
Kocuk-Luo training pilots on the identical four profiles, first `rho=0` and
then `rho=0.2` if the first closes. Formal protocol replacement, independent
splits, and held-out benefit remain downstream gates.

The first `rho=0` M execution closed its factorized Luo master/recourse gap but
not the integrated certificate gate. It selected `(1,-1)`, matching the AC
screen, with LB/UB `7876.762877675805 / 7876.764081973764` and relative gap
`1.52892e-7`. Strict Luo is `PASS`; all required recourse, feasibility,
missing-dual, timeout, and worker failure counts are zero. The main loop used
nine master-selected points, 186 spatial nodes, 11 CGLP cuts, and 666 pOBBT
rows. Because the 1800-second outer budget was also the main-loop deadline, the
post-loop four-scenario certificate received only about six seconds and solved
one root node per scenario. Its status, the integrated status, and the artifact
therefore remain `PARTIAL`.

The controlled second run used the same model, scenarios, tap domain, zero
cost, initial point, workers, and all algorithmic tolerances. Its only change
was the scheduler above. A phase-timing audit rejected a preliminary
300-second reserve before execution: the fixed `0.35` leaf-parametric share
would leave only 195 seconds for a spatial phase whose same-incumbent
measurements require about 240 seconds for three nodes and at most 312 seconds
for seven nodes. The executed schedule was therefore `T=2300 s` and
`kappa=500/2300`, retaining an 1800-second main budget. The four certificate
oracles each solved three nodes and one branch with full coverage in about 142
seconds total, so the branching certificate and integrated Kocuk-Luo status
are both `PASS`.

That run still remains `PARTIAL` overall because runtime variance moved the
missing budget to the main loop. Its first eight factorized points equal the
closed run's first eight points, but the final `(1,0)` oracle received only
`11.13 s`, followed by a `4.54 s` repeated-point oracle. The resulting LB/UB
are `7874.705822322671 / 7876.764081973764`, relative gap `2.61308e-4`, above
the unchanged `1e-4` tolerance. In the earlier closed-gap run, the identical
final point used `19.93 s` and raised the LB to `7876.762877675805`.

The decisive rerun changed only the main scheduling buffer: `T=2450 s`,
`D_main-t_0=1950 s`, and the same 500-second certificate reserve. It closes all
required gates in one execution. The nine master-selected points are distinct,
the final `(1,0)` batch receives `19.19 s`, and the solver selects the AC-screen
tap `(1,-1)`. LB/UB are `7876.762416894293 / 7876.764081973764`, relative gap
`2.11391e-7`, with `termination_reason=gap_tolerance`. Strict Luo, the four
three-node Kocuk branching certificates, integrated Kocuk-Luo, and the
algorithm row all report `PASS`; all required failure, missing-dual, and worker
counts are zero. The artifact's top-level publication status remains
`PARTIAL_NOT_FORMAL_G4` because the post-hoc pilot scenarios are not formal or
held-out evidence. This one-run closure authorizes the identical `rho=0.2`
solver-backed pilot, not a formal G4 claim.

The first authorized `rho=0.2` run is negative and remains `PARTIAL`. Its
strict Luo, integrated Kocuk-Luo, and four three-node incumbent certificates
pass, but the 1950-second main phase stops at LB/UB
`6676.502920190882 / 7879.647119755778`, gap `15.2690%`, with incumbent
`(1,-1)` rather than the screen candidate `(1,0)`. The trace isolates a cut
construction gap at visited tap `(0,1)`: all four raw spatial frontiers are
complete, and their reconstructed selected-point CGLPs lie only
`1.01e-5-2.30e-5` below the scenario lower bounds with zero multiplier
residual. The preferred leaf-parametric CGLPs for two scenarios instead fall to
about `6663/6682` because full-product complete-recourse rows from
incumbent-infeasible leaves do not close the selected spatial bound. The
existing audit correctly rejects those rows, but the pre-fix implementation
then discards the entire refinement instead of using the complete raw frontier.

The strict fallback rule above repairs exactly that handoff. The next bounded
rerun uses a 2100-second main phase plus the already validated 500-second final
certificate reserve. The extra 150 seconds also gives the visited `(1,0)`
oracle more than its prior 16-second no-incumbent limit, so the solver can test
the predicted `0.0119125` robust policy switch physically. No scenario, radius,
tap, cost, cut tolerance, node limit, or AC model changes.

That rerun verifies the fallback but is still `PARTIAL`. Five fallback master
cuts use 14 raw scenario views with maximum CGLP residual `1.3215e-9`; the
`(0,1)` master value rises from about `6676.50` to `8227.31`, and the global gap
falls from `15.2690%` to `0.358061%`. The remaining master minimum is precisely
`(1,0)`. Runtime variation again leaves its first batch only `10.95 s`, with no
AC incumbent; an additional near-deadline batch produces no cut and accounts
for the reported one leaf solver failure, one leaf timeout, and four missing
leaves. Hence strict/integrated status and the pilot gate correctly remain
`PARTIAL` despite the valid fallback cuts and a passing final certificate.

No larger total budget is required for the last bounded pilot attempt. Across
three completed four-scenario certificate batches, total certificate time is
`140.2-162.8 s`; the maximum observed spatial portion is `157.8 s` and the
maximum leaf portion is `5.3 s`. Within the unchanged `T=2600 s`, reserving
`300 s` still supplies 195 seconds to the spatial phase and 105 seconds to leaf
construction, while increasing `D_main-t_0` from 2100 to 2300 seconds. This
budget rebalance is expected to move `(1,0)` from an 11-second failed recovery
to roughly 210 seconds without changing any mathematical or physical setting.

The first executed `2300+300 s` attempt is retained as a contended
`PARTIAL` policy row, not as the intended clean budget test. The solver itself
closes its declared epsilon problem: algorithm, strict Luo, integrated
Kocuk-Luo, and the four three-node incumbent certificates are `PASS`; LB/UB are
`7879.270247198604 / 7879.647119755778`, relative gap `4.78286e-5`, all required
failure and missing-dual counts are zero, and the final factorized master selects
`(1,0)`. However, the physical incumbent remains `(1,-1)`. The `(1,0)` batch
receives only `12.81 s`, spends about `10.7 s` in each Kocuk root, and returns no
AC upper bound in any scenario. Hence an objective epsilon of `1e-4` is not an
exact tap-identity certificate when the AC-screen margin is only `0.0119125`.

This run was externally contended rather than a clean test of the rebalance. A
separate heavy process started after launch and overlapped the first 25 minutes;
the four scenario workers visibly fell from about one CPU core each to roughly
one fifth of a core. The first two batch walls rose from the prior clean
`348.81+515.49 s` baseline to `503.47+602.29 s`, consuming about `241.46 s`
extra, more than the 200 seconds moved into the main phase. One identical clean
rerun is therefore a controlled repeat of the predeclared configuration, not a
larger budget, parameter sweep, or model change. It is admissible only with no
competing heavy process; renewed contention aborts the attempt rather than
creating another ambiguous wall-time row.

Two subsequent resource-stable static splits, `2300+300 s` and `2400+200 s`,
both reduce the robust relative gap to about `1.7e-6` and leave the final master
at `(1,0)`, but still end with the `(1,-1)` incumbent because the terminal AC
batches receive only `20.44 s` and `35.43 s`. Their certificates then consume
only `118.92 s` and `92.58 s`, leaving substantial outer time unused. This is
the empirical boundary motivating the bounded final-master AC recovery defined
above; further static reserve tuning is not part of the algorithm.

The solver-backed rerun with that recovery closes the robust training pilot.
The ninth master point is `(1,0)` and initially has four complete Kocuk lower
rows but no AC incumbent after an `18.32 s` batch. The bounded direct recovery
uses `8.65 s` wall, returns four physically feasible upper rows with maximum
balance residual `1.106e-12` and zero limit violation, and exactly reproduces
the independent screen vector and robust objective `7879.635207298779`. The
incumbent therefore becomes the nonzero cost-free tap `(1,0)`.

The post-recovery certificate is attached to that updated tap: all four
scenarios solve three spatial nodes with at least one branch and complete box
coverage, and the aggregated leaf-parametric certificate cut names selected tap
`(1,0)`, has eight multiplier certificates, 4,151 raw dual rows, zero missing
rows, and maximum residual `5.8571e-10`. Final LB/UB are
`7879.632714869898 / 7879.635207298779`, absolute gap `0.00249243`, relative
gap `3.16313e-7`. Algorithm, strict Luo, integrated Kocuk-Luo, physical tap
identity, and the pilot closure gate are `PASS`; all required failure counts are
zero. One optional cycle-SDP solver retry is reported with zero skipped cycles.
The enclosing artifact remains `PARTIAL_NOT_FORMAL_G4` by design: this is the
positive training-pilot gate, not held-out or cross-instance publication
evidence.

## Congestion-Stress Distribution And Design-Split OOS Screen

The four pilot profiles are now fixed anchors rather than reused as formal
CALIBRATION or TEST rows. For regime `r` in nominal, profile A, interpolated A,
and profile B, let `a_r` denote its bus-factor vector. An independent bounded
total-preserving draw `z_omega` is mixed with its anchor as

```text
x_omega = (1 - epsilon) a_r + epsilon z_omega,
epsilon = 0.05.
```

Both vectors lie in `[0.8,1.2]` and satisfy
`sum_i Pd_i x_i = sum_i Pd_i`, so their convex mixture has the same bounds and
exact active-load total. The same bus factor multiplies `Pd` and `Qd`. Each
20-row set is exactly stratified with five independently jittered rows per
regime; distinct seeds define disjoint TRAIN, design-CALIBRATION, and future
formal TEST rows. This distribution is explicitly anchored by the post-pilot
stress design and is not presented as an unconditional model of ordinary load
forecast error.

Before any larger Kocuk-Luo solve, an independent 12-by-20 design split compares
the already solver-backed `rho=0` tap `(1,-1)` with the `rho=0.2` tap `(1,0)`.
All 480 final fixed-tap AC rows are physically feasible, with maximum balance
residual `1.876e-12`, zero limit violation, and zero worker failures. Thirty
initially unresolved rows are retried with a longer wall limit. Two additional
scenarios trigger a direction-independent numerical-quality rule because the
two adjacent taps initially differ by more than `1.0`; both taps are recomputed
and the lower feasible incumbent for each tap is retained. The final maximum
paired difference is `0.3512`, and no scenario remains flagged.

The candidate increases pooled mean cost by only `3.546e-6`, below the declared
`2%` cap. Its batch `CVaR_0.95` is lower in all 12 batches; the paired mean
difference is `-0.083116` and its 95% confidence interval is
`[-0.088230,-0.078002]`. This is a positive protocol-design screen, not formal
G4 evidence: the rows are time-limited feasible AC incumbents and none closes
the nonconvex global gap.

The first solver-scale check uses eight fresh TRAIN rows, exactly two per
regime, at `rho=0`. Under a `4700+500 s` main/certificate schedule, the
factorized M solver selects `(1,-1)` with LB/UB
`7877.047928194493 / 7877.0491322429025` and relative gap `1.529e-7`. Algorithm,
strict Luo, integrated Kocuk-Luo, physical AC coverage, and the branching
certificate are all `PASS`. Nine master iterations generate 414 main spatial
nodes, 24 certificate nodes, 19 CGLP cuts, 1,618 pOBBT rows, and 209,001 raw
dual rows; maximum CGLP residual is `3.069e-9`, and every required failure count
is zero. This closes the eight-scenario radius-zero training preflight only and
authorizes the matching `rho=0.2` row, not a formal G4 execution.

The matching `rho=0.2` run closes the Kocuk-Luo lower-bound and branching
certificate machinery but does not yet pass the policy gate. Its terminal
master selects the expected `(1,0)` tap at LB `7879.911171565711`, while the
stored incumbent remains `(1,-1)` at UB `7879.926437432068`. Seven terminal
scenario AC gaps are below `0.0015`; one finite but poor local AC incumbent has
upper/lower values `7928.756160 / 7871.706122`. The artifact is retained as a
`PARTIAL` diagnostic and is not interpreted as evidence against `(1,0)`.

Terminal-master AC recovery now covers this case without using tap direction or
the expected answer. For each latest scenario oracle at a terminal master that
differs from the incumbent, it requests recovery when the AC upper bound is
nonphysical/nonfinite or when
`max(0,U_s-L_s)/max(1,abs(U_s)) > epsilon`, where `epsilon` is the declared
outer relative-gap tolerance. Only flagged scenarios are solved. A finite-
quality retry removes the first-solution limit so the AC solver can improve its
incumbent; a result replaces the stored row only if it is physically feasible
and strictly cheaper. The recovery is `PASS` only after every requested row is
physical and every quality row meets the same tolerance. This authorizes one
repeat of the exact eight-scenario `rho=0.2` fingerprint, not a larger run.

That exact repeat confirms the recovery and policy switch but remains partial.
The recovered scenario-4 AC objective is `7871.707523`, so the robust incumbent
becomes the expected `(1,0)` tap with LB/UB
`7879.911524 / 7879.912745` and relative gap `1.550e-7`. Strict Luo and all
physical rows pass. The branching certificate, however, independently reruns
its fixed-tap AC solve with a first-solution stop, rediscovers the same poor
`7928.756160` incumbent, and reaches its seven-node limit in that scenario;
seven other certificate scenarios pass. One additional missing-dual leaf occurs
in an unused refinement at discarded tap `(-1,1)`; no cut is backed by that
leaf and strict Luo remains `PASS`. The run is therefore a precise diagnostic,
not a completed training gate. The next patch must reuse known physical AC
upper objectives in the certificate and distinguish cut-backing dual
completeness from nonbinding oracle diagnostics before another exact repeat.

The certificate handoff now retains the full physical AC primal point returned
by terminal recovery. Only recovered scenarios receive that primal warm start
and a numerically relaxed objective ceiling equal to the known feasible upper
bound plus `max(1e-6,1e-8 max(1,abs(U_s)))`; all other certificate scenarios
keep their prior behavior. This is a valid incumbent handoff, not a lower-bound
change. On the isolated failed scenario, the complete certificate solve closes
with three nodes, one spatial branch, `PASS` box coverage, relative gap
`1.657e-7`, and zero missing leaves under the original seven-node cap.

Dual completeness is also separated by mathematical role. The strict Luo gate
already checks every oracle that backs an active CGLP cut, including complete
frontier coverage, zero missing dual rows, and a valid leaf bundle or raw dual
fallback. The training gate now requires
`cut_backing_missing_dual_leaf_count=0`; missing leaves from optional,
nonbinding refinements remain visible under an all-oracle diagnostic but cannot
invalidate an otherwise unused path. No incomplete row is allowed into the
master. These two changes authorize one further exact `rho=0.2` repeat.

For larger scenario sets, a cut-backing oracle can have a raw conic-dual gap on
one frontier leaf while a separate complete leaf-parametric bundle covers every
frontier region with audited conic duals. Such an oracle satisfies the same
`_oracle_supports_cglp` predicate used by strict Luo; counting its superseded
raw gap as an uncovered cut-backing gap is inconsistent. The derived
`cut_backing_missing_dual_leaf_count` therefore counts a raw missing leaf only
when no complete parameterized bundle covers that oracle. The unrestricted
all-oracle raw count remains reported. This changes no relaxation, cut,
coefficient, bound, or acceptance tolerance; it aligns the wrapper diagnostic
with the already enforced mathematical disjunction: complete parametric bundle
or complete raw-dual frontier.

The final exact repeat closes that training gate. It selects expected nonzero
zero-cost tap `(1,0)` in both incumbent and final master, with LB/UB
`7879.911426 / 7879.912745`, absolute gap `0.001319`, and relative gap
`1.674e-7`. Algorithm, strict Luo, integrated Kocuk-Luo, physical selected-tap
coverage, and branching certificate are all `PASS`. Nine master iterations use
426 main spatial nodes; the final certificate uses exactly 24 nodes, three per
scenario with at least one branch and complete box coverage. The run records 18
CGLP cuts, 1,780 pOBBT rows, 205,650 raw dual rows, zero missing dual rows, zero
cut-backing missing leaves, zero required failures, and maximum CGLP residual
`1.298e-9`. The one all-oracle missing leaf remains confined to the unused
discarded-tap refinement described above. Thus both eight-scenario TRAIN rows,
`rho=0` and `rho=0.2`, pass; the artifact remains
`PARTIAL_NOT_FORMAL_G4` because no replacement formal CALIBRATION/TEST protocol
has yet been frozen or executed.

The screen also exposes a structural defect in the old G4 decision rule. The
robust tap `(1,0)` coincides with the nominal deterministic tap, so strict
improvement over both SAA and deterministic baselines is mathematically
impossible even when DRO strictly improves tail risk over SAA. A replacement
protocol must make SAA the primary superiority comparison and treat an
identical deterministic decision as policy identity/noninferiority, while still
requiring a nonzero zero-cost tap, physical AC feasibility, disjoint formal
splits, and solver-backed Kocuk-Luo training. The old frozen G4 suite is not
authorized for execution. The general DRO training configuration and CLI now
carry `branching_certificate_wall_fraction` into Luo and bind it into checkpoint
identity. The legacy registered command still has value zero; no old plan is
silently changed or treated as executable evidence.

## Frozen Case30 Stress-DRO Formal Protocol

The replacement protocol is frozen separately from G4 as
`case30_stress_dro_formal_v1`; it does not reinterpret any old registration.
Its first-stage policies are immutable inputs from the common eight-scenario
TRAIN set: SAA at `rho=0` selects `(1,-1)` and TV-DRO at `rho=0.2` selects
`(1,0)`. Both source artifacts already pass the full solver-backed Luo master,
scenario AC/SOCP recourse, Kocuk spatial tree, leaf-dual/CGLP aggregation,
parameterized OBBT, selected-tap physical coverage, and final branching
certificate gates. The nominal exhaustive physical screen selects `(1,0)`, so
the deterministic comparator is the same physical policy as DRO and is reported
by exact policy identity rather than by duplicating identical AC solves.

Let `b=1,...,B` index independent common-random-number batches and let each
batch contain `n=20` stress draws. For policy `pi`, define

```text
m_b(pi) = (1/n) sum_j C_bj(pi),
r_b(pi) = empirical-CVaR_0.95({C_bj(pi)}_j),
d_b = r_b(DRO) - r_b(SAA).
```

The CALIBRATION split uses `B_CAL=20` batches beginning at seed `2026072111`.
It authorizes TEST only if every final row is physically feasible, every frozen
quality audit closes, the pooled mean-cost increase is at most `2%`, and both
the sample mean and the upper endpoint of the two-sided paired 95% Student-
`t` interval for `d_b` are strictly negative. A nonpositive CAL outcome stops
the run; it cannot spend TEST data in an attempt to rescue the hypothesis.

The held-out TEST uses `B_TEST=36` batches beginning at seed `2026073111` and
the identical rule. At the preregistered standardized paired effect
`|d_z|=0.5`, 36 batches give design power `0.830665`, above the frozen `0.8`
floor. TRAIN, the earlier 12-by-20 design screen, formal CALIBRATION, and TEST
factor hashes are generated and checked pairwise disjoint before execution.
The complete formal split has 1,120 unique factor rows and 2,240 mandatory
first-pass fixed-tap AC requests.

Because the nonconvex fixed-tap ACOPFs do not normally close their global gaps
within the practical OOS wall limit, the estimand is explicitly the cost of a
frozen, symmetric feasible-incumbent protocol rather than the unknown global AC
optimum. Each policy receives the same 10-second first pass. Nonphysical rows
receive a 30-second retry; any same-scenario policy difference above `1.0`
triggers a direction-independent 30-second recomputation of both policies.
Finally, both policies are always recomputed for the union of their current
empirical `CVaR_0.95` tails at 60 seconds. Tail membership and gross-pair flags
are iterated for at most three frozen rounds, and the gate passes only when all
final tail/flag members have received the 60-second symmetric treatment and no
flag remains. Lower physical incumbents may replace earlier rows; invalid or
worse retries cannot do so. Global AC cost certification is reported but is not
misrepresented as part of this empirical decision rule.

The protocol specification, source hashes, exact split fingerprints, resource
budget, checkpoint schema, decision rule, expected output paths, and plan hash
`c7589a343e7ffb87c3558659ff51528bccd99d3f1a941423ba7da820e3592435`
are bound by `experiments/pglib_case30_stress_protocol.json` and
`experiments/pglib_case30_stress_registration.json`. Execution is atomic at the
batch level and resumable only under the same plan fingerprint and git commit.
This protocol can establish held-out stress-distribution DRO benefit; it does
not by itself close the remaining cross-case scaling, ablation, and repeated-
timing publication gaps.

The frozen execution now returns `PASS` without resume or protocol mutation.
CALIBRATION completes all 400 scenario-policy pairs plus quality retries in 866
AC calls. Every batch favors DRO in `CVaR_0.95`; the paired difference has mean
`-0.08988295`, 95% CI `[-0.09497397,-0.08479193]`, and
`d_z=-8.26288`. The pooled mean-cost increase fraction is `3.4590e-6`, maximum
same-scenario pair difference is `0.35416`, maximum balance residual is
`1.7531e-12`, and limit violations and worker failures are zero. CAL therefore
authorizes TEST under the frozen rule.

The untouched TEST split then completes 720 scenario-policy pairs plus quality
retries in 1,598 AC calls. All 36 batch tail differences are negative, ranging
from `-0.106409` to `-0.062995`. Their paired mean is `-0.08501666`, 95% CI is
`[-0.08842715,-0.08160617]`, and `d_z=-8.43441`. The pooled mean-cost increase
fraction is `3.5275e-6`, maximum pair difference is `0.35520`, maximum balance
residual is `1.9228e-12`, and all 1,440 final rows are physical with zero limit
violations and worker failures. Thirty-five TEST batches close their terminal
tail set in one round and one batch in two rounds; every final tail member has
the frozen 60-second symmetric treatment. No row closes the global nonconvex
AC cost gap, so the formal claim remains exactly the preregistered physical-
incumbent operational comparison.

The final raw artifact is
`results/experiments/pglib_case30_pst2_dro_stress_formal-v1-s2111-s3111.json`
with SHA-256
`8f910c4969135228e66564174eaec333d2fc4024e785c12b54cc83b11e95e283`.
Its full 2,240-row checkpoint has SHA-256
`c9d7fa35cff482fff05e197f21805d65f2ea6334d2da2e3506af2c4c21625697`;
an independent test reconstructs both CAL and TEST summaries exactly from those
rows. This closes the case30 stress-distribution held-out DRO-value gate, not
the entire TPWRS submission program.

The first scenario-count sensitivity layer raises TRAIN support from 8 to 12
fresh balanced stress rows at seed `2026080111`. An all-nine-tap physical screen
plus 60-second finalist refinement again selects SAA `(1,-1)` and DRO `(1,0)`.
The exact `rho=0` solver-backed rerun closes at `(1,-1)` with LB/UB
`7876.6801983 / 7876.6815002`, relative gap `1.653e-7`, and
`gap_tolerance` termination. Algorithm, strict Luo, integrated Kocuk-Luo,
selected-tap physical coverage, all 12 final spatial branching certificates,
and the wrapper gate are `PASS`. Nine master iterations use 668 spatial nodes,
18 CGLP cuts, 2,489 parameterized OBBT rows, and 299,094 raw dual rows; missing
dual rows, uncovered cut-backing leaves, required failures, and worker failures
are zero. The `rho=0.2` half on this identical fingerprint is the remaining
condition for calling the 12-row sensitivity pair closed.

The predeclared `rho=0.2` recovery kept that run's `8200 s` budget and activated
one pure fractional inherited-partition round, with perspective and exact
re-anchor order one. For the two three-level PST blocks the exact family has
seven strictly fractional points. The executed row is `PARTIAL`: it selects
`(1,-1)` instead of the screened `(1,0)`, leaves LB/UB
`7170.905458994 / 7879.689286398` and an `8.995073%` gap, and touches all
`9/9` pure taps. Strict Luo, integrated Kocuk-Luo, the three-node final spatial
certificate, and selected-tap AC physics pass, with `1.602e-12` maximum balance
residual and zero limit violation. However, 67 partition leaf solves produce
zero accepted fractional master cuts; the all-scenario round reports
`fractional_reanchor_PARTIAL`, with 12 leaf-parametric time limits. Thus the
validity chain remains intact but exact all-scenario fractional transfer does
not scale under this fixed budget. No hybrid row or new physical assumption is
introduced, and the registered no-retry rule forbids an unchanged rerun.

## Evidence-Tier Gap Semantics

The numerical stopping standard is now explicitly claim-dependent rather than
uniform across every experiment:

1. A **requested-epsilon M closure** supports the theorem-to-code claim only
   when every mandatory strict Luo, integrated Kocuk--Luo, covering spatial,
   and original-AC certificate passes at the declared tolerance. The primary
   deterministic and three-scenario case14 rows retain tight tolerances; the
   additional-network case57 row declares `epsilon=0.01` and passes the same
   certificate chain. The case57 three-scenario row also closes that full M
   chain at `0.589336%`. The declared epsilon governs the outer and final
   spatial objective gaps, not AC residuals or dual/CGLP validity.
2. A **publication extension benchmark** may be positive at a solver-backed
   lower-to-AC-feasible gap of at most `1%`. It must still have a valid lower
   bound, a nonzero zero-cost AC-feasible tap, strict Luo cut validity, a
   factorized active path, transparent raw access, and independent comparator
   agreement when that comparator is declared. Missing integrated or final
   certificates remain visible and the row is still `PARTIAL` as an epsilon-
   global M closure.

Thus `PASS_PUBLICATION_BENCHMARK_AT_1PCT` and
`PARTIAL_EPSILON_GLOBAL_M_CLOSURE` may correctly coexist. The one-percent
criterion does not weaken the main theorem, convert an invalid cut into a valid
one, or permit a local AC point without a solver lower bound. It avoids spending
publication compute on unnecessary decimal closure in every scale row.

The first row under this tiered rule is case14 with five zero-cost PSTs on
cycle branches `(1,2,0,3,4)` and `3^5=243` tap vectors. M selects
`(-1,-1,1,1,1)`, with LB/AC-feasible UB
`2166.5892827010243 / 2175.8251642518067`, gap `0.424477%`, and AC balance
residual `6.7626e-11` MVA with zero limit violation. It evaluates `84/243`
full taps and reaches `90/243=37.04%` after six pure references; this exceeds
the historical 30% target but remains far from full enumeration and is reported
without relabeling. Strict Luo passes, while one leaf-parametric time limit
leaves integrated Kocuk--Luo and the final M certificate partial.

After M terminates, an independent zero-start direct MIQCP with 15 selector
binaries discovers the same tap. It returns LB/objective
`2175.6076019943184 / 2175.8251642533796`, relative gap `9.9991e-5`, and an
AC residual `3.2845e-13` MVA with zero limit violation. The two objectives
differ by `1.573e-9`. The consolidated artifact
`frozen_case14_pst5_one_percent_validation_v1.json/.md` therefore has status
`PASS_PUBLICATION_BENCHMARK_AT_1PCT__PARTIAL_EPSILON_GLOBAL_M_CLOSURE`.

The `1%` publication tier is an objective-certificate tolerance, not a relaxed
physics or cut-validity tolerance. The lower bound must remain globally valid,
the upper bound must remain feasible for the original AC equations, and every
claimed strict Luo row must still pass its dual/CGLP checks. The primary
theorem-bearing rows retain their much tighter numerical certificates. No
further case14 five-PST run is authorized merely to replace `0.424477%` by
additional decimal closure.

The case57 four-PST three-level row is the first breadth experiment to pass the
stronger requested-epsilon M label itself. Its `0.557467%` M gap, strict Luo,
integrated Kocuk-Luo, final three-node spatial certificate, and original-AC
checks all pass after two full tap oracles and three combined touches. The
independent MIQCP has a `0.496092%` gap at a different tap. Consequently this
row establishes objective-level epsilon closure and low-access execution on a
second network, while explicitly withholding exact-tap agreement.

Its three-scenario TV-DRO counterpart closes the same mandatory M chain at
`0.589336%` after one of 81 complete taps and a nine-node final spatial cover.
The independent factorized B2 interval overlaps M at `0.161614%` but retains a
strict `PARTIAL` status because of its per-scenario AC solver-status rule. Both
rows are one-degree algorithmic evidence only; they do not establish the
physical value of a realistic far PST position.

## Physical Interpretation and Technical Reproducibility

The primary case14 fixed-tap audit compares only the zero tap and the selected
tap `(-1,-1,1,1)` in the original AC model; it performs no tap search and feeds
no information back to M. It reproduces objectives
`2178.080428260 / 2176.139429978` and reduces total branch active loss from
`15.977136995` to `15.732090879 MW`, i.e., by `0.245046117 MW` or `1.5337%`.
The PST-branch from-end active-flow changes are `+10.642476`, `+3.879006`,
`-10.887522`, and `-10.973644 MW`, showing loop-flow transfer from branches
1--2 and 2--4 toward 1--5 and 2--3. Maximum branch loading rises from
`64.8076%` to `73.0514%` but remains feasible. The correct physical reading is
therefore loss and generation-cost reduction, not congestion or peak-loading
relief. Original-AC residual, limit, cycle-placement, zero-cost/nonzero-tap,
and generation-loss-identity checks all pass.

The case57 `{-1,0,1}` experiments use one degree per level to isolate the
solver-backed decomposition. They are not claimed as a representative PST
operating range or as evidence that a far physical tap is valuable. That claim
requires the separate 13-position, `2.5`-degree, `+/-15`-degree protocol stated
above; zero-tap feasibility and benefit larger than the certified objective
gap are mandatory there.

The hash-sealed technical manifest freezes commit
`f4c8b7d98816dc4ef79809c0d7d710bb40f1562a`, Apple M4 hardware and a four-core
budget, macOS 26.5.2, Python 3.12.7, Gurobi 13.0.2, CVXPY 1.9.2, Clarabel
0.11.1, SciPy 1.18.0, exact package pins, seeds, tolerances, input hashes, and
all manuscript-evidence hashes. Its status is
`PASS_TECHNICAL_REPRODUCIBILITY_PACKAGE__PARTIAL_PUBLIC_RELEASE_METADATA`:
the technical layer is complete, while author/affiliation/funding fields and a
public repository URL remain external user inputs.

## Remaining Publication Gaps

The current status is deliberately split:

- small-case theory closure: `PASS`;
- factorized Kocuk-Luo correctness/architecture closure: `PASS`;
- four-scenario Kocuk-Luo/independent-AC exactness closure: `PASS`;
- case14 three-scenario, nonzero-radius Kocuk-Luo/B1 closure: `PASS`;
- frozen case14 three-scenario reproducibility (`n=3`): `PASS`;
- zero-start exact discrete-PST nonconvex MIQCP comparison on the primary
  deterministic model: `PASS`;
- case30 physical radius-separation screen: `PARTIAL / POSITIVE_CANDIDATE`;
- independent case30 OOS design screen: `PARTIAL / POSITIVE_FOR_REDESIGN`;
- frozen case30 stress-DRO CALIBRATION/held-out TEST: `PASS` within the declared
  physical-AC-incumbent scope;
- 12-scenario TRAIN sensitivity, `rho=0`: `PASS`; matching `rho=0.2` pure-
  transfer recovery: `PARTIAL / NEGATIVE_FIXED_BUDGET`;
- five-PST, 243-vector extension benchmark at the one-percent tier: `PASS`;
  epsilon-global M closure for that row: `PARTIAL`;
- case57 four-PST, 81-vector requested-epsilon M closure: `PASS` at
  `0.557467%`; exact-tap agreement with the independent comparator: `PARTIAL`;
- case57 three-scenario, 81-vector requested-epsilon M closure: `PASS` at
  `0.589336%` with `1/81` access; requested-epsilon B2 interval: `PASS`;
  strict B2 AC-status label: `PARTIAL`;
- case57 matched pure-transfer ablation: `PASS`; Pareto/full complete-oracle
  reduction `33.333%`; combined-touch reduction: `NO`;
- primary fixed-tap power-system interpretation: `PASS`;
- hash-sealed technical reproducibility package: `PASS`; public-release
  metadata: `PARTIAL`;
- broad multi-network speed advantage and final TPWRS reviewer readiness:
  `PARTIAL`;
- realistic 13-position, `2.5`-degree, `+/-15`-degree far-tap physical-value
  evidence: `PARTIAL_M_PHYSICAL`; the preregistered case30 M run selected far
  `(4,3)` and passes its selected-tap AC and spatial-branching subchecks, but
  stops at `11.284813%`, has strict/integrated status `PARTIAL`, and touches
  `100/169` vectors. B2/finalization were deliberately not run, so no physical
  far-tap-value or nonenumerative-closure claim is made. All current one-degree
  rows remain theory-closure evidence only.
- physical-closure V2 pure-transfer recovery: `NO_GO / PARTIAL`. The
  V1 effective configuration is now diagnosed: despite the `full` mode label,
  `partition_reference_max_rounds=0` and a missing fractional-reanchor order
  left inherited baseline, native Pareto, and exact fractional transfer counts
  at zero. V2 changes no physical equation or solver ownership; it explicitly
  activates one strict-fractional order (`1+13+13=27` rows) and bounded native
  current/core reference rounds. `PILOT-0` completed the solver but emitted no
  artifact because strict JSON reporting rejected a temporary infinite
  iteration incumbent. After the report-only fix, the explicitly authorized
  unchanged `PILOT-1` returned a valid `NO_GO`: its two selected taps `(0,6)`
  and `(-1,6)` both hit scenario AC infeasibility, so only valid infeasibility
  no-good rows were generated. The feasible-recourse path was never reached;
  fractional/baseline/Pareto counts stayed `0/0/0`, all 24 unvisited target
  lifts were zero, no incumbent or gap existed, and strict/integrated statuses
  remained `PARTIAL`. Access was only `2/169`, the lower-bound and all failure-
  free/nonenumeration checks passed, but this cannot establish cut transfer.
  Under the preregistered stop rule, heavy M, B2, and finalization are not
  authorized and V2 is frozen `PARTIAL / NOT COMPLETE`.
- physical-closure V3 feasible-anchor recovery: `NO_GO / PARTIAL`.
  V2 did not reach a feasible recourse partition: both master-selected taps
  triggered scenario AC infeasibility and only valid no-good rows were
  available. V3 changes no physical equation, selector domain, transfer family,
  certificate, or solver owner. It uses Luo's existing initial-incumbent
  mechanism to evaluate the already preregistered all-scenario-feasible zero
  tap first, generate the first solver-backed Kocuk partition and global
  parametric rows, then return to the unrestricted factorized master. The
  first-stage tap remains a zero-cost discrete decision and is not fixed to
  zero. The pilot verified this path: zero was evaluated first; strict Luo and
  integrated Kocuk-Luo passed; one baseline and one Pareto row were installed;
  access was `3/169`; and all leaf/worker/nonenumeration checks passed. However,
  the congestion-nominal fractional re-anchor hit its time limit, the current-
  master reference family was incomplete, and ten native-selection fallbacks
  were recorded. Fractional/baseline/Pareto counts were `0/1/1`; the only
  positive transfer lift occurred at the touched reference `(0,6)`, while all
  23 unvisited targets had zero lift. The gap remained `26.371628%`. V3 is
  therefore frozen `PARTIAL / NOT COMPLETE`; heavy M, B2, and finalization are
  not authorized.
- physical-closure V4 dual completion: `NO_GO / PARTIAL`.
  V4 leaves every first- and second-stage equation unchanged. For scenario
  `omega`, the exact inherited-partition fractional pool
  `R_omega(y_bar)` is still solved independently and aggregated by the same
  Luo CGLP; only the independent `omega` pools execute concurrently under a
  common deadline. For a source SOCP dual-feasible set `D_omega,l`, the primary
  added row remains the native `reference_dual_feasible` solution. If its
  weighted secondary objective is not certified, V4 reuses the same built SOCP
  and solves the existing lexicographic source-face problem
  `max d(y_ref)` followed by `min ||beta(d)||_infinity`, subject to
  `d in D_omega,l` and source support within the certified optimal-face
  tolerance. The original baseline row is never replaced. An uncertified
  recovery keeps the original globally valid min-Linf fallback and marks the
  family partial. Thus V4 adds no master relaxation, surrogate, physical patch,
  or Cartesian tap variables; it seeks only complete execution of the already
  documented Kocuk-Luo dual families. The one-shot result completed exactly 27
  fractional rows with four effective scenario workers and lifted `19/23`
  unvisited registered taps; median and maximum lifts were `3639.354` and
  `26550.915`. Seven weak valid dual selections were all recovered on the
  source-optimal Pareto face, leaving zero fallbacks. Strict Luo, integrated
  Kocuk-Luo, all leaf/worker certificates, `3/169` access, and nonenumeration
  passed. Two other native selections failed before fallback construction at
  `scaling_min_linf_not_solved`, so neither current/core Pareto family was
  complete. The second pure point `(4,4)` was AC-infeasible and the interval
  `[6058.215875,8215.306207]` retained `26.256968%` gap. Therefore the native-
  family, selection-failure, reference-round, and 20% gap gates fail. V4 is
  frozen `PARTIAL / NOT COMPLETE`; it proves the exact fractional-transfer and
  KKT fallback-recovery subchains, not full physical closure, and authorizes no
  heavy M, B2, or finalization.

### Final 13-Position V4-Path Execution Protocol

The user subsequently issued a new final-run authorization. This changes the
experiment protocol, not the mathematical model. The complete first-stage
master, second-stage AC/SOCP equations, Kocuk spatial tree, pOBBT rows, leaf
duals, Luo CGLP, ambiguity aggregation, zero tap cost, and solver ownership are
bitwise frozen at the V4 source hashes. No V6 selector, fallback, feasibility
family, hybrid master, or surrogate is admitted.

The final protocol chooses V4 because its existing rows transferred strongly
to unvisited taps. It does not turn the earlier pilot into a closure result.
Instead, it removes the pilot-specific requirement that a prescribed number of
Pareto rows must appear. Pareto, fractional, and baseline row counts are now
diagnostics of how the frozen solver behaved. They do not alter validity of an
accepted dual row or become post-hoc pass thresholds.

The final mathematical evidence gate is exactly:

```math
\max_p |k_p^M|\ge 4,
\qquad
\text{AC}=\text{PASS},
\qquad
\text{strict Luo}=\text{PASS},
\qquad
\text{integrated Kocuk--Luo}=\text{PASS},
```

with factorized nonenumeration, and

```math
\underbrace{L_{0}^{AC}-U_{k^M}^{AC}}_{\text{conservative benefit}}
>
\underbrace{U_M-L_M}_{\text{M certificate width}}.
```

Here `L_0^AC` and `U_{k^M}^AC` come from a fresh final original-AC audit,
while `[L_M,U_M]` is the final M interval. B2 is independently solved from the
same frozen public inputs without reading M or receiving its tap. M/B2 tap
agreement and interval overlap are useful diagnostics, but they are not added
to the six scientific gates. Likewise, combined tap access is reported without
reinstating the historical 30% number as a mathematical pass condition;
nonenumeration still requires factorized selectors, no Cartesian
materialization, and no exhaustive-truth read.

The preregistered resource limits are `21600 s` for M, `3600 s` for B2 pOBBT,
`14400 s` for the direct B2 MISOCP, and `900 s/scenario` for final AC audits.
The registration hash is
`63bbe1790725bb0404ba2635ec21e1c6fdecb51b484e8d3dc09ae153f4a09962`.
Before execution this protocol is `PREREGISTERED / NOT YET RUN`; it does not
change the present `PARTIAL` publication status.

The preregistered M stage has now executed. It selected `(4,0)` without
Cartesian materialization or exhaustive truth, touched `38/169` tap vectors,
and produced the nearly closed interval
`[6721.195620286526,6721.195815958056]`. Thus the far-tap and factorized
nonenumeration gates pass, and the very small M gap shows that the remaining
failure is not master convergence. All four recovered original-AC points have
residual at most `3.2742e-11` and zero limit violation, but three scenario
lower bounds did not close to the preregistered one-percent audit tolerance
within 900 seconds. More importantly, strict Luo and integrated Kocuk--Luo are
both `PARTIAL`: the final run includes incomplete partition-reference and leaf
strengthening solves even though its three-node branching certificate passes.
The M stage is therefore `PARTIAL_FINAL_M_V4`, not mathematical closure. B2 and
the finalizer remain independent follow-on measurements and cannot repair
these failed M gates.

The independent B2 stage has also executed. It preserved the 26-binary
factorized selector and all input firewalls, returned lower bound
`6658.032258411287`, and independently selected `(4,-5)`. Original-AC recovery
proved that tap infeasible in every scenario, so B2 has no finite upper bound
and cannot provide a one-percent comparator interval. Its separate zero-tap
audit is physically valid but remains wide under the frozen AC audit budget.
Thus B2 is `PARTIAL_FINAL_B2_V4`; this independent negative result is evidence
against comparator closure, not a reason to reinterpret the M interval.

The finalizer is now complete after a logged execution-only correction from
the one-tap `BASELINE` audit label to the existing multi-tap `TRUTH` audit
label. No equation, tap, time budget, tolerance, solver, or gate changed. Fresh
AC rows physically validate zero and M `(4,0)` and prove B2 `(4,-5)` robust
infeasible. Their lower bounds remain too weak for the registered global-value
test: `L_0^AC=6039.371736042709`, `U_(4,0)^AC=6721.195815958052`, so the
conservative benefit is `-681.824079915343`, below the M width
`0.000195671530491`. The final six-gate vector is therefore
`(PASS, FAIL, FAIL, FAIL, PASS, FAIL)` in the registered order. The correct
claim remains `PARTIAL_13TAP_FINAL_PHYSICAL_V4_EVIDENCE / NOT COMPLETE`.

For release reproducibility, the preregistered finalizer source remains
immutable at SHA-256
`f81ec41345f58617d76455ae4f0a9e75de514fdd970433233ad8bd517ec40038`.
The hash-sealed erratum entry point
`experiments/finalize_pst_13tap_physical_final_v4_erratum.py` differs only in
its non-overwriting output filename and the required `BASELINE` to `TRUTH`
audit-kind literal. It changes no mathematical model, solver path, tolerance,
time budget, scientific gate, M/B2 record, or final `PARTIAL` status.

The physical-benefit subclaim now has a separate post-M original-AC
certificate. With zero tap fixed, all four frozen scenario models are globally
infeasible under objective ceiling
`C=6821.195815958052=U_(4,0)^AC+100`. Therefore every scenario optimum, and
hence every ambiguity-set weighted zero-tap robust value, is strictly above
`C`. Since the feasible selected robust upper bound is
`U_(4,0)^AC=6721.195815958052`, the conservative zero-to-selected benefit is
strictly greater than `100`, which exceeds M width
`0.000195671530491` by more than five orders of magnitude. This independent
validation does not enter the master or recourse algorithm and does not change
the `PARTIAL` strict Luo, integrated Kocuk--Luo, or B2 labels.

The main remaining gates are:

1. **Comparator consolidation.** Scheme-A B1 certifies unique case30 tap
   `(1,-1)`, and the controlled two-PST all-leaf M gate now matches it with
   strict/integrated `PASS`. The corrected case30 B3/B4/B5/M ablation and the
   controlled case57/case118 single-scenario rows are also complete. The
   scenario-consistent B0-B5/M implementation surface is consolidated. The
   zero-start exact nonconvex MIQCP now supplies the mutually supported global
   discrete-AC comparison on the primary deterministic model. The remaining
   five-PST row now supplies a positive 243-vector extension benchmark at
   `0.4245%`, independently matched by the zero-start MIQCP. It remains partial
   under the integrated M label. The new case57 three-level row supplies
   complete requested-epsilon M closure on a second network and an independent
   overlapping MIQCP interval, while withholding exact-tap identity. The frozen
   case14 three-scenario row and its three timed repetitions are complete.
   The case57 three-scenario row now adds strict/integrated M closure and an
   overlapping independent B2 interval without B1 enumeration. The B2 row's
   strict AC-status label remains partial and is not promoted.
2. **Algorithmic benefit.** Reduce oracle visits or improve median time/gap on
   nontrivial multi-PST instances. The case14 four-PST pure-transfer gate now
   supplies one positive result: full closes in 19 calls while baseline remains
   open after 24, with a certified `24%` reduction lower bound. Earlier case5
   two-PST and case30 four/six-PST evidence remains negative. The case57
   13-position row remains negative, whereas its standard three-level row now
   closes with `3/81` combined access. Its matched ablation reduces complete
   AC/Kocuk oracles from three to two through native Pareto transfer, while
   preserving three combined touches; direct B2 remains stronger under the old
   13-position controlled budget. Single-scenario case118 remains negative.
   The 12-scenario case30 recovery also visits all `9/9`
   taps and accepts no exact fractional re-anchor. The frozen three-scenario
   case14 method reproduces the same 19-iteration closure three times, but this
   remains one network and does not establish broad algorithmic benefit.
3. **Scale and ablation.** The case30 and case57 four-PST 13-tap paths now run;
   case118 transfer is complete and rejects a bus-count-only crossover. The
   case14 baseline/Pareto/fractional/full pure-family ablation is complete and
   credits order-three fractional re-anchors, while the matched case57 ablation
   credits native Pareto rows. This cross-network complementarity supports the
   full pure-theory family without hybrid machinery. The first
   12-scenario case30 fixed-budget transfer row is negative and must not be
   repeated unchanged. Case14 `3 PST x 5 taps` closes only after `80/125` full
   oracles, while `4 PST x 5 taps` touches `52/625` but leaves a `0.9815%` gap;
   both are `PARTIAL_WIDER_DOMAIN_SCALING`. The positive case57 three-level row
   resolves the immediate additional-network blocker, but it does not establish
   broad large-network speed superiority.
   The one-degree case57 rows are frozen at this algorithmic scope and will not
   be enlarged or repeated to substitute for the separate realistic-tap test.
4. **Uncertainty and DRO value.** The generic spatial G4 implementation exists,
   but its registered plans are blocked: they use the wrong case30 PST step and
   uncertainty mechanism, still resolve certificate/recovery reserve to zero, demand
   globally closed OOS AC costs that the case30 pilot does not attain, and
   require strict improvement over a deterministic policy that can be identical
   to the DRO policy. Freeze a replacement only after the positive stress-
   distribution design screen is followed by an eight-scenario solver-backed M
   training gate. Both the radius-zero and radius-0.2 halves now pass with their
   expected distinct nonzero taps, strict/integrated closure, physical AC rows,
   and complete spatial branching certificates. Freeze the replacement protocol
   and then execute genuinely disjoint formal CALIBRATION/TEST rows. The
   replacement protocol is now frozen, plan-audited, and executed. Its `20x20`
   CALIBRATION and `36x20` held-out TEST both pass with all 56 batch tail
   differences negative and the TEST paired 95% upper endpoint at `-0.08161`.
   This closes one case30 stress-distribution value claim; distributional
   transfer/sensitivity remains part of the submission evidence rather than a
   reason to reinterpret the blocked G4 plans.
   Separately, the preregistered realistic-PST attempt uses 13 positions
   (`2.5` degrees per step, `+/-15` degrees) and a zero-feasible
   congestion-stress case. Its M-only result selects far `(4,3)` and has a
   valid original-AC point, but the `11.284813%` interval, `PARTIAL` strict and
   integrated statuses, and `100/169` access fail mandatory gates. The
   firewalled B2 comparator is consequently not launched; it could not repair
   those M failures. This protocol is frozen as `PARTIAL / NOT COMPLETE`, and
   it is not inferred from the frozen one-degree theory rows.
   The separate V2 protocol tested only the previously inactive pure-transfer
   controls. Its unchanged authorized `PILOT-1` returned `NO_GO`: both selected
   taps were scenario-AC-infeasible, the feasible-recourse transfer families
   never activated, and their unvisited-target lift was zero. The protocol is
   now frozen without a heavy retry; heavy M, B2, and finalization remain
   unauthorized.
   V3 was a separately preregistered algorithm-development branch, not a retry
   under V2. The feasible zero-first ordering successfully activated strict
   Kocuk-Luo, baseline, and one Pareto row, but the fractional re-anchor timed
   out and no accepted row lifted an unvisited registered target. Its `NO_GO`
   freezes the branch before heavy physical execution.
   A later case14-specific physical protocol keeps four zero-cost PSTs, 13
   positions, `2.5` degrees per step, and three independently frozen load-
   redistribution scenarios. Original AC passes at zero and at the far
   sentinel `(-3,-4,-1,-1)`; the robust far-sentinel improvement is
   `5.660629%`. The formal V3 M run nevertheless stops at the zero tap after
   `539/28561` full-oracle or reference taps with a `26.348677%` interval:
   strict Luo and nonenumeration pass, while integrated Kocuk-Luo and the
   two-percent gap gate remain partial. Post-run fixed-tap diagnostics show
   that the far sentinel passes the SOCP root, full Kocuk callback, pOBBT,
   spatial cover, selected perspective cut, and leaf-dual path in all three
   scenarios. Thus the negative result is weak cross-tap master transfer, not
   an AC/SOCP physical-interface contradiction. Independent B2 is also
   partial: its factorized MISOCP selects `(4,0,3,-5)`, which is infeasible in
   all three original-AC scenarios and therefore supplies no finite upper
   bound. This case14 protocol is `PARTIAL / NOT COMPLETE`.
   The separately sealed order-two training rerun confirms that the
   performance-only implementation changes preserve this boundary. It uses
   four deterministic pOBBT workers for all 85,360 rows and one persistent
   master build for 23 logical solves, but terminates after 21 distinct taps at
   zero with bounds `2420.826410/3272.639991` and a `26.028331%` gap. Strict
   Luo and integrated Kocuk-Luo remain partial, so the independently held
   formal scenarios are not opened. Approximately `85.5%` of its wall time is
   in fixed-tap scenario oracles; eliminating tuple copies and master rebuilds
   improves execution mechanics but does not create the missing cross-tap
   lower-bound transfer.
5. **Submission evidence.** Technical reproducibility metadata, source/evidence
   hashes, physical interpretation, and the held-out statistical analysis are
   complete in their declared scopes. Remaining work is the final
   claim/reference-integrity audit, independent power-system/methodology/
   adversarial review, and user-supplied author/affiliation/funding/public-URL
   metadata. Additional heavy runs are justified only if those reviews expose
   a concrete evidence gap; they are not justified merely to drive every
   extension below `1e-6`.

Until those gates close, the correct publication status is
`PARTIAL / NOT READY FOR TRANS SUBMISSION`.

## Implementation Invariance Under the Order-Two Speedup

For selector blocks \(p=1,\ldots,P\), the Luo master remains

\[
 \min_{y,\eta}\ \eta,\qquad
 \sum_{k\in K_p}y_{pk}=1,\quad y_{pk}\in\{0,1\},
\]

with every accepted recourse row represented as

\[
 \eta \ge \alpha_r+\beta_r^\top y.
\]

If original AC proves a selected vector \(\bar k\) infeasible, the existing
exact no-good remains

\[
 \sum_{p=1}^{P} y_{p\bar k_p}\le P-1.
\]

The persistent HiGHS implementation builds the block equalities once and only
appends these two mathematically existing row families. It solves the primary
objective and then the established additive tie-break under
\(\eta\le\eta^\star+10^{-7}\). Thus persistence changes model lifecycle, not
the feasible region, objective, lower-bound semantics, or tap selected by an
exact reference solve.

For pOBBT, order-two anchors are still the pure factorized family

\[
 \mathcal A_{\le2}=\{y^{\rm core}\}\cup\mathcal A_1\cup\mathcal A_2.
\]

Every pair `(anchor, network variable, lower/upper sense)` still solves the
same reusable Clarabel SOCP and recovers the same certified parametric row.
Parallel workers receive disjoint anchor subsets and results are sorted back to
the canonical serial index. No Cartesian PST vector is generated, and no
parallel result is used before its dual audit succeeds.

## Case14 Zero-Infeasible Physical Regime

The new case14 campaign does not impose feasibility of the zero tap.  Its
first-stage feasible set is therefore

\[
 {\cal Y}_{\rm AC}
 =
 \{y\in{\cal Y}_{13}^{4}:Q_{\rm AC}(y)<+\infty\},
\]

and \(0\notin{\cal Y}_{\rm AC}\) is allowed.  A globally certified infeasible
zero-tap AC solve contributes the existing exact no-good

\[
 \sum_{p=1}^{4}y_{p,0}\le 3,
\]

after which the unchanged Luo master continues over the remaining tap
vectors.  Zero is not an economic baseline in this regime: the physical claim
is PST-enabled feasibility restoration, and any economic comparison must use
an independently registered feasible nonzero reference.

The first preregistered fixed-total spatial continuation amplified the
draw-100 anchor contrast from \(\alpha=1.00\) to \(1.24\).  At \(\alpha=1.00\),
zero, the 10-degree sentinel, all eight one-step sentinel neighbors, and three
diagnostic taps pass original AC.  At every registered
\(\alpha\ge 1.04\), all 13 taps are globally reported infeasible.  Hence this
coarse family is `NO_GO`: it proves a sharp AC feasibility boundary but does
not yet prove a PST-specific feasibility-restoration window.  No M, B2, Luo,
or Kocuk-Luo evidence is inferred from it.

The preregistered fine threshold audit resolves that boundary.  Zero remains
AC feasible through \(\alpha=1.0075\) and is globally infeasible from
\(\alpha=1.0100\); the 10-degree sentinel remains physical through
\(\alpha=1.0175\) and becomes infeasible at \(\alpha=1.0200\).  Thus the
registered interval

\[
 1.0100\le\alpha\le1.0175
\]

is a genuine PST-enabled feasibility-restoration window on the tested ray.
At the independently fixed interior training point \(\alpha=1.0125\), the
sentinel and all eight one-step neighbors pass original AC while zero is
certified infeasible.  The factor-only formal point \(\alpha=1.01375\) is now
frozen but remains logically separate from every training tap label.  These
facts authorize a formal AC gate; they still do not constitute Luo or
Kocuk-Luo closure.

The frozen formal input is a three-scenario integration set centered at
\(\alpha=1.01375\), with nominal probabilities \(1/3\) and total-variation
radius \(0.1\).  Its formal AC gate passes: zero is globally infeasible in all
three scenarios, the 10-degree sentinel is physical in all three, and six
sentinel-neighborhood taps are robustly physical.  The master receives only
the factor-only scenario set and a Boolean GO with immutable hashes.

This regime requires no change to the Luo mathematics.  The first zero-tap
oracle produces the existing exact no-good

\[
 \sum_{p=1}^{4}y_{p,0}\le 3,
\]

and the persistent factorized master then selects from the remaining domain.
The code path already implements this transition whenever any scenario AC
status is `INFEASIBLE`; no feasible zero incumbent or zero-relative objective
is required.

The first bounded formal M preflight did not obtain an incumbent before its
post-benchmark audit.  This does not invalidate the no-good transition, but it
exposes its finite-domain limitation: before the first feasible recourse point,
the master has no optimality or parameterized-OBBT row anchored at a physical
tap.  Its exact progress can therefore reduce to

\[
 {\cal Y}\leftarrow{\cal Y}\setminus\{\bar y^1,\bar y^2,\ldots\}
\]

through individual no-goods.  A zero-infeasible publication case must
therefore have a nontrivial intersection between its AC-feasible domain and
the early factorized-master sequence; otherwise the intended cross-tap cuts
cannot activate.  This is now a case-design gate, not a reason to alter the
frozen Kocuk-Luo architecture.

The preregistered early-master width screen refines this diagnosis.  At
\(\alpha=1.008\), zero is globally infeasible, while \(4/8\) of the first
postzero master taps, \(5/16\) of the first sixteen, and \(10/31\) of the first
thirty-one are AC feasible.  Hence the empty-incumbent failure can be removed
by moving closer to the feasibility boundary without changing the algorithm.

That pressure point is nevertheless not a publication case: the 10-degree
sentinel improves the best feasible early-master objective by only about
\(0.817\%\), below the registered \(2\%\) certification target.  The remaining
case-design problem is therefore simultaneous:

\[
 0\notin{\cal Y}_{\rm AC},\qquad
 |{\cal Y}_{\rm AC}\cap{\cal Y}_{\rm early}|\ \text{is material},\qquad
 {Q_{\rm best,early}-Q_{\rm far}\over Q_{\rm best,early}}>0.02.
\]

Changing only the pressure magnitude along the current ray cannot satisfy the
third condition; a new spatial pressure direction or PST placement is needed.

Holding the broad pressure point \(\alpha=1.008\) fixed and changing only the
PST cycle placement resolves the remaining separation condition.  For branches
\((0,2,5,9)\), the far vector \((1,-4,3,1)\) is physical, \(4/8\) of the first
postzero master vectors and \(5/16\) of the first sixteen are physical, and

\[
 {Q_{\rm best,early}-Q_{\rm far}\over Q_{\rm best,early}}
 = 2.830293\%.
\]

Zero remains globally infeasible.  This placement therefore simultaneously
provides an early feasible anchor and an objective separation larger than the
two-percent M target.  A second placement, branches \((0,7,11,14)\), also
passes with \(2.413445\%\) separation; the former is selected by the
preregistered ranking rule.

The independent three-scenario formal gate for this placement passes.  Five of
the first sixteen postzero master vectors are robustly AC feasible, including
the second postzero vector \((0,-1,0,0)\).  The far robust upper bound is
\(3296.023478\), while the best registered early robust upper and lower bounds
are \(3391.984558\) and \(3385.935443\).  Consequently,

\[
 {3391.984558-3296.023478\over3391.984558}=2.829054\%,
\qquad
 3385.935443-3296.023478=89.911965>0.
\]

Thus the far advantage survives the formal scenarios and AC certification
uncertainty.  The expected M startup is now zero no-good, one additional
infeasible early no-good, then a physical low-order anchor from which the
unchanged Kocuk-Luo cut families can activate.

The first M V2 launch fails before any master iteration, during order-two
perspective root-floor construction for a formal scenario.  This is a
numerical compatibility failure of the frozen Clarabel realization, not an AC
or first-stage-feasibility result.  It authorizes neither a solver change nor a
new cut family.  Since two placements already satisfy the physical gates, the
next case-design filter is

\[
 \text{physical gate}\ \land\
 \text{order-two perspective root-floor PASS}
\]

under the unchanged V4 implementation.  Placement substitution is preferred
to altering the frozen theory or solver architecture.

The preregistered compatibility screen applies this filter to all three
retired V2 factor rows and both AC-positive placements.  It returns `NO_GO`:

\[
\begin{aligned}
(0,2,5,9)&:\quad 0/3\ \text{root floors pass},\\
(0,7,11,14)&:\quad 0/3\ \text{root floors pass}.
\end{aligned}
\]

The second placement solves one row only with
\(\max |\mathrm{primal}-\mathrm{dual}|=1.106\times10^{-3}\), above the
registered \(10^{-4}\) `PASS` tolerance; all other rows terminate with a
Clarabel solver failure.  Hence neither placement may enter a fresh formal M
run.  The next training case-design problem must impose AC mechanism,
early-master feasibility breadth, and order-two root-floor compatibility
jointly.  V2 remains retired training evidence, and no numerical fallback is
authorized by this negative result.

Rather than abandon the validated congestion direction, a joint boundary
screen moves toward its numerically milder end and requires physical and
master-width gates simultaneously.  At \(\alpha=1\), placement
\((0,2,5,9)\) with far tap \((1,-4,3,1)\) satisfies

\[
\frac{Q(0)-Q(y^{\mathrm{far}})}{Q(0)}
 = 5.3133\%,\qquad
\frac{Q(y^{\mathrm{early}}_{\min})-Q(y^{\mathrm{far}})}
 {Q(y^{\mathrm{early}}_{\min})}
 = 2.7422\%.
\]

Seven of the first eight and eleven of the first sixteen post-zero master
points are AC feasible.  This candidate therefore preserves a far-tap economic
signal above the intended two-percent M tolerance without relying on a chain
of infeasible oracle calls.  It remains training-only until the unchanged
order-two perspective root floor passes.

The selected boundary candidate solves all \(1067\) registered order-two
anchors without a solver exception, but its maximum audited primal-dual gap is
\(4.74517\times10^{-4}\).  Since this exceeds the frozen \(10^{-4}\)
tolerance, the root status is `SOLVER_WARNING` and the screen is `NO_GO`.
Solvability alone is not substituted for a certified dual-backed floor.
Accordingly, the current high-contrast spatial direction is closed without a
formal V3 scenario set.  The next case family must bound bus multipliers before
AC selection so that physical stress is not purchased by conic numerical
fragility.

The first bounded family uses seven interpretable target-bus groups, four load
levels, and four redistribution amplitudes, with every bus multiplier inside
\([0.45,2.5]\).  Across 112 profiles and six signed far sentinels, its best
far-versus-zero improvement is only \(0.1002\%\).  Moreover, no far sentinel
is AC feasible in a profile where zero is certified infeasible.  Thus grouped
redistribution is physically too smooth for this PST mechanism; no root-floor
or master work is authorized.  The multiplier bounds remain useful, but the
next profile family must permit bus-level spatial variation.

A second bounded family draws 80 seeded, bus-level total-preserving profiles
with final multipliers in \([0.45,2.5]\).  Its best far-versus-zero
improvement is \(0.1107\%\), and again no registered far sentinel restores
feasibility when zero is infeasible.  Hence the missing ingredient is not
randomness but the particular high-contrast spatial pattern.  The next
case-design family preserves that pattern while clipping only its extreme
tails and renormalizing total load; this changes the pressure direction and
directly tests the tradeoff between physical leverage and dual conditioning.

The nine tail-clipped profiles also return `NO_GO`.  Even the least clipped
profile, with multiplier ratio \(11.33\), produces only \(0.0865\%\)
far-versus-zero improvement.  Thus the five-percent effect has no useful
continuous clipping window.  The allowed zero-infeasible setting suggests a
different physical target: for bounded profiles, search coordinate PST taps
for feasibility restoration rather than reuse far vectors calibrated to the
extreme economic profile.  A coordinate far tap that restores AC feasibility
while all smaller coordinate taps fail is both a genuine PST mechanism and an
early factorized-master point.

The bounded zero-infeasible coordinate screen evaluates all 48 one-device
nonzero taps on each of 27 profiles.  None of the \(1296\) coordinate points
is AC feasible.  These zero-infeasible profiles are therefore not near a
single-PST-restorable boundary; their infeasibility is too systemic for a
coordinate phase shift.  The next case-design operation scales total load
back along each fixed spatial pattern and locates the first registered level
where zero changes from feasible to infeasible.  Only those boundary levels
may receive another coordinate restoration screen.

The load-ratio ladder locates 24 registered feasible-to-infeasible zero
transitions, but all \(24\times48=1152\) coordinate taps remain AC infeasible.
This rejects both excessive distance from the boundary and single-device phase
control.  Any bounded restoration mechanism must therefore be a genuinely
joint PST action.  The next screen is limited to six signed, previously
identified multi-PST far vectors at these 24 frozen boundaries; it adds only
144 AC calls and still avoids a Cartesian search.

None of the 144 joint-sentinel solves restores any of the 24 zero boundaries.
The bounded case14 campaign therefore closes with a physical-design
contradiction, not an algorithmic closure:

\[
\begin{array}{ll}
\text{extreme spatial pressure:} &
\text{material far-tap benefit, but order-two dual gate fails},\\
\text{bounded spatial pressure:} &
\text{dual-friendly scale, but no registered PST restoration mechanism}.
\end{array}
\]

No M, B2, or finalizer run is authorized for these bounded profiles.  Further
random sampling would not address the contradiction.  A subsequent case14
design must be sensitivity-guided toward a specific active branch or generator
congestion mechanism and must include the order-two dual gate as a coequal
training constraint from the outset.

The first sensitivity-guided diagnostic confirms that the material case14 PST
effect is not thermal congestion.  At the anchor, the maximum branch loading
is \(75.8\%\) at zero and \(84.9\%\) at the far tap.  The active constraints
are instead

\[
V_{14}=0.94,\quad V_1=V_8=1.06,
\]

together with the reactive limits at buses 3 and 6, and additionally bus 2 at
the far tap.  The far tap shifts approximately \(12.39\) MW toward the cheap
bus-1 generator and \(11.84\) MW away from the expensive bus-2 generator.

Fixed-total-active-load finite differences give the largest absolute-benefit
derivatives at buses

\[
\begin{array}{c|rrrrr}
i&14&4&9&2&13\\ \hline
\partial B/\partial m_i&
2428.84&-1562.99&1421.15&-1314.01&1099.23 .
\end{array}
\]

Thus a new pressure direction should reduce the extreme bus-14 multiplier
only while also removing load from negative-sensitivity bus 4 and transferring
it to positive-sensitivity buses 6, 9, and 13.  This is the first direction
derived from the actual Q/V-constrained mechanism rather than random profile
sampling.

The resulting 27-profile directed funnel completes all 54 zero/far AC solves
without worker failure, but it does not preserve the five-percent economic
gate.  Only six profiles are physical at both taps.  Their best improvement is
\(3.2501\%\), at multiplier ratio \(10.14\); the lowest-ratio physical row has
ratio \(6.49\) and improvement \(1.7609\%\).  The other 21 profiles are
infeasible at both zero and the registered far tap, so this direction also
creates no feasibility-restoration window.

This is `PARTIAL / NOT COMPLETE`: stage 2, the order-two root, M, B2, and the
finalizer were not run.  The next high-information test is not another AC
family.  It applies the unchanged strict order-two Clarabel root-floor gate to
the maximum-benefit and minimum-ratio physical rows.  Those two endpoints test
whether the Q/V-directed reduction actually crosses the numerical
compatibility boundary before further case construction is justified.

Neither endpoint crosses that boundary.  The maximum-benefit endpoint fails
inside the unchanged order-two perspective SOCP after \(275.84\) s, and the
minimum-ratio endpoint fails after \(215.26\) s.  Both outcomes are
`PerspectiveSolverFailure` caused by a Clarabel `SolverError`; neither returns
a finite root floor or audited dual-gap row.  The Q/V-directed family is
therefore frozen as `NO_GO`.

This result also rejects a simple multiplier-ratio explanation: reducing the
positive-load ratio from \(10.14\) to \(6.49\) does not move the root from
failure to `PASS`.  Under the frozen solver architecture, another interpolation
or random load screen is not justified.  The unresolved case14 requirement
remains a jointly physical and order-two-compatible profile, and no claim of
13-tap case14 closure follows from these training experiments.

### Active-congestion design prescreen

The next case14 direction changes the active physical mechanism, not the
optimization architecture.  A training-only DC prescreen uses

\[
 f_\ell =
 \frac{S_{\rm base}}{x_\ell\tau_\ell}
 \left(\theta_i-\theta_j-\phi_\ell\right),\qquad
 A^\top f = p^g-p^d,
\]

with the original generator bounds, linear costs, branch ratings, and
\(\phi_\ell\in[-15^\circ,15^\circ]\) only on four declared cycle branches.
The prescreen is an LP used to rank load-transfer directions and rounded
2.5-degree tap vectors.  It is not part of the Kocuk--Luo model, contributes no
cut or lower bound, and cannot be read by a formal master.

At the original total active load, the cheap bus-1 generator can supply all
\(259\) MW in the DC model, so spatial redistribution alone produces no
generation-cost benefit until a branch reaches its rating.  The zero-feasible
economic-congestion interval is correspondingly narrow: the diagnostic grid
finds only about \(0.4\) MW of expensive bus-2 dispatch before zero loses DC
feasibility.  The scientifically useful target is therefore feasibility
restoration, which is permitted by the revised case definition.

A targeted grid moves load from the bus-2/3/4 side toward the
bus-5/6/9--14 side while preserving total load before applying a common scale.
It retains a profile only when zero is DC infeasible but a rounded 13-position
four-PST vector is DC feasible.  Placement \((0,1,2,7)\) is prioritized because
it is all-cycle and has already executed the unchanged order-two path;
\((0,1,4,8)\) is the physical-control comparator because it directly spans the
1--2--5 loop and the low-rated 4--9 corridor.  Original AC and then the strict
order-two root remain mandatory gates before any formal scenario is created.

The preregistered restoration funnel evaluates 630 profiles and 1260
continuous-placement LPs, obtaining 65 DC restoration points and retaining
nine scale-placement representatives.  All 36 original-AC solves finish
without worker error, but zero, both inward taps, and the far tap are
`INFEASIBLE` for every representative.  Hence the DC-restorable thermal region
lies beyond the AC Q/V feasibility boundary for this load family.

This is another physical `NO_GO`, not a failure of the decomposition.  No
order-two root or master is authorized.  The next admissible active-congestion
test must move to the interior side of the DC boundary: require zero DC loading
near one, require a rounded far tap to relieve that loading by a registered
margin, and only then test whether AC remains feasible and economically
separated.  It must not continue deeper into the already rejected
zero-infeasible ray.

The interior-boundary funnel also returns `NO_GO`.  Its 180 profiles produce 90
DC boundary candidates and nine retained representatives with zero loading
between \(90.1\%\) and \(99.5\%\), but every zero, inward, and far original-AC
solve is infeasible.  Therefore the remote recipient sets consume the Q/V
margin before the active-flow mechanism becomes available, even on the
DC-feasible side.

The remaining physically distinct load direction is selected by reactive-load
content rather than by another random bus set.  Buses 3 and 5 have low
\(Q/P\) ratios and lie on the 1--2--5 active-transfer loop; bus 3 also has local
reactive support.  A diagnostic DC sweep for the recipient pair \(\{3,5\}\)
finds the signed placement/tap

\[
 (k_0,k_1,k_4,k_8)=(-4,-6,-6,-1),
\]

with positive-load multiplier ratios from \(2.37\) to \(6.94\), zero loading
from \(80.8\%\) to \(99.8\%\), and maximum-loading relief from \(2.7\) to
\(16.3\) percentage points over the examined interior.  This low-reactive,
local-corridor family is the final targeted same-factor P/Q case14 screen.  It
must still pass original AC and strict order two; the DC numbers are design
diagnostics only.

The 12-profile low-reactive AC funnel also returns `NO_GO`.  It evaluates one
interior and one boundary point at each load scale from 1.05 to 1.30.  All 48
zero, inward, and far solves are exactly AC infeasible, including the interior
row with multiplier ratio \(2.70\), zero DC loading \(83.5\%\), and far DC
loading \(77.5\%\).  The failure therefore cannot be attributed only to an
extreme multiplier ratio, remote recipients, or high recipient \(Q/P\).

Under the frozen common P/Q multiplier convention, unchanged network, and
unchanged solver architecture, further case14 load reconstruction is closed:

\[
\begin{array}{ll}
\text{Q/V economic family:} &
\text{physical signal, but strict order-two incompatibility},\\
\text{remote active-congestion family:} &
\text{DC signal, but no AC-feasible zero/inward/far point},\\
\text{local low-}Q\text{ family:} &
\text{mild DC signal, but again no AC-feasible point}.
\end{array}
\]

Consequently case14 does not provide a new 4-PST, 13-position physical closure
under the allowed data changes, and no root, M, B2, or formal scenario is
opened.  Existing smaller-domain case14 evidence remains valid for exactness
and theory verification; the publication-scale 13-position physical claim must
rest on a different already-positive network rather than on an
unsubstantiated case14 rerun.

### Realistic-range FORMAL evidence gate

The active realistic-range candidate uses two zero-cost first-stage PST
variables on case30 branches \(0\) and \(5\):

\[
 k_d\in\{-6,-5,\ldots,5,6\},\qquad
 \phi_d=2.5^\circ k_d,\qquad d\in\{1,2\}.
\]

The frozen formal scenario changes only load factors. The PST vector remains a
first-stage discrete decision and enters every second-stage original-AC and
Kocuk relaxation through the existing transformer phase-shift terms. No
selector, fallback, heuristic penalty, tap cost, exhaustive truth table, or
Cartesian master is added.

Within the repository's scenario-type interface, this independent FORMAL
optimization set is encoded as `INTEGRATION`: `TEST` is reserved for
out-of-sample evaluation and is rejected as an optimization input. This is an
interface label, not a change in information scope. The scientific role stays
FORMAL, its factor row and SHA-256 are unchanged, and the runner still forbids
every TRAIN-derived quantity.

For the preregistered single-recipient `14.7%` backup, the formal master reads
only the public network, the placement and physical tap domain, the embedded
FORMAL factor row, and fixed solver budgets. It may not read any TRAIN tap,
objective, LB/UB, cut, state, oracle, checkpoint, AC ranking, or truth. The
external checkpoint monitor is observational: it copies already completed Luo
iterations and oracle counters from the running Python frame and cannot modify
the master, lower/upper bounds, cut pool, spatial tree, branch decision, or
termination rule.

The mathematical closure predicate is strengthened beyond numerical gap:

\[
\begin{aligned}
&\text{strict Luo}=\text{PASS},\quad
\text{integrated Kocuk--Luo}=\text{PASS},\\
&\text{final spatial certificate}=\text{PASS},\quad
0\le UB-LB\le 0.01|UB|,\\
&\max_d |k_d|\ge 4,\quad
\frac{J_{\rm AC}(0)-J_{\rm AC}(k^\star)}{|J_{\rm AC}(0)|}\ge 0.05,\\
&\frac{J_{\rm AC}(0)-J_{\rm AC}(k^\star)}{|J_{\rm AC}(0)|}
\ge 5\frac{UB-LB}{|UB|},\\
&N_{\rm missing\ dual\ leaves}=N_{\rm reference\ failures}
=N_{\rm selection\ failures}=N_{\rm fallback}=0,
\end{aligned}
\]

together with original-AC feasibility/residual/gap, leaf-time-limit,
nonenumeration, and at-most-50-percent combined-access gates. A near-zero tap
or small improvement paired with a large interval is therefore not a
paper-admissible closure even if a solver terminates normally.

The first firewalled single-recipient FORMAL execution makes this predicate
operational: after two completed iterations, one reference construction and
two reference selections have failed. Since these are cumulative counters,
the zero-defect conjunct can no longer be satisfied. The observed far
incumbent `(5,-6)` cannot override the failed conjunct and is not a certificate.
No final spatial or original-AC claim is inferred from that interrupted row.

### Post-formal reference-blocker isolation

The model and proof obligations are unchanged during the post-formal
diagnostic. In particular, every accepted Luo row must still come from a
solver-certified second-stage conic dual, and Kocuk spatial branching, OBBT,
the AC equations, the discrete 13-position PST domain, and all master
tolerances remain fixed. A failed Pareto/reference selection may never be
relabelled as a valid strengthening row. Although the certified baseline leaf
row remains the mathematical correctness anchor, the frozen publication gate
requires zero reference, selection, and fallback defects, so optionality of a
strengthening cannot be used to waive the formal gate.

The old V4 physical pilot identifies the precise candidate numerical failure:

\[
\begin{aligned}
{\cal F}_{\rm incomplete}
  &=\{\texttt{current\_master},
       \texttt{product\_simplex\_core}\},\\
{\cal F}_{\rm selection}
  &=\{\texttt{current\_master:scaling\_min\_linf\_not\_solved},\\
  &\hspace{2.7cm}
       \texttt{product\_simplex\_core:scaling\_min\_linf\_not\_solved}\}.
\end{aligned}
\]

The present two-iteration current-code arm is only a causal reproduction on
the newly frozen case30 single-recipient factor. It uses the same placement
\((0,5)\), \(k_d\in\{-6,\ldots,6\}\), \(2.5^\circ\) step, zero tap cost,
scenario, and solver-backed M construction, with a 900-second wall stop and no
final-certificate claim. Only an exact match to the two sets above, with zero
missing dual leaves, authorizes the counterfactual arm.

The V5 certified-source scaling experiment is not part of the current model.
Its branch diverged from the final/public line at `483fba0`, its old
multi-scenario pilot remained NO_GO, and it was never merged. If conditionally
executed in a detached worktree, its canonical source dual may be used only as
numerical diagonal scaling for the unchanged native reference-weighted KKT
solve. Any reference/selection/fallback failure, missing dual, uncertified row,
or `source_seed_reference_not_solved` rejects it. Even a clean diagnostic
would authorize code review and regression tests only, not a FORMAL result or
a change to the mathematical formulation.

The frozen current-code arm does not reproduce the V4 reason set. It terminates
at its two-iteration limit with

\[
 (k_1,k_2)=(5,-6),\qquad
 [LB,UB]=[5985.384228,\ 7377.643990],\qquad
 g=18.8713\%,
\]

strict Luo and integrated Kocuk--Luo both PASS, zero missing dual rows/leaves,
and zero reference, selection, or fallback failures. It executes only one
pure reference round. Hence the registered implication to V5 is false and the
V5 arm is not authorized.

This result does not erase the defects observed in the earlier FORMAL wrapper
run. The bounded arm intentionally used a two-iteration stop, zero target gap,
a 900-second internal wall, and no certificate reserve; the FORMAL wrapper
used a one-percent target, a 14,400-second internal wall, a certificate
reserve, and no iteration limit. In particular, the core loop skips the
post-iteration reference round once the explicit iteration limit is reached,
whereas the unbounded FORMAL loop may construct that next reference before
starting another oracle. The bounded result therefore falsifies only its
registered same-budget V4 reproduction hypothesis. It is PARTIAL development
evidence, with no final spatial certificate or original-AC audit, and its far
incumbent cannot be called a closure.

One final reason-capture protocol crosses the identified control-flow boundary
without changing the formulation. It permits three completed Luo iterations,
so the second post-iteration pure-reference round is constructed, and restores
the FORMAL one-percent main-oracle tolerance. The internal wall is 1,200
seconds and the final branching certificate remains disabled because the run
cannot make a closure claim. A valid capture requires exactly two reference
rounds, zero missing dual rows/leaves, and count-consistent reason arrays (or a
clean zero-defect path). Its output cannot authorize V5, an algorithm change,
or a FORMAL rerun; it supplies only the missing causal observation needed for
the next decision.

The reason-capture run crosses the boundary and exactly reproduces both V4
selection reasons:

\[
\begin{aligned}
N_{\rm pure\ reference\ rounds}&=2,\\
N_{\rm failed\ rounds}&=1,\\
N_{\rm failed\ selector\ families}&=2,\\
{\cal F}_{\rm selection}
&=\{\texttt{current\_master:scaling\_min\_linf\_not\_solved},\\
&\hspace{1.9cm}
\texttt{product\_simplex\_core:scaling\_min\_linf\_not\_solved}\}.
\end{aligned}
\]

The corresponding incomplete-family reasons are
`current_master` and `product_simplex_core`; missing dual rows and leaves
remain zero. The protocol's automated status is nevertheless
`CAPTURE_INCOMPLETE` because its preregistered count-consistency predicate
incorrectly compares the one round-level failure count with two family-level
reason strings. That predicate is not changed after observing the result.
Thus the raw artifact establishes a repeated numerical selector bottleneck,
but the experiment does not PASS and authorizes neither V5 nor a solver
change.

The existing V5 branch already tested the closest theory-pure response:
using the certified canonical source dual only as numerical scaling for the
unchanged reference-weighted solve. Its old pilot used this seed six times but
still failed one family at `source_seed_reference_not_solved`, produced no
positive unvisited-target lift, and stayed NO_GO. V6 points to the same frozen
commit and contains no later implementation. Repeating or blindly merging V5
would therefore duplicate closed work rather than resolve the present model.

The frozen campaign conclusion is consequently PARTIAL/NO_GO. The formal
publication conjunction fails on reference/selection defects, an
18.8713-percent interval, absent final spatial certification, and absent
independent original-AC audits. The observed far tap and low access fraction
are useful diagnostics only. A new FORMAL run is mathematically unjustified
until a selector numerical reformulation distinct from failed V5 passes
synthetic failure injection, all-pure-tap validity, and the same-factor
two-reference zero-defect regression. The manifest records this state without
changing the Luo--Mehrotra or Kocuk--Luo model.

### Instrumentation boundary for the selector blocker

The next registered action is an observational replay, not a new mathematical
model. Let the existing scaled selector phase be written as

\[
 \min_{\hat z,t}\;c_{\infty}^{\mathsf T}(\hat z,t)
 \quad\text{s.t.}\quad
 A_s(\hat z,t)+s=b_s,\qquad s\in{\cal K}_s,
\]

where \(z=D_z\hat z\), \(D_z\) is the existing cone-block dual scaling, and
the stationarity rows use the existing diagonal scaling \(D_{\rm stat}\).
The trace records numerical summaries of
\(A_s,b_s,c_{\infty},D_z,D_{\rm stat}\) and the returned Clarabel state. It
does not modify any of these objects. In particular, the observer implements
the identity map

\[
 (A_s,b_s,c_{\infty},{\cal K}_s,\tau,T)
 \longmapsto
 (A_s,b_s,c_{\infty},{\cal K}_s,\tau,T)
\]

on solver inputs and returns the same solution object to the existing
control flow. Here \(\tau\) denotes all tolerances and \(T\) the remaining
wall budget.

This preserves every proof obligation: the baseline leaf row is retained,
any added row must still be obtained from the same SOCP dual cone and pass
stationarity, cone, weak-duality, and support audits, and no missing or
uncertified row is accepted. The case remains the physical 13-position PST
model with \(k_d\in\{-6,\ldots,6\}\), \(2.5^\circ\) increments, zero direct
tap cost, first-stage discrete positions, and second-stage AC recourse.
Consequently `TRACE_COMPLETE_REPRODUCED_BLOCKER` means only that the numerical
failure object is fully observed. It is neither a Luo--Mehrotra closure nor a
Kocuk spatial certificate, and it cannot release FORMAL computation by
itself.

The completed trace localizes the defect. In the second reference round the
two requested reference families share the same first phase because
\(c_{\infty}\) and the feasible selector set do not depend on the reference.
For that common program,

\[
\begin{aligned}
\dim(A_s)&=6126\times 5883,\qquad
\operatorname{nnz}(A_s)=238363,\\
\min_{A_{s,ij}\ne0}|A_{s,ij}|&=1.0802\times10^{-21},\qquad
\max_{ij}|A_{s,ij}|=1.1021,\\
\|D_z\|_{\infty}
&=\|D_{\rm stat}\|_{\infty}=1.6716\times10^5.
\end{aligned}
\]

Clarabel returns `NumericalError` after 231 iterations. Its feasibility
residuals are small,

\[
 r_{\rm p}=2.6070\times10^{-13},\qquad
 r_{\rm d}=2.9516\times10^{-13},
\]

but the reported primal--dual objective gap is
\(5.7472\times10^{-5}\), above the existing certified limit
\(10^{-6}\), and the scaled solution contains a component of magnitude
\(4.0549\times10^8\). Thus this point is not a certified optimum of the
minimum-Linf phase. The model must not accept it merely because feasibility
residuals are small, and the certification tolerance is not relaxed.

The admissible next development hypothesis is an exact lexicographic
reparameterization of the existing `reference_dual_feasible` problem. Let
\({\cal D}_{\rm src}^{\le}\) be the unchanged dual-feasible set with the source
weak-duality upper cap and without a source-tightness lower face. First solve

\[
 \rho^\star
 =\max_{z\in{\cal D}_{\rm src}^{\le}}\phi(y^{\rm ref};z)
\]

in the formulation without the coefficient-Linf epigraph. Only if this solve
is certified, impose

\[
 \phi(y^{\rm ref};z)
 \ge \rho^\star-\epsilon_{\rm ref}
\]

and minimize the centered coefficient Linf norm on that certified
reference-optimal face. The certified canonical source dual may define
diagonal variable scales but supplies no row and no fallback. This changes
neither the dual cone nor the value function represented by accepted rows; it
only separates the primary support objective from the ill-conditioned
secondary epigraph. Any failure in either phase remains PARTIAL.

This hypothesis differs from V5, which retained a single weighted
reference-plus-epigraph solve after source scaling. It must be preregistered
and pass forced phase-failure tests, all-pure-tap validity without Cartesian
materialization, and the same-factor two-reference regression before FORMAL
can be considered.

V7 freezes exactly this hypothesis. It does not create an additional selector
or a conditional fallback. For the existing
`reference_dual_feasible` order, the primary feasible set remains

\[
 {\cal D}_{\rm src}^{\le}
 =\left\{z:
 A^\mathsf{T}z+c=0,\ z\in{\cal K}^{\ast},\
 \phi(y^{\rm src};z)\le Q(y^{\rm src})+\epsilon_{\rm obj}
 \right\}.
\]

The phase-1 solution must be solver-certified before its support value can
define a face. Phase 2 accepts a row only after the unchanged postsolve audits.
The source solution and phase-1 solution are numerical scaling references,
not fallback cuts. All other selection orders retain their current equations
and control flow.

The implemented V7 path follows this registration. If
\(\hat z_{\rm ref}\) denotes the phase-1 variable under source-dual scaling
\(D_{\rm src}\), then

\[
 z_{\rm ref}=D_{\rm src}\hat z_{\rm ref}
\]

is used to define a new diagonal scale \(D_{\rm ref}\). The second phase uses
\(\hat z=D_{\rm ref}^{-1}z\) and adds

\[
 \frac{b(y^{\rm ref})^\mathsf{T}z}
      {s_{\rm obj}}
 \le
 \frac{b(y^{\rm ref})^\mathsf{T}z_{\rm ref}
       +\epsilon_{\rm ref}}
      {s_{\rm obj}},
\]

which is equivalent to the registered lower bound on reference support
because the omitted objective constant is identical. The secondary objective
is only the centered coefficient Linf epigraph. This scaling transformation
is invertible on every positive diagonal entry and does not alter the dual
feasible set.

Forced-failure tests confirm that an uncertified phase-1 result produces no
row and no fallback. Solver-backed case5 tests confirm the accepted row is
valid at all nine pure two-PST tap pairs and at the fractional core, while
construction is forbidden from materializing tap vectors. These facts pass
the implementation gate only. They do not establish the same-factor case30
zero-defect condition, an original-AC audit, a final spatial certificate, or a
formal LB/UB closure.

The same-factor V7 regression is therefore a numerical proof-obligation test,
not an optimization-result test. For rounds \(r\in\{1,2\}\) and references
\(j\in\{\text{current},\text{core}\}\), it requires

\[
 \operatorname{status}(z_{rj}^{\rm ref})
 =\operatorname{status}(z_{rj}^{\infty})
 =\text{certified},
\]

with all four returned affine rows passing the unchanged postsolve audits.
The observer stores the returned certificate objects but applies the identity
map to control flow. A PASS only removes the selector blocker on the frozen
factor. It cannot substitute for the later final spatial certificate,
original-AC audit, or LB/UB publication gate.

The completed same-factor regression satisfies this condition for all four
\((r,j)\) pairs. Every primary and secondary phase is `optimal`; the maximum
recorded primary objective gap is \(8.14\times10^{-11}\), and the maximum
stationarity and cone relative residuals are \(3.88\times10^{-10}\) and
\(3.96\times10^{-9}\). All construction, selection, fallback, recovery, and
missing-dual counters are zero. This closes the V7 selector blocker on the
frozen factor.

It does not close the optimization case. After three iterations,

\[
(k_1,k_2)=(5,-6),\qquad
[LB,UB]=[5985.384228,\ 7377.643990],\qquad
g=18.8713\%.
\]

The final spatial and independent original-AC certificates have not run.
Accordingly the next admissible step is a separately frozen FORMAL execution
with its own main/certificate budgets, checkpoint, firewall, and full
publication conjunction.

The transition to FORMAL uses a Boolean/hash gate only. No regression tap,
bound, gap, cut, selected dual, or checkpoint is exposed to the FORMAL
optimizer. This keeps the algorithm-development evidence logically prior to
the run while preserving the FORMAL information firewall.

### V7 FORMAL publication conjunction

The new FORMAL protocol accepts the case only under the conjunction

\[
\begin{aligned}
&S_M=S_{\rm Luo}=S_{\rm KL}=S_{\rm spatial}=\mathrm{PASS},\\
&0\le UB-LB\le 0.01|UB|,\qquad
\max_d|k_d|\ge4,\\
&N_{\rm ref}=6,\quad
N_{\rm ref\ defect}=N_{\rm fallback}=N_{\rm recovery}
=N_{\rm missing\ leaf}=N_{\rm missing\ row}=0,\\
&g_{\rm AC}^{0}\le0.01,\quad
g_{\rm AC}^{k^\star}\le0.01,\quad
r_{\rm AC}^{0},r_{\rm AC}^{k^\star}\le10^{-6},\\
&\Delta_{\rm AC}
=\frac{J_{\rm AC}(0)-J_{\rm AC}(k^\star)}
       {|J_{\rm AC}(0)|}\ge0.05,\qquad
\Delta_{\rm AC}\ge5\frac{UB-LB}{|UB|}.
\end{aligned}
\]

It additionally requires valid CGLP and final-master residuals, clean
leaf/worker audits, positive fractional transfer, zero tap cost,
nonenumeration, and combined access at most one half of the analytical
169-vector domain. With \(2.5^\circ\) per position,
\(\max_d|k_d|\ge4\) excludes a near-zero closure by requiring at least a
10-degree shift. The improvement and benefit-to-gap inequalities exclude a
nominally converged but scientifically weak PST case.

The firewalled wrapper reconstructs the frozen single-scenario measure from
the sanitized bus multipliers and also verifies its complete optimizer
scenario-set fingerprint. The fingerprint includes descriptive generator
metadata in addition to the physical factor, so those labels are frozen
exactly; they expose no tap, bound, cut, or optimizer state.

The first full V7 FORMAL execution does not satisfy the conjunction above. At
reference round five it records a baseline CGLP construction failure and six
`current_master` reference-selection failures, so the zero-defect condition is
irreversibly false. The run is stopped before final spatial certification and
before the two independent original-AC audits. Its far incumbent and
nonenumerative access count are therefore diagnostics only; they provide
neither a certified objective interval nor evidence of physical PST benefit.

The independent dual-recipient FORMAL backup changes only the exogenous
single-scenario load multiplier row. It preserves the same first-stage
13-position variables, \(2.5^\circ\) step, zero direct PST cost, AC recourse,
Luo master, Kocuk spatial relaxation, parametric OBBT, valid dual-cut rules,
resource budgets, and publication conjunction. No predecessor tap, bound,
cut, failure reason, or AC state enters this second FORMAL master.

The dual-recipient backup also fails the zero-defect conjunction, at reference
round four. It records incomplete current-master/product-core families, one
current-master reference-first failure, and two product-core dual-cone
failures. Thus two independent FORMAL measures reproduce the higher-level
later-round reference blocker, although their exact numerical reason multisets
are different. Neither interrupted row supplies a final spatial certificate
or independent original-AC benefit audit, and neither is a completed case.

### Post-FORMAL V7 trace boundary

The next registered task is observational and makes no change to this model.
For `reference_dual_feasible`, it labels and records the two existing conic
programs exactly:

\[
\begin{aligned}
z^{\rm ref}
&\in\arg\max_{z\in\mathcal D(y^a)}
       q(y^{\rm ref};z),\\
z^{\rm sel}
&\in\arg\min_{z\in\mathcal D(y^a)}
       \lVert \alpha(z)\rVert_\infty
\quad\text{s.t.}\quad
q(y^{\rm ref};z)\ge
q(y^{\rm ref};z^{\rm ref})-\varepsilon_{\rm ref}.
\end{aligned}
\]

The first program has no \(L_\infty\) epigraph; the second minimizes that norm
only on the certified reference-optimal face. The observer records solver and
postsolve certificates and applies the identity map to every input and output.
It does not accept an uncertified row, relax a tolerance, invoke a fallback,
or alter a cut, bound, tap, or branching decision.

This diagnostic can support only a later mathematical choice. A solver-scale
reformulation would still require equivalence proof, focused tests, and a new
freeze. If the optional reference strengthening cannot return certified rows,
a separately frozen baseline-only strict-Luo arm may be studied because the
Luo validity argument rests on valid optimal node duals, not on a Pareto
selector. That arm must not be introduced as an in-run fallback and must still
meet every spatial, AC, gap, far-tap, benefit, and nonenumeration publication
gate.

The completed trace does not authorize such a reformulation. At the later
current-master reference, the first problem above returns solver status
`DualInfeasible` with no certified objective and a scaled variable of magnitude
\(3.37\times10^8\). This is consistent with a recession direction in the V7
set after removal of the source-tightness lower face, but the experiment did
not retain and independently certify a recession ray. It is therefore recorded
as solver-reported primal unboundedness, not as a proved property of the exact
conic program.

At the product-simplex core, both conic solves pass their solver-field
certification, but reconstruction gives

\[
r_{\rm stat}^{\rm rel}=8.20\times10^{-9},\qquad
r_{\mathcal K^\ast}^{\rm rel}=1.2524\times10^{-6}
>10^{-7}.
\]

The selected dual is consequently rejected. Increasing the cone tolerance
would weaken the validity audit and is not an admissible repair.

The baseline-only preflight now under consideration is a different
preregistered algorithmic arm, not conditional recovery:

\[
N_{\rm ref}^{\max}=0.
\]

All full-oracle Kocuk leaves, valid node duals, CGLP aggregation, parameterized
OBBT, factorized master variables, and original AC recourse remain unchanged.
Only the optional between-oracle reference separation block is absent from the
start. A short preflight must first show clean dual accounting and credible
bound progress; otherwise no long FORMAL budget is spent.

For the frozen preflight, credibility is the conjunction

\[
\begin{aligned}
&g_{\rm M}\le0.05,\qquad \max_d|k_d^\star|\ge4,\qquad
N_{\rm ref}=0,\\
&N_{\rm missing\ leaf}=N_{\rm missing\ row}
=N_{\rm CGLP\ defect}=N_{\rm leaf\ defect}=0,\\
&S_{\rm AC}(0)=S_{\rm AC}(k^\star)=\mathrm{PASS},\qquad
\Delta_{\rm AC}\ge0.05,\\
&\frac{\Delta_{\rm AC}}{g_{\rm M}}\ge2,\qquad
\frac{N_{\rm touched}}{169}\le0.20.
\end{aligned}
\]

The factor-of-two benefit/gap test is only a preflight decision gate. Any
subsequent FORMAL holdout must still satisfy the stronger publication
condition \(\Delta_{\rm AC}/g_{\rm M}\ge5\), final spatial certification, and
all remaining zero-defect gates. The exact unused \(14.70\%\) holdout remains
outside the preflight runtime and cannot be executed unless every condition
above passes.

The baseline-only result satisfies all validity and physical conditions but
not the bound conditions:

\[
k^\star=(2,6),\qquad
[LB,UB]=[6061.143461,6965.187798],\qquad
g_{\rm M}=12.9795\%,\qquad
\Delta_{\rm AC}=16.8335\%.
\]

Thus \(\Delta_{\rm AC}/g_{\rm M}=1.2969<2\). The lower bound is nearly constant
from iterations 6 through 18, while the AC incumbent remains materially
better than zero. This separates a lower-bound transfer bottleneck from an
uninteresting physical case.

The next admissible isolation uses the already implemented `fractional`
partition-transfer mode. In that arm, the direct reanchoring subproblems
generate valid CGLP rows at the product-simplex core, block faces, and current
master point. The source-reference branch is disabled:

\[
\texttt{include\_source\_reference}=\mathrm{false}.
\]

Consequently no `reference_dual_feasible` Pareto selector is invoked. This is
not a fallback and does not accept a row from a failed V7 solve; it is a
predeclared family ablation of direct valid reanchoring. It must show positive
fractional rows, zero construction/dual defects, improved gap, material AC
benefit, and nonenumeration before the unused holdout can be considered.

### Fractional-only preflight decision model

The fractional-only arm fixes, before optimization,

\[
 \texttt{partition\_transfer\_mode}=\texttt{fractional},\qquad
 R_{\max}=6,\qquad
 p_{\rm face}=p_{\rm reanchor}=1,\qquad
 \texttt{include\_source\_reference}=\mathrm{false}.
\]

At each registered reference round, the existing solver-backed procedure may
add only certified direct-reanchoring rows from the product-simplex core,
order-one block faces, and the current master point. Let
\(N_{\rm frac}\), \(N_{\rm base}\), and \(N_{\rm Pareto}\) denote accepted
fractional, current-master baseline, and source-reference Pareto rows. Let
\(N_{\rm selcall}\) be the identity observer's selector-call count. The
algorithm-family identity condition is

\[
 R=6,\qquad
 N_{\rm frac}>0,\qquad N_{\rm base}>0,\qquad
 N_{\rm Pareto}=N_{\rm selcall}=0.
\]

All reference construction/selection/fallback/recovery counters and all
reanchor solver-recovery counters must be zero. This prevents an implicit
return to V7, an in-run fallback, or acceptance of a numerically repaired row.
The ordinary Luo--Kocuk validity conjunction remains unchanged:

\[
\begin{aligned}
&S_{\rm Luo}=S_{\rm KL}=\mathrm{PASS},\qquad
0\le LB\le UB,\qquad g_{\rm M}\le0.05,\\
&N_{\rm missing\ leaf}=N_{\rm missing\ row}
=N_{\rm CGLP\ defect}=N_{\rm leaf\ defect}
=N_{\rm worker\ defect}=0,\\
&\max_d|k_d^\star|\ge4,\qquad
S_{\rm AC}(0)=S_{\rm AC}(k^\star)=\mathrm{PASS},\\
&\Delta_{\rm AC}\ge0.05,\qquad
\Delta_{\rm AC}/g_{\rm M}\ge2,\qquad
N_{\rm touched}/169\le0.20 .
\end{aligned}
\]

The PST variables still have
\(\mathcal K=\{-6,\ldots,6\}\), \(2.5^\circ\) per position, and zero direct
cost. A preflight PASS is only a decision to freeze an independent FORMAL
holdout. It is not a final spatial certificate and cannot satisfy the
publication claim by itself.

The fractional-only preflight does not satisfy this conjunction. Its
algorithm-family counters are

\[
\begin{aligned}
R&=6,&
N_{\rm frac}&=27,&
N_{\rm base}&=6,&
N_{\rm Pareto}&=N_{\rm selcall}=0,\\
N_{\rm ref\ defect}&=0,&
N_{\rm reanchor\ recovery\ attempt}&=1,&
N_{\rm reanchor\ recovered\ row}&=1.
\end{aligned}
\]

Thus source-reference selection is genuinely absent, but the stronger claim
that the direct reanchoring path used no solver recovery is false. The
predeclared zero-recovery condition rejects the arm.

The independent bound and physical conditions are

\[
\begin{aligned}
k^\star&=(4,2),&
[LB,UB]&=[6065.593761,\ 6733.858821],\\
g_{\rm M}&=9.92395\%,&
\Delta_{\rm AC}&=19.5957\%,&
\Delta_{\rm AC}/g_{\rm M}&=1.97458.
\end{aligned}
\]

Both original-AC audits pass, and \(\max_d|k_d^\star|=4\) meets the 10-degree
far-tap gate. The result therefore does not reject PST value. It rejects the
registered algorithm arm because \(g_{\rm M}>5\%\),
\(\Delta_{\rm AC}/g_{\rm M}<2\), and the reanchor recovery count is positive.
No final spatial certificate was requested in this development preflight, so
the result is `PARTIAL/NO_GO` and cannot release the unused FORMAL holdout.

### Current certified claim boundary

The accumulated evidence supports only the following bounded statement:

\[
\begin{gathered}
\text{strong far-tap original-AC value on the development factor},\\
\text{but no registered path satisfying all reference, bound, recovery,}\\
\text{final-spatial, and FORMAL information-firewall gates.}
\end{gathered}
\]

The two V7 FORMAL factors fail the six-round zero-reference-defect condition.
The selector-free baseline and fractional arms then fail the preregistered
development bound gate, and the fractional arm additionally fails its
zero-reanchor-recovery condition. These failures are evidence about the
current formulations and frozen budgets, not an impossibility theorem for all
future decompositions.

Accordingly, the unused \(14.70\%\) factor remains an unread FORMAL holdout.
There is no final spatial certificate, no valid sub-one-percent FORMAL
interval, and no FORMAL original-AC benefit audit for it. The case and project
therefore remain incomplete.

### One-shot case30 spatial-backup decision model

The stopped single-scenario campaign does not authorize reopening its unused
holdout or selecting a higher transfer share after observing results. A new
four-scenario backup instead freezes an independent spatial perturbation
conditional on the already fixed TRAIN physical direction. Let
\(\bar\xi\) be the `12.5%` two-recipient load-factor vector and let
\(\zeta_s\), \(s=1,\ldots,4\), be the first four draws from frozen seed
`2026072409` satisfying

\[
 0.8\le \zeta_{is}\le1.2,\qquad
 \sum_i P_i^d\zeta_{is}=\sum_i P_i^d .
\]

The formal factors are fixed before optimization as

\[
 \xi_s=0.95\bar\xi+0.05\zeta_s,\qquad
 p_s^0=\frac14,\qquad
 \mathcal P=\left\{p\ge0:\mathbf1^\top p=1,\
 \lVert p-p^0\rVert_1\le0.1\right\}.
\]

The same \(\xi_{is}\) multiplies \(P_i^d\) and \(Q_i^d\), so every bus power
factor and the total active load are preserved. The PST model remains

\[
 k_d\in\{-6,\ldots,6\},\qquad
 \phi_d=2.5^\circ k_d,\qquad C_d(k_d)=0,
\]

for branches \(d\in\{0,5\}\). No topology, generator, cost, voltage, or thermal
datum changes.

Before a heavy decomposition solve, original AC supplies scenario lower and
upper objective bounds \(L_s(k)\) and \(U_s(k)\). Define robust bounds

\[
 \underline Q(k)=\max_{p\in\mathcal P}\sum_s p_sL_s(k),\qquad
 \overline Q(k)=\max_{p\in\mathcal P}\sum_s p_sU_s(k).
\]

For the predeclared zero, far, and inner sentinels
\(k^0=(0,0)\), \(k^f=(4,0)\), and \(k^i=(3,1)\), the compatibility gate is

\[
\begin{aligned}
&S_{\rm AC}(k^0)=S_{\rm AC}(k^f)=S_{\rm AC}(k^i)=\mathrm{PASS}
  \quad\text{in all four scenarios},\\
&\frac{\underline Q(k^0)-\overline Q(k^f)}
        {|\overline Q(k^0)|}\ge0.05,\qquad
\frac{\underline Q(k^i)-\overline Q(k^f)}
        {|\overline Q(k^i)|}\ge0.02 .
\end{aligned}
\]

These are conservative bound comparisons, not comparisons of two uncertified
incumbents. Failure forbids M and forbids resampling or tolerance relaxation.
The sentinel values are not passed to the formal master.

If AC passes, the already frozen heavy template uses strict Luo--Mehrotra with
solver-backed Kocuk spatial leaves, parameterized OBBT, and valid leaf-dual
CGLP rows. Optional between-oracle reference separation is absent from launch:

\[
 N_{\rm ref}^{\max}=0,\qquad
 \texttt{partition\_transfer\_mode}=\texttt{baseline}.
\]

The formal initial vector is independently fixed at zero. The total wall
budget is \(18000\) seconds, including a \(3600\)-second final spatial
certificate reserve. A publication-admissible outcome requires

\[
\begin{gathered}
S_{\rm Luo}=S_{\rm KL}=S_{\rm spatial}=S_{\rm AC}=\mathrm{PASS},\quad
0\le LB\le UB,\quad g_{\rm M}\le0.01,\\
\max_d|k_d^\star|\ge4,\quad
\Delta_{\rm AC}\ge0.05,\quad
\Delta_{\rm AC}/g_{\rm M}\ge5,\\
N_{\rm missing\ leaf}=N_{\rm missing\ row}
=N_{\rm CGLP/leaf/worker/reference\ defect}=0,
\end{gathered}
\]

plus zero direct tap cost and no Cartesian truth materialization. Combined
tap access at most \(30\%\) is a preregistered performance gate demonstrating
behavior away from enumeration; it does not replace any correctness
certificate. At this checkpoint only the scenario rows and protocol are
frozen. No AC or M claim has yet been established.

The AC gate has now been executed. The zero and far robust intervals are

\[
\begin{aligned}
[\underline Q(k^0),\overline Q(k^0)]
  &=[8286.475368,\ 8368.839615],\\
[\underline Q(k^f),\overline Q(k^f)]
  &=[6582.239111,\ 6645.778866].
\end{aligned}
\]

Thus the conservative zero-to-far improvement is

\[
\frac{8286.475368-6645.778866}{8368.839615}
=19.6048\%,
\]

well above the physical-value gate. All eight contributing AC rows are
physical and within \(1\%\).

The inner sentinel cannot supply the second required certificate. Three
scenarios close within \(1\%\), but the first frozen draw terminates at
\(300\) seconds with

\[
[L_1(k^i),U_1(k^i)]
=[5638.124582,\ 6818.218982],\qquad
g_1(k^i)=17.3080\%.
\]

Its balance residual is \(7.14\times10^{-13}\) MVA and its limit violation is
zero, so the incumbent is physical. Physical feasibility alone does not make
its objective a certified lower bound. Consequently
\(\underline Q(k^i)\) is not available under the frozen tolerance and the
far-over-inner inequality is unproved. The incumbent-only margin of
\(2.5291\%\) is diagnostic, not evidence.

The strict conjunction therefore returns `NO_GO`. The sanitized release gate
forbids the heavy M process; no Luo iteration, spatial certificate, or formal
LB/UB interval is generated for this four-scenario row. The same seed cannot
be retried, extended, resampled, or admitted under a relaxed gap. Current
claim scope is now:

\[
\text{material certified far-tap original-AC value, but failed formal-AC
release and no formal decomposition closure.}
\]

### Exhaustion boundary for the current theory-pure 13-position campaign

For the active two-PST problem, the exact fractional re-anchor order satisfies

\[
 r_f\le P-1=1,\qquad
 N_{\rm face}(1)=1+13+13=27.
\]

All 27 strictly fractional rows were generated in the frozen
fractional-only arm. Setting \(r_f=2\) would fix both selector blocks and
produce \(13^2=169\) pure tap points. It is therefore a Cartesian truth
construction, not a permitted nonenumerative continuation. Global pOBBT,
all-\(y\) leaf rows, current-master baselines, and the inherited-partition
CGLP are already active; the remaining gap cannot honestly be described as a
missing invocation of those mechanisms.

The optional perspective prepass is also not an untested theory object. Its
prior case30 gate completed six rounds, 30 scenario rows, and six complete
ambiguity bundles without moving the lower bound from
\(4203.7950254764\). It remains a valid acceleration, but repeating it after
the current factor outcomes would be a retune of a closed mechanism.

Luo--Mehrotra Algorithms 3--4 define a different, complete pure-cutting-plane
oracle: parametric and cone-supporting inequalities must solve each
second-stage MICP to the required objective before aggregation. The current
pOBBT and all-\(y\) supports are valid globally parameterized inequalities,
but they are not a complete implementation of that oracle or its finite
convergence proof for the nonconvex PST--AC spatial formulation. Such a path
would be a new algorithm and requires a fresh mapping, validity proof,
regression suite, and frozen protocol. It is not enabled or claimed in the
current model.

The resulting evidence boundary is strict. Case14's realistic four-PST
formal M row selects zero and leaves a \(26.35\%\) gap; its independent far
tap is original-AC infeasible. Case57's realistic two-PST physical screens
return two `NO_GO` decisions. Legacy case118 uses \(1^\circ\), not
\(2.5^\circ\), positions and its far B2 incumbent improves zero by only
\(0.482741\%\). Therefore no audited alternative currently satisfies the
joint realistic-range, far-tap, material-value, firewall, and full-certificate
requirements. Manifest V5 records this as a reproduced blocker, not a case or
project completion claim.

### Certified optimal separation inside the inherited leaf-dual/CGLP family

The next DEVELOPMENT question is narrower than a new cut family and narrower
than global optimization over all possible inequalities. Freeze a pure
product-simplex challenger \(\bar y\), the completed inherited Kocuk leaf
partition \(\mathcal L\), the existing all-\(y\) parameterized leaf-SOCP dual
feasible sets \(\mathcal D_\ell\), and the ordinary Luo CGLP. For leaf
\(\ell\), a conic-dual point \(z_\ell\in\mathcal D_\ell\) gives the globally
valid affine support

\[
 q_\ell(y;z_\ell)=d_\ell(y)-b_\ell(y)^\top z_\ell.
\]

The family-optimal pointwise separation value is

\[
 S^\star(\bar y)=
 \max_{\substack{z_\ell\in\mathcal D_\ell\\
                  (\pi,\pi_0,\sigma,\gamma)\in\mathrm{CGLP}(z)}}
 \{\pi^\top\bar y+\pi_0\}.
\]

This is not called a globally optimal cut: its partition, dual feasible sets,
affine row form, and CGLP are all fixed. The joint problem is a conic-linear
program because the node-row coefficients and constants are affine in
\(z_\ell\), while the CGLP domination constraints are linear.

For the registered diagnostic, \(\bar y\) is a pure one-hot vector. It is an
extreme point of the product of PST selector simplices. Therefore a convex
combination representing \(\bar y\) cannot use any different first-stage
point. If

\[
 \mathcal A(\bar y)=
 \{\ell\in\mathcal L:\bar y\in R_\ell\},
\]

then the exact CGLP value at that point is the minimum support over the active
leaf regions:

\[
 \max_{\mathrm{CGLP}}\{\pi^\top\bar y+\pi_0\}
 =\min_{\ell\in\mathcal A(\bar y)}q_\ell(\bar y;z_\ell).
\]

The leaf dual feasible sets are independent, so the joint maximum is
equivalent to the layered solve

\[
 S^\star(\bar y)
 =\min_{\ell\in\mathcal A(\bar y)}
   \max_{z_\ell\in\mathcal D_\ell}
     q_\ell(\bar y;z_\ell).
\]

Inactive leaves retain their existing certified production rows. Their choice
cannot affect support at the extreme challenger. For each active leaf, the
primary `reference_dual_feasible` conic solve minimizes
\(b_\ell(\bar y)^\top z_\ell/\alpha_\ell\). If Clarabel reports primal and
dual objectives \(p_\ell,d_\ell^{\rm conic}\), respectively, then a feasible
row gives the support lower bound while

\[
 U_\ell =
 d_\ell(\bar y)-\alpha_\ell d_\ell^{\rm conic}
\]

is the solver-backed support upper bound. The partition upper bound is
\(\min_{\ell\in\mathcal A(\bar y)}U_\ell\). The certified CGLP row and the
retained production CGLP row give the family lower bound. Every reported
interval must also pass stationarity, cone, source weak-duality, CGLP
domination, extreme-point identity, and no-fallback/no-recovery checks.

The first solver-backed case5 ablation uses eight inherited leaves and the
same pure source/challenger \((0,0)\). It gives

\[
\begin{aligned}
S_{\rm old}&=15004.029880406415,\\
S^\star_L&=15004.029880406415,\\
S^\star_U&=15004.030030415826,\\
[S^\star_L-S_{\rm old},S^\star_U-S_{\rm old}]
&=[0,\ 0.000150009411].
\end{aligned}
\]

The relative optimality gap is \(9.998\times10^{-9}\), all numerical
certificates pass, no Cartesian tap product is formed, and the pointwise
master envelope cannot decrease because both old and new valid rows are
retained. This is a certificate-layer result, not evidence of stronger cuts:
the old case5 production CGLP is already inside the family-optimal interval.

The case30 diagnostic freezes

\[
\bar k=(5,-3),\quad
E=6065.593761424793,\quad
T=6397.165880054511,\quad
L_{\rm sp}=6758.672137374275.
\]

It must separately report \(S_{\rm old}\), \([S^\star_L,S^\star_U]\), the
lift interval relative to \(S_{\rm old}\), and the master-lift interval
relative to \(E\). Cut strength is said to increase only if
\(S^\star_L>E\). The current historical result and checkpoint contain the
iteration-level \(E\), \(L_{\rm sp}\), and challenger but do not contain the
complete inherited leaf bounds/cuts required to reconstruct the frozen CGLP.
Re-running the completed fixed-\(y\) Kocuk solve merely to recreate that
partition is forbidden. Until the exact snapshot is found, case30 is
`PARTIAL_NUMERICAL_BLOCKER_MISSING_INHERITED_PARTITION`; no conclusion about
family sufficiency or insufficiency follows.

The hash-locked input gate audited six historical result/checkpoint candidates,
found zero complete persisted partition records, and launched no solver.
Its result is
`PARTIAL_NUMERICAL_BLOCKER_MISSING_INHERITED_PARTITION` with SHA-256
`cb207171...04bc7f02`. Consequently \(S_{\rm old}\),
\([S^\star_L,S^\star_U]\), and the case30 lift fields remain undefined rather
than being imputed from \(E\) or \(L_{\rm sp}\).

A subsequent read-only recovery audit searched all 575 commits reachable from
all refs, all local branches, the empty stash, the sole worktree, and 195
unreachable blobs. No `case30_13tap` JSON in reachable history contains a
partition record. The only six case30 JSON objects with complete leaf records
belong to a different \([0,17]\) PST placement, a different scenario
fingerprint, and a three-position tap domain; no unreachable object contains
the required \([0,5]\) partition. These objects are therefore not admissible
substitutes for the frozen iteration-20 snapshot. The recovery audit leaves
the same blocker and all \(S^\star\) fields undefined without launching a
solver.

If a future exact snapshot proves \(S^\star_U<T\), changing only the PST
encoding is not a strengthening. In particular, introducing a separately
named

\[
\delta_p=\Delta_p\sum_k k\,y_{p,k}
\]

would merely duplicate the existing phase-shift affine image. A linear cut
\(a_p+b_p\delta_p\) maps to the structured one-hot coefficients
\(\beta_{p,k}=a_p+b_p\Delta_pk\), which are a subfamily of the general
one-hot affine coefficients already permitted by the master. For one PST,
one-hot and complete cumulative/unary encodings are linearly invertible, so a
complete affine-row mapping has the same projection. Scalar-integer or
ordinary logarithmic-bit affine cuts are likewise a subfamily and normally
weaken the fractional relaxation.

Cross-PST interaction variables could be stronger, but a
\(13\times13\) joint selector explicitly materializes all 169 tap combinations
and remains prohibited. Only after certified family insufficiency activates
the branch, the eligible theory directions are a globally valid sin/cos or
branch-flow envelope that strictly tightens the existing local-tap
perspective model, or a nonenumerative physics-aware cycle-aggregate/cross-PST
interaction cut with global-validity proof and a strict separation example
against the additive one-hot family. None is mixed into the current
\(S_{\rm old}\)-versus-\(S^\star\) gate.

### Independent B2 global-lower-bound diagnostic on the consumed factor

The missing inherited partition prevents the registered case30
\(S_{\rm old}\)-versus-\(S^\star\) calculation, but it does not authorize
reconstructing that partition or changing cut families. The explicitly
second-priority diagnostic instead asks a different question on the already
consumed `12.25%` DEVELOPMENT factor:

\[
 \min\{Q_{\rm B2}(y,x): y\in
 \Delta_{13}\times\Delta_{13},\ x\in\mathcal X_{\rm B2}(y)\}.
\]

Here B2 is the existing direct factorized MISOCP with pOBBT, two independent
13-position one-hot blocks, zero tap cost, and \(2.5^\circ\) per position.
It has 26 selector binaries. The analytical count \(13^2=169\) is metadata;
the solver path does not construct a list of tap pairs and does not call B1.
The phase shift remains the already implemented affine one-hot image, not a
new variable or strengthening.

Let \([L_{\rm B2},U_{\rm B2}]\) be the solver's global best bound and best
feasible relaxation incumbent, with either endpoint possibly absent. The
frozen target is

\[
 T=6397.165880054511.
\]

The decision rule is interval-valid:

\[
\begin{array}{ll}
L_{\rm B2}\ge T
  &\Rightarrow \texttt{PASS\_B2\_GLOBAL\_LB\_AT\_LEAST\_TARGET},\\
U_{\rm B2}<T
  &\Rightarrow \texttt{NO\_GO\_B2\_GLOBAL\_RELAXATION\_BELOW\_TARGET},\\
\text{otherwise}
  &\Rightarrow \texttt{PARTIAL\_B2\_THRESHOLD\_INTERVAL\_UNRESOLVED}.
\end{array}
\]

For minimization, a final Gurobi best bound alone is a valid PASS certificate
even when no incumbent has yet been produced. In that bound-only case the
benchmark and AC fields remain null, and the result is not a complete B2
comparator. The registered `BestBdStop` is \(T+10^{-3}\), so the solve may
stop as soon as the scientific question is certified rather than spend the
remaining budget improving an irrelevant gap.

The total decision budget is 10,800 seconds: 1,800 seconds for pOBBT, 8,400
seconds for the MISOCP, 300 seconds for AC recovery if an incumbent exists,
and 300 seconds of overhead, with four solver threads and relative-gap
tolerance \(10^{-4}\). A 30-second checkpoint records elapsed time, stage,
LB/UB/gap, node counts, and certificate state from the native solver log.
The runtime reads only the hash-locked protocol, sanitized consumed factor,
public case30 network, and frozen B2 implementation. It reads no M result,
tap, cut, LB/UB, checkpoint, oracle, warm start, old cutoff, TRAIN truth, or
`14.70%` holdout.

This diagnostic localizes only the base selector/global-relaxation layer. It
does not produce \(S^\star\), assess inherited-leaf expressivity, run strict
Luo or integrated Kocuk--Luo, open FORMAL evidence, or authorize a new
encoding/cut family/case. Those conclusions remain blocked until their own
registered evidence exists.

The registered run terminates by `BestBdStop` with

\[
 [L_{\rm B2},U_{\rm B2}]
 =[6431.118356809845,\ 6624.412570414],
\qquad L_{\rm B2}-T=33.952476755334.
\]

All six identity checks pass: the consumed factor and scenario fingerprints
match, the model has 26 factorized selectors, no Cartesian tap product or
exhaustive truth path is active, the native final summary is present, and no
runtime error occurs. The MISOCP explores 492 nodes in 30.06 seconds after
injecting 4,428 valid parametric-OBBT rows. Thus the preregistered interval
decision is `PASS_B2_GLOBAL_LB_AT_LEAST_TARGET`.

That label must not be confused with a closed B2 comparator. The relaxation
selects \((2,-2)\); original AC recovery is feasible with objective
\(7814.576653761906\), balance residual
\(6.32\times10^{-13}\) MVA, and zero limit violation. The resulting physical
LB/UB gap is \(17.70356\%\), so the benchmark row remains `PARTIAL`.

After the firewalled B2 run finishes, comparison with the already archived M
envelope gives

\[
 L_{\rm B2}-E
 =6431.118356809845-6065.593761424793
 =365.524595385052.
\]

The base factorized B2 layer can therefore support the five-percent target on
this consumed factor while the current M envelope cannot. This is not enough
to classify the inherited cut family: without the missing partition and
\(S^\star\), expressivity loss and implementation/separation loss remain
undefined.

The native log also records a matrix-coefficient range from \(10^{-13}\) to
\(8\times10^3\) and a maximum incumbent constraint violation of
\(6.7893\times10^{-5}\), above the requested \(10^{-8}\) feasibility
tolerance. The registered automatic decision remains PASS exactly as frozen,
but these warnings are retained rather than hidden. Before using the bound as
a stronger paper-grade numerical statement, one single preregistered
math-equivalent `NumericFocus=3` repeat must corroborate the threshold. It may
not use a warm start, old bound cutoff, M state, holdout data, Cartesian
enumeration, or a search over solver settings.

The numerical repeat retains the identical B2 feasible region and objective.
`NumericFocus=3` is passed only as an optional Gurobi solve parameter; when it
is absent, the production call emits no `NumericFocus` option and follows the
previous path. The repeat accepts a threshold conclusion only if the native
log contains `NumericFocus 3`, model fingerprint `0x8551307b`, a final
summary, and no `Numerical trouble encountered`, `Numeric error`, unscaled
primal violation, or unscaled dual violation. If a relaxation incumbent is
present, its explicitly logged maximum constraint violation must not exceed
\(10^{-6}\). A bound-only PASS remains possible because no incumbent is
needed to establish a minimization lower bound.

The threshold, `BestBdStop`, pOBBT/MISOCP/AC budgets, four-thread cap, factor
and scenario fingerprints, and non-Cartesian identity gates are copied
unchanged. The repeat reconstructs pOBBT independently and reads neither the
first B2 result/log/tap/bound nor any M or holdout artifact. Regardless of
outcome, a second solver-setting arm is forbidden. A case5 solver-backed
smoke records `NumericFocus=3`, a native model fingerprint and final summary,
no fatal numerical marker, and no logged constraint violation.

The one-shot repeat passes every registered numerical identity gate. It
reconstructs the same 4,428 pOBBT rows, produces the same model fingerprint
`0x8551307b`, and reports

\[
 [L_{\rm B2}^{\rm NF3},U_{\rm B2}^{\rm NF3}]
 =[6601.649489201996,\ 8671.503937462],
\qquad
L_{\rm B2}^{\rm NF3}-T=204.483609147485.
\]

The final log records `NumericFocus 3`, `USER_OBJ_LIMIT`, no fatal numerical
marker, and no maximum-constraint-violation warning. Together with the first
run, the minimum corroborated solver lower bound is
\(6431.118356809845>T\). The different early-stop bounds and relaxation
incumbents do not define different mathematical models; both logs contain
the identical model fingerprint, selector count, pOBBT-row count, and frozen
scenario identity.

The repeat's relaxation incumbent selects \((-6,-6)\), but original AC
recovery produces no finite upper bound or admissible residual record.
Consequently this far tap provides no evidence of physical PST benefit, and
the repeat's full B2 row is `PARTIAL`. It cannot be used to answer the user's
far-over-zero or far-over-inner physical gates.

The resulting diagnostic-tree state is therefore:

\[
\text{B2 base layer reaches }T
\quad\land\quad
S^\star\text{ unavailable because the exact inherited partition is absent}.
\]

Thus the base-relaxation-limited branch is rejected for this factor, but the
leaf-family expressivity and implementation/separation branches remain
unclassified. A second numerical-parameter arm, adaptive pair reference, new
case recomputation before the \(S^\star\) gate, or a new cut family is not
authorized.

Manifest V6 freezes this exact diagnostic state. It supersedes V5 without
altering any older result, protocol, holdout firewall, or release gate. The
only scientifically eligible unblocker is an already-existing exact
iteration-20 partition snapshot matching case30 branches \((0,5)\), scenario
fingerprint `2a5f702b...`, and challenger \((5,-3)\). It must include complete
leaf bounds, cycle rows, node-local pOBBT/feasibility rows, production leaf
duals, and the production CGLP row. If no such snapshot is supplied, the
model remains `PARTIAL`; no reconstruction solve, new encoding, interaction
cut, case search, or FORMAL holdout follows from the current evidence.

The requested 12-hour campaign uses its registered true-blocker exception:
both authorized B2 tasks terminate by their success rules, while the
higher-priority \(S^\star\) task is blocked by a repository-wide audited
missing input. Continuing compute solely to fill elapsed time would either
repeat closed work or violate an explicit decision gate. Manifest V6 SHA-256
is `2d627a35...90ba73`; case and project completion remain false.

## Case30 Partition-Independent Common-Core \(S^\star\) Bracketing

The missing inherited partition prevents the exact production ablation, but
it does not force every numerical statement about \(S^\star(y^m)\) to remain
null.  A weaker parameterized complete-recourse model can provide a certified
lower bound without reconstructing a leaf.  At the frozen pure challenger
\(y^m=(5,-3)\), define \(Q_{\rm cc}(y^m)\) using:

- the root spatial bounds and the existing two independent 13-position
  one-hot blocks;
- the existing tap-dependent local-copy PST branch equations, edge SOC,
  thermal, angle-wedge, nodal-balance, voltage, and generator constraints;
- the unchanged shared artificial-recourse penalty \(10^6\); and
- no global or local pOBBT, box-dependent EC/AT, or cycle rows.

The omissions are essential to the claim boundary.  The historical pOBBT rows
were not persisted, and a root AT envelope is not implied by every AT envelope
recomputed on a child box.  No newly regenerated pOBBT or root AT row is
therefore substituted for the missing historical state.

For every active inherited leaf \(\ell\), its hard model tightens bounds and
adds constraints to the common core; it embeds in the common complete model
at zero artificial slack.  Its complete-recourse fallback, if any, uses the
same shared slack penalty and likewise adds tightened bounds and rows.
Consequently,

\[
  Q_{\rm cc}(y^m)\le Q_\ell(y^m)
  \qquad\text{for every active leaf }\ell .
\]

This is an optimal-value dominance argument, not an invalid attempt to
zero-extend a root dual through coefficient-changing child links.  Because
\(y^m\) is an extreme point of the product simplex, the ordinary Luo CGLP
identity gives

\[
  S^\star(y^m)
  =\min_{\ell\ {\rm active}}\max_{d_\ell\in D_\ell}
    \operatorname{support}(d_\ell,y^m)
  \ge \underline Q_{\rm cc}(y^m).
\]

Conversely, each all-\(y\) active-leaf relaxation at the pure tap is an outer
relaxation of its archived fixed-\(y\) Kocuk node.  The archived spatial
minimum therefore supplies

\[
  S^\star(y^m)\le L_{\rm sp}=6758.672137374275 .
\]

The diagnostic implementation adds optional `use_edge_minor_cuts` and
`use_angle_envelopes` switches only to the complete-recourse and reference
selection construction paths.  Both default to `True`, so no production
model changes.  The frozen diagnostic sets both to `False`, supplies no
pOBBT/cycle rows, performs one `reference_dual_feasible` conic selection with
zero Linf weight, rejects fallback/recovery, and never forms a tap-pair
product.  It archives stationarity, cone, weak-duality, row-value, and
reference-first support bounds.

The preregistration explicitly discloses that an exploratory compatibility
preflight preceded the hash freeze.  The archived run is a reproducibility
repeat, not independent confirmation.  Its 300-second stop rule permits no
retry, tolerance search, pOBBT regeneration, fixed-\(y\) reconstruction,
adaptive reference, algorithm integration, or new-case launch.  Since
\(S_{\rm old}\) remains unavailable, the exact old-versus-optimal lift fields
must remain null even if the common row exceeds the current master envelope.
Only the \(S^\star\) bracket, not exact optimal separation, can be reported.

The archived run finishes in \(0.758\) seconds with every identity and
certificate gate passing.  The reference-first common-core certificate gives

\[
\begin{aligned}
\underline S^\star
  &=6386.134006773299,\\
\overline S^\star
  &=L_{\rm sp}=6758.672137374275,\\
T&=6397.165880054511.
\end{aligned}
\]

The common-core conic subproblem itself has certified support interval

\[
[6386.134006773299,\ 6386.140549307577],
\]

with scaled stationarity residual \(1.26615\times10^{-11}\), scaled cone
residual \(1.44910\times10^{-9}\), zero weak-duality and row-value residual,
and no fallback or recovery.  Its baseline primal/dual gap is
\(6.17\times10^{-8}\).  The nonzero common artificial slack
\(1.39391\times10^{-3}\) is retained explicitly: this is the registered
complete-recourse lower-bound model, not a claim that the original AC point
uses artificial physics.

Relative to the current master envelope,

\[
\underline S^\star-E=320.540245348506>0,
\qquad
T-\underline S^\star=11.031873281212>0.
\]

Thus there is certified family-strength headroom above the current envelope,
and inserting the archived valid row would make the pointwise envelope
nondecreasing to at least \(6386.134006773299\).  No master reoptimization was
executed, so this is not an implemented optimal-separator lift.  The exact
partition is still absent, hence

\[
S_{\rm old}=\text{undefined},\qquad
S^\star\in[6386.134006773299,\ 6758.672137374275].
\]

The resulting \(S^\star\) gap is \(372.538130600976\), or \(5.5120\%\).
The expressivity-loss interval is
\([0,\ 372.538130600976]\), and the implementation/separation-loss interval
relative to \(E\) is
\([320.540245348506,\ 693.078375949482]\).  Because the interval straddles
\(T\), neither `family sufficient` nor `family structurally insufficient` is
certified.  The formal status is
`PARTIAL_NUMERICAL_BLOCKER_S_STAR_INTERVAL_STRADDLES_TARGET`; optimal
separator integration, a new cut family, encoding work, and new-case
computation all remain unauthorized.

## Case30 campaign manifest V7

Manifest V7 freezes the preceding result without changing any V6 protocol,
artifact, firewall, or claim boundary.  Its exact campaign status is

`PARTIAL_S_STAR_CERTIFIED_BRACKET_STRADDLES_TARGET__S_OLD_MISSING__PASS_B2_THRESHOLD_NUMERICALLY_CORROBORATED__NOT_CASE_CLOSURE`.

The registered comparison remains

\[
S_{\rm old}=\text{undefined},\qquad
S^\star\in[6386.134006773299,\ 6758.672137374275].
\]

Thus the common-core row certifies at least \(320.540245348506\) support
headroom above \(E\), but the lower endpoint remains
\(11.031873281212\) below \(T\).  It does not prove that the production row
was weak, that the family reaches the target, or that the family is
structurally insufficient.  The manifest consequently keeps optimal
separator integration, a new cut family, adaptive pair references, a new
encoding, new-case recomputation, and FORMAL access unauthorized.

The only scientifically eligible unblocker is an already-existing exact
iteration-20 inherited-partition snapshot that includes the complete leaf
bounds and identifiers, node-local rows, production all-\(y\) dual rows,
ordinary CGLP row, numerical certificates, and hard-versus-complete recourse
metadata.  Reconstructing that state by repeating completed fixed-\(y\)
Kocuk work remains forbidden.  If the snapshot is absent, the result remains
PARTIAL.

The V7 manifest is
`results/experiments/case30_13tap_campaign_manifest_v7.json`, SHA-256
`e3060a6830c7f0cf23850b83d712f56f3c059bed8d36718c9fe367557935aa22`.
The final relevant verification record is `67/67`: 66 model/protocol/result
tests plus one V7 manifest-integrity test.  No heavy solver process was
running at freeze, and no computation was launched merely to satisfy the
12-hour wall-clock preference; the documented true-blocker exception is not
a case-closure claim.

## Revised case14 zero-infeasible physical-case definition

Zero tap is no longer required to belong to the original-AC feasible set.  A
case may instead satisfy

\[
\mathcal X_{\mathrm{AC}}(0)=\varnothing,\qquad
\mathcal X_{\mathrm{AC}}(k^F)\ne\varnothing ,
\]

provided zero infeasibility is a terminal solver certificate rather than a
timeout inference.  Since \(F_{\mathrm{AC}}(0)\) is then undefined, no
zero-relative objective improvement is reported.  Economic materiality is
measured against the best registered feasible inward setting:

\[
\frac{F_{\mathrm{AC}}(k^I)-F_{\mathrm{AC}}(k^F)}
     {F_{\mathrm{AC}}(k^I)}
\ge 0.02 .
\]

The first new funnel separates the active-congestion signal from the common
P/Q voltage-collapse boundary.  For a frozen active multiplier \(m_i^P\),

\[
p_i^d=\bar p_i^d m_i^P,\qquad
q_i^d=\bar q_i^d\left[1+\eta(m_i^P-1)\right],
\qquad \eta\in\{0.75,0.5\}.
\]

These equations define the input case data; they do not alter the AC
recourse model.  The derived-case fingerprint hashes the original source hash
and both multiplier vectors, while all line, generator, topology, PST, and
cost data remain unchanged.  Every PST still has 13 zero-cost positions,
2.5 degrees per step, and range \([-15,15]\) degrees on a cycle branch.

The non-Cartesian training gate uses continuous-PST DC OPF only to rank
restoration directions.  Original AC must then certify zero infeasibility,
physical far and inward points, at least 85% far branch loading, and the 2%
far-over-inward margin.  A positive row releases exactly one unchanged
Clarabel order-two root-floor solve.  It does not release M, B2, a formal
scenario set, or any case-closure claim.

The first execution returns `NO_GO`.  It retains eight DC-restoration rows and
solves all 64 registered AC points without worker failure, but

\[
\mathcal X_{\mathrm{AC}}(0)
=\mathcal X_{\mathrm{AC}}(k^{50})
=\mathcal X_{\mathrm{AC}}(k^{75})
=\mathcal X_{\mathrm{AC}}(k^F)
=\varnothing
\]

for every retained profile at both \(\eta=0.75\) and \(\eta=0.5\).  All
retained profiles lie at active-load scale \(1.30\), with minimum positive
active-multiplier ratio \(7.1692\).  Thus moderate reactive decoupling does
not create a PST-restorable original-AC window, and no strict root or master
solve is released.  The only justified endpoint diagnostic is a separately
registered reuse of the same eight profiles at \(\eta\in\{0.25,0\}\); it
changes no tap, placement, active profile, or solver setting.

That endpoint diagnostic is preregistered with the same physical and economic
gate.  It performs no new DC optimization or tap selection.  A positive row
still requires a feasible inward anchor and therefore tests a useful
factorized-master basin rather than accepting an isolated far feasible point.

The endpoint result remains `NO_GO`.  At \(\eta=0.25\) and at the fully
compensated endpoint \(\eta=0\), every zero, inward, and far solve is exactly
infeasible for all eight profiles.  Hence the active-scale \(1.30\) failure is
not caused solely by reactive-load growth.

The last nonredundant diagnostic for these frozen directions is a paired
active-scale threshold.  Holding the spatial transfer, placement, far tap, and
reactive demand fixed, it asks whether

\[
s_{\max}^{0}<s_{\max}^{F},
\]

where \(s_{\max}^{0}\) and \(s_{\max}^{F}\) are the largest registered active
scales with physical zero and far solutions.  A strict inequality exposes a
PST-restoration interval; the reverse ordering closes this active-pressure
family without another profile search.

The frozen ladder is
\(s\in\{0.90,0.95,\ldots,1.25\}\), with original reactive demand fixed.
Only a same-scale zero-infeasible/far-physical row receives the two inward
checks.  Hence the diagnostic uses at most 144 AC calls and cannot adapt its
spatial profile, placement, or tap after observing feasibility.

The observed threshold ordering closes the family:

\[
s_{\max}^{F}\le 0.95 < 1.00=s_{\max}^{0}.
\]

All eight zero-tap rows are physical at \(s=1.00\), while no registered far
tap is physical there; at \(s\ge1.05\), neither zero nor far is physical.
Consequently there is no registered scale satisfying zero infeasibility and
far feasibility, no inward stage is opened, and the result is
`PARTIAL / NOT COMPLETE`.  The zero-infeasible permission is retained in the
model, but this particular active-pressure construction is ruled out before
any order-two or decomposition computation.

### Original-AC finite-difference tap direction

The preceding result disproves the DC-selected tap direction, not the load
profile itself.  The final targeted screen therefore keeps the minimum-ratio
spatial active profile and original reactive demand fixed, then uses only
original-AC evaluations to choose a direction.

Let \(\mathcal E_c\) be the 19 cycle branches.  For each
\(\ell\in\mathcal E_c\) and \(\sigma\in\{-1,1\}\), the screen evaluates the
single-step setting

\[
k_\ell=\sigma,\qquad k_j=0\quad(j\ne\ell)
\]

at a feasible reference scale and at the smallest preregistered scale whose
zero tap is exactly infeasible.  The deterministic ranking first favors a
physical stress point and otherwise favors lower reference loading and cost.
It selects four distinct branch/sign pairs
\((\ell_p,\sigma_p)\).

Only the 24 cumulative vectors

\[
k_p(a,w)=
\begin{cases}
a\sigma_p,&p\le w,\\
0,&p>w,
\end{cases}
\qquad a=1,\ldots,6,\quad w=1,\ldots,4
\]

are then evaluated.  This is a finite-difference case-design screen, not a
master cut, truth oracle, or enumeration of \(13^4\).  A positive row must
still meet the far-tap, inward-width, loading, and 2% feasible-alternative
dominance gates before one unchanged strict order-two root can run.

The screen locates

\[
0\in\mathcal X_{\rm AC}(1.025),\qquad
0\notin\mathcal X_{\rm AC}(1.0375).
\]

No single-step cycle direction and none of the 24 cumulative vectors is
physical at \(1.0375\).  The reference-scale ranking selects branch indices
\((9,6,7,14)\) and signs \((1,1,-1,-1)\), but this does not release an
order-two solve.

The only unresolved physical statement is threshold ordering inside
\((1.025,1.0375)\).  A final fixed-candidate ladder may evaluate zero and the
same 24 vectors at preregistered interior scales.  It cannot change the
profile, placement, signs, widths, or amplitudes after observing outcomes.

The registered interior scales are

\[
\{1.0275,\ 1.0300,\ 1.0325,\ 1.0350\}.
\]

At each scale, zero and all 24 fixed vectors are evaluated, so the final
physical diagnostic contains exactly 100 AC calls.  `NO_GO` closes this
active-pressure and AC-direction family; only a row satisfying restoration,
far-tap, inward-width, loading, and objective-dominance gates can release the
strict root.

The final outcome is

\[
\begin{array}{c|cc}
s & 0\text{ physical} & \#\text{ physical fixed vectors}\\ \hline
1.0275 & \text{yes} & 1\\
1.0300 & \text{yes} & 1\\
1.0325 & \text{no} & 0\\
1.0350 & \text{no} & 0 .
\end{array}
\]

The sole physical vector at the two lower scales has width one and amplitude
one, so it is not a far-tap candidate.  At the first exact zero-infeasible
scale, every fixed vector is also infeasible.  Thus no original-AC restoration
interval exists for the frozen active profile and AC-derived direction.

This is a physical-case `NO_GO`, not a failure of Kocuk or Luo and not a
closure result.  No conic root, master iteration, B2 solve, or formal scenario
was executed.  The revised model continues to permit zero infeasibility, but
the current case14 active-pressure construction is fully retired.

## Case5 realistic-range candidate

The next independent physical family uses the unchanged
`pglib_opf_case5_pjm` network.  Its first-stage domain is

\[
\mathcal K=\{-6,-5,\ldots,6\}^4,\qquad
\phi_p=2.5^\circ k_p,\qquad c_p(k_p)=0,
\]

on cycle branches \((5,2,0,1)\).  The mathematical Kocuk--Luo model is
unchanged; only network data and the number of tap positions differ from the
core row.

The training screen does not construct \(\mathcal K\).  It evaluates zero and
five frozen directions \(d^r\) at amplitudes \(a=1,\ldots,6\):

\[
k=a d^r .
\]

The first three directions are inherited only as case-design information from
the complete three-position B1 winner set; the final two isolate its active
components.  Neither tap objectives nor these candidate identities may enter
a future master.

A direction releases a strict order-two root only if original AC certifies a
physical far tap with \(\|k\|_\infty\ge4\), at least 5% improvement over zero,
at least 2% improvement over a physical inward point, at least 80% branch
loading, and at least 20 MVA branch-flow redistribution.  Before this gate
passes, the case is training-only and carries no realistic-range closure
claim.

The frozen original-AC outcome is

\[
Q_{\rm AC}(0)=17551.8909,\qquad
Q_{\rm AC}(-1,0,0,0)=15008.9170.
\]

Thus the network exhibits a material zero-cost PST effect, but the best
registered point uses only \(2.5^\circ\). Every registered vector with
\(\|k\|_\infty\ge4\) is either nonphysical or improves zero by less than 5%,
and none dominates its physical inward comparator. The result is
`NO_GO / PARTIAL`; no conic or decomposition stage is run.

There is also a coordinate-identifiability issue that must be removed before
another case-design screen. With the frozen placement, a fundamental-cycle
matrix can be written as

\[
C=
\begin{bmatrix}
0&0&1&-1\\
1&-1&0&1
\end{bmatrix},
\qquad s=Ck.
\]

Only the cycle signature \(s\) changes the physical DC loop equations.
Consequently a vector with one large tap coordinate need not represent a far
physical intervention. Define the nondegenerate signature distance

\[
d_\infty(s)=
\min\left\{\|k\|_\infty:
 Ck=s,\ k\in\{-6,\ldots,6\}^4\right\}.
\]

Any subsequent cheap case-design screen must require
\(d_\infty(s)\ge4\). This criterion prevents gauge-equivalent large tap
coordinates from being counted as a 10-degree result. Original AC remains the
decisive physical gate; this quotient-space screen only decides whether an AC
budget is scientifically justified.

For each load profile \(\ell\), the frozen screening model solves

\[
\begin{aligned}
\min_{p^g,\theta,f}\quad&
  \sum_g C_g(p_g^g)\\
\text{s.t.}\quad&
  p_i^g-p_i^d(\ell)=
  \sum_{(i,j)}f_{ij}-\sum_{(j,i)}f_{ji},\\
&f_{ij}=\frac{S_{\rm base}}{x_{ij}\tau_{ij}}
 \left(\theta_i-\theta_j-\phi_{ij}(k)\right),\\
&|f_{ij}|\le \overline S_{ij},\qquad
 \underline p_g\le p_g^g\le\overline p_g ,
\end{aligned}
\]

once for each of the 769 attainable signatures. The implementation reuses one
direct Gurobi model per worker and changes only load and phase-shift right-hand
sides. It never constructs the 28,561 tap vectors.

Let \(Q_\ell^{0}\), \(Q_\ell^{N}\), and \(Q_\ell^{F}\) denote the zero,
best \(d_\infty<4\), and best \(d_\infty\ge4\) DC objectives. The TRAIN gate
is

\[
\frac{Q_\ell^{0}-Q_\ell^{F}}{Q_\ell^{0}}\ge0.05,\qquad
\frac{Q_\ell^{N}-Q_\ell^{F}}{Q_\ell^{N}}\ge0.02,\qquad
\rho_\ell^{F}\ge0.8.
\]

This DC problem omits reactive power, voltage magnitude, losses, and the
Kocuk--Luo certificate. It can only authorize an original-AC preregistration;
it cannot establish physical feasibility or algorithmic closure.

The complete quotient result is

\[
\max_{\ell}
\frac{Q_\ell^{N}-Q_\ell^{F}}{Q_\ell^{N}}
=-0.17635,
\]

and every one of the 147 DC-feasible profiles has a global optimum satisfying
\(d_\infty(s^\star)<4\); the remaining three are infeasible for all
signatures.
Thus no screened load distribution is even close to requiring a
nondegenerate 10-degree setting. The case5 family is frozen `NO_GO / PARTIAL`;
its small-angle AC result remains useful as mechanism evidence but cannot
serve as the realistic-range case.

## Case14 reactive-spatial case construction

The revised case14 construction reuses only a TRAIN active-load direction that
already exhibits the intended economic redispatch. Let \(p_i^A\) denote that
anchor and \(\bar p=1.17\). The active profiles are

\[
p_i(\alpha)=\bar p+\alpha(p_i^A-\bar p),\qquad
\alpha\in\{1,\ 1.004,\ 1.0081\}.
\]

Because the anchor and uniform vector have the same active-load-weighted
mean, total active demand remains \(303.03\) MW. Reactive demand is not
reduced to make the case easier. For each active profile define

\[
\bar q(\alpha)=
\frac{\sum_i Q_i^d p_i(\alpha)}{\sum_i Q_i^d},\qquad
q_i(\alpha,\eta)=
\bar q(\alpha)+\eta\bigl(p_i(\alpha)-\bar q(\alpha)\bigr),
\]

for \(\eta\in\{0,0.25,0.5,0.75,1\}\). Hence

\[
\sum_i Q_i^d q_i(\alpha,\eta)
=\sum_i Q_i^d p_i(\alpha)
\]

for every \(\eta\). The experiment changes only reactive spatial composition;
total \(P\), total \(Q\), line data, generation data, topology, and zero PST
cost are fixed within each active profile.

The AC screen uses placement \((0,2,5,9)\), far tap
\((1,-4,3,1)\), zero, and the first sixteen deterministic postzero master
points. A row is root-eligible only when the far point is physical, early
anchor counts are at least \(4/8\) and \(5/16\), far beats the best feasible
early point by at least 2%, loading is at least 75%, and either zero is exact
infeasible or far improves physical zero by at least 5%. This is a case-design
gate only; the strict order-two dual solve remains a separate mandatory stage.

The complete AC result shows a discontinuous mechanism split. At
\(\eta=1\), all three active contrasts satisfy the physical/economic gate. At
every \(\eta\le0.75\),

\[
\frac{Q_{\rm AC}(0)-Q_{\rm AC}(k^F)}
     {Q_{\rm AC}(0)}<7.5\times10^{-4},
\]

and the far tap does not dominate the best early point. All early points remain
physical, so this is not a feasibility loss. Total-Q-preserving global
spatial smoothing removes the Q/V restriction that forces expensive active
generation and thereby removes PST economic value. Since the unchanged
\(\eta=1\) control is not root-eligible after its prior strict-dual warning,
this family is frozen `NO_GO / PARTIAL`.

The next targeted direction is fixed from the earlier central derivatives,
not from the global-smoothing outcomes. Let \(d^P,d^Q\) be multiplier
directions. At source buses,

\[
d^P_4=d^Q_4=-0.50,\qquad
d^P_{14}=d^Q_{14}=-0.39.
\]

Since \(Q_4^d=-3.9\) Mvar and \(Q_{14}^d=5.0\) Mvar,

\[
\sum_i Q_i^d d_i^Q=(-3.9)(-0.50)+5.0(-0.39)=0.
\]

The removed active demand is \(29.711\) MW. It is assigned to buses
\((6,9,13)\) in shares \((0.2,0.5,0.3)\), so
\(\sum_i P_i^d d_i^P=0\), while recipient reactive multipliers remain
unchanged. For direction scale \(t\),

\[
p_i(\alpha,t)=p_i(\alpha)+t d_i^P,\qquad
q_i(\alpha,t)=p_i(\alpha)+t d_i^Q,
\]

with \(\alpha\in\{1,1.0081\}\) and
\(t\in\{0,0.25,0.5,0.75\}\). This is a total-PQ-preserving spatial
redistribution. The control \(t=0\) cannot release another root; only a
positive-\(t\) row passing the full AC-width gate may enter the separate
strict order-two compatibility stage.

For every positive registered direction scale, zero, far, and all sixteen
early points are physical. Nevertheless,

\[
\max_{t>0}
\frac{Q_{\rm AC}(0)-Q_{\rm AC}(k^F)}
     {Q_{\rm AC}(0)}
=0.018515,
\qquad
\max_{t>0}
\frac{Q_{\rm AC}^{E}-Q_{\rm AC}(k^F)}
     {Q_{\rm AC}^{E}}
=0.012048 .
\]

Thus the targeted direction broadens physical feasibility but falls below
both economic gates. No positive-\(t\) row is root-eligible. Combined with the
global reactive-spatial ablation, the frozen case14 case-design conclusion is
`PARTIAL / NO_GO`: under unchanged network and solver architecture, every
tested relaxation of the extreme Q/V pattern destroys the material far-tap
separation before it supplies a new strict-root candidate.

## RTS-24 realistic-range restoration candidate

The next independent case-design layer uses the immutable PGLib-OPF v23.07
IEEE RTS-24 network. It does not change the optimization model. Two
first-stage PSTs are placed on distinct eligible cycle branches and retain

\[
k_j\in\{-6,-5,\ldots,5,6\},\qquad
\phi_j=2.5^\circ k_j,\qquad c_j^{\rm PST}=0.
\]

The candidate active-demand profile is a total-preserving spatial transfer.
Let \(R=\{3,4,5,6\}\), \(s=0.10\), and \(\lambda=1.15\). If
\(P_R=\sum_{i\in R}P_i^d\) and
\(P_D=\sum_{i\notin R}P_i^d\) over positive-load buses, then

\[
m_i^P=
\begin{cases}
\lambda\left(1+sP_D/P_R\right),&i\in R,\\
\lambda(1-s),&i\notin R,\ P_i^d>0,\\
\lambda,&P_i^d=0.
\end{cases}
\]

Thus total active demand is exactly \(\lambda\sum_iP_i^d=3277.5\) MW.
The positive-load multiplier ratio is only \(1.6869\), substantially below
the rejected extreme case14 Q/V profiles. Reactive multipliers are not yet
selected for a formal case; the AC training funnel must compare the
predeclared elasticities

\[
m_i^Q(\eta)=1+\eta(m_i^P-1),
\qquad \eta\in\{1,0.5,0\}.
\]

Allowing zero tap to be infeasible changes only the physical admission rule,
not the objective or decomposition. For a directional path \(k(a)\),
\(a=0,\ldots,6\), define near and far sets by

\[
\mathcal A_N=\{a:\|k(a)\|_\infty<4\},\qquad
\mathcal A_F=\{a:\|k(a)\|_\infty\ge4\}.
\]

A zero-infeasible training row is admissible only if zero terminates exactly
`INFEASIBLE`, some far point is original-AC physical, and either no near point
is physical or the best far objective dominates the best physical near
objective by the preregistered margin. This is feasibility restoration, not a
finite percentage improvement over an undefined zero objective. The formal
master must still start without the screened tap, objective, AC state, or
Cartesian truth and must independently establish strict Luo, integrated
Kocuk-Luo, original-AC, gap, and nonenumeration certificates.

The preregistered training set contains six fixed cycle-independent branch
pairs and each pair's complete amplitude path \(a=1,\ldots,6\). It evaluates
three reactive elasticities with at most 111 original-AC solves. A passing row
does not itself establish decomposition closure; it releases only one
unchanged Clarabel factorized compatibility solve. For this two-PST case the
largest strictly non-Cartesian anchor interaction order is one. M remains
forbidden until that root produces an accepted solver-backed primal/dual
certificate.

At the first frozen scale \(\lambda=1.15\), all 111 AC tasks complete but no
tap is physical. Since aggregate nameplate generation is \(3405\) MW and
active demand is \(3277.5\) MW before losses, the lossless DC restoration
screen does not prove AC restoration. This row is `NO_GO / PARTIAL`; the
model is unchanged. A follow-up may only bracket the AC feasibility thresholds
of zero and the six already frozen endpoints. It may not add placements,
directions, or a tap Cartesian search.

The threshold ladder holds the transfer vector fixed and replaces
\(\lambda=1.15\) by

\[
\lambda\in\{1,1.025,1.05,1.075,1.10,1.125,1.14\}.
\]

For \(\eta\in\{0.5,0\}\), it evaluates zero and the same six far endpoints.
Let \(F_0(\lambda,\eta)\) and \(F_j(\lambda,\eta)\) denote exact original-AC
feasibility of zero and endpoint \(j\). Restoration evidence requires

\[
\neg F_0(\lambda,\eta)\ \land\ F_j(\lambda,\eta),
\]

where \(\neg F_0\) is accepted only from exact solver `INFEASIBLE`, never from
a timeout. This remains a case-design threshold test and does not alter or
invoke the Luo-Kocuk decomposition.

The frozen threshold result contains a strict restoration witness at
\((\lambda,\eta)=(1.025,0.5)\). With PST branches \((3,23)\),

\[
F_0(1.025,0.5)=0,\qquad
F_{(6,4)}(1.025,0.5)=1,
\]

where zero is solver-certified `INFEASIBLE` and tap \((6,4)\) is original-AC
`OPTIMAL` with a binding branch limit. This does not yet prove that the
optimizer must choose a ten-degree-or-larger tap. That claim requires the
predeclared directional path

\[
(1,1),(2,1),(3,2),(4,3),(5,3),(6,4)
\]

to show that every physical near point is absent or economically dominated.
Only after that check may the unchanged order-one factorized Kocuk root be
tested.

The directional completion inherits the immutable zero and \((6,4)\) endpoint
rows and solves only the five missing points. Let

\[
Q_N=\min_{\|k\|_\infty<4,\ k\in\mathcal P}Q_{\rm AC}(k),\qquad
Q_F=\min_{\|k\|_\infty\ge4,\ k\in\mathcal P}Q_{\rm AC}(k),
\]

where \(\mathcal P\) is the six-point frozen path and an empty minimum is
\(+\infty\). The path passes when \(Q_F<+\infty\), branch loading is at least
85%, and either \(Q_N=+\infty\) or
\((Q_N-Q_F)/|Q_N|\ge0.02\). This is still only an AC admission condition.

The completed path has two physical far points and no physical near
incumbent. Its best physical row is \(k=(5,3)\), with
\(\|k\|_\infty=5\). Near amplitudes two through four terminate without an
incumbent but are not infeasibility certificates. Consequently the admissible
claim is only that a far physical restoration mechanism exists and merits the
factorized solver run. Global or near-tap exclusion still requires the Luo
master plus Kocuk certificates; the AC screen cannot supply it.

For two selector blocks of size thirteen, let \(\mathcal A_q\) be the
factorized perspective anchors through interaction order \(q\). The order-one
family contains the product-simplex core plus one tilted anchor for every
level of either block:
\[
|\mathcal A_1|=1+13+13=27.
\]
Order two additionally contains every joint pair of levels,
\[
|\mathcal A_2|=27+13\cdot13=196.
\]
Those additional \(169\) anchors are in one-to-one correspondence with the
entire pure tap product. Consequently order two is not an admissible
nonenumeration gate when \(P=2\); the maximal authorized order is
\(P-1=1\). The frozen physical artifact's historical
`GO_STRICT_ORDER2_ROOT` string is not algorithm authorization.

The RTS-24 root compatibility gate therefore solves exactly 27 unchanged
Clarabel perspective SOCPs. It passes only if
\[
\operatorname{status}=\texttt{PASS},\qquad
\underline Q_{\rm root}\in\mathbb R,\qquad
\max_{a\in\mathcal A_1}g_a^{\rm dual}\le10^{-4},
\]
and the returned selector layout is exactly two independent blocks of size
thirteen. This is still only a root numerical and nonenumeration certificate;
strict Luo, integrated spatial Kocuk-Luo closure, original-AC validation of
the method-selected tap, and final access accounting remain mandatory.

The frozen root realizes the required factorization but not the strict dual
condition:
\[
|\mathcal A_1|=27<169,\qquad
\underline Q_{\rm root}=58630.8976,\qquad
\max_{a\in\mathcal A_1}g_a^{\rm dual}
=2.063634\times10^{-3}>10^{-4}.
\]
Thus nonenumeration passes and numerical compatibility fails. The RTS-24
case remains `PARTIAL / NO_GO`; the Luo master is not opened.

## Case14 zero-infeasible partition candidate

The revised case14 admission rule does not require \(k=0\) to be AC feasible.
It accepts zero infeasibility only when the original-AC solver terminates
exactly `INFEASIBLE`; a time limit or absent incumbent is unresolved. This
changes the case data and admission predicate, not either optimization stage:

\[
k_j\in\{-6,\ldots,6\},\qquad
\phi_j=2.5^\circ k_j,\qquad
c_j^{\rm PST}=0,\qquad j=1,\ldots,4 .
\]

Let \(R\) be a nonempty proper subset of positive-load buses and let
\(\tau\in(0,1)\) be the donor transfer share. With
\[
P_R=\sum_{i\in R}P_i^d,\qquad
P_D=\sum_{i\notin R,\ P_i^d>0}P_i^d,
\]
the two-level spatial active multipliers are
\[
\bar m_i^P=
\begin{cases}
1+\tau P_D/P_R,&i\in R,\\
1-\tau,&i\notin R,\ P_i^d>0,\\
1,&P_i^d=0.
\end{cases}
\]
Hence \(\sum_iP_i^d\bar m_i^P=\sum_iP_i^d\). For common active
scale \(\lambda\) and reactive elasticity \(\eta\),
\[
m_i^P(\lambda)=\lambda\bar m_i^P,\qquad
m_i^Q(\lambda,\eta)=1+\eta\bigl(m_i^P(\lambda)-1\bigr).
\]
The registered AC grid uses
\(\eta\in\{0.5,0.25,0\}\); it modifies no branch, generator, cost, topology,
AC equation, or PST cost.

The deterministic design layer solves a continuous all-cycle DC loadability
problem and then maps its redundant phase representation to four discrete
PSTs. If \(\Pi_C\) is the network cycle-space projection and
\(\hat k\) is the continuous phase vector in 2.5-degree units, the training
projection is
\[
\begin{aligned}
\min_{k,z,t}\quad &t+\epsilon\sum_e |k_e|\\
\text{s.t.}\quad
&-t\mathbf 1\le \Pi_C(k-\hat k)\le t\mathbf 1,\\
&-6z_e\le k_e\le6z_e,\quad
k_e\in\mathbb Z,\quad z_e\in\{0,1\},\\
&\sum_ez_e\le4,\qquad \max_e|k_e|\ge4.
\end{aligned}
\]
This small Gurobi MILP is only a case-design map. Its objective, solution,
state, and bounds cannot enter the Luo master or Kocuk recourse.

For the selected partition \(R=\{3,11\}\), \(\tau=0.6\), and placement
\((6,12,15,17)\), the frozen directional path is
\[
\begin{split}
&(1,-1,0,-1),\ (2,-2,-1,-2),\ (3,-3,-2,-3),\\
&(4,-4,-2,-4),\ (5,-5,-2,-5),\ (6,-6,-3,-6).
\end{split}
\]
The DC loadability lower bounds of zero, the strongest near point, and the
selected far point are respectively
\[
\lambda_0=1.34082,\qquad
\lambda_N=1.46582,\qquad
\lambda_F=1.53424.
\]
The preregistered original-AC funnel, not these DC inequalities, determines
whether the physical case exists. If zero is exact infeasible, let
\(\mathcal P_N\) and \(\mathcal P_F\) denote physical near and far path
points, and let \(\mathcal E\) denote physical deterministic early-master
points. Training passage requires
\[
\mathcal P_F\ne\varnothing,\qquad
\frac{Q_N-Q_F}{|Q_N|}\ge0.02
\ \text{when }\mathcal P_N\ne\varnothing,\qquad
\frac{Q_E-Q_F}{|Q_E|}\ge0.02,
\]
where \(Q_N,Q_F,Q_E\) are the corresponding best physical objectives.
It additionally requires at least \(2/8\) and \(4/16\) early points and
85-percent far loading. Even a passing row remains `PARTIAL`: strict
order-two numerical compatibility, Luo-Kocuk closure, original-AC validation
of the method-selected tap, and nonenumeration are separate mandatory gates.

The frozen original-AC result rejects this candidate. For every registered
\((\lambda,\eta)\), the far point \(k=(5,-5,-2,-5)\) is exactly AC
infeasible. Zero remains physical at the smallest scales and becomes exactly
infeasible only later. Therefore the required ordering
\[
\lambda_F^{\rm AC}>\lambda_0^{\rm AC}
\]
is false on the registered grid even though its DC analogue appeared true.
No term or constraint is added to repair this mismatch; the candidate is
`PARTIAL / NO_GO`, and the decomposition is not run.

The next independent case-design direction keeps active demand and all
network data at their PGLib values and changes only localized reactive demand:
\[
m_i^P=1\quad\forall i,\qquad
m_i^Q=
\begin{cases}
\gamma,&i=14,\\
1,&i\ne14,
\end{cases}
\qquad
\gamma\in\{6.25,6.5,6.75,7,7.25,7.5,7.75\}.
\]
The four PSTs remain on branches \((0,2,5,9)\), and the registered far point
is \(k^F=(1,-4,3,1)\). The fine ladder admits \(\gamma\) only when
\[
\neg F_{\rm AC}(0;\gamma)\ \land\ F_{\rm AC}(k^F;\gamma),
\]
with the first term certified only by exact solver infeasibility. The
directional path
\[
(0,-1,1,0),\ (0,-2,2,0),\ (1,-3,2,1),\ (1,-4,3,1)
\]
and deterministic early-master taps are evaluated only after this restoration
predicate holds. This is again a case-data screen, not a new model term,
regularizer, fallback, or cut.

The fine ladder returns no admissible \(\gamma\). Both zero and far are AC
physical for \(\gamma\le6.75\), while both are exactly AC infeasible for
\(\gamma\ge7\). Therefore the restoration conjunction is false on every
registered point. The Q14 candidate is `PARTIAL / NO_GO`; no path, root, or
decomposition model is instantiated from it.

## Case14 targeted-P/Q feasibility-boundary continuation

The next case-design screen adds no optimization variable or constraint. It
reuses the frozen total-P/total-Q-preserving sensitivity direction
\((d^P,d^Q)\), active center \(\bar m=1.17\), placement
\((0,2,5,9)\), and far tap
\[
k^F=(1,-4,3,1).
\]
For the immutable anchor factors \(m^A\), the registered load factors are
\[
m_i^P(\alpha,t)
 =\bar m+\alpha(m_i^A-\bar m)+t d_i^P,\qquad
m_i^Q(\alpha,t)
 =\bar m+\alpha(m_i^A-\bar m)+t d_i^Q,
\]
where
\[
t\in\{0.25,0.5,0.75,1\}
\]
and \(\alpha\) belongs to the twelve-point frozen interval from \(1.01\) to
\(1.05\). The direction satisfies
\[
\sum_i P_i^d d_i^P=0,\qquad
\sum_i Q_i^d d_i^Q=0,
\]
so \(t\) changes only spatial distribution; \(\alpha\) follows the already
defined pressure contrast.

Let \(F_{\rm AC}(k;\alpha,t)\) mean that the original nonconvex AC OPF at tap
\(k\) has a physical incumbent within the two-percent training gap. Stage one
retains only the smallest registered \(\alpha\) for each \(t\) satisfying
\[
\neg F_{\rm AC}(0;\alpha,t)
\ \land\
F_{\rm AC}(k^F;\alpha,t)
\ \land\
\rho_{\max}(k^F;\alpha,t)\ge0.75,
\]
where the first predicate must be certified by exact solver
`INFEASIBLE`. At most four retained rows evaluate the immutable first sixteen
postzero factorized-master taps \(\mathcal E_{16}\). Passage additionally
requires
\[
|\mathcal E_8^{\rm phys}|\ge4,\qquad
|\mathcal E_{16}^{\rm phys}|\ge5,\qquad
\frac{Q_E-Q_F}{|Q_E|}\ge0.02,
\]
with \(Q_E\) the best physical early-tap objective and \(Q_F\) the far-tap
objective.

This is a training admission test only. Its taps, objectives, bounds, and AC
states cannot enter the Luo master. A passing row authorizes one separately
frozen unchanged-Clarabel order-two compatibility root; it does not authorize
M, B2, a formal scenario, or a closure claim.

The registered continuation finds
\[
F_{\rm AC}(0;1.0275,0.25),\qquad
F_{\rm AC}(k^F;1.0275,0.25),
\]
but
\[
\neg F_{\rm AC}(0;1.0300,0.25),\qquad
F_{\rm AC}(k^F;1.0300,0.25).
\]
At the latter point, far loading is \(83.54\%\) and its objective advantage
over the best physical deterministic early tap is \(2.6363\%\). However,
\[
|\mathcal E_8^{\rm phys}|=3,\qquad
|\mathcal E_{16}^{\rm phys}|=4,
\]
so the unchanged \(4/8\) and \(5/16\) admission inequalities fail by one.
The result is therefore `PARTIAL / NO_GO`, not a root or decomposition
closure. The only admissible refinement is a separately frozen contrast grid
strictly inside \((1.0275,1.0300)\); all taps, direction coefficients,
physical equations, gates, and solver settings remain fixed.

That refinement fixes \(t=0.25\) and evaluates
\[
\alpha\in\{
1.02775,1.02800,1.02825,1.02850,1.02875,
1.02900,1.02925,1.02950,1.02975
\}.
\]
Only the smallest \(\alpha\) satisfying the same exact-zero-infeasible,
physical-far, and 75-percent-loading predicate may evaluate
\(\mathcal E_{16}\). The \(4/8\), \(5/16\), and two-percent objective
inequalities are unchanged. Therefore the refinement changes numerical
resolution of one training parameter only; it neither relaxes the admission
set nor adds information to the first-stage master.

The smallest fine-grid point, \((\alpha,t)=(1.02775,0.25)\), satisfies
\[
\neg F_{\rm AC}(0),\qquad F_{\rm AC}(k^F),\qquad
\rho_{\max}(k^F)=0.83897.
\]
It also gives
\[
|\mathcal E_8^{\rm phys}|=4,\qquad
|\mathcal E_{16}^{\rm phys}|=5,\qquad
\frac{3389.9841-3298.5720}{3389.9841}=0.026965.
\]
The physical training gate therefore passes. This result still defines no
master cut and supplies no state, objective, or tap incumbent to the
decomposition. It authorizes only an independently constructed order-two
perspective-root compatibility certificate under the unchanged Clarabel
solver and strict dual-gap criterion.

For four 13-position selector blocks, the frozen order-two root contains
\[
N_{\rm anchor}
=1+\binom41 13+\binom42 13^2
=1067
<13^4=28561.
\]
Its selector width is \(4(13)=52\), with block sizes
\((13,13,13,13)\). The factor-only input contains the selected independent
\((m^P,m^Q)\) rows and placement only. The root accepts neither the screened
far tap nor any original-AC objective, state, or bound.

The compatibility predicate is
\[
\begin{aligned}
&N_{\rm anchor}=N_{\rm cut}=1067,\qquad
n_\lambda=52,\\
&Q_{\rm floor}\in\mathbb R,\qquad
\operatorname{status}_{\rm Clarabel}=\texttt{PASS},\\
&\max_r |q_r^{\rm primal}-q_r^{\rm dual}|\le10^{-4}.
\end{aligned}
\]
The core weight remains \(0.9\), interaction order remains two, and no
fallback or alternative numerical profile is allowed. Even a passing root
only authorizes an independent formal scenario preregistration; it is not a
strict Luo or integrated Kocuk-Luo closure.

For the selected factor-only row, default Clarabel terminates with
`PerspectiveSolverFailure` before constructing a finite floor. Hence
\[
N_{\rm anchor}^{\rm completed}\ne1067,\qquad
Q_{\rm floor}\notin\mathbb R,
\]
and neither structural coverage nor the \(10^{-4}\) dual criterion is
certified. The physical AC predicate and order-two compatibility predicate
are therefore not jointly satisfied:
\[
G_{\rm AC}=1,\qquad G_{\rm root}=0.
\]
No fallback term, alternate solver, numerical profile, or relaxed tolerance
is inserted. The candidate remains `PARTIAL / NO_GO`, and the Luo master is
not instantiated from it.

## Case14 total-Q-preserving conditioning bridge

The final case14 case-data bridge leaves \(m^P(\alpha,0.25)\) unchanged and
replaces only the targeted reactive factors by
\[
\widetilde m_i^Q(\alpha,\eta)
=\bar q(\alpha)+\eta\left(
m_i^Q(\alpha,0.25)-\bar q(\alpha)
\right),
\]
where
\[
\bar q(\alpha)
=\frac{\sum_i Q_i^d m_i^Q(\alpha,0.25)}
       {\sum_i Q_i^d},
\qquad
\eta\in\{0.9,0.95,0.975,0.99\}.
\]
Therefore
\[
\sum_i Q_i^d\widetilde m_i^Q
=\sum_i Q_i^d m_i^Q,
\]
and the operation changes reactive spatial conditioning but neither total
reactive demand nor any network, generator, cost, PST, AC, Kocuk, or Luo
equation.

For each \(\eta\), only its smallest registered \(\alpha\) satisfying exact
zero infeasibility, physical far tap, and 75-percent loading may evaluate the
same \(\mathcal E_{16}\). The \(4/8\), \(5/16\), and two-percent inequalities
remain unchanged. This bridge cannot authorize M directly; a passing AC row
must still pass a separately frozen default-Clarabel order-two root with the
\(10^{-4}\) dual criterion.

The bridge returns no admissible row. Its closest point is
\((\eta,\alpha)=(0.99,1.035)\), where
\[
\neg F_{\rm AC}(0),\qquad F_{\rm AC}(k^F),\qquad
\rho_{\max}(k^F)=0.83579,
\]
and
\[
\frac{Q_E-Q_F}{Q_E}=0.026321.
\]
Nevertheless,
\[
|\mathcal E_8^{\rm phys}|=3,\qquad
|\mathcal E_{16}^{\rm phys}|=4,
\]
so the unchanged early-width inequalities fail. Stronger conditioning
\(\eta\le0.975\) leaves at most one physical early tap at its first
restoration boundary. Thus total-Q-preserving conditioning does not create
overlap between physical restoration, early-master width, and strict conic
compatibility. The family is frozen `PARTIAL / NO_GO`; no further case14
interpolation or decomposition run is authorized.

## Case57 four-PST congestion-migration screen

The next physical screen changes no optimization equation. It reuses the
case57 cycle placement
\[
\mathcal P=(7,6,10,8),\qquad
k_p\in\{-6,\ldots,6\},\qquad
\phi_p=2.5^\circ k_p,
\]
with zero direct tap cost. Thus the first-stage domain has
\(13^4=28561\) vectors, but the training screen never materializes this
product.

Let \(T=\{12,13,16,17\}\), let \(D\) be the remaining positive-load buses,
and write
\[
P_T=\sum_{i\in T}P_i^d,\qquad
P_D=\sum_{i\in D}P_i^d.
\]
For scale \(s=0.9\) and registered amplitude \(a\), the fixed spatial
migration is
\[
m_i(a)=
\begin{cases}
s(1+a), & i\in T,\\
s\left(1-aP_T/P_D\right), & i\in D,\\
s, & P_i^d=0.
\end{cases}
\]
The same multiplier applies to \(P_i^d\) and \(Q_i^d\), so bus power factors
are preserved and
\[
\sum_i P_i^d m_i(a)=s\sum_iP_i^d.
\]
Only \(a\in\{1.25,1.30,1.35\}\) is admitted. Lines, topology, generator
limits, generator costs, and all PST equations remain unchanged.

The DC calculation is a training discriminator, not recourse truth. It fixes
six rounded far vectors before original-AC execution and predicts a
`5.546%` to `6.091%` congestion-rent release. Original AC must independently
establish both physical feasibility and economic separation. For a zero-tap
incumbent \(U_0\), its solver lower bound \(L_0\), and a physical far
incumbent \(U_F\), the frozen economic gates are
\[
\frac{U_0-U_F}{|U_0|}\ge0.05,\qquad
\frac{L_0-U_F}{|U_0|}\ge0.01.
\]
The second inequality is the solver-backed interval certificate that the
far feasible point beats every zero-tap solution by a material margin; it
does not depend on treating the DC result as truth.

This screen can authorize only a new factor-only Kocuk compatibility root.
No screened tap, objective, bound, or AC state may enter the root, Luo
master, or formal scenario construction. Until that root and every later
strict/integrated certificate pass, the case remains
`PARTIAL / NOT COMPLETE`.

The frozen original-AC screen does not yet certify this predicate. It obtains
physical zero-tap incumbents for \(a=1.25\) and \(a=1.30\), but every tested
simultaneous edge candidate reaches its time limit without a feasible
incumbent. Hence
\[
F_{\rm AC}(0)=1,\qquad
F_{\rm AC}(k^{\rm edge})\ \text{is unresolved},
\]
and neither economic inequality can be evaluated. The status is
`PARTIAL / NO_GO`, not AC infeasibility and not Kocuk-Luo closure. No
decomposition stage is released from this result.

The only registered continuation replaces the simultaneous edge jump by
\[
k^{(r)}=(-r,0,-r,-r),\qquad r=1,\ldots,5.
\]
Each fixed-tap original-AC solve may warm only the next path point. The target
\(k^{(5)}=(-5,0,-5,-5)\) remains a far decision because its maximum phase
shift is \(12.5^\circ\), and three of four PSTs are nonzero. Its DC role is
limited to case design:
\[
\frac{Q_{\rm DC}(0)-Q_{\rm DC}(k^{(5)})}{Q_{\rm DC}(0)}
=0.055456,\qquad
\rho_{\max}^{\rm DC}(k^{(5)})=0.976061.
\]
The original-AC feasibility and interval inequalities remain exactly those
defined above. A nonphysical intermediate point terminates the path, and a
NO_GO authorizes no alternate path or decomposition solve.

The executed negative path is physical only through \(r=3\) and moves
generation in the wrong economic direction. For a lossless branch with
series admittance \(-\mathrm j b\) and transformer
\(t=e^{\mathrm j\phi}\), the implemented admittance terms satisfy
\[
Y_{ft}=\mathrm j b e^{\mathrm j\phi},
\]
so first-order real power is
\[
P_{ij}=b(\theta_i-\theta_j-\phi)+o(\phi).
\]
This is the same sign used by the DC discriminator. Therefore mapping a
positive DC phase to a negative AC tap was a protocol error. The negative
path result remains immutable `PARTIAL / NO_GO`, but it cannot be interpreted
as a test of the DC-selected physical direction.

The corrected and final path is therefore
\[
\widehat k^{(r)}=(r,0,r,r),\qquad r=1,\ldots,5.
\]
No negative-path state is transferred. All AC, objective, interval, loading,
generation-transfer, far-tap, and worker predicates remain unchanged. This
is a correction of the phase convention used to construct the candidate,
not a new physical term, cut family, solver fallback, or gate relaxation.

The corrected path produces physical original-AC incumbents only for
\(r=1,2,3\); \(r=4\) terminates without an incumbent. Consequently
\[
F_{\rm AC}(\widehat k^{(3)})=1,\qquad
F_{\rm AC}(\widehat k^{(4)})\ \text{is unresolved},\qquad
\widehat k^{(5)}\ \text{is not reached}.
\]
No far candidate satisfying the frozen ten-degree gate is available, so the
economic and solver-interval predicates remain unevaluated. The final status
of this pressure direction is `PARTIAL / NO_GO`; no Kocuk root or Luo master
is instantiated from it.

## Case39 three-PST admission model

Let \(\mathcal E_c\) be the cycle branches of unchanged PGLib v23.07
`case39_epri`. The candidate first-stage domain is
\[
\mathcal K=\{-6,\ldots,6\}^3,\qquad
\phi_i=2.5^\circ k_i,\qquad c_{\rm PST}(k)=0.
\]
The \(13^3=2197\) product is metadata during training and is not expanded.

For each of the six highest marginal-cost generator buses \(g\), define
\(T_{g,r}\) as the positive-load buses within graph radius
\(r\in\{1,\ldots,5\}\). Duplicate, empty, and full-load sets are removed.
At load scale \(s\) and redistribution amplitude \(a\), target loads are
multiplied by \(s(1+a)\), while all other positive loads receive the unique
positive common multiplier that preserves total demand at scale \(s\).
The same multiplier is applied to active and reactive demand. Network,
generator, and cost data remain unchanged.

DC training first solves zero tap and a continuous all-cycle phase model.
Only rows satisfying
\[
\frac{Q_{\rm DC}(0)-Q_{\rm DC}^{\rm all-cycle}}
{|Q_{\rm DC}(0)|}\ge0.055
\]
enter placement selection. Three branches are added greedily, each retaining
independent cycle-space rank. The continuous three-PST point is rounded and
improved by at most two coordinate sweeps; no Cartesian tap product is
formed. A retained row must satisfy
\[
\operatorname{rank}(\Pi_{\mathcal E_{\rm PST}})=3,\quad
\sigma_{\min}(\Pi_{\mathcal E_{\rm PST}})\ge0.15,\quad
\|k\|_\infty\ge4,
\]
\[
\frac{Q_{\rm DC}(0)-Q_{\rm DC}(k)}{|Q_{\rm DC}(0)|}\ge0.05,
\qquad \rho_{\max}^{\rm DC}(k)\ge0.85.
\]
These inequalities are only an admission prior. A positive result may
authorize a separately frozen original-AC screen, but no DC tap, objective,
bound, or state may enter the unchanged Clarabel Kocuk root or Luo master.
Until AC, strict-root, integrated, and nonenumeration certificates pass, the
case is `PARTIAL / NOT COMPLETE`.

The executed DC screen retains eleven passing candidates without expanding
\(\mathcal K\). The top six satisfy
\[
0.07280\le
\frac{Q_{\rm DC}(0)-Q_{\rm DC}(k)}{|Q_{\rm DC}(0)|}
\le0.16454.
\]
This is a strong prior, not an AC or optimization certificate.

The separately frozen original-AC gate admits only the first three DC-ranked
profiles. For each profile \(p\), let \(U_{p,0}\) and \(L_{p,0}\) be the best
physical zero-tap incumbent and strongest solver lower bound, and let
\(U_{p,F}\) be the best physical far-tap incumbent. A row passes only if an
inward tap is also physical and
\[
\frac{U_{p,0}-U_{p,F}}{|U_{p,0}|}\ge0.05,\qquad
\frac{L_{p,0}-U_{p,F}}{|U_{p,0}|}\ge0.01,
\]
with zero/far solver gaps at most \(0.02\), far loading at least \(0.8\),
and \(\|k_F\|_\infty\ge4\). The generation-transfer and branch-flow gates
must also pass. A positive row releases only its load multipliers and
three-branch placement to a separately registered factor-only order-two
root; \(k_F\), all objectives, bounds, and AC states remain screened
training data.

For the three executed case39 profiles, original AC returns
\[
F_{\rm AC}^{p}(0)=0,\qquad p=1,2,3.
\]
Because the registered gate requires a physical zero reference, no
\(F_{\rm AC}^{p}(k_F)\) or inward predicate is evaluated. Thus the DC
inequalities above are falsified as an AC admission prior for this pressure
family, not converted into a zero-infeasible restoration claim. The frozen
status is `PARTIAL / NO_GO`, and no Kocuk root or Luo master is instantiated.

## Official case57 API four-PST bridge

The next immutable case is the official PGLib v23.07 Active Power Increase
variant `case57_ieee__api`; there is no project-side scenario transform.
The first-stage domain is again
\[
\mathcal K=\{-6,\ldots,6\}^4,\qquad
\phi_i=2.5^\circ k_i,\qquad c_{\rm PST}(k)=0,
\]
and the \(13^4=28561\) product is not expanded.

Two placements isolate the joint-risk tradeoff. Let
\[
\mathcal E_S=(7,6,10,8),\quad k_S=(-6,-6,-6,-6)
\]
be the exact placement already used by the complete three-position strict
and integrated case57 row. Let
\[
\mathcal E_G=(1,15,17,51),\quad k_G=(-5,4,2,-6)
\]
be the deterministic rank-four greedy DC placement. Their fixed-DC
improvements are \(0.05603\) and \(0.12298\), while the all-cycle continuous
upper potential is \(0.12722\). These are admission priors only.

One common original-AC zero point and the far and inward points of both
routes are screened. A route passes only if its zero, inward, and far states
are physical and
\[
\frac{U_0-U_F}{|U_0|}\ge0.05,\qquad
\frac{L_0-U_F}{|U_0|}\ge0.01,
\]
with zero/far gaps at most \(0.02\), far loading at least \(0.8\), and
\(\|k_F\|_\infty\ge4\). If both routes pass, \(\mathcal E_S\) is selected
because it has the independent strict-root prior. Only selected case identity
and placement may enter the next factor-only root; screened taps, objectives,
bounds, and AC states remain forbidden.

The executed official case57 API screen establishes a physical common zero
and a physical strict-route inward point, but no far incumbent:
\[
F_{\rm AC}(0)=1,\qquad
F_{\rm AC}^{S}((-3,-3,-3,-3))=1,
\]
\[
F_{\rm AC}^{S}(k_S)\ \text{unresolved},\qquad
F_{\rm AC}^{G}(k_G)\ \text{unresolved}.
\]
The zero and inward incumbent gaps are \(0.0813\) and \(0.0797\), so neither
the five-percent incumbent predicate nor the one-percent interval predicate
can be certified. The frozen status is `PARTIAL / NO_GO`; no path fallback,
Kocuk root, or Luo master is released.

## Official case118 API reduced-root bridge

For unchanged official PGLib v23.07 `case118_ieee__api`, select two
cycle-space-independent PST branches
\[
\mathcal E_{118}=(36,50),\qquad
\mathcal K_{118}=\{-6,\ldots,6\}^2.
\]
The far and inward training points are
\[
k_F=(4,-4),\qquad k_I=(2,-2),
\]
with 2.5 degrees per step and zero direct tap cost. The 169-vector product
is not expanded. A later order-two root would contain
\[
1+2(13)+13^2=196
\]
solver-backed anchors, materially reducing the failed four-PST case118 root.

The deterministic DC admission values are
\[
\Delta_{\rm all}=0.25971,\qquad
\Delta_{\rm DC}(k_F)=0.15347,\qquad
\Delta_{\rm DC}(k_I)=0.07713.
\]
They justify only the bounded original-AC gate. The matched AC predicates
remain
\[
\frac{U_0-U_F}{|U_0|}\ge0.05,\qquad
\frac{L_0-U_F}{|U_0|}\ge0.01,
\]
with zero/far gaps at most \(0.02\), far loading at least \(0.8\), physical
inward and far states, and material displacement of the high-cost bus-12
generator. Only unchanged case identity and placement can enter a separately
registered root; the screened taps and all AC results remain forbidden.

The executed case118 API screen establishes
\[
F_{\rm AC}(0)=F_{\rm AC}(k_I)=F_{\rm AC}(k_F)=1
\]
and an incumbent improvement
\[
\frac{U_0-U_F}{|U_0|}=0.06914.
\]
However, the strongest zero lower bound gives
\[
\frac{L_0-U_F}{|U_0|}=-0.22453,
\]
while the zero and far nonconvex gaps are \(0.2937\) and \(0.3125\).
Thus physical far-tap value is observed but not certified. The bus-12
displacement and top-branch changes also remain below their frozen gates.
The status is `PARTIAL / NO_GO`; no Kocuk root or Luo master is released.

## Original AC admission versus Kocuk-Luo certification

For a fixed tap \(k\), original nonconvex AC supplies a physical feasible
upper bound \(U_{\rm AC}(k)\). Requiring the external nonconvex solver also
to provide the final lower bound before the Kocuk root is instantiated would
make the proposed certification layer redundant. Therefore, for the new
case57 API two-PST design, the AC gate is explicitly only
\[
F_{\rm AC}(0)=F_{\rm AC}(k_I)=F_{\rm AC}(k_F)=1,\qquad
\frac{U_{\rm AC}(0)-U_{\rm AC}(k_F)}{|U_{\rm AC}(0)|}\ge0.05.
\]
The admission solves may have gaps up to \(0.10\); this number is not a final
certificate.

The immutable domain and candidate are
\[
\mathcal E=(1,15),\quad
\mathcal K=\{-6,\ldots,6\}^2,\quad
k_I=(-2,2),\quad k_F=(-4,3).
\]
The fixed-DC signals are \(0.07228\) and \(0.11286\). A physical GO can
release only \(\mathcal E\), not either screened tap or objective, to the
196-anchor unchanged Clarabel order-two root. The later Luo master must still
establish strict/integrated PASS, a final gap no larger than \(0.02\), and
economic benefit exceeding that certified interval. Thus the final theorem
and certificate are unchanged; only the division of labor between validation
and certification is made explicit.

The reduced case57 API run gives
\[
F_{\rm AC}(0)=F_{\rm AC}((-2,2))=1,\qquad
F_{\rm AC}((-4,3))\ \text{unresolved}.
\]
Because the 10-degree point has no incumbent, the physical admission
predicate fails before any Kocuk lower-bound question arises. The status is
`PARTIAL / NO_GO`; neither the 196-anchor root nor a Luo master is released.

## Official case118 API one-PST network-scale gate

The next experiment separates network scale from combinatorial scale. The
completed case30 row retains the multi-PST, 13-position role. On unchanged
official `case118_ieee__api`, define only
\[
\mathcal E_{118}^{(1)}=(36),\qquad
\mathcal K_{118}^{(1)}=\{-6,\ldots,6\},\qquad
\phi(k)=2.5^\circ k,\qquad c_{\rm PST}(k)=0.
\]
Branch 36 connects buses \(8\) and \(30\) and lies on a cycle. The registered
training points are \(k_I=3\) and \(k_F=6\), so the far shift is 15 degrees.
Their fixed-DC admission signals are
\[
\Delta_{\rm DC}(k_I)=0.0503010,\qquad
\Delta_{\rm DC}(k_F)=0.0959144.
\]
They are neither truth nor master inputs.

At zero phase, adding or removing a declared zero-shift PST does not change
the AC equations. Hence the same-network physical zero incumbent from the
frozen two-PST screen may be reused only as \(U_{\rm AC}(0)\) and as a warm
start. It cannot provide a global lower bound. The bounded physical gate is
\[
F_{\rm AC}(k_I)=F_{\rm AC}(k_F)=1,\qquad
\frac{U_{\rm AC}(0)-U_{\rm AC}(k_F)}
{|U_{\rm AC}(0)|}\ge0.05,
\]
together with the registered loading, generation-transfer, branch-flow, and
worker predicates. Final economic certification remains the responsibility
of the unchanged Kocuk--Luo lower and upper bounds.

For one selector block of width 13, the order-one perspective root contains
\[
N_{\rm anchor}=1+13=14
\]
points: one uniform product-simplex point and thirteen \(0.9\)-weighted
fractional core points. None is a one-hot fixed-tap point. Therefore the
anchor count is not used as a nonenumeration statistic; the later formal
certificate must instead show that the Luo algorithm does not evaluate all
13 fixed-tap recourse vectors. A physical GO releases only the official case
identity and branch 36 to this unchanged Clarabel root. It does not release
\(k_I\), \(k_F\), any screened objective, bound, or AC state. Until strict
root, formal scenario, strict Luo, integrated Kocuk--Luo, original AC,
benefit, and fixed-tap nonenumeration gates pass, the row remains
`PARTIAL / NOT COMPLETE`.

The executed one-PST screen gives
\[
F_{\rm AC}(3)=F_{\rm AC}(6)=1,\qquad
\frac{U_{\rm AC}(0)-U_{\rm AC}(6)}
{|U_{\rm AC}(0)|}=0.0464315.
\]
The physical loading and generation-transfer diagnostics pass, but the
registered five-percent inequality does not. Moreover, the largest flow
change among the ten most loaded zero-tap branches is only \(6.18\) MVA,
below the registered \(10\) MVA mechanism threshold. Therefore
\[
G_{\rm AC}^{118,1}=0,
\]
and the 14-anchor root is not instantiated. The row is frozen
`PARTIAL / NO_GO`; no observed near-miss is rounded into a passing claim.

## Case118 API two-PST order-one root gate

The physical two-PST case remains distinct from the rejected one-PST
reduction. Its factor-only root input is
\[
\mathcal E=(36,50),\qquad
\mathcal K=\{-6,\ldots,6\}^2,\qquad
\phi_p(k_p)=2.5^\circ k_p,\qquad c_{\rm PST}=0.
\]
No fixed training tap, objective, AC state, or bound is part of this input.
The prior original-AC artifact is used only as an external statement that a
physical upper-bound admission exists.

Before constructing all order-two interactions, the complete order-one
product-simplex anchor family is
\[
\mathcal A_1=
\{\bar y\}\cup
\{y^{p,\ell}:p\in\{1,2\},\ \ell\in\{-6,\ldots,6\}\},
\qquad |\mathcal A_1|=27.
\]
Each \(y^{p,\ell}\) places weight \(0.9\) on one level of block \(p\),
distributes \(0.1\) across its remaining levels, and keeps the other block
uniform. Hence all anchors are fractional and
\[
|\mathcal A_1|=27<169=|\mathcal K|.
\]
For each anchor, the unchanged Clarabel path must return a solver-backed
perspective recourse cut. The gate is
\[
N_{\rm cut}=N_{\rm anchor}=27,\qquad
Q_{\rm floor}\in\mathbb R,\qquad
\max_{a\in\mathcal A_1}
|q_a^{\rm primal}-q_a^{\rm dual}|\le10^{-4}.
\]
Only this conjunction may authorize a separately preregistered order-two
family of
\[
1+2(13)+13^2=196
\]
anchors. The order-one result is a compute and conic-compatibility gate, not
a Kocuk spatial-tree or Luo closure; M remains forbidden until order two
passes.

The executed root satisfies the structural and finite-floor predicates:
\[
N_{\rm cut}=N_{\rm anchor}=27,\qquad
Q_{\rm floor}=182746.7841,
\]
but its maximum absolute reconstructed dual gap is
\[
\Delta_{\rm dual}^{\rm abs}=0.0478254>10^{-4}.
\]
Therefore the preregistered absolute-only gate returns \(G_{\rm root}=0\),
and this run does not release order two.

This observed failure does not imply that the generated affine rows are
invalid. For every recourse cut \(a\), the implementation certifies its
anchor support with
\[
\widehat q_a^{\,D}
=q_a^D-\left(
|q_a^P-q_a^D|
+10^{-8}\max\{1,|q_a^P|,|q_a^D|\}
+10^{-8}
\right).
\]
Thus the full observed primal-dual difference is already removed from the
cut constant. Elsewhere in the frozen implementation, Kocuk nodes and leaf
parametric cuts use the dimensionally consistent rule
\[
\Delta_{\rm dual}^{\rm abs}\le10^{-4}
\quad\lor\quad
\frac{\Delta_{\rm dual}^{\rm abs}}
{\max\{1,|q^P|,|q^D|\}}\le10^{-6}.
\]
The absolute-only root result remains `PARTIAL / NO_GO`; applying the
pre-existing relative branch requires a distinct preregistered audit and
cannot retroactively change this result.

The distinct scale-aware audit keeps every mathematical and numerical object
fixed and changes only the reported quality predicate to the pre-existing
Kocuk/leaf disjunction. For each unchanged cut \(a\), define
\[
s_a=\max\{1,|q_a^P|,|q_a^D|\},\qquad
r_a=\frac{|q_a^P-q_a^D|}{s_a}.
\]
It passes only if
\[
\forall a\in\mathcal A_1:\quad
|q_a^P-q_a^D|\le10^{-4}\ \lor\ r_a\le10^{-6},
\]
and
\[
\frac{\widehat q_a^{\,D}-q_a^P}{s_a}\le10^{-6}.
\]
The second inequality directly audits anchor conservatism after the full gap
and safety margin have been subtracted. No tap, objective, AC state, solver
option, numerical profile, cut, or floor coefficient is changed. A passing
audit may authorize only a new order-two preregistration; it is not itself a
strict Luo or integrated certificate.

The scale-aware run gives
\[
\max_{a\in\mathcal A_1}r_a
=2.6081\times10^{-7}<10^{-6},
\qquad
N_{\rm accepted}=27,\quad N_{\rm rejected}=0.
\]
The maximum normalized anchor dominance is
\(-1.0003\times10^{-8}\), so all shifted affine supports remain below their
anchor primal values. Therefore the scale-consistent gate passes and may
release a separately frozen 196-anchor order-two root. No Luo or final
closure follows from this order-one result alone.

## Case118 API two-PST complete order-two root

The released factor-only family is
\[
\mathcal A_2=\mathcal A_1\cup
\{y^{1,\ell_1;2,\ell_2}:
\ell_1,\ell_2\in\{-6,\ldots,6\}\},
\]
so
\[
|\mathcal A_2|=1+2(13)+13^2=196.
\]
Every pair anchor places weight \(0.9\) on one level in each block and
distributes the remaining mass locally; no anchor is a one-hot fixed-tap
vector. The 196-anchor count is therefore reported separately from later
fixed-tap oracle visits and is not itself a nonenumeration statistic.

For every \(a\in\mathcal A_2\), unchanged default Clarabel constructs the
same certified affine recourse row. The root passes only if
\[
N_{\rm cut}=N_{\rm anchor}=196,\qquad
Q_{\rm floor}\in\mathbb R,
\]
\[
\Delta_a^{\rm abs}\le10^{-4}
\quad\lor\quad
\Delta_a^{\rm abs}/s_a\le10^{-6},
\]
and the shifted row remains below its anchor primal value within \(10^{-6}\)
relative tolerance. A pass authorizes only an independently frozen formal
scenario set. It does not instantiate the Luo master or claim spatial,
integrated, AC, benefit, or nonenumeration closure.

The executed order-two run terminates before completing \(\mathcal A_2\):
\[
\exists a\in\mathcal A_2:
\operatorname{Solve}_{\rm Clarabel}(a)=\texttt{SolverError}.
\]
Consequently
\[
N_{\rm cut}\ne196,\qquad Q_{\rm floor}^{(2)}\notin\mathbb R,
\qquad G_{\rm root}^{(2)}=0.
\]
This failure precedes any absolute-or-relative dual-quality audit; unlike the
order-one warning, there is no generated row whose validity can be recovered
by scale normalization. Under the frozen no-fallback architecture, formal
scenarios and the Luo master remain forbidden. The case118 row is therefore
`PARTIAL / NO_GO`, despite its positive physical and order-one evidence.

## Case30 profile-A publication closure boundary

The current highest-value positive row is the already frozen deterministic
case30 profile-A model
\[
\mathcal E_{\rm PST}=(0,17),\qquad
\mathcal K=\{-6,\ldots,6\}^2,\qquad
\phi_d=2.5^\circ k_d,\qquad c_{\rm PST}(k)=0.
\]
Both PST branches lie on cycles. The first stage remains two separate
13-level one-hot blocks with 26 binaries; the \(13^2=169\) Cartesian product
is analytical only. The selected first-stage vector is \(k^M=(4,0)\), and it
enters the unchanged second-stage AC and conic recourse equations through the
phase-shift terms.

The immutable M artifact establishes
\[
\begin{aligned}
[L_M,U_M]&=[6726.843487,\ 6727.221116],\\
g_M&=0.005613\%,\qquad
N_{\rm access}=39<169,\\
\text{strict Luo}&=\text{PASS},\\
\text{integrated Kocuk--Luo}&=\text{PASS},\\
\text{final spatial certificate}&=\text{PASS},\\
\text{selected-tap original AC}&=\text{PASS}.
\end{aligned}
\]
It has zero missing dual leaves, zero scenario-worker failures, and no
Cartesian truth input. Its publication wrapper is `PARTIAL` solely because
two optional partition-reference constructions failed. Accepted baseline,
fractional, Pareto, leaf-dual, and CGLP rows remain individually certified.
Consistent with the frozen profile-A protocol and the later user-approved
gate, unavailable reference strengthening and Pareto row count are diagnostic;
they do not invalidate the certified lower and upper bounds.

The independent B2 comparator is now frozen on exactly the same physical
factor, but its information set excludes \(k^M,L_M,U_M\), every M cut and
partition, all M AC states, and all 169-point truth tables. It solves the
existing factorized pOBBT-MISOCP model
\[
\min_{y,x}\ Q_{B2}(x,y)
\quad\text{s.t.}\quad
\sum_{\ell=-6}^{6}y_{d\ell}=1,\quad
y_{d\ell}\in\{0,1\},
\]
with the unchanged profile-A recourse relaxation. Comparator passage requires
a finite ordered interval with relative gap at most \(0.02\), original-AC
feasibility of its own selected tap, 26 factorized binaries, no Cartesian
materialization, zero tap cost, and zero worker failures.

After B2, the remaining physical-value test is a post-M zero-tap objective
ceiling certificate. It may read the completed M tap and selected-tap AC upper
bound only after optimization. For a preregistered relative benefit
\(\beta\), zero-tap infeasibility under
\[
J_{\rm AC}(0)\le \frac{U_{\rm AC}(k^M)}{1-\beta}
\]
proves
\[
\frac{J_{\rm AC}(0)-U_{\rm AC}(k^M)}{J_{\rm AC}(0)}>\beta.
\]
Choosing and freezing \(\beta\) precedes that AC solve. Closure additionally
requires this certified benefit to exceed \(U_M-L_M\); no M rerun or
post-result selector change is permitted.

The independent B2 execution preserves the factorized information boundary
but does not return a comparator interval:
\[
\operatorname{status}_{B2}=\texttt{NUMERIC},\qquad
N_{\rm sol}=0,\qquad
\underline J_{B2}^{\rm log}=6681.528648.
\]
Because Gurobi supplies no incumbent and CVXPY raises `SolverError`, the logged
bound is not promoted into the case certificate and no original-AC recovery
is run. B2 therefore remains `PARTIAL`; no retry or numerical retuning is
allowed. This does not alter \([L_M,U_M]\) or any Luo--Kocuk certificate, but
it prevents a claim of complete same-factor B2 comparator agreement.

For the frozen value threshold \(\beta=0.05\), the post-M solve returns
\[
\operatorname{Solve}_{\rm AC}
\left(k=0,\ J\le7081.2853856\right)
=\texttt{INFEASIBLE}.
\]
Since \(U_{\rm AC}(k^M)=6727.2211164\),
\[
J_{\rm AC}(0)>
\frac{U_{\rm AC}(k^M)}{1-0.05}
\quad\Longrightarrow\quad
\frac{J_{\rm AC}(0)-U_{\rm AC}(k^M)}
{J_{\rm AC}(0)}>0.05.
\]
The absolute benefit is therefore greater than \(354.0642693\), whereas
\[
U_M-L_M=0.3776293.
\]
The benefit-to-width ratio exceeds \(937.59\). This establishes material
original-AC value without using the zero-tap screen as a master input or
changing any first- or second-stage decision.

The current final adjudication separates two claims. The deterministic
two-PST 13-position Kocuk--Luo/AC/nonenumeration core is complete when all
above M and benefit predicates pass under the already frozen
diagnostic-only reference policy. The independent same-factor B2 comparator
remains `PARTIAL` and cannot be inferred from the core certificate. This
separation preserves both the positive theorem evidence and the negative
comparator result without calling the overall project complete.

The executed finalizer verifies every core predicate and records
\[
\boxed{
\texttt{PASS\_CASE30\_PROFILE\_A\_CORE\_CLOSURE}
}
\]
with the suffix `B2_COMPARATOR_PARTIAL`. Accordingly, the admissible
case-level statement is complete deterministic two-PST, 13-position,
zero-cost PST optimization with solver-backed Kocuk spatial branching,
strict Luo aggregation, integrated certification, original-AC value, and
factorized nonenumeration. The admissible comparator statement remains
negative: no complete same-factor B2 interval or tap agreement is available.

## Raw-dual fallback provenance for strict Luo certification

For each scenario oracle \(O_s\), a master CGLP may be backed by either a
complete leaf-parametric bundle \(B_s\) or the complete raw Kocuk frontier
\(R_s\). An incomplete optional leaf-parametric attempt is never admitted as
a cut source. If that attempt times out while
\[
\operatorname{coverage}(R_s)=\mathrm{PASS},\qquad
n_s^{\mathrm{missing\ dual}}=0,
\]
the CGLP builder already uses \(R_s\). Its backing record must therefore be
the raw-normalized view
\[
\widetilde O_s
=O_s\setminus B_s,\qquad
\operatorname{status}(B_s)
=\texttt{NOT\_APPLICABLE\_RAW\_CGLP\_FALLBACK}.
\]
This is a certificate-provenance correction, not a new relaxation or
fallback algorithm. The CGLP coefficients, constant, anchor, dual rows,
Kocuk partition, and worst-case probability aggregation are unchanged:
\[
\gamma_s(y;O_s)=\gamma_s(y;\widetilde O_s).
\]
Only \(\widetilde O_s\), rather than the original record carrying an
irrelevant failed optional attempt, is attached to the accepted raw-dual
CGLP. Strict Luo still requires complete raw frontier coverage, zero missing
dual rows, a valid CGLP certificate, and a feasible final master. A partial
leaf-parametric bundle itself remains inadmissible.

The corresponding robust reproduction retains the four frozen scenario
recourse functions \(Q_s(y)\), nominal probabilities
\(\bar p=(1/4,1/4,1/4,1/4)\), and the ambiguity set
\[
\mathcal P=\left\{p\ge0:\ \mathbf 1^\top p=1,
\lVert p-\bar p\rVert_1\le0.1\right\}.
\]
Its first-stage problem remains
\[
\min_{y\in\mathcal Y_{13}\times\mathcal Y_{13}}
\ \max_{p\in\mathcal P}\sum_{s=1}^{4}p_sQ_s(y),
\]
with 26 factorized binaries and no materialized 169-vector product. The
replication changes only CGLP backing provenance. Closure requires a
one-percent M interval, strict Luo, integrated Kocuk--Luo, a three-node
branching certificate, zero missing dual leaves, original-AC feasibility of
the selected tap in all four scenarios, a tap of at least ten degrees, and
at most one-half of the analytical tap product accessed. Optional
Pareto/reference construction failures remain diagnostic; they cannot
substitute for any strict dual or branching requirement.

The frozen reproduction returns
\[
y^\star=(4,0),\qquad
[L_M,U_M]=[6721.195620286526,\ 6721.195815958056],
\]
so the certified relative gap is \(2.9113\times10^{-8}\), or
\(2.9113\times10^{-6}\) percent. Strict Luo, integrated Kocuk--Luo, and the
three-node branching certificate all pass. The accepted CGLPs cover 170
dual-backed and 363 certified-infeasible leaves with zero missing dual
leaves. The active path accesses 38 of 169 tap vectors and never materializes
the Cartesian product.

An independent selected-tap original-AC audit returns physical solutions for
all four scenarios with maximum balance residual below
\(3.3\times10^{-11}\) and zero limit violation. Its standalone Gurobi lower
bounds are not used as a second global certificate; the robust M interval
already supplies the global lower bound and the original-AC points supply its
feasible upper bound. Accordingly, no fresh robust zero-tap benefit is
claimed. The separate deterministic profile-A row remains the physical-value
certificate, while this row closes the multi-scenario strict decomposition
claim on the same network, PST placement, tap domain, and selected tap.

The final combined evidence statement is therefore a conjunction, not a
transfer of one row's certificate to another:
\[
\mathcal C_{\mathrm{case30}}
=\mathcal C_{\mathrm{profileA,value}}
\cap\mathcal C_{\mathrm{four\ scenario,robust}}.
\]
The first set certifies the ten-degree zero-cost choice and strictly more than
five-percent original-AC value. The second certifies the four-scenario
distributionally robust Kocuk--Luo interval, strict aggregation, spatial
branching, original-AC physics, and factorized nonenumeration. Profile A is
one of the four robust scenarios, and both rows select \((4,0)\), but no fresh
robust zero-tap benefit is inferred. Independent B2 remains partial.

## Case14 zero-infeasible strict-bridge admission

For the new case14 row, exact zero-tap infeasibility is admissible. This does
not alter the two-stage model. It changes only which first-stage points have
finite recourse:

\[
\mathcal Y_F
=\{y\in\mathcal Y_{13}^4:Q_s(y)<+\infty\ \forall s\},\qquad
0\notin\mathcal Y_F,
\]
\[
\min_{y\in\mathcal Y_F}
\max_{p\in\mathcal P}\sum_{s=1}^3p_sQ_s(y).
\]

If at least one enforced scenario proves the all-zero vector infeasible, the
first-stage vector is outside \(\mathcal Y_F\), even when zero is feasible in
other scenarios. The ordinary factorized one-hot no-good
\[
\sum_{d=1}^{4}y_{d,0}\le3
\]
is then valid for the common first-stage master. Requiring zero infeasibility
in every scenario is sufficient but not necessary. A timeout, missing
incumbent, or worker failure in any scenario is not such a proof. No finite
percentage benefit relative to zero is defined or claimed.

The preregistered strict bridge uses four cycle branches
\((0,1,2,7)\), thirteen positions per PST, \(2.5^\circ\) per position,
range \([-15^\circ,15^\circ]\), and zero direct tap cost. Its frozen far
sentinel is
\[
k^F=(-3,-4,-1,-1),\qquad \|k^F\|_\infty=4.
\]
Let \(\mathcal E_{16}\) be the immutable first sixteen nonzero points emitted
by the factorized master ordering. For scenario AC upper and lower bounds
\(U_s(k)\) and \(L_s(k)\), define
\[
U_F=\max_{p\in\mathcal P}\sum_sp_sU_s(k^F),\qquad
L_E=\min_{k\in\mathcal E_{16}\cap\mathcal Y_F}
\max_{p\in\mathcal P}\sum_sp_sL_s(k).
\]
The physical gate requires \(k^F\in\mathcal Y_F\), at least four robustly
feasible points among the first eight and five among all sixteen, and
\[
L_E-U_F>0,\qquad
\frac{U_E-U_F}{U_E}\ge0.006,
\]
where \(U_E\) is the best robust feasible early-point upper bound. Thus the
value statement is feasibility restoration plus solver-backed dominance over
feasible near points, not improvement over an undefined zero objective.

Only after that AC gate passes may the unchanged Clarabel order-two
factorized root run. Four selector blocks give
\[
1+4(13)+\binom42(13^2)=1067<13^4=28561
\]
solver-backed anchors. All three roots must return `PASS`, finite floors,
exact structural counts, and maximum audited dual gap at most \(10^{-4}\).
Even a passing double gate authorizes only a separately preregistered M run
with a \(0.5\%\) target; it is not strict Luo, integrated Kocuk--Luo, B2, or
case closure.

The executed held-out AC gate satisfies every physical, width, loading,
dominance, cost, and worker predicate. Zero is exact infeasible in the anchor
scenario and physical in the two jitter scenarios, so \(0\notin\mathcal Y_F\)
under the common first-stage model. The far tap is robustly physical, five
early taps are robustly physical, its observed advantage is \(0.8197\%\), and
\[
L_E-U_F=23.8638334>0.
\]

The corrected root gate nevertheless returns `NO_GO`. All three scenarios
produce finite 1067-cut pools with the exact factorized selector structure.
Two roots return `PASS`, but the third returns `SOLVER_WARNING` with maximum
audited dual objective gap
\[
2.1829199977\times10^{-4}>10^{-4}.
\]
Thus structural nonenumeration passes while the frozen strict dual predicate
fails. No M, strict Luo, integrated Kocuk--Luo, B2, or case14 13-position
closure follows from this row.

## Case14 fresh two-scenario zero-admissibility bridge

The revised case definition does not require the all-zero first-stage tap to
have finite recourse. The next bounded bridge keeps the previously frozen
case14 anchor \(s=0\) and adds exactly one newly generated held-out row
\(s=1\), whose seed and row index are fixed before its factors or outcomes are
opened. With nominal probabilities \((1/2,1/2)\) and total-variation radius
\(0.1\), the formal value is
\[
  \min_{y\in\mathcal Y_{13}^{4}}
  \max_{p\in\mathcal P_{0.1}}
  \sum_{s=0}^{1}p_s Q_s(y).
\]
If either scenario proves \(Q_s(0)=+\infty\), the common first-stage zero
vector is excluded by the existing factorized no-good; no finite percentage
benefit relative to zero is then claimed. If zero is physical in both
scenarios, the far sentinel must instead beat its ambiguity-robust lower bound
by at least five percent.

The physical gate evaluates only zero, the immutable first sixteen postzero
factorized-master points, and the frozen ten-degree sentinel
\((-3,-4,-1,-1)\). It requires robust far feasibility, at least \(4/8\) and
\(5/16\) robust early points, at least \(75\%\) far loading, a \(0.6\%\)
observed far-over-near margin, and strictly positive solver-backed conservative
dominance. These observations are gate data only and may not enter a future
master.

Only a physical PASS opens the two unchanged Clarabel order-two roots. Each
must produce
\[
  1+4(13)+\binom42 13^2=1067<13^4=28561
\]
cuts with exact selector structure and audited dual gap at most \(10^{-4}\).
A double PASS authorizes only a separately preregistered pure-V4 M run with a
one-percent target. It is not itself strict Luo, integrated Kocuk--Luo, B2, or
case closure.

The frozen gate passes. The anchor exactly excludes zero while the fresh
held-out row resolves zero physically, so the common first-stage zero vector
is infeasible without treating a timeout as proof. The ten-degree sentinel is
physical in both rows at loading ratios \(0.83767\) and \(0.83834\); five of
the first sixteen master points are robustly physical. Its observed robust
near-point advantage is \(0.8148\%\), and the conservative dominance margin is
\(23.8441\). Both 1067-cut roots return `PASS`, with maximum audited dual gaps
\(7.2314\times10^{-5}\) and \(6.4991\times10^{-5}\). The row therefore opens
M preregistration but remains `PARTIAL / NOT COMPLETE` until the complete
Luo--Kocuk decomposition and final certificates execute.

Before a six-hour formal run, a frozen 3600-second trajectory tests the
unchanged pure-V4 master on the factor-only scenario artifact. It starts from
zero, uses the existing exact infeasibility no-good, Gurobi only for reused
ordinary OBBT, and Clarabel for Kocuk nodes, leaf duals, CGLP, and Luo
aggregation. The trajectory releases a formal run only if it selects a tap of
at least ten degrees, reaches a relative interval no wider than ten percent,
passes strict and integrated Kocuk--Luo, creates at least one complete CGLP
with no missing dual leaf, preserves one persistent master build, and touches
at most half of the analytical domain. No trajectory tap, cut, bound, or
solver state may enter the formal run.

The trajectory returns `NO_GO`. After 3601 seconds it has one persistent
master build, 235 master iterations, 472 scenario calls, and 236 distinct tap
vectors, but no feasible incumbent. Its finite lower bound is \(2407.2188\);
the upper bound and relative gap are undefined. The run creates 235
pointwise feasibility no-goods, 12 leaf feasibility cuts, 4 dual-backed
leaves, and 496 certified-infeasible leaves, but zero CGLP cuts and two missing
dual leaves. Strict Luo and integrated Kocuk--Luo therefore remain `PARTIAL`.
This is a solver-backed diagnosis of a feasible-island discovery bottleneck:
allowing zero infeasibility enlarges admissible case design, but the unchanged
master cannot claim nonenumerative closure merely by excluding infeasible tap
vectors one at a time. No six-hour formal M, B2, or finalizer is authorized.

The corresponding causal ablation removes only the zero-infeasible anchor and
keeps the sole fresh held-out draw whose index was fixed before any AC or root
outcome. Its deterministic recourse is
\[
  \min_{y\in\mathcal Y_{13}^{4}} Q_{\mathrm{fresh}}(y).
\]
The M run still receives no precomputed zero or far solution; it must solve
zero itself and then proceed through the same pure-V4 path. A frozen
1800-second trajectory uses the same ten-percent, far-tap, strict/integrated,
CGLP, complete-dual, AC, persistence, and nonenumeration gates. This isolates
whether the missing initial upper bound, rather than the four-by-thirteen
selector dimension itself, caused the two-scenario failure.

The deterministic trajectory restores the complete decomposition chain but
not a useful global interval. It forms 58 CGLP cuts, has two dual-backed and
sixteen certified-infeasible leaves with zero missing leaves, and passes
strict Luo, integrated Kocuk--Luo, and original AC. Yet after 1804 seconds it
retains the zero tap and interval
\[
  [2407.1465,\ 3481.6172],
  \qquad \mathrm{gap}=30.8613\%.
\]
Only six analytical taps are touched. Hence the zero-infeasible anchor explains
the missing incumbent in the robust run, but not the weak four-by-thirteen
lower bound or failure to discover a far optimizer. The deterministic formal
run is also not authorized.

## Network-scale factor-isolation gate

Network scale is tested independently of the already closed 13-position
dimension. On case118, four cycle PSTs use the sparse physical sets
\[
\Theta_d=\{-6^\circ,0^\circ,6^\circ\},\qquad d=1,\ldots,4,
\]
with zero direct tap cost. The factorized selector has 12 binaries and
represents \(3^4=81\) analytical vectors without constructing their product.
The order-one root uses
\[
1+\sum_{d=1}^4|\Theta_d|=13<81
\]
perspective anchors.

For each root cut \(j\), the unchanged Kocuk dual acceptance rule is
\[
g_j^{\mathrm{abs}}\le10^{-4}
\quad\text{or}\quad
g_j^{\mathrm{rel}}\le10^{-6}.
\]
The training gate additionally compares the global factorized root floor
\(L_0\) with the best physical upper bound \(U_{\mathrm{nz}}\) among six
immutable AC screen points:
\[
\frac{U_{\mathrm{nz}}-L_0}{|U_{\mathrm{nz}}|}\le 0.05,
\qquad
\frac{U_0-U_{\mathrm{nz}}}{U_0}\ge0.002.
\]
These inequalities are compute-admission conditions, not a theorem or a
publication certificate. Screened taps, objectives, bounds, and AC states may
not enter a later master.

The executed root has
\[
L_0=93312.8565953,\qquad
\max_j g_j^{\mathrm{rel}}=2.4359\times10^{-7},
\]
and all 13 cuts pass the scale-aware dual rule. The physical gate fails:
the best resolved nonzero screen point has
\[
U_{\mathrm{nz}}=98376.8109378>U_0=97213.6073951,
\]
so the observed improvement is \(-1.1965\%\), while the root-to-nonzero
interval is \(5.1475\%\). The frozen status is `PARTIAL / NO_GO`; no master,
B2, finalizer, or sparse-domain scale closure follows.

## Case118 full-domain trajectory gate

The distinct full-domain scale route restores all thirteen one-degree
positions:
\[
\mathcal K_d=\{-6,-5,\ldots,5,6\},\quad d=1,\ldots,4,\qquad
|\mathcal K|=13^4=28561.
\]
The active M model remains the unchanged factorized V4 construction with 52
one-hot binaries, order-one perspective and fractional anchors, Gurobi-native
ordinary OBBT, Clarabel Kocuk/leaf/CGLP solves, full inherited-partition
transfer, and zero direct tap cost. The gate uses one deterministic scenario,
an 1800-second main budget, a one-percent solver target, 31 spatial nodes,
and zero-tap-first initialization. It deliberately omits a final branching
certificate because its role is only to decide whether a longer formal run
has sufficient prior support.

The trajectory admission conditions include
\[
\frac{U-L}{|U|}\le0.025,\qquad L\ge95000,
\]
strict Luo and integrated Kocuk--Luo `PASS`, at least one complete CGLP,
zero missing dual leaves, original-AC physics, a nonzero selected tap, and
factorized access at no more than half of the analytical product.

The executed path selects
\[
k=(-6,-6,6,-6)
\]
and returns
\[
L=94660.6917638,\qquad
U=98635.6693312,\qquad
\frac{U-L}{U}=4.02996\%.
\]
It produces 74 CGLP cuts, 8 dual-backed leaves, zero missing leaves, 848
parametric OBBT rows, and 4490 cycle cuts. Strict Luo and integrated
Kocuk--Luo both pass. The selected original-AC point has balance residual
\(7.86\times10^{-11}\) and zero limit violation. Only 5 complete oracle
vectors and 10 combined oracle/reference vectors are touched, i.e.,
\(10/28561=0.0350\%\).

The gap and lower-bound gates fail, and no final branching certificate is
available. One optional partition reference, five ordinary OBBT attempts, and
one selected-perspective attempt also fail within the fixed budget, without
invalidating the accepted strict dual frontiers. The immutable status is
`PARTIAL / NO_GO`; no longer formal case118 run, B2 rerun, or finalizer is
released.

The result artifact also records an extra diagnostic named `master_reused`
as false because it compares logical-solve and low-level reoptimization
counts that need not be ordered. The preregistered persistence requirement is
the model-build count, which is exactly one and therefore passes. This
diagnostic does not affect the `NO_GO` conclusion because both substantive
trajectory inequalities fail.

## New case14 zero-admissible root-order case screen

The new case14 design does not impose finite recourse at the all-zero tap:
\[
\mathcal Y_F=\{y\in\mathcal Y_{13}^{4}:Q(y)<+\infty\},\qquad
0\in\mathcal Y_F\ \text{is optional}.
\]
If the original-AC solve terminates exactly `INFEASIBLE`, then
\(0\notin\mathcal Y_F\). A timeout, missing incumbent, or worker failure is
unresolved and cannot establish this condition. With zero infeasible, no
finite percentage improvement relative to zero is defined; the physical
claim is feasibility restoration and certified comparison among feasible
nonzero taps.

The prior two-scenario trajectory showed that this admission rule alone is
insufficient: 236 pointwise exclusions produced no incumbent. The new
training discriminator therefore uses the same order-one perspective root as
M before reading any AC label. For a deterministic load profile \(f\), let
\(\mathcal C^{(1)}(f)\) be the 53 factorized root cuts and recursively define
\[
k^r=\arg\min_{k\in\mathcal Y_{13}^{4}
 \setminus\{0,k^1,\ldots,k^{r-1}\}}
\max\left\{\underline Q(f),\,
 \max_{c\in\mathcal C^{(1)}(f)}c(y(k))\right\},
\quad r=1,\ldots,32.
\]
This is a sequence of 32 persistent factorized-master solves, not a
\(13^4\) tap expansion.

The load family interpolates only between two previously frozen case14 rows:
\[
f(w)=(1-w)f_{\mathrm{fresh}}+wf_{\mathrm{anchor}},
\qquad w\in\{0,0.05,\ldots,1\}.
\]
The smallest registered \(w\) after a physical-zero row for which zero is
exactly infeasible and the frozen ten-degree sentinel remains physical is
retained. Its root-ranked sequence must have a physical point among the first
eight, at least eight physical points among 32, and at least two physical
far points with \(\|k\|_\infty\ge4\). The best physical far point must beat
every tested physical near point in solver-backed lower-versus-upper
comparison and reach 75-percent branch loading.

This is a TRAIN case-design gate only. A pass releases a separately
preregistered held-out factor-only formal scenario and unchanged original-AC
and order-two gates. Screened taps, ranks, objectives, bounds, states, and
cuts cannot enter M. Kocuk, Luo, CGLP, the master, solver ownership, network
data, costs, topology, and zero PST direct cost are unchanged.

The frozen execution locates the intended physical transition:
\[
w=0.30:\ 0\in\mathcal Y_F,\qquad
w=0.35:\ 0\notin\mathcal Y_F,\quad k^F\in\mathcal Y_F.
\]
At \(w=0.35\), the sentinel loading is \(83.8103\%\). The order-one root
forms all 53 cuts on 52 selectors, but its maximum audited dual objective gap
is
\[
2.18618\times10^{-4}>10^{-4}.
\]
The preregistered strict-root condition therefore fails before root-ranked AC
labels are opened. No rank, tap truth, objective, state, M, B2, or finalizer
is released. The result is `PARTIAL / NO_GO`, not a case14 closure.

The bounded follow-up does not alter this failed row. It treats all already
certified zero-infeasible weights
\[
\mathcal W_I=\{0.35,0.40,\ldots,1.00\}
\]
as a fixed TRAIN atlas. The \(w=0.35\) root is reused byte-for-byte, and the
unchanged 53-anchor order-one root is solved once at each of the thirteen
untested weights. Let
\[
\mathcal W_S=\{w\in\mathcal W_I:
g_{\max}^{\mathrm{dual}}(w)\le10^{-4},\
n_{\mathrm{cut}}(w)=53\}.
\]
Only \(w^\star=\min\mathcal W_S\), if it exists, may generate the 32
AC-blind root-master ranks. If \(\mathcal W_S=\varnothing\), the atlas stops
without any AC call. If the ranked physical gate fails, it also stops without
formal scenarios or M. This separates a local root warning from interval-wide
incompatibility without a solver fallback or threshold change.

The first atlas execution has no scientific decision because its diagnostic
ranker directly wrapped perspective rows instead of using the deterministic
Luo aggregation used by M. At \(w=0.40\), the unchanged root itself is strict:
\[
n_{\mathrm{cut}}=53,\qquad
g_{\max}^{\mathrm{dual}}=1.54986\times10^{-5}.
\]
The direct wrapper fails while adding its first HiGHS constraint. With the
production map
\[
\mathcal C^{(1)}
=\operatorname{InitialMasterCuts}
(\{\text{perspective rows}\},p_1=1,\rho=0),
\]
the same persistent master is optimal, selects \((0,0,-6,0)\) after excluding
zero, and has zero cut violation. A frozen V2 reruns the original atlas with
only this production conversion substituted. It changes no root, profile,
gate, threshold, solver, or mathematical row.

The corrected atlas shows that root strictness is not the binding case-design
obstruction. Twelve of thirteen new roots pass; the selected \(w=0.40\) root
has maximum dual gap \(1.54986\times10^{-5}\). Its first 32 factorized-master
ranks all fix the third PST at \(-6\), beginning with
\[
(0,0,-6,0),\ (-1,0,-6,0),\ (0,-1,-6,0).
\]
Every one of the 32 is exactly original-AC infeasible. In contrast, the
independently frozen sentinel \((-3,-4,-1,-1)\) remains physical with
objective \(3295.3508\) at a \(1.9735\%\) fixed-tap gap.

Thus the feasible restoration island and the root lower-bound basin are
disjoint on this family. This is stronger than the earlier 236-point
trajectory symptom: the unchanged production root itself ranks an
AC-infeasible saturated third-PST face ahead of the known physical region.
The atlas is `PARTIAL / NO_GO`; no held-out formal scenario, order-two gate,
M, B2, or finalizer is authorized.

## Case14 bus-3 corridor alignment funnel

The next case family changes the physical load distribution rather than the
relaxation. Branch 2 connects buses 2 and 3, and bus 3 has active demand but
no active generator. Let \(P_3^0\) be its base active load and
\(P_D^0\) the sum at all other positive-load buses. For transfer share
\(\tau\) and total scale \(s\), common bus multipliers are
\[
m_3(s,\tau)=s\left(1+\tau\frac{P_D^0}{P_3^0}\right),\qquad
m_i(s,\tau)=s(1-\tau),\quad i\in D.
\]
Thus
\[
\sum_i m_i(s,\tau)P_i^0=s\sum_iP_i^0,
\]
while the same bus multiplier is applied to active and reactive demand. The
registered grid is
\[
s\in\{1.1,1.2,1.3,1.4,1.5\},\qquad
\tau\in\{0.1,0.2,0.3,0.4,0.5\}.
\]

The physical hypothesis is that the root-preferred tap
\[
k^R=(0,0,-6,0)
\]
uses a \(-15^\circ\) phase on branch 2 to move low-cost generation into the
bus-3 corridor. Fifty DC LPs compare \(k=0\) and \(k^R\). At most two
zero-infeasible and two beneficial zero-feasible profiles are retained by a
predeclared order.

Each retained factor-only profile receives the unchanged 53-anchor order-one
root. Only a strict root freezes its first 16 production-master ranks before
AC truth is opened. A training row passes only if \(k^R\) is physical, a
physical rank appears among the first four, at least four ranks are physical,
a physical far rank reaches 75-percent loading, and its incumbent is below
the relevant fixed-tap comparator lower bound. The observed advantage must be
at least five percent against feasible zero or two percent against the best
physical near tap when zero is exactly infeasible.

The maximum work is 50 DC LPs, 212 Clarabel anchors, and 76 original-AC
solves. The 28,561-point tap product is not constructed. A pass releases only
a separately preregistered held-out formal scenario and unchanged
AC/order-two gate; it does not release M directly.

The complete DC gate rejects the mechanism before any conic or AC work. Of
25 profiles, \(k^R\) is DC feasible only at
\((s,\tau)=(1.1,0.1)\), where its maximum loading is \(97.6964\%\) but its
linear generation cost is identical to zero within numerical precision.
At every stronger transfer or load scale, \(k^R\) is DC infeasible. The only
profiles with infeasible zero also have infeasible \(k^R\). Hence the
necessary ordering
\[
Q_{\mathrm{DC}}(k^R)<+\infty,\qquad
\left[Q_{\mathrm{DC}}(0)=+\infty\ \lor\
Q_{\mathrm{DC}}(k^R)<Q_{\mathrm{DC}}(0)\right]
\]
never holds. No root or original-AC call is released. The result is
`PARTIAL / NO_GO`.

## Case30 profile-A post-M physical mechanism audit

The representative-range case30 decision is already frozen as
\[
k^0=(0,0),\qquad k^\star=(4,0),
\]
with two 13-position zero-cost PSTs on branches 0 and 17. No optimization over
\(k\) is reopened. The explanatory audit solves exactly two fixed-tap
original-AC problems on the frozen profile-A load:
\[
U_0=\operatorname{ACOPF}(k^0),\qquad
U_\star=\operatorname{ACOPF}(k^\star).
\]
Both use the same network, loads, generator costs and limits, and a registered
two-percent fixed-tap gap. Their AC states define generator redispatch
\(\Delta P_g=P_g^\star-P_g^0\), active-loss change, voltage extrema, loading
change, and complex branch-flow changes at both ends.

This pair is interpretation only. It cannot search taps, form a master or
recourse row, change a spatial partition, or enter M/B2. The greater-than-five
percent value statement remains certified independently by
\[
J_0>\frac{U_\star}{1-0.05}
\quad\Longrightarrow\quad
\frac{J_0-U_\star}{J_0}>0.05.
\]
The audit passes only if both registered points are original-AC physical,
both fixed-tap gaps are at most two percent, the selected point remains within
limits, and at least 5 MW of generator redispatch and 5 MVA of branch-flow
change are observed.

The registered pair passes. At \(k^0\), branch 0 (bus 1--2) binds at
138 MVA. At \(k^\star\), its \(10^\circ\) shift lowers that branch loading
from \(100\%\) to \(93.9122\%\) and reroutes the loop through branches 1
(bus 1--3) and 3 (bus 3--4), whose loadings rise from \(53.5400\%\) to
\(93.1453\%\) and from \(56.3464\%\) to \(98.4522\%\), respectively.
The lower-cost bus-1 unit moves from 218.958 MW to its 271 MW limit while
the higher-cost bus-2 unit falls from 80.339 MW to 33.249 MW. Active losses
increase by 4.952 MW, so the cost benefit is caused by congestion-relieving
redispatch, not loss reduction. The second PST stays at zero and changes its
branch-17 active flow by only 0.799 MW.

Both fixed-tap solves are original-AC physical with gaps \(1.9680\%\) and
\(1.9377\%\), zero limit violation, and maximum balance residual
\(3.2742\times10^{-11}\). Their feasible-point objectives fall from
8225.7967 to 6727.2211, but that 18.218-percent descriptive difference is
not substituted for the independent ceiling proof above. The result status
is `PASS_CASE30_PROFILE_A_PHYSICAL_MECHANISM`; its scope remains post-M
physical interpretation only.

## Revision-2 reproducibility boundary

The immutable V1 manifest remains authoritative for E1--E14. A separate V2
extension freezes E15--E18 rather than rewriting V1. Its mandatory evidence
set contains the case30 deterministic/robust conjunction and physical
mechanism, the case118 fixed-budget boundary, and both positive and negative
case14 realistic-range diagnostics. Its support set freezes the current
manuscript, asset register, evidence matrix, mathematical model, project log,
revision log, and independent review.

The portable V2 verifier must first revalidate V1 and then rehash every V2
file. It also checks the exact scientific boundary: case30 core `PASS`,
case30 B2 `PARTIAL`, case118 and four-PST case14 `PARTIAL / NO_GO`, and the
E18 scope `POST_M_FIXED_TAP_ORIGINAL_AC_PHYSICAL_INTERPRETATION_ONLY`. This is
an evidence-integrity certificate, not a new optimization result or a
public-release claim.

## Case14 zero-infeasible root-placement admission

The new case14 training screen changes no optimization equation. It only
removes the case-design restriction \(Q(0)<+\infty\). For a fixed load row,
\[
\mathcal Y_F=\{y\in\mathcal Y_{13}^{4}:Q(y)<+\infty\},
\qquad 0\in\mathcal Y_F\ \text{is optional}.
\]
Only an exact original-AC `INFEASIBLE` termination proves
\(0\notin\mathcal Y_F\); a timeout, missing incumbent, or worker failure is
unresolved.

The screen compares the two previously AC-positive cycle placements
\((0,2,5,9)\) and \((0,7,11,14)\). For each placement, the unchanged
order-one perspective construction forms 53 anchors and 53 cuts on four
13-position selector blocks. The production factorized master then produces
an AC-blind sequence
\[
y^{(r)}\in\arg\min_{y\in\mathcal Y_{13}^{4}
  \setminus\{0,y^{(1)},\ldots,y^{(r-1)}\}}
\underline Q_{\rm root}(y),
\qquad r=1,\ldots,24.
\]
This uses 24 persistent-master optimizations and does not materialize the
\(13^4=28561\) Cartesian product.

Let \(\mathcal R_N\) and \(\mathcal R_F\) be the original-AC physical ranked
taps with maximum absolute indices below four and at least four,
respectively. A zero-feasible value row requires a far tap \(y^F\in
\mathcal R_F\) satisfying
\[
\frac{U_{\rm AC}(0)-U_{\rm AC}(y^F)}
     {U_{\rm AC}(0)}\ge 0.05,
\qquad
L_{\rm AC}(0)-U_{\rm AC}(y^F)>0.
\]
If zero is exactly infeasible, no percentage benefit relative to zero is
defined. The admissible claim becomes feasibility restoration plus value
relative to feasible near taps:
\[
\mathcal R_N\ne\varnothing,\qquad
\frac{\min_{y\in\mathcal R_N}U_{\rm AC}(y)-U_{\rm AC}(y^F)}
     {\min_{y\in\mathcal R_N}U_{\rm AC}(y)}\ge 0.02,
\qquad
\min_{y\in\mathcal R_N}L_{\rm AC}(y)-U_{\rm AC}(y^F)>0.
\]
The first physical ranked tap must appear by rank four, a physical far tap by
rank twelve, at least four ranked taps must be physical, and the selected far
tap must load some branch to at least 75 percent. Passing this TRAIN screen
authorizes only a separately preregistered independent factor-only formal
scenario. No training tap, objective, bound, state, cut, or rank may enter M.
Until that screen and all downstream gates pass, this row is
`PARTIAL / NOT COMPLETE`.

The frozen execution returns `NO_GO` under that exact rule. Placement
\((0,2,5,9)\) nevertheless resolves the previously identified basin
mismatch: its 53-cut root is strict with maximum dual-objective gap
\(1.8094\times10^{-5}\), zero is exact original-AC infeasible, and the first
physical ranked far tap appears at rank four. Six of the first 24 ranked taps
are physical and all six are far. The best is
\[
y^{F,\mathrm{rank}}=(2,-6,6,1),
\]
with original-AC objective 3273.8871, lower bound 3263.1360, relative gap
\(0.3284\%\), and maximum branch loading \(95.0786\%\). The registered
sentinel \((1,-4,3,1)\) is also physical.

No physical near tap appears in the 24-point AC-blind ranking, so
\(\mathcal R_N=\varnothing\). The preregistered near-value inequality is
therefore undefined rather than passed, and the row correctly remains
`PARTIAL / NO_GO`. This artifact cannot be reinterpreted as authorization for
M. It does establish a positive prior for a separately frozen, independently
generated load row whose claim is far-tap feasibility restoration rather than
an objective percentage relative to an unavailable near comparator.

## Case14 fresh feasibility-restoration gate

A new factor-only row is generated from the selected placement's TRAIN anchor
with seed 2026073001 and a bounded \(5\times10^{-4}\) relative log-jitter. The
factor is frozen before any root, original-AC solve, or master call. Its
placement is \((0,2,5,9)\), while no training tap, rank, objective, bound,
state, cut, or dual row is included.

The gate again forms the 53-cut production order-one root and ranks exactly 24
nonzero taps without AC labels. For exact zero infeasibility, admission now
matches the physical statement:
\[
Q(0)=+\infty,\qquad
\exists y^F\in\mathcal R_F:\ Q(y^F)<+\infty.
\]
No finite objective ratio against zero or unavailable near tap is asserted.
The gate additionally requires a physical far point by rank eight, at least
four physical ranked points and four physical far points, at least 75-percent
branch loading, and only physical or exact-infeasible AC outcomes. If zero is
instead physical, the separate five-percent and solver-backed zero-to-far
value rule applies.

A gate PASS authorizes only a separately preregistered deterministic M run on
the frozen factor and placement. The M must independently rediscover its tap
and build all Kocuk--Luo evidence from factor-only inputs. This gate is not a
closure result and remains `PARTIAL / NOT COMPLETE` before execution.

The fresh gate passes every registered condition. Its root has 53 anchors and
53 cuts, maximum dual-objective gap \(1.7533\times10^{-5}\), and the first
physical tap is again a far tap at rank four. Six of 24 ranked taps are
physical and all six are far. Zero terminates exact `INFEASIBLE`; all other
nonphysical rows also resolve exactly rather than by timeout. The best
AC-blind ranked physical point is
\[
y^{F,\mathrm{formal}}=(2,-6,6,1),
\]
with objective 3286.5756 and maximum branch loading \(94.9594\%\). Hence the
formal gate status is `PASS_FORMAL_RESTORATION_GATE` and a deterministic M
preregistration is authorized. This still does not establish a Kocuk--Luo
closure, certified M gap, selected tap, or nonenumeration result.

## Case14 restoration M protocol

The authorized deterministic M receives only the frozen factor
\(f^{\rm formal}\), placement \((0,2,5,9)\), the factorized domain
\(\mathcal Y_{13}^{4}\), and the unchanged V4 order-one settings. Its
first-stage problem is
\[
\min_{y\in\mathcal Y_{13}^{4}}
\left\{c_{\rm PST}^{\mathsf T}y+Q(y;f^{\rm formal})\right\},
\qquad c_{\rm PST}=0,
\]
with exact zero-tap infeasibility handled as \(Q(0)=+\infty\), not as an
objective datum or artificial penalty in the physical claim.

The registered budget is 7200 seconds, four cores, 31 spatial nodes, a
two-percent relative gap, Gurobi-native reusable ordinary OBBT and original
AC, and Clarabel for Kocuk nodes, leaf-parametric SOCP duals, Pareto selection,
CGLP, and Luo aggregation. Perspective and fractional anchors remain
order one, partition transfer is full, and the final spatial branching
certificate is mandatory.

A complete row requires
\[
\frac{U_M-L_M}{\max\{1,|U_M|\}}\le 0.02,
\quad \max_d|y_d|\ge4,
\]
strict Luo, integrated Kocuk--Luo, a complete dual frontier, at least one
CGLP row, final spatial certificate, independent selected-tap original AC,
and factorized access to at most 50 percent of the 28561 analytical vectors.
No percentage benefit relative to infeasible zero is required or reported.
Before execution this protocol remains `PARTIAL / NOT COMPLETE`.

The frozen run finds the far physical vector
\[
y^M=(2,-6,5,1)
\]
and its independent original-AC audit closes exactly at objective
3259.3033. Strict Luo, integrated Kocuk--Luo, the final spatial branching
certificate, 98 CGLP rows, 47 dual-backed leaves, 705 certified-infeasible
leaves, and zero missing dual leaves all pass. The persistent master is built
once, and combined access is only
\[
\frac{657}{28561}=2.3003\%.
\]

However, after 651 master iterations and 652 scenario-oracle calls the
certified interval is
\[
[L_M,U_M]=[2375.6181,\ 3259.3033],
\qquad
\frac{U_M-L_M}{U_M}=27.1127\%.
\]
The row therefore fails both the two-percent gap gate and aggregate benchmark
status. It contains 613 pointwise AC-infeasibility no-goods, versus 98 CGLP
rows, 4240 pOBBT rows, and 53 fractional-reanchor rows; no Pareto row is
selected. Thus the new physical case removes the missing-incumbent mechanism
but not the weak cross-tap global-lower-bound migration mechanism. The result
is `PARTIAL_CASE14_RESTORATION_M_NO_GO`; no B2, final aggregation, or
four-by-thirteen closure follows.

## Revision-3 technical evidence boundary

The restoration construction introduces no new optimization model. Allowing
zero tap to be infeasible uses the existing extended-value recourse convention
\[
Q(y)=
\begin{cases}
+\infty, & \mathcal X(y)=\varnothing,\\
\min\{C(x):x\in\mathcal X(y)\}, & \mathcal X(y)\ne\varnothing,
\end{cases}
\]
where \(\mathcal X(y)\) is the unchanged fixed-tap original-AC feasible set.
The first-stage PST cost remains zero, and the finite tap vector still enters
only through second-stage branch admittances. Hence feasibility restoration is
a physical case property, not a slack penalty, feasibility surrogate, or
solver fallback.

The current technical package separates closed claims from diagnostic
boundaries. Literature-to-code closure, deterministic and robust case14
three-level closure, deterministic and robust case57 requested-epsilon
closure, paired case30 13-position evidence, its physical mechanism, and the
matched transfer ablation are required accepted evidence. The case14
four-by-thirteen restoration row, case118 trajectory, and independent case30
B2 row are accepted only as explicit `PARTIAL` limitations. They do not block
the bounded technical story, but none may be converted into a broad scale,
four-PST realistic-range, or agreeing-B2 completion claim.

Accordingly, the machine-readable readiness verdict is
`technical_evidence_ready__submission_metadata_pending`, not literal
submission readiness. The remaining author-side items are public repository,
affiliation, funding, and final submission metadata. Revision 3 freezes this
claim partition without changing Kocuk, Luo, PST physics, cut families, or
solver ownership.

## PST cycle-space identifiability and gauge-equivalent taps

The first-stage selector dimension is not automatically the number of
independent physical phase-shift directions. Let \(A\in\mathbb R^{n\times m}\)
be the active branch-bus incidence matrix, let \(E_S\in\mathbb R^{m\times D}\)
embed the \(D\) selected PST branches, and let
\(\Delta=\operatorname{diag}(\delta_1,\ldots,\delta_D)\) contain degrees per
tap. The cycle-space projector is
\[
\Pi_{\rm cyc}
=I-A^{\mathsf T}(AA^{\mathsf T})^\dagger A.
\]
The physically identifiable phase-shift forcing is
\[
\psi(y)=\Pi_{\rm cyc}E_S\Delta y.
\]
Two discrete vectors are gauge equivalent when
\[
\psi(y)=\psi(y'),
\qquad
E_S\Delta(y-y')\in\operatorname{im}(A^{\mathsf T}).
\]
Their difference is a cut-space potential and can be absorbed by changing bus
voltage angles, with an additive constant restoring the slack reference.
Therefore the fixed-tap AC equations, injections, magnitudes, branch flows,
and objective are unchanged. This is a physical invariance of ideal
phase-shift branches, not a relaxation or solver approximation.

Define the independent PST-effect rank
\[
r_S=\operatorname{rank}(\Pi_{\rm cyc}E_S\Delta)\le D.
\]
Device count \(D\), selector width, and the raw Cartesian domain remain the
actual first-stage algorithmic dimensions. However, a claim of \(D\)
independent actuators requires \(r_S=D\). When \(r_S<D\), access fractions may
still use the raw selector denominator, but the gauge redundancy must be
disclosed because several vectors can represent one physical phase-shift
effect.

For a reported tap, the audit uses the in-domain canonical representative
\[
\widehat y\in\arg\min_{\substack{y'\in\mathcal Y\\
\psi(y')=\psi(y)}}
\left(
\|\Delta y'\|_\infty,\,
\|\Delta y'\|_1,\,
\|y'\|_0,\,
y'_{\rm lex}
\right).
\]
A representative-range or far-tap statement is gauge invariant only when
\(\|\Delta\widehat y\|_\infty\) meets its threshold. A large raw coordinate
alone is insufficient.

The hash-frozen audit produces four consequences.

1. The case30 two-PST placement has rank two and canonical tap \((4,0)\), so
   its \(10^\circ\) value claim is unchanged. The deterministic and robust
   case57 four-PST placements have rank four. The case118 four-PST boundary
   placement also has rank four.
2. The primary case14 four-selector placement has rank three. Its selected
   three-level vector has no other equivalent vector inside the restricted
   \(3^4\) domain, so the B1, MIQCP, Kocuk--Luo, and AC objective certificates
   remain valid. It is nevertheless four installed/selected PST devices with
   three independent cycle-space directions, not four independent directions.
   The five-selector case14 breadth placement also has rank three and must be
   interpreted as selector scaling rather than five independent actuators.
3. The case14 13-position causal sentinel
   \((-3,-4,-1,-1)\) is equivalent to \((0,-1,-1,-1)\), while the restoration
   gate point \((2,-6,6,1)\) is equivalent to \((2,0,0,1)\). Their canonical
   maximum shifts are \(2.5^\circ\) and \(5^\circ\), respectively. The
   restoration M vector \((2,-6,5,1)\) is equivalent to
   \((2,-1,0,1)\), also \(5^\circ\). These rows remain valid nonzero
   feasibility and certificate diagnostics, but no longer support a
   gauge-invariant \(10^\circ\) or \(15^\circ\) far-tap claim. Their weak
   lower-bound migration cannot be attributed solely to cut transfer because
   selector symmetry is also present.
4. Removing the zero canonical coordinate from the restoration M vector
   yields placement \((0,2,9)\), tap \((2,-1,1)\), and cycle-space rank three.
   This is a full-rank three-PST, 13-position bridge candidate whose physical
   feasibility on the audited factor follows from gauge equivalence. It is a
   case-design prior only; an independently frozen factor and unchanged
   Kocuk--Luo run are still required for closure.

## Full-rank case14 bridge resolution

The cycle-space audit changes the interpretation of case14 but introduces no
new optimization equation. The full-rank three-PST bridge retains
\[
\mathcal Y_{13}^{3}=\{-6,\ldots,6\}^{3},\qquad
\delta_d=2.5^\circ,\qquad c_{\rm PST}=0,
\]
and uses the same selector-affine AC recourse, perspective rows, Kocuk
spatial nodes, leaf duals, CGLP, and Luo master. Only the physically redundant
fourth selector is removed.

The two full-rank bases contained in the restoration placement are
\((0,2,9)\) and \((0,5,9)\). Both unchanged order-one roots are strict: their
maximum audited dual gaps are \(1.67\times10^{-6}\) and
\(2.33\times10^{-5}\). The gauge-equivalent sentinel \((2,-1,1)\) remains
original-AC physical at objective \(3259.3033\), while zero is exactly
infeasible. Nevertheless, none of the first 20 AC-blind production-master
ranks is physical for either basis. The root fixes one selector at its
\(-6\) extreme, whereas the physical sentinel uses \(-1\). Thus removal of
gauge redundancy does not by itself create a usable root-to-AC handoff.

A topology-only placement admission then tests genuinely different rank-three
placements at base load. Placement \((0,8,12)\) has minimum projected singular
value \(0.612545\), and all eight AC-blind root ranks are original-AC
physical. This resolves the geometric-overlap question. It does not provide a
valuable stressed case: its best ranked point \((1,6,6)\) costs
\(2241.8765\), \(2.9290\%\) above zero, and the root-to-physical interval is
\(50.0753\%\).

Two independent pressure discriminators then separate the remaining physical
mechanisms.

1. Across 120 registered common-\(P/Q\) profiles, ideal continuous phase
   control on all 19 eligible cycle branches changes neither the DC objective
   nor cheap generation beyond numerical tolerances
   (\(1.33\times10^{-15}\) and \(3.98\times10^{-13}\) MW). Hence those
   profiles contain no replaceable active-power DC congestion for any
   three-PST placement to preserve.
2. The previously measured high-contrast AC-value direction is paired with
   \((0,8,12)\) at five fixed continuation weights. All five order-one roots
   are strict, with maximum dual gap \(4.78\times10^{-5}\), and zero is
   original-AC physical in every row. Yet all 60 AC-blind ranked nonzero taps
   are terminal original-AC `INFEASIBLE`; the root consistently fixes the two
   downstream selectors near \((-6,-5)\).

These are training-only `PARTIAL / NO_GO` results, not negative theorems over
all possible case14 loads. They establish the bounded experiment-stopping
claim needed by the current paper: within the preregistered unchanged-network
and common-\(P/Q\) families, the active-congestion route has no value and the
known AC-value route is root/physics disjoint. No full-rank bridge M, B2, or
finalizer is therefore authorized. The complete three-level case14
Kocuk--Luo results and the full-rank case30/case57 positive rows are
unchanged.

## Case30 three-PST realistic-range bridge boundary

The final post-freeze admission question is whether one intermediate device
count can connect the two complete positive dimensions without reopening the
failed four-PST search. The registered placement is
\[
S=(0,5,17),\qquad
\mathcal Y_S=\{-6,\ldots,6\}^{3},\qquad
\delta_d=2.5^\circ,\qquad c_{\rm PST}=0.
\]
Its cycle-space projection has rank three and minimum singular value \(0.5\).
The placement is fixed from two independent positive priors: pair \((0,17)\)
is the complete case30 publication row, and pair \((0,5)\) previously passed
a \(1.97\%\) strict Kocuk--Luo preflight. This is a three-device bridge, not
a third four-device placement search.

The unchanged order-one perspective construction contains
\[
1+3(13)=40
\]
anchors and 40 selector-affine cuts over 39 one-hot binaries. Its Clarabel
audit passes with floor \(3606.232350\) and maximum dual-objective gap
\(4.692\times10^{-6}\). The factorized production master then supplies only
the first 20 AC-blind pure-tap ranks. Together with zero and the registered
\((4,0,0)\) sentinel, this opens exactly 22 original-AC calls; the
\(13^3=2197\) product is never materialized.

Unlike the failed full-rank case14 and four-PST case30 screens, the root and
AC basin overlap broadly. Ten of 20 ranked vectors are original-AC physical,
all ten are multi-active far taps, the first ranked vector is physical, nine
are exact infeasible, one is unresolved, and no worker fails. The best ranked
multi-active far point is \((6,-6,0)\), with loading ratio \(0.9707\) and
root-to-physical relative interval \(49.4664\%\).

The predeclared value conjunction nevertheless fails. Physical zero has
solver lower bound \(7411.217955\), while the best multi-active far feasible
upper bound is \(7136.299293\), giving only \(3.7095\%\) conservative value
instead of the required \(5\%\). It is also \(6.0809\%\) worse than the
known single-active ten-degree sentinel, above the registered \(5\%\)
degradation limit. Every structural, strict-root, physical-breadth,
non-Cartesian, and numerical gate passes; exactly these two value gates fail.

The result is therefore `PARTIAL / NO_GO`. It proves neither a three-PST
closure nor a negative theorem. It does resolve the remaining experiment
decision: reducing from four to three independent 13-position devices repairs
root/AC overlap, but the extra active direction does not preserve the
registered material value. The frozen protocol forbids a second placement,
threshold relaxation, formal scenario, M, B2, or finalizer.
