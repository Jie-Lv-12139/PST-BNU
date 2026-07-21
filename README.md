# Solver-Backed Two-Stage PST Optimization

This repository contains the mathematical model, implementation, experiments,
and frozen evidence for a two-stage phase-shifting-transformer (PST) tap
optimization method with original nonconvex AC power-flow recourse.

The first stage selects zero-cost discrete PST taps. The second stage solves
scenario-dependent ACOPF. A factorized one-hot master receives globally valid
cuts from selector-affine Kocuk-type spatial SOCP leaves through a Luo-type
factorized CGLP and exact ambiguity aggregation. The implementation does not
materialize the Cartesian tap-vector disjunction in the master.

## Evidence Status

The central solver-backed mechanism is complete on the theorem-bearing core
cases:

- PGLib case14, four PSTs and three levels, deterministic: complete
  epsilon-global Kocuk-Luo certificate, nonzero optimum, and independent
  81-vector and direct-MIQCP agreement.
- PGLib case14, four PSTs and three scenarios: complete nonzero-radius robust
  certificate with exact ambiguity aggregation.
- PGLib case57, four PSTs: deterministic and three-scenario requested-epsilon
  certificates at the declared 1 percent tolerance.

The realistic-range case30 extension uses two 13-position PSTs, 2.5 degrees
per step, and a plus/minus 15 degree range. It selects `(10 degrees, 0 degrees)`,
touches 38 of 169 tap vectors, passes original-AC feasibility and final spatial
branching, and has an independently certified benefit over zero tap greater
than 100 PGLib objective-cost units. Its strict Luo and integrated Kocuk-Luo
gates remain `PARTIAL`, and its B2 policy is original-AC infeasible. This row is
physical-value and nonenumeration evidence, not a complete realistic-range
method certificate.

The authoritative evidence tiers and SHA-256 values are in
[`results/experiments/tpwrs_reproducibility_manifest_v1.md`](results/experiments/tpwrs_reproducibility_manifest_v1.md).
Do not infer PASS from a small numerical gap when a mandatory strict or
integrated gate is partial.

## Environment

The frozen environment is Python 3.12.7 on arm64 macOS with Gurobi 13.0.2,
CVXPY 1.9.2, Clarabel 0.11.1, and SciPy 1.18.0. Solver and numerical pins are in
`requirements-conic.txt`; test-runner pins are in `requirements-test.txt`.
Gurobi-backed checks require a valid local Gurobi license.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-test.txt
export PYTHONPATH=src
```

The manifest builder intentionally checks the frozen architecture, hardware,
Git history, and exact software versions. On a different platform, use the
portable artifact check first and do not claim recreation of the sealed
environment gate.

## Portable Artifact Check

The first check uses only the Python standard library. It verifies the sealed
manifest, all 38 frozen evidence/support files, recorded semantic gates, and
the exact E14 split claim without re-solving a model or requiring the original
hardware:

```bash
python experiments/verify_tpwrs_release.py
```

Expected status:

```text
PASS_FROZEN_ARTIFACT_INTEGRITY
```

This is a read-only artifact-integrity check. It does not claim that the
current machine recreated the recorded solver environment.

## Exact-Environment Release Check

On the frozen software/hardware environment, rebuild the deterministic evidence
manifest from the repository root:

```bash
PYTHONPATH=src python experiments/build_tpwrs_reproducibility_manifest.py
```

Expected manifest result:

```text
PASS_TECHNICAL_REPRODUCIBILITY_PACKAGE__PARTIAL_PUBLIC_RELEASE_METADATA
JSON SHA-256: 319605bb487684abcb6f13152057341048bd8039f4e7389098ab82fe1ff708df
Markdown SHA-256: cd353979926ea1daaed25e916a0594a1ebaef5fce381a6e048d382fa26607457
```

Run the fast release and claim-scope gates:

```bash
PYTHONPATH=src python -m pytest -q \
  tests/test_claim_integrity.py \
  tests/test_readiness.py \
  tests/test_tpwrs_reproducibility_manifest.py \
  tests/test_pst_13tap_physical_final_v4_erratum.py \
  tests/test_case30_13tap_benefit_certificate.py \
  tests/test_manuscript_e14_claim_scope.py \
  tests/test_release_readme.py \
  tests/test_release_verifier.py
```

The frozen clean-clone audit of the first six files returned 35 tests and 7
subtests passed. The two release-surface files add four lightweight guards.

## Solver-Backed Mainline Check

The following bounded regression exercises the Luo outer loop, factorized
CGLP, selector-parametric leaf rows, Kocuk spatial branch-and-bound, pOBBT
validity, and factorized perspective bridge without rerunning the publication
experiments:

```bash
PYTHONPATH=src python -m pytest -q \
  tests/test_matpower_luo_decomposition.py \
  tests/test_matpower_factorized_cglp.py \
  tests/test_matpower_leaf_parametric.py \
  tests/test_ring_solver_backed_spatial_bnb.py \
  tests/test_parametric_obbt_global_validity.py \
  tests/test_matpower_factorized_perspective.py
```

On the frozen machine this returns 154 tests and 417 subtests passed in about
11.5 minutes. One known non-fatal Clarabel accuracy warning may be emitted by
`ring_parametric_perspective.py`.

## Manuscript Build

TeX Live with `latexmk`, IEEEtran, BibTeX, and the packages imported by the
source is required.

```bash
cd manuscript
latexmk -pdf -interaction=nonstopmode -halt-on-error \
  pst_kocuk_luo_tpwrs_draft.tex
```

The clean-clone build produces a 12-page PDF with no undefined citation,
undefined reference, duplicate definition, or overfull box.

## Repository Map

- `src/pst_decomp/`: PST physics, AC/SOCP models, spatial solver, master, CGLP,
  ambiguity aggregation, pOBBT, and certificate logic.
- `experiments/`: preregistrations, frozen experiment entry points, aggregators,
  finalizers, and the reproducibility-manifest builder.
- `results/experiments/`: immutable evidence records and publication tables.
- `tests/`: validity, negative, integration, release, and claim-scope tests.
- `literature/`: the two source papers, PST DistFlow note, and mathematical
  mainline used to define the implementation requirements.
- `manuscript/`: IEEE Transactions on Power Systems draft, bibliography, asset
  register, and revision log.
- `docs/project_log/`: chronological decisions, runs, failures, and status
  boundaries.
- `docs/reviews/`: evidence audit and internal adversarial review.

The requirement-by-requirement theory-to-code-to-test mapping is in
[`manuscript/asset_register.md`](manuscript/asset_register.md). The current
three-lens internal review is in
[`docs/reviews/2026-07-21-tpwrs-three-lens-internal-review.md`](docs/reviews/2026-07-21-tpwrs-three-lens-internal-review.md).

## Heavy Experiment Policy

The checked-in JSON records are the authoritative publication evidence. Full
experiment entry points are listed in the reproducibility manifest, but they
can require substantial Gurobi/Clarabel time. Do not rerun them merely to check
the repository. Use the fast and solver-backed checks above first, and rerun a
publication experiment only for a preregistered scientific question.

## Public Release Boundary

The technical package is hash-verified. Before public release, the authors must
still add the repository URL, author/affiliation/funding metadata, and an
explicit repository license. The manuscript and manifest therefore correctly
retain `PARTIAL_PUBLIC_RELEASE_METADATA` and `submission_ready = false`.

The full internal history contains oversized intermediate blobs and should not
be pushed directly to GitHub. The non-destructive public-snapshot policy,
explicit exclusions, credential scan, and provenance boundary are documented
in [`docs/public_release_hygiene.md`](docs/public_release_hygiene.md).
