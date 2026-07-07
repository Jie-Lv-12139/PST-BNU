# BIM SOCP Finite Master Loop Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a finite master/subproblem loop that uses BIM/SOCP lower bounds to order PST site/size/tap candidates and near-AC subproblems to update the incumbent.

**Architecture:** Reuse the existing 54-node siting/sizing lower-bound audit as the candidate evidence source. Sort candidates by SOCP master lower bound, evaluate near-AC lifted master objectives in that order, update the incumbent, and stop when remaining lower bounds cannot improve the incumbent. The report must record that the current lower bound is valid but weak, so no pruning occurs on this small 54-node domain.

**Tech Stack:** Python `unittest`, existing BIM/SOCP siting-sizing lower-bound audit, finite-domain master trace, Markdown validation reports.

---

### Task 1: Plan Checkpoint

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-bim-socp-finite-master-loop.md`

- [ ] **Step 1: Save this plan**

Use `apply_patch` to add this file.

- [ ] **Step 2: Commit the plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-bim-socp-finite-master-loop.md
git commit -m "docs: plan bim socp finite master loop"
```

Expected: commit succeeds on branch `feat/pst-siting-sizing`.

### Task 2: TDD Red

**Files:**
- Create: `tests/test_bim_socp_finite_master_loop.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.bim_socp_finite_master_loop import (
    render_bim_socp_finite_master_loop_report,
    run_case54_bim_socp_finite_master_loop,
)


class BIMSOCFiniteMasterLoopTests(unittest.TestCase):
    def test_lower_bound_ordered_loop_matches_exhaustive_surrogate_optimum(self):
        result = run_case54_bim_socp_finite_master_loop(
            Path("data/54_nodes"),
            site_limit=2,
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.candidate_count, 16)
        self.assertEqual(result.best_site, (51, 1))
        self.assertEqual(result.best_size_name, "small-angle")
        self.assertEqual(result.best_tap, 0)
        self.assertLessEqual(result.optimality_gap, 1e-9)
        self.assertGreater(result.initial_master_gap, 0.0)
        self.assertEqual(result.evaluated_count + result.pruned_count, 16)
        self.assertEqual(result.trace[-1].incumbent_objective, result.exhaustive_objective)

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_finite_master_loop(
            Path("data/54_nodes"),
            site_limit=2,
        )
        text = render_bim_socp_finite_master_loop_report(result)

        self.assertIn("case54_bim_socp_lower_bound_master_loop", text)
        self.assertIn("valid but weak lower-bound loop", text)
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_finite_master_loop -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.bim_socp_finite_master_loop'`.

### Task 3: Implement Finite Loop

**Files:**
- Create: `src/pst_decomp/bim_socp_finite_master_loop.py`
- Create: `experiments/run_bim_socp_finite_master_loop.py`
- Create: `results/validation/bim_socp_finite_master_loop.md`
- Modify: `src/pst_decomp/readiness_registry_core.py`
- Modify: `tests/test_readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Add loop module**

Define frozen trace/result dataclasses. Use `run_case54_bim_socp_siting_sizing_lower_bound` to obtain candidate lower-bound rows. Sort by `(socp_master_objective, site, size_name, tap)`.

- [ ] **Step 2: Add master loop**

Iterate over sorted rows. If the next SOCP lower bound is no better than the incumbent, count the remaining candidates as pruned and stop. Otherwise evaluate the row's near-AC master objective, update incumbent and best site/size/tap, and append a trace row.

- [ ] **Step 3: Add runner and report**

Create `experiments/run_bim_socp_finite_master_loop.py` writing `results/validation/bim_socp_finite_master_loop.md`. The report must include scope `case54_bim_socp_lower_bound_master_loop` and phrase `valid but weak lower-bound loop`.

- [ ] **Step 4: Update readiness and project log**

Add `BIM/SOCP lower-bound finite master loop` to the core registry and readiness test. Add a project-log bullet noting that the loop proves finite-domain closure but records no pruning because the lower bound remains weak.

- [ ] **Step 5: Run verification and commit**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_finite_master_loop tests.test_readiness -v
PYTHONPATH=src .venv/bin/python experiments/run_bim_socp_finite_master_loop.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
git diff --check
wc -l src/pst_decomp/bim_socp_finite_master_loop.py tests/test_bim_socp_finite_master_loop.py experiments/run_bim_socp_finite_master_loop.py src/pst_decomp/readiness_registry_core.py results/validation/bim_socp_finite_master_loop.md
```

Expected: tests pass, reports are regenerated, diff check is clean, and touched files stay below 300 lines.

Commit:

```bash
git add src/pst_decomp/bim_socp_finite_master_loop.py tests/test_bim_socp_finite_master_loop.py experiments/run_bim_socp_finite_master_loop.py results/validation/bim_socp_finite_master_loop.md src/pst_decomp/readiness_registry_core.py tests/test_readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add bim socp finite master loop"
```
