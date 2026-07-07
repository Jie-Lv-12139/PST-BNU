# BIM SOCP Loss Weighted Load Stress

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `case54_bim_socp_loss_weighted_load_stress`
- limitation: `loss-weighted pruning survives load stress under numerical stress tolerance`

## Summary

- loss_scale: `1.000000e-01`
- balance_tolerance: `2.000000e-06`
- soc_tolerance: `1.000000e-08`
- scenario_count: `3`
- pass_count: `3`
- total_candidate_count: `144`
- total_evaluated_count: `72`
- total_pruned_count: `72`
- max_optimality_gap: `0.000000e+00`
- total_lower_bound_violation_count: `0`
- max_power_balance_residual: `1.166709e-06`
- max_soc_violation: `0.000000e+00`

## Stress Table

| load_scale | status | candidates | evaluated | pruned | best_site | size | tap | gap | max_balance | max_soc |
| ---: | --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: |
| 0.040 | PASS | 48 | 24 | 24 | (51, 1) | small-angle | 0 | 0.000e+00 | 1.167e-06 | 0.000e+00 |
| 0.050 | PASS | 48 | 24 | 24 | (51, 1) | small-angle | 0 | 0.000e+00 | 5.364e-12 | 0.000e+00 |
| 0.060 | PASS | 48 | 24 | 24 | (51, 1) | small-angle | 0 | 0.000e+00 | 2.611e-08 | 0.000e+00 |

## Interpretation

This sweep reruns the loss-weighted finite master loop across
load scales. PASS means the stronger lifted surrogate keeps
the same finite optimum, preserves lower-bound validity, and
continues to prune candidates under the recorded numerical
stress tolerance. It is not a full AC or MISOCP proof.
