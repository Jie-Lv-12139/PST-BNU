# Edge SOC LP Batch Strengthening

Status: IMPROVED

## Material Passport

- artifact_type: `validation_report`
- scope: `finite_lp_vertex_edge_soc_batch_strengthening`
- limitation: `not a complete SOCP branch-and-cut proof`

## Summary

- box_count: `10`
- initial_cut_count: `3`
- added_cut_count: `40`
- final_cut_count: `43`
- initial_max_residual: `5.708e-02`
- final_max_residual: `2.599e-02`
- final_lp_vertex_count: `1104`
- final_violating_vertex_count: `1044`

## Trace

| iteration | cuts | batch_added | lp_vertices | violating | max_residual |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 3 | 0 | 250 | 190 | 5.708e-02 |
| 1 | 13 | 10 | 317 | 257 | 5.708e-02 |
| 2 | 23 | 10 | 384 | 324 | 4.934e-02 |
| 3 | 33 | 10 | 744 | 684 | 4.934e-02 |
| 4 | 43 | 10 | 1104 | 1044 | 2.599e-02 |

## Interpretation

This finite loop separates the worst current LP-relaxation vertex
inside each leaf-edge box, then re-enumerates induced LP vertices.
IMPROVED means the maximum finite LP-vertex residual decreases
under the iteration budget. It is not a complete SOCP
branch-and-cut proof.
