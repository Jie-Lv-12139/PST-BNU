# Network SOCP Projection

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `case54_network_lifted_edge_soc_projection`
- limitation: `not a full OPF/SOCP lower-bound proof`

## Summary

- selected_tap: `0`
- power_flow_status: `converged`
- solver_name: `CLARABEL`
- solver_status: `optimal`
- node_count: `54`
- branch_count: `61`
- objective_value: `2.859533e-09`
- max_voltage_sq_deviation: `8.332512e-06`
- max_c_deviation: `5.365484e-06`
- max_s_deviation: `1.989142e-09`
- max_reference_deviation: `8.332512e-06`
- max_soc_violation: `0.000000e+00`

## Sample Branches

| branch | ref_dev | soc_violation | c | s |
| --- | ---: | ---: | ---: | ---: |
| 1->2 | 4.977e-06 | 0.000e+00 | 1.081143 | 0.000015 |
| 1->9 | 3.905e-06 | 0.000e+00 | 1.081037 | 0.000156 |
| 51->1 | 4.570e-06 | 0.000e+00 | 1.081375 | 0.000291 |
| 3->4 | 4.550e-06 | 0.000e+00 | 1.080828 | 0.000148 |
| 51->3 | 4.983e-06 | 0.000e+00 | 1.081268 | 0.000432 |
| 4->5 | 4.552e-06 | 0.000e+00 | 1.080627 | 0.000118 |
| 4->7 | 4.607e-06 | 0.000e+00 | 1.080646 | 0.000093 |
| 5->6 | 4.953e-06 | 0.000e+00 | 1.080492 | 0.000059 |
| 6->28 | 4.952e-06 | 0.000e+00 | 1.080400 | 0.000062 |
| 7->8 | 4.228e-06 | 0.000e+00 | 1.080546 | 0.000039 |

## Interpretation

This audit solves one network-coupled lifted Edge-SOC projection:
bus voltage-square variables are shared across all 54-node branch
cones, and each branch has its own `c_ij` and `s_ij` variables.
The objective projects onto the selected near-AC reference lift.
PASS means Clarabel recovers the feasible network lift to the
configured tolerance. It is not a full OPF/SOCP lower-bound proof.
