# Edge SOC Cut Loop Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a finite sampled Edge-SOC separation loop that repeatedly adds cuts until no sampled relaxed point remains both SOC-violating and uncut.

**Architecture:** Keep `src/pst_decomp/edge_soc.py` stable and create `src/pst_decomp/edge_soc_loop.py` for loop orchestration. The loop operates on explicit sampled lifted edge points, reuses `separate_edge_soc_point`, records finite-sample closure metrics, and renders a report that states this is not a solver-backed SOCP proof.

**Tech Stack:** Python standard library, `unittest`, existing case54 spatial leaf probes and validation report scripts.

---

### Task 1: Red Tests For Sampled Cut Loop

**Files:**
- Create: `tests/test_edge_soc_loop.py`

- [ ] **Step 1: Write failing tests**

```python
import unittest
from pathlib import Path

from pst_decomp.edge_soc_loop import (
    build_case54_edge_soc_cut_loop_probe,
    render_edge_soc_cut_loop_report,
    run_sampled_edge_soc_cut_loop,
)


class EdgeSOCCutLoopTests(unittest.TestCase):
    def test_loop_cuts_all_sampled_violating_points(self):
        points = (
            (1.0, 1.0, 1.0, 0.2),
            (1.0, 1.0, 1.0, -0.2),
            (1.0, 1.0, 0.8, 0.6),
        )

        result = run_sampled_edge_soc_cut_loop(points)

        self.assertEqual(result.status, "PASS")
        self.assertGreaterEqual(result.cut_count, 1)
        self.assertEqual(result.final_uncut_violating_count, 0)

    def test_case54_loop_report_records_finite_sample_closure(self):
        probe = build_case54_edge_soc_cut_loop_probe(Path("data/54_nodes"), samples=2)
        report = render_edge_soc_cut_loop_report(probe)

        self.assertEqual(probe.status, "PASS")
        self.assertGreater(probe.sample_count, 0)
        self.assertGreater(probe.initial_violating_count, 0)
        self.assertEqual(probe.final_uncut_violating_count, 0)
        self.assertIn("not a solver-backed SOCP proof", report)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_loop -v`

Expected: fails because `pst_decomp.edge_soc_loop` is not importable.

### Task 2: Minimal Loop Implementation

**Files:**
- Create: `src/pst_decomp/edge_soc_loop.py`
- Modify: `src/pst_decomp/__init__.py`

- [ ] **Step 1: Implement loop data and separation**

Create immutable result data with fields:
- `status`
- `sample_count`
- `initial_violating_count`
- `final_uncut_violating_count`
- `cut_count`
- `iteration_count`
- `max_initial_residual`
- `max_final_uncut_residual`
- `cuts`

Implement `run_sampled_edge_soc_cut_loop(points, max_iterations=1000, tolerance=1e-10)`:
- calculate initial SOC residuals
- repeatedly choose the remaining uncut point with largest residual
- add `separate_edge_soc_point` cut
- stop when no sampled point remains both SOC-violating and uncut

- [ ] **Step 2: Implement case54 point sampling**

Use `build_case54_spatial_tree_coverage_probe`, voltage-square bounds `(0.81, 1.21)`, and local leaf `cij/sij` bounds to create sampled points.

- [ ] **Step 3: Export public API**

Export the loop result and functions from `src/pst_decomp/__init__.py`.

- [ ] **Step 4: Run targeted tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_loop -v`

Expected: all loop tests pass.

### Task 3: Report And Readiness

**Files:**
- Create: `experiments/run_edge_soc_cut_loop.py`
- Create: `results/validation/edge_soc_cut_loop.md`
- Modify: `src/pst_decomp/readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add script**

Create `experiments/run_edge_soc_cut_loop.py` to build the case54 loop probe and write `results/validation/edge_soc_cut_loop.md`.

- [ ] **Step 2: Add readiness row**

Add `Sampled Edge-SOC cut loop closure` as `partial`, blocking, with evidence file `results/validation/edge_soc_cut_loop.md`.

- [ ] **Step 3: Add project log note**

Record that finite sampled points are closed by generated cuts, while solver integration and lower-bound proof remain open.

- [ ] **Step 4: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_edge_soc_cut_loop.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

Expected: both scripts write their reports, and readiness remains `not_ready_for_trans_submission`.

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
git add docs/superpowers/plans/2026-07-07-edge-soc-cut-loop.md src/pst_decomp/edge_soc_loop.py src/pst_decomp/__init__.py tests/test_edge_soc_loop.py experiments/run_edge_soc_cut_loop.py results/validation/edge_soc_cut_loop.md src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add sampled edge soc cut loop"
```
