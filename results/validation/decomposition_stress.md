# Decomposition Load Stress

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `decomposition_load_stress`
- limitation: `not a solver-backed conic lower-bound proof`

## Summary

- scale_count: `3`
- optimal_count: `3`
- max_gap: `0.000e+00`

## Stress Table

| load_scale | status | candidates | iterations | best_site | size | tap | best | exhaustive | gap |
| ---: | --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: |
| 0.030 | optimal | 24 | 24 | (51, 1) | small-angle | 0 | 0.0810545707 | 0.0810545707 | 0.000e+00 |
| 0.050 | optimal | 24 | 24 | (51, 1) | small-angle | 0 | 0.0811236279 | 0.0811236279 | 0.000e+00 |
| 0.070 | optimal | 24 | 24 | (51, 1) | small-angle | 0 | 0.0812188601 | 0.0812188601 | 0.000e+00 |

## Interpretation

This sweep reruns the finite master/subproblem trace across load
scales and compares each run with exhaustive enumeration on the
same site, size, and tap domain. PASS means every traced incumbent
matches the exhaustive oracle. This is not a solver-backed conic
lower-bound proof or a broad external-case benchmark.
