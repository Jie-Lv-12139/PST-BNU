# Trans Readiness Ledger Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a reproducible evidence ledger that states whether the current theory/PST experiments are ready for a Transactions-level manuscript.

**Architecture:** Add a small standard-library readiness module that reads existing validation reports, maps each project requirement to evidence strength, and renders a Markdown audit. The audit must distinguish proved, partial, and missing claims so numerical PASS reports are not overclaimed.

**Tech Stack:** Python standard library, `unittest`, existing validation Markdown reports.

---

## File Structure

- Create `src/pst_decomp/readiness.py`: evidence item schema, report status parser, readiness matrix, Markdown renderer.
- Create `tests/test_readiness.py`: tests for PASS parsing, blocking gaps, and not-ready verdict.
- Create `experiments/run_trans_readiness_audit.py`: generates the readiness report.
- Create `results/validation/trans_readiness_audit.md`: generated audit artifact.
- Modify `src/pst_decomp/__init__.py`: export public readiness helpers.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: record the new audit gate.

## Task 1: Plan Commit

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-trans-readiness-ledger.md`

- [ ] **Step 1: Save this plan**

Use `apply_patch`; keep the file under 300 lines.

- [ ] **Step 2: Commit**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-trans-readiness-ledger.md
git commit -m "docs: plan trans readiness ledger"
```

Expected: local commit succeeds on the feature branch.

## Task 2: Failing Tests

**Files:**
- Create: `tests/test_readiness.py`

- [ ] **Step 1: Write failing tests**

The tests import:

```python
from pst_decomp.readiness import (
    build_trans_readiness_matrix,
    overall_readiness_verdict,
    read_report_status,
)
```

Required checks:

- `read_report_status(Path("results/validation/toy_validation.md"))` returns `"PASS"`.
- The matrix includes a proved toy decomposition item.
- The matrix includes blocking gaps for full branch-and-cut/decomposition benchmarking and manuscript integrity.
- `overall_readiness_verdict(matrix)` returns `"not_ready_for_trans_submission"`.

- [ ] **Step 2: Verify RED**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_readiness -v
```

Expected: fails because `pst_decomp.readiness` does not exist.

## Task 3: Minimal Implementation

**Files:**
- Create: `src/pst_decomp/readiness.py`
- Modify: `src/pst_decomp/__init__.py`

- [ ] **Step 1: Implement schema**

Use a frozen `EvidenceItem` dataclass with fields:
`requirement`, `state`, `blocking`, `evidence_path`, `evidence_status`, and
`note`.

- [ ] **Step 2: Implement matrix**

Map existing reports to evidence items:
toy theory validation, PST bridge, two-bus AC tap, 54-node data inventory,
54-node AC smoke, PST siting/sizing capacity gate, full branch-and-cut benchmark,
baseline/scalability/ablation benchmark, and manuscript integrity.

- [ ] **Step 3: Implement renderer**

Render a Markdown report with verdict, requirement table, and next blocking
experiments.

- [ ] **Step 4: Verify GREEN**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_readiness -v
```

Expected: all readiness tests pass.

## Task 4: Report, Verify, Commit

**Files:**
- Create: `experiments/run_trans_readiness_audit.py`
- Create: `results/validation/trans_readiness_audit.md`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Generate report**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

- [ ] **Step 2: Full verification**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py' -v
wc -l src/pst_decomp/readiness.py tests/test_readiness.py experiments/run_trans_readiness_audit.py results/validation/trans_readiness_audit.md
git diff --check
```

Expected: tests pass, files stay below 300 lines, whitespace check is clean.

- [ ] **Step 3: Commit**

Run:

```bash
git add src/pst_decomp/readiness.py tests/test_readiness.py experiments/run_trans_readiness_audit.py results/validation/trans_readiness_audit.md src/pst_decomp/__init__.py docs/project_log/2026-07-06-evidence-and-roadmap.md
git commit -m "test: audit trans readiness gaps"
```
