# Kocuk Migration Audit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a source-backed migration audit for moving from finite no-good decomposition toward Kocuk-style BIM SOCP / Spatial Branch-and-Cut.

**Architecture:** Do not copy or modify `../17 分支定界+移相变压器`. Add a local audit module that scans known reference files, records which capabilities exist upstream, maps each to the current project status, and explicitly prevents finite no-good cuts from being mislabeled as strong SOCP/Benders cuts.

**Tech Stack:** Python standard library, `unittest`, local filesystem reads only.

---

## File Structure

- Create `src/pst_decomp/kocuk_migration.py`: migration item schema, reference scanner, readiness verdict, Markdown renderer.
- Create `tests/test_kocuk_migration.py`: tests for upstream source detection, required gap visibility, and no overclaim.
- Create `experiments/run_kocuk_migration_audit.py`: generates the migration report.
- Create `results/validation/kocuk_migration_audit.md`: generated report.
- Modify `src/pst_decomp/__init__.py`: export migration helpers.
- Modify `src/pst_decomp/readiness.py`: add this audit as partial evidence for strong branch-and-cut migration.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: record the result and limitation.

## Task 1: Plan Commit

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-kocuk-migration-audit.md`

- [ ] **Step 1: Save plan**

Use `apply_patch`; keep the file below 300 lines.

- [ ] **Step 2: Commit plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-kocuk-migration-audit.md
git commit -m "docs: plan kocuk migration audit"
```

Expected: local commit succeeds on `feat/pst-siting-sizing`.

## Task 2: Failing Tests

**Files:**
- Create: `tests/test_kocuk_migration.py`

- [ ] **Step 1: Write failing tests**

Import:

```python
from pst_decomp.kocuk_migration import (
    audit_kocuk_migration,
    render_kocuk_migration_report,
)
```

Required checks:

- The audit finds upstream `tap_endogenous.py`, `spatial_bc.py`, and `socp_model.py`.
- The audit includes required migration gaps for solver dependency, SOCP relaxation, spatial branching, and strong cut semantics.
- The verdict is `partial_migration_map_only`.
- The report states that finite no-good cuts are not strong SOCP/Benders cuts.

- [ ] **Step 2: Verify RED**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_kocuk_migration -v
```

Expected: fails because `pst_decomp.kocuk_migration` does not exist.

## Task 3: Implementation

**Files:**
- Create: `src/pst_decomp/kocuk_migration.py`
- Modify: `src/pst_decomp/__init__.py`

- [ ] **Step 1: Implement dataclasses**

Use frozen `KocukMigrationItem` and `KocukMigrationAudit`. Each item records
component, upstream file, upstream evidence token, current status, blocking flag,
and note.

- [ ] **Step 2: Implement scanner**

Scan the known reference directory for the three source files and selected
tokens: exact-one selector, `gurobipy`, `BIMSOCPModel`, and
`SpatialBranchAndCut`.

- [ ] **Step 3: Implement renderer**

Render a Markdown report with `Status: PASS`, verdict, component table, blocking
gaps, and overclaim guard.

- [ ] **Step 4: Verify GREEN**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_kocuk_migration -v
```

Expected: tests pass.

## Task 4: Report And Readiness Update

**Files:**
- Create: `experiments/run_kocuk_migration_audit.py`
- Create: `results/validation/kocuk_migration_audit.md`
- Modify: `src/pst_decomp/readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_kocuk_migration_audit.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

- [ ] **Step 2: Full verification**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py' -v
wc -l src/pst_decomp/kocuk_migration.py tests/test_kocuk_migration.py experiments/run_kocuk_migration_audit.py results/validation/kocuk_migration_audit.md
git diff --check
```

Expected: tests pass, files stay below 300 lines, whitespace check is clean.

## Task 5: Commit

**Files:**
- All files touched in Tasks 2-4.

- [ ] **Step 1: Review and commit**

Run:

```bash
git add src/pst_decomp/kocuk_migration.py tests/test_kocuk_migration.py experiments/run_kocuk_migration_audit.py results/validation/kocuk_migration_audit.md src/pst_decomp/__init__.py src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: audit kocuk migration gap"
```
