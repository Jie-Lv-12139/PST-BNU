# PST Bridge Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the first PST tap optimization bridge where the master chooses a discrete tap and the subproblem solves an AC-like scalar power-flow equation.

**Architecture:** Keep this milestone dependency-free. Use a two-bus AC-like branch formula with fixed voltage magnitudes and an ideal phase-shifting transformer. The master enumerates tap candidates; the subproblem solves the active-power equation for each fixed tap and reports angle stress, mismatch, and objective.

**Tech Stack:** Python 3.12 standard library, `unittest`, local package under `src/pst_decomp`.

---

## Model

For a tap angle `alpha`, fixed voltage magnitudes, and branch transfer target
`p_target`, the scalar subproblem solves:

```text
p_target = transfer_scale * sin(delta - alpha)
```

where `delta` is the bus angle difference. The objective is:

```text
angle_weight * abs(delta)
+ mismatch_weight * abs(power_flow - p_target)
+ tap_weight * abs(tap)
```

This is intentionally small. It is not a full AC OPF claim; it is the first
interface proof that tap is selected outside the flow solve while the fixed-tap
recourse returns AC-like diagnostics.

## Task 1: Tests First

**Files:**
- Create: `tests/test_pst_tap_bridge.py`

- [ ] **Step 1: Write failing tests**

Tests should assert:

- fixed-tap subproblem reaches the target transfer when feasible;
- master tap optimization equals exhaustive tap enumeration;
- the sample problem selects a nonzero relieving tap;
- infeasible transfer targets are reported as infeasible instead of hidden.

- [ ] **Step 2: Run red tests**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_pst_tap_bridge -v
```

Expected: fail with missing `pst_decomp.pst_toy`.

## Task 2: Implementation

**Files:**
- Create: `src/pst_decomp/pst_toy.py`
- Modify: `src/pst_decomp/__init__.py`

- [ ] **Step 1: Add dataclasses**

Create immutable dataclasses:

- `PSTTapProblem`
- `PSTSubproblemResult`
- `PSTOptimizationResult`

- [ ] **Step 2: Add fixed-tap subproblem solve**

Implement `solve_fixed_tap(problem, tap)` using the arcsine solution when
`abs(p_target / transfer_scale) <= 1`. Return infeasible otherwise.

- [ ] **Step 3: Add master optimization**

Implement `optimize_taps(problem)` by evaluating every tap and selecting the
lowest feasible objective. Implement `enumerate_taps(problem)` for diagnostics.

- [ ] **Step 4: Run green tests**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_pst_tap_bridge -v
```

Expected: all PST bridge tests pass.

## Task 3: Result Artifact

**Files:**
- Create: `experiments/run_pst_bridge_validation.py`
- Create after run: `results/validation/pst_bridge_validation.md`

- [ ] **Step 1: Write runner**

The runner records tap candidates, selected tap, fixed-tap objective, angle,
flow residual, and status.

- [ ] **Step 2: Run and verify**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_pst_bridge_validation.py
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py' -v
```

Expected: report has fewer than 300 lines and all tests pass.

## Task 4: Commit

Run:

```bash
git add docs src tests experiments results
git commit -m "test: validate pst tap bridge"
```

Expected: local commit only.
