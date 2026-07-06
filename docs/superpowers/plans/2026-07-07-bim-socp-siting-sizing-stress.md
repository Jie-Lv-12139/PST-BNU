# BIM SOCP Siting Sizing Stress Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a 54-node BIM/SOCP PST site/size/tap load-stress validation that reruns the solver-backed bridge across several load scales.

**Architecture:** Reuse `run_case54_bim_socp_siting_sizing` as the single-scenario bridge and make its load scale explicit. A new stress module will call that bridge for a bounded set of load scales, aggregate pass counts and residual maxima, render a validation report, and register the evidence without claiming broad external-case MISOCP proof.

**Tech Stack:** Python `unittest`, CVXPY/Clarabel through `bim_socp_feasibility`, existing `pst_siting` finite candidate helpers, Markdown validation reports.

---

### Task 1: Plan Checkpoint

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-bim-socp-siting-sizing-stress.md`

- [ ] **Step 1: Save this plan**

Use `apply_patch` to add this file.

- [ ] **Step 2: Commit the plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-bim-socp-siting-sizing-stress.md
git commit -m "docs: plan bim socp siting sizing stress"
```

Expected: commit succeeds on branch `feat/pst-siting-sizing`.

### Task 2: TDD Red

**Files:**
- Create: `tests/test_bim_socp_siting_sizing_stress.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.bim_socp_siting_sizing_stress import (
    render_bim_socp_siting_sizing_stress_report,
    run_case54_bim_socp_siting_sizing_stress,
)


class BIMSOCPSitingSizingStressTests(unittest.TestCase):
    def test_stress_sweep_aligns_solver_bridge_across_load_scales(self):
        result = run_case54_bim_socp_siting_sizing_stress(
            Path("data/54_nodes"),
            site_limit=2,
            load_scales=(0.04, 0.05, 0.06),
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.scenario_count, 3)
        self.assertEqual(result.pass_count, result.scenario_count)
        self.assertTrue(all(row.best_site == row.near_ac_best_site for row in result.rows))
        self.assertTrue(all(row.best_size_name == row.near_ac_best_size_name for row in result.rows))
        self.assertTrue(all(row.best_tap == row.near_ac_best_tap for row in result.rows))
        self.assertLessEqual(result.max_power_balance_residual, 1e-8)
        self.assertLessEqual(result.max_soc_violation, 1e-8)

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_siting_sizing_stress(
            Path("data/54_nodes"),
            site_limit=2,
            load_scales=(0.05,),
        )
        text = render_bim_socp_siting_sizing_stress_report(result)

        self.assertIn("case54_bim_socp_siting_sizing_load_stress", text)
        self.assertIn("not a broad external-case MISOCP benchmark", text)
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_siting_sizing_stress -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.bim_socp_siting_sizing_stress'`.

### Task 3: Implement Stress Bridge

**Files:**
- Modify: `src/pst_decomp/bim_socp_siting_sizing.py`
- Create: `src/pst_decomp/bim_socp_siting_sizing_stress.py`
- Create: `experiments/run_bim_socp_siting_sizing_stress.py`
- Create: `results/validation/bim_socp_siting_sizing_stress.md`
- Modify: `src/pst_decomp/readiness_registry_core.py`
- Modify: `tests/test_readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Expose load scale on the bridge**

Change `run_case54_bim_socp_siting_sizing(..., load_scale=0.05)` and pass that value both to `optimize_siting_sizing` and `_candidate_config` through `_candidate`.

- [ ] **Step 2: Add stress module**

Create immutable row/result dataclasses. For each load scale, call `run_case54_bim_socp_siting_sizing`, copy selected site/size/tap and near-AC comparison fields, and aggregate `scenario_count`, `pass_count`, `max_power_balance_residual`, and `max_soc_violation`.

- [ ] **Step 3: Add runner and report**

Create `experiments/run_bim_socp_siting_sizing_stress.py` writing `results/validation/bim_socp_siting_sizing_stress.md`. The report must include scope `case54_bim_socp_siting_sizing_load_stress` and limitation `not a broad external-case MISOCP benchmark`.

- [ ] **Step 4: Update readiness and project log**

Add `BIM/SOCP siting-sizing load stress sweep` to the core registry and to the registry test. Add one project-log bullet stating that this reruns the solver-backed bridge across load scales while broad external-case evidence remains open.

- [ ] **Step 5: Run verification and commit**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_siting_sizing_stress tests.test_bim_socp_siting_sizing tests.test_readiness -v
PYTHONPATH=src .venv/bin/python experiments/run_bim_socp_siting_sizing_stress.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
git diff --check
wc -l src/pst_decomp/bim_socp_siting_sizing.py src/pst_decomp/bim_socp_siting_sizing_stress.py tests/test_bim_socp_siting_sizing_stress.py experiments/run_bim_socp_siting_sizing_stress.py src/pst_decomp/readiness_registry_core.py
```

Expected: tests pass, reports are regenerated, diff check is clean, and touched files stay below 300 lines.

Commit:

```bash
git add src/pst_decomp/bim_socp_siting_sizing.py src/pst_decomp/bim_socp_siting_sizing_stress.py tests/test_bim_socp_siting_sizing_stress.py experiments/run_bim_socp_siting_sizing_stress.py results/validation/bim_socp_siting_sizing_stress.md src/pst_decomp/readiness_registry_core.py tests/test_readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add bim socp siting sizing stress"
```
