# Network Lifted SOCP Projection Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a solver-backed 54-node network-coupled lifted Edge-SOC projection smoke test.

**Architecture:** Reuse the current 54-node near-AC tap solution as a rank-one reference. Solve one CVXPY/Clarabel convex projection with shared bus-voltage-square variables and one Edge-SOC cone per branch, then compare the solution back to the reference lift.

**Tech Stack:** Python `unittest`, `cvxpy`, Clarabel, existing case54 AC and SOCP diagnostic helpers.

---

### Task 1: Plan Checkpoint

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-network-lifted-socp-projection.md`

- [ ] **Step 1: Save this plan**

Use `apply_patch` to add this file.

- [ ] **Step 2: Commit the plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-network-lifted-socp-projection.md
git commit -m "docs: plan network lifted socp projection"
```

Expected: commit succeeds on branch `feat/pst-siting-sizing`.

### Task 2: TDD Red

**Files:**
- Create: `tests/test_network_socp_projection.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.network_socp_projection import (
    build_case54_network_socp_projection,
    render_network_socp_projection_report,
)


class NetworkSOCPProjectionTests(unittest.TestCase):
    def test_case54_network_projection_solves_shared_edge_soc_cones(self):
        result = build_case54_network_socp_projection(Path("data/54_nodes"))

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.solver_status, "optimal")
        self.assertEqual(result.node_count, 54)
        self.assertEqual(result.branch_count, 61)
        self.assertLessEqual(result.objective_value, 1e-8)
        self.assertLessEqual(result.max_reference_deviation, 1e-5)
        self.assertLessEqual(result.max_soc_violation, 1e-8)

    def test_projection_report_names_scope_and_limitation(self):
        result = build_case54_network_socp_projection(Path("data/54_nodes"))
        text = render_network_socp_projection_report(result)

        self.assertIn("case54_network_lifted_edge_soc_projection", text)
        self.assertIn("not a full OPF/SOCP lower-bound proof", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_network_socp_projection -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.network_socp_projection'`.

### Task 3: Implement Network Projection

**Files:**
- Create: `src/pst_decomp/network_socp_projection.py`
- Create: `experiments/run_network_socp_projection.py`
- Create: `results/validation/network_socp_projection.md`
- Modify: `src/pst_decomp/readiness_registry_relaxation.py`
- Modify: `tests/test_readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Add minimal solver-backed projection module**

Implement immutable dataclasses for projection rows/results. Build reference lifted branch variables from `optimize_case54_tap` and `lifted_branch_diagnostics`; solve one Clarabel problem with `v_sq` shared across all branches and `cp.SOC(0.5*(v_i+v_j), [0.5*(v_i-v_j), c_ij, s_ij])` per branch.

- [ ] **Step 2: Add runner**

Create `experiments/run_network_socp_projection.py` that writes `results/validation/network_socp_projection.md`.

- [ ] **Step 3: Update readiness and project log**

Add `Network lifted Edge-SOC solver smoke` to the relaxation registry, point it to the new report, and record that this is a shared-voltage network projection rather than full OPF/SOCP lower-bound proof.

- [ ] **Step 4: Run focused verification**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_network_socp_projection tests.test_readiness -v
PYTHONPATH=src .venv/bin/python experiments/run_network_socp_projection.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

Expected: tests pass and both reports are regenerated.

- [ ] **Step 5: Run final verification and commit**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
git diff --check
wc -l src/pst_decomp/network_socp_projection.py tests/test_network_socp_projection.py experiments/run_network_socp_projection.py src/pst_decomp/readiness_registry_relaxation.py docs/project_log/2026-07-06-evidence-and-roadmap.md
```

Expected: full suite passes, diff check is clean, touched files stay below 300 lines.

Commit:

```bash
git add src/pst_decomp/network_socp_projection.py tests/test_network_socp_projection.py experiments/run_network_socp_projection.py results/validation/network_socp_projection.md src/pst_decomp/readiness_registry_relaxation.py tests/test_readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add network lifted socp projection"
```
