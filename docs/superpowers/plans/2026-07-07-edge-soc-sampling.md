# Edge SOC Sampling Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add sampled Edge-SOC diagnostics on certified spatial leaf boxes to quantify violations of `cij^2+sij^2 <= cii*cjj`.

**Architecture:** This is not a Kocuk edge-cut implementation and not a SOCP solver. It creates a numerical certificate that can distinguish feasible lifted AC points from relaxed leaf-box samples that violate Edge-SOC, giving a safe diagnostic target before solver-backed Edge-SOC constraints or edge cuts are ported.

**Tech Stack:** Python standard library, `unittest`, existing `spatial_tree` and `socp_diagnostics` data.

---

## File Structure

- Create `src/pst_decomp/edge_soc.py`: Edge-SOC dataclasses, residual evaluator, sampled leaf diagnostics, case54 probe report renderer.
- Create `tests/test_edge_soc.py`: RED/GREEN tests for feasible point, violating point, and case54 report.
- Create `experiments/run_edge_soc_sampling.py`: generates `results/validation/edge_soc_sampling.md`.
- Modify `src/pst_decomp/__init__.py`: export Edge-SOC helpers.
- Modify `src/pst_decomp/readiness.py`: add Edge-SOC sampling as partial evidence.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: record result and limitation.

## Task 1: Plan Commit

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-edge-soc-sampling.md`

- [ ] **Step 1: Save plan**

Use `apply_patch`; keep the file below 300 lines.

- [ ] **Step 2: Commit plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-edge-soc-sampling.md
git commit -m "docs: plan edge soc sampling"
```

Expected: local commit succeeds on `feat/pst-siting-sizing`.

## Task 2: Failing Tests

**Files:**
- Create: `tests/test_edge_soc.py`

- [ ] **Step 1: Write failing tests**

Import:

```python
from pst_decomp.edge_soc import (
    build_case54_edge_soc_probe,
    edge_soc_residual,
    render_edge_soc_report,
    sample_edge_soc_box,
)
```

Test behaviors:

```python
def test_rank_one_point_has_no_edge_soc_violation():
    self.assertEqual(edge_soc_residual(1.0, 1.0, 0.8, 0.6), 0.0)
```

```python
def test_relaxed_point_can_violate_edge_soc():
    self.assertGreater(edge_soc_residual(1.0, 1.0, 1.0, 0.2), 0.0)
```

```python
def test_sampled_leaf_box_reports_violation_when_bounds_allow_it():
    cert = sample_edge_soc_box((1.0, 1.0), (1.0, 1.0), (0.8, 1.2), (-0.2, 0.2), samples=5)
    self.assertEqual(cert.status, "VIOLATED")
    self.assertGreater(cert.max_violation, 0.0)
```

```python
def test_case54_report_is_sampling_evidence_not_socp_proof():
    probe = build_case54_edge_soc_probe(Path("data/54_nodes"))
    report = render_edge_soc_report(probe)
    self.assertEqual(probe.status, "ANALYZED")
    self.assertIn("not an Edge-Cut implementation", report)
```

- [ ] **Step 2: Verify RED**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc -v
```

Expected: fails because `pst_decomp.edge_soc` does not exist.

## Task 3: Implementation

**Files:**
- Create: `src/pst_decomp/edge_soc.py`
- Modify: `src/pst_decomp/__init__.py`

- [ ] **Step 1: Implement dataclasses**

Create frozen dataclasses `EdgeSOCCertificate` and `EdgeSOCProbe`.

- [ ] **Step 2: Implement residual and sampling**

`edge_soc_residual(cii,cjj,cij,sij)` returns
`max(0, cij*cij+sij*sij-cii*cjj)`. `sample_edge_soc_box` samples all four
box dimensions on a grid and records max violation.

- [ ] **Step 3: Implement case54 probe**

Use certified spatial tree leaves for `cij/sij` boxes and use conservative
unit voltage-square bounds `(0.81, 1.21)` for `cii/cjj` sampling. Aggregate
the maximum violation and count sampled leaf branch boxes.

- [ ] **Step 4: Verify GREEN**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc -v
```

Expected: tests pass.

## Task 4: Report And Readiness Update

**Files:**
- Create: `experiments/run_edge_soc_sampling.py`
- Create: `results/validation/edge_soc_sampling.md`
- Modify: `src/pst_decomp/readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_edge_soc_sampling.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

- [ ] **Step 2: Full verification**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py' -v
wc -l src/pst_decomp/edge_soc.py tests/test_edge_soc.py experiments/run_edge_soc_sampling.py results/validation/edge_soc_sampling.md
git diff --check
```

Expected: tests pass, each listed file is below 300 lines, whitespace check is clean.

## Task 5: Commit

**Files:**
- All files touched in Tasks 2-4.

- [ ] **Step 1: Review and commit**

Run:

```bash
git add src/pst_decomp/edge_soc.py tests/test_edge_soc.py experiments/run_edge_soc_sampling.py results/validation/edge_soc_sampling.md src/pst_decomp/__init__.py src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add edge soc sampling evidence"
```
