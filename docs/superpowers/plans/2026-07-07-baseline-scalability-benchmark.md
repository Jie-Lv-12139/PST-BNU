# Baseline Scalability Benchmark Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a reproducible benchmark report covering no-PST baseline, ablations, and candidate-domain scaling for the 54-node PST workflow.

**Architecture:** Keep the AC solver and siting/sizing optimizer unchanged. Add a small benchmark layer that calls those verified APIs, records candidate counts, convergence/capacity counts, objective values, and elapsed wall time, then renders a Markdown experiment report.

**Tech Stack:** Python standard library, `unittest`, existing 54-node loader and PST siting/sizing API.

---

## File Structure

- Create `src/pst_decomp/benchmarks.py`: benchmark result dataclass, benchmark suite runner, report renderer.
- Create `tests/test_benchmarks.py`: TDD coverage for scenario names, scale candidate counts, and baseline inclusion.
- Create `experiments/run_case54_benchmarks.py`: generates the benchmark report.
- Create `results/validation/case54_benchmarks.md`: generated benchmark artifact.
- Modify `src/pst_decomp/__init__.py`: export benchmark helpers.
- Modify `src/pst_decomp/readiness.py`: point baseline/scalability evidence to the new report while keeping it blocking unless stronger benchmarking arrives.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: record the benchmark milestone and limitations.

## Task 1: Plan Commit

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-baseline-scalability-benchmark.md`

- [ ] **Step 1: Save plan**

Use `apply_patch` and keep the file below 300 lines.

- [ ] **Step 2: Commit plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-baseline-scalability-benchmark.md
git commit -m "docs: plan case54 benchmarks"
```

Expected: local commit succeeds on `feat/pst-siting-sizing`.

## Task 2: Failing Tests

**Files:**
- Create: `tests/test_benchmarks.py`

- [ ] **Step 1: Write failing tests**

The tests should import:

```python
from pst_decomp.benchmarks import (
    BenchmarkResult,
    run_case54_benchmark_suite,
)
```

Required checks:

- The suite includes `no_pst_baseline`, `fixed_site_tap`, `site_ablation`, `siting_sizing`, and `scale_sites_N` rows.
- The no-PST baseline has exactly one candidate and no selected PST site.
- Scale rows have candidate counts that grow with site limit.

- [ ] **Step 2: Verify RED**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_benchmarks -v
```

Expected: fails because `pst_decomp.benchmarks` does not exist.

## Task 3: Implementation

**Files:**
- Create: `src/pst_decomp/benchmarks.py`
- Modify: `src/pst_decomp/__init__.py`

- [ ] **Step 1: Implement dataclass**

Add frozen `BenchmarkResult` with scenario name, site count, size count,
candidate count, convergence counts, best choice, objective, elapsed seconds,
and note.

- [ ] **Step 2: Implement suite runner**

Run:

- `no_pst_baseline`: one fixed AC solve at tap 0.
- `fixed_site_tap`: fixed site `(51, 1)` with the first size option.
- `site_ablation`: first three sites with the first size option.
- `siting_sizing`: first three sites with all size options.
- `scale_sites_N`: all size options with site limits supplied by the caller.

- [ ] **Step 3: Verify GREEN**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_benchmarks -v
```

Expected: all benchmark tests pass.

## Task 4: Report And Readiness Update

**Files:**
- Create: `experiments/run_case54_benchmarks.py`
- Create: `results/validation/case54_benchmarks.md`
- Modify: `src/pst_decomp/readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Generate report**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_case54_benchmarks.py
```

Report status should be `PASS` when the baseline exists, all benchmark rows are finite, and scale candidate counts are monotone.

- [ ] **Step 2: Full verification**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py' -v
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
wc -l src/pst_decomp/benchmarks.py tests/test_benchmarks.py experiments/run_case54_benchmarks.py results/validation/case54_benchmarks.md
git diff --check
```

Expected: tests pass, reports regenerate, files stay below 300 lines, whitespace check is clean.

## Task 5: Commit

**Files:**
- All files touched in Tasks 2-4.

- [ ] **Step 1: Review and commit**

Run:

```bash
git add src/pst_decomp/benchmarks.py tests/test_benchmarks.py experiments/run_case54_benchmarks.py results/validation/case54_benchmarks.md src/pst_decomp/__init__.py src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: benchmark case54 pst variants"
```
