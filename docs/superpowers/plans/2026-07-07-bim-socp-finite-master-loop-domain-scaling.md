# BIM SOCP Finite Master Loop Domain Scaling Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Verify that the BIM/SOCP lower-bound finite master loop still closes when the 54-node PST site domain is expanded from the small 2-site smoke domain to benchmark-scale site limits.

**Architecture:** Reuse `run_case54_bim_socp_finite_master_loop` as the single-domain closure primitive. A new scaling module will run site limits `(2, 3, 6)`, aggregate candidate counts, evaluated/pruned counts, best site/size/tap choices, and optimality gaps, then render a validation report that records valid finite-domain closure and weak pruning.

**Tech Stack:** Python standard library dataclasses/pathlib, existing Clarabel-backed BIM/SOCP audit modules, `unittest`, Markdown validation reports.

---

### Task 1: Domain Scaling Test

**Files:**
- Create: `tests/test_bim_socp_finite_master_loop_domain_scaling.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from pst_decomp.bim_socp_finite_master_loop_domain_scaling import (
    render_bim_socp_finite_master_loop_domain_scaling_report,
    run_case54_bim_socp_finite_master_loop_domain_scaling,
)


class BIMSOCFiniteMasterLoopDomainScalingTests(unittest.TestCase):
    def test_lower_bound_master_loop_closes_as_site_domain_expands(self):
        result = run_case54_bim_socp_finite_master_loop_domain_scaling(
            Path("data/54_nodes"),
            site_limits=(2, 3, 6),
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.site_limit_count, 3)
        self.assertEqual(result.pass_count, result.site_limit_count)
        self.assertEqual(result.max_optimality_gap, 0.0)
        self.assertEqual(result.rows[-1].site_limit, 6)
        self.assertEqual(result.rows[-1].candidate_count, 48)
        self.assertEqual(result.rows[-1].best_site, (51, 1))
        self.assertEqual(result.rows[-1].best_size_name, "small-angle")
        self.assertEqual(result.rows[-1].best_tap, 0)
        self.assertGreater(result.total_evaluated_count, 0)
        self.assertEqual(result.total_pruned_count, 0)

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_finite_master_loop_domain_scaling(
            Path("data/54_nodes"),
            site_limits=(2, 3),
        )
        text = render_bim_socp_finite_master_loop_domain_scaling_report(result)

        self.assertIn("case54_bim_socp_lower_bound_master_loop_domain_scaling", text)
        self.assertIn("expanded finite-domain closure evidence", text)
        self.assertIn("weak lower-bound pruning", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_finite_master_loop_domain_scaling -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.bim_socp_finite_master_loop_domain_scaling'`.

### Task 2: Domain Scaling Module

**Files:**
- Create: `src/pst_decomp/bim_socp_finite_master_loop_domain_scaling.py`

- [ ] **Step 1: Implement the minimal code**

Create frozen dataclasses:

```python
@dataclass(frozen=True)
class BIMSOCFiniteMasterLoopDomainScalingRow:
    site_limit: int
    status: str
    candidate_count: int
    evaluated_count: int
    pruned_count: int
    best_site: Site | None
    best_size_name: str | None
    best_tap: int | None
    optimality_gap: float
    initial_master_gap: float
```

```python
@dataclass(frozen=True)
class BIMSOCFiniteMasterLoopDomainScalingResult:
    status: str
    site_limit_count: int
    pass_count: int
    total_candidate_count: int
    total_evaluated_count: int
    total_pruned_count: int
    max_optimality_gap: float
    min_initial_master_gap: float
    rows: tuple[BIMSOCFiniteMasterLoopDomainScalingRow, ...]
```

Implement `run_case54_bim_socp_finite_master_loop_domain_scaling(data_dir, site_limits=(2, 3, 6), tolerance=1e-7)` by calling `run_case54_bim_socp_finite_master_loop` for each site limit. PASS requires every row PASS and `max_optimality_gap <= tolerance`.

Implement `render_bim_socp_finite_master_loop_domain_scaling_report(result)` with scope `case54_bim_socp_lower_bound_master_loop_domain_scaling` and limitation phrase `expanded finite-domain closure evidence with weak lower-bound pruning`.

- [ ] **Step 2: Run test to verify it passes**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_finite_master_loop_domain_scaling -v`

Expected: PASS.

### Task 3: Report Runner And Readiness

**Files:**
- Create: `experiments/run_bim_socp_finite_master_loop_domain_scaling.py`
- Modify: `src/pst_decomp/readiness_registry_core.py`
- Modify: `tests/test_readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add the runner**

Create a runner that writes `results/validation/bim_socp_finite_master_loop_domain_scaling.md` from `data/54_nodes`.

- [ ] **Step 2: Register the evidence**

Add `BIM/SOCP finite master loop domain scaling` as partial blocking evidence pointing to the new report. Add a readiness test assertion for the requirement.

- [ ] **Step 3: Update the project log**

Add one bullet stating that the lower-bound finite master loop now closes on site limits 2, 3, and 6 while pruning remains weak.

- [ ] **Step 4: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_bim_socp_finite_master_loop_domain_scaling.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

Expected: both commands write their reports.

### Task 4: Verification And Commit

**Files:**
- All files above

- [ ] **Step 1: Focused tests**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_bim_socp_finite_master_loop_domain_scaling tests.test_readiness -v
```

Expected: PASS.

- [ ] **Step 2: Full tests**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
```

Expected: PASS.

- [ ] **Step 3: Static checks**

Run:

```bash
git diff --check
wc -l src/pst_decomp/bim_socp_finite_master_loop_domain_scaling.py tests/test_bim_socp_finite_master_loop_domain_scaling.py experiments/run_bim_socp_finite_master_loop_domain_scaling.py
```

Expected: no whitespace errors; each new source/test/runner file is under 300 lines.

- [ ] **Step 4: Commit**

```bash
git add docs/superpowers/plans/2026-07-07-bim-socp-finite-master-loop-domain-scaling.md
git commit -m "docs: plan bim socp finite master loop domain scaling"
git add src/pst_decomp/bim_socp_finite_master_loop_domain_scaling.py tests/test_bim_socp_finite_master_loop_domain_scaling.py experiments/run_bim_socp_finite_master_loop_domain_scaling.py results/validation/bim_socp_finite_master_loop_domain_scaling.md src/pst_decomp/readiness_registry_core.py tests/test_readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add bim socp finite master loop domain scaling"
```

---

## Self-Review

- Spec coverage: The plan expands the finite master loop from a 2-site smoke domain to 2/3/6 site limits, records closure and pruning metrics, registers evidence, and verifies reports/tests.
- Placeholder scan: No placeholders, TODOs, or unspecified test commands remain.
- Type consistency: Dataclass and function names are consistent across tests, implementation, runner, and report registration.
