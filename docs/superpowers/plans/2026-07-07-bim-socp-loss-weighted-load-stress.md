# BIM SOCP Loss Weighted Load Stress Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Verify that the loss-weighted BIM/SOCP finite master loop keeps pruning and optimality closure across 54-node load-scale stress scenarios.

**Architecture:** Keep the single-scenario loss-weighted loop intact and add explicit numerical tolerances for stress runs. A stress module will call the loop for load scales `(0.04, 0.05, 0.06)` with `site_limit=6`, aggregate pruning, lower-bound validity, optimality gaps, and residual maxima, then render a report that names the numerical stress tolerance.

**Tech Stack:** Python dataclasses/pathlib, existing CVXPY/Clarabel loss-weighted SOCP module, existing 54-node PST candidate utilities, `unittest`, Markdown validation reports.

---

### Task 1: Load Stress Test

**Files:**
- Create: `tests/test_bim_socp_loss_weighted_load_stress.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.bim_socp_loss_weighted_load_stress import (
    render_bim_socp_loss_weighted_load_stress_report,
    run_case54_bim_socp_loss_weighted_load_stress,
)


class BIMSOCPLossWeightedLoadStressTests(unittest.TestCase):
    def test_loss_weighted_pruning_survives_load_stress(self):
        result = run_case54_bim_socp_loss_weighted_load_stress(
            Path("data/54_nodes"),
            load_scales=(0.04, 0.05, 0.06),
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.scenario_count, 3)
        self.assertEqual(result.pass_count, result.scenario_count)
        self.assertEqual(result.total_candidate_count, 144)
        self.assertEqual(result.total_evaluated_count, 72)
        self.assertEqual(result.total_pruned_count, 72)
        self.assertEqual(result.max_optimality_gap, 0.0)
        self.assertEqual(result.total_lower_bound_violation_count, 0)
        self.assertLessEqual(result.max_power_balance_residual, 2e-6)
        self.assertEqual(result.max_soc_violation, 0.0)
        self.assertTrue(all(row.pruned_count >= 20 for row in result.rows))

    def test_report_names_scope_and_numerical_tolerance(self):
        result = run_case54_bim_socp_loss_weighted_load_stress(
            Path("data/54_nodes"),
            load_scales=(0.05,),
        )
        text = render_bim_socp_loss_weighted_load_stress_report(result)

        self.assertIn("case54_bim_socp_loss_weighted_load_stress", text)
        self.assertIn("loss-weighted pruning survives load stress", text)
        self.assertIn("numerical stress tolerance", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_loss_weighted_load_stress -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.bim_socp_loss_weighted_load_stress'`.

### Task 2: Add Stress Tolerance Parameters

**Files:**
- Modify: `src/pst_decomp/bim_socp_loss_weighted_socp.py`
- Modify: `src/pst_decomp/bim_socp_loss_weighted_master_loop.py`

- [ ] **Step 1: Add residual tolerance parameters**

Add `balance_tolerance: float = 1e-8` and `soc_tolerance: float = 1e-8` to `solve_loss_weighted_socp` and use those values in its PASS gate.

- [ ] **Step 2: Thread tolerances through the loop**

Add the same keyword arguments to `run_case54_bim_socp_loss_weighted_master_loop`, pass them into `_row`, pass them into `solve_loss_weighted_socp`, and use them in the aggregate PASS gate. Keep defaults at `1e-8` so existing single-point evidence remains unchanged.

### Task 3: Stress Module And Report

**Files:**
- Create: `src/pst_decomp/bim_socp_loss_weighted_load_stress.py`

- [ ] **Step 1: Implement dataclasses**

Create `BIMSOCPLossWeightedLoadStressRow` with fields for load scale, status, candidate/evaluated/pruned counts, best site/size/tap, optimality gap, lower-bound violations, and residuals.

Create `BIMSOCPLossWeightedLoadStressResult` with aggregate counts and maxima.

- [ ] **Step 2: Implement runner function**

Implement `run_case54_bim_socp_loss_weighted_load_stress(data_dir, load_scales=(0.04, 0.05, 0.06), site_limit=6, loss_scale=0.1, balance_tolerance=2e-6, soc_tolerance=1e-8)`. PASS requires every scenario PASS, no lower-bound violations, positive pruning in every scenario, and residual maxima within tolerances.

- [ ] **Step 3: Implement report renderer**

Render scope `case54_bim_socp_loss_weighted_load_stress`, phrase `loss-weighted pruning survives load stress`, and phrase `numerical stress tolerance`.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_loss_weighted_load_stress -v`

Expected: PASS.

### Task 4: Runner, Readiness, And Docs

**Files:**
- Create: `experiments/run_bim_socp_loss_weighted_load_stress.py`
- Modify: `src/pst_decomp/readiness_registry_core.py`
- Modify: `tests/test_readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add runner**

Create a runner that writes `results/validation/bim_socp_loss_weighted_load_stress.md`.

- [ ] **Step 2: Register evidence**

Add `BIM/SOCP loss-weighted load stress sweep` pointing to the new report, and add the same requirement to `tests/test_readiness.py`.

- [ ] **Step 3: Update project log**

Add one bullet stating that the loss-weighted lower bound keeps pruning under load stress, with explicit numerical stress tolerance.

- [ ] **Step 4: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_bim_socp_loss_weighted_load_stress.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

Expected: both commands write reports.

### Task 5: Verification And Commit

**Files:**
- All files above

- [ ] **Step 1: Focused tests**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_loss_weighted_load_stress tests.test_bim_socp_loss_weighted_master_loop tests.test_readiness -v
```

Expected: PASS.

- [ ] **Step 2: Static checks**

Run:

```bash
git diff --check
wc -l src/pst_decomp/bim_socp_loss_weighted_load_stress.py tests/test_bim_socp_loss_weighted_load_stress.py experiments/run_bim_socp_loss_weighted_load_stress.py
```

Expected: no whitespace errors; each new source/test/runner file is under 300 lines.

- [ ] **Step 3: Full tests**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
```

Expected: PASS.

- [ ] **Step 4: Commit**

```bash
git add docs/superpowers/plans/2026-07-07-bim-socp-loss-weighted-load-stress.md
git commit -m "docs: plan bim socp loss weighted load stress"
git add src/pst_decomp/bim_socp_loss_weighted_load_stress.py tests/test_bim_socp_loss_weighted_load_stress.py experiments/run_bim_socp_loss_weighted_load_stress.py results/validation/bim_socp_loss_weighted_load_stress.md src/pst_decomp/bim_socp_loss_weighted_socp.py src/pst_decomp/bim_socp_loss_weighted_master_loop.py src/pst_decomp/readiness_registry_core.py tests/test_readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add bim socp loss weighted load stress"
```

---

## Self-Review

- Spec coverage: The plan adds load-stress evidence for the loss-weighted pruning improvement, including explicit numerical residual tolerances and readiness registration.
- Placeholder scan: No placeholders, TODOs, or vague implementation steps remain.
- Type consistency: Module names, function names, report path, and readiness requirement names match across tasks.
