# Direct Discrete-PST Global ACOPF Comparator

- Claim status: **PASS_GLOBAL_DISCRETE_AC_COMPARATOR**
- Case: `pglib_opf_case14_ieee`
- PST cycle branches: `(1, 2, 0, 3)`
- Tap domain per PST: `(-1, 0, 1)`
- Tap cost: `0.0`
- Formulation: `one_hot_voltage_disaggregation_miqcp_v1`
- Solver status: `OPTIMAL`
- Selected tap: `(-1, -1, 1, 1)`
- Objective: `2176.139429978303`
- Solver lower bound: `2176.1373610529245`
- Relative global gap: `9.507319934796839e-07`
- Gurobi runtime: `196.56613302230835` s
- Nodes: `317308.0`
- Binary selectors: `12`
- Cartesian tap count (not materialized): `81`
- Maximum power-balance residual: `4.644179559602399e-13` MVA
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

Source JSON: `results/experiments/pglib_case14_pst4_direct_discrete_acopf_comparator_v1.json`
Source JSON SHA-256: `807a4a7e8eb919300abad734b3b75ad22bc57775c28b9228855c5d947e13eb60`
