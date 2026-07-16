# pglib_opf_case5_pjm PST Comparator Gate

Status: PARTIAL
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `cadf7501a15c2d508820493cef6acc85757274197e74c40bcec4fc4ecf619e6f`
- PST branches: `(5,)`
- PST on cycle: `True`
- tap domains: `((-2, 0, 2),)`
- direct tap cost: `0.0`
- placement rule: `predeclared_external`
- placement information: `no_discrete_optimum_used`

## Run Configuration

- ac_solver_threads_per_worker: `1`
- comparison_core_budget: `2`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- leaf_artificial_penalty: `1000000.0`
- leaf_parametric_wall_fraction: `0.25`
- luo_initial_tap_policy: `zero_tap_then_master`
- m_root_first_schedule: `b5_equivalent_root_cut_then_same_tree_continuation`
- maximum_concurrent_ac_solver_threads: `2`
- nominal_probabilities_json: `[0.5,0.5]`
- scenario_count_active: `2`
- scenario_count_declared: `2`
- scenario_definition_kind: `bus_profile`
- scenario_factor_hashes_json: `["cf237800d9c290450d67665995089aeb9c93744b971e36f2a0d14da86e3e0895","37d939f5f4f43bc829b898c89941c9caa374cfd4d5c067fae8fc064c7d1bc3b1"]`
- scenario_generator_configuration_json: `{"global_log_sigma":0.03,"local_log_sigma":0.05,"maximum_multiplier":1.2,"minimum_multiplier":0.8,"scenario_count":2,"seed":20260716,"smoothing_steps":2,"smoothing_weight":0.6}`
- scenario_generator_name: `graph_smoothed_lognormal_v1`
- scenario_load_multipliers_json: `[1.0001618684445734,0.9997141141267605]`
- scenario_names_json: `["train_seed20260716_draw0000","train_seed20260716_draw0001"]`
- scenario_parallel_backend: `spawn_process`
- scenario_parallel_policy: `all_active_scenarios_declared_order`
- scenario_parallel_stage_policy: `scenario_preprocessing_and_fixed_tap_oracles`
- scenario_parallel_workers: `2`
- scenario_power_factor_convention: `same_bus_multiplier_for_pd_and_qd`
- scenario_role: `TRAIN`
- scenario_set_fingerprint: `8579d45359e78390c8b416e0f9d036136609a7f1a384c4ddb19bb804291aac19`
- spatial_continuation_wall_fraction: `0.5`
- total_variation_radius: `0.1`
- total_variation_radius_convention: `l1_probability_distance`
- use_leaf_parametric_cuts: `true`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | PARTIAL | (-2,) | 15005.084630 | 15005.084597 | 0.000000 | 8.547e-12 | 0.000e+00 | 3 | 3 | 2 | 6 | 84 | 6 | 1348 | 32 | 128.957 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| M | factorized_per_pst_one_hot | 3 | 3 | False | 12 | 4 | gap_tolerance | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 2 | 1 | scenario_preprocessing_and_fixed_tap_oracles | spawn_process | 2 | 2 | 1 | 126.424 | 252.735 | 1.999 | 0 |

## Leaf Certificate Failures

| Method | Scenario | Tap | Leaf | Reason | Fixed status | Primal | Absolute gap | Relative gap | Artificial slack | Closure gap |
| --- | --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| M | train_seed20260716_draw0000 | (2,) | 10 | dual_objective_gap | optimal_inaccurate | 20145.1418 | 1.692e-03 | 8.397e-08 | 0.000e+00 | 1.225e-04 |
| M | train_seed20260716_draw0001 | (2,) | 13 | dual_objective_gap | optimal | 20060.483 | 6.010e-03 | 2.996e-07 | 0.000e+00 | 4.354e-02 |

## Interpretation

M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `6` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Scenario parallelism changes only the execution schedule: every active scenario oracle is solved, and cuts are aggregated in the declared scenario order.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
