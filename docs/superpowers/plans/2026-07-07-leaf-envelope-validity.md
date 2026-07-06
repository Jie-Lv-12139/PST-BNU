# Leaf Envelope Validity Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a leaf-box validity gate for safely recomputing Kocuk-style arctangent-envelope and edge-cut data on constant spatial boxes.

**Architecture:** This does not build AT/EC constraints or solve SOCP nodes. It verifies the prerequisite from the implementation plan: EC/AT updates must use constant branch bounds, require positive `c_ij` lower bounds for `atan2(s,c)`, and must stay inside the certified leaf cover.

**Tech Stack:** Python standard library, `unittest`, existing `spatial_tree` coverage probe.

---

## File Structure

- Create `src/pst_decomp/leaf_envelopes.py`: dataclasses, leaf-bound validity checks, case54 probe report renderer.
- Create `tests/test_leaf_envelopes.py`: RED/GREEN tests for valid leaves, invalid nonpositive `c` bounds, and case54 probe report.
- Create `experiments/run_leaf_envelope_validity.py`: generates `results/validation/leaf_envelope_validity.md`.
- Modify `src/pst_decomp/__init__.py`: export leaf-envelope helpers.
- Modify `src/pst_decomp/readiness.py`: add leaf-envelope validity as partial evidence.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: record the result and limitation.

## Task 1: Plan Commit

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-leaf-envelope-validity.md`

- [ ] **Step 1: Save plan**

Use `apply_patch`; keep the file below 300 lines.

- [ ] **Step 2: Commit plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-leaf-envelope-validity.md
git commit -m "docs: plan leaf envelope validity"
```

Expected: local commit succeeds on `feat/pst-siting-sizing`.

## Task 2: Failing Tests

**Files:**
- Create: `tests/test_leaf_envelopes.py`

- [ ] **Step 1: Write failing tests**

Import:

```python
from pst_decomp.leaf_envelopes import (
    build_case54_leaf_envelope_probe,
    certify_leaf_envelope_inputs,
    render_leaf_envelope_report,
)
from pst_decomp.spatial_tree import SpatialTreeLeaf
```

Test behaviors:

```python
def test_valid_constant_leaf_bounds_pass_envelope_gate():
    leaf = SpatialTreeLeaf(1, 1, {"cij_1": (0.2, 0.8), "sij_1": (-0.3, 0.3)})
    cert = certify_leaf_envelope_inputs((leaf,))
    self.assertEqual(cert.status, "PASS")
    self.assertEqual(cert.valid_leaf_count, 1)
```

```python
def test_nonpositive_c_lower_bound_fails_envelope_gate():
    leaf = SpatialTreeLeaf(1, 1, {"cij_1": (-0.1, 0.8), "sij_1": (-0.3, 0.3)})
    cert = certify_leaf_envelope_inputs((leaf,))
    self.assertEqual(cert.status, "FAIL")
    self.assertGreater(cert.invalid_leaf_count, 0)
```

```python
def test_case54_leaf_report_is_partial_not_socp_proof():
    probe = build_case54_leaf_envelope_probe(Path("data/54_nodes"))
    report = render_leaf_envelope_report(probe)
    self.assertEqual(probe.envelope_certificate.status, "PASS")
    self.assertIn("not an AT/EC cut implementation", report)
```

- [ ] **Step 2: Verify RED**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_leaf_envelopes -v
```

Expected: fails because `pst_decomp.leaf_envelopes` does not exist.

## Task 3: Implementation

**Files:**
- Create: `src/pst_decomp/leaf_envelopes.py`
- Modify: `src/pst_decomp/__init__.py`

- [ ] **Step 1: Implement dataclasses**

Create frozen dataclasses `LeafEnvelopeIssue`, `LeafEnvelopeCertificate`, and
`LeafEnvelopeProbe`.

- [ ] **Step 2: Implement validity checks**

For each leaf and each `cij_N`/`sij_N` pair:

- require both bounds to exist;
- require finite lower and upper bounds;
- require `cij_N` lower bound strictly positive;
- compute finite `atan2` angle range over the four box corners;
- count each valid branch box.

- [ ] **Step 3: Implement case54 probe**

Reuse `build_case54_spatial_tree_coverage_probe`, certify its leaves, and
carry the existing coverage certificate into the probe.

- [ ] **Step 4: Verify GREEN**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_leaf_envelopes -v
```

Expected: tests pass.

## Task 4: Report And Readiness Update

**Files:**
- Create: `experiments/run_leaf_envelope_validity.py`
- Create: `results/validation/leaf_envelope_validity.md`
- Modify: `src/pst_decomp/readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_leaf_envelope_validity.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

- [ ] **Step 2: Full verification**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py' -v
wc -l src/pst_decomp/leaf_envelopes.py tests/test_leaf_envelopes.py experiments/run_leaf_envelope_validity.py results/validation/leaf_envelope_validity.md
git diff --check
```

Expected: tests pass, each listed file is below 300 lines, whitespace check is clean.

## Task 5: Commit

**Files:**
- All files touched in Tasks 2-4.

- [ ] **Step 1: Review and commit**

Run:

```bash
git add src/pst_decomp/leaf_envelopes.py tests/test_leaf_envelopes.py experiments/run_leaf_envelope_validity.py results/validation/leaf_envelope_validity.md src/pst_decomp/__init__.py src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add leaf envelope validity gate"
```
