# Edge-SOC Node Bound Audit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a solver-neutral finite LP objective audit that quantifies whether Edge-SOC strengthening cuts improve a node-relaxation-style lower bound.

**Architecture:** Create a new focused module instead of expanding the residual-strengthening files. The module builds initial and batch-strengthened cut sets, enumerates finite LP vertices with existing helpers, derives a diagnostic linear objective from the initial worst LP vertex, and renders a scoped validation report.

**Tech Stack:** Python standard library, `unittest`, existing `pst_decomp` Edge-SOC LP vertex enumerator and batch-strengthening loop.

---

### Task 1: Node Bound Red Test

**Files:**
- Create: `tests/test_edge_soc_node_bound.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.edge_soc_node_bound import (
    render_edge_soc_node_bound_report,
    run_case54_edge_soc_node_bound_audit,
)


class EdgeSOCNodeBoundTests(unittest.TestCase):
    def test_case54_batch_cuts_improve_lp_node_bound(self):
        result = run_case54_edge_soc_node_bound_audit(
            Path("data/54_nodes"),
            max_batch_iterations=4,
        )

        self.assertEqual(result.status, "PASS")
        self.assertGreater(result.bound_improvement, 0.0)
        self.assertGreaterEqual(
            result.strengthened.minimum_value,
            result.initial.minimum_value,
        )

    def test_node_bound_report_names_scope_and_limitation(self):
        result = run_case54_edge_soc_node_bound_audit(
            Path("data/54_nodes"),
            max_batch_iterations=2,
        )
        text = render_edge_soc_node_bound_report(result)

        self.assertIn("finite_lp_edge_soc_node_bound", text)
        self.assertIn("not a full SOCP node lower-bound proof", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_node_bound -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.edge_soc_node_bound'`.

### Task 2: Node Bound Audit Module

**Files:**
- Create: `src/pst_decomp/edge_soc_node_bound.py`
- Test: `tests/test_edge_soc_node_bound.py`

- [ ] **Step 1: Implement minimal node-bound audit**

```python
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .edge_soc import EdgeSOCCut, edge_soc_residual, separate_edge_soc_point
from .edge_soc_loop import EdgePoint, run_sampled_edge_soc_cut_loop
from .edge_soc_lp import Bounds4D, _case54_edge_boxes, enumerate_lp_vertices
from .edge_soc_lp_batch import _batch_cuts
from .edge_soc_lp_strengthening import _original_vertices


DiagnosticObjective = tuple[float, float, float, float]


@dataclass(frozen=True)
class EdgeSOCNodeBoundSummary:
    label: str
    cut_count: int
    vertex_count: int
    minimum_value: float
    minimizer: EdgePoint
```

Add a result dataclass, objective helper, diagnostic-objective derivation from
the initial worst LP vertex, cut construction helper, audit runner, case54
wrapper, and report renderer. Status is `PASS` only if the strengthened finite
LP minimum improves by more than tolerance.

- [ ] **Step 2: Run target test**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_node_bound -v`

Expected: PASS.

### Task 3: Experiment And Evidence Registry

**Files:**
- Create: `experiments/run_edge_soc_node_bound.py`
- Create: `results/validation/edge_soc_node_bound.md`
- Modify: `src/pst_decomp/readiness_registry.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add experiment runner**

```python
from __future__ import annotations

from pathlib import Path

from pst_decomp.edge_soc_node_bound import (
    render_edge_soc_node_bound_report,
    run_case54_edge_soc_node_bound_audit,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/edge_soc_node_bound.md")


def main() -> None:
    result = run_case54_edge_soc_node_bound_audit(
        DATA_DIR,
        max_batch_iterations=4,
    )
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_edge_soc_node_bound_report(result), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Generate report**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_edge_soc_node_bound.py`

Expected: writes a report with `Status: PASS` and positive bound improvement.

- [ ] **Step 3: Update readiness and project log**

Add an `EvidenceSpec` named `Edge-SOC LP node-bound audit` pointing to
`results/validation/edge_soc_node_bound.md`, and add one project-log bullet
stating the lower-bound-style improvement and its solver-neutral limitation.

### Task 4: Verification And Commit

**Files:**
- All files touched above

- [ ] **Step 1: Run focused tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_node_bound tests.test_readiness -v`

Expected: PASS.

- [ ] **Step 2: Run full tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py'`

Expected: all tests pass.

- [ ] **Step 3: Run hygiene checks**

Run: `git diff --check`

Expected: no output and exit 0.

Run: `wc -l src/pst_decomp/edge_soc_node_bound.py tests/test_edge_soc_node_bound.py experiments/run_edge_soc_node_bound.py src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md`

Expected: each touched file is below 300 lines.

- [ ] **Step 4: Commit scoped changes**

```bash
git add docs/superpowers/plans/2026-07-07-edge-soc-node-bound-audit.md
git commit -m "docs: plan edge soc node bound audit"
git add src/pst_decomp/edge_soc_node_bound.py tests/test_edge_soc_node_bound.py experiments/run_edge_soc_node_bound.py results/validation/edge_soc_node_bound.md src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add edge soc node bound audit"
```

Do not stage `my_python_project/`, which is an intentional independent nested repository.
