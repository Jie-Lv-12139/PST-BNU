# Edge SOC SOCP Node Audit

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `edge_soc_socp_node_solver`
- limitation: `not a full network SOCP solve`

## Summary

- solver_name: `CLARABEL`
- box_count: `10`
- solved_box_count: `10`
- conic_support_lower_bound: `0.000000e+00`
- max_solver_gap: `3.644396e-10`
- best_box_index: `3`
- best_objective_value: `1.242623e-10`
- best_soc_residual: `-9.533385e-11`

## Per-Box Trace

| box | status | objective | gap | soc_residual | coefficients | point |
| ---: | --- | ---: | ---: | ---: | --- | --- |
| 0 | optimal | 1.253e-10 | 1.253e-10 | -9.624e-11 | `(0.596351, 0.403649, -0.973208, 0.125426)` | `(0.814288, 1.203056, 0.981645, -0.126519)` |
| 1 | optimal | 1.251e-10 | 1.251e-10 | -9.646e-11 | `(0.596351, 0.403649, -0.973208, 0.125426)` | `(0.814289, 1.203057, 0.981646, -0.126519)` |
| 2 | optimal | 1.252e-10 | 1.252e-10 | -9.619e-11 | `(0.596351, 0.403649, -0.973208, 0.125426)` | `(0.814288, 1.203055, 0.981644, -0.126519)` |
| 3 | optimal | 1.243e-10 | 1.243e-10 | -9.533e-11 | `(0.596351, 0.403649, -0.973208, 0.125426)` | `(0.814289, 1.203058, 0.981647, -0.126519)` |
| 4 | optimal | 3.644e-10 | 3.644e-10 | -4.764e-10 | `(0.596351, 0.403649, -0.973208, 0.125426)` | `(0.814205, 1.202944, 0.981550, -0.126503)` |
| 5 | optimal | 1.253e-10 | 1.253e-10 | -9.624e-11 | `(0.596351, 0.403649, -0.973208, 0.125426)` | `(0.814288, 1.203056, 0.981645, -0.126519)` |
| 6 | optimal | 1.251e-10 | 1.251e-10 | -9.646e-11 | `(0.596351, 0.403649, -0.973208, 0.125426)` | `(0.814289, 1.203057, 0.981646, -0.126519)` |
| 7 | optimal | 1.252e-10 | 1.252e-10 | -9.619e-11 | `(0.596351, 0.403649, -0.973208, 0.125426)` | `(0.814288, 1.203055, 0.981644, -0.126519)` |
| 8 | optimal | 1.243e-10 | 1.243e-10 | -9.533e-11 | `(0.596351, 0.403649, -0.973208, 0.125426)` | `(0.814289, 1.203058, 0.981647, -0.126519)` |
| 9 | optimal | 3.630e-10 | 3.630e-10 | -4.732e-10 | `(0.596355, 0.403645, -0.973116, -0.126130)` | `(0.814198, 1.202953, 0.981458, 0.127213)` |

## Interpretation

Each row solves a local four-variable Edge-SOC relaxation over one
case54 leaf-edge box. The objective is a local support direction
derived from the initial LP vertex gap, so the analytic Edge-SOC
support lower bound is zero. PASS means Clarabel recovers that
local conic bound on every box; it does not prove a full network
SOCP node relaxation or callback-integrated branch-and-cut loop.
