# Edge-SOC LP Batch Strengthening Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a finite per-box LP-vertex strengthening loop that separates one worst induced LP vertex per leaf-edge box per iteration, then records whether this improves the current Edge-SOC residual gap.

**Architecture:** Keep the existing single-worst loop unchanged and add a small sibling module for batch strengthening. The new module reuses the existing 54-node leaf-edge boxes, LP vertex enumeration, Edge-SOC separator, and report pattern.

**Tech Stack:** Python standard library, `unittest`, current `pst_decomp` package, existing finite LP vertex enumerator.

---

### Task 1: Batch Strengthening Red Test

**Files:**
- Create: `tests/test_edge_soc_lp_batch.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.edge_soc_lp_batch import (
    render_edge_soc_lp_batch_report,
    run_case54_edge_soc_lp_batch_strengthening,
)


class EdgeSOCLPBatchStrengtheningTests(unittest.TestCase):
    def test_case54_batch_strengthening_adds_multiple_box_cuts(self):
        result = run_case54_edge_soc_lp_batch_strengthening(
            Path("data/54_nodes"),
            max_iterations=2,
        )

        self.assertIn(result.status, {"IMPROVED", "PASS"})
        self.assertGreaterEqual(result.added_cut_count, 10)
        self.assertLess(result.final_max_residual, result.initial_max_residual)

    def test_batch_report_names_scope_and_limitation(self):
        result = run_case54_edge_soc_lp_batch_strengthening(
            Path("data/54_nodes"),
            max_iterations=1,
        )
        text = render_edge_soc_lp_batch_report(result)

        self.assertIn("finite_lp_vertex_edge_soc_batch_strengthening", text)
        self.assertIn("not a complete SOCP branch-and-cut proof", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_lp_batch -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.edge_soc_lp_batch'`.

### Task 2: Batch Strengthening Module

**Files:**
- Create: `src/pst_decomp/edge_soc_lp_batch.py`
- Test: `tests/test_edge_soc_lp_batch.py`

- [ ] **Step 1: Implement minimal batch loop**

```python
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .edge_soc import EdgeSOCCut, edge_soc_residual, separate_edge_soc_point
from .edge_soc_loop import EdgePoint, run_sampled_edge_soc_cut_loop
from .edge_soc_lp import Bounds4D, _case54_edge_boxes, enumerate_lp_vertices
from .edge_soc_lp_strengthening import _original_vertices


@dataclass(frozen=True)
class EdgeSOCLPBatchStep:
    iteration: int
    cut_count: int
    lp_vertex_count: int
    violating_vertex_count: int
    max_residual: float
    added_cut_count: int
```

Add result dataclass, per-box worst helper, iteration loop, `run_case54_edge_soc_lp_batch_strengthening`, and `render_edge_soc_lp_batch_report`.

- [ ] **Step 2: Run target test**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_lp_batch -v`

Expected: PASS.

### Task 3: Experiment And Readiness Evidence

**Files:**
- Create: `experiments/run_edge_soc_lp_batch.py`
- Create: `results/validation/edge_soc_lp_batch.md`
- Modify: `src/pst_decomp/readiness_registry.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add experiment runner**

```python
from __future__ import annotations

from pathlib import Path

from pst_decomp.edge_soc_lp_batch import (
    render_edge_soc_lp_batch_report,
    run_case54_edge_soc_lp_batch_strengthening,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/edge_soc_lp_batch.md")


def main() -> None:
    result = run_case54_edge_soc_lp_batch_strengthening(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_edge_soc_lp_batch_report(result), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Generate report**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_edge_soc_lp_batch.py`

Expected: writes `results/validation/edge_soc_lp_batch.md` with `Status: IMPROVED` or `Status: PASS`.

- [ ] **Step 3: Update readiness and project log**

Add an `EvidenceSpec` row named `Edge-SOC LP batch strengthening loop` pointing to `results/validation/edge_soc_lp_batch.md`, and add one project-log bullet explaining the measured residual change and limitation.

### Task 4: Verification And Commit

**Files:**
- All files touched above

- [ ] **Step 1: Run focused tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_lp_batch -v`

Expected: PASS.

- [ ] **Step 2: Run full tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py'`

Expected: all tests pass.

- [ ] **Step 3: Run hygiene checks**

Run: `git diff --check`

Expected: no output and exit 0.

Run: `wc -l src/pst_decomp/edge_soc_lp_batch.py tests/test_edge_soc_lp_batch.py experiments/run_edge_soc_lp_batch.py src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md`

Expected: every touched source, test, experiment, and doc file stays under 300 lines.

- [ ] **Step 4: Commit scoped changes**

```bash
git add docs/superpowers/plans/2026-07-07-edge-soc-lp-batch-strengthening.md
git commit -m "docs: plan edge soc lp batch strengthening"
git add src/pst_decomp/edge_soc_lp_batch.py tests/test_edge_soc_lp_batch.py experiments/run_edge_soc_lp_batch.py results/validation/edge_soc_lp_batch.md src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add edge soc lp batch strengthening"
```

Do not stage `my_python_project/`, which is an intentional independent nested repository.
