# Conic Solver Availability

Status: MISSING

## Material Passport

- artifact_type: `validation_report`
- scope: `solver_dependency_gate`
- limitation: `does not install dependencies`

## Candidate Solvers

| candidate | modules | available |
| --- | --- | --- |
| cvxpy+clarabel | `cvxpy, clarabel` | False |
| cvxpy+scs | `cvxpy, scs` | False |
| cvxpy+ecos | `cvxpy, ecos` | False |
| scipy-lp-only | `scipy` | False |
| gurobipy | `gurobipy` | False |

## Summary

- candidate_count: `5`
- available_candidate_count: `0`

## Interpretation

A solver-backed SOCP node relaxation needs at least one conic-capable
dependency path. This report records current environment availability
only; it does not install dependencies or claim solver-backed closure.
