# Direct Discrete-PST Global ACOPF Comparator

- Claim status: **PASS_GLOBAL_DISCRETE_AC_COMPARATOR**
- Case: `pglib_opf_case14_ieee`
- PST cycle branches: `(1, 2, 0, 3)`
- Tap domain per PST: `(-1, 0, 1)`
- Tap cost: `0.0`
- Formulation: `one_hot_voltage_disaggregation_miqcp_v1`
- Solver status: `OPTIMAL`
- Selected tap: `(-1, -1, 1, 1)`
- Objective: `2176.139429978306`
- Solver lower bound: `2176.1374676887244`
- Relative global gap: `9.017297120477422e-07`
- Gurobi runtime: `275.7481849193573` s
- Nodes: `470182.0`
- Binary selectors: `12`
- Cartesian tap count (not materialized): `81`
- Maximum power-balance residual: `7.022465957389185e-13` MVA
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

Source JSON: `results/experiments/pglib_case14_pst4_direct_discrete_acopf_comparator_zero_start_v1.json`
Source JSON SHA-256: `f76fb3738433991b0853609c1bb28244241007dc5edce639c6ba226f58c0d7cb`
