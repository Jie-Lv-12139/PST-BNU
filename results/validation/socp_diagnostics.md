# SOCP Diagnostics

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `case54_ac_solution_to_bim_socp_lift`
- limitation: `not a SOCP lower-bound proof`

## Summary

- selected_tap: `0`
- power_flow_status: `converged`
- lifted_status: `PASS`
- branch_count: `61`
- max_soc_violation: `6.661e-16`
- max_rank_gap: `6.661e-16`
- max_angle_residual: `1.084e-19`
- worst_soc_branch: `(33, 39)`
- worst_angle_branch: `(9, 23)`

## Interpretation

The selected near-AC 54-node voltage state is lifted into BIM variables
`c_ii`, `c_ij`, and `s_ij`. The diagnostic checks edge-SOC tightness
and arctangent consistency branch by branch. This is not a SOCP
lower-bound proof; it is a numerical guardrail before porting a solver
backed BIM/SOCP relaxation and strong branch-and-cut cuts.

## Sample Rows

| branch | soc_slack | soc_violation | angle_residual |
| --- | ---: | ---: | ---: |
| 1->2 | 2.220e-16 | 0.000e+00 | 2.033e-20 |
| 1->9 | -2.220e-16 | 2.220e-16 | 2.711e-20 |
| 51->1 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| 3->4 | 2.220e-16 | 0.000e+00 | 5.421e-20 |
| 51->3 | 0.000e+00 | 0.000e+00 | 5.421e-20 |
| 4->5 | 4.441e-16 | 0.000e+00 | 4.066e-20 |
| 4->7 | 4.441e-16 | 0.000e+00 | 4.066e-20 |
| 5->6 | 0.000e+00 | 0.000e+00 | 5.421e-20 |
| 6->28 | -4.441e-16 | 4.441e-16 | 4.066e-20 |
| 7->8 | 2.220e-16 | 0.000e+00 | 1.355e-20 |
