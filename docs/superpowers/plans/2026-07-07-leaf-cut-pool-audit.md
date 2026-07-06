# Leaf Cut Pool Descriptor Audit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Verify that exported AT and Edge-SOC affine cut descriptors have the intended sign convention and do not cut known feasible AC points.

**Architecture:** Add a small audit module that rebuilds the case54 leaf cut pool, evaluates descriptor left-hand sides through one shared affine evaluator, and checks AT candidates plus rank-one Edge-SOC points. Keep this as a descriptor/sign gate before solver callback integration.

**Tech Stack:** Python standard library, existing `pst_decomp` validation modules, `unittest`, Markdown reports.

---

## File Structure

- Create `tests/test_leaf_cut_pool_audit.py`: RED/GREEN behavior tests for descriptor feasibility and report wording.
- Create `src/pst_decomp/leaf_cut_pool_audit.py`: immutable audit result, affine evaluator, case54 audit builder, report renderer.
- Create `experiments/run_leaf_cut_pool_audit.py`: writes the generated validation report.
- Create `results/validation/leaf_cut_pool_audit.md`: generated audit artifact.
- Modify `src/pst_decomp/readiness_registry.py`: add one readiness row for descriptor audit evidence.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: add one project-log bullet.
- Regenerate `results/validation/trans_readiness_audit.md`.

## Task 1: Failing Test

**Files:**
- Create: `tests/test_leaf_cut_pool_audit.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.leaf_cut_pool_audit import (
    build_case54_leaf_cut_pool_audit,
    render_leaf_cut_pool_audit_report,
)


class LeafCutPoolAuditTests(unittest.TestCase):
    def test_case54_descriptors_do_not_cut_feasible_points(self):
        audit = build_case54_leaf_cut_pool_audit(Path("data/54_nodes"))

        self.assertEqual(audit.status, "PASS")
        self.assertEqual(audit.at_cut_count, 40)
        self.assertGreaterEqual(audit.edge_soc_cut_count, 40)
        self.assertGreaterEqual(audit.checked_at_point_count, 160)
        self.assertGreaterEqual(audit.checked_edge_soc_point_count, 27)
        self.assertLessEqual(audit.max_at_lhs_minus_rhs, 1e-8)
        self.assertLessEqual(audit.max_edge_soc_lhs_minus_rhs, 1e-8)

    def test_audit_report_names_scope_and_limit(self):
        audit = build_case54_leaf_cut_pool_audit(Path("data/54_nodes"))
        text = render_leaf_cut_pool_audit_report(audit)

        self.assertIn("leaf_cut_pool_descriptor_audit", text)
        self.assertIn("not a solver callback test", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_leaf_cut_pool_audit -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.leaf_cut_pool_audit'`.

## Task 2: Minimal Audit Module

**Files:**
- Create: `src/pst_decomp/leaf_cut_pool_audit.py`
- Test: `tests/test_leaf_cut_pool_audit.py`

- [ ] **Step 1: Implement immutable audit data and evaluator**

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class LeafCutPoolDescriptorAudit:
    status: str
    at_cut_count: int
    edge_soc_cut_count: int
    checked_at_point_count: int
    checked_edge_soc_point_count: int
    max_at_lhs_minus_rhs: float
    max_edge_soc_lhs_minus_rhs: float

def _lhs_minus_rhs(cut, values):
    return sum(coef * values[name] for name, coef in cut.coefficients) - cut.rhs
```

- [ ] **Step 2: Implement case54 audit**

Rebuild the cut pool, verify every descriptor has `sense == "<="`, evaluate AT descriptors on analytic arctangent candidates, and evaluate Edge-SOC descriptors on rank-one AC edge points.

- [ ] **Step 3: Run test to verify it passes**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_leaf_cut_pool_audit -v`

Expected: PASS.

## Task 3: Experiment Report

**Files:**
- Create: `experiments/run_leaf_cut_pool_audit.py`
- Create: `results/validation/leaf_cut_pool_audit.md`

- [ ] **Step 1: Add the runner**

```python
from pathlib import Path

from pst_decomp.leaf_cut_pool_audit import (
    build_case54_leaf_cut_pool_audit,
    render_leaf_cut_pool_audit_report,
)

DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/leaf_cut_pool_audit.md")

def main() -> None:
    audit = build_case54_leaf_cut_pool_audit(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_leaf_cut_pool_audit_report(audit), encoding="utf-8")
    print(f"wrote {OUTPUT}")

if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Generate report**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_leaf_cut_pool_audit.py`

Expected: report begins with `Status: PASS`.

## Task 4: Readiness And Verification

**Files:**
- Modify: `src/pst_decomp/readiness_registry.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Add readiness evidence**

Add an `EvidenceSpec` named `Leaf cut pool descriptor audit` pointing to `results/validation/leaf_cut_pool_audit.md`, and state that exported cut descriptors pass sign and feasible-point checks.

- [ ] **Step 2: Regenerate readiness report**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py`

- [ ] **Step 3: Verify focused tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_leaf_cut_pool_audit tests.test_readiness -v`

- [ ] **Step 4: Verify full suite and hygiene**

Run:
- `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v`
- `git diff --check`
- `wc -l src/pst_decomp/leaf_cut_pool_audit.py tests/test_leaf_cut_pool_audit.py experiments/run_leaf_cut_pool_audit.py src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 5: Commit implementation**

```bash
git add src/pst_decomp/leaf_cut_pool_audit.py tests/test_leaf_cut_pool_audit.py experiments/run_leaf_cut_pool_audit.py results/validation/leaf_cut_pool_audit.md src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add leaf cut pool audit"
```
