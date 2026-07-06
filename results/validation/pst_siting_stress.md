# PST Siting Sizing Load Stress

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `siting_sizing_load_stress`
- limitation: `not a proof of global AC optimality`

## Summary

- scale_count: `3`
- optimal_count: `3`
- stable_choice_count: `1`

## Stress Table

| load_scale | status | best_site | size | tap | objective | candidates | converged | capacity | min_margin | max_residual |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.030 | optimal | (51, 1) | small-angle | 0 | 0.0810545707 | 24 | 6 | 18 | -7.28654463 | 7.643e-09 |
| 0.050 | optimal | (51, 1) | small-angle | 0 | 0.0811236279 | 24 | 6 | 18 | -7.32384462 | 7.676e-09 |
| 0.070 | optimal | (51, 1) | small-angle | 0 | 0.0812188601 | 24 | 6 | 18 | -7.36124272 | 7.712e-09 |

## Interpretation

This sweep reruns the finite PST site, size, and tap master
under multiple load scales while each fixed candidate calls the
near-AC power-flow subproblem. PASS means every scale has an
optimal capacity-feasible candidate. This is not a proof of global
AC optimality or a substitute for broader external-case evidence.
