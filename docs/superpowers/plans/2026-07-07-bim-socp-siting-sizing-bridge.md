# BIM SOCP Siting Sizing Bridge Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a 54-node PST site/size/tap bridge that calls solver-backed BIM/SOCP subproblems.

**Architecture:** Reuse the existing finite PST siting/sizing candidate domain and near-AC oracle. For each candidate, build the matching PST config and solve the BIM/SOCP fixed-tap subproblem; rank feasible candidates with subproblem objective, install cost, and tap penalty, then check that the selected site/size/tap aligns with the near-AC finite optimizer on the same small domain.

**Tech Stack:** Python `unittest`, CVXPY/Clarabel through `bim_socp_feasibility`, existing `pst_siting` candidate helpers.

---

### Task 1: Plan Checkpoint

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-bim-socp-siting-sizing-bridge.md`

- [ ] **Step 1: Save this plan**

Use `apply_patch` to add this file.

- [ ] **Step 2: Commit the plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-bim-socp-siting-sizing-bridge.md
git commit -m "docs: plan bim socp siting sizing bridge"
```

Expected: commit succeeds on branch `feat/pst-siting-sizing`.

### Task 2: TDD Red

**Files:**
- Create: `tests/test_bim_socp_siting_sizing.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.bim_socp_siting_sizing import (
    render_bim_socp_siting_sizing_report,
    run_case54_bim_socp_siting_sizing,
)


class BIMSOCPSitingSizingTests(unittest.TestCase):
    def test_case54_bridge_aligns_with_near_ac_siting_sizing(self):
        result = run_case54_bim_socp_siting_sizing(Path("data/54_nodes"), site_limit=2)

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.site_count, 2)
        self.assertEqual(result.solved_candidate_count, result.candidate_count)
        self.assertEqual(result.best_site, result.near_ac_best_site)
        self.assertEqual(result.best_size_name, result.near_ac_best_size_name)
        self.assertEqual(result.best_tap, result.near_ac_best_tap)
        self.assertLessEqual(result.max_power_balance_residual, 1e-8)
        self.assertLessEqual(result.max_soc_violation, 1e-8)

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_siting_sizing(Path("data/54_nodes"), site_limit=2)
        text = render_bim_socp_siting_sizing_report(result)

        self.assertIn("case54_bim_socp_siting_sizing_bridge", text)
        self.assertIn("not a complete siting/sizing MISOCP proof", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_siting_sizing -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.bim_socp_siting_sizing'`.

### Task 3: Implement Bridge

**Files:**
- Modify: `src/pst_decomp/bim_socp_feasibility.py`
- Create: `src/pst_decomp/bim_socp_siting_sizing.py`
- Create: `experiments/run_bim_socp_siting_sizing.py`
- Create: `results/validation/bim_socp_siting_sizing.md`
- Modify: `src/pst_decomp/readiness_registry_core.py`
- Modify: `tests/test_readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Add config override to fixed-tap BIM/SOCP**

Allow `solve_case54_fixed_tap_bim_socp(..., config=None)` and use `Case54ACConfig.smoke()` only when the caller does not provide a config.

- [ ] **Step 2: Add bridge module**

Enumerate `default_case54_candidate_sites(case, limit=site_limit)` and `default_case54_size_options()`. For each site/size/tap, call `_candidate_config` and `solve_case54_fixed_tap_bim_socp`. Rank candidates with `objective_value + size.install_cost + tap_penalty * abs(tap)`, and compare the selected candidate against `optimize_siting_sizing` on the same domain.

- [ ] **Step 3: Add runner and report**

Create `experiments/run_bim_socp_siting_sizing.py` writing `results/validation/bim_socp_siting_sizing.md`.

- [ ] **Step 4: Update readiness and project log**

Add `54-node BIM/SOCP siting-sizing bridge` to the core registry and project log, noting this is a small-domain solver-backed bridge, not a full MISOCP proof.

- [ ] **Step 5: Run verification and commit**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_siting_sizing tests.test_readiness -v
PYTHONPATH=src .venv/bin/python experiments/run_bim_socp_siting_sizing.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
git diff --check
wc -l src/pst_decomp/bim_socp_feasibility.py src/pst_decomp/bim_socp_siting_sizing.py tests/test_bim_socp_siting_sizing.py experiments/run_bim_socp_siting_sizing.py src/pst_decomp/readiness_registry_core.py
```

Expected: tests pass, diff check is clean, touched files stay below 300 lines.

Commit:

```bash
git add src/pst_decomp/bim_socp_feasibility.py src/pst_decomp/bim_socp_siting_sizing.py tests/test_bim_socp_siting_sizing.py experiments/run_bim_socp_siting_sizing.py results/validation/bim_socp_siting_sizing.md src/pst_decomp/readiness_registry_core.py tests/test_readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add bim socp siting sizing bridge"
```
