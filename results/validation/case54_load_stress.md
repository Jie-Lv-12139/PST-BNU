# Case54 Load Stress

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `near_ac_load_stress`
- limitation: `not an external-case benchmark`

## Summary

- scale_count: `3`
- optimal_count: `3`

## Stress Table

| load_scale | status | best_tap | objective | converged | candidates | max_residual | v_min | v_max |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.030 | optimal | 0 | 0.0800545707 | 5 | 5 | 3.905e-10 | 1.038769 | 1.040000 |
| 0.050 | optimal | 0 | 0.0801236279 | 5 | 5 | 1.045e-09 | 1.038600 | 1.040000 |
| 0.070 | optimal | 0 | 0.0802188601 | 5 | 5 | 2.019e-09 | 1.038431 | 1.040000 |

## Interpretation

The 54-node near-AC tap optimizer is rerun under multiple load
scales using the same finite tap domain. PASS means every stress
scale has at least one converged candidate and an optimal tap. This
is not an external-case benchmark or a proof of global AC optimality.
