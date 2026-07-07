# BIM SOCP Finite Master Loop Domain Scaling

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `case54_bim_socp_lower_bound_master_loop_domain_scaling`
- limitation: `expanded finite-domain closure evidence with weak lower-bound pruning`

## Summary

- site_limit_count: `3`
- pass_count: `3`
- total_candidate_count: `88`
- total_evaluated_count: `88`
- total_pruned_count: `0`
- max_optimality_gap: `0.000000e+00`
- min_initial_master_gap: `3.268998e-01`

## Scaling Table

| site_limit | status | candidates | evaluated | pruned | best_site | size | tap | gap | initial_gap |
| ---: | --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: |
| 2 | PASS | 16 | 16 | 0 | (51, 1) | small-angle | 0 | 0.000e+00 | 3.269e-01 |
| 3 | PASS | 24 | 24 | 0 | (51, 1) | small-angle | 0 | 0.000e+00 | 3.269e-01 |
| 6 | PASS | 48 | 48 | 0 | (51, 1) | small-angle | 0 | 0.000e+00 | 3.269e-01 |

## Interpretation

This audit expands the BIM/SOCP lower-bound finite master loop
across the same site-limit scale used by the 54-node benchmark.
PASS means every expanded finite domain closes to the exhaustive
near-AC surrogate optimum. The current lower bounds remain weak,
so the evidence supports expanded finite-domain closure but not
effective branch-and-cut pruning.
