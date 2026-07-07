# BIM SOCP Finite Master Loop Stress Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a load-stress sweep for the BIM/SOCP lower-bound finite master loop on the 54-node PST site/size/tap domain.

**Architecture:** Reuse `run_case54_bim_socp_finite_master_loop` as the single-scenario loop. A stress module will run the loop for load scales `(0.04, 0.05, 0.06)`, aggregate closure status, evaluated/pruned counts, optimality gaps, and initial master gaps, then render a validation report that explicitly records weak-but-valid lower bounds.

**Tech Stack:** Python `unittest`, existing BIM/SOCP finite master loop, Markdown validation reports.

---

### Task 1: Plan Checkpoint

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-bim-socp-finite-master-loop-stress.md`

- [ ] **Step 1: Save this plan**

Use `apply_patch` to add this file.

- [ ] **Step 2: Commit the plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-bim-socp-finite-master-loop-stress.md
git commit -m "docs: plan bim socp finite master loop stress"
```

Expected: commit succeeds on branch `feat/pst-siting-sizing`.

### Task 2: TDD Red

**Files:**
- Create: `tests/test_bim_socp_finite_master_loop_stress.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.bim_socp_finite_master_loop_stress import (
    render_bim_socp_finite_master_loop_stress_report,
    run_case54_bim_socp_finite_master_loop_stress,
)


class BIMSOCFiniteMasterLoopStressTests(unittest.TestCase):
    def test_lower_bound_master_loop_closes_across_load_scales(self):
        result = run_case54_bim_socp_finite_master_loop_stress(
            Path("data/54_nodes"),
            site_limit=2,
            load_scales=(0.04, 0.05, 0.06),
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.scenario_count, 3)
        self.assertEqual(result.pass_count, result.scenario_count)
        self.assertEqual(result.max_optimality_gap, 0.0)
        self.assertTrue(all(row.evaluated_count + row.pruned_count == 16 for row in result.rows))
        self.assertGreater(result.min_initial_master_gap, 0.0)

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_finite_master_loop_stress(
            Path("data/54_nodes"),
            site_limit=2,
            load_scales=(0.05,),
        )
        text = render_bim_socp_finite_master_loop_stress_report(result)

        self.assertIn("case54_bim_socp_lower_bound_master_loop_stress", text)
        self.assertIn("weak lower-bound pruning evidence", text)
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_finite_master_loop_stress -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.bim_socp_finite_master_loop_stress'`.

### Task 3: Implement Stress Loop

**Files:**
- Create: `src/pst_decomp/bim_socp_finite_master_loop_stress.py`
- Create: `experiments/run_bim_socp_finite_master_loop_stress.py`
- Create: `results/validation/bim_socp_finite_master_loop_stress.md`
- Modify: `src/pst_decomp/readiness_registry_core.py`
- Modify: `tests/test_readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Add stress module**

Define frozen row/result dataclasses. For each load scale, call `run_case54_bim_socp_finite_master_loop` and copy status, candidate count, evaluated/pruned counts, best candidate, optimality gap, and initial master gap.

- [ ] **Step 2: Aggregate stress result**

PASS requires every scenario PASS and `max_optimality_gap <= tolerance`. Record `min_initial_master_gap` and total evaluated/pruned counts so weak-pruning behavior is explicit.

- [ ] **Step 3: Add runner and report**

Create `experiments/run_bim_socp_finite_master_loop_stress.py` writing `results/validation/bim_socp_finite_master_loop_stress.md`. The report must include scope `case54_bim_socp_lower_bound_master_loop_stress` and phrase `weak lower-bound pruning evidence`.

- [ ] **Step 4: Update readiness and project log**

Add `BIM/SOCP finite master loop load stress sweep` to the core registry and readiness test. Add a project-log bullet noting that finite closure survives load stress while pruning remains weak.

- [ ] **Step 5: Run verification and commit**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_finite_master_loop_stress tests.test_readiness -v
PYTHONPATH=src .venv/bin/python experiments/run_bim_socp_finite_master_loop_stress.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
git diff --check
wc -l src/pst_decomp/bim_socp_finite_master_loop_stress.py tests/test_bim_socp_finite_master_loop_stress.py experiments/run_bim_socp_finite_master_loop_stress.py src/pst_decomp/readiness_registry_core.py results/validation/bim_socp_finite_master_loop_stress.md
```

Expected: tests pass, reports are regenerated, diff check is clean, and touched files stay below 300 lines.

Commit:

```bash
git add src/pst_decomp/bim_socp_finite_master_loop_stress.py tests/test_bim_socp_finite_master_loop_stress.py experiments/run_bim_socp_finite_master_loop_stress.py results/validation/bim_socp_finite_master_loop_stress.md src/pst_decomp/readiness_registry_core.py tests/test_readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add bim socp finite master loop stress"
```
