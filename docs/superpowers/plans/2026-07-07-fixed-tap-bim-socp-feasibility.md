# Fixed-Tap BIM SOCP Feasibility Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a solver-backed 54-node fixed-tap BIM/SOCP feasibility smoke with power balance and Edge-SOC cones.

**Architecture:** Build a CVXPY/Clarabel subproblem for a fixed PST tap using shared bus voltage-square variables, branch `c_ij/s_ij` variables, BIM linear power balance at non-source buses, source voltage-square fixing, and one Edge-SOC cone per branch. Report solver status, residuals, voltage bounds, and cone violations without claiming a complete OPF lower-bound proof.

**Tech Stack:** Python `unittest`, `cvxpy`, Clarabel, existing `case54` and `case54_ac` helpers.

---

### Task 1: Plan Checkpoint

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-fixed-tap-bim-socp-feasibility.md`

- [ ] **Step 1: Save this plan**

Use `apply_patch` to add this file.

- [ ] **Step 2: Commit the plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-fixed-tap-bim-socp-feasibility.md
git commit -m "docs: plan fixed tap bim socp feasibility"
```

Expected: commit succeeds on branch `feat/pst-siting-sizing`.

### Task 2: TDD Red

**Files:**
- Create: `tests/test_bim_socp_feasibility.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.bim_socp_feasibility import (
    render_bim_socp_feasibility_report,
    solve_case54_fixed_tap_bim_socp,
)


class BIMSOCPFeasibilityTests(unittest.TestCase):
    def test_case54_fixed_tap_solves_power_balance_and_edge_soc(self):
        result = solve_case54_fixed_tap_bim_socp(Path("data/54_nodes"), tap=0)

        self.assertEqual(result.status, "PASS")
        self.assertIn(result.solver_status, {"optimal", "optimal_inaccurate"})
        self.assertEqual(result.node_count, 54)
        self.assertEqual(result.branch_count, 61)
        self.assertLessEqual(result.max_power_balance_residual, 1e-8)
        self.assertLessEqual(result.max_soc_violation, 1e-8)
        self.assertGreaterEqual(result.v_sq_min, 0.81)
        self.assertLessEqual(result.v_sq_max, 1.21)

    def test_report_names_scope_and_limitation(self):
        result = solve_case54_fixed_tap_bim_socp(Path("data/54_nodes"), tap=0)
        text = render_bim_socp_feasibility_report(result)

        self.assertIn("case54_fixed_tap_bim_socp_feasibility", text)
        self.assertIn("not a complete OPF lower-bound proof", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_feasibility -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.bim_socp_feasibility'`.

### Task 3: Implement Feasibility Subproblem

**Files:**
- Create: `src/pst_decomp/bim_socp_feasibility.py`
- Create: `experiments/run_bim_socp_feasibility.py`
- Create: `results/validation/bim_socp_feasibility.md`
- Modify: `src/pst_decomp/readiness_registry_relaxation.py`
- Modify: `tests/test_readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Add minimal solver-backed module**

Implement frozen dataclasses for rows/results. Use `load_case54`, `Case54ACConfig.smoke`, `build_ybus`, and load powers. Add variables `v_sq`, `c`, `s`; enforce voltage bounds, source voltage squares, non-source P/Q balance, and branch Edge-SOC cones.

- [ ] **Step 2: Add runner and report**

Create `experiments/run_bim_socp_feasibility.py` that writes `results/validation/bim_socp_feasibility.md` from `solve_case54_fixed_tap_bim_socp(Path("data/54_nodes"), tap=0)`.

- [ ] **Step 3: Update readiness and project log**

Add `Fixed-tap BIM/SOCP feasibility smoke` to the relaxation registry, point it to the new report, and record that this is a fixed-tap feasibility subproblem rather than a full OPF lower-bound proof.

- [ ] **Step 4: Run focused verification**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_feasibility tests.test_readiness -v
PYTHONPATH=src .venv/bin/python experiments/run_bim_socp_feasibility.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

Expected: tests pass and both reports are regenerated.

- [ ] **Step 5: Run final verification and commit**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
git diff --check
wc -l src/pst_decomp/bim_socp_feasibility.py tests/test_bim_socp_feasibility.py experiments/run_bim_socp_feasibility.py src/pst_decomp/readiness_registry_relaxation.py docs/project_log/2026-07-06-evidence-and-roadmap.md
```

Expected: full suite passes, diff check is clean, touched files stay below 300 lines.

Commit:

```bash
git add src/pst_decomp/bim_socp_feasibility.py tests/test_bim_socp_feasibility.py experiments/run_bim_socp_feasibility.py results/validation/bim_socp_feasibility.md src/pst_decomp/readiness_registry_relaxation.py tests/test_readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add fixed tap bim socp feasibility"
```
