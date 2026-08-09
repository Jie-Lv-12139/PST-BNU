# Case14 4x13 Hamming-One Root Conflict Diagnostic

Status: `PARTIAL_CONFLICT_CUT_NOT_CERTIFIED`
Role: `TRAINING_DIAGNOSTIC` (not a paper effect comparison)
Anchor / dropped PST: `(-1, -6, 6, 0)` / `0`
Root-infeasible completions: `10 / 13`
Attempt wall time: `69.801 s`
Generalized cut accepted: `False`
Exact pure selectors excluded: `0`

| Varying PST tap | Root status | Solver status | Wall (s) |
|---:|---|---|---:|
| -6 | CERTIFIED_INFEASIBLE | infeasible | 2.471 |
| -5 | CERTIFIED_INFEASIBLE | infeasible | 4.568 |
| -4 | CERTIFIED_INFEASIBLE | infeasible | 2.561 |
| -3 | CERTIFIED_INFEASIBLE | infeasible | 3.426 |
| -2 | CERTIFIED_INFEASIBLE | infeasible | 2.851 |
| -1 | CERTIFIED_INFEASIBLE | infeasible | 6.171 |
| 0 | RELAXATION_FEASIBLE | optimal | 12.173 |
| 1 | RELAXATION_FEASIBLE | optimal | 12.410 |
| 2 | RELAXATION_FEASIBLE | optimal | 12.246 |
| 3 | CERTIFIED_INFEASIBLE | infeasible | 2.881 |
| 4 | CERTIFIED_INFEASIBLE | infeasible | 2.898 |
| 5 | CERTIFIED_INFEASIBLE | infeasible | 2.994 |
| 6 | CERTIFIED_INFEASIBLE | infeasible | 2.148 |

The gate is deliberately one-sided: only 13/13 strict fixed-tap root
infeasibility certificates create the cut. A feasible relaxation, time
limit, solver failure, or tap mismatch rejects it and preserves no-good
fallback. No original-AC solution, objective, B1 truth, or Cartesian
optimum was used by this diagnostic.
