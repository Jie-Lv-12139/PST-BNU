# Readiness Registry Groups Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Split the trans-readiness evidence registry into small grouped modules so future validation rows can be added without pushing a single file over the 300-line operating limit.

**Architecture:** Move the immutable `EvidenceSpec` type to a tiny shared module, split existing specs into topical tuples, and keep `readiness_registry.py` as the stable aggregation API. Preserve report ordering and current readiness output.

**Tech Stack:** Python standard library, existing `unittest` readiness tests, Markdown plan and generated readiness report.

---

## File Structure

- Create `src/pst_decomp/readiness_registry_types.py`: shared `EvidenceSpec` dataclass.
- Create `src/pst_decomp/readiness_registry_core.py`: core theory/PST/decomposition evidence rows.
- Create `src/pst_decomp/readiness_registry_relaxation.py`: SOCP, spatial, leaf-relaxation, descriptor evidence rows.
- Create `src/pst_decomp/readiness_registry_publication.py`: benchmark and manuscript-readiness rows.
- Modify `src/pst_decomp/readiness_registry.py`: aggregate grouped tuples and re-export `EvidenceSpec`, `READINESS_SPEC_GROUPS`, `READINESS_SPECS`.
- Modify `tests/test_readiness.py`: require grouped registry structure and preserve existing row order.
- Regenerate `results/validation/trans_readiness_audit.md`: expected semantic no-op.

## Task 1: Failing Test

**Files:**
- Modify: `tests/test_readiness.py`

- [ ] **Step 1: Write the failing grouped-registry test**

```python
from pst_decomp.readiness_registry import READINESS_SPEC_GROUPS, READINESS_SPECS

def test_registry_is_split_into_named_groups(self):
    group_names = tuple(name for name, _specs in READINESS_SPEC_GROUPS)

    self.assertEqual(group_names, ("core", "relaxation", "publication"))
    self.assertEqual(sum(len(specs) for _name, specs in READINESS_SPEC_GROUPS), len(READINESS_SPECS))
    self.assertEqual(READINESS_SPECS[0].requirement, "Toy recourse cut validity")
    self.assertEqual(READINESS_SPECS[-1].requirement, "Manuscript claim/reference integrity gate")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_readiness -v`

Expected: FAIL with `ImportError` for `READINESS_SPEC_GROUPS`.

## Task 2: Split Registry Modules

**Files:**
- Create: `src/pst_decomp/readiness_registry_types.py`
- Create: `src/pst_decomp/readiness_registry_core.py`
- Create: `src/pst_decomp/readiness_registry_relaxation.py`
- Create: `src/pst_decomp/readiness_registry_publication.py`
- Modify: `src/pst_decomp/readiness_registry.py`

- [ ] **Step 1: Move the shared dataclass**

Create `readiness_registry_types.py` with:

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class EvidenceSpec:
    requirement: str
    state: str
    blocking: bool
    evidence_path: str
    note: str
```

- [ ] **Step 2: Split existing specs without changing order**

Place the first 10 theory/PST/decomposition rows in `CORE_SPECS`, the SOCP/spatial/leaf/cut rows in `RELAXATION_SPECS`, and the final benchmark/manuscript rows in `PUBLICATION_SPECS`.

- [ ] **Step 3: Aggregate from `readiness_registry.py`**

Use:

```python
READINESS_SPEC_GROUPS = (
    ("core", CORE_SPECS),
    ("relaxation", RELAXATION_SPECS),
    ("publication", PUBLICATION_SPECS),
)
READINESS_SPECS = tuple(spec for _name, specs in READINESS_SPEC_GROUPS for spec in specs)
```

- [ ] **Step 4: Run tests to verify green**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_readiness -v`

Expected: PASS.

## Task 3: Regenerate Readiness Report

**Files:**
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Regenerate report**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py`

Expected: no semantic changes except generated ordering remains identical.

- [ ] **Step 2: Verify focused behavior**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_readiness -v`

Expected: PASS.

## Task 4: Full Verification And Commit

**Files:**
- All files above.

- [ ] **Step 1: Full verification**

Run:
- `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v`
- `git diff --check`
- `wc -l src/pst_decomp/readiness_registry.py src/pst_decomp/readiness_registry_types.py src/pst_decomp/readiness_registry_core.py src/pst_decomp/readiness_registry_relaxation.py src/pst_decomp/readiness_registry_publication.py tests/test_readiness.py results/validation/trans_readiness_audit.md`

- [ ] **Step 2: Commit**

```bash
git add src/pst_decomp/readiness_registry.py src/pst_decomp/readiness_registry_types.py src/pst_decomp/readiness_registry_core.py src/pst_decomp/readiness_registry_relaxation.py src/pst_decomp/readiness_registry_publication.py tests/test_readiness.py results/validation/trans_readiness_audit.md
git commit -m "refactor: split readiness registry groups"
```
