# pglib_opf_case14_ieee PST Comparator Gate

Status: PASS
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `bd5c568621de65e4b0922317010868bc7fa94173807faa10ea8fdbbe77c28106`
- PST branches: `(1, 2, 0, 3)`
- PST on cycle: `True`
- tap domains: `((-1, 0, 1), (-1, 0, 1), (-1, 0, 1), (-1, 0, 1))`
- direct tap cost: `0.0`
- placement rule: `zero_tap_ac_loading`
- placement information: `zero_tap_ac_only`

## Run Configuration

- ac_solver_threads_per_worker: `1`
- comparison_core_budget: `4`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- effective_certificate_max_spatial_nodes_by_method: `{"M":31}`
- effective_main_loop_max_spatial_nodes_by_method: `{"M":31}`
- fractional_reanchor_interaction_order: `3`
- leaf_artificial_penalty: `1000000.0`
- leaf_local_parametric_obbt_max_targets: `0`
- leaf_local_parametric_obbt_wall_fraction: `0.4`
- leaf_parametric_wall_fraction: `0.4`
- luo_initial_tap_policy: `zero_tap_then_master`
- luo_max_wall_seconds: `1800.0`
- m_root_first_schedule: `b5_equivalent_root_cut_then_same_tree_continuation`
- max_spatial_nodes_requested: `31`
- maximum_concurrent_ac_solver_threads: `3`
- nominal_probabilities_json: `[0.25,0.5,0.25]`
- obbt_solver_name: `GUROBI_NATIVE`
- obbt_solver_threads: `1`
- oracle_ac_time_limit_seconds: `300.0`
- partition_reference_max_rounds: `6`
- partition_transfer_mode: `full`
- perspective_anchor_interaction_order: `2`
- perspective_obbt_wall_fraction: `0.5`
- record_truth_tap_audit: `true`
- scenario_count_active: `3`
- scenario_count_declared: `3`
- scenario_definition_kind: `uniform_scalar`
- scenario_load_multipliers_json: `[0.98,1.0,1.02]`
- scenario_names_json: `["load_0_0.98","load_1_1","load_2_1.02"]`
- scenario_parallel_backend: `spawn_process`
- scenario_parallel_policy: `all_active_scenarios_declared_order`
- scenario_parallel_stage_policy: `scenario_preprocessing_and_fixed_tap_oracles`
- scenario_parallel_workers: `3`
- spatial_continuation_wall_fraction: `0.25`
- total_variation_radius: `0.1`
- total_variation_radius_convention: `l1_probability_distance`
- truth_ac_parallel_backend: `auto`
- truth_ac_parallel_workers: `1`
- truth_ac_solver_threads_per_worker: `1`
- truth_ac_time_limit_scope: `per_tap_scenario`
- truth_ac_time_limit_seconds: `300.0`
- truth_global_gap_tolerance: `1e-06`
- truth_reference_artifact: `results/experiments/pglib_case14_pst4_comparators_transfer-multiscenario3-b1-truth-core8.json`
- truth_reference_claim_scope: `STRICT_ROBUST_B1_AC_TRUTH_CLOSURE`
- truth_reference_sha256: `59ec1b3bbeeddc109d10de07f9ba8dca1199c6882d1af3094251930f59b16c89`
- truth_tap_separation_tolerance: `1e-06`
- use_leaf_parametric_cuts: `true`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B1 | PASS | (-1, -1, 1, 1) | 2180.813754 | 2180.813737 | 0.000001 | 8.700e-13 | 0.000e+00 | 0 | 81 | 0 | 0 | 0 | 0 | 0 | 0 | 3221.213 |
| M | PASS | (-1, -1, 1, 1) | 2180.813754 | 2180.813739 | 0.000001 | 6.768e-11 | 0.000e+00 | 19 | 19 | 57 | 3 | 57 | 9 | 4920 | 3216 | 344.299 |

## Robust B1 Tap Truth Audit

- status: `PASS`
- audit kind: `TRUTH`
- scenarios: `('load_0_0.98', 'load_1_1', 'load_2_1.02')`
- load multipliers: `(0.98, 1.0, 1.02)`
- nominal probabilities: `(0.25, 0.5, 0.25)`
- full-L1 radius: `0.1`
- best feasible tap: `(-1, -1, 1, 1)`
- certified truth tap: `(-1, -1, 1, 1)`
- global LB: `2180.813736602416`
- global UB: `2180.813754348476`
- global gap (%): `8.137356835774524e-07`
- coverage: `COMPLETE`
- tap identity certified: `True`
- budget policy: `PER_TAP_SCENARIO`
- AC oracle calls: `243`
- termination: `global_gap_tolerance`

| Tap | Status | Physical | Robust UB | Robust LB | Gap (%) | AC residual | Limit violation | Time (s) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| (-1, -1, -1, -1) | COMPLETE | PASS | 2183.151507 | 2183.151493 | 0.000001 | 1.165e-12 | 0.000e+00 | 51.176 |
| (-1, -1, -1, 0) | COMPLETE | PASS | 2182.152044 | 2182.152024 | 0.000001 | 1.159e-12 | 0.000e+00 | 77.435 |
| (-1, -1, -1, 1) | COMPLETE | PASS | 2181.731219 | 2181.731206 | 0.000001 | 5.118e-13 | 0.000e+00 | 71.402 |
| (-1, -1, 0, -1) | COMPLETE | PASS | 2182.214810 | 2182.214794 | 0.000001 | 7.948e-13 | 0.000e+00 | 73.230 |
| (-1, -1, 0, 0) | COMPLETE | PASS | 2181.356113 | 2181.356095 | 0.000001 | 7.199e-13 | 0.000e+00 | 62.422 |
| (-1, -1, 0, 1) | COMPLETE | PASS | 2181.075857 | 2181.075838 | 0.000001 | 4.965e-13 | 0.000e+00 | 101.663 |
| (-1, -1, 1, -1) | COMPLETE | PASS | 2181.671715 | 2181.671700 | 0.000001 | 5.112e-13 | 0.000e+00 | 42.488 |
| (-1, -1, 1, 0) | COMPLETE | PASS | 2180.953640 | 2180.953626 | 0.000001 | 6.020e-13 | 0.000e+00 | 66.593 |
| (-1, -1, 1, 1) | COMPLETE | PASS | 2180.813754 | 2180.813737 | 0.000001 | 8.700e-13 | 0.000e+00 | 69.114 |
| (-1, 0, -1, -1) | COMPLETE | PASS | 2183.930096 | 2183.930078 | 0.000001 | 6.110e-13 | 0.000e+00 | 88.407 |
| (-1, 0, -1, 0) | COMPLETE | PASS | 2182.762792 | 2182.762775 | 0.000001 | 7.998e-13 | 0.000e+00 | 68.489 |
| (-1, 0, -1, 1) | COMPLETE | PASS | 2182.174145 | 2182.174129 | 0.000001 | 1.099e-12 | 0.000e+00 | 85.013 |
| (-1, 0, 0, -1) | COMPLETE | PASS | 2183.057160 | 2183.057143 | 0.000001 | 5.112e-13 | 0.000e+00 | 63.567 |
| (-1, 0, 0, 0) | COMPLETE | PASS | 2182.030633 | 2182.030617 | 0.000001 | 5.905e-13 | 0.000e+00 | 88.044 |
| (-1, 0, 0, 1) | COMPLETE | PASS | 2181.582571 | 2181.582554 | 0.000001 | 8.897e-13 | 0.000e+00 | 57.678 |
| (-1, 0, 1, -1) | COMPLETE | PASS | 2182.577759 | 2182.577746 | 0.000001 | 1.019e-12 | 0.000e+00 | 59.379 |
| (-1, 0, 1, 0) | COMPLETE | PASS | 2181.691875 | 2181.691865 | 0.000000 | 4.193e-13 | 0.000e+00 | 83.495 |
| (-1, 0, 1, 1) | COMPLETE | PASS | 2181.384207 | 2181.384191 | 0.000001 | 4.975e-13 | 0.000e+00 | 108.334 |
| (-1, 1, -1, -1) | COMPLETE | PASS | 2185.064391 | 2185.064374 | 0.000001 | 5.463e-13 | 0.000e+00 | 92.464 |
| (-1, 1, -1, 0) | COMPLETE | PASS | 2183.729238 | 2183.729220 | 0.000001 | 4.784e-13 | 0.000e+00 | 57.641 |
| (-1, 1, -1, 1) | COMPLETE | PASS | 2182.972658 | 2182.972641 | 0.000001 | 4.145e-13 | 0.000e+00 | 100.737 |
| (-1, 1, 0, -1) | COMPLETE | PASS | 2184.255135 | 2184.255119 | 0.000001 | 6.191e-13 | 0.000e+00 | 93.128 |
| (-1, 1, 0, 0) | COMPLETE | PASS | 2183.060770 | 2183.060752 | 0.000001 | 5.604e-13 | 0.000e+00 | 75.769 |
| (-1, 1, 0, 1) | COMPLETE | PASS | 2182.444788 | 2182.444770 | 0.000001 | 6.489e-13 | 0.000e+00 | 59.542 |
| (-1, 1, 1, -1) | COMPLETE | PASS | 2183.839316 | 2183.839297 | 0.000001 | 4.911e-13 | 0.000e+00 | 107.812 |
| (-1, 1, 1, 0) | COMPLETE | PASS | 2182.785613 | 2182.785596 | 0.000001 | 6.640e-13 | 0.000e+00 | 79.011 |
| (-1, 1, 1, 1) | COMPLETE | PASS | 2182.310047 | 2182.310033 | 0.000001 | 6.678e-13 | 0.000e+00 | 84.697 |
| (0, -1, -1, -1) | COMPLETE | PASS | 2184.482108 | 2184.482094 | 0.000001 | 3.197e-12 | 0.000e+00 | 82.145 |
| (0, -1, -1, 0) | COMPLETE | PASS | 2183.341769 | 2183.341753 | 0.000001 | 2.616e-12 | 0.000e+00 | 88.412 |
| (0, -1, -1, 1) | COMPLETE | PASS | 2182.780208 | 2182.780191 | 0.000001 | 1.024e-12 | 0.000e+00 | 73.378 |
| (0, -1, 0, -1) | COMPLETE | PASS | 2183.151507 | 2183.151489 | 0.000001 | 1.233e-12 | 0.000e+00 | 68.049 |
| (0, -1, 0, 0) | COMPLETE | PASS | 2182.152044 | 2182.152029 | 0.000001 | 1.109e-12 | 0.000e+00 | 70.434 |
| (0, -1, 0, 1) | COMPLETE | PASS | 2181.731219 | 2181.731207 | 0.000001 | 5.347e-13 | 0.000e+00 | 79.699 |
| (0, -1, 1, -1) | COMPLETE | PASS | 2182.214810 | 2182.214795 | 0.000001 | 8.171e-13 | 0.000e+00 | 53.769 |
| (0, -1, 1, 0) | COMPLETE | PASS | 2181.356113 | 2181.356102 | 0.000000 | 7.276e-13 | 0.000e+00 | 62.989 |
| (0, -1, 1, 1) | COMPLETE | PASS | 2181.075857 | 2181.075839 | 0.000001 | 7.102e-13 | 0.000e+00 | 86.469 |
| (0, 0, -1, -1) | COMPLETE | PASS | 2185.196883 | 2185.196866 | 0.000001 | 8.813e-13 | 0.000e+00 | 83.533 |
| (0, 0, -1, 0) | COMPLETE | PASS | 2183.888700 | 2183.888684 | 0.000001 | 1.565e-12 | 0.000e+00 | 85.354 |
| (0, 0, -1, 1) | COMPLETE | PASS | 2183.159311 | 2183.159292 | 0.000001 | 9.521e-13 | 0.000e+00 | 86.550 |
| (0, 0, 0, -1) | COMPLETE | PASS | 2183.930096 | 2183.930079 | 0.000001 | 6.432e-13 | 0.000e+00 | 113.548 |
| (0, 0, 0, 0) | COMPLETE | PASS | 2182.762792 | 2182.762774 | 0.000001 | 7.320e-13 | 0.000e+00 | 48.735 |
| (0, 0, 0, 1) | COMPLETE | PASS | 2182.174145 | 2182.174128 | 0.000001 | 8.789e-13 | 0.000e+00 | 71.905 |
| (0, 0, 1, -1) | COMPLETE | PASS | 2183.057160 | 2183.057142 | 0.000001 | 5.414e-13 | 0.000e+00 | 64.244 |
| (0, 0, 1, 0) | COMPLETE | PASS | 2182.030633 | 2182.030621 | 0.000001 | 1.068e-12 | 0.000e+00 | 74.040 |
| (0, 0, 1, 1) | COMPLETE | PASS | 2181.582571 | 2181.582553 | 0.000001 | 3.835e-13 | 0.000e+00 | 78.359 |
| (0, 1, -1, -1) | COMPLETE | PASS | 2186.267417 | 2186.267399 | 0.000001 | 9.731e-13 | 0.000e+00 | 74.857 |
| (0, 1, -1, 0) | COMPLETE | PASS | 2184.791383 | 2184.791363 | 0.000001 | 5.827e-13 | 0.000e+00 | 82.469 |
| (0, 1, -1, 1) | COMPLETE | PASS | 2183.894056 | 2183.894042 | 0.000001 | 7.000e-13 | 0.000e+00 | 81.359 |
| (0, 1, 0, -1) | COMPLETE | PASS | 2185.064391 | 2185.064374 | 0.000001 | 4.533e-13 | 0.000e+00 | 105.719 |
| (0, 1, 0, 0) | COMPLETE | PASS | 2183.729238 | 2183.729226 | 0.000001 | 8.385e-13 | 0.000e+00 | 63.481 |
| (0, 1, 0, 1) | COMPLETE | PASS | 2182.972658 | 2182.972641 | 0.000001 | 3.995e-13 | 0.000e+00 | 89.123 |
| (0, 1, 1, -1) | COMPLETE | PASS | 2184.255135 | 2184.255122 | 0.000001 | 5.189e-13 | 0.000e+00 | 41.343 |
| (0, 1, 1, 0) | COMPLETE | PASS | 2183.060770 | 2183.060751 | 0.000001 | 5.483e-13 | 0.000e+00 | 121.719 |
| (0, 1, 1, 1) | COMPLETE | PASS | 2182.444788 | 2182.444769 | 0.000001 | 4.616e-13 | 0.000e+00 | 62.069 |
| (1, -1, -1, -1) | COMPLETE | PASS | 2186.206820 | 2186.206809 | 0.000000 | 9.948e-13 | 0.000e+00 | 92.492 |
| (1, -1, -1, 0) | COMPLETE | PASS | 2184.925527 | 2184.925512 | 0.000001 | 2.075e-12 | 0.000e+00 | 80.084 |
| (1, -1, -1, 1) | COMPLETE | PASS | 2184.223098 | 2184.223080 | 0.000001 | 1.194e-12 | 0.000e+00 | 101.530 |
| (1, -1, 0, -1) | COMPLETE | PASS | 2184.482108 | 2184.482093 | 0.000001 | 1.765e-12 | 0.000e+00 | 73.885 |
| (1, -1, 0, 0) | COMPLETE | PASS | 2183.341769 | 2183.341752 | 0.000001 | 2.658e-12 | 0.000e+00 | 102.314 |
| (1, -1, 0, 1) | COMPLETE | PASS | 2182.780208 | 2182.780190 | 0.000001 | 1.024e-12 | 0.000e+00 | 56.471 |
| (1, -1, 1, -1) | COMPLETE | PASS | 2183.151507 | 2183.151487 | 0.000001 | 1.112e-12 | 0.000e+00 | 67.440 |
| (1, -1, 1, 0) | COMPLETE | PASS | 2182.152044 | 2182.152028 | 0.000001 | 1.205e-12 | 0.000e+00 | 82.370 |
| (1, -1, 1, 1) | COMPLETE | PASS | 2181.731219 | 2181.731201 | 0.000001 | 6.245e-13 | 0.000e+00 | 82.397 |
| (1, 0, -1, -1) | COMPLETE | PASS | 2186.857745 | 2186.857730 | 0.000001 | 6.542e-13 | 0.000e+00 | 89.063 |
| (1, 0, -1, 0) | COMPLETE | PASS | 2185.408612 | 2185.408599 | 0.000001 | 1.467e-12 | 0.000e+00 | 95.777 |
| (1, 0, -1, 1) | COMPLETE | PASS | 2184.538357 | 2184.538342 | 0.000001 | 1.241e-12 | 0.000e+00 | 75.504 |
| (1, 0, 0, -1) | COMPLETE | PASS | 2185.196883 | 2185.196864 | 0.000001 | 9.694e-13 | 0.000e+00 | 94.856 |
| (1, 0, 0, 0) | COMPLETE | PASS | 2183.888700 | 2183.888683 | 0.000001 | 1.551e-12 | 0.000e+00 | 72.376 |
| (1, 0, 0, 1) | COMPLETE | PASS | 2183.159311 | 2183.159294 | 0.000001 | 8.831e-13 | 0.000e+00 | 57.626 |
| (1, 0, 1, -1) | COMPLETE | PASS | 2183.930096 | 2183.930081 | 0.000001 | 5.964e-13 | 0.000e+00 | 128.251 |
| (1, 0, 1, 0) | COMPLETE | PASS | 2182.762792 | 2182.762773 | 0.000001 | 6.584e-13 | 0.000e+00 | 57.791 |
| (1, 0, 1, 1) | COMPLETE | PASS | 2182.174145 | 2182.174131 | 0.000001 | 5.630e-13 | 0.000e+00 | 84.852 |
| (1, 1, -1, -1) | COMPLETE | PASS | 2187.864449 | 2187.864429 | 0.000001 | 8.579e-13 | 0.000e+00 | 84.058 |
| (1, 1, -1, 0) | COMPLETE | PASS | 2186.247474 | 2186.247455 | 0.000001 | 5.969e-13 | 0.000e+00 | 73.159 |
| (1, 1, -1, 1) | COMPLETE | PASS | 2185.209283 | 2185.209266 | 0.000001 | 7.938e-13 | 0.000e+00 | 80.022 |
| (1, 1, 0, -1) | COMPLETE | PASS | 2186.267417 | 2186.267400 | 0.000001 | 5.747e-13 | 0.000e+00 | 72.861 |
| (1, 1, 0, 0) | COMPLETE | PASS | 2184.791383 | 2184.791371 | 0.000001 | 5.979e-13 | 0.000e+00 | 71.802 |
| (1, 1, 0, 1) | COMPLETE | PASS | 2183.894056 | 2183.894044 | 0.000001 | 5.365e-13 | 0.000e+00 | 76.015 |
| (1, 1, 1, -1) | COMPLETE | PASS | 2185.064391 | 2185.064375 | 0.000001 | 4.721e-13 | 0.000e+00 | 136.370 |
| (1, 1, 1, 0) | COMPLETE | PASS | 2183.729238 | 2183.729229 | 0.000000 | 4.629e-13 | 0.000e+00 | 60.383 |
| (1, 1, 1, 1) | COMPLETE | PASS | 2182.972658 | 2182.972643 | 0.000001 | 4.637e-13 | 0.000e+00 | 104.043 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B1 | EXHAUSTIVE_CARTESIAN_AUDIT | 0 | 81 | True | 0 | 0 | global_gap_tolerance | 0 |
| M | factorized_per_pst_one_hot | 12 | 81 | False | 48 | 67 | gap_tolerance | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 4 | 1 | scenario_preprocessing_and_fixed_tap_oracles | spawn_process | 3 | 3 | 1 | 139.891 | 408.358 | 2.919 | 0 |

## Interpretation

The external B1 audit selects tap `(-1, -1, 1, 1)` with objective `2180.813754348`.
B1 is the only row that materializes the Cartesian tap product.
M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `3` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Scenario parallelism changes only the execution schedule: every active scenario oracle is solved, and cuts are aggregated in the declared scenario order.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
