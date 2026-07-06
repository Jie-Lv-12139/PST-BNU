# Edge-SOC Conic Support Sweep Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extend the single-direction conic support gap audit into a per-leaf-edge-box sweep for the 54-node Edge-SOC relaxation.

**Architecture:** Add a focused sibling module that builds the initial and batch-strengthened cut sets once, then audits every case54 leaf-edge box independently. For each box it derives a local diagnostic support objective from that box's worst initial LP vertex, certifies an analytic Edge-SOC support point in the same box, and reports the remaining strengthened LP-to-conic support gap.

**Tech Stack:** Python standard library, `unittest`, existing Edge-SOC LP vertex enumeration, batch cuts, and conic support helpers.

---

### Task 1: Sweep Red Test

**Files:**
- Create: `tests/test_edge_soc_conic_sweep.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.edge_soc_conic_sweep import (
    render_edge_soc_conic_sweep_report,
    run_case54_edge_soc_conic_sweep,
)


class EdgeSOCConicSweepTests(unittest.TestCase):
    def test_case54_all_boxes_close_local_conic_support_gaps(self):
        result = run_case54_edge_soc_conic_sweep(
            Path("data/54_nodes"),
            max_batch_iterations=4,
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.box_count, 10)
        self.assertEqual(result.closed_box_count, result.box_count)
        self.assertLessEqual(result.max_strengthened_gap, 1e-6)
        self.assertGreater(result.min_gap_reduction, 0.0)

    def test_sweep_report_names_scope_and_limitation(self):
        result = run_case54_edge_soc_conic_sweep(
            Path("data/54_nodes"),
            max_batch_iterations=2,
        )
        text = render_edge_soc_conic_sweep_report(result)

        self.assertIn("edge_soc_conic_support_sweep", text)
        self.assertIn("not a full network SOCP solve", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_conic_sweep -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.edge_soc_conic_sweep'`.

### Task 2: Sweep Module

**Files:**
- Create: `src/pst_decomp/edge_soc_conic_sweep.py`
- Test: `tests/test_edge_soc_conic_sweep.py`

- [ ] **Step 1: Implement local box audit and aggregate sweep**

```python
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .edge_soc import edge_soc_residual, separate_edge_soc_point
from .edge_soc_conic_gap import _alpha_interval, _edge_soc_raw_residual, _support_multipliers
from .edge_soc_lp import Bounds4D, _case54_edge_boxes, enumerate_lp_vertices
```

Add frozen dataclasses for each box row and the aggregate result. Reuse initial
vertex cuts, four rounds of batch cuts, finite LP vertex enumeration, and the
analytic support-point certificate. Status is `PASS` only if every box has
strengthened gap at most the requested tolerance and positive gap reduction.

- [ ] **Step 2: Run target test**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_conic_sweep -v`

Expected: PASS.

### Task 3: Experiment And Evidence Registry

**Files:**
- Create: `experiments/run_edge_soc_conic_sweep.py`
- Create: `results/validation/edge_soc_conic_sweep.md`
- Modify: `src/pst_decomp/readiness_registry.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add experiment runner**

```python
from __future__ import annotations

from pathlib import Path

from pst_decomp.edge_soc_conic_sweep import (
    render_edge_soc_conic_sweep_report,
    run_case54_edge_soc_conic_sweep,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/edge_soc_conic_sweep.md")


def main() -> None:
    result = run_case54_edge_soc_conic_sweep(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_edge_soc_conic_sweep_report(result), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Generate report**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_edge_soc_conic_sweep.py`

Expected: writes `Status: PASS`, `closed_box_count: 10`, and max strengthened gap below `1e-6`.

- [ ] **Step 3: Update readiness and project log**

Add an `EvidenceSpec` named `Edge-SOC conic support sweep` pointing to
`results/validation/edge_soc_conic_sweep.md`, and add one project-log bullet
stating that all 54-node leaf-edge boxes close against local analytic support
bounds without claiming a full network SOCP solve.

### Task 4: Verification And Commit

**Files:**
- All files touched above

- [ ] **Step 1: Run focused tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_conic_sweep tests.test_readiness -v`

Expected: PASS.

- [ ] **Step 2: Run full tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py'`

Expected: all tests pass.

- [ ] **Step 3: Run hygiene checks**

Run: `git diff --check`

Expected: no output and exit 0.

Run: `wc -l src/pst_decomp/edge_soc_conic_sweep.py tests/test_edge_soc_conic_sweep.py experiments/run_edge_soc_conic_sweep.py src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md`

Expected: every touched file stays under 300 lines.

- [ ] **Step 4: Commit scoped changes**

```bash
git add docs/superpowers/plans/2026-07-07-edge-soc-conic-sweep.md
git commit -m "docs: plan edge soc conic sweep"
git add src/pst_decomp/edge_soc_conic_sweep.py tests/test_edge_soc_conic_sweep.py experiments/run_edge_soc_conic_sweep.py results/validation/edge_soc_conic_sweep.md src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add edge soc conic sweep"
```

Do not stage `my_python_project/`, which is an intentional independent nested repository.
