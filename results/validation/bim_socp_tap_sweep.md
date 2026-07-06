# BIM SOCP Tap Sweep

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `case54_bim_socp_master_tap_sweep`
- limitation: `not a complete mixed-integer OPF proof`

## Summary

- tap_count: `5`
- solved_tap_count: `5`
- best_tap: `0`
- near_ac_best_tap: `0`
- best_master_objective: `2.663572e-02`
- max_power_balance_residual: `9.491611e-12`
- max_soc_violation: `0.000000e+00`

## Candidate Trace

| tap | status | solver | subproblem_obj | master_obj | balance | soc |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| -2 | PASS | optimal_inaccurate | 2.664e-02 | 3.064e-02 | 6.809e-13 | 0.000e+00 |
| -1 | PASS | optimal_inaccurate | 2.664e-02 | 2.864e-02 | 4.334e-13 | 0.000e+00 |
| 0 | PASS | optimal_inaccurate | 2.664e-02 | 2.664e-02 | 9.492e-12 | 0.000e+00 |
| 1 | PASS | optimal_inaccurate | 2.664e-02 | 2.864e-02 | 3.444e-13 | 0.000e+00 |
| 2 | PASS | optimal_inaccurate | 2.664e-02 | 3.064e-02 | 3.635e-13 | 0.000e+00 |

## Interpretation

This audit treats PST tap as a finite master decision and solves one
BIM/SOCP feasibility subproblem per tap on the 54-node case. The
ranking uses the convex voltage-square objective plus a small tap
penalty, then checks agreement with the existing near-AC tap
optimizer. PASS is a solver-backed master/subproblem bridge smoke;
it is not a complete mixed-integer OPF proof.
