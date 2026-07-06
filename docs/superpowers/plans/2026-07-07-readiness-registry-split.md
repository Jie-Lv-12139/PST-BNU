# Readiness Registry Split Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Split the Trans-readiness evidence registry out of `readiness.py` so future evidence rows can be added without violating the 300-line file constraint.

**Architecture:** Keep `readiness.py` responsible for report rendering, status reading, and verdict calculation. Move the static evidence row specifications into `readiness_registry.py`, where each row is data-only and converted into `EvidenceItem` objects by the existing readiness helpers.

**Tech Stack:** Python standard library, `unittest`, existing report-generation script.

---

## File Structure

- Create `src/pst_decomp/readiness_registry.py`: data-only `EvidenceSpec` dataclass and `READINESS_SPECS` tuple.
- Modify `src/pst_decomp/readiness.py`: import specs and build `EvidenceItem` rows from the registry.
- Modify `tests/test_readiness.py`: add a boundary test that the registry is importable, complete, and data-only.
- Regenerate `results/validation/trans_readiness_audit.md`: should remain semantically unchanged.

### Task 1: Plan Commit

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-readiness-registry-split.md`

- [ ] **Step 1: Save this plan**

Save the plan with `apply_patch`.

- [ ] **Step 2: Commit the plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-readiness-registry-split.md
git commit -m "docs: plan readiness registry split"
```

Expected: local commit succeeds on `feat/pst-siting-sizing`; no remote push.

### Task 2: RED Boundary Test

**Files:**
- Modify: `tests/test_readiness.py`

- [ ] **Step 1: Add the failing registry test**

```python
from pst_decomp.readiness_registry import READINESS_SPECS

def test_registry_contains_current_trans_evidence_without_status_io(self):
    requirements = {spec.requirement for spec in READINESS_SPECS}

    self.assertIn("Toy recourse cut validity", requirements)
    self.assertIn("Decomposition load stress sweep", requirements)
    self.assertIn("Manuscript claim/reference integrity gate", requirements)
    self.assertTrue(all(spec.evidence_path for spec in READINESS_SPECS))
```

- [ ] **Step 2: Run test to verify RED**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_readiness -v
```

Expected: fails because `pst_decomp.readiness_registry` is not importable.

### Task 3: Split Registry

**Files:**
- Create: `src/pst_decomp/readiness_registry.py`
- Modify: `src/pst_decomp/readiness.py`

- [ ] **Step 1: Create data-only registry**

Move each static evidence row into `READINESS_SPECS`. The dataclass fields are:

```python
@dataclass(frozen=True)
class EvidenceSpec:
    requirement: str
    state: str
    blocking: bool
    evidence_path: str
    note: str
```

- [ ] **Step 2: Replace inline matrix**

Update `build_trans_readiness_matrix(root)` to return:

```python
return tuple(
    _item(root, spec.requirement, spec.state, spec.blocking, spec.evidence_path, spec.note)
    for spec in READINESS_SPECS
)
```

- [ ] **Step 3: Verify GREEN**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_readiness -v
```

Expected: all readiness tests pass.

### Task 4: Report And Verification

**Files:**
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Regenerate readiness report**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

Expected: report is written and verdict remains `not_ready_for_trans_submission`.

- [ ] **Step 2: Run full tests**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py'
```

Expected: all tests pass.

- [ ] **Step 3: Run hygiene checks**

Run:

```bash
wc -l src/pst_decomp/readiness.py src/pst_decomp/readiness_registry.py tests/test_readiness.py results/validation/trans_readiness_audit.md
git diff --check
rg -n "TO""DO|FIX""ME|SEC""RET|API""_KEY|PASS""WORD|TO""KEN" src tests experiments docs results .gitignore
```

Expected: each touched file stays below 300 lines; whitespace check exits 0; scan has no output.

### Task 5: Commit

**Files:**
- All files changed above

- [ ] **Step 1: Review staged scope**

Run:

```bash
git status --short --branch
git diff --stat
```

- [ ] **Step 2: Commit**

Run:

```bash
git add src/pst_decomp/readiness.py src/pst_decomp/readiness_registry.py tests/test_readiness.py results/validation/trans_readiness_audit.md
git commit -m "refactor: split readiness evidence registry"
```

Expected: local commit succeeds; `my_python_project/` remains untracked and unstaged.
