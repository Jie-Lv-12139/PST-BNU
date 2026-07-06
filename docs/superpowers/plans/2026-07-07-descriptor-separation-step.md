# Descriptor Separation Step Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Execute one callback-like Edge-SOC descriptor separation step on the finite LP adapter and verify it reduces the worst finite LP residual.

**Architecture:** Reuse the generic descriptor LP vertex adapter, load the exported Edge-SOC descriptors, scan each case54 leaf-edge box for its worst residual LP vertex, append one separating descriptor per violated box, and compare before/after residual summaries. This is a solver-neutral callback rehearsal, not a full residual closure proof.

**Tech Stack:** Python standard library, existing `pst_decomp` descriptors, Edge-SOC separator, finite LP vertex adapter, `unittest`, Markdown reports.

---

## File Structure

- Create `tests/test_descriptor_separation_step.py`: RED/GREEN tests for one-step residual improvement and report limitations.
- Create `src/pst_decomp/descriptor_separation_step.py`: immutable step summaries, descriptor conversion, one-step separation audit, report renderer.
- Create `experiments/run_descriptor_separation_step.py`: writes the validation report.
- Create `results/validation/descriptor_separation_step.md`: generated audit artifact.
- Modify `src/pst_decomp/readiness_registry.py`: add one readiness evidence row.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: add one project-log bullet.
- Regenerate `results/validation/trans_readiness_audit.md`.

## Task 1: Failing Tests

**Files:**
- Create: `tests/test_descriptor_separation_step.py`

- [ ] **Step 1: Write failing tests**

```python
import unittest
from pathlib import Path

from pst_decomp.descriptor_separation_step import (
    render_descriptor_separation_step_report,
    run_case54_descriptor_separation_step,
)


class DescriptorSeparationStepTests(unittest.TestCase):
    def test_one_step_reduces_case54_descriptor_lp_residual(self):
        result = run_case54_descriptor_separation_step(Path("data/54_nodes"))

        self.assertEqual(result.status, "IMPROVED")
        self.assertEqual(result.initial_cut_count, 43)
        self.assertEqual(result.added_cut_count, 10)
        self.assertGreater(result.initial.max_residual, result.after_step.max_residual)
        self.assertGreater(result.after_step.max_residual, 1e-3)
        self.assertGreater(result.after_step.violating_vertex_count, 0)

    def test_report_names_callback_rehearsal_limitation(self):
        result = run_case54_descriptor_separation_step(Path("data/54_nodes"))
        text = render_descriptor_separation_step_report(result)

        self.assertIn("descriptor_separation_step", text)
        self.assertIn("not a closed branch-and-cut loop", text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_descriptor_separation_step -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'pst_decomp.descriptor_separation_step'`.

## Task 2: Callback-Like Separation Step

**Files:**
- Create: `src/pst_decomp/descriptor_separation_step.py`
- Test: `tests/test_descriptor_separation_step.py`

- [ ] **Step 1: Implement immutable data types**

Define:
- `DescriptorSeparationSummary(label, cut_count, lp_vertex_count, violating_vertex_count, max_residual)`
- `DescriptorSeparationStepResult(status, box_count, initial_cut_count, added_cut_count, final_cut_count, initial, after_step)`

- [ ] **Step 2: Implement one-step scan**

For each case54 edge box, enumerate LP vertices through `enumerate_descriptor_lp_vertices(("cii", "cjj", "cij", "sij"), bounds, cuts)`, select the worst `edge_soc_residual`, and create an `EDGE_SOC_CALLBACK` `LinearCutDescriptor` using `separate_edge_soc_point` when residual exceeds tolerance.

- [ ] **Step 3: Run tests to verify they pass**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_descriptor_separation_step -v`

Expected: PASS.

## Task 3: Experiment Report

**Files:**
- Create: `experiments/run_descriptor_separation_step.py`
- Create: `results/validation/descriptor_separation_step.md`

- [ ] **Step 1: Add runner**

```python
from pathlib import Path

from pst_decomp.descriptor_separation_step import (
    render_descriptor_separation_step_report,
    run_case54_descriptor_separation_step,
)

DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/descriptor_separation_step.md")

def main() -> None:
    result = run_case54_descriptor_separation_step(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_descriptor_separation_step_report(result), encoding="utf-8")
    print(f"wrote {OUTPUT}")

if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Generate report**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_descriptor_separation_step.py`

Expected: report begins with `Status: IMPROVED`.

## Task 4: Readiness And Verification

**Files:**
- Modify: `src/pst_decomp/readiness_registry.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `results/validation/trans_readiness_audit.md`

- [ ] **Step 1: Add readiness evidence**

Add an `EvidenceSpec` named `Descriptor separation callback step` pointing to `results/validation/descriptor_separation_step.md`; note that one solver-neutral separation step lowers the maximum residual but full branch-and-cut closure remains open.

- [ ] **Step 2: Regenerate readiness report**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py`

- [ ] **Step 3: Verify focused tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_descriptor_separation_step tests.test_readiness -v`

- [ ] **Step 4: Verify full suite and hygiene**

Run:
- `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v`
- `git diff --check`
- `wc -l src/pst_decomp/descriptor_separation_step.py tests/test_descriptor_separation_step.py experiments/run_descriptor_separation_step.py src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 5: Commit implementation**

```bash
git add src/pst_decomp/descriptor_separation_step.py tests/test_descriptor_separation_step.py experiments/run_descriptor_separation_step.py results/validation/descriptor_separation_step.md src/pst_decomp/readiness_registry.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add descriptor separation step"
```
