# Luo-Mehrotra Cut Decomposition Validation

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `luo_mehrotra_leaf_epigraph_cglp`
- limitation: `toy cut-generation closure before AC SOCP callback integration`

## Scenario Cuts

| scenario | leaves | coefficients | constant | value_at_yk |
| --- | ---: | --- | ---: | ---: |
| omega_1 | 2 | `(0.75, 0.75)` | 0.0000000000 | 1.5000000000 |
| omega_2 | 1 | `(0.4, 1.1)` | 0.2000000000 | 1.7000000000 |

## Worst-Case Probability Aggregation

- worst_distribution: `(0.3, 0.7)`
- aggregate_source: `worst_case_probability_aggregation`
- aggregate_coefficients: `(0.5049999999999999, 0.995)`
- aggregate_constant: `0.1400000000`

## Validation Gates

- feasible_binary_y_checked: `3`
- node_dual_cut_count: `3`
- node_primal_feasible: `True`
- node_dual_feasible: `True`
- node_duality_gap_closed: `True`
- max_node_duality_gap: `0.000e+00`
- node_dual_objectives_give_lower_bounds: `True`
- node_cuts_valid_all_y: `True`
- total_leaf_count: `3`
- scenario_cuts_valid_all_y: `True`
- aggregated_cut_valid_all_y: `True`
- worst_distribution_sums_to_one: `True`
- master_cut_uses_scenario_cuts: `True`

## Interpretation

This is the Luo-Mehrotra mechanism missing from the finite-candidate
benchmark: node dual affine rows define leaf epigraphs, CGLP projects
their union into scenario cuts, and a worst-case distribution aggregates
those scenario cuts into a master optimality cut for `(y, eta)`.
