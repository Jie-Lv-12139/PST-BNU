# Theory Mainline PST Closure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a user-goal-specific audit proving that the literature theory mainline is covered and that the PST physical patch is validated by a small ring case with a nonzero optimal tap.

**Architecture:** Keep the existing Transactions readiness ledger unchanged. Add a separate closure audit that maps each theory requirement to existing code, tests, and reports, then evaluates the ring AC PST demo directly so the terminal condition is checked independently of publication-readiness gaps.

**Tech Stack:** Python standard library, existing `unittest` pattern, existing Markdown validation reports.

---

### Task 1: Write The Failing Closure Tests

**Files:**
- Create: `tests/test_theory_mainline_closure.py`

- [ ] **Step 1: Add tests for the audit API and report**

```python
import unittest

from pst_decomp.theory_mainline_closure import (
    build_theory_mainline_closure,
    render_theory_mainline_closure_report,
)


class TheoryMainlineClosureTests(unittest.TestCase):
    def test_closure_passes_user_terminal_conditions(self):
        closure = build_theory_mainline_closure()

        self.assertEqual(closure.status, "PASS")
        self.assertEqual(closure.best_tap, -1)
        self.assertNotEqual(closure.best_tap, 0)
        self.assertTrue(closure.has_ring_network)
        self.assertTrue(closure.pst_on_ring)
        self.assertTrue(all(item.status == "PASS" for item in closure.items))

    def test_report_records_sources_patch_and_nonzero_ring_demo(self):
        text = render_theory_mainline_closure_report(build_theory_mainline_closure())

        self.assertIn("Status: PASS", text)
        self.assertIn("Luo-Mehrotra", text)
        self.assertIn("Kocuk", text)
        self.assertIn("phase_shifter_DistFlow.md", text)
        self.assertIn("PST one-stage discrete decision", text)
        self.assertIn("small_ring_ac_pst_nonzero_tap", text)
        self.assertIn("best_tap: `-1`", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify RED**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_theory_mainline_closure -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.theory_mainline_closure'`.

### Task 2: Implement The Closure Audit

**Files:**
- Create: `src/pst_decomp/theory_mainline_closure.py`

- [ ] **Step 1: Add immutable result records**

Create frozen dataclasses `TheoryClosureItem` and `TheoryMainlineClosure`.

- [ ] **Step 2: Build checklist items**

Create PASS items for:

- First-stage master contains only discrete `y` and `eta`.
- Second-stage AC recourse receives fixed first-stage choices.
- Master cuts are valid recourse lower bounds.
- Luo-Mehrotra node dual rows pass strong-duality gates.
- Leaf CGLP and worst-case aggregation are validated.
- Parametric OBBT signs are validated.
- Fixed-incumbent OBBT constants are rejected globally.
- Kocuk lifted minor/SOCP local relaxation evidence passes.
- Spatial leaf boxes cover the branch domain.
- Finite-convergence and partial-tree claims stay scoped.
- PST physical patch: tap is a first-stage discrete decision and fixed tap enters second-stage AC power flow.
- Demo terminal condition: ring network, PST branch in the ring, best tap is nonzero, zero tap is feasible but worse.

- [ ] **Step 3: Evaluate the existing ring demo**

Call `RingACCase.sample()` and `optimize_ring_pst_tap(case)`. Set:

```python
has_ring_network = case.bus_count >= 3 and case.branch_count >= case.bus_count
pst_on_ring = any(branch.has_pst for branch in case.branches)
best_tap = result.best_tap
status = "PASS" if all items pass and demo checks pass else "FAIL"
```

- [ ] **Step 4: Render a Markdown validation report**

The report must include a material passport, source files, checklist table, and demo summary with `best_tap`, `zero_tap_objective`, `has_ring_network`, and `pst_on_ring`.

- [ ] **Step 5: Run GREEN**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_theory_mainline_closure -v`

Expected: PASS.

### Task 3: Add Runner And Documentation Hook

**Files:**
- Create: `experiments/run_theory_mainline_closure.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add runner**

Create a runner that writes `results/validation/theory_mainline_pst_closure.md`.

- [ ] **Step 2: Update project log**

Add one bullet stating that the user-goal closure audit maps the literature theory line to the PST patch and validates the ring/nonzero-tap terminal condition.

- [ ] **Step 3: Generate the report**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_theory_mainline_closure.py`

Expected: writes `results/validation/theory_mainline_pst_closure.md`.

### Task 4: Verify And Commit

**Files:**
- All files above
- Track: `literature/phase_shifter_DistFlow.md`

- [ ] **Step 1: Focused tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_theory_mainline_closure tests.test_ring_ac_pst tests.test_readiness -v`

Expected: PASS.

- [ ] **Step 2: Full tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v`

Expected: PASS.

- [ ] **Step 3: Static checks**

Run: `git diff --check && wc -l src/pst_decomp/theory_mainline_closure.py tests/test_theory_mainline_closure.py experiments/run_theory_mainline_closure.py docs/superpowers/plans/2026-07-07-theory-mainline-pst-closure.md`

Expected: no whitespace errors; new code/test/runner files are under 300 lines.

- [ ] **Step 4: Commit**

```bash
git add docs/superpowers/plans/2026-07-07-theory-mainline-pst-closure.md src/pst_decomp/theory_mainline_closure.py tests/test_theory_mainline_closure.py experiments/run_theory_mainline_closure.py results/validation/theory_mainline_pst_closure.md docs/project_log/2026-07-06-evidence-and-roadmap.md literature/phase_shifter_DistFlow.md
git commit -m "test: add theory mainline pst closure audit"
```

---

## Self-Review

- Spec coverage: The plan covers literature source anchoring, the single PST physical patch, and the required demo terminal condition.
- Placeholder scan: No placeholders remain.
- Type consistency: Test, runner, report, and module names match.
