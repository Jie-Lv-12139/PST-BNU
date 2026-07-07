# Ring AC Nonzero PST Tap Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a small AC ring-network numerical validation where the optimal PST tap is nonzero, satisfying the updated small-case requirement before relying on 54-node evidence.

**Architecture:** Create a focused 3-bus ring AC power-flow module with one slack bus, two PQ buses, and one PST branch in the loop. Enumerate finite PST taps in the master layer, solve the fixed-tap AC power-flow subproblem by Newton iterations, and render a validation report showing the ring topology, transmission-style branch parameters, nonzero best tap, and zero-tap comparison.

**Tech Stack:** Python standard library only, existing test/report patterns, `unittest`, Markdown validation reports.

---

### Task 1: Failing Ring Case Test

**Files:**
- Create: `tests/test_ring_ac_pst.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest

from pst_decomp.ring_ac_pst import (
    RingACCase,
    optimize_ring_pst_tap,
    render_ring_ac_pst_report,
)


class RingACPSTTests(unittest.TestCase):
    def test_ring_case_selects_nonzero_tap(self):
        case = RingACCase.sample()
        result = optimize_ring_pst_tap(case)

        zero = next(item for item in result.candidates if item.tap == 0)

        self.assertEqual(result.status, "optimal")
        self.assertEqual(case.branch_count, 3)
        self.assertEqual(case.bus_count, 3)
        self.assertEqual(result.best_tap, -1)
        self.assertNotEqual(result.best_tap, 0)
        self.assertLess(result.objective, zero.objective)
        self.assertLessEqual(result.max_residual, 1e-8)
        self.assertTrue(all(item.status == "converged" for item in result.candidates))

    def test_report_names_ring_and_nonzero_scope(self):
        result = optimize_ring_pst_tap(RingACCase.sample())
        text = render_ring_ac_pst_report(result)

        self.assertIn("small_ring_ac_pst_nonzero_tap", text)
        self.assertIn("ring network", text)
        self.assertIn("best_tap: `-1`", text)
        self.assertIn("zero_tap_objective", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_ring_ac_pst -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.ring_ac_pst'`.

### Task 2: Ring AC PST Module

**Files:**
- Create: `src/pst_decomp/ring_ac_pst.py`

- [ ] **Step 1: Define dataclasses**

Define frozen dataclasses:

```python
class RingBranch:
    from_bus: int
    to_bus: int
    r: float
    x: float
    has_pst: bool = False
```

```python
class RingACCase:
    branches: tuple[RingBranch, ...]
    pq_loads: dict[int, tuple[float, float]]
    tap_values: tuple[int, ...]
    step_deg: float
    tap_weight: float
    loss_weight: float
    angle_weight: float
    voltage_weight: float
```

`RingACCase.sample()` must return a 3-branch loop `(0,1)`, `(1,2)`, `(2,0)` with transmission-style impedances and a PST on `(0,1)`.

- [ ] **Step 2: Implement fixed-tap AC solve**

Use Newton iterations for variables `(theta_1, theta_2, vm_1, vm_2)`. The slack bus is `1.0∠0`. Power mismatch uses the same convention as existing AC modules: `injection + load = 0` for PQ buses. Support negative loads for net generation at bus 2.

- [ ] **Step 3: Implement finite master enumeration**

`optimize_ring_pst_tap(case)` enumerates all taps, filters converged candidates, and selects minimum objective by `(objective, abs(tap), tap)`.

The sample objective should combine positive real loss, mean absolute PQ angle, voltage deviation, and tap penalty. It must select tap `-1`, while tap `0` remains feasible but worse.

- [ ] **Step 4: Render report**

Render `small_ring_ac_pst_nonzero_tap`, ring topology, selected tap, zero-tap objective, and candidate table.

- [ ] **Step 5: Run tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_ring_ac_pst -v`

Expected: PASS.

### Task 3: Runner, Readiness, And Docs

**Files:**
- Create: `experiments/run_ring_ac_pst_validation.py`
- Modify: `src/pst_decomp/readiness_registry_core.py`
- Modify: `tests/test_readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add runner**

Create a runner that writes `results/validation/ring_ac_pst_validation.md`.

- [ ] **Step 2: Register evidence**

Add `Small ring AC PST nonzero tap` pointing to the new report. Add a readiness assertion for the same requirement.

- [ ] **Step 3: Update project log**

Add one bullet stating that the small numerical validation is now a ring network and selects a nonzero PST tap.

- [ ] **Step 4: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_ring_ac_pst_validation.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

Expected: both commands write reports.

### Task 4: Verification And Commit

**Files:**
- All files above

- [ ] **Step 1: Focused tests**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_ring_ac_pst tests.test_readiness -v
```

Expected: PASS.

- [ ] **Step 2: Static checks**

Run:

```bash
git diff --check
wc -l src/pst_decomp/ring_ac_pst.py tests/test_ring_ac_pst.py experiments/run_ring_ac_pst_validation.py
```

Expected: no whitespace errors; each new source/test/runner file is under 300 lines.

- [ ] **Step 3: Full tests**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
```

Expected: PASS.

- [ ] **Step 4: Commit**

```bash
git add docs/superpowers/plans/2026-07-07-ring-ac-nonzero-pst-tap.md
git commit -m "docs: plan ring ac nonzero pst tap"
git add src/pst_decomp/ring_ac_pst.py tests/test_ring_ac_pst.py experiments/run_ring_ac_pst_validation.py results/validation/ring_ac_pst_validation.md src/pst_decomp/readiness_registry_core.py tests/test_readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add ring ac nonzero pst tap"
```

---

## Self-Review

- Spec coverage: The plan directly addresses the updated requirement for a small ring network with nonzero optimal PST tap before large-case claims.
- Placeholder scan: No placeholders, TODOs, or vague implementation steps remain.
- Type consistency: Function names, module names, report path, and registry requirement names match across tasks.
