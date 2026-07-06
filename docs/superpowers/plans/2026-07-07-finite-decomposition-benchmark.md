# Finite Decomposition Benchmark Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a reproducible finite-master decomposition benchmark that verifies AC subproblem results against exhaustive site/size/tap enumeration.

**Architecture:** Keep the existing AC and siting/sizing solvers as the numerical oracle. Add a decomposition layer that selects one finite master candidate at a time, solves the fixed-choice AC subproblem, records a finite no-good/optimality cut trace, and proves exactness by matching exhaustive enumeration over the same domain.

**Tech Stack:** Python standard library, `unittest`, existing 54-node loader and PST siting/sizing API.

---

## File Structure

- Create `src/pst_decomp/decomposition_benchmark.py`: candidate schema, trace rows, decomposition runner, report renderer.
- Create `tests/test_decomposition_benchmark.py`: TDD coverage for exhaustive match, trace length, and cut records.
- Create `experiments/run_decomposition_benchmark.py`: generates the validation report.
- Create `results/validation/decomposition_benchmark.md`: generated decomposition artifact.
- Modify `src/pst_decomp/__init__.py`: export public helpers.
- Modify `src/pst_decomp/readiness.py`: record decomposition benchmark evidence as partial/PASS.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: record limits and next full branch-and-cut need.

## Task 1: Plan Commit

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-finite-decomposition-benchmark.md`

- [ ] **Step 1: Save plan**

Use `apply_patch`; keep the file below 300 lines.

- [ ] **Step 2: Commit plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-finite-decomposition-benchmark.md
git commit -m "docs: plan finite decomposition benchmark"
```

Expected: local commit succeeds on `feat/pst-siting-sizing`.

## Task 2: Failing Tests

**Files:**
- Create: `tests/test_decomposition_benchmark.py`

- [ ] **Step 1: Write failing tests**

Import:

```python
from pst_decomp.decomposition_benchmark import (
    DecompositionBenchmarkResult,
    run_finite_decomposition_benchmark,
)
```

Required checks:

- The decomposition status is `optimal`.
- The selected site/size/tap and objective match exhaustive `optimize_siting_sizing`.
- The trace has one row per finite candidate in the tested domain.
- Every trace row contains a cut type in `{"no_good", "incumbent"}`.

- [ ] **Step 2: Verify RED**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_decomposition_benchmark -v
```

Expected: fails because `pst_decomp.decomposition_benchmark` does not exist.

## Task 3: Implementation

**Files:**
- Create: `src/pst_decomp/decomposition_benchmark.py`
- Modify: `src/pst_decomp/__init__.py`

- [ ] **Step 1: Implement result dataclasses**

Use frozen dataclasses for trace rows and final result. Include candidate count,
iteration count, best choice, best objective, exhaustive objective, and gap.

- [ ] **Step 2: Implement runner**

For deterministic finite master order, expand sites/sizes/taps and sort by
`install_cost`, `abs(tap)`, site, size name, and tap. For each candidate, solve
the AC subproblem through the existing siting/sizing API on a singleton domain,
record the evaluated objective, update incumbent, and append cut type.

- [ ] **Step 3: Verify GREEN**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_decomposition_benchmark -v
```

Expected: tests pass.

## Task 4: Report And Readiness Update

**Files:**
- Create: `experiments/run_decomposition_benchmark.py`
- Create: `results/validation/decomposition_benchmark.md`
- Modify: `src/pst_decomp/readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Generate report**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_decomposition_benchmark.py
```

Report status should be `PASS` when decomposition and exhaustive enumeration
select the same objective and candidate over the same finite domain.

- [ ] **Step 2: Full verification**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py' -v
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
wc -l src/pst_decomp/decomposition_benchmark.py tests/test_decomposition_benchmark.py experiments/run_decomposition_benchmark.py results/validation/decomposition_benchmark.md
git diff --check
```

Expected: tests pass, reports regenerate, files stay below 300 lines, whitespace check is clean.

## Task 5: Commit

**Files:**
- All files touched in Tasks 2-4.

- [ ] **Step 1: Review and commit**

Run:

```bash
git add src/pst_decomp/decomposition_benchmark.py tests/test_decomposition_benchmark.py experiments/run_decomposition_benchmark.py results/validation/decomposition_benchmark.md src/pst_decomp/__init__.py src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: validate finite decomposition benchmark"
```
