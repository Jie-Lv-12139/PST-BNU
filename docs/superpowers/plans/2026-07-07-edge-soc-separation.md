# Edge SOC Separation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a validated Edge-SOC separating plane generator for violated lifted edge points.

**Architecture:** Extend `src/pst_decomp/edge_soc.py` with a small immutable cut object and a separator based on the SOC transform `(a,b,x,y)=((cii+cjj)/2,(cii-cjj)/2,cij,sij)`. Validate that the cut separates a relaxed violating point and remains valid on sampled rank-one AC points, then record a scoped report that avoids claiming solver integration.

**Tech Stack:** Python standard library, `unittest`, existing report scripts under `experiments/`, existing readiness audit.

---

### Task 1: Red Test For Edge-SOC Separation

**Files:**
- Modify: `tests/test_edge_soc.py`

- [ ] **Step 1: Add failing tests**

```python
def test_separator_returns_none_for_soc_feasible_point(self):
    self.assertIsNone(separate_edge_soc_point(1.0, 1.0, 0.8, 0.6))

def test_separator_cuts_relaxed_violating_point(self):
    cut = separate_edge_soc_point(1.0, 1.0, 1.0, 0.2)

    self.assertIsNotNone(cut)
    assert cut is not None
    self.assertGreater(cut.evaluate(1.0, 1.0, 1.0, 0.2), 0.0)

def test_separator_is_valid_on_sampled_rank_one_points(self):
    cut = separate_edge_soc_point(1.0, 1.0, 1.0, 0.2)
    assert cut is not None

    for vi in (0.9, 1.0, 1.1):
        for vj in (0.9, 1.0, 1.1):
            for theta in (-0.4, 0.0, 0.4):
                cii = vi * vi
                cjj = vj * vj
                cij = vi * vj * math.cos(theta)
                sij = vi * vj * math.sin(theta)
                self.assertLessEqual(cut.evaluate(cii, cjj, cij, sij), 1e-10)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc -v`

Expected: fails because `separate_edge_soc_point` is not importable.

### Task 2: Minimal Separator Implementation

**Files:**
- Modify: `src/pst_decomp/edge_soc.py`
- Modify: `src/pst_decomp/__init__.py`

- [ ] **Step 1: Implement immutable cut and separator**

Add `EdgeSOCCut` with coefficients for an affine inequality
`coef_cii*cii + coef_cjj*cjj + coef_cij*cij + coef_sij*sij <= rhs`.

Add `separate_edge_soc_point(...)`:
- returns `None` when `sqrt(b*b+cij*cij+sij*sij) <= a + tolerance`
- otherwise returns the supporting SOC plane from the normalized violating direction

- [ ] **Step 2: Export the new API**

Export `EdgeSOCCut` and `separate_edge_soc_point` from `src/pst_decomp/__init__.py`.

- [ ] **Step 3: Run targeted tests**

Run: `PYTHONPATH=src .venv/bin/python -m unittest tests.test_edge_soc -v`

Expected: all Edge-SOC tests pass.

### Task 3: Cut Sanity Report

**Files:**
- Modify: `src/pst_decomp/edge_soc.py`
- Create: `experiments/run_edge_soc_cut_sanity.py`
- Create: `results/validation/edge_soc_cut_sanity.md`
- Modify: `src/pst_decomp/readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Add report helper**

Add a helper that builds a cut from the current case54 worst sampled relaxed point, evaluates it on a compact rank-one grid, and renders a report with:
- status `PASS`
- maximum feasible cut lhs
- violation at the sampled relaxed point
- explicit limitation that the cut is not yet added to a solver loop

- [ ] **Step 2: Add script**

Create `experiments/run_edge_soc_cut_sanity.py` to write `results/validation/edge_soc_cut_sanity.md`.

- [ ] **Step 3: Add readiness row**

Add `Edge-SOC separating cut sanity` as `partial`, blocking, evidence file `results/validation/edge_soc_cut_sanity.md`.

- [ ] **Step 4: Run report scripts**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_edge_soc_cut_sanity.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

Expected: both scripts write their reports.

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
git add docs/superpowers/plans/2026-07-07-edge-soc-separation.md src/pst_decomp/edge_soc.py src/pst_decomp/__init__.py tests/test_edge_soc.py experiments/run_edge_soc_cut_sanity.py results/validation/edge_soc_cut_sanity.md src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add edge soc separating cut sanity"
```
