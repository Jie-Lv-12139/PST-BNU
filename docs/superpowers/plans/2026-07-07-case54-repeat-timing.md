# Case54 Repeat Timing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add repeated timing and stability evidence for the case54 PST benchmark suite.

**Architecture:** Create `src/pst_decomp/benchmark_repeats.py` instead of extending `__init__.py`, which is close to the 300-line limit. The module repeatedly runs the existing benchmark suite, aggregates timing and objective stability by scenario, renders a report, and records the new evidence in readiness.

**Tech Stack:** Python standard library, `unittest`, existing case54 benchmark helpers.

---

### Task 1: Red Tests For Repeat Timing

**Files:**
- Create: `tests/test_benchmark_repeats.py`

- [ ] **Step 1: Write failing tests**

```python
import unittest
from pathlib import Path

from pst_decomp.benchmark_repeats import (
    render_repeated_benchmark_report,
    run_repeated_case54_benchmarks,
)
from pst_decomp.case54 import load_case54
from pst_decomp.pst_siting import PSTSizeOption


class RepeatedBenchmarkTests(unittest.TestCase):
    def test_repeated_benchmark_records_stable_objectives(self):
        case = load_case54(Path("data/54_nodes"))
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0),)

        report = run_repeated_case54_benchmarks(
            case,
            repeat_count=2,
            site_limits=(1,),
            sizes=sizes,
        )

        self.assertEqual(report.status, "PASS")
        self.assertEqual(report.repeat_count, 2)
        self.assertTrue(report.summaries)
        self.assertEqual(report.unstable_objective_count, 0)
        self.assertTrue(all(row.run_count == 2 for row in report.summaries))

    def test_repeated_benchmark_report_names_repeat_timing_scope(self):
        case = load_case54(Path("data/54_nodes"))
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0),)
        result = run_repeated_case54_benchmarks(
            case,
            repeat_count=2,
            site_limits=(1,),
            sizes=sizes,
        )
        text = render_repeated_benchmark_report(result)

        self.assertIn("repeat_timing", text)
        self.assertIn("not a rigorous performance proof", text)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_benchmark_repeats -v`

Expected: fails because `pst_decomp.benchmark_repeats` is not importable.

### Task 2: Minimal Repeat Timing Implementation

**Files:**
- Create: `src/pst_decomp/benchmark_repeats.py`

- [ ] **Step 1: Implement repeat aggregation**

Implement:
- `BenchmarkTimingSummary`
- `RepeatedBenchmarkReport`
- `run_repeated_case54_benchmarks(case, repeat_count=3, site_limits=(1, 3), sizes=None, tolerance=1e-9)`

Aggregate elapsed seconds and objective spread for each scenario. Mark status `PASS` when every scenario has all repeats and objective spread is below tolerance.

- [ ] **Step 2: Implement report renderer**

Render a Markdown report with material passport scope `repeat_timing`, a timing table, unstable objective count, and limitation `not a rigorous performance proof`.

- [ ] **Step 3: Run targeted tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_benchmark_repeats -v`

Expected: all repeat benchmark tests pass.

### Task 3: Report And Readiness

**Files:**
- Create: `experiments/run_case54_repeat_timing.py`
- Create: `results/validation/case54_repeat_timing.md`
- Modify: `src/pst_decomp/readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add script**

Create a script that writes `results/validation/case54_repeat_timing.md`.

- [ ] **Step 2: Add readiness row**

Add `Repeated case54 benchmark timing` as `partial`, blocking, evidence file `results/validation/case54_repeat_timing.md`.

- [ ] **Step 3: Add project log note**

Record that repeat timing and objective-stability evidence has been added while broader external-case benchmarking remains open.

- [ ] **Step 4: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_case54_repeat_timing.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

Expected: both scripts write reports, and readiness remains `not_ready_for_trans_submission`.

### Task 4: Verification And Commit

**Files:**
- All files changed above

- [ ] **Step 1: Run full tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py' -v`

Expected: all tests pass.

- [ ] **Step 2: Run hygiene checks**

Run:

```bash
git diff --check
rg -n "TO""DO|FIX""ME|SEC""RET|API""_KEY|PASS""WORD|TO""KEN" src tests experiments docs results .gitignore
```

Expected: `git diff --check` exits 0; `rg` has no output.

- [ ] **Step 3: Commit**

```bash
git add docs/superpowers/plans/2026-07-07-case54-repeat-timing.md src/pst_decomp/benchmark_repeats.py tests/test_benchmark_repeats.py experiments/run_case54_repeat_timing.py results/validation/case54_repeat_timing.md src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add case54 repeat timing evidence"
```
