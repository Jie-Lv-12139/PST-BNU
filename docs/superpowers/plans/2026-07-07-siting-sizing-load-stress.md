# Siting Sizing Load Stress Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a load-scale stress sweep for the 54-node PST site/size/tap optimizer.

**Architecture:** Keep the existing finite master in `pst_siting.py`, but add a backward-compatible `load_scale` parameter so the same site/size/tap enumeration can be rerun under different demand levels. Create a separate `pst_siting_stress.py` module to aggregate per-scale optimizer results and render a scoped report, rather than growing existing files near the 300-line limit.

**Tech Stack:** Python standard library, `unittest`, existing 54-node loader and near-AC PST siting/sizing API.

---

## File Structure

- Modify `src/pst_decomp/pst_siting.py`: add optional `load_scale` to `_candidate_config`, `enumerate_siting_sizing`, and `optimize_siting_sizing`.
- Create `src/pst_decomp/pst_siting_stress.py`: dataclasses, sweep runner, stability summary, Markdown renderer.
- Create `tests/test_pst_siting_stress.py`: RED/GREEN tests for load-scale reruns and report scope.
- Create `experiments/run_pst_siting_stress.py`: generated report entry point.
- Create `results/validation/pst_siting_stress.md`: generated numerical evidence.
- Modify `src/pst_decomp/readiness.py`: add scoped readiness row without changing the final verdict.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: record the new stress evidence.

### Task 1: Plan Commit

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-siting-sizing-load-stress.md`

- [ ] **Step 1: Save this plan**

Save the plan with `apply_patch`.

- [ ] **Step 2: Commit the plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-siting-sizing-load-stress.md
git commit -m "docs: plan siting sizing load stress"
```

Expected: local commit succeeds on `feat/pst-siting-sizing`; no remote push.

### Task 2: RED Tests

**Files:**
- Create: `tests/test_pst_siting_stress.py`

- [ ] **Step 1: Write the failing tests**

```python
import unittest
from pathlib import Path

from pst_decomp.case54 import load_case54
from pst_decomp.pst_siting import PSTSizeOption, optimize_siting_sizing
from pst_decomp.pst_siting_stress import (
    render_siting_sizing_stress_report,
    run_siting_sizing_stress_sweep,
)


class PSTSitingSizingStressTests(unittest.TestCase):
    def test_optimizer_accepts_load_scale_for_same_master_domain(self):
        case = load_case54(Path("data/54_nodes"))
        sites = ((51, 1),)
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0, 1.0),)

        low = optimize_siting_sizing(case, sites, sizes, load_scale=0.03)
        high = optimize_siting_sizing(case, sites, sizes, load_scale=0.07)

        self.assertEqual(low.status, "optimal")
        self.assertEqual(high.status, "optimal")
        self.assertNotEqual(low.objective, high.objective)

    def test_sweep_reruns_site_size_tap_optimizer_per_load_scale(self):
        case = load_case54(Path("data/54_nodes"))
        sites = ((51, 1), (52, 11))
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0, 1.0),)

        report = run_siting_sizing_stress_sweep(
            case, sites=sites, sizes=sizes, load_scales=(0.03, 0.05)
        )

        self.assertEqual(report.status, "PASS")
        self.assertEqual(report.scale_count, 2)
        self.assertEqual(report.optimal_count, 2)
        self.assertTrue(all(row.best_site is not None for row in report.rows))
        self.assertTrue(all(row.candidate_count == 2 for row in report.rows))

    def test_report_names_closed_loop_scope_and_limitation(self):
        case = load_case54(Path("data/54_nodes"))
        sites = ((51, 1),)
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0, 1.0),)
        report = run_siting_sizing_stress_sweep(
            case, sites=sites, sizes=sizes, load_scales=(0.03,)
        )
        text = render_siting_sizing_stress_report(report)

        self.assertIn("siting_sizing_load_stress", text)
        self.assertIn("not a proof of global AC optimality", text)
```

- [ ] **Step 2: Run test to verify RED**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_pst_siting_stress -v
```

Expected: fails because `pst_decomp.pst_siting_stress` is not importable, or because `optimize_siting_sizing` does not accept `load_scale`.

### Task 3: Minimal Implementation

**Files:**
- Modify: `src/pst_decomp/pst_siting.py`
- Create: `src/pst_decomp/pst_siting_stress.py`

- [ ] **Step 1: Add load-scale support**

Change `_candidate_config(site, size)` to `_candidate_config(site, size, load_scale)` and call `Case54ACConfig.smoke(tap_values=size.tap_values, load_scale=load_scale)`.

Add keyword-only `load_scale: float = 0.05` to `enumerate_siting_sizing` and `optimize_siting_sizing`, passing it through to `_candidate_config`.

- [ ] **Step 2: Add stress dataclasses and sweep**

Implement immutable rows with load scale, status, best site, best size, best tap, objective, candidate count, converged count, capacity violation count, minimum capacity margin, and maximum residual.

`run_siting_sizing_stress_sweep` should call `optimize_siting_sizing` once per load scale using the same finite master domain.

- [ ] **Step 3: Add report renderer**

Render a Markdown report with material passport scope `siting_sizing_load_stress`, PASS status when every scale is optimal, a stability summary, and the limitation `not a proof of global AC optimality`.

- [ ] **Step 4: Verify GREEN**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_pst_siting_stress tests.test_pst_siting -v
```

Expected: all targeted tests pass.

### Task 4: Report And Readiness

**Files:**
- Create: `experiments/run_pst_siting_stress.py`
- Create: `results/validation/pst_siting_stress.md`
- Modify: `src/pst_decomp/readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Add report script**

The script should load `data/54_nodes`, run the default stress sweep, and write `results/validation/pst_siting_stress.md`.

- [ ] **Step 2: Add readiness row**

Add `PST siting/sizing load stress sweep` as `partial`, blocking, with evidence `results/validation/pst_siting_stress.md`. The final verdict remains `not_ready_for_trans_submission`.

- [ ] **Step 3: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_pst_siting_stress.py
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
wc -l src/pst_decomp/pst_siting.py src/pst_decomp/pst_siting_stress.py tests/test_pst_siting_stress.py experiments/run_pst_siting_stress.py results/validation/pst_siting_stress.md src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md
git diff --check
rg -n "TO""DO|FIX""ME|SEC""RET|API""_KEY|PASS""WORD|TO""KEN" src tests experiments docs results .gitignore
```

Expected: line counts stay below 300; whitespace check exits 0; the scan has no output.

- [ ] **Step 3: Commit**

Run:

```bash
git add src/pst_decomp/pst_siting.py src/pst_decomp/pst_siting_stress.py tests/test_pst_siting_stress.py experiments/run_pst_siting_stress.py results/validation/pst_siting_stress.md src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add siting sizing load stress evidence"
```

Expected: local commit succeeds; `my_python_project/` remains untracked and unstaged.
