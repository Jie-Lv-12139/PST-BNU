# Edge-SOC SOCP Node Audit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a solver-backed local SOCP audit for the 54-node Edge-SOC leaf boxes using CVXPY/Clarabel.

**Architecture:** Reuse the existing case54 leaf-edge boxes and LP-derived support objectives. A new small module solves one four-variable Edge-SOC cone problem per box and compares the solver optimum with the analytic conic support lower bound.

**Tech Stack:** Python `unittest`, `cvxpy`, Clarabel, existing `pst_decomp.edge_soc_*` helpers.

---

### Task 1: Plan Checkpoint

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-edge-soc-socp-node-audit.md`

- [ ] **Step 1: Save this plan**

Use `apply_patch` to add this file.

- [ ] **Step 2: Commit the plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-edge-soc-socp-node-audit.md
git commit -m "docs: plan edge soc socp node audit"
```

Expected: commit succeeds on branch `feat/pst-siting-sizing`.

### Task 2: TDD Red

**Files:**
- Create: `tests/test_edge_soc_socp_node.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.edge_soc_socp_node import (
    render_edge_soc_socp_node_report,
    run_case54_edge_soc_socp_node_audit,
)


class EdgeSOCSOCPNodeTests(unittest.TestCase):
    def test_case54_clarabel_solves_local_socp_boxes(self):
        result = run_case54_edge_soc_socp_node_audit(Path("data/54_nodes"))

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.box_count, 10)
        self.assertEqual(result.solved_box_count, result.box_count)
        self.assertLessEqual(result.max_solver_gap, 1e-6)
        self.assertLessEqual(abs(result.best_soc_residual), 1e-6)

    def test_socp_node_report_names_scope_and_limitation(self):
        result = run_case54_edge_soc_socp_node_audit(Path("data/54_nodes"))
        text = render_edge_soc_socp_node_report(result)

        self.assertIn("edge_soc_socp_node_solver", text)
        self.assertIn("not a full network SOCP solve", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_socp_node -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.edge_soc_socp_node'`.

### Task 3: Implement SOCP Audit

**Files:**
- Create: `src/pst_decomp/edge_soc_socp_node.py`
- Create: `experiments/run_edge_soc_socp_node.py`
- Create: `results/validation/edge_soc_socp_node.md`
- Modify: `src/pst_decomp/readiness_registry_relaxation.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Add minimal solver-backed module**

Implement dataclasses for audit rows/results, build local support objectives from existing LP vertices, solve each box with Clarabel using `cp.SOC(0.5 * (cii + cjj), [0.5 * (cii - cjj), cij, sij])`, and mark PASS only when every box solves and the maximum gap to the zero support bound is within tolerance.

- [ ] **Step 2: Add runner**

Create `experiments/run_edge_soc_socp_node.py` that writes `results/validation/edge_soc_socp_node.md` from `run_case54_edge_soc_socp_node_audit(Path("data/54_nodes"))`.

- [ ] **Step 3: Update readiness and log**

Add an `EvidenceSpec` row named `Edge-SOC solver-backed node smoke` pointing to `results/validation/edge_soc_socp_node.md`, and add one project-log bullet stating this is a local four-variable SOCP audit, not full network SOCP closure.

- [ ] **Step 4: Run focused verification**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_socp_node tests.test_readiness -v
PYTHONPATH=src .venv/bin/python experiments/run_edge_soc_socp_node.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

Expected: tests pass and both reports are regenerated.

- [ ] **Step 5: Run final verification and commit**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
git diff --check
wc -l src/pst_decomp/edge_soc_socp_node.py tests/test_edge_soc_socp_node.py experiments/run_edge_soc_socp_node.py src/pst_decomp/readiness_registry_relaxation.py docs/project_log/2026-07-06-evidence-and-roadmap.md
```

Expected: full suite passes, diff check is clean, touched files stay below 300 lines.

Commit:

```bash
git add src/pst_decomp/edge_soc_socp_node.py tests/test_edge_soc_socp_node.py experiments/run_edge_soc_socp_node.py results/validation/edge_soc_socp_node.md src/pst_decomp/readiness_registry_relaxation.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add edge soc socp node audit"
```
