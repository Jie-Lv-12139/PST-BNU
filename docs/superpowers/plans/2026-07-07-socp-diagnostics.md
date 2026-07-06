# SOCP Diagnostics Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add solver-neutral BIM/SOCP diagnostics that map AC voltage solutions into lifted `c_ii`, `c_ij`, `s_ij` variables and verify edge-SOC and arctangent tightness on small and 54-node cases.

**Architecture:** This does not claim a SOCP lower bound or strong Benders cut. It adds a diagnostic layer between the existing near-AC power-flow subproblems and the Kocuk migration path: exact AC voltage states should satisfy `c_ij^2+s_ij^2 = c_ii c_jj` and `theta_i-theta_j = atan2(s_ij,c_ij)` up to numerical tolerance.

**Tech Stack:** Python standard library, `unittest`, existing `case54` and `case54_ac` modules.

---

## File Structure

- Create `src/pst_decomp/socp_diagnostics.py`: dataclasses, lifted-voltage conversion, summary metrics, Markdown renderer.
- Create `tests/test_socp_diagnostics.py`: RED/GREEN tests for exact complex voltages and 54-node AC smoke output.
- Create `experiments/run_socp_diagnostics.py`: generates `results/validation/socp_diagnostics.md`.
- Modify `src/pst_decomp/__init__.py`: export diagnostic helpers.
- Modify `src/pst_decomp/readiness.py`: add this audit as partial evidence under the Kocuk SOCP migration gap.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: record the result and limitation.

## Task 1: Plan Commit

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-socp-diagnostics.md`

- [ ] **Step 1: Save plan**

Use `apply_patch`; keep the file below 300 lines.

- [ ] **Step 2: Commit plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-socp-diagnostics.md
git commit -m "docs: plan socp diagnostics"
```

Expected: local commit succeeds on `feat/pst-siting-sizing`.

## Task 2: Failing Tests

**Files:**
- Create: `tests/test_socp_diagnostics.py`

- [ ] **Step 1: Write failing tests**

Import:

```python
from pst_decomp.socp_diagnostics import (
    build_case54_socp_diagnostics,
    lifted_branch_diagnostics,
    summarize_socp_diagnostics,
)
```

Test behaviors:

```python
def test_lifted_voltage_state_is_soc_tight():
    rows = lifted_branch_diagnostics((1, 2), (1 + 0j, 0.98 - 0.05j), ((1, 2),))
    summary = summarize_socp_diagnostics(rows)
    self.assertEqual(summary.status, "PASS")
    self.assertLessEqual(summary.max_soc_violation, 1e-10)
    self.assertLessEqual(summary.max_angle_residual, 1e-10)
```

```python
def test_case54_smoke_solution_has_lifted_soc_certificate():
    summary = build_case54_socp_diagnostics(Path("data/54_nodes")).summary
    self.assertEqual(summary.status, "PASS")
    self.assertGreater(summary.branch_count, 0)
    self.assertLessEqual(summary.max_soc_violation, 1e-8)
```

- [ ] **Step 2: Verify RED**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_socp_diagnostics -v
```

Expected: fails because `pst_decomp.socp_diagnostics` does not exist.

## Task 3: Implementation

**Files:**
- Create: `src/pst_decomp/socp_diagnostics.py`
- Modify: `src/pst_decomp/__init__.py`

- [ ] **Step 1: Implement dataclasses**

Create frozen dataclasses `LiftedBranchDiagnostic`, `SOCPDiagnosticSummary`,
and `Case54SOCPDiagnostics`.

- [ ] **Step 2: Implement lifted conversion**

For each branch `(i, j)`, compute:

```python
prod = vi * vj.conjugate()
cii = abs(vi) ** 2
cjj = abs(vj) ** 2
cij = prod.real
sij = prod.imag
soc_slack = cii * cjj - (cij * cij + sij * sij)
soc_violation = max(0.0, -soc_slack)
angle_residual = abs(wrap_angle(phase(vi) - phase(vj) - atan2(sij, cij)))
```

- [ ] **Step 3: Implement case54 builder**

Load the 54-node data, solve `optimize_case54_tap(case, Case54ACConfig.smoke())`,
select the best converged candidate, and run diagnostics on all case branches.

- [ ] **Step 4: Verify GREEN**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_socp_diagnostics -v
```

Expected: tests pass.

## Task 4: Report And Readiness Update

**Files:**
- Create: `experiments/run_socp_diagnostics.py`
- Create: `results/validation/socp_diagnostics.md`
- Modify: `src/pst_decomp/readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_socp_diagnostics.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

- [ ] **Step 2: Full verification**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py' -v
wc -l src/pst_decomp/socp_diagnostics.py tests/test_socp_diagnostics.py experiments/run_socp_diagnostics.py results/validation/socp_diagnostics.md
git diff --check
```

Expected: tests pass, each listed file is below 300 lines, whitespace check is clean.

## Task 5: Commit

**Files:**
- All files touched in Tasks 2-4.

- [ ] **Step 1: Review and commit**

Run:

```bash
git add src/pst_decomp/socp_diagnostics.py tests/test_socp_diagnostics.py experiments/run_socp_diagnostics.py results/validation/socp_diagnostics.md src/pst_decomp/__init__.py src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add socp diagnostic evidence"
```
