# Direct Discrete-PST Global ACOPF Comparator

- Claim status: **PASS_GLOBAL_DISCRETE_AC_COMPARATOR**
- Case: `pglib_opf_case57_ieee`
- PST cycle branches: `(7, 6, 10, 8)`
- Tap domain per PST: `(-1, 0, 1)`
- Tap cost: `0.0`
- Formulation: `one_hot_voltage_disaggregation_miqcp_v1`
- Solver status: `OPTIMAL`
- Selected tap: `(-1, 0, 0, 0)`
- Objective: `37582.43998483017`
- Solver lower bound: `37395.996618253084`
- Relative global gap: `0.004960917030728742`
- Gurobi runtime: `226.12654995918274` s
- Nodes: `686.0`
- Binary selectors: `12`
- Cartesian tap count (not materialized): `81`
- Maximum power-balance residual: `5.559591678886886e-11` MVA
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

Source JSON: `results/experiments/pglib_case57_pst4_direct_discrete_acopf_comparator_b3start_gap0p5_v1.json`
Source JSON SHA-256: `b243d3a547fbd369f40db771de4b8f6a0538bfde95b5bb5081c3b0f923b8bc1e`
