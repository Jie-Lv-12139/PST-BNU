# Edge SOC Vertex Coverage Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add finite vertex-level coverage evidence for Edge-SOC cuts over each case54 leaf-edge box.

**Architecture:** Create `src/pst_decomp/edge_soc_vertex.py` instead of extending `__init__.py`, which is already near the 300-line limit. The module enumerates all vertices of each leaf-edge lifted box, feeds them to the existing cut loop, and renders a scoped report that stays finite and does not claim solver-backed SOCP proof.

**Tech Stack:** Python standard library, `unittest`, existing spatial tree and Edge-SOC loop helpers.

---

### Task 1: Red Tests For Vertex Coverage

**Files:**
- Create: `tests/test_edge_soc_vertex.py`

- [ ] **Step 1: Write failing tests**

```python
import unittest
from pathlib import Path

from pst_decomp.edge_soc_vertex import (
    build_case54_edge_soc_vertex_coverage_probe,
    edge_soc_box_vertices,
    render_edge_soc_vertex_coverage_report,
)


class EdgeSOCVertexCoverageTests(unittest.TestCase):
    def test_box_vertices_enumerates_all_lifted_endpoints(self):
        vertices = edge_soc_box_vertices((1.0, 2.0), (3.0, 4.0), (-1.0, 5.0), (-2.0, 6.0))

        self.assertEqual(len(vertices), 16)
        self.assertIn((1.0, 3.0, -1.0, -2.0), vertices)
        self.assertIn((2.0, 4.0, 5.0, 6.0), vertices)

    def test_case54_vertex_coverage_closes_violating_vertices(self):
        probe = build_case54_edge_soc_vertex_coverage_probe(Path("data/54_nodes"))
        report = render_edge_soc_vertex_coverage_report(probe)

        self.assertEqual(probe.status, "PASS")
        self.assertGreater(probe.vertex_count, 0)
        self.assertGreater(probe.initial_violating_count, 0)
        self.assertEqual(probe.final_uncut_vertex_count, 0)
        self.assertIn("not a solver-backed SOCP proof", report)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_vertex -v`

Expected: fails because `pst_decomp.edge_soc_vertex` is not importable.

### Task 2: Minimal Vertex Coverage Implementation

**Files:**
- Create: `src/pst_decomp/edge_soc_vertex.py`

- [ ] **Step 1: Implement vertex enumeration**

Implement `edge_soc_box_vertices(cii_bounds, cjj_bounds, cij_bounds, sij_bounds)` as the 16 Cartesian endpoint tuples.

- [ ] **Step 2: Implement case54 vertex probe**

For each certified leaf-edge box from `build_case54_spatial_tree_coverage_probe`, enumerate vertices and run `run_sampled_edge_soc_cut_loop`. Record box count, vertex count, initial violating count, final uncut vertex count, cut count, and max vertex residual.

- [ ] **Step 3: Run targeted tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc_vertex -v`

Expected: all vertex tests pass.

### Task 3: Report And Readiness

**Files:**
- Create: `experiments/run_edge_soc_vertex_coverage.py`
- Create: `results/validation/edge_soc_vertex_coverage.md`
- Modify: `src/pst_decomp/readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add script**

Create a script that writes `results/validation/edge_soc_vertex_coverage.md`.

- [ ] **Step 2: Add readiness row**

Add `Edge-SOC leaf-box vertex coverage` as `partial`, blocking, evidence file `results/validation/edge_soc_vertex_coverage.md`.

- [ ] **Step 3: Add project log note**

Record that all finite lifted box vertices are cut-closed, while full solver-backed lower-bound semantics remain open.

- [ ] **Step 4: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_edge_soc_vertex_coverage.py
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
git add docs/superpowers/plans/2026-07-07-edge-soc-vertex-coverage.md src/pst_decomp/edge_soc_vertex.py tests/test_edge_soc_vertex.py experiments/run_edge_soc_vertex_coverage.py results/validation/edge_soc_vertex_coverage.md src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add edge soc vertex coverage"
```
