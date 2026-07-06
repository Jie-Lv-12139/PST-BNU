# Spatial Branching Kernel Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Port the Kocuk-style spatial branching rule into a local, solver-neutral kernel and validate it on synthetic relaxed BIM points derived from the 54-node lifted AC solution.

**Architecture:** This is not a branch-and-cut solver and does not produce SOCP lower bounds. It implements the branch-selection mechanics required before a solver-backed spatial tree can be trusted: select the branch with largest `|theta - atan2(s,c)|`, choose `c_ij` or `s_ij` by larger interior margin, and split immutable bound boxes.

**Tech Stack:** Python standard library, `unittest`, existing `socp_diagnostics` case54 lifted data.

---

## File Structure

- Create `src/pst_decomp/spatial_branching.py`: dataclasses, residual scoring, branch selection, immutable bound splitting, probe report renderer.
- Create `tests/test_spatial_branching.py`: RED/GREEN tests for branch choice, split immutability, tolerance, and case54 probe report.
- Create `experiments/run_spatial_branching_probe.py`: generates `results/validation/spatial_branching_probe.md`.
- Modify `src/pst_decomp/__init__.py`: export spatial branching helpers.
- Modify `src/pst_decomp/readiness.py`: add the probe as partial evidence under the spatial branch-and-cut migration gap.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: record the result and limitation.

## Task 1: Plan Commit

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-spatial-branching-kernel.md`

- [ ] **Step 1: Save plan**

Use `apply_patch`; keep the file below 300 lines.

- [ ] **Step 2: Commit plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-spatial-branching-kernel.md
git commit -m "docs: plan spatial branching kernel"
```

Expected: local commit succeeds on `feat/pst-siting-sizing`.

## Task 2: Failing Tests

**Files:**
- Create: `tests/test_spatial_branching.py`

- [ ] **Step 1: Write failing tests**

Import:

```python
from pst_decomp.spatial_branching import (
    SpatialBranchPoint,
    build_case54_spatial_branching_probe,
    render_spatial_branching_report,
    select_spatial_branch,
    split_spatial_bounds,
)
```

Test behaviors:

```python
def test_selects_largest_angle_residual_and_wider_margin_dimension():
    point = SpatialBranchPoint(1, 0.90, 0.10, math.atan2(0.10, 0.90) + 0.05)
    quiet = SpatialBranchPoint(2, 0.70, 0.20, math.atan2(0.20, 0.70) + 0.01)
    decision = select_spatial_branch((quiet, point), {"cij_1": (0.0, 1.0), "sij_1": (-0.5, 0.5)}, 1e-4)
    self.assertEqual(decision.branch_id, 1)
    self.assertEqual(decision.variable, "sij_1")
```

```python
def test_split_spatial_bounds_is_immutable():
    bounds = {"sij_1": (-0.5, 0.5)}
    decision = select_spatial_branch((SpatialBranchPoint(1, 0.9, 0.1, 0.2),), bounds, 1e-4)
    left, right = split_spatial_bounds(bounds, decision)
    self.assertEqual(bounds["sij_1"], (-0.5, 0.5))
    self.assertEqual(left["sij_1"][1], decision.split_value)
    self.assertEqual(right["sij_1"][0], decision.split_value)
```

```python
def test_case54_probe_report_is_partial_not_solver_proof():
    probe = build_case54_spatial_branching_probe(Path("data/54_nodes"))
    report = render_spatial_branching_report(probe)
    self.assertEqual(probe.status, "PASS")
    self.assertIn("not a solver-backed branch-and-cut proof", report)
```

- [ ] **Step 2: Verify RED**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_spatial_branching -v
```

Expected: fails because `pst_decomp.spatial_branching` does not exist.

## Task 3: Implementation

**Files:**
- Create: `src/pst_decomp/spatial_branching.py`
- Modify: `src/pst_decomp/__init__.py`

- [ ] **Step 1: Implement dataclasses**

Create frozen dataclasses `SpatialBranchPoint`, `SpatialBranchDecision`, and
`SpatialBranchingProbe`.

- [ ] **Step 2: Implement branch selection**

For each point, compute `abs(theta - atan2(s, c))`, ignore residuals below the
tolerance, and choose the maximum residual. For the selected branch, use
`cij_{id}` and `sij_{id}` bounds and select the variable with the larger
minimum margin to its interval endpoints.

- [ ] **Step 3: Implement immutable split**

Copy the bounds dictionary twice. For the selected variable, set left upper
bound to `split_value` and right lower bound to `split_value`. Do not mutate
the input dictionary.

- [ ] **Step 4: Implement case54 probe**

Build 54-node SOCP diagnostics, perturb a small prefix of lifted rows by known
angle offsets to mimic a relaxed point with arctangent inconsistency, select a
branch, split its bounds, and return `PASS` when a decision exists and both
child boxes contain the split value.

- [ ] **Step 5: Verify GREEN**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_spatial_branching -v
```

Expected: tests pass.

## Task 4: Report And Readiness Update

**Files:**
- Create: `experiments/run_spatial_branching_probe.py`
- Create: `results/validation/spatial_branching_probe.md`
- Modify: `src/pst_decomp/readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_spatial_branching_probe.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

- [ ] **Step 2: Full verification**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py' -v
wc -l src/pst_decomp/spatial_branching.py tests/test_spatial_branching.py experiments/run_spatial_branching_probe.py results/validation/spatial_branching_probe.md
git diff --check
```

Expected: tests pass, each listed file is below 300 lines, whitespace check is clean.

## Task 5: Commit

**Files:**
- All files touched in Tasks 2-4.

- [ ] **Step 1: Review and commit**

Run:

```bash
git add src/pst_decomp/spatial_branching.py tests/test_spatial_branching.py experiments/run_spatial_branching_probe.py results/validation/spatial_branching_probe.md src/pst_decomp/__init__.py src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add spatial branching probe"
```
