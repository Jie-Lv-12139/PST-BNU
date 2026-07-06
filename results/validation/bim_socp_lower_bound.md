# BIM SOCP Voltage Lower Bound

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `case54_bim_socp_voltage_lower_bound`
- limitation: `not a full OPF lower-bound or MISOCP proof`

## Summary

- tap_count: `5`
- pass_count: `5`
- min_fixed_tap_gap: `3.204887e-01`
- best_ac_master_objective: `3.511244e-01`
- best_socp_master_objective: `2.663572e-02`
- max_power_balance_residual: `9.491611e-12`
- max_soc_violation: `0.000000e+00`

## Tap Table

| tap | ac_status | socp_status | ac_vsq_obj | socp_obj | gap | ac_master | socp_master |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| -2 | converged | PASS | 3.471352e-01 | 2.663572e-02 | 3.204995e-01 | 3.511352e-01 | 3.063572e-02 |
| -1 | converged | PASS | 3.519264e-01 | 2.663572e-02 | 3.252907e-01 | 3.539264e-01 | 2.863572e-02 |
| 0 | converged | PASS | 3.535355e-01 | 2.663572e-02 | 3.268998e-01 | 3.535355e-01 | 2.663572e-02 |
| 1 | converged | PASS | 3.519212e-01 | 2.663572e-02 | 3.252855e-01 | 3.539212e-01 | 2.863572e-02 |
| 2 | converged | PASS | 3.471244e-01 | 2.663572e-02 | 3.204887e-01 | 3.511244e-01 | 3.063572e-02 |

## Interpretation

This audit uses the existing fixed-tap near-AC power-flow point as
a lifted feasible reference for the voltage-square surrogate
objective. PASS means the BIM/SOCP optimum is no larger than the
near-AC lifted voltage objective for every smoke tap and at the
finite master minimum after the same tap penalty. It is not a full
OPF lower-bound or MISOCP proof.
