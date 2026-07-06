# AT Envelope Sampling Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add solver-neutral arctangent-envelope plane generation and sampled validity checks on certified spatial leaf boxes.

**Architecture:** This ports the local AT-envelope mechanics needed before SOCP node relaxations, but it does not solve a SOCP node or extract dual cuts. Planes are generated from the four `atan2(s,c)` corner points and shifted by sampled box residuals; a report records sampled upper/lower-envelope violations.

**Tech Stack:** Python standard library, `unittest`, existing `leaf_envelopes` and `spatial_tree` probes.

---

## File Structure

- Create `src/pst_decomp/at_envelopes.py`: AT plane dataclass, 3x3 plane solve, plane generation, sampled validation, case54 probe renderer.
- Create `tests/test_at_envelopes.py`: RED/GREEN tests for upper/lower planes, invalid `c` bounds, and case54 report.
- Create `experiments/run_at_envelope_sampling.py`: generates `results/validation/at_envelope_sampling.md`.
- Modify `src/pst_decomp/__init__.py`: export AT envelope helpers.
- Modify `src/pst_decomp/readiness.py`: add AT envelope sampling as partial evidence.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: record result and limitation.

## Task 1: Plan Commit

**Files:**
- Create: `docs/superpowers/plans/2026-07-07-at-envelope-sampling.md`

- [ ] **Step 1: Save plan**

Use `apply_patch`; keep the file below 300 lines.

- [ ] **Step 2: Commit plan**

Run:

```bash
git add docs/superpowers/plans/2026-07-07-at-envelope-sampling.md
git commit -m "docs: plan at envelope sampling"
```

Expected: local commit succeeds on `feat/pst-siting-sizing`.

## Task 2: Failing Tests

**Files:**
- Create: `tests/test_at_envelopes.py`

- [ ] **Step 1: Write failing tests**

Import:

```python
from pst_decomp.at_envelopes import (
    build_case54_at_envelope_probe,
    compute_at_planes,
    render_at_envelope_report,
    validate_at_planes,
)
```

Test behaviors:

```python
def test_at_planes_bound_atan2_on_sampled_box():
    planes = compute_at_planes((0.2, 0.8), (-0.3, 0.3))
    cert = validate_at_planes(planes, (0.2, 0.8), (-0.3, 0.3), samples=9)
    self.assertEqual(len(planes), 4)
    self.assertEqual(cert.status, "PASS")
    self.assertLessEqual(cert.max_upper_violation, 1e-9)
    self.assertLessEqual(cert.max_lower_violation, 1e-9)
```

```python
def test_nonpositive_c_lower_bound_is_rejected():
    with self.assertRaises(ValueError):
        compute_at_planes((0.0, 0.8), (-0.3, 0.3))
```

```python
def test_case54_report_is_sampling_evidence_not_socp_proof():
    probe = build_case54_at_envelope_probe(Path("data/54_nodes"))
    report = render_at_envelope_report(probe)
    self.assertEqual(probe.status, "PASS")
    self.assertIn("not a SOCP node-relaxation proof", report)
```

- [ ] **Step 2: Verify RED**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_at_envelopes -v
```

Expected: fails because `pst_decomp.at_envelopes` does not exist.

## Task 3: Implementation

**Files:**
- Create: `src/pst_decomp/at_envelopes.py`
- Modify: `src/pst_decomp/__init__.py`

- [ ] **Step 1: Implement dataclasses**

Create frozen dataclasses `ATPlane`, `ATEnvelopeCertificate`, and
`ATEnvelopeProbe`.

- [ ] **Step 2: Implement plane generation**

Use the four corner points `(c_lo,s_hi)`, `(c_hi,s_hi)`, `(c_hi,s_lo)`,
`(c_lo,s_lo)`. Generate two upper and two lower planes. Shift upper planes by
the maximum sampled positive residual, and lower planes by the minimum sampled
negative residual.

- [ ] **Step 3: Implement sampled validation**

For a `samples x samples` grid, check every upper plane is above `atan2(s,c)`
and every lower plane is below it, within tolerance.

- [ ] **Step 4: Implement case54 probe**

Reuse the spatial tree coverage probe leaves, compute AT planes for every
paired `cij_N/sij_N` box, validate them, and aggregate maximum sampled
violations.

- [ ] **Step 5: Verify GREEN**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest tests.test_at_envelopes -v
```

Expected: tests pass.

## Task 4: Report And Readiness Update

**Files:**
- Create: `experiments/run_at_envelope_sampling.py`
- Create: `results/validation/at_envelope_sampling.md`
- Modify: `src/pst_decomp/readiness.py`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`

- [ ] **Step 1: Generate reports**

Run:

```bash
PYTHONPATH=src .venv/bin/python experiments/run_at_envelope_sampling.py
PYTHONPATH=src .venv/bin/python experiments/run_trans_readiness_audit.py
```

- [ ] **Step 2: Full verification**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test*.py' -v
wc -l src/pst_decomp/at_envelopes.py tests/test_at_envelopes.py experiments/run_at_envelope_sampling.py results/validation/at_envelope_sampling.md
git diff --check
```

Expected: tests pass, each listed file is below 300 lines, whitespace check is clean.

## Task 5: Commit

**Files:**
- All files touched in Tasks 2-4.

- [ ] **Step 1: Review and commit**

Run:

```bash
git add src/pst_decomp/at_envelopes.py tests/test_at_envelopes.py experiments/run_at_envelope_sampling.py results/validation/at_envelope_sampling.md src/pst_decomp/__init__.py src/pst_decomp/readiness.py docs/project_log/2026-07-06-evidence-and-roadmap.md results/validation/trans_readiness_audit.md
git commit -m "test: add at envelope sampling evidence"
```
