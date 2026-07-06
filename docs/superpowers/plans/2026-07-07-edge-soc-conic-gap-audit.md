# Edge-SOC Conic Gap Audit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a solver-neutral conic support gap audit that compares the strengthened finite LP lower-bound surrogate against an analytic Edge-SOC support lower bound.

**Architecture:** Create a small sibling module beside the node-bound audit. It reuses the node-bound diagnostic objective and LP minima, reconstructs the Edge-SOC support ray for that objective, certifies a feasible support point in the case54 leaf-edge boxes, and reports the remaining LP-to-conic support gap.

**Tech Stack:** Python standard library, `unittest`, existing Edge-SOC node-bound and LP box helpers. SciPy is not required.

---

### Task 1: Conic Gap Red Test

**Files:**
- Create: `tests/test_edge_soc_conic_gap.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.edge_soc_conic_gap import (
    render_edge_soc_conic_gap_report,
    run_case54_edge_soc_conic_gap_audit,
)


class EdgeSOCConicGapTests(unittest.TestCase):
    def test_case54_strengthened_lp_is_near_conic_support_bound(self):
        result = run_case54_edge_soc_conic_gap_audit(
            Path("data/54_nodes"),
            max_batch_iterations=4,
        )

        self.assertEqual(result.status, "PASS")
        self.assertGreater(result.gap_reduction, 0.0)
        self.assertLessEqual(result.strengthened_gap, 1e-6)
        self.assertLessEqual(abs(result.support_objective), 1e-8)
        self.assertLessEqual(abs(result.support_residual), 1e-8)

    def test_conic_gap_report_names_scope_and_limitation(self):
        result = run_case54_edge_soc_conic_gap_audit(
            Path("data/54_nodes"),
            max_batch_iterations=2,
        )
        text = render_edge_soc_conic_gap_report(result)

        self.assertIn("edge_soc_conic_support_gap", text)
        self.assertIn("not a full network SOCP solve", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_conic_gap -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.edge_soc_conic_gap'`.

### Task 2: Conic Gap Audit Module

**Files:**
- Create: `src/pst_decomp/edge_soc_conic_gap.py`
- Test: `tests/test_edge_soc_conic_gap.py`

- [ ] **Step 1: Implement support point certificate**

```python
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .edge_soc_loop import EdgePoint
from .edge_soc_lp import Bounds4D, _case54_edge_boxes
from .edge_soc_node_bound import DiagnosticObjective, run_edge_soc_node_bound_audit
```

Add helpers to reconstruct the support ray from the diagnostic objective,
intersect that ray with each box, evaluate objective and Edge-SOC residual, and
compute initial and strengthened gaps relative to the analytic support lower
bound `0.0`.

- [ ] **Step 2: Run target test**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_conic_gap -v`

Expected: PASS.

### Task 3: Experiment And Evidence Registry

**Files:**
- Create: `experiments/run_edge_soc_conic_gap.py`
- Create: `results/validation/edge_soc_conic_gap.md`
- Modify: `src/pst_decomp/readiness_registry.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add experiment runner**

```python
from __future__ import annotations

from pathlib import Path

from pst_decomp.edge_soc_conic_gap import (
    render_edge_soc_conic_gap_report,
    run_case54_edge_soc_conic_gap_audit,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/edge_soc_conic_gap.md")


def main() -> None:
    result = run_case54_edge_soc_conic_gap_audit(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_edge_soc_conic_gap_report(result), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Generate report**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_edge_soc_conic_gap.py`

Expected: writes a report with `Status: PASS` and strengthened gap at most `1e-6`.

- [ ] **Step 3: Update readiness and project log**

Add an `EvidenceSpec` named `Edge-SOC conic support gap audit` pointing to
`results/validation/edge_soc_conic_gap.md`, and add one project-log bullet
stating that the strengthened LP surrogate nearly reaches the analytic local
Edge-SOC support lower bound.

### Task 4: Verification And Commit

**Files:**
- All files touched above

- [ ] **Step 1: Run focused tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_conic_gap tests.test_readiness -v`

Expected: PASS.

- [ ] **Step 2: Run full tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py'`

Expected: all tests pass.

- [ ] **Step 3: Run hygiene checks**

Run: `git diff --check`

Expected: no output and exit 0.

Run: `wc -l src/pst_decomp/edge_soc_conic_gap.py tests/test_edge_soc_conic_gap.py experiments/run_edge_soc_conic_gap.py src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md`

Expected: every touched file stays under 300 lines.

- [ ] **Step 4: Commit scoped changes**

```bash
git add docs/superpowers/plans/2026-07-07-edge-soc-conic-gap-audit.md
git commit -m "docs: plan edge soc conic gap audit"
git add src/pst_decomp/edge_soc_conic_gap.py tests/test_edge_soc_conic_gap.py experiments/run_edge_soc_conic_gap.py results/validation/edge_soc_conic_gap.md src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add edge soc conic gap audit"
```

Do not stage `my_python_project/`, which is an intentional independent nested repository.
