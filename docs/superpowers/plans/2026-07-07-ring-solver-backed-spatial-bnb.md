# Ring Solver-Backed Spatial BNB Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first integrated solver-backed Kocuk-style spatial branch-and-bound closure for the three-bus ring PST demo, then select the finite first-stage PST tap with the fixed-tap AC recourse oracle.

**Architecture:** Keep `ring_ac_pst.py` as the AC feasible-solution source. Add one fixed-tap lifted SOCP node solver, one spatial BNB driver over `c_ij/s_ij` boxes, and one finite-tap two-stage master. Reports must separate solver-backed lower-bound closure from dual extraction status.

**Tech Stack:** Python dataclasses, CVXPY conic problems, GUROBI when importable, CLARABEL fallback, existing AT envelope and spatial-tree helpers, unittest.

---

## File Structure

- Create `src/pst_decomp/ring_socp_node.py`: fixed-tap lifted SOCP node model, solver adapter, node diagnostics, angle residuals.
- Create `src/pst_decomp/ring_spatial_bnb.py`: immutable spatial leaves, residual-driven branching, root coverage certificate, fixed-tap oracle.
- Create `src/pst_decomp/ring_two_stage_decomposition.py`: finite first-stage tap master over fixed-tap spatial oracles.
- Create `tests/test_ring_solver_backed_spatial_bnb.py`: RED/GREEN tests for node solve, branching, coverage, master selection, report limits.
- Create `experiments/run_ring_solver_backed_spatial_bnb.py`: reproducible validation report writer.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: record the integrated solver-backed demo milestone after validation.

## Task 1: Fixed-Tap Ring SOCP Node

**Files:**
- Create: `src/pst_decomp/ring_socp_node.py`
- Test: `tests/test_ring_solver_backed_spatial_bnb.py`

- [ ] **Step 1: Write the failing node test**

```python
def test_fixed_tap_socp_node_solves_below_ac_upper_bound(self):
    case = RingACCase.sample()
    bounds = build_ring_root_bounds(case)
    ac_upper = ring_ac_lifted_objective(case, solve_ring_fixed_tap(case, -1))

    node = solve_ring_socp_node(case, -1, bounds)

    self.assertIn(node.solver_status, SOLVED_STATUSES)
    self.assertLessEqual(node.objective_value, ac_upper + 1e-7)
    self.assertTrue(node.solver_name in {"GUROBI", "CLARABEL"})
    self.assertEqual(node.branch_count, 3)
    self.assertGreaterEqual(node.max_angle_residual, 0.0)
```

- [ ] **Step 2: Run RED**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_ring_solver_backed_spatial_bnb.py::RingSolverBackedSpatialBNBTests::test_fixed_tap_socp_node_solves_below_ac_upper_bound -q`

Expected: FAIL because `ring_socp_node` does not exist.

- [ ] **Step 3: Implement the minimal node solver**

Build variables `v_sq`, `c`, `s`, `theta`, `abs_theta_1`, `abs_theta_2`, `vdev`, and `loss`. Add voltage bounds, slack voltage/angle, fixed-tap Ybus P/Q balance for buses 1 and 2, Edge-SOC cones, local AT envelope cuts from `compute_at_planes`, and `c/s` bounds. Minimize lifted second-stage objective:

```python
loss + case.angle_weight * 0.5 * (abs_theta_1 + abs_theta_2) + case.voltage_weight * vdev
```

Select solver by probing `gurobipy` first and otherwise using `CLARABEL`; record whether duals are available.

- [ ] **Step 4: Run GREEN**

Run the same test command. Expected: PASS.

## Task 2: Spatial Branching And Coverage

**Files:**
- Modify: `src/pst_decomp/ring_spatial_bnb.py`
- Test: `tests/test_ring_solver_backed_spatial_bnb.py`

- [ ] **Step 1: Write failing branching tests**

```python
def test_spatial_branching_splits_when_angle_residual_is_open(self):
    case = RingACCase.sample()
    result = solve_ring_fixed_tap_spatial_bnb(case, -1, max_nodes=8, gap_tolerance=1e-3)

    self.assertGreater(result.solved_node_count, 1)
    self.assertEqual(result.coverage.status, "PASS")
    self.assertLessEqual(result.upper_bound - result.lower_bound, 1e-3)
```

- [ ] **Step 2: Run RED**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_ring_solver_backed_spatial_bnb.py::RingSolverBackedSpatialBNBTests::test_spatial_branching_splits_when_angle_residual_is_open -q`

Expected: FAIL because the BNB driver is missing.

- [ ] **Step 3: Implement fixed-tap BNB**

Use a priority queue keyed by node lower bound. At each open leaf, solve the node, choose the branch with largest angle residual, split `cij_k` or `sij_k` by the larger interior margin, and keep terminal leaves. Stop when `upper_bound - lower_bound <= gap_tolerance`, no open leaves remain, or `max_nodes` is reached. Certify leaf coverage with `certify_box_partition`.

- [ ] **Step 4: Run GREEN**

Run the same test command. Expected: PASS.

## Task 3: Two-Stage Finite Tap Master

**Files:**
- Create: `src/pst_decomp/ring_two_stage_decomposition.py`
- Test: `tests/test_ring_solver_backed_spatial_bnb.py`

- [ ] **Step 1: Write failing master tests**

```python
def test_two_stage_master_selects_nonzero_pst_on_ring(self):
    result = solve_ring_two_stage_pst(case=RingACCase.sample(), max_nodes_per_tap=12)

    self.assertEqual(result.status, "PASS")
    self.assertEqual(result.best_tap, -1)
    self.assertTrue(result.zero_tap_feasible)
    self.assertGreater(result.zero_tap_objective, result.objective_value)
    self.assertTrue(result.pst_on_ring)
```

- [ ] **Step 2: Run RED**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_ring_solver_backed_spatial_bnb.py::RingSolverBackedSpatialBNBTests::test_two_stage_master_selects_nonzero_pst_on_ring -q`

Expected: FAIL because the master module is missing.

- [ ] **Step 3: Implement finite first-stage tap loop**

For every configured tap, call `solve_ring_fixed_tap_spatial_bnb`, compute the AC lifted objective plus `tap_weight * abs(tap)`, and select the best converged tap. Verify exhaustive AC truth, zero-tap feasibility, nonzero best tap, and PST branch location on the ring.

- [ ] **Step 4: Run GREEN**

Run the same test command. Expected: PASS.

## Task 4: Report And Project Log

**Files:**
- Create: `experiments/run_ring_solver_backed_spatial_bnb.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Test: `tests/test_ring_solver_backed_spatial_bnb.py`

- [ ] **Step 1: Write failing report test**

```python
def test_report_names_solver_backed_status_and_dual_limit(self):
    result = solve_ring_two_stage_pst(case=RingACCase.sample(), max_nodes_per_tap=12)
    text = render_ring_two_stage_pst_report(result)

    self.assertIn("Status: PASS", text)
    self.assertIn("solver_backed_spatial_bnb", text)
    self.assertIn("best_tap: `-1`", text)
    self.assertIn("zero_tap_feasible: `True`", text)
    self.assertIn("dual_extraction_status", text)
```

- [ ] **Step 2: Run RED**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_ring_solver_backed_spatial_bnb.py::RingSolverBackedSpatialBNBTests::test_report_names_solver_backed_status_and_dual_limit -q`

Expected: FAIL because report rendering and runner are missing.

- [ ] **Step 3: Implement report runner and log update**

Render `results/validation/ring_solver_backed_spatial_bnb.md` with per-tap LB/UB trace, solver backend, dual status, leaf coverage, best tap, zero-tap objective, and PST-on-ring evidence. Add one project-log bullet after validation passes.

- [ ] **Step 4: Run GREEN and full checks**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m pytest tests/test_ring_solver_backed_spatial_bnb.py tests/test_ring_ac_pst.py tests/test_theory_mainline_closure.py -q
PYTHONPATH=src .venv/bin/python experiments/run_ring_solver_backed_spatial_bnb.py
git diff --check
```

Expected: all commands exit 0 and report contains `Status: PASS`.
