# Conic Solver Availability Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a reproducible dependency gate that records whether the current Python environment can run a solver-backed SOCP node relaxation.

**Architecture:** Create a tiny audit module that checks import availability for candidate conic/SOCP solver stacks and reports whether any usable path is present. This does not install dependencies; it makes the current blocker explicit before claiming solver-backed branch-and-cut closure.

**Tech Stack:** Python standard library `importlib`, existing Markdown validation-report pattern, `unittest`.

---

## File Structure

- Create `tests/test_conic_solver_availability.py`: RED/GREEN tests for fake present/missing solver stacks and report wording.
- Create `src/pst_decomp/conic_solver_availability.py`: solver candidate specs, import audit, current environment builder, report renderer.
- Create `experiments/run_conic_solver_availability.py`: writes the generated validation report.
- Create `results/validation/conic_solver_availability.md`: generated report for current `.venv`.
- Modify `src/pst_decomp/readiness_registry_relaxation.py`: add dependency-gate evidence row.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: add one project-log bullet.
- Regenerate `results/validation/trans_readiness_audit.md`.

## Task 1: Failing Tests

**Files:**
- Create: `tests/test_conic_solver_availability.py`

- [ ] **Step 1: Write tests first**

```python
import unittest

from pst_decomp.conic_solver_availability import (
    SolverCandidate,
    audit_solver_candidates,
    render_conic_solver_availability_report,
)


class ConicSolverAvailabilityTests(unittest.TestCase):
    def test_marks_missing_when_no_candidate_imports(self):
        candidates = (SolverCandidate("cvxpy", ("cvxpy",)),)
        audit = audit_solver_candidates(candidates, importer=lambda _name: False)

        self.assertEqual(audit.status, "MISSING")
        self.assertEqual(audit.available_candidate_count, 0)

    def test_marks_pass_when_a_candidate_imports(self):
        candidates = (
            SolverCandidate("cvxpy+clarabel", ("cvxpy", "clarabel")),
            SolverCandidate("gurobipy", ("gurobipy",)),
        )
        audit = audit_solver_candidates(
            candidates,
            importer=lambda name: name in {"cvxpy", "clarabel"},
        )

        self.assertEqual(audit.status, "PASS")
        self.assertEqual(audit.available_candidate_count, 1)

    def test_report_names_scope_and_limitation(self):
        audit = audit_solver_candidates(
            (SolverCandidate("cvxpy", ("cvxpy",)),),
            importer=lambda _name: False,
        )
        text = render_conic_solver_availability_report(audit)

        self.assertIn("solver_dependency_gate", text)
        self.assertIn("does not install dependencies", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Verify RED**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_conic_solver_availability -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.conic_solver_availability'`.

## Task 2: Audit Module

**Files:**
- Create: `src/pst_decomp/conic_solver_availability.py`

- [ ] **Step 1: Implement dataclasses**

Define:
- `SolverCandidate(name, modules)`
- `SolverAvailabilityRow(name, modules, available)`
- `ConicSolverAvailabilityAudit(status, candidate_count, available_candidate_count, rows)`

- [ ] **Step 2: Implement audit and report**

`audit_solver_candidates(candidates, importer)` should mark a candidate available only when all listed modules import. `build_current_conic_solver_availability()` should check `cvxpy+clarabel`, `cvxpy+scs`, `cvxpy+ecos`, `scipy`, and `gurobipy`.

- [ ] **Step 3: Verify GREEN**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_conic_solver_availability -v`

Expected: PASS.

## Task 3: Experiment Report

**Files:**
- Create: `experiments/run_conic_solver_availability.py`
- Create: `results/validation/conic_solver_availability.md`

- [ ] **Step 1: Add runner**

```python
from pathlib import Path

from pst_decomp.conic_solver_availability import (
    build_current_conic_solver_availability,
    render_conic_solver_availability_report,
)

OUTPUT = Path("results/validation/conic_solver_availability.md")

def main() -> None:
    audit = build_current_conic_solver_availability()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_conic_solver_availability_report(audit), encoding="utf-8")
    print(f"wrote {OUTPUT}")

if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Generate current-environment report**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_conic_solver_availability.py`

Expected: report records the actual current status, likely `MISSING` in this `.venv`.

## Task 4: Readiness And Verification

**Files:**
- Modify: `src/pst_decomp/readiness_registry_relaxation.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Register the evidence**

Add an `EvidenceSpec` named `Conic solver availability gate` pointing to `results/validation/conic_solver_availability.md`; note that current solver-backed SOCP closure requires a conic-capable dependency path.

- [ ] **Step 2: Regenerate readiness**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py`

- [ ] **Step 3: Verify focused and full tests**

Run:
- `PYTHONPATH=src .venv/bin/python -m unittest tests.test_conic_solver_availability tests.test_readiness -v`
- `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v`
- `git diff --check`
- `wc -l src/pst_decomp/conic_solver_availability.py tests/test_conic_solver_availability.py experiments/run_conic_solver_availability.py src/pst_decomp/readiness_registry_relaxation.py docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 4: Commit**

```bash
git add src/pst_decomp/conic_solver_availability.py tests/test_conic_solver_availability.py experiments/run_conic_solver_availability.py results/validation/conic_solver_availability.md src/pst_decomp/readiness_registry_relaxation.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add conic solver availability gate"
```
