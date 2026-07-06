# Leaf Cut Pool Export Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Export the validated local AT and Edge-SOC leaf-relaxation cuts into a solver-neutral linear descriptor pool for later solver integration.

**Architecture:** Add a new small module rather than modifying near-limit files. The module converts AT envelope planes into standard affine inequalities over `theta`, `cij`, and `sij`, converts strengthened Edge-SOC cuts into affine inequalities over lifted edge variables, and renders a validation report with cut counts.

**Tech Stack:** Python standard library, `unittest`, existing AT envelope, Edge-SOC batch, LP-box, and spatial tree helpers.

---

### Task 1: Cut Pool Red Test

**Files:**
- Create: `tests/test_leaf_cut_pool.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.leaf_cut_pool import (
    build_case54_leaf_cut_pool,
    render_leaf_cut_pool_report,
)


class LeafCutPoolTests(unittest.TestCase):
    def test_case54_cut_pool_exports_at_and_edge_soc_cuts(self):
        pool = build_case54_leaf_cut_pool(Path("data/54_nodes"))

        self.assertEqual(pool.status, "PASS")
        self.assertEqual(pool.branch_box_count, 10)
        self.assertEqual(pool.at_cut_count, 40)
        self.assertGreaterEqual(pool.edge_soc_cut_count, 40)
        self.assertEqual(pool.total_cut_count, len(pool.cuts))
        self.assertTrue(all(cut.sense == "<=" for cut in pool.cuts))
        self.assertTrue(all(cut.coefficients for cut in pool.cuts))

    def test_cut_pool_report_names_scope_and_limitation(self):
        pool = build_case54_leaf_cut_pool(Path("data/54_nodes"))
        text = render_leaf_cut_pool_report(pool)

        self.assertIn("leaf_relaxation_cut_pool", text)
        self.assertIn("not attached to an optimization solver", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_leaf_cut_pool -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.leaf_cut_pool'`.

### Task 2: Cut Pool Module

**Files:**
- Create: `src/pst_decomp/leaf_cut_pool.py`
- Test: `tests/test_leaf_cut_pool.py`

- [ ] **Step 1: Implement cut descriptors and builders**

```python
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .at_envelopes import ATPlane, compute_at_planes
from .edge_soc import EdgeSOCCut
from .edge_soc_loop import run_sampled_edge_soc_cut_loop
from .edge_soc_lp import _case54_edge_boxes
from .edge_soc_lp_batch import _batch_cuts
from .edge_soc_lp_strengthening import _original_vertices
from .spatial_tree import SpatialTreeLeaf, build_case54_spatial_tree_coverage_probe
```

Create frozen dataclasses `LinearCutDescriptor` and `LeafCutPool`. Convert each
AT upper/lower plane to `<=` form, and convert each Edge-SOC cut to `<=` form.
The builder should use four batch iterations so the exported edge cuts match
the validated local support reports.

- [ ] **Step 2: Run target test**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_leaf_cut_pool -v`

Expected: PASS.

### Task 3: Experiment And Evidence Registry

**Files:**
- Create: `experiments/run_leaf_cut_pool.py`
- Create: `results/validation/leaf_cut_pool.md`
- Modify: `src/pst_decomp/readiness_registry.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add experiment runner**

```python
from __future__ import annotations

from pathlib import Path

from pst_decomp.leaf_cut_pool import (
    build_case54_leaf_cut_pool,
    render_leaf_cut_pool_report,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/leaf_cut_pool.md")


def main() -> None:
    pool = build_case54_leaf_cut_pool(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_leaf_cut_pool_report(pool), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Generate report**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_leaf_cut_pool.py`

Expected: writes `Status: PASS` and reports both AT and Edge-SOC cut counts.

- [ ] **Step 3: Update readiness and project log**

Add an `EvidenceSpec` named `Leaf relaxation cut pool export` pointing to
`results/validation/leaf_cut_pool.md`, and add one project-log bullet that this
is a solver-neutral export, not a solver integration.

### Task 4: Verification And Commit

**Files:**
- All files touched above

- [ ] **Step 1: Run focused tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_leaf_cut_pool tests.test_readiness -v`

Expected: PASS.

- [ ] **Step 2: Run full tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py'`

Expected: all tests pass.

- [ ] **Step 3: Run hygiene checks**

Run: `git diff --check`

Expected: no output and exit 0.

Run: `wc -l src/pst_decomp/leaf_cut_pool.py tests/test_leaf_cut_pool.py experiments/run_leaf_cut_pool.py src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md`

Expected: every touched file stays below 300 lines.

- [ ] **Step 4: Commit scoped changes**

```bash
git add docs/superpowers/plans/2026-07-07-leaf-cut-pool-export.md
git commit -m "docs: plan leaf cut pool export"
git add src/pst_decomp/leaf_cut_pool.py tests/test_leaf_cut_pool.py experiments/run_leaf_cut_pool.py results/validation/leaf_cut_pool.md src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add leaf cut pool export"
```

Do not stage `my_python_project/`, which is an intentional independent nested repository.
