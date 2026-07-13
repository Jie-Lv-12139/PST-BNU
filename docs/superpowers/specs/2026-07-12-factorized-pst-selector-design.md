# Factorized Multi-PST Selector Design

## Material Passport

- Origin: approved architecture discussion and local literature audit
- Origin Date: `2026-07-12`
- Approval: user approved end-to-end option A on `2026-07-12`
- Verification Status: `IMPLEMENTED_AND_SMALL_CASE_VERIFIED_PUBLICATION_PARTIAL`
- Target: scalable B2/B5/M experiments for an IEEE Transactions on Power
  Systems submission

## Problem

Before this milestone, the standard-case implementation represented every
complete PST tap vector with one binary selector. For PST devices
$p\in\mathcal P$, with local tap sets \(\mathcal T_p\), that encoding used

\[
\left|\mathcal T\right|=\prod_{p\in\mathcal P}|\mathcal T_p|
\]

binary variables. The same Cartesian width appeared in the Luo master,
perspective recourse, pOBBT rows, BNU/CGLP cuts, direct B2 formulation, and the
default iteration limit. That architecture has now been replaced end to end on
the B2-B5/M path. The external B1 truth audit remains Cartesian by design.

The implementation replaces the active Cartesian encoding end to end. A
Cartesian tap-vector list remains only in B1 and small-domain validation. It
does not drive B2, B3, B4, B5, or M.

## Implementation Checkpoint

The factorized architecture is implemented and verified on the approved small
gates:

- case5 with two PSTs uses six master binaries for an analytical nine-point
  domain; B2-B5/M report no active Cartesian materialization;
- B1 and B3/B4/B5/M select `(-1,1)` at truth objective
  `15004.650508221732`; the B1/B3/B4/B5/M winning-row maximum AC balance
  residual is `2.274e-12`; the maximum over all comparator rows is `7.989e-12`
  (attained by B0/B2);
- B4 and M take about `800.76 s` and `889.81 s`, and every Luo method visits
  `9/9` tap vectors, so the evidence is correctness plus negative performance,
  not a scalability result;
- the refreshed factorized case14 gate uses width seven, selects `-2` in
  B1/B3/B4/B5/M at truth objective `2177.013687794859`; the B1/B3/B4/B5/M
  winning-row maximum AC balance residual is `5.105e-13`; the maximum over all
  comparator rows is `8.119e-13` (attained by B2). B2 selects `+2` with gap
  `0.230083%`, every Luo method visits `7/7`, and M does not branch;
- the case30 budgeted B0+B2 pilot is recorded at
  `results/experiments/pglib_case30_pst2_comparators_pilot.json/.md`. The
  configured `300 s` placement solve returned `TIME_LIMIT_WITH_SOLUTION`; its
  physically audited feasible incumbent selects cycle branches `0` and `17`
  but is not global truth. B0 reports UB `8208.515471225433` and LB
  `8198.369446346713` without an extra model solve. B2 has factorized width `6`
  versus analytical domain `9`, `24` local copies, `7` anchors, `56` pOBBT cuts,
  LB `6662.150917039288`, and a time-limited AC-recovery UB
  `8208.515471225433`; its row is `PARTIAL` at `18.838541%`. The zero-tap
  recovery is not an optimal or nonzero-tap claim. Strict case30 exactness and
  B1 remain open, so this is negative scale evidence rather than closure;
- the referenced case30 B5 anytime run is recorded at
  `results/experiments/pglib_case30_pst2_comparators_referenced-b5.json/.md`.
  It selects nonzero feasible tap `(1,-1)` with AC UB `8013.706667091434`, LB
  `6658.844322714258`, and `16.906812%` gap after six root-only oracles. Twelve
  of `984` node OBBT auxiliary solves fail numerically and retain their prior
  valid bounds, so the row is `PARTIAL`, not an exactness claim.
- the external case30 B1 audit at
  `results/experiments/pglib_case30_pst2_comparators_referenced-b1-60s.json/.md`
  records all nine per-tap AC LB/UB intervals. Candidate `(1,-1)` has UB
  `8013.706667091434`, global LB is `7997.908006444755`, and the `0.197145%`
  gap does not meet the declared `0.1%` objective threshold. It excludes all taps
  with first component `-1` or `0`; three `(+1,*)` candidates remain.
- the targeted `300 s` refinement at
  `results/experiments/pglib_case30_pst2_truth_refinement_300s.json/.md`
  reruns only those three candidates and combines them with the six parent
  bounds. Full-domain LB improves to `8003.141655940064`, but the `0.131837%`
  gap remains above the `0.1%` objective threshold. All three candidates also
  remain strict tap-identity survivors because both rival LBs are below the
  best feasible UB.

Accordingly, the selector and small-case correctness architecture are closed,
while scaling, runtime advantage, DRO, repeated timing, and TPWRS readiness
remain `PARTIAL`.

## Scope And Invariants

This milestone changes only the mathematical representation of the first-stage
PST decision and its valid convex relaxations. It does not add a physical model
patch.

The following invariants are mandatory:

1. Every PST tap has zero direct cost.
2. A selected PST tap remains a first-stage discrete decision.
3. The selected tap enters the second-stage AC and SOCP branch admittance.
4. At every integer first-stage point, the factorized recourse is identical to
   the existing fixed-tap AC/SOCP recourse.
5. The Kocuk spatial branch-and-cut oracle remains a fixed-tap solver-backed
   oracle with complete terminal-leaf coverage.
6. Luo scenario cuts, ambiguity aggregation, and master lower bounds use the
   factorized selector directly.
7. No active-path routine may enumerate the complete tap-vector product to
   construct variables, constraints, anchors, floors, cuts, or stopping limits.
8. AC recovery remains an independent upper-bound certificate.

The milestone does not change uncertainty generation, PST placement, generator
costs, AC equations, Kocuk branching rules, or the experiment benchmark set.

## Factorized First Stage

For each PST $p\in\mathcal P$ and local tap $k\in\mathcal T_p$, introduce

\[
y_{p,k}\in\{0,1\},\qquad
\sum_{k\in\mathcal T_p}y_{p,k}=1.
\]

The flattened selector width is

\[
n_y=\sum_{p\in\mathcal P}|\mathcal T_p|.
\]

A frozen selector-layout object owns the block offsets, local tap labels,
encoding, and decoding. It must provide these operations without constructing
the Cartesian product:

- encode one validated tap vector into a factorized pure point;
- decode one integral factorized selector into a tap vector;
- return the block slice for one PST;
- return the local selector index for a PST and tap;
- validate product-simplex and integral selector points.

`MatpowerPSTCase.tap_vectors()` remains an explicitly audit-only API for B1 and
small exhaustive tests. Active algorithms use the selector layout.

### Pure-Point Equivalence

The feasible binary set

\[
\mathcal Y_F=\left\{y\in\{0,1\}^{n_y}:
\sum_{k\in\mathcal T_p}y_{p,k}=1\quad\forall p\right\}
\]

is in bijection with the Cartesian tap set

\[
\mathcal T=\prod_{p\in\mathcal P}\mathcal T_p.
\]

Each block has exactly one selected tap, so decoding is unique. Encoding a tap
vector selects exactly one entry in every block. Therefore factorization does
not add or remove a physical first-stage decision.

## Factorized Perspective Recourse

Let the shared lifted state contain the existing variables

\[
x=(v,c,s,\theta,p^g,q^g,r^p,r^q).
\]

Only a PST branch has tap-dependent admittance coefficients. If PST $p$ is on
branch $b_p=(i_p,j_p)$, define a local copied state for every local tap:

\[
z_{p,k}=\left(z^{v_i}_{p,k},z^{v_j}_{p,k},
z^c_{p,k},z^s_{p,k}\right).
\]

For the corresponding lower and upper bounds \(\ell_{p,r},u_{p,r}\), impose

\[
\ell_{p,r}y_{p,k}\le z^r_{p,k}\le u_{p,r}y_{p,k},
\]

and the linking equalities

\[
\sum_{k\in\mathcal T_p}z_{p,k}^{v_i}=v_{i_p},\quad
\sum_{k\in\mathcal T_p}z_{p,k}^{v_j}=v_{j_p},
\]

\[
\sum_{k\in\mathcal T_p}z_{p,k}^{c}=c_{b_p},\quad
\sum_{k\in\mathcal T_p}z_{p,k}^{s}=s_{b_p}.
\]

For a PST branch, each four-direction branch-flow expression is

\[
f_{b_p}=\sum_{k\in\mathcal T_p}A_{p,k}z_{p,k},
\]

where \(A_{p,k}\) is obtained from the existing exact branch-admittance
coefficient routine at local tap $k$. Non-PST branches continue to use the
shared lifted state directly. Nodal balances combine the resulting branch
flows. Thermal SOCs apply to each aggregate branch flow.

Edge SOC, EC, AT, angle, voltage, generator, capability, and cost constraints
remain on the shared state. No whole-network state is copied per tap vector.

### Validity Of The Relaxation

At an integral selector, the selected local copy equals the four shared branch
variables and every unselected copy is zero. The model is therefore identical
to the existing fixed-tap SOCP relaxation.

For a convex combination of complete-vector disjuncts, define each local copy
as the sum of full-disjunct states whose local tap equals $k$. These copies
satisfy every local link and reconstruct the shared state. Consequently,

\[
\operatorname{conv}(\text{Cartesian full disjunction})
\subseteq \mathcal R_F,
\]

where \(\mathcal R_F\) is the factorized relaxation. Minimizing over
\(\mathcal R_F\) gives a valid lower bound. It may be weaker at fractional
selectors, but it is exact at every pure first-stage point.

## Perspective Dual Cuts And pOBBT

The anchor lies in a product of simplices, not one Cartesian simplex:

\[
\mathcal Y_C=\left\{y\ge0:
\sum_{k\in\mathcal T_p}y_{p,k}=1\quad\forall p\right\}.
\]

The anchor set must scale additively:

1. one product-uniform anchor;
2. for each PST and each local tap, one anchor that applies the configured core
   weight to that local entry while all other PST blocks remain uniform.

The implementation must not take a cross-product of these anchors.

For lower-link dual \(\lambda^-_{p,k,r}\) and upper-link dual
\(\lambda^+_{p,k,r}\), the factorized affine coefficient is

\[
\alpha_{p,k}=\sum_r
\left(\lambda^-_{p,k,r}\ell_{p,r}
-\lambda^+_{p,k,r}u_{p,r}\right).
\]

The certified dual objective and its solver duality-gap allowance determine the
constant exactly as in the current perspective implementation. The resulting
recourse cut is

\[
Q_\omega(y)\ge\alpha_0+\sum_p\sum_k\alpha_{p,k}y_{p,k}.
\]

Variable-level pOBBT cuts retain the existing global form

\[
R y+Q x\ge s,
\]

but $R$ now has factorized width. At a fixed-tap Kocuk node, the cut is
evaluated at the factorized encoding of that tap vector. A fixed-
incumbent constant OBBT bound must never be promoted to a global pOBBT row.

## Factorized B2 Direct Formulation

B2 uses the same factorized recourse with binary $y_{p,k}$. Since every block
is integral, the local links force each PST branch to use exactly one local tap
coefficient. The resulting one-solve MISOCP is an exact finite-disjunction
formulation of the fixed-tap SOCP union, while using \(\sum_p|\mathcal T_p|\)
binaries instead of \(\prod_p|\mathcal T_p|\).

Only the selected decoded tap vector is sent to independent AC recovery. B2
must continue to report one model solve, one AC recovery call, and no exhaustive
truth use.

## Product-Simplex BNU/CGLP Regions

The common first-stage region is \(\mathcal Y_C\). For a selected pure tap
vector $t^*=(k_p^*)_{p\in\mathcal P}$, the fixed region is

\[
\mathcal R_{\mathrm{fix}}(t^*)=
\mathcal Y_C\cap
\{y_{p,k_p^*}=1\ \forall p\}.
\]

The exact singleton-complement region is

\[
\mathcal R_{\mathrm{comp}}(t^*)=
\mathcal Y_C\cap
\left\{\sum_p y_{p,k_p^*}\le |\mathcal P|-1\right\}.
\]

This complement is the convex hull of all pure product-one-hot points except
the selected tap vector. It permits the existing selected-tap leaf rows plus
the valid unvisited-region floor row without constructing every unvisited tap
vector.

The local CGLP continues to solve Luo-Mehrotra's lift-and-project LP over
\((\lambda,\zeta,\sigma_v,\gamma_v)\). Its output coefficient vector now has
factorized width. Scenario cuts are aggregated with the existing worst-case
probability LP and installed as active master rows.

A complement of an arbitrary set of visited vectors must not be approximated
by marginal exclusions. The implementation generates one valid singleton-
complement CGLP cut at a time.

## Factorized Luo Master And Stopping

The master is

\[
\min_{y,\eta}\ \eta
\]

subject to one-hot equalities for every PST, all generated aggregated scenario
cuts, binary selectors, and the safe global lower floor. The direct tap cost is
zero.

The master decodes its integral selector without searching a Cartesian list.
Tie-breaking is additive across local taps and preserves the existing preference
for smaller total absolute tap magnitude.

The active loop must not use \(\prod_p|\mathcal T_p|+2\) as its default
iteration limit. It stops on one of these auditable conditions:

1. certified relative gap tolerance;
2. explicit user iteration or time budget;
3. a repeated master tap vector with no lower-bound improvement, reported as
   `repeated_master_point_no_progress` rather than silently enumerated again.

The recorded `termination_reason` preserves the pre-certificate loop exit. A
final solver-backed certificate may close the certified gap after a non-gap
stop; success is therefore determined from the final certified gap and solver
status rather than categorically from the termination token. An infeasible
final master remains a failure.

Finite-domain exhaustive truth remains outside the active loop. Exact-oracle
finite convergence follows the Luo framework because the factorized binary set
has the same finite pure points as the original tap domain.

## Safe Floors

No global floor may require evaluating every pure tap vector. The network-
independent generator-cost floor is always safe. A stronger perspective floor
may be computed by an LP over the product-simplex selector and generated affine
cuts. It must not enumerate Cartesian pure points.

The singleton complement CGLP uses a floor proved valid for every first-stage
point in its scenario. A scenario-specific factorized perspective floor or the
network-independent floor satisfies this requirement.

## Components And Ownership

The implementation is divided along existing module boundaries:

- `matpower_network.py`: immutable selector layout, encode/decode, block
  metadata, audit-only Cartesian API;
- `matpower_cglp.py`: product-simplex, fixed-vector, and singleton-complement
  regions;
- `matpower_perspective.py`: local-copy recourse, additive anchors, dual cuts,
  pOBBT pool, and factorized B2 model;
- `matpower_direct_disjunction.py`: factorized selector extraction and AC
  recovery;
- `matpower_luo.py`: factorized master, BNU/CGLP wiring, stopping, and evidence;
- `matpower_kocuk.py`: fixed-tap evaluation of factorized pOBBT rows;
- benchmark/report modules: selector-scaling and active-path evidence.

The Kocuk node model, spatial tree, AC solver, placement rule, and uncertainty
aggregation are changed only where their interface must accept the new selector
encoding.

## Evidence And Result Schema

Publication artifacts must expose:

- `selector_encoding = factorized_per_pst_one_hot`;
- factorized selector binary count;
- Cartesian tap-vector count as analytical domain size only;
- whether any active-path routine materialized all tap vectors;
- perspective local-copy count and anchor count;
- master termination reason and repeated-point count;
- evaluated tap vectors, oracle calls, cuts, spatial nodes, LB, AC-feasible UB,
  gap, AC residual, and limit violation.

`active_path_uses_exhaustive_truth` remains false for B2 through M. Tests must
make this structural, not merely trust a result flag.

## TDD Acceptance Gates

Implementation gate status:

- [x] **Selector bijection:** two heterogeneous PST tap sets encode and decode
   every small pure point; selector width equals the sum, not the product.
- [x] **No-product construction:** active selector and master tests fail if
   `tap_vectors()` is called.
- [x] **CGLP region:** the singleton complement contains every nonselected pure
   point, excludes the selected point, and matches their convex hull on small
   heterogeneous blocks.
- [x] **Pure-point recourse:** factorized SOCP at every small two-PST pure point
   matches the existing fixed-tap Kocuk root objective within solver tolerance.
- [x] **Factorized B2:** one MISOCP matches exhaustive fixed-tap root truth on a
   small two-PST study without an active Cartesian selector.
- [x] **pOBBT validity:** every generated lower and upper cut is valid at all pure
   points used by the small audit, and Kocuk reports the rows as solver-active.
- [x] **Luo closure:** case5 with two PSTs returns the exhaustive AC truth tap
   `(-1, 1)`, closes the declared gap, and uses factorized master rows.
- [x] **Physical certificate:** every selected result has AC balance residual and
   maximum limit violation at most `1e-6`.
- [x] **Regression:** current ring, chorded mesh, case5, and case14 strict tests
   remain green.
- [x] **Scaling evidence:** a synthetic selector-layout test demonstrates 4 PSTs
    with 13 taps require 52 master binaries rather than 28,561.

The Task 8 trace measured selector-path coverage at `91.74%` and CGLP region
coverage at `95.85%`, above the required `80%`. The two authoritative regression
commands passed `70` tests plus `242` subtests and `93` tests, respectively.

## Migration And Experiment Gate

Migration status:

- [x] selector layout and CGLP regions;
- [x] factorized perspective recourse and pOBBT;
- [x] factorized B2;
- [x] factorized Luo master and Kocuk pOBBT injection;
- [x] case5 two-PST exactness and non-materialization rerun;
- [x] case14 factorized regression;
- [x] case30 budgeted B0+B2 pilot recorded with feasible-incumbent provenance;
- [x] strict case30 B1 truth;
- [ ] case30 B0-B5-M exactness and performance matrix;
- [ ] larger multi-PST, uncertainty, ablation, repetition, and statistical
  runs.

The old Cartesian active path is removed rather than retained behind a runtime
flag. A compatibility wrapper is acceptable only for B1 audit utilities.

Substantial case57+ compute remains forbidden until the case30 numerical
blocker and the predeclared release gates are resolved. Passing the
factorization milestone proves additive implementation structure of the
discrete interface; it does not by itself prove algorithmic superiority.
Publication readiness remains `PARTIAL` until the full experimental design
gates are met.

## Validity Traps

The implementation must reject these shortcuts:

- projecting arbitrary Cartesian cut coefficients onto local marginals;
- copying the whole network state for every complete tap vector;
- taking a cross-product of local perspective anchors;
- omitting shared-state links when PST branches share buses;
- describing an arbitrary multi-point complement using independent local
  exclusions;
- using a fixed-incumbent OBBT constant as a globally valid pOBBT row;
- computing floors or stopping limits by materializing the tap-vector product;
- reporting a factorized result solely because a metadata flag says so.

## Literature Alignment

The design preserves the local theory mainline:

- Luo-Mehrotra permits a general binary first-stage vector constrained by
  $Fy\ge a$, and its scenario CGLP and ambiguity aggregation operate on that
  vector. The product of one-hot blocks is a valid instance of this set.
- The local pOBBT theory requires globally valid rows $Ry+Qx\ge s$; it does
  not require a Cartesian selector.
- Kocuk's EC, AT, cycle separation, OBBT, and spatial branching operate on the
  fixed second-stage AC lifted state, so their mathematical content is
  unchanged.
- The PST DistFlow reference already specifies one local one-hot block per
  phase shifter. Its selected phase shift changes only the associated branch
  physics.

Accordingly, the only physical patch remains the approved one: PST tap is a
first-stage discrete variable and enters second-stage AC power flow.
