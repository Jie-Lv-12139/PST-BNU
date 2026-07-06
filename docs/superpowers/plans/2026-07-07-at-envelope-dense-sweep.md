# AT Envelope Dense Sweep Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a denser numerical stress sweep for local arctangent-envelope planes on all 54-node certified leaf branch boxes.

**Architecture:** Keep `at_envelopes.py` unchanged because it is already over 200 lines. Add a small sibling module that reuses `compute_at_planes` and `validate_at_planes` with a higher sample density, then renders a scoped validation report.

**Tech Stack:** Python standard library, `unittest`, existing `pst_decomp.at_envelopes` helpers and case54 spatial tree data.

---

### Task 1: Dense Sweep Red Test

**Files:**
- Create: `tests/test_at_envelope_dense.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.at_envelope_dense import (
    build_case54_at_envelope_dense_probe,
    render_at_envelope_dense_report,
)


class ATEnvelopeDenseTests(unittest.TestCase):
    def test_case54_dense_sweep_passes_with_more_samples(self):
        probe = build_case54_at_envelope_dense_probe(
            Path("data/54_nodes"),
            samples=41,
        )

        self.assertEqual(probe.status, "PASS")
        self.assertEqual(probe.branch_box_count, 10)
        self.assertEqual(probe.sample_count, 10 * 41 * 41)
        self.assertLessEqual(probe.max_upper_violation, 1e-9)
        self.assertLessEqual(probe.max_lower_violation, 1e-9)

    def test_dense_report_names_scope_and_limitation(self):
        probe = build_case54_at_envelope_dense_probe(
            Path("data/54_nodes"),
            samples=21,
        )
        text = render_at_envelope_dense_report(probe)

        self.assertIn("dense_arctangent_envelope_sweep", text)
        self.assertIn("not an analytic global AT/EC proof", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_at_envelope_dense -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.at_envelope_dense'`.

### Task 2: Dense Sweep Module

**Files:**
- Create: `src/pst_decomp/at_envelope_dense.py`
- Test: `tests/test_at_envelope_dense.py`

- [ ] **Step 1: Implement the dense probe and renderer**

```python
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .at_envelopes import compute_at_planes, validate_at_planes
from .spatial_tree import build_case54_spatial_tree_coverage_probe
```

Add a frozen dataclass with status, sample density, branch box count, sample
count, plane count, and max upper/lower violations. Iterate over all case54
leaf branch boxes, compute local planes, validate with the requested `samples`,
and aggregate the maximum violations.

- [ ] **Step 2: Run target test**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_at_envelope_dense -v`

Expected: PASS.

### Task 3: Experiment And Evidence Registry

**Files:**
- Create: `experiments/run_at_envelope_dense.py`
- Create: `results/validation/at_envelope_dense.md`
- Modify: `src/pst_decomp/readiness_registry.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add experiment runner**

```python
from __future__ import annotations

from pathlib import Path

from pst_decomp.at_envelope_dense import (
    build_case54_at_envelope_dense_probe,
    render_at_envelope_dense_report,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/at_envelope_dense.md")


def main() -> None:
    probe = build_case54_at_envelope_dense_probe(DATA_DIR, samples=41)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_at_envelope_dense_report(probe), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Generate report**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_at_envelope_dense.py`

Expected: writes `Status: PASS`, `sample_count: 16810`, and zero reported violations.

- [ ] **Step 3: Update readiness and project log**

Add an `EvidenceSpec` named `Dense AT envelope stress sweep` pointing to
`results/validation/at_envelope_dense.md`, and add one project-log bullet
explaining that AT planes pass a denser grid across all 54-node leaf boxes.

### Task 4: Verification And Commit

**Files:**
- All files touched above

- [ ] **Step 1: Run focused tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_at_envelope_dense tests.test_readiness -v`

Expected: PASS.

- [ ] **Step 2: Run full tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py'`

Expected: all tests pass.

- [ ] **Step 3: Run hygiene checks**

Run: `git diff --check`

Expected: no output and exit 0.

Run: `wc -l src/pst_decomp/at_envelope_dense.py tests/test_at_envelope_dense.py experiments/run_at_envelope_dense.py src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md`

Expected: every touched file stays below 300 lines.

- [ ] **Step 4: Commit scoped changes**

```bash
git add docs/superpowers/plans/2026-07-07-at-envelope-dense-sweep.md
git commit -m "docs: plan at envelope dense sweep"
git add src/pst_decomp/at_envelope_dense.py tests/test_at_envelope_dense.py experiments/run_at_envelope_dense.py results/validation/at_envelope_dense.md src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add at envelope dense sweep"
```

Do not stage `my_python_project/`, which is an intentional independent nested repository.
