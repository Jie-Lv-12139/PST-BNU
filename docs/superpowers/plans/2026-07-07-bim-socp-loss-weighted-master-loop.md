# BIM SOCP Loss Weighted Master Loop Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Strengthen the 54-node BIM/SOCP finite master lower bound enough to demonstrate real pruning on the site/size/tap candidate domain without overclaiming a full AC/MISOCP proof.

**Architecture:** Add a separate loss-weighted lifted surrogate rather than changing existing voltage-square audits. The SOCP subproblem minimizes `sum_squares(v_sq - 1) + loss_scale * branch_loss_expr`, where `branch_loss_expr` is linear in BIM lifted variables; the AC reference uses the same voltage-square plus scaled real-loss surrogate. A finite master loop then orders candidates by the stronger lower bound and prunes when remaining lower bounds cannot beat the incumbent.

**Tech Stack:** Python dataclasses/pathlib, CVXPY with Clarabel, existing 54-node parser and PST siting utilities, `unittest`, Markdown validation reports.

---

### Task 1: Loss-Weighted Loop Test

**Files:**
- Create: `tests/test_bim_socp_loss_weighted_master_loop.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.bim_socp_loss_weighted_master_loop import (
    render_bim_socp_loss_weighted_master_loop_report,
    run_case54_bim_socp_loss_weighted_master_loop,
)


class BIMSOCPLossWeightedMasterLoopTests(unittest.TestCase):
    def test_loss_weighted_lower_bound_prunes_without_changing_best_candidate(self):
        result = run_case54_bim_socp_loss_weighted_master_loop(
            Path("data/54_nodes"),
            site_limit=6,
            loss_scale=0.1,
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.candidate_count, 48)
        self.assertEqual(result.evaluated_count + result.pruned_count, 48)
        self.assertGreaterEqual(result.pruned_count, 20)
        self.assertEqual(result.best_site, (51, 1))
        self.assertEqual(result.best_size_name, "small-angle")
        self.assertEqual(result.best_tap, 0)
        self.assertLessEqual(result.optimality_gap, 1e-7)
        self.assertEqual(result.lower_bound_violation_count, 0)
        self.assertGreater(result.min_candidate_gap, 0.0)
        self.assertLessEqual(result.max_power_balance_residual, 1e-8)
        self.assertLessEqual(result.max_soc_violation, 1e-8)

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_loss_weighted_master_loop(
            Path("data/54_nodes"),
            site_limit=2,
            loss_scale=0.1,
        )
        text = render_bim_socp_loss_weighted_master_loop_report(result)

        self.assertIn("case54_bim_socp_loss_weighted_master_loop", text)
        self.assertIn("loss-weighted lifted surrogate", text)
        self.assertIn("not a full AC or MISOCP proof", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_loss_weighted_master_loop -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.bim_socp_loss_weighted_master_loop'`.

### Task 2: Loss-Weighted SOCP Module

**Files:**
- Create: `src/pst_decomp/bim_socp_loss_weighted_master_loop.py`

- [ ] **Step 1: Implement dataclasses**

Create frozen dataclasses for:

```python
class BIMSOCPLossWeightedRow:
    site: Site
    size_name: str
    tap: int
    ac_status: str
    socp_status: str
    ac_master_objective: float
    socp_master_objective: float
    candidate_gap: float
    max_power_balance_residual: float
    max_soc_violation: float
```

```python
class BIMSOCPLossWeightedTraceRow:
    iteration: int
    site: Site
    size_name: str
    tap: int
    lower_bound: float
    ac_objective: float
    incumbent_objective: float
    cut_type: str
```

```python
class BIMSOCPLossWeightedMasterLoopResult:
    status: str
    loss_scale: float
    candidate_count: int
    evaluated_count: int
    pruned_count: int
    best_site: Site | None
    best_size_name: str | None
    best_tap: int | None
    best_objective: float
    exhaustive_objective: float
    optimality_gap: float
    min_candidate_gap: float
    lower_bound_violation_count: int
    max_power_balance_residual: float
    max_soc_violation: float
    trace: tuple[BIMSOCPLossWeightedTraceRow, ...]
```

- [ ] **Step 2: Implement loss expression and row solver**

Use existing helpers:

```python
from .bim_socp_feasibility import SOLVED_STATUSES, _constraints, _residuals
from .case54_ac import _series_y, _node_order, solve_case54_fixed_tap
from .bim_socp_lower_bound import _ac_voltage_objective
```

For the PST branch, use `c*cos(alpha) + s*sin(alpha)` in the linear loss expression. For non-PST branches, use `c`. The SOCP objective is:

```python
cp.sum_squares(v_sq - 1.0) + loss_scale * cp.sum(branch_loss_terms)
```

The AC master objective is:

```python
_ac_voltage_objective(flow.voltages)
+ loss_scale * max(0.0, flow.real_loss)
+ size.install_cost
+ tap_penalty * abs(tap)
```

- [ ] **Step 3: Implement finite master loop**

Generate rows for `default_case54_candidate_sites(case, limit=site_limit)` and `default_case54_size_options()`. Sort by `(socp_master_objective, site, size_name, tap)`, evaluate rows while lower bound is below incumbent, then prune the remaining suffix. PASS requires:

- all AC rows converged
- all SOCP rows solved by `SOLVED_STATUSES`
- no lower-bound violations
- `optimality_gap <= tolerance`
- `pruned_count > 0`
- residuals within `1e-8`

- [ ] **Step 4: Render report**

Render scope `case54_bim_socp_loss_weighted_master_loop`, phrase `loss-weighted lifted surrogate`, and limitation `not a full AC or MISOCP proof`.

- [ ] **Step 5: Run test to verify it passes**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_loss_weighted_master_loop -v`

Expected: PASS.

### Task 3: Runner, Readiness, And Docs

**Files:**
- Create: `experiments/run_bim_socp_loss_weighted_master_loop.py`
- Modify: `src/pst_decomp/readiness_registry_core.py`
- Modify: `tests/test_readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add runner**

Create a runner writing `results/validation/bim_socp_loss_weighted_master_loop.md`.

- [ ] **Step 2: Register evidence**

Add requirement `BIM/SOCP loss-weighted finite master loop` pointing to the new report. Add the same requirement to `tests/test_readiness.py`.

- [ ] **Step 3: Update project log**

Add one bullet stating that a scaled real-loss term strengthens the BIM/SOCP lower bound enough to prune candidates on the 54-node site/size/tap domain while remaining a surrogate proof.

- [ ] **Step 4: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_bim_socp_loss_weighted_master_loop.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

Expected: both commands write reports.

### Task 4: Verification And Commit

**Files:**
- All files above

- [ ] **Step 1: Focused tests**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_loss_weighted_master_loop tests.test_readiness -v
```

Expected: PASS.

- [ ] **Step 2: Static checks**

Run:

```bash
git diff --check
wc -l src/pst_decomp/bim_socp_loss_weighted_master_loop.py tests/test_bim_socp_loss_weighted_master_loop.py experiments/run_bim_socp_loss_weighted_master_loop.py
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
git add docs/superpowers/plans/2026-07-07-bim-socp-loss-weighted-master-loop.md
git commit -m "docs: plan bim socp loss weighted master loop"
git add src/pst_decomp/bim_socp_loss_weighted_master_loop.py tests/test_bim_socp_loss_weighted_master_loop.py experiments/run_bim_socp_loss_weighted_master_loop.py results/validation/bim_socp_loss_weighted_master_loop.md src/pst_decomp/readiness_registry_core.py tests/test_readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add bim socp loss weighted master loop"
```

---

## Self-Review

- Spec coverage: The plan adds a stronger loss-weighted SOCP surrogate, proves lower-bound validity against matching AC surrogate values, demonstrates pruning, registers evidence, and updates readiness.
- Placeholder scan: No placeholders, TODOs, or vague "implement later" steps remain.
- Type consistency: Test imports, module names, report path, and readiness requirement names match across tasks.
