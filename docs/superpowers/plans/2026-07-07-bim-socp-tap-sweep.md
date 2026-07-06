# BIM SOCP Tap Sweep Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a 54-node master-tap sweep whose subproblem is the solver-backed BIM/SOCP feasibility model.

**Architecture:** Reuse `solve_case54_fixed_tap_bim_socp` for each configured tap. Rank tap candidates by subproblem voltage objective plus a small tap penalty, then compare the selected tap with the existing near-AC tap optimizer as an alignment smoke test.

**Tech Stack:** Python `unittest`, CVXPY/Clarabel through the existing fixed-tap BIM/SOCP module, existing `case54_ac` near-AC optimizer.

---

### Task 1: Plan Checkpoint

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-bim-socp-tap-sweep.md`

- [ ] **Step 1: Save this plan**

Use `apply_patch` to add this file.

- [ ] **Step 2: Commit the plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-bim-socp-tap-sweep.md
git commit -m "docs: plan bim socp tap sweep"
```

Expected: commit succeeds on branch `feat/pst-siting-sizing`.

### Task 2: TDD Red

**Files:**
- Create: `tests/test_bim_socp_tap_sweep.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.bim_socp_tap_sweep import (
    render_bim_socp_tap_sweep_report,
    run_case54_bim_socp_tap_sweep,
)


class BIMSOCPTapSweepTests(unittest.TestCase):
    def test_case54_master_tap_sweep_aligns_with_near_ac_best_tap(self):
        result = run_case54_bim_socp_tap_sweep(Path("data/54_nodes"))

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.tap_count, 5)
        self.assertEqual(result.solved_tap_count, result.tap_count)
        self.assertEqual(result.best_tap, 0)
        self.assertEqual(result.near_ac_best_tap, result.best_tap)
        self.assertLessEqual(result.max_power_balance_residual, 1e-8)
        self.assertLessEqual(result.max_soc_violation, 1e-8)

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_tap_sweep(Path("data/54_nodes"))
        text = render_bim_socp_tap_sweep_report(result)

        self.assertIn("case54_bim_socp_master_tap_sweep", text)
        self.assertIn("not a complete mixed-integer OPF proof", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_tap_sweep -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.bim_socp_tap_sweep'`.

### Task 3: Implement Tap Sweep

**Files:**
- Create: `src/pst_decomp/bim_socp_tap_sweep.py`
- Create: `experiments/run_bim_socp_tap_sweep.py`
- Create: `results/validation/bim_socp_tap_sweep.md`
- Modify: `src/pst_decomp/readiness_registry_core.py`
- Modify: `tests/test_readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Add minimal sweep module**

Implement frozen dataclasses for candidate rows and result. Solve every `Case54ACConfig.smoke().tap_values` value with `solve_case54_fixed_tap_bim_socp`, compute `master_objective = subproblem.objective_value + tap_penalty * abs(tap)`, choose the lowest feasible candidate, and compare it with `optimize_case54_tap`.

- [ ] **Step 2: Add runner and report**

Create `experiments/run_bim_socp_tap_sweep.py` that writes `results/validation/bim_socp_tap_sweep.md`.

- [ ] **Step 3: Update readiness and project log**

Add `54-node BIM/SOCP master tap sweep` to the core registry, point it to the new report, and record that this is a master-tap/solver-backed subproblem bridge rather than a complete mixed-integer OPF proof.

- [ ] **Step 4: Run focused verification**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_tap_sweep tests.test_readiness -v
PYTHONPATH=src .venv/bin/python experiments/run_bim_socp_tap_sweep.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

Expected: tests pass and both reports are regenerated.

- [ ] **Step 5: Run final verification and commit**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
git diff --check
wc -l src/pst_decomp/bim_socp_tap_sweep.py tests/test_bim_socp_tap_sweep.py experiments/run_bim_socp_tap_sweep.py src/pst_decomp/readiness_registry_core.py docs/project_log/2026-07-06-evidence-and-roadmap.md
```

Expected: full suite passes, diff check is clean, touched files stay below 300 lines.

Commit:

```bash
git add src/pst_decomp/bim_socp_tap_sweep.py tests/test_bim_socp_tap_sweep.py experiments/run_bim_socp_tap_sweep.py results/validation/bim_socp_tap_sweep.md src/pst_decomp/readiness_registry_core.py tests/test_readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add bim socp tap sweep"
```
