# BIM SOCP Siting Sizing Lower Bound Stress Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a load-stress sweep showing the 54-node PST site/size/tap BIM/SOCP lower-bound relation survives multiple load scales.

**Architecture:** Reuse `run_case54_bim_socp_siting_sizing_lower_bound` as the single-scenario audit. A new stress module will run it for `(0.04, 0.05, 0.06)`, aggregate scenario pass counts, minimum candidate gap, residual maxima, and best finite-master objective pairs, then render a scoped validation report without claiming broad MISOCP proof.

**Tech Stack:** Python `unittest`, existing BIM/SOCP siting-sizing lower-bound audit, CVXPY/Clarabel through the existing subproblem, Markdown validation reports.

---

### Task 1: Plan Checkpoint

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-bim-socp-siting-sizing-lower-bound-stress.md`

- [ ] **Step 1: Save this plan**

Use `apply_patch` to add this file.

- [ ] **Step 2: Commit the plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-bim-socp-siting-sizing-lower-bound-stress.md
git commit -m "docs: plan bim socp siting sizing lower bound stress"
```

Expected: commit succeeds on branch `feat/pst-siting-sizing`.

### Task 2: TDD Red

**Files:**
- Create: `tests/test_bim_socp_siting_sizing_lower_bound_stress.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.bim_socp_siting_sizing_lower_bound_stress import (
    render_bim_socp_siting_sizing_lower_bound_stress_report,
    run_case54_bim_socp_siting_sizing_lower_bound_stress,
)


class BIMSOCPSitingSizingLowerBoundStressTests(unittest.TestCase):
    def test_lower_bound_relation_survives_load_stress(self):
        result = run_case54_bim_socp_siting_sizing_lower_bound_stress(
            Path("data/54_nodes"),
            site_limit=2,
            load_scales=(0.04, 0.05, 0.06),
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.scenario_count, 3)
        self.assertEqual(result.pass_count, result.scenario_count)
        self.assertGreaterEqual(result.min_candidate_gap, -1e-7)
        self.assertTrue(
            all(
                row.best_socp_master_objective
                <= row.best_ac_master_objective + 1e-7
                for row in result.rows
            )
        )
        self.assertLessEqual(result.max_power_balance_residual, 1e-8)
        self.assertLessEqual(result.max_soc_violation, 1e-8)

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_siting_sizing_lower_bound_stress(
            Path("data/54_nodes"),
            site_limit=2,
            load_scales=(0.05,),
        )
        text = render_bim_socp_siting_sizing_lower_bound_stress_report(result)

        self.assertIn("case54_bim_socp_siting_sizing_lower_bound_stress", text)
        self.assertIn("not a broad external-case siting/sizing MISOCP proof", text)
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_siting_sizing_lower_bound_stress -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.bim_socp_siting_sizing_lower_bound_stress'`.

### Task 3: Implement Stress Audit

**Files:**
- Create: `src/pst_decomp/bim_socp_siting_sizing_lower_bound_stress.py`
- Create: `experiments/run_bim_socp_siting_sizing_lower_bound_stress.py`
- Create: `results/validation/bim_socp_siting_sizing_lower_bound_stress.md`
- Modify: `src/pst_decomp/readiness_registry_core.py`
- Modify: `tests/test_readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Add stress module**

Define frozen row/result dataclasses. For each load scale, call `run_case54_bim_socp_siting_sizing_lower_bound`, copy status, candidate count, pass count, minimum gap, best AC/SOCP master objectives, and residual maxima.

- [ ] **Step 2: Aggregate stress result**

PASS requires every scenario PASS, `min_candidate_gap >= -tolerance`, and residual/SOC maxima within tolerance. Keep the default load scales `(0.04, 0.05, 0.06)` so runtime stays bounded.

- [ ] **Step 3: Add runner and report**

Create `experiments/run_bim_socp_siting_sizing_lower_bound_stress.py` writing `results/validation/bim_socp_siting_sizing_lower_bound_stress.md`. The report must include scope `case54_bim_socp_siting_sizing_lower_bound_stress` and limitation `not a broad external-case siting/sizing MISOCP proof`.

- [ ] **Step 4: Update readiness and project log**

Add `BIM/SOCP siting-sizing lower-bound load stress sweep` to the core registry and readiness test. Add a project-log bullet stating that the lower-bound relation is now stress-tested across load scales.

- [ ] **Step 5: Run verification and commit**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_siting_sizing_lower_bound_stress tests.test_readiness -v
PYTHONPATH=src .venv/bin/python experiments/run_bim_socp_siting_sizing_lower_bound_stress.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
git diff --check
wc -l src/pst_decomp/bim_socp_siting_sizing_lower_bound_stress.py tests/test_bim_socp_siting_sizing_lower_bound_stress.py experiments/run_bim_socp_siting_sizing_lower_bound_stress.py src/pst_decomp/readiness_registry_core.py results/validation/bim_socp_siting_sizing_lower_bound_stress.md
```

Expected: tests pass, reports are regenerated, diff check is clean, and touched files stay below 300 lines.

Commit:

```bash
git add src/pst_decomp/bim_socp_siting_sizing_lower_bound_stress.py tests/test_bim_socp_siting_sizing_lower_bound_stress.py experiments/run_bim_socp_siting_sizing_lower_bound_stress.py results/validation/bim_socp_siting_sizing_lower_bound_stress.md src/pst_decomp/readiness_registry_core.py tests/test_readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add bim socp siting sizing lower bound stress"
```
