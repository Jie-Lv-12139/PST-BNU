# Direct Discrete-PST Global ACOPF Comparator

- Claim status: **PASS_GLOBAL_DISCRETE_AC_COMPARATOR**
- Case: `pglib_opf_case14_ieee`
- PST cycle branches: `(1, 2, 0, 3, 4)`
- Tap domain per PST: `(-1, 0, 1)`
- Tap cost: `0.0`
- Formulation: `one_hot_voltage_disaggregation_miqcp_v1`
- Solver status: `OPTIMAL`
- Selected tap: `(-1, -1, 1, 1, 1)`
- Objective: `2175.8251642533796`
- Solver lower bound: `2175.6076019943184`
- Relative global gap: `9.999068980151794e-05`
- Gurobi runtime: `521.1992781162262` s
- Nodes: `744905.0`
- Binary selectors: `15`
- Cartesian tap count (not materialized): `243`
- Maximum power-balance residual: `3.284534353140959e-13` MVA
- Maximum limit violation: `0.0`

## Checks

- global_solver_certificate: **PASS**
- solver_status_optimal: **PASS**
- valid_lower_bound_order: **PASS**
- physical_ac_audit: **PASS**
- nonzero_selected_tap: **PASS**
- zero_tap_cost: **PASS**
- no_cartesian_materialization: **PASS**
- expected_tap_match: **PASS**
- expected_objective_match: **PASS**

## Scope

independent exact one-stage discrete-PST nonconvex ACOPF comparator; not a source of Kocuk-Luo cuts and not a replacement for the frozen Clarabel leaf-dual architecture

Source JSON: `results/experiments/pglib_case14_pst5_direct_discrete_acopf_comparator_zero_start_v1.json`
Source JSON SHA-256: `e1dae0c9f6ebf6e8aec43313b494e292f7d420e46de2997442e68d94c8fc660d`
