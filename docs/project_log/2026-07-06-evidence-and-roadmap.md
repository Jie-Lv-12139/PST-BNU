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
  same tap as the existing near-AC optimizer under a small tap penalty.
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
