# BIM SOCP Lower Bound Audit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a 54-node audit proving the fixed-tap BIM/SOCP voltage-square objective is a numerical lower bound against the near-AC lifted voltage-square objective.

**Architecture:** Keep the claim narrow: this is not a complete OPF lower-bound proof. For each smoke tap, solve the existing near-AC fixed-tap power flow, compute `sum((|V|^2 - 1)^2)`, solve the existing BIM/SOCP fixed-tap subproblem, and verify the SOCP objective does not exceed the AC lifted objective beyond tolerance. Aggregate fixed-tap gaps and the best finite master lower-bound relation with tap penalty.

**Tech Stack:** Python `unittest`, existing near-AC solver in `case54_ac`, CVXPY/Clarabel through `bim_socp_feasibility`, Markdown validation reports.

---

### Task 1: Plan Checkpoint

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-bim-socp-lower-bound-audit.md`

- [ ] **Step 1: Save this plan**

Use `apply_patch` to add this file.

- [ ] **Step 2: Commit the plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-bim-socp-lower-bound-audit.md
git commit -m "docs: plan bim socp lower bound audit"
```

Expected: commit succeeds on branch `feat/pst-siting-sizing`.

### Task 2: TDD Red

**Files:**
- Create: `tests/test_bim_socp_lower_bound.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.bim_socp_lower_bound import (
    render_bim_socp_lower_bound_report,
    run_case54_bim_socp_lower_bound_audit,
)


class BIMSOCPLowerBoundTests(unittest.TestCase):
    def test_case54_socp_voltage_objective_bounds_ac_lifted_objective(self):
        result = run_case54_bim_socp_lower_bound_audit(Path("data/54_nodes"))

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.tap_count, 5)
        self.assertEqual(result.pass_count, result.tap_count)
        self.assertGreaterEqual(result.min_fixed_tap_gap, -1e-7)
        self.assertLessEqual(result.best_socp_master_objective, result.best_ac_master_objective + 1e-7)
        self.assertTrue(all(row.socp_status == "PASS" for row in result.rows))
        self.assertTrue(all(row.ac_status == "converged" for row in result.rows))

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_lower_bound_audit(Path("data/54_nodes"))
        text = render_bim_socp_lower_bound_report(result)

        self.assertIn("case54_bim_socp_voltage_lower_bound", text)
        self.assertIn("not a full OPF lower-bound or MISOCP proof", text)
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_lower_bound -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.bim_socp_lower_bound'`.

### Task 3: Implement Audit

**Files:**
- Create: `src/pst_decomp/bim_socp_lower_bound.py`
- Create: `experiments/run_bim_socp_lower_bound.py`
- Create: `results/validation/bim_socp_lower_bound.md`
- Modify: `src/pst_decomp/readiness_registry_core.py`
- Modify: `tests/test_readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Add lower-bound module**

Define frozen row/result dataclasses. For each tap in `Case54ACConfig.smoke().tap_values`, compute AC lifted voltage-square objective from `solve_case54_fixed_tap`, solve the BIM/SOCP fixed-tap subproblem, and store `fixed_tap_gap = ac_voltage_objective - socp_objective`.

- [ ] **Step 2: Add master-bound aggregation**

Compute `best_socp_master_objective = min(socp_objective + tap_penalty * abs(tap))` and `best_ac_master_objective = min(ac_voltage_objective + tap_penalty * abs(tap))`. PASS requires every tap converged/solved, all fixed-tap gaps are at least `-tolerance`, and the best SOCP master objective is no greater than the best AC master objective plus tolerance.

- [ ] **Step 3: Add runner and report**

Create `experiments/run_bim_socp_lower_bound.py` writing `results/validation/bim_socp_lower_bound.md`. The report must include scope `case54_bim_socp_voltage_lower_bound` and limitation `not a full OPF lower-bound or MISOCP proof`.

- [ ] **Step 4: Update readiness and project log**

Add `BIM/SOCP voltage objective lower-bound audit` to the core registry and test registry coverage. Log that this closes a narrow convex-surrogate lower-bound check while full OPF/MISOCP proof remains open.

- [ ] **Step 5: Run verification and commit**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_lower_bound tests.test_readiness -v
PYTHONPATH=src .venv/bin/python experiments/run_bim_socp_lower_bound.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
git diff --check
wc -l src/pst_decomp/bim_socp_lower_bound.py tests/test_bim_socp_lower_bound.py experiments/run_bim_socp_lower_bound.py src/pst_decomp/readiness_registry_core.py results/validation/bim_socp_lower_bound.md
```

Expected: tests pass, reports are regenerated, diff check is clean, and touched files stay below 300 lines.

Commit:

```bash
git add src/pst_decomp/bim_socp_lower_bound.py tests/test_bim_socp_lower_bound.py experiments/run_bim_socp_lower_bound.py results/validation/bim_socp_lower_bound.md src/pst_decomp/readiness_registry_core.py tests/test_readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add bim socp lower bound audit"
```
