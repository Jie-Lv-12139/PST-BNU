# Case54 Load Stress Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a 54-node near-AC PST tap optimization stress sweep across load scales.

**Architecture:** Create `src/pst_decomp/case54_stress.py` instead of extending `case54_ac.py` or `__init__.py`, both of which are near the 300-line limit. The module runs `optimize_case54_tap` with `Case54ACConfig.smoke(load_scale=...)`, records convergence, best tap, residual, voltage limits, objective, and renders a scoped numerical report.

**Tech Stack:** Python standard library, `unittest`, existing case54 loader and near-AC tap optimizer.

---

### Task 1: Red Tests For Load Stress Sweep

**Files:**
- Create: `tests/test_case54_stress.py`

- [ ] **Step 1: Write failing tests**

```python
import unittest
from pathlib import Path

from pst_decomp.case54 import load_case54
from pst_decomp.case54_stress import (
    render_case54_load_stress_report,
    run_case54_load_stress_sweep,
)


class Case54LoadStressTests(unittest.TestCase):
    def test_load_stress_sweep_optimizes_each_scale(self):
        case = load_case54(Path("data/54_nodes"))

        report = run_case54_load_stress_sweep(case, load_scales=(0.03, 0.05))

        self.assertEqual(report.status, "PASS")
        self.assertEqual(report.scale_count, 2)
        self.assertEqual(report.optimal_count, 2)
        self.assertTrue(all(row.best_tap is not None for row in report.rows))
        self.assertTrue(all(row.converged_count > 0 for row in report.rows))

    def test_load_stress_report_names_near_ac_scope(self):
        case = load_case54(Path("data/54_nodes"))
        report = run_case54_load_stress_sweep(case, load_scales=(0.03, 0.05))
        text = render_case54_load_stress_report(report)

        self.assertIn("near_ac_load_stress", text)
        self.assertIn("not an external-case benchmark", text)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_case54_stress -v`

Expected: fails because `pst_decomp.case54_stress` is not importable.

### Task 2: Minimal Stress Sweep Implementation

**Files:**
- Create: `src/pst_decomp/case54_stress.py`

- [ ] **Step 1: Implement data classes and sweep**

Implement:
- `Case54LoadStressRow`
- `Case54LoadStressReport`
- `run_case54_load_stress_sweep(case, load_scales=(0.03, 0.05, 0.07))`

For each load scale, call `optimize_case54_tap(case, Case54ACConfig.smoke(load_scale=scale))`.

- [ ] **Step 2: Implement report renderer**

Render a Markdown report with material passport scope `near_ac_load_stress`, rows by load scale, and limitation `not an external-case benchmark`.

- [ ] **Step 3: Run targeted tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_case54_stress -v`

Expected: all stress tests pass.

### Task 3: Report And Readiness

**Files:**
- Create: `experiments/run_case54_load_stress.py`
- Create: `results/validation/case54_load_stress.md`
- Modify: `src/pst_decomp/readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add script**

Create a script that writes `results/validation/case54_load_stress.md`.

- [ ] **Step 2: Add readiness row**

Add `54-node near-AC load stress sweep` as `partial`, blocking, evidence file `results/validation/case54_load_stress.md`.

- [ ] **Step 3: Add project log note**

Record that near-AC tap optimization is stress-tested across load scales while broader external cases remain open.

- [ ] **Step 4: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_case54_load_stress.py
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
git add docs/superpowers/plans/2026-07-07-case54-load-stress.md src/pst_decomp/case54_stress.py tests/test_case54_stress.py experiments/run_case54_load_stress.py results/validation/case54_load_stress.md src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add case54 load stress evidence"
```
