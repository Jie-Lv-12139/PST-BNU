# BIM SOCP Siting Sizing Lower Bound Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a 54-node audit showing BIM/SOCP voltage-square objectives lower-bound near-AC lifted voltage-square objectives across the finite PST site/size/tap candidate domain.

**Architecture:** Reuse the existing small 54-node siting/sizing candidate domain, near-AC fixed-candidate solver, and BIM/SOCP fixed-tap subproblem. For each site/size/tap candidate, compute the near-AC lifted voltage-square objective, solve the matching BIM/SOCP subproblem, verify fixed-candidate lower-bound gaps, and compare the best finite master objective after install cost and tap penalty.

**Tech Stack:** Python `unittest`, existing `pst_siting` candidate helpers, `case54_ac` fixed-tap near-AC solver, CVXPY/Clarabel through `bim_socp_feasibility`, Markdown validation reports.

---

### Task 1: Plan Checkpoint

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-bim-socp-siting-sizing-lower-bound.md`

- [ ] **Step 1: Save this plan**

Use `apply_patch` to add this file.

- [ ] **Step 2: Commit the plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-bim-socp-siting-sizing-lower-bound.md
git commit -m "docs: plan bim socp siting sizing lower bound"
```

Expected: commit succeeds on branch `feat/pst-siting-sizing`.

### Task 2: TDD Red

**Files:**
- Create: `tests/test_bim_socp_siting_sizing_lower_bound.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.bim_socp_siting_sizing_lower_bound import (
    render_bim_socp_siting_sizing_lower_bound_report,
    run_case54_bim_socp_siting_sizing_lower_bound,
)


class BIMSOCPSitingSizingLowerBoundTests(unittest.TestCase):
    def test_siting_sizing_socp_bounds_near_ac_candidate_domain(self):
        result = run_case54_bim_socp_siting_sizing_lower_bound(
            Path("data/54_nodes"),
            site_limit=2,
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.candidate_count, 16)
        self.assertEqual(result.pass_count, result.candidate_count)
        self.assertGreaterEqual(result.min_candidate_gap, -1e-7)
        self.assertLessEqual(
            result.best_socp_master_objective,
            result.best_ac_master_objective + 1e-7,
        )
        self.assertLessEqual(result.max_power_balance_residual, 1e-8)
        self.assertLessEqual(result.max_soc_violation, 1e-8)

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_siting_sizing_lower_bound(
            Path("data/54_nodes"),
            site_limit=2,
        )
        text = render_bim_socp_siting_sizing_lower_bound_report(result)

        self.assertIn("case54_bim_socp_siting_sizing_lower_bound", text)
        self.assertIn("not a full siting/sizing MISOCP proof", text)
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_siting_sizing_lower_bound -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.bim_socp_siting_sizing_lower_bound'`.

### Task 3: Implement Audit

**Files:**
- Create: `src/pst_decomp/bim_socp_siting_sizing_lower_bound.py`
- Create: `experiments/run_bim_socp_siting_sizing_lower_bound.py`
- Create: `results/validation/bim_socp_siting_sizing_lower_bound.md`
- Modify: `src/pst_decomp/readiness_registry_core.py`
- Modify: `tests/test_readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Add audit module**

Define frozen row/result dataclasses. For each `default_case54_candidate_sites(case, limit=site_limit)`, `default_case54_size_options()`, and tap, build `_candidate_config`, solve near-AC fixed tap, compute `sum((|V|^2 - 1)^2)`, solve BIM/SOCP fixed tap with the same config, and store `candidate_gap = ac_voltage_objective - socp_objective`.

- [ ] **Step 2: Aggregate finite master lower-bound relation**

Compute `ac_master_objective = ac_voltage_objective + install_cost + tap_penalty * abs(tap)` and the matching SOCP master objective. PASS requires every candidate converges/solves, every gap is at least `-tolerance`, the best SOCP master objective is no greater than the best AC master objective plus tolerance, and residual/SOC tolerances hold.

- [ ] **Step 3: Add runner and report**

Create `experiments/run_bim_socp_siting_sizing_lower_bound.py` writing `results/validation/bim_socp_siting_sizing_lower_bound.md`. The report must include scope `case54_bim_socp_siting_sizing_lower_bound` and limitation `not a full siting/sizing MISOCP proof`.

- [ ] **Step 4: Update readiness and project log**

Add `BIM/SOCP siting-sizing lower-bound audit` to the core registry and readiness test. Add a project-log bullet stating that the lower-bound relation now covers the small 54-node site/size/tap domain while full MISOCP proof remains open.

- [ ] **Step 5: Run verification and commit**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_siting_sizing_lower_bound tests.test_readiness -v
PYTHONPATH=src .venv/bin/python experiments/run_bim_socp_siting_sizing_lower_bound.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
git diff --check
wc -l src/pst_decomp/bim_socp_siting_sizing_lower_bound.py tests/test_bim_socp_siting_sizing_lower_bound.py experiments/run_bim_socp_siting_sizing_lower_bound.py src/pst_decomp/readiness_registry_core.py results/validation/bim_socp_siting_sizing_lower_bound.md
```

Expected: tests pass, reports are regenerated, diff check is clean, and touched files stay below 300 lines.

Commit:

```bash
git add src/pst_decomp/bim_socp_siting_sizing_lower_bound.py tests/test_bim_socp_siting_sizing_lower_bound.py experiments/run_bim_socp_siting_sizing_lower_bound.py results/validation/bim_socp_siting_sizing_lower_bound.md src/pst_decomp/readiness_registry_core.py tests/test_readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add bim socp siting sizing lower bound"
```
