# Edge SOC Box Cuts Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an analytic box worst-point Edge-SOC cut diagnostic for each case54 leaf-edge box.

**Architecture:** Create `src/pst_decomp/edge_soc_box.py` so `edge_soc.py` and `edge_soc_loop.py` stay small. The module computes the exact box point that maximizes `cij^2+sij^2-cii*cjj` under positive voltage-square bounds, feeds those worst points to the existing cut loop, and renders a report that remains scoped as diagnostic evidence rather than a solver-backed proof.

**Tech Stack:** Python standard library, `unittest`, existing spatial tree and Edge-SOC loop helpers.

---

### Task 1: Red Tests For Box Worst Points

**Files:**
- Create: `tests/test_edge_soc_box.py`

- [ ] **Step 1: Write failing tests**

```python
import unittest
from pathlib import Path

from pst_decomp.edge_soc_box import (
    build_case54_edge_soc_box_cut_probe,
    edge_soc_box_worst_point,
    render_edge_soc_box_cut_report,
)
from pst_decomp.edge_soc import edge_soc_residual


class EdgeSOCBoxTests(unittest.TestCase):
    def test_box_worst_point_uses_low_voltage_and_largest_magnitudes(self):
        point = edge_soc_box_worst_point(
            (1.0, 2.0),
            (1.0, 3.0),
            (-4.0, 2.0),
            (-1.0, 5.0),
        )

        self.assertEqual(point, (1.0, 1.0, -4.0, 5.0))
        self.assertGreater(edge_soc_residual(*point), 0.0)

    def test_case54_box_cut_probe_closes_all_worst_points(self):
        probe = build_case54_edge_soc_box_cut_probe(Path("data/54_nodes"))
        report = render_edge_soc_box_cut_report(probe)

        self.assertEqual(probe.status, "PASS")
        self.assertGreater(probe.box_count, 0)
        self.assertGreater(probe.initial_violating_count, 0)
        self.assertEqual(probe.final_uncut_worst_count, 0)
        self.assertGreater(probe.cut_count, 0)
        self.assertIn("not a solver-backed SOCP proof", report)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_box -v`

Expected: fails because `pst_decomp.edge_soc_box` is not importable.

### Task 2: Minimal Box Diagnostic Implementation

**Files:**
- Create: `src/pst_decomp/edge_soc_box.py`
- Modify: `src/pst_decomp/__init__.py`

- [ ] **Step 1: Implement analytic worst point**

Implement `edge_soc_box_worst_point(cii_bounds, cjj_bounds, cij_bounds, sij_bounds)` by choosing:
- lower `cii`
- lower `cjj`
- `cij` endpoint with largest absolute value
- `sij` endpoint with largest absolute value

- [ ] **Step 2: Implement case54 box probe**

Build one worst point per certified leaf-edge box from `build_case54_spatial_tree_coverage_probe`, run `run_sampled_edge_soc_cut_loop` on those worst points, and return a frozen probe with status, counts, max residual, and cut loop result.

- [ ] **Step 3: Export public API**

Export `EdgeSOCBoxCutProbe`, `edge_soc_box_worst_point`, `build_case54_edge_soc_box_cut_probe`, and `render_edge_soc_box_cut_report`.

- [ ] **Step 4: Run targeted tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_box -v`

Expected: all box tests pass.

### Task 3: Report And Readiness

**Files:**
- Create: `experiments/run_edge_soc_box_cuts.py`
- Create: `results/validation/edge_soc_box_cuts.md`
- Modify: `src/pst_decomp/readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add script**

Create a script that writes the box cut report to `results/validation/edge_soc_box_cuts.md`.

- [ ] **Step 2: Add readiness row**

Add `Analytic Edge-SOC box worst-point cuts` as `partial`, blocking, evidence file `results/validation/edge_soc_box_cuts.md`.

- [ ] **Step 3: Add project log note**

Record that analytic per-box worst points are cut closed, while full solver lower-bound semantics remain open.

- [ ] **Step 4: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_edge_soc_box_cuts.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

Expected: both scripts write reports, and readiness remains `not_ready_for_trans_submission`.

### Task 4: Verification And Commit

**Files:**
- All files changed above

- [ ] **Step 1: Run full tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py' -v`

Expected: all tests pass.

- [ ] **Step 2: Run hygiene checks**

Run:

```bash
git diff --check
rg -n "TO""DO|FIX""ME|SEC""RET|API""_KEY|PASS""WORD|TO""KEN" src tests experiments docs results .gitignore
```

Expected: `git diff --check` exits 0; `rg` has no output.

- [ ] **Step 3: Commit**

```bash
git add docs/superpowers/plans/2026-07-07-edge-soc-box-cuts.md src/pst_decomp/edge_soc_box.py src/pst_decomp/__init__.py tests/test_edge_soc_box.py experiments/run_edge_soc_box_cuts.py results/validation/edge_soc_box_cuts.md src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add analytic edge soc box cuts"
```
