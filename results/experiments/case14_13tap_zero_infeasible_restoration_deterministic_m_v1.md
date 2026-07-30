# Case14 Zero-Infeasible 13-Position Deterministic M

Status: `PARTIAL_CASE14_RESTORATION_M_NO_GO`
Tap: `(2, -6, 5, 1)`
Interval: `[2375.6181045988556, 3259.3033071546342]`
Gap: `27.11270229487277%`
Strict Luo: `PASS`
Integrated Kocuk-Luo: `PASS`
Final spatial: `PASS`
Selected original AC: `True`
Factorized nonenumeration: `True`

Zero is allowed to be exactly infeasible. This row claims
feasibility restoration and certified optimization over feasible
taps, not a percentage objective benefit relative to zero.

# pglib_opf_case14_ieee PST Comparator Gate

Status: PARTIAL
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `bd5c568621de65e4b0922317010868bc7fa94173807faa10ea8fdbbe77c28106`
- PST branches: `(0, 2, 5, 9)`
- PST on cycle: `True`
- tap domains: `((-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6))`
- direct tap cost: `0.0`
- placement rule: `predeclared_external`
- placement information: `no_discrete_optimum_used`

## Run Configuration

- ac_solver_threads_per_worker: `4`
- branching_certificate_wall_fraction: `0.25`
- cartesian_truth_opened_by_m: `false`
- case14_restoration_m_preregistration_sha256: `3c39e776e1f33de58cb3594efae1937c06c3d88a3ddd70b3d8a41614a429a052`
- claim_scope: `ZERO_INFEASIBLE_FEASIBILITY_RESTORATION_AND_DETERMINISTIC_KOCUK_LUO_CLOSURE`
- comparison_core_budget: `4`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- formal_factor_sha256: `b3056ddadbc56ee455cb0ec15d146dbe2b0be066fee1cccd9fbdd206d6e67cc8`
- formal_gate_result_parsed_by_m_runner: `false`
- formal_gate_tap_rank_objective_bound_state_cut_dual_opened_by_m: `false`
- formal_scenario_sha256: `43abe411714dea357059443c4633e41baf9f328e6458fd9b09a86261e88c71fd`
- fractional_reanchor_interaction_order: `1`
- go_token_sha256: `5be90c9a9ec1fe1f7b655ab838f1e034499d60a8061f3682f5b39bdb6ade5e57`
- leaf_artificial_penalty: `1000000.0`
- leaf_local_parametric_obbt_max_targets: `0`
- leaf_local_parametric_obbt_wall_fraction: `0.4`
- leaf_parametric_wall_fraction: `0.4`
- luo_initial_tap_policy: `zero_tap_then_master`
- luo_relative_gap_tolerance: `0.02`
- m_input_scope: `factor_placement_domain_boolean_go_and_frozen_settings_only`
- m_root_first_schedule: `b5_equivalent_root_cut_then_same_tree_continuation`
- maximum_concurrent_ac_solver_threads: `4`
- nominal_probabilities_json: `[1.0]`
- obbt_solver_name: `GUROBI_NATIVE`
- obbt_solver_threads: `4`
- partition_reference_max_rounds: `6`
- partition_transfer_mode: `full`
- perspective_anchor_interaction_order: `1`
- scenario_count_active: `1`
- scenario_count_declared: `1`
- scenario_definition_kind: `bus_profile`
- scenario_factor_hashes_json: `["1e90579058bceea3bd6b8749a1d3aca374bd2da46ae1c14430733ae50202029c"]`
- scenario_generator_configuration_json: `{"non_load_network_data":"unchanged","power_factor_rule":"same_bus_multiplier_for_pd_and_qd","relative_log_sigma":0.0005,"seed":2026073001,"source_factor_sha256":"b3056ddadbc56ee455cb0ec15d146dbe2b0be066fee1cccd9fbdd206d6e67cc8"}`
- scenario_generator_name: `case14_zero_infeasible_restoration_formal_v1`
- scenario_load_multipliers_json: `[1.1700000000000004]`
- scenario_names_json: `["case14_restoration_seed2026073001_draw0000"]`
- scenario_parallel_backend: `sequential`
- scenario_parallel_policy: `all_active_scenarios_declared_order`
- scenario_parallel_stage_policy: `scenario_preprocessing_and_fixed_tap_oracles`
- scenario_parallel_workers: `1`
- scenario_power_factor_convention: `same_bus_multiplier_for_pd_and_qd`
- scenario_role: `INTEGRATION`
- scenario_set_fingerprint: `367abf05fff27b8f1357b5b3451925484a12f3bf957b914a8317a4d1f97d324a`
- spatial_continuation_wall_fraction: `0.25`
- total_variation_radius: `0.0`
- total_variation_radius_convention: `l1_probability_distance`
- training_truth_opened_by_m: `false`
- use_leaf_parametric_cuts: `true`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | PARTIAL | (2, -6, 5, 1) | 3259.303307 | 2375.618105 | 27.112702 | 2.984e-11 | 0.000e+00 | 651 | 651 | 644 | 8 | 852 | 0 | 56569 | 4240 | 5424.210 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| M | factorized_per_pst_one_hot | 52 | 28561 | False | 208 | 53 | wall_time_limit | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 4 | 4 | scenario_preprocessing_and_fixed_tap_oracles | sequential | 1 | 1 | 4 | 5087.343 | 5087.290 | 1.000 | 0 |

## Leaf Feasibility Regions

| Method | Attempts | Required | Accepted | Max absolute dual gap | Max relative dual gap | Min anchor margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 1 | 1 | 1 | 2.065e-12 | 2.065e-12 | 5.533e-02 |

## Interpretation

M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `8` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Scenario parallelism changes only the execution schedule: every active scenario oracle is solved, and cuts are aggregated in the declared scenario order.
This run installs `613` exact no-good feasibility cuts for first-stage tap vectors with a global AC infeasibility proof; no time-limited vector is excluded.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
