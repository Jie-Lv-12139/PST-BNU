# Edge SOC Conic Support Gap

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `edge_soc_conic_support_gap`
- limitation: `not a full network SOCP solve`

## Summary

- box_count: `10`
- support_box_index: `0`
- coefficients_cii_cjj_cij_sij: `(0.596, 0.404, -0.973, 0.125)`
- conic_support_lower_bound: `0.000000e+00`
- initial_lp_minimum: `-2.787417e-02`
- strengthened_lp_minimum: `-1.055513e-08`
- initial_gap: `2.787417e-02`
- strengthened_gap: `1.055513e-08`
- gap_reduction: `2.787416e-02`
- support_objective: `1.249001e-16`
- support_residual: `-1.110223e-16`
- support_point: `(0.814504, 1.203346, 0.981894, -0.126546)`

## Interpretation

The diagnostic objective is the negative of an Edge-SOC support cut.
All true Edge-SOC points therefore have objective at least zero, and
the listed support point certifies this local conic lower bound is
attainable inside a case54 leaf-edge box. PASS means the strengthened
finite LP surrogate nearly reaches that local conic support bound.
