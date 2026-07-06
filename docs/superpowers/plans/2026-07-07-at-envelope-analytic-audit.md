# AT Envelope Analytic Audit Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace purely sampled confidence for arctangent-envelope planes with a finite analytic candidate audit over each certified 54-node leaf branch box.

**Architecture:** Add a sibling module rather than expanding `at_envelopes.py`, which is already over 200 lines. The module reuses `compute_at_planes`, enumerates all extrema candidates for `atan2(s,c) - plane(c,s)` on a rectangle, checks upper and lower plane violations, and renders a scoped report.

**Tech Stack:** Python standard library, `unittest`, existing `pst_decomp.at_envelopes` and case54 spatial tree helpers.

---

### Task 1: Analytic Audit Red Test

**Files:**
- Create: `tests/test_at_envelope_analytic.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.at_envelope_analytic import (
    build_case54_at_envelope_analytic_probe,
    render_at_envelope_analytic_report,
)


class ATEnvelopeAnalyticTests(unittest.TestCase):
    def test_case54_analytic_candidates_certify_at_planes(self):
        probe = build_case54_at_envelope_analytic_probe(Path("data/54_nodes"))

        self.assertEqual(probe.status, "PASS")
        self.assertEqual(probe.branch_box_count, 10)
        self.assertEqual(probe.plane_count, 40)
        self.assertGreaterEqual(probe.candidate_count, 40 * 4)
        self.assertLessEqual(probe.max_upper_violation, 1e-9)
        self.assertLessEqual(probe.max_lower_violation, 1e-9)

    def test_analytic_report_names_scope_and_limitation(self):
        probe = build_case54_at_envelope_analytic_probe(Path("data/54_nodes"))
        text = render_at_envelope_analytic_report(probe)

        self.assertIn("analytic_arctangent_envelope_candidates", text)
        self.assertIn("not a solver-backed AT/EC node cut", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_at_envelope_analytic -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.at_envelope_analytic'`.

### Task 2: Analytic Audit Module

**Files:**
- Create: `src/pst_decomp/at_envelope_analytic.py`
- Test: `tests/test_at_envelope_analytic.py`

- [ ] **Step 1: Implement candidate enumeration and aggregate audit**

```python
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

from .at_envelopes import ATPlane, compute_at_planes
from .spatial_tree import SpatialTreeLeaf, build_case54_spatial_tree_coverage_probe
```

Add helpers for rectangle corners, edge stationary points, and the optional
interior stationary point of `atan2(s,c)-plane(c,s)`. Aggregate candidate
evaluations across all planes and branch boxes; status is `PASS` when all
upper and lower violations are within tolerance.

- [ ] **Step 2: Run target test**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_at_envelope_analytic -v`

Expected: PASS.

### Task 3: Experiment And Evidence Registry

**Files:**
- Create: `experiments/run_at_envelope_analytic.py`
- Create: `results/validation/at_envelope_analytic.md`
- Modify: `src/pst_decomp/readiness_registry.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add experiment runner**

```python
from __future__ import annotations

from pathlib import Path

from pst_decomp.at_envelope_analytic import (
    build_case54_at_envelope_analytic_probe,
    render_at_envelope_analytic_report,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/at_envelope_analytic.md")


def main() -> None:
    probe = build_case54_at_envelope_analytic_probe(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_at_envelope_analytic_report(probe), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Generate report**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_at_envelope_analytic.py`

Expected: writes `Status: PASS`, `branch_box_count: 10`, and zero violations.

- [ ] **Step 3: Update readiness and project log**

Add an `EvidenceSpec` named `Analytic AT envelope candidate audit` pointing to
`results/validation/at_envelope_analytic.md`, and add one project-log bullet
explaining that the AT envelopes pass finite stationary-point checks.

### Task 4: Verification And Commit

**Files:**
- All files touched above

- [ ] **Step 1: Run focused tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_at_envelope_analytic tests.test_readiness -v`

Expected: PASS.

- [ ] **Step 2: Run full tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py'`

Expected: all tests pass.

- [ ] **Step 3: Run hygiene checks**

Run: `git diff --check`

Expected: no output and exit 0.

Run: `wc -l src/pst_decomp/at_envelope_analytic.py tests/test_at_envelope_analytic.py experiments/run_at_envelope_analytic.py src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md`

Expected: every touched file stays below 300 lines.

- [ ] **Step 4: Commit scoped changes**

```bash
git add docs/superpowers/plans/2026-07-07-at-envelope-analytic-audit.md
git commit -m "docs: plan at envelope analytic audit"
git add src/pst_decomp/at_envelope_analytic.py tests/test_at_envelope_analytic.py experiments/run_at_envelope_analytic.py results/validation/at_envelope_analytic.md src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add at envelope analytic audit"
```

Do not stage `my_python_project/`, which is an intentional independent nested repository.
