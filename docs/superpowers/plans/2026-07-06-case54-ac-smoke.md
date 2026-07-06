# 54-Node AC Smoke Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Run a bounded 54-node AC power-flow smoke experiment with discrete PST tap enumeration.

**Architecture:** Use the staged 54-node CSV/YAML data and a dependency-free multi-bus AC power-flow solver. Source nodes are fixed-voltage buses, non-source nodes are PQ buses, and one selected branch can receive an ideal phase-shifting transformer tap in the Y-bus off-diagonal terms.

**Tech Stack:** Python 3.12 standard library, `unittest`, local package under `src/pst_decomp`.

---

## Scope

This is a smoke milestone, not the final 54-node optimization claim. It must:

- parse the full 54-node topology;
- build a Y-bus from branch lengths and impedance parameters;
- solve a scaled-load AC power flow for all nodes;
- enumerate a finite tap set on one source-adjacent branch;
- generate a report with convergence, residual, losses, voltage range, and tap selection.

The load scale is intentionally bounded so numerical convergence tests the
pipeline before pursuing heavier full-load experiments.

## Task 1: Tests First

**Files:**
- Create: `tests/test_case54_ac_smoke.py`

- [ ] **Step 1: Write failing tests**

Test behaviors:

- the Y-bus has size `54 x 54`;
- fixed-tap 54-node AC smoke converges at bounded load scale;
- the fixed-tap residual is below tolerance;
- tap enumeration returns one result per tap;
- the tap optimizer returns an admissible tap and a converged candidate.

- [ ] **Step 2: Run red tests**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_case54_ac_smoke -v
```

Expected: fail with `ModuleNotFoundError: No module named 'pst_decomp.case54_ac'`.

## Task 2: Implementation

**Files:**
- Create: `src/pst_decomp/case54_ac.py`
- Modify: `src/pst_decomp/__init__.py`

- [ ] **Step 1: Add dataclasses**

Define:

- `Case54ACConfig`
- `Case54ACResult`
- `Case54TapOptimizationResult`

- [ ] **Step 2: Build Y-bus**

Use:

```text
r_pu = R_PER_KILO * length_km * LINE_LENGTHS_TIMES / Z_BASE
x_pu = X_PER_KILO * length_km * LINE_LENGTHS_TIMES / Z_BASE
y = 1 / (r_pu + j x_pu)
```

For a PST on the selected branch:

```text
Yff += y
Ytt += y
Yft += -y * exp(+j alpha)
Ytf += -y * exp(-j alpha)
```

- [ ] **Step 3: Solve fixed-tap AC smoke**

Use Newton iterations over non-source bus angles and voltage magnitudes. Use
finite-difference Jacobian and a dense linear solver implemented in pure Python.

- [ ] **Step 4: Optimize tap**

Evaluate every configured tap and select the converged result with minimum:

```text
loss_weight * loss
+ voltage_weight * voltage_deviation
+ angle_weight * mean_abs_angle
+ tap_weight * abs(tap)
```

## Task 3: Result Artifact

**Files:**
- Create: `experiments/run_case54_ac_smoke.py`
- Create after run: `results/validation/case54_ac_smoke.md`

- [ ] **Step 1: Write runner**

The report records configuration, selected branch, best tap, residual, voltage
range, total loss, mean angle, and candidate table.

- [ ] **Step 2: Verify**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_case54_ac_smoke.py
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py' -v
```

Expected: all tests pass and report is under 300 lines.

## Task 4: Commit

Run:

```bash
git add docs src tests experiments results
git commit -m "test: run 54 node ac smoke"
```

Expected: local commit only.
