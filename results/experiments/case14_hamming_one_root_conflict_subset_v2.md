# Case14 4x13 Hamming-One Root Conflict Diagnostic

Status: `PASS_CONFLICT_CUT_CERTIFIED`
Role: `TRAINING_DIAGNOSTIC` (not a paper effect comparison)
Anchor / dropped PST: `(-1, -6, 6, 0)` / `0`
Root-infeasible completions: `10 / 13`
Attempt wall time: `72.619 s`
Generalized cut accepted: `True`
Exact pure selectors excluded: `10`

| Varying PST tap | Root status | Solver status | Wall (s) |
|---:|---|---|---:|
| -6 | CERTIFIED_INFEASIBLE | infeasible | 2.860 |
| -5 | CERTIFIED_INFEASIBLE | infeasible | 4.065 |
| -4 | CERTIFIED_INFEASIBLE | infeasible | 3.302 |
| -3 | CERTIFIED_INFEASIBLE | infeasible | 4.112 |
| -2 | CERTIFIED_INFEASIBLE | infeasible | 3.667 |
| -1 | CERTIFIED_INFEASIBLE | infeasible | 5.008 |
| 0 | RELAXATION_FEASIBLE | optimal | 12.291 |
| 1 | RELAXATION_FEASIBLE | optimal | 12.282 |
| 2 | RELAXATION_FEASIBLE | optimal | 12.881 |
| 3 | CERTIFIED_INFEASIBLE | infeasible | 2.825 |
| 4 | CERTIFIED_INFEASIBLE | infeasible | 3.387 |
| 5 | CERTIFIED_INFEASIBLE | infeasible | 3.123 |
| 6 | CERTIFIED_INFEASIBLE | infeasible | 2.816 |

The gate is deliberately one-sided: only 13/13 strict fixed-tap root
infeasibility certificates create the cut. A feasible relaxation, time
limit, solver failure, or tap mismatch rejects it and preserves no-good
fallback. No original-AC solution, objective, B1 truth, or Cartesian
optimum was used by this diagnostic.
