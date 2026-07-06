# Edge SOC LP Strengthening

Status: IMPROVED

## Material Passport

- artifact_type: `validation_report`
- scope: `finite_lp_vertex_edge_soc_strengthening`
- limitation: `not a complete SOCP branch-and-cut proof`

## Summary

- box_count: `10`
- initial_cut_count: `3`
- added_cut_count: `4`
- final_cut_count: `7`
- initial_max_residual: `5.708e-02`
- final_max_residual: `4.934e-02`
- final_lp_vertex_count: `384`
- final_violating_vertex_count: `324`

## Trace

| iteration | cuts | lp_vertices | violating | max_residual |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 3 | 250 | 190 | 5.708e-02 |
| 1 | 4 | 281 | 221 | 5.708e-02 |
| 2 | 5 | 312 | 252 | 5.700e-02 |
| 3 | 6 | 348 | 288 | 5.700e-02 |
| 4 | 7 | 384 | 324 | 4.934e-02 |

## Interpretation

This finite loop separates the worst current LP-relaxation vertex
with an Edge-SOC cut and then re-enumerates LP vertices. IMPROVED
means the maximum finite LP-vertex residual decreases under the
iteration budget. It is not a complete SOCP branch-and-cut proof.
