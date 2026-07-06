# Leaf Relaxation Evidence Bundle Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a single evidence bundle that confirms the 54-node leaf boxes simultaneously satisfy spatial coverage, analytic AT envelope checks, and Edge-SOC conic support closure.

**Architecture:** Create a small aggregation module that calls the existing validated probes instead of duplicating their math. The bundle is a reader-facing validation report for local leaf-relaxation readiness, while explicitly preserving the limitation that no full solver-backed network SOCP solve is claimed.

**Tech Stack:** Python standard library, `unittest`, existing spatial tree, AT analytic, and Edge-SOC conic sweep modules.

---

### Task 1: Bundle Red Test

**Files:**
- Create: `tests/test_leaf_relaxation_bundle.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.leaf_relaxation_bundle import (
    build_case54_leaf_relaxation_bundle,
    render_leaf_relaxation_bundle_report,
)


class LeafRelaxationBundleTests(unittest.TestCase):
    def test_case54_bundle_passes_all_local_relaxation_gates(self):
        bundle = build_case54_leaf_relaxation_bundle(Path("data/54_nodes"))

        self.assertEqual(bundle.status, "PASS")
        self.assertEqual(bundle.coverage_status, "PASS")
        self.assertEqual(bundle.at_status, "PASS")
        self.assertEqual(bundle.edge_soc_status, "PASS")
        self.assertEqual(bundle.branch_box_count, 10)

    def test_bundle_report_names_scope_and_limitation(self):
        bundle = build_case54_leaf_relaxation_bundle(Path("data/54_nodes"))
        text = render_leaf_relaxation_bundle_report(bundle)

        self.assertIn("leaf_relaxation_evidence_bundle", text)
        self.assertIn("not a full solver-backed network SOCP relaxation", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_leaf_relaxation_bundle -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.leaf_relaxation_bundle'`.

### Task 2: Bundle Module

**Files:**
- Create: `src/pst_decomp/leaf_relaxation_bundle.py`
- Test: `tests/test_leaf_relaxation_bundle.py`

- [ ] **Step 1: Implement aggregation dataclass and renderer**

```python
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .at_envelope_analytic import build_case54_at_envelope_analytic_probe
from .edge_soc_conic_sweep import run_case54_edge_soc_conic_sweep
from .spatial_tree import build_case54_spatial_tree_coverage_probe
```

Aggregate the three existing reports. Status is `PASS` only if all component
statuses are `PASS` and the AT branch-box count equals the Edge-SOC box count.

- [ ] **Step 2: Run target test**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_leaf_relaxation_bundle -v`

Expected: PASS.

### Task 3: Experiment And Evidence Registry

**Files:**
- Create: `experiments/run_leaf_relaxation_bundle.py`
- Create: `results/validation/leaf_relaxation_bundle.md`
- Modify: `src/pst_decomp/readiness_registry.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add experiment runner**

```python
from __future__ import annotations

from pathlib import Path

from pst_decomp.leaf_relaxation_bundle import (
    build_case54_leaf_relaxation_bundle,
    render_leaf_relaxation_bundle_report,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/leaf_relaxation_bundle.md")


def main() -> None:
    bundle = build_case54_leaf_relaxation_bundle(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_leaf_relaxation_bundle_report(bundle), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Generate report**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_leaf_relaxation_bundle.py`

Expected: writes `Status: PASS` and lists all three local evidence gates.

- [ ] **Step 3: Update readiness and project log**

Add an `EvidenceSpec` named `Leaf relaxation evidence bundle` pointing to
`results/validation/leaf_relaxation_bundle.md`, and add one project-log bullet
that explains this bundles local coverage, AT, and Edge-SOC evidence.

### Task 4: Verification And Commit

**Files:**
- All files touched above

- [ ] **Step 1: Run focused tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_leaf_relaxation_bundle tests.test_readiness -v`

Expected: PASS.

- [ ] **Step 2: Run full tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py'`

Expected: all tests pass.

- [ ] **Step 3: Run hygiene checks**

Run: `git diff --check`

Expected: no output and exit 0.

Run: `wc -l src/pst_decomp/leaf_relaxation_bundle.py tests/test_leaf_relaxation_bundle.py experiments/run_leaf_relaxation_bundle.py src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md`

Expected: every touched file stays below 300 lines.

- [ ] **Step 4: Commit scoped changes**

```bash
git add docs/superpowers/plans/2026-07-07-leaf-relaxation-bundle.md
git commit -m "docs: plan leaf relaxation bundle"
git add src/pst_decomp/leaf_relaxation_bundle.py tests/test_leaf_relaxation_bundle.py experiments/run_leaf_relaxation_bundle.py results/validation/leaf_relaxation_bundle.md src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add leaf relaxation evidence bundle"
```

Do not stage `my_python_project/`, which is an intentional independent nested repository.
