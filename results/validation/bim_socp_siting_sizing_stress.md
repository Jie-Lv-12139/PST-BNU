# BIM SOCP Siting Sizing Load Stress

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `case54_bim_socp_siting_sizing_load_stress`
- limitation: `not a broad external-case MISOCP benchmark`

## Summary

- scenario_count: `3`
- pass_count: `3`
- max_power_balance_residual: `1.389154e-11`
- max_soc_violation: `0.000000e+00`

## Stress Table

| load_scale | status | best_site | size | tap | near_ac_site | near_ac_size | near_ac_tap | candidates | solved | balance | soc |
| ---: | --- | --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 0.040 | PASS | (51, 1) | small-angle | 0 | (51, 1) | small-angle | 0 | 16 | 16 | 1.389e-11 | 0.000e+00 |
| 0.050 | PASS | (51, 1) | small-angle | 0 | (51, 1) | small-angle | 0 | 16 | 16 | 9.662e-12 | 0.000e+00 |
| 0.060 | PASS | (51, 1) | small-angle | 0 | (51, 1) | small-angle | 0 | 16 | 16 | 6.683e-12 | 0.000e+00 |

## Interpretation

This audit reruns the 54-node finite PST site, size, and tap
master across multiple load scales. Each fixed candidate calls
the solver-backed BIM/SOCP subproblem, and PASS means every
scenario selects the same candidate as the near-AC finite
optimizer on that domain. It is not a broad external-case
MISOCP benchmark.
