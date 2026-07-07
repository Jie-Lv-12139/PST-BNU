# BIM SOCP Finite Master Loop Stress

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `case54_bim_socp_lower_bound_master_loop_stress`
- limitation: `weak lower-bound pruning evidence; not a full MISOCP branch-and-cut proof`

## Summary

- scenario_count: `3`
- pass_count: `3`
- total_evaluated_count: `48`
- total_pruned_count: `0`
- max_optimality_gap: `0.000000e+00`
- min_initial_master_gap: `3.257004e-01`

## Stress Table

| load_scale | status | candidates | evaluated | pruned | best_site | size | tap | gap | initial_gap |
| ---: | --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: |
| 0.040 | PASS | 16 | 16 | 0 | (51, 1) | small-angle | 0 | 0.000e+00 | 3.281e-01 |
| 0.050 | PASS | 16 | 16 | 0 | (51, 1) | small-angle | 0 | 0.000e+00 | 3.269e-01 |
| 0.060 | PASS | 16 | 16 | 0 | (51, 1) | small-angle | 0 | 0.000e+00 | 3.257e-01 |

## Interpretation

This sweep reruns the BIM/SOCP lower-bound finite master loop across
load scales. PASS means each scenario closes to the exhaustive
near-AC surrogate optimum on the scoped finite domain. The current
lower bounds are valid but weak, so this is weak lower-bound
pruning evidence rather than a full MISOCP branch-and-cut proof.
