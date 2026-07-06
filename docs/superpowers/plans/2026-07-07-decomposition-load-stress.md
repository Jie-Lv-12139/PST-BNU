# Decomposition Load Stress Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Verify that the finite PST site/size/tap decomposition trace matches exhaustive enumeration across multiple 54-node load scales.

**Architecture:** Extend `run_finite_decomposition_benchmark` with a backward-compatible `load_scale` keyword that is passed to both singleton subproblem solves and exhaustive enumeration. Add a separate `decomposition_stress.py` module to rerun the decomposition benchmark for each load scale and render a compact numerical evidence report.

**Tech Stack:** Python standard library, `unittest`, existing 54-node loader, PST siting/sizing optimizer, and finite decomposition benchmark.

---

## File Structure

- Modify `src/pst_decomp/decomposition_benchmark.py`: add optional `load_scale` to `_singleton_result` and `run_finite_decomposition_benchmark`.
- Create `src/pst_decomp/decomposition_stress.py`: dataclasses, load-scale sweep runner, Markdown report renderer.
- Create `tests/test_decomposition_stress.py`: RED/GREEN tests for load-scale decomposition matching exhaustive enumeration.
- Create `experiments/run_decomposition_stress.py`: generated report entry point.
- Create `results/validation/decomposition_stress.md`: generated evidence report.
- Modify `src/pst_decomp/readiness.py`: add a scoped readiness row while keeping the final verdict unchanged.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: record the new decomposition stress evidence.

### Task 1: Plan Commit

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-decomposition-load-stress.md`

- [ ] **Step 1: Save this plan**

Save the plan with `apply_patch`.

- [ ] **Step 2: Commit the plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-decomposition-load-stress.md
git commit -m "docs: plan decomposition load stress"
```

Expected: local commit succeeds on `feat/pst-siting-sizing`; no remote push.

### Task 2: RED Tests

**Files:**
- Create: `tests/test_decomposition_stress.py`

- [ ] **Step 1: Write the failing tests**

```python
import unittest
from pathlib import Path

from pst_decomp.case54 import load_case54
from pst_decomp.decomposition_benchmark import run_finite_decomposition_benchmark
from pst_decomp.decomposition_stress import (
    render_decomposition_stress_report,
    run_decomposition_load_stress_sweep,
)
from pst_decomp.pst_siting import PSTSizeOption


DATA_DIR = Path("data/54_nodes")


class DecompositionLoadStressTests(unittest.TestCase):
    def test_decomposition_accepts_load_scale(self):
        case = load_case54(DATA_DIR)
        sites = ((51, 1), (52, 11))
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0, 1.0),)

        low = run_finite_decomposition_benchmark(
            case, sites, sizes, load_scale=0.03
        )
        high = run_finite_decomposition_benchmark(
            case, sites, sizes, load_scale=0.07
        )

        self.assertEqual(low.status, "optimal")
        self.assertEqual(high.status, "optimal")
        self.assertNotEqual(low.best_objective, high.best_objective)

    def test_stress_sweep_matches_exhaustive_each_scale(self):
        case = load_case54(DATA_DIR)
        sites = ((51, 1), (52, 11))
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0, 1.0),)

        report = run_decomposition_load_stress_sweep(
            case, sites=sites, sizes=sizes, load_scales=(0.03, 0.05)
        )

        self.assertEqual(report.status, "PASS")
        self.assertEqual(report.scale_count, 2)
        self.assertEqual(report.optimal_count, 2)
        self.assertTrue(all(row.optimality_gap <= 1e-9 for row in report.rows))
        self.assertTrue(all(row.iterations == row.candidate_count for row in report.rows))

    def test_report_names_decomposition_stress_scope(self):
        case = load_case54(DATA_DIR)
        sites = ((51, 1),)
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0, 1.0),)
        report = run_decomposition_load_stress_sweep(
            case, sites=sites, sizes=sizes, load_scales=(0.03,)
        )
        text = render_decomposition_stress_report(report)

        self.assertIn("decomposition_load_stress", text)
        self.assertIn("not a solver-backed conic lower-bound proof", text)
```

- [ ] **Step 2: Run test to verify RED**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_decomposition_stress -v
```

Expected: fails because `pst_decomp.decomposition_stress` is not importable, or because `run_finite_decomposition_benchmark` does not accept `load_scale`.

### Task 3: Minimal Implementation

**Files:**
- Modify: `src/pst_decomp/decomposition_benchmark.py`
- Create: `src/pst_decomp/decomposition_stress.py`

- [ ] **Step 1: Add load-scale support**

Add keyword-only `load_scale: float = 0.05` to `run_finite_decomposition_benchmark`. Pass it to `_singleton_result`, and pass it to `optimize_siting_sizing` for the exhaustive oracle.

- [ ] **Step 2: Add stress dataclasses and sweep**

Implement rows containing load scale, status, candidate count, iterations, best site, best size, best tap, best objective, exhaustive objective, and optimality gap. `run_decomposition_load_stress_sweep` calls `run_finite_decomposition_benchmark` once per load scale.

- [ ] **Step 3: Add report renderer**

Render a Markdown report with material passport scope `decomposition_load_stress`, PASS status when every scale is optimal with zero gap, and the limitation `not a solver-backed conic lower-bound proof`.

- [ ] **Step 4: Verify GREEN**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_decomposition_stress tests.test_decomposition_benchmark -v
```

Expected: all targeted tests pass.

### Task 4: Report And Readiness

**Files:**
- Create: `experiments/run_decomposition_stress.py`
- Create: `results/validation/decomposition_stress.md`
- Modify: `src/pst_decomp/readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Add report script**

The script should load `data/54_nodes`, run the default decomposition load stress sweep, and write `results/validation/decomposition_stress.md`.

- [ ] **Step 2: Add readiness row**

Add `Decomposition load stress sweep` as `partial`, blocking, with evidence `results/validation/decomposition_stress.md`. The final verdict remains `not_ready_for_trans_submission`.

- [ ] **Step 3: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_decomposition_stress.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

Expected: both reports are written.

### Task 5: Verification And Commit

**Files:**
- All files changed above

- [ ] **Step 1: Run full tests**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py'
```

Expected: all tests pass.

- [ ] **Step 2: Run hygiene checks**

Run:

```bash
wc -l src/pst_decomp/decomposition_benchmark.py src/pst_decomp/decomposition_stress.py tests/test_decomposition_stress.py experiments/run_decomposition_stress.py results/validation/decomposition_stress.md src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md
git diff --check
rg -n "TO""DO|FIX""ME|SEC""RET|API""_KEY|PASS""WORD|TO""KEN" src tests experiments docs results .gitignore
```

Expected: line counts stay below 300; whitespace check exits 0; the scan has no output.

- [ ] **Step 3: Commit**

Run:

```bash
git add src/pst_decomp/decomposition_benchmark.py src/pst_decomp/decomposition_stress.py tests/test_decomposition_stress.py experiments/run_decomposition_stress.py results/validation/decomposition_stress.md src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add decomposition load stress evidence"
```

Expected: local commit succeeds; `my_python_project/` remains untracked and unstaged.
