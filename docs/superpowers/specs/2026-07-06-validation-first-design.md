# Validation-First PST Decomposition Design

## Goal

Build a staged research prototype that first tests the decomposition theory on
a fully enumerable toy model, then extends the same validated interfaces toward
PST tap optimization with tap decisions in the master problem and AC-like
power-flow recourse in subproblems.

## Scope

This design covers the first implementation milestone:

- theoretical audit artifacts for cut validity conditions;
- a pure-Python toy numerical experiment with exhaustive ground truth;
- a decomposition loop whose result can be compared against enumeration;
- documentation and git checkpoints after verified milestones.

It does not yet implement the full Kocuk AC SOCP model, 54-node experiment, or
PST siting/sizing. Those are downstream milestones gated by this validation.

## Research Contract

Theoretical validation checks whether each generated cut is mathematically
allowed under the assumptions in `literature/codex_implementation_plan_parametric_obbt_acopf.md`.
Numerical validation is the acceptance gate: if a theorem-facing assumption
looks plausible but the enumerable experiment contradicts it, the numerical
result wins and the claim is downgraded.

## Toy Problem

Use a binary first-stage vector `y in {0,1}^n`. Each scenario has a scalar
recourse variable:

```text
Q_w(y) = min x
         s.t. x >= a_i^T y + b_i for all i in rows_w
              x >= 0
```

This is an LP and therefore a conic problem over the nonnegative cone. It is
small enough to enumerate exactly, but it still exercises the required shape:
the recourse feasible set is affine in `y`, and active rows generate global
lower-estimator cuts.

The risk term is:

```text
max_p sum_w p_w Q_w(y)
```

where `p` is selected from a finite list of probability vertices. This avoids
adding an optimization dependency while preserving the worst-distribution
aggregation step.

## Cut Validity

For an active scenario row at incumbent `y^k`,

```text
x >= a^T y + b
```

the scenario cut is:

```text
eta_w >= a^T y + b
```

It is valid for all binary `y` because `Q_w(y)` is the maximum of all row lower
bounds and zero. Aggregated cuts use the worst probability vertex at the current
incumbent:

```text
eta >= sum_w p_w (a_w^T y + b_w)
```

The implementation must test every generated cut against every enumerable `y`.

## Parametric OBBT Sign Check

The implementation includes a small sign helper for the canonical constraint:

```text
Ax >= b - B y
```

For `A = 1` and `lambda = 1`, the lower bound is:

```text
x >= b - B y
```

The coefficient returned to the master side is therefore `-B` and the constant
is `b`. Tests must verify this sign over all binary `y`.

## Decomposition Loop

The master problem is solved by enumeration for this milestone:

1. evaluate all `y` under current aggregate cuts;
2. choose the lowest predicted master objective;
3. solve exact toy recourse at that `y`;
4. add scenario and aggregate cuts;
5. stop when the incumbent true objective matches the master lower bound.

Enumeration is intentional here: the goal is to verify theory and interfaces,
not solver performance.

## Downstream PST Bridge

After the toy milestone passes, copy only the needed reference code or formulas
from `../17 分支定界+移相变压器`. The relevant pattern is finite tap
disjunction:

- exact-one selector over tap scenarios;
- scenario-local scaled variables;
- fixed-tap enumeration as numerical truth;
- equivalence test between lifted endogenous tap model and fixed-tap
  enumeration.

The next PST milestone will replace the toy scalar recourse with a small
AC-like or BIM/SOCP recourse while preserving the master/subproblem cut API.

## Acceptance Criteria

- Unit tests prove pOBBT lower-bound sign convention.
- Generated scenario cuts are valid for every enumerable binary `y`.
- Aggregated cuts are valid for every enumerable binary `y`.
- Decomposition returns the same best `y` and objective as exhaustive truth.
- A JSON or Markdown result artifact records objective, selected `y`, cut
  count, iterations, and validity checks.
- Every written file stays below 300 lines.
