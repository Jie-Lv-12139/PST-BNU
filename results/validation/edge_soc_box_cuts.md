# Edge SOC Box Cuts

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `analytic_edge_soc_box_worst_points`
- limitation: `not a solver-backed SOCP proof`

## Certificate

- box_count: `10`
- worst_point_count: `10`
- initial_violating_count: `10`
- final_uncut_worst_count: `0`
- cut_count: `1`
- max_box_residual: `1.239e+00`

## Interpretation

For positive voltage-square bounds, the Edge-SOC residual over a box
is maximized by the lowest `cii/cjj` values and the largest-magnitude
`cij/sij` endpoints. This report closes those analytic representative
worst points with the current cut loop. It is not a solver-backed SOCP
proof or a full node lower-bound relaxation.
