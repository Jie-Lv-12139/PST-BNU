# Validation-First Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the first enumerable numerical validation milestone for the decomposition theory.

**Architecture:** Keep the first milestone pure Python and dependency-free. The toy model provides exact enumeration, cut generation, and a small decomposition loop so every generated cut can be checked against exhaustive truth before moving to PST/AC recourse.

**Tech Stack:** Python 3.12 standard library, `unittest`, local package under `src/pst_decomp`.

---

## File Structure

- Create `src/pst_decomp/__init__.py` for package exports.
- Create `src/pst_decomp/toy.py` for dataclasses, exhaustive solver, cut validation, and decomposition loop.
- Create `tests/test_toy_decomposition.py` for TDD coverage of sign conventions, cut validity, and exhaustive agreement.
- Create `experiments/run_toy_validation.py` for a reproducible result artifact.
- Create `results/validation/toy_validation.md` after running the experiment.

## Task 1: Toy Decomposition Tests

**Files:**
- Create: `tests/test_toy_decomposition.py`

- [ ] **Step 1: Write failing tests**

```python
import unittest

from pst_decomp.toy import (
    ToyProblem,
    aggregate_cut,
    all_binary_vectors,
    decompose,
    exhaustive_solve,
    parametric_obbt_lower_cut,
    scenario_cut_at,
    validate_cut,
)


class ToyDecompositionTests(unittest.TestCase):
    def test_parametric_obbt_lower_cut_uses_negative_b_coefficients(self):
        cut = parametric_obbt_lower_cut(b=3.0, b_y=(2.0, -1.0))
        self.assertEqual(cut.coefficients, (-2.0, 1.0))
        self.assertEqual(cut.constant, 3.0)

    def test_scenario_cut_is_valid_for_all_binary_y(self):
        problem = ToyProblem.sample()
        incumbent = (1, 0)
        cut = scenario_cut_at(problem.scenarios[0], incumbent)
        for y in all_binary_vectors(problem.num_first_stage):
            self.assertTrue(validate_cut(cut, y, problem.scenario_value(0, y)))

    def test_aggregate_cut_is_valid_for_all_binary_y(self):
        problem = ToyProblem.sample()
        incumbent = (1, 1)
        cuts = [
            scenario_cut_at(scenario, incumbent)
            for scenario in problem.scenarios
        ]
        agg = aggregate_cut(cuts, problem.worst_probability_vertex(incumbent))
        for y in all_binary_vectors(problem.num_first_stage):
            self.assertTrue(validate_cut(agg, y, problem.risk_value(y)))

    def test_decomposition_matches_exhaustive_truth(self):
        problem = ToyProblem.sample()
        expected = exhaustive_solve(problem)
        result = decompose(problem)
        self.assertEqual(result.best_y, expected.best_y)
        self.assertAlmostEqual(result.objective, expected.objective)
        self.assertTrue(result.all_cuts_valid)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run red test**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_toy_decomposition -v
```

Expected: fail with `ModuleNotFoundError: No module named 'pst_decomp'`.

## Task 2: Minimal Toy Implementation

**Files:**
- Create: `src/pst_decomp/__init__.py`
- Create: `src/pst_decomp/toy.py`

- [ ] **Step 1: Implement package exports**

`src/pst_decomp/__init__.py` exports the public toy API from `toy.py`.

- [ ] **Step 2: Implement immutable dataclasses**

`toy.py` defines `AffineCut`, `Scenario`, `ToyProblem`, `SolveResult`, and
`DecompositionResult` as frozen dataclasses where practical.

- [ ] **Step 3: Implement exact enumeration helpers**

Include:

```python
def all_binary_vectors(width: int) -> tuple[tuple[int, ...], ...]:
    ...

def exhaustive_solve(problem: ToyProblem) -> SolveResult:
    ...
```

- [ ] **Step 4: Implement cut generation and validation**

Include:

```python
def parametric_obbt_lower_cut(b: float, b_y: tuple[float, ...]) -> AffineCut:
    ...

def scenario_cut_at(scenario: Scenario, y: tuple[int, ...]) -> AffineCut:
    ...

def aggregate_cut(cuts: tuple[AffineCut, ...], weights: tuple[float, ...]) -> AffineCut:
    ...

def validate_cut(cut: AffineCut, y: tuple[int, ...], true_value: float) -> bool:
    ...
```

- [ ] **Step 5: Implement decomposition loop**

The loop enumerates master candidates under accumulated aggregate cuts, adds a
new aggregate cut at each incumbent, validates it against all `y`, and stops
when the upper/lower gap is below tolerance.

- [ ] **Step 6: Run green test**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_toy_decomposition -v
```

Expected: 4 tests pass.

## Task 3: Reproducible Toy Result Artifact

**Files:**
- Create: `experiments/run_toy_validation.py`
- Create after run: `results/validation/toy_validation.md`

- [ ] **Step 1: Write experiment runner**

The runner imports `ToyProblem.sample`, `decompose`, and `exhaustive_solve`,
then writes a Markdown report containing:

- exhaustive best `y`;
- decomposition best `y`;
- objective values;
- number of iterations;
- number of generated cuts;
- whether all cuts validated over all `y`.

- [ ] **Step 2: Run experiment**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_toy_validation.py
```

Expected: report written to `results/validation/toy_validation.md`.

- [ ] **Step 3: Verify report and tests**

Run:

```bash
wc -l results/validation/toy_validation.md
PYTHONPATH=src .venv/bin/python -m unittest tests.test_toy_decomposition -v
```

Expected: report has fewer than 300 lines and tests pass.

## Task 4: Commit Verified Milestone

**Files:**
- Stage the new package, tests, experiment, and result artifact.

- [ ] **Step 1: Check status**

Run:

```bash
git status --short
```

- [ ] **Step 2: Commit**

Run:

```bash
git add src tests experiments results
git commit -m "test: validate toy decomposition theory"
```

Expected: local commit only, no remote push.
