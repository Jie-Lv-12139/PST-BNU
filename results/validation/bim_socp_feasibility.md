# BIM SOCP Feasibility

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `case54_fixed_tap_bim_socp_feasibility`
- limitation: `not a complete OPF lower-bound proof`

## Summary

- tap: `0`
- solver_name: `CLARABEL`
- solver_status: `optimal_inaccurate`
- node_count: `54`
- branch_count: `61`
- source_count: `4`
- objective_value: `2.663572e-02`
- v_sq_min: `9.996893e-01`
- v_sq_max: `1.081600e+00`
- max_p_balance_residual: `9.874827e-13`
- max_q_balance_residual: `9.491611e-12`
- max_power_balance_residual: `9.491611e-12`
- max_soc_violation: `0.000000e+00`

## Interpretation

This fixed-tap subproblem enforces BIM linear P/Q balance at every
non-source bus, source voltage-square fixing, voltage-square bounds,
and one Edge-SOC cone per branch. PASS means the 54-node case has a
solver-backed feasible lifted SOCP point for the chosen tap. It is
not a complete OPF lower-bound proof or a branch-and-cut closure.
