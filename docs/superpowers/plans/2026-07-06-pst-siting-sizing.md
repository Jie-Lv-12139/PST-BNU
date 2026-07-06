# PST Siting Sizing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a first numerical PST siting/sizing prototype on the 54-node case after fixed-site tap optimization has passed.

**Architecture:** Keep the 54-node AC subproblem in `case54_ac.py`. Add a separate finite-discrete master layer that enumerates candidate PST sites, size options, and tap values, then calls the fixed-tap AC solver as the subproblem. This is not yet branch-and-cut; it is a trusted numerical oracle for later decomposition and siting work.

**Tech Stack:** Python standard library, `unittest`, existing local 54-node CSV/YAML loader.

---

## File Structure

- Create `src/pst_decomp/pst_siting.py`: dataclasses and enumeration optimizer for site, size, and tap.
- Create `tests/test_pst_siting.py`: red/green tests for candidates, selected result, and objective consistency.
- Create `experiments/run_pst_siting_validation.py`: report generator for the numerical siting/sizing milestone.
- Create `results/validation/pst_siting_validation.md`: generated result report.
- Modify `src/pst_decomp/__init__.py`: export the new public API.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: record scope and limitations.

## Task 1: Plan Commit

**Files:**
- Create: `docs/superpowers/plans/2026-07-06-pst-siting-sizing.md`

- [ ] **Step 1: Save this plan**

Use `apply_patch` so the write stays reviewable and below the 300-line single-write limit.

- [ ] **Step 2: Commit the plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-06-pst-siting-sizing.md
git commit -m "docs: plan pst siting sizing"
```

Expected: local commit succeeds; no remote push.

## Task 2: Failing Tests

**Files:**
- Create: `tests/test_pst_siting.py`

- [ ] **Step 1: Write the failing tests**

Tests should import the wished-for API:

```python
from pst_decomp.pst_siting import (
    PSTSizeOption,
    default_case54_candidate_sites,
    default_case54_size_options,
    enumerate_siting_sizing,
    optimize_siting_sizing,
)
```

Required behaviors:

- `default_case54_candidate_sites(case, limit=3)` returns exactly three existing branch endpoint pairs.
- `default_case54_size_options()` includes at least two size options with different phase-step/tap-domain choices.
- `enumerate_siting_sizing(case, sites, sizes)` returns one converged candidate per site/size/tap combination for the smoke domain.
- `optimize_siting_sizing(case, sites, sizes)` chooses the minimum objective candidate and exposes `best_site`, `best_size_name`, and `best_tap`.

- [ ] **Step 2: Run the targeted test and verify RED**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_pst_siting -v
```

Expected: fails because `pst_decomp.pst_siting` does not exist.

## Task 3: Minimal Implementation

**Files:**
- Create: `src/pst_decomp/pst_siting.py`
- Modify: `src/pst_decomp/__init__.py`

- [ ] **Step 1: Add dataclasses**

Implement:

```python
@dataclass(frozen=True)
class PSTSizeOption:
    name: str
    tap_values: tuple[int, ...]
    step_deg: float
    install_cost: float
```

Also add `PSTSitingSizingCandidate` and `PSTSitingSizingResult`.

- [ ] **Step 2: Add default finite domains**

Use a deterministic branch ranking from the loaded case. Start with branch endpoint pairs, excluding duplicate pairs and degenerate entries. Provide compact smoke defaults so tests stay fast.

- [ ] **Step 3: Add enumeration and optimizer**

For each site, size, and tap:

```python
config = Case54ACConfig.smoke(tap_values=size.tap_values)
config = replace(config, pst_from_node=site[0], pst_to_node=site[1], step_deg=size.step_deg)
flow = solve_case54_fixed_tap(case, config, tap)
objective = flow.objective + size.install_cost
```

Choose the lowest objective among converged candidates.

- [ ] **Step 4: Run targeted tests and verify GREEN**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_pst_siting -v
```

Expected: all new tests pass.

## Task 4: Numerical Report

**Files:**
- Create: `experiments/run_pst_siting_validation.py`
- Create: `results/validation/pst_siting_validation.md`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Generate report**

The report should include candidate count, size options, selected site, selected size, selected tap, objective, residual, and a candidate table.

- [ ] **Step 2: Run full verification**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py' -v
PYTHONPATH=src .venv/bin/python experiments/run_pst_siting_validation.py
wc -l src/pst_decomp/pst_siting.py tests/test_pst_siting.py experiments/run_pst_siting_validation.py results/validation/pst_siting_validation.md
git diff --check
```

Expected: tests pass, report status is `PASS`, line counts stay below 300 for each touched file, and whitespace check is clean.

## Task 5: Commit

**Files:**
- All files changed in Tasks 2-4.

- [ ] **Step 1: Review status**

Run:

```bash
git status --short
git diff --stat
```

- [ ] **Step 2: Commit**

Run:

```bash
git add src/pst_decomp/pst_siting.py tests/test_pst_siting.py experiments/run_pst_siting_validation.py results/validation/pst_siting_validation.md src/pst_decomp/__init__.py docs/project_log/2026-07-06-evidence-and-roadmap.md
git commit -m "test: validate pst siting sizing"
```

Expected: local commit succeeds; remote remains untouched.

## Task 6: Capacity-Constrained Size Gate

**Files:**
- Modify: `tests/test_pst_siting.py`
- Modify: `src/pst_decomp/case54_ac.py`
- Modify: `src/pst_decomp/pst_siting.py`
- Modify: `experiments/run_pst_siting_validation.py`
- Modify: `results/validation/pst_siting_validation.md`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Write the failing test**

Add a test where two size options have the same tap domain and install cost, but
the smaller option has an unrealistically low `rating_mva`. Expected behavior:
the small option reports `capacity_violation`, and the optimizer selects the
larger rating.

- [ ] **Step 2: Run test to verify RED**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_pst_siting -v
```

Expected: fails because candidates do not expose `pst_flow_mva` and capacity
violations are not enforced yet.

- [ ] **Step 3: Implement minimal capacity calculation**

Expose solved voltage state from `Case54ACResult`, compute the apparent MVA on
the PST branch in `pst_siting.py`, set status to `capacity_violation` when the
candidate exceeds `size.rating_mva`, and exclude those candidates from the
optimizer's feasible set.

- [ ] **Step 4: Verify and commit**

Run the targeted tests, full tests, report generator, line-count check, and
`git diff --check`. Commit with:

```bash
git commit -m "test: enforce pst size capacity"
```
