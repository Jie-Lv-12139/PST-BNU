# Ring Solver-Backed Spatial BNB Design

## Goal

Implement the first complete solver-backed Kocuk-style spatial branch-and-bound
closure on the existing small ring PST demo, then use it as the strict
two-stage AC decomposition template. The demo remains the required acceptance
case: ring network, PST branch on the ring, and nonzero optimal PST tap.

## Current State

The repository already has:

- a three-bus ring AC power-flow demo selecting tap `-1`;
- finite PST tap master/subproblem bridge evidence;
- Luo-Mehrotra toy CGLP and aggregation validation;
- pOBBT sign and fixed-incumbent-bound rejection tests;
- local Edge-SOC, AT envelope, spatial split, and cut-pool audits;
- solver-backed local SOCP checks with Clarabel.

The missing piece is a single integrated solver-backed loop that combines:

- fixed first-stage PST tap;
- second-stage AC feasible upper bound;
- lifted SOCP lower bound over a spatial node;
- Kocuk residual-driven spatial branching;
- leaf coverage, node trace, and global `LB/UB` closure;
- master selection of the best PST tap from these second-stage oracle values.

## Solver Policy

Use a small solver adapter rather than hard-coding one solver.

- Prefer `GUROBI` when `gurobipy` is available in the active environment.
- Use `QCPDual=1` for continuous convex QCP/SOCP nodes when Gurobi is used and
  expose dual availability explicitly.
- Fall back to `CLARABEL` through CVXPY for continuous SOCP nodes.
- A node result must record `solver_name`, `solver_status`, objective, primal
  values, residuals, and whether usable dual information was available.
- The current `.venv` does not import `gurobipy`; implementation should include
  a solver availability gate instead of assuming Gurobi is importable.

## Mathematical Scope

For this milestone, implement the strict ring demo closure before scaling to
54-node cases. The model is deliberately small, but must preserve the theory
shape:

1. First-stage decision is the finite PST tap.
2. Fixed tap enters the second-stage AC network equations.
3. AC Newton solution provides a feasible incumbent upper bound.
4. Lifted variables are `v_i`, `c_ij`, and `s_ij`.
5. Edge-SOC constraints enforce `c_ij^2 + s_ij^2 <= v_i v_j`.
6. Ring consistency is strengthened by local AT constraints or angle-residual
   branching over `c_ij/s_ij` boxes.
7. Spatial leaves cover the root branch domain exactly.
8. Lower bounds come from solver-backed SOCP node relaxations, not sampled
   diagnostics.
9. Partial or failed dual extraction must not be described as a complete
   Luo-Mehrotra cut proof.

## Architecture

Create focused modules rather than extending the 300-line ring AC solver.

- `ring_socp_node.py`
  Builds and solves a fixed-tap lifted SOCP node for the three-bus ring.
  It owns variables, bounds, SOC constraints, objective, solver adapter calls,
  and node residual diagnostics.

- `ring_spatial_bnb.py`
  Owns Kocuk-style spatial branching for one fixed tap. It calls the node
  solver, maintains an immutable leaf list, updates global lower and upper
  bounds, and stops on a certified gap.

- `ring_two_stage_decomposition.py`
  Owns the finite PST master loop. For each tap, it calls the fixed-tap spatial
  oracle and selects the best tap using oracle objective values. It verifies
  agreement with exhaustive fixed-tap AC truth and the nonzero-tap condition.

- `experiments/run_ring_solver_backed_spatial_bnb.py`
  Writes a validation report.

Existing modules remain authoritative for:

- `ring_ac_pst.py`: AC power-flow feasible solutions and current demo data;
- `spatial_branching.py`: branch variable selection semantics where reusable;
- `spatial_tree.py`: leaf coverage certificate ideas;
- `luo_mehrotra_decomposition.py`: cut-generation target shape.

## Data Flow

For each tap:

1. Build a root node containing constant bounds for each ring branch `c_ij` and
   `s_ij`.
2. Solve fixed-tap AC power flow to obtain `UB_tap`.
3. Solve root lifted SOCP node to obtain `LB_root`.
4. If root angle residual exceeds tolerance and gap remains open, split the
   selected `c_ij` or `s_ij` interval.
5. Re-solve child nodes, update the global lower bound as the minimum open leaf
   lower bound, and keep all terminal leaves for coverage evidence.
6. Stop when `UB_tap - LB_tap <= tolerance`, `max_nodes` is reached, or all
   leaves are terminal.
7. Return a fixed-tap oracle certificate.
8. The finite PST master selects the best fixed-tap oracle result and compares
   it with exhaustive AC fixed-tap truth.

## Node Objective

Use the same ring objective components already used in the AC demo where they
can be expressed safely in lifted variables:

- positive real-loss surrogate from lifted branch variables;
- voltage deviation or voltage-square penalty;
- no tap penalty inside the second-stage node.

The master adds the tap penalty. This keeps the two-stage split explicit.

## Cut And Dual Scope

This milestone must record solver dual status, but it does not need to claim a
full Luo-Mehrotra finite-convergence theorem until dual rows are proven usable
for every leaf. The report should separate:

- `solver_backed_spatial_bnb_status`;
- `leaf_coverage_status`;
- `dual_extraction_status`;
- `master_selection_status`.

If Gurobi duals are available, store them in node diagnostics and mark the dual
gate as `PASS`. If Clarabel returns insufficient dual information for the exact
row format, mark `dual_extraction_status` as `PARTIAL` while still requiring the
spatial BNB lower-bound closure to be solver-backed.

## Validation Requirements

Tests must prove:

- root SOCP nodes solve with a recognized solver status;
- node lower bounds do not exceed the fixed-tap AC upper bound;
- spatial split leaves cover the root box without overlap or gaps;
- Kocuk residual branching creates child nodes when residual is above tolerance;
- each fixed-tap oracle records a solver-backed lower bound and AC upper bound;
- the finite PST master selects a nonzero tap on the ring demo;
- tap 0 is feasible and worse than the selected nonzero tap;
- the validation report names the exact limitations and does not overclaim
  Gurobi dual availability when `gurobipy` is missing.

## Acceptance Criteria

- New code/test/runner files stay under 300 lines each.
- Focused tests for the new modules pass.
- Existing ring and theory closure tests still pass.
- The generated report contains:
  - `Status: PASS`;
  - `solver_backed_spatial_bnb`;
  - `best_tap: -1`;
  - `zero_tap_feasible: True`;
  - `pst_on_ring: True`;
  - solver backend used;
  - per-tap lower and upper bound trace.
- The project log records that this is the first integrated solver-backed
  spatial BNB closure on the demo, while 54-node full closure remains a later
  milestone.

## Out Of Scope For This Milestone

- Full 54-node Kocuk branch-and-cut.
- PST siting and sizing beyond selecting a tap on the fixed ring PST branch.
- A manuscript-ready finite-convergence claim if dual rows are not yet exported
  into Luo-Mehrotra CGLP form.
- Batch deletion or destructive cleanup.

## Open Implementation Note

Gurobi is available to the user but not currently importable from `.venv`.
Implementation should first add a non-destructive availability probe and then
support both paths. If the user wants this repo's `.venv` to use Gurobi, that
should be handled as an explicit environment setup step, not hidden inside the
solver implementation.
