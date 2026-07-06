# Claim Integrity Ledger Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a pre-manuscript claim registry that binds paper-ready project claims to generated evidence reports and flags overclaims before drafting.

**Architecture:** Keep this as a local evidence integrity gate, not a bibliographic web-search audit. Add a small claim-audit module that lists canonical claims, expected evidence files, allowed scope, and claim status; then generates a Markdown audit report. Readiness should move manuscript integrity from missing to partial/PASS while still blocking final submission until an actual manuscript is audited.

**Tech Stack:** Python standard library, `unittest`, existing validation reports.

---

## File Structure

- Create `src/pst_decomp/claim_integrity.py`: claim schema, default claim registry, evidence status audit, Markdown renderer.
- Create `tests/test_claim_integrity.py`: TDD tests for claim count, evidence binding, overclaim prevention, and audit verdict.
- Create `experiments/run_claim_integrity_audit.py`: generates the audit report.
- Create `results/validation/claim_integrity_audit.md`: generated report.
- Modify `src/pst_decomp/__init__.py`: export claim integrity helpers.
- Modify `src/pst_decomp/readiness.py`: mark manuscript claim/reference integrity as partial/PASS, still blocking.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: record scope and limitation.

## Task 1: Plan Commit

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-claim-integrity-ledger.md`

- [ ] **Step 1: Save plan**

Use `apply_patch`; keep the file below 300 lines.

- [ ] **Step 2: Commit plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-claim-integrity-ledger.md
git commit -m "docs: plan claim integrity ledger"
```

Expected: local commit succeeds on `feat/pst-siting-sizing`.

## Task 2: Failing Tests

**Files:**
- Create: `tests/test_claim_integrity.py`

- [ ] **Step 1: Write failing tests**

Import:

```python
from pst_decomp.claim_integrity import (
    audit_default_claims,
    default_claim_registry,
    render_claim_integrity_report,
)
```

Required checks:

- The registry includes claims for toy theory, PST tap bridge, 54-node smoke, siting/sizing, finite decomposition, and limitations.
- Every positive claim has a non-empty evidence path and reads a `PASS` report.
- At least one limitation claim explicitly prevents claiming final Trans submission readiness.
- The audit verdict is `PASS` for the pre-manuscript claim registry.

- [ ] **Step 2: Verify RED**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_claim_integrity -v
```

Expected: fails because `pst_decomp.claim_integrity` does not exist.

## Task 3: Implementation

**Files:**
- Create: `src/pst_decomp/claim_integrity.py`
- Modify: `src/pst_decomp/__init__.py`

- [ ] **Step 1: Implement dataclasses**

Use frozen `ClaimRecord` and `ClaimAuditResult`. Claim fields: `claim_id`,
`claim`, `claim_type`, `scope`, `evidence_path`, and `allowed_in_manuscript`.

- [ ] **Step 2: Implement registry**

Add evidence-backed positive claims and explicit limitation claims. Positive
claims must map to existing validation reports. Limitation claims may cite the
readiness audit.

- [ ] **Step 3: Implement audit**

The audit passes when all positive claims cite existing PASS reports and at least
one limitation claim blocks final readiness overclaims.

- [ ] **Step 4: Verify GREEN**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_claim_integrity -v
```

Expected: tests pass.

## Task 4: Report And Readiness Update

**Files:**
- Create: `experiments/run_claim_integrity_audit.py`
- Create: `results/validation/claim_integrity_audit.md`
- Modify: `src/pst_decomp/readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Generate report**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_claim_integrity_audit.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

- [ ] **Step 2: Full verification**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py' -v
wc -l src/pst_decomp/claim_integrity.py tests/test_claim_integrity.py experiments/run_claim_integrity_audit.py results/validation/claim_integrity_audit.md
git diff --check
```

Expected: tests pass, files stay below 300 lines, whitespace check is clean.

## Task 5: Commit

**Files:**
- All files touched in Tasks 2-4.

- [ ] **Step 1: Review and commit**

Run:

```bash
git add src/pst_decomp/claim_integrity.py tests/test_claim_integrity.py experiments/run_claim_integrity_audit.py results/validation/claim_integrity_audit.md src/pst_decomp/__init__.py src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: audit claim integrity ledger"
```
