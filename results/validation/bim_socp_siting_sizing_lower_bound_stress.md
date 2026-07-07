# BIM SOCP Siting Sizing Lower Bound Stress

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `case54_bim_socp_siting_sizing_lower_bound_stress`
- limitation: `not a broad external-case siting/sizing MISOCP proof`

## Summary

- scenario_count: `3`
- pass_count: `3`
- min_candidate_gap: `3.193014e-01`
- max_power_balance_residual: `1.389154e-11`
- max_soc_violation: `0.000000e+00`

## Stress Table

| load_scale | status | candidates | pass | min_gap | best_ac_master | best_socp_master | balance | soc |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.040 | PASS | 16 | 16 | 3.216781e-01 | 3.557364e-01 | 2.763520e-02 | 1.389e-11 | 0.000e+00 |
| 0.050 | PASS | 16 | 16 | 3.204887e-01 | 3.545355e-01 | 2.763572e-02 | 9.662e-12 | 0.000e+00 |
| 0.060 | PASS | 16 | 16 | 3.193014e-01 | 3.533368e-01 | 2.763636e-02 | 6.683e-12 | 0.000e+00 |

## Interpretation

This stress sweep reruns the 54-node finite PST site, size, and tap
lower-bound audit across load scales. PASS means every scenario
keeps the BIM/SOCP voltage-square optimum below the matching
near-AC lifted candidate objective on the scoped domain. It is not
a broad external-case siting/sizing MISOCP proof.
