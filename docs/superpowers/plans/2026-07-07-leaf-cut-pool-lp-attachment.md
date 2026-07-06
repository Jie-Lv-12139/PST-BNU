# Leaf Cut Pool LP Attachment Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Attach exported leaf cut-pool descriptors to a finite LP vertex adapter and verify they close a diagnostic Edge-SOC support bound.

**Architecture:** Build a small generic descriptor-to-LP vertex enumerator, then use it to load the exported Edge-SOC descriptors over every case54 leaf-edge box. The audit compares a no-cut diagnostic LP lower bound with the descriptor-attached LP lower bound while explicitly reporting that full residual closure is still not proven.

**Tech Stack:** Python standard library, existing `pst_decomp` cut descriptors and Edge-SOC helpers, `unittest`, Markdown reports.

---

## File Structure

- Create `tests/test_leaf_cut_pool_lp_attachment.py`: RED/GREEN tests for generic descriptor LP vertices and case54 bound attachment.
- Create `src/pst_decomp/leaf_cut_pool_lp_attachment.py`: generic LP vertex adapter, case54 attachment audit, report renderer.
- Create `experiments/run_leaf_cut_pool_lp_attachment.py`: writes the generated validation report.
- Create `results/validation/leaf_cut_pool_lp_attachment.md`: generated audit artifact.
- Modify `src/pst_decomp/readiness_registry.py`: add one readiness evidence row.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: add one project-log bullet.
- Regenerate `results/validation/trans_readiness_audit.md`.

## Task 1: Failing Tests

**Files:**
- Create: `tests/test_leaf_cut_pool_lp_attachment.py`

- [ ] **Step 1: Write failing tests**

```python
import unittest
from pathlib import Path

from pst_decomp.leaf_cut_pool import LinearCutDescriptor
from pst_decomp.leaf_cut_pool_lp_attachment import (
    enumerate_descriptor_lp_vertices,
    run_case54_leaf_cut_pool_lp_attachment,
    render_leaf_cut_pool_lp_attachment_report,
)


class LeafCutPoolLPAttachmentTests(unittest.TestCase):
    def test_generic_descriptor_lp_vertices_apply_affine_cuts(self):
        cut = LinearCutDescriptor("TEST", "toy", (("x", 1.0), ("y", 1.0)), "<=", 1.0)
        vertices = enumerate_descriptor_lp_vertices(
            ("x", "y"),
            ((0.0, 1.0), (0.0, 1.0)),
            (cut,),
        )

        self.assertEqual(len(vertices), 3)
        self.assertTrue(all(point[0] + point[1] <= 1.0 + 1e-8 for point in vertices))

    def test_case54_descriptor_attachment_closes_diagnostic_bound(self):
        result = run_case54_leaf_cut_pool_lp_attachment(Path("data/54_nodes"))

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.edge_descriptor_count, 43)
        self.assertGreater(result.unattached_gap, 0.5)
        self.assertLessEqual(result.attached_gap, 1e-6)
        self.assertGreater(result.bound_improvement, 0.5)
        self.assertGreater(result.max_attached_soc_residual, 1e-3)
        self.assertGreater(result.attached_violating_vertex_count, 0)

    def test_attachment_report_names_scope_and_limitation(self):
        result = run_case54_leaf_cut_pool_lp_attachment(Path("data/54_nodes"))
        text = render_leaf_cut_pool_lp_attachment_report(result)

        self.assertIn("leaf_cut_pool_lp_attachment", text)
        self.assertIn("not a full residual closure", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_leaf_cut_pool_lp_attachment -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.leaf_cut_pool_lp_attachment'`.

## Task 2: LP Adapter And Attachment Audit

**Files:**
- Create: `src/pst_decomp/leaf_cut_pool_lp_attachment.py`
- Test: `tests/test_leaf_cut_pool_lp_attachment.py`

- [ ] **Step 1: Implement generic LP vertex enumeration**

Implement `enumerate_descriptor_lp_vertices(variable_order, bounds, cuts, tolerance=1e-8)` by converting bounds and `LinearCutDescriptor` rows into `Ax <= b`, enumerating active constraint sets, solving the square systems by Gaussian elimination, and keeping feasible unique vertices.

- [ ] **Step 2: Implement case54 audit**

Build the case54 leaf cut pool, filter `EDGE_SOC_SUPPORT` descriptors, enumerate no-cut and attached vertices over `_case54_edge_boxes`, derive a diagnostic objective from the worst no-cut Edge-SOC violation, and compare LP minima against the conic support lower bound `0.0`.

- [ ] **Step 3: Run tests to verify they pass**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_leaf_cut_pool_lp_attachment -v`

Expected: PASS.

## Task 3: Experiment Report

**Files:**
- Create: `experiments/run_leaf_cut_pool_lp_attachment.py`
- Create: `results/validation/leaf_cut_pool_lp_attachment.md`

- [ ] **Step 1: Add runner**

```python
from pathlib import Path

from pst_decomp.leaf_cut_pool_lp_attachment import (
    render_leaf_cut_pool_lp_attachment_report,
    run_case54_leaf_cut_pool_lp_attachment,
)

DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/leaf_cut_pool_lp_attachment.md")

def main() -> None:
    result = run_case54_leaf_cut_pool_lp_attachment(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_leaf_cut_pool_lp_attachment_report(result), encoding="utf-8")
    print(f"wrote {OUTPUT}")

if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Generate report**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_leaf_cut_pool_lp_attachment.py`

Expected: report begins with `Status: PASS`.

## Task 4: Readiness And Verification

**Files:**
- Modify: `src/pst_decomp/readiness_registry.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Add readiness evidence**

Add an `EvidenceSpec` named `Leaf cut pool LP attachment audit` pointing to `results/validation/leaf_cut_pool_lp_attachment.md`; note that the descriptor-attached LP closes a diagnostic support bound but does not prove full residual closure.

- [ ] **Step 2: Regenerate readiness report**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py`

- [ ] **Step 3: Verify focused tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_leaf_cut_pool_lp_attachment tests.test_readiness -v`

- [ ] **Step 4: Verify full suite and hygiene**

Run:
- `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v`
- `git diff --check`
- `wc -l src/pst_decomp/leaf_cut_pool_lp_attachment.py tests/test_leaf_cut_pool_lp_attachment.py experiments/run_leaf_cut_pool_lp_attachment.py src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 5: Commit implementation**

```bash
git add src/pst_decomp/leaf_cut_pool_lp_attachment.py tests/test_leaf_cut_pool_lp_attachment.py experiments/run_leaf_cut_pool_lp_attachment.py results/validation/leaf_cut_pool_lp_attachment.md src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add leaf cut pool lp attachment"
```
