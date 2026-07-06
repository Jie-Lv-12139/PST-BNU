# Edge-SOC Node Bound Design

## Purpose

The current Edge-SOC evidence chain shows that generated cuts close sampled
points and original box vertices, then reduce residuals at induced LP vertices.
That is useful, but it still does not quantify the lower-bound role a node
relaxation would play in a Kocuk-style spatial branch-and-cut algorithm.

This design adds a solver-neutral finite LP objective audit: enumerate LP
vertices for each certified leaf-edge box, minimize a fixed linear objective
over those vertices, and compare the bound before and after the strengthening
cuts. The result is still not a conic solver proof, but it connects the cut
machinery to node-bound behavior rather than only SOC residual behavior.

## Recommended Approach

Use a data-derived edge-local linear objective. First enumerate initial LP
vertices, find the vertex with largest Edge-SOC residual, build its separating
Edge-SOC plane, and minimize the negative of that plane's left-hand side. This
objective asks whether the strengthened cut set raises the lower bound in the
specific direction that exposed the initial relaxation gap.

This objective is intentionally diagnostic, not an OPF cost. It is linear and
reproducible, so the finite LP optimum can be found by enumerating LP vertices
with the existing `enumerate_lp_vertices` helper. A stronger cut set should not
lower the LP minimum; if the minimum increases, the report records lower-bound
improvement.

## Alternatives Considered

- Full SOCP node relaxation with a conic solver. This is closer to the final
  paper target, but the current repo is deliberately solver-neutral and does
  not yet carry solver availability checks.
- More LP residual iterations only. This improves a symptom but does not show
  objective-bound movement, so it is less useful for the branch-and-cut bridge.
- Integrating the audit into the existing batch module. That risks growing the
  file toward the 300-line limit and mixes residual strengthening with bound
  reporting.

## Components

- `src/pst_decomp/edge_soc_node_bound.py` defines the diagnostic objective,
  per-cut-set LP optimum summary, and report renderer.
- `tests/test_edge_soc_node_bound.py` verifies the 54-node audit reports a
  monotone lower-bound improvement after batch strengthening.
- `experiments/run_edge_soc_node_bound.py` writes
  `results/validation/edge_soc_node_bound.md`.
- `src/pst_decomp/readiness_registry.py` and the project log receive one new
  partial evidence row.

## Data Flow

1. Build the existing 54-node leaf-edge boxes.
2. Generate initial Edge-SOC cuts from original box vertices.
3. Generate batch-strengthened cuts using the current batch loop.
4. Enumerate finite LP vertices for both cut sets.
5. Derive the diagnostic linear objective from the initial worst LP vertex.
6. Minimize that objective over each finite vertex set.
7. Report initial bound, strengthened bound, delta, vertex counts, and status.

## Status Semantics

- `PASS`: strengthened finite LP bound is no lower than the initial bound and
  improves by more than the tolerance.
- `ANALYZED`: strengthened bound is monotone but not materially improved.
- `FAIL`: strengthened bound is lower than the initial bound beyond tolerance.

## Test Strategy

Use TDD with a failing import test first. The target test should assert that the
case54 bound audit has status `PASS`, a positive `bound_improvement`, and a
report scope named `finite_lp_edge_soc_node_bound`. Full project verification
still requires the complete `unittest discover` suite and line-count checks.

## Scope Boundary

This audit is not a full SOCP node lower-bound proof, does not add a conic
solver, and does not claim Transactions readiness. It is a bridge artifact that
shows the current cut machinery affects a lower-bound style LP relaxation in
the expected direction.
