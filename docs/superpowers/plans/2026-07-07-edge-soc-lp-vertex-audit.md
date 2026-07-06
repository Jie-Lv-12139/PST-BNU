# Edge SOC LP Vertex Audit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Quantify the remaining Edge-SOC residual at finite LP-relaxation vertices after the current cut loop.

**Architecture:** Add a focused `edge_soc_lp.py` module that converts box bounds plus generated Edge-SOC cuts into linear inequalities, enumerates 4D active-constraint vertices, and measures residuals at those LP vertices. This is a finite lower-bound guardrail, not a full SOCP solver or proof.

**Tech Stack:** Python standard library, `unittest`, existing Edge-SOC cuts, spatial tree, and vertex coverage helpers.

---

## File Structure

- Create `src/pst_decomp/edge_soc_lp.py`: LP vertex enumeration, case54 audit probe, Markdown renderer.
- Create `tests/test_edge_soc_lp.py`: RED/GREEN tests for LP vertex enumeration and case54 gap audit.
- Create `experiments/run_edge_soc_lp_audit.py`: report generator.
- Create `results/validation/edge_soc_lp_audit.md`: generated evidence report.
- Modify `src/pst_decomp/readiness_registry.py`: add a scoped partial evidence row.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: record the quantified LP-relaxation gap.
- Modify `results/validation/trans_readiness_audit.md`: regenerated readiness report.

### Task 1: Plan Commit

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-edge-soc-lp-vertex-audit.md`

- [ ] **Step 1: Save this plan**

Save the plan with `apply_patch`.

- [ ] **Step 2: Commit the plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-edge-soc-lp-vertex-audit.md
git commit -m "docs: plan edge soc lp vertex audit"
```

Expected: local commit succeeds on `feat/pst-siting-sizing`; no remote push.

### Task 2: RED Tests

**Files:**
- Create: `tests/test_edge_soc_lp.py`

- [ ] **Step 1: Write failing tests**

```python
import unittest
from pathlib import Path

from pst_decomp.edge_soc_lp import (
    build_case54_edge_soc_lp_audit,
    enumerate_lp_vertices,
    render_edge_soc_lp_audit_report,
)


class EdgeSOCLPVertexAuditTests(unittest.TestCase):
    def test_enumerates_box_vertices_without_cuts(self):
        vertices = enumerate_lp_vertices(
            ((0.0, 1.0), (0.0, 1.0), (-1.0, 1.0), (-1.0, 1.0)),
            (),
        )

        self.assertEqual(len(vertices), 16)
        self.assertIn((0.0, 0.0, -1.0, -1.0), vertices)
        self.assertIn((1.0, 1.0, 1.0, 1.0), vertices)

    def test_case54_audit_quantifies_remaining_lp_vertex_gap(self):
        probe = build_case54_edge_soc_lp_audit(Path("data/54_nodes"))
        report = render_edge_soc_lp_audit_report(probe)

        self.assertEqual(probe.status, "LIMIT")
        self.assertGreater(probe.lp_vertex_count, 0)
        self.assertGreater(probe.violating_lp_vertex_count, 0)
        self.assertGreater(probe.max_lp_vertex_residual, 0.0)
        self.assertIn("finite_lp_vertex_edge_soc_gap", report)
```

- [ ] **Step 2: Run RED**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_lp -v
```

Expected: fails because `pst_decomp.edge_soc_lp` is not importable.

### Task 3: Minimal Implementation

**Files:**
- Create: `src/pst_decomp/edge_soc_lp.py`

- [ ] **Step 1: Implement LP vertex enumeration**

Represent bounds and cuts as linear inequalities. Enumerate all combinations of four active inequalities, solve the 4x4 system, keep feasible unique vertices, and return sorted tuples.

- [ ] **Step 2: Implement case54 audit**

Build leaf-edge boxes from the spatial tree, run the existing sampled cut loop on original box vertices, enumerate LP vertices under those cuts for each box, and record counts plus maximum Edge-SOC residual.

- [ ] **Step 3: Implement report renderer**

Render a report with scope `finite_lp_vertex_edge_soc_gap` and limitation `not a full SOCP lower-bound proof`.

- [ ] **Step 4: Verify GREEN**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_lp tests.test_edge_soc_vertex -v
```

Expected: all targeted tests pass.

### Task 4: Report And Readiness

**Files:**
- Create: `experiments/run_edge_soc_lp_audit.py`
- Create: `results/validation/edge_soc_lp_audit.md`
- Modify: `src/pst_decomp/readiness_registry.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_edge_soc_lp_audit.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

Expected: both reports are written; readiness remains `not_ready_for_trans_submission`.

- [ ] **Step 2: Run full verification**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py'
wc -l src/pst_decomp/edge_soc_lp.py tests/test_edge_soc_lp.py experiments/run_edge_soc_lp_audit.py results/validation/edge_soc_lp_audit.md src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md
git diff --check
rg -n "TO""DO|FIX""ME|SEC""RET|API""_KEY|PASS""WORD|TO""KEN" src tests experiments docs results .gitignore
```

Expected: tests pass, touched files remain below 300 lines, whitespace check exits 0, and the scan has no output.

### Task 5: Commit

**Files:**
- All files changed above

- [ ] **Step 1: Stage scoped files**

Run:

```bash
git add src/pst_decomp/edge_soc_lp.py tests/test_edge_soc_lp.py experiments/run_edge_soc_lp_audit.py results/validation/edge_soc_lp_audit.md src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
```

- [ ] **Step 2: Commit**

Run:

```bash
git commit -m "test: audit edge soc lp vertex gap"
```

Expected: local commit succeeds; `my_python_project/` remains untracked.
