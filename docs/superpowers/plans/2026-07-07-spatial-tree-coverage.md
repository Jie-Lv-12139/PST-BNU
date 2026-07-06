# Spatial Tree Coverage Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a spatial tree coverage certificate that verifies split leaf boxes cover the parent constant `c/s` box without interior overlap.

**Architecture:** This is still not a SOCP node relaxation or branch-and-cut proof. It validates the geometric prerequisite used by Kocuk-style spatial decomposition: every binary split must replace a parent box by two child boxes whose union is the parent box, so terminal leaves can be used as a disjunctive cover.

**Tech Stack:** Python standard library, `unittest`, existing `spatial_branching` probe.

---

## File Structure

- Create `src/pst_decomp/spatial_tree.py`: leaf schema, box volume, leaf split, partition certificate, case54 coverage probe renderer.
- Create `tests/test_spatial_tree.py`: RED/GREEN tests for volume preservation, overlap/gap detection, and case54 probe report.
- Create `experiments/run_spatial_tree_coverage.py`: generates `results/validation/spatial_tree_coverage.md`.
- Modify `src/pst_decomp/__init__.py`: export spatial tree helpers.
- Modify `src/pst_decomp/readiness.py`: add coverage probe as partial evidence.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: record the result and limitation.

## Task 1: Plan Commit

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-spatial-tree-coverage.md`

- [ ] **Step 1: Save plan**

Use `apply_patch`; keep the file below 300 lines.

- [ ] **Step 2: Commit plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-spatial-tree-coverage.md
git commit -m "docs: plan spatial tree coverage"
```

Expected: local commit succeeds on `feat/pst-siting-sizing`.

## Task 2: Failing Tests

**Files:**
- Create: `tests/test_spatial_tree.py`

- [ ] **Step 1: Write failing tests**

Import:

```python
from pst_decomp.spatial_tree import (
    SpatialTreeLeaf,
    build_case54_spatial_tree_coverage_probe,
    certify_box_partition,
    render_spatial_tree_coverage_report,
    split_leaf_box,
)
```

Test behaviors:

```python
def test_split_leaf_box_preserves_volume_and_parent_bounds():
    root = SpatialTreeLeaf(0, 0, {"cij_1": (0.0, 1.0), "sij_1": (-1.0, 1.0)})
    left, right = split_leaf_box(root, "cij_1", 0.25, 1, 2)
    cert = certify_box_partition(root.bounds, (left, right))
    self.assertEqual(root.bounds["cij_1"], (0.0, 1.0))
    self.assertEqual(cert.status, "PASS")
    self.assertAlmostEqual(cert.volume_gap, 0.0)
```

```python
def test_partition_certificate_detects_missing_child_gap():
    root = SpatialTreeLeaf(0, 0, {"x": (0.0, 1.0)})
    child = SpatialTreeLeaf(1, 1, {"x": (0.0, 0.4)})
    cert = certify_box_partition(root.bounds, (child,))
    self.assertEqual(cert.status, "FAIL")
    self.assertGreater(cert.volume_gap, 0.0)
```

```python
def test_case54_coverage_report_is_partial_not_solver_proof():
    probe = build_case54_spatial_tree_coverage_probe(Path("data/54_nodes"))
    report = render_spatial_tree_coverage_report(probe)
    self.assertEqual(probe.certificate.status, "PASS")
    self.assertIn("not a SOCP node-relaxation proof", report)
```

- [ ] **Step 2: Verify RED**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_spatial_tree -v
```

Expected: fails because `pst_decomp.spatial_tree` does not exist.

## Task 3: Implementation

**Files:**
- Create: `src/pst_decomp/spatial_tree.py`
- Modify: `src/pst_decomp/__init__.py`

- [ ] **Step 1: Implement dataclasses**

Create frozen dataclasses `SpatialTreeLeaf`, `SpatialTreeCertificate`, and
`SpatialTreeCoverageProbe`.

- [ ] **Step 2: Implement split and volume**

`split_leaf_box` copies the parent bounds, replaces one variable by
`(lo, split)` and `(split, hi)`, and returns two new leaves. `box_volume`
multiplies interval widths.

- [ ] **Step 3: Implement certificate**

`certify_box_partition(root_bounds, leaves)` checks:

- every leaf has the same dimensions as the root;
- every leaf bound is inside the root bound;
- no pair of leaves has positive-volume interior overlap;
- the sum of leaf volumes matches the root volume within tolerance.

- [ ] **Step 4: Implement case54 coverage probe**

Reuse `build_case54_spatial_branching_probe`, reconstruct a parent box from
the returned left/right child boxes, and certify the two-child cover.

- [ ] **Step 5: Verify GREEN**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_spatial_tree -v
```

Expected: tests pass.

## Task 4: Report And Readiness Update

**Files:**
- Create: `experiments/run_spatial_tree_coverage.py`
- Create: `results/validation/spatial_tree_coverage.md`
- Modify: `src/pst_decomp/readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_spatial_tree_coverage.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

- [ ] **Step 2: Full verification**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py' -v
wc -l src/pst_decomp/spatial_tree.py tests/test_spatial_tree.py experiments/run_spatial_tree_coverage.py results/validation/spatial_tree_coverage.md
git diff --check
```

Expected: tests pass, each listed file is below 300 lines, whitespace check is clean.

## Task 5: Commit

**Files:**
- All files touched in Tasks 2-4.

- [ ] **Step 1: Review and commit**

Run:

```bash
git add src/pst_decomp/spatial_tree.py tests/test_spatial_tree.py experiments/run_spatial_tree_coverage.py results/validation/spatial_tree_coverage.md src/pst_decomp/__init__.py src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add spatial tree coverage certificate"
```
