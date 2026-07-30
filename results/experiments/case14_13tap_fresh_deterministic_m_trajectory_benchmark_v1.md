# pglib_opf_case14_ieee PST Comparator Gate

Status: PARTIAL
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `bd5c568621de65e4b0922317010868bc7fa94173807faa10ea8fdbbe77c28106`
- PST branches: `(0, 1, 2, 7)`
- PST on cycle: `True`
- tap domains: `((-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6))`
- direct tap cost: `0.0`
- placement rule: `predeclared_external`
- placement information: `no_discrete_optimum_used`

## Run Configuration

- ac_solver_threads_per_worker: `4`
- branching_certificate_wall_fraction: `0.0`
- bridge_ac_or_root_result_opened_by_m: `false`
- cartesian_truth_opened_by_m: `false`
- case14_fresh_bridge_go_gate_sha256: `4f2fe3d38683ed63ae0c0ba50d7dac54d5bb91c4205d2789bbc4882a95ee8aa9`
- case14_fresh_m_trajectory_preregistration_sha256: `9e8151ea5f686d5894af941baa47122c3938c541042dde900e735d9655cc7782`
- claim_scope: `TRAINING_TRAJECTORY_NOT_CLOSURE`
- comparison_core_budget: `4`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- fractional_reanchor_interaction_order: `1`
- go_gate_bridge_result_sha256: `afb5fedbf2f084515e9c8947c5a41ff6b8060885917caae894b98669d5afb654`
- leaf_artificial_penalty: `1000000.0`
- leaf_local_parametric_obbt_max_targets: `0`
- leaf_local_parametric_obbt_wall_fraction: `0.4`
- leaf_parametric_wall_fraction: `0.4`
- luo_initial_tap_policy: `zero_tap_then_master`
- luo_relative_gap_tolerance: `0.01`
- m_input_scope: `factor_only_scenario_and_boolean_hash_gate_only`
- m_root_first_schedule: `b5_equivalent_root_cut_then_same_tree_continuation`
- maximum_concurrent_ac_solver_threads: `4`
- nominal_probabilities_json: `[1.0]`
- obbt_solver_name: `GUROBI_NATIVE`
- obbt_solver_threads: `1`
- partition_reference_max_rounds: `6`
- partition_transfer_mode: `full`
- perspective_anchor_interaction_order: `1`
- scenario_artifact_sha256: `8d3be71f8af39934993248d8b72d1476ed78422d9e6c2bf761fdb32ba61208c6`
- scenario_count_active: `1`
- scenario_count_declared: `1`
- scenario_definition_kind: `bus_profile`
- scenario_factor_hashes_json: `["ace26a89f7b2e558450250fcefbb21a3644c82c4d5aad57b3be6cb1f738dc1e2"]`
- scenario_generator_configuration_json: `{"non_load_case_data":"unchanged","power_factor_rule":"same_bus_multiplier_for_active_and_reactive_demand","selected_predeclared_row_index":1,"selection_frozen_before_original_ac":"true","source_scenario_artifact_sha256":"8d3be71f8af39934993248d8b72d1476ed78422d9e6c2bf761fdb32ba61208c6"}`
- scenario_generator_name: `case14_predeclared_fresh_draw_deterministic_v1`
- scenario_load_multipliers_json: `[1.1700000000000002]`
- scenario_names_json: `["formal_seed2026073011_draw01"]`
- scenario_parallel_backend: `sequential`
- scenario_parallel_policy: `all_active_scenarios_declared_order`
- scenario_parallel_stage_policy: `scenario_preprocessing_and_fixed_tap_oracles`
- scenario_parallel_workers: `1`
- scenario_power_factor_convention: `same_bus_multiplier_for_pd_and_qd`
- scenario_role: `INTEGRATION`
- scenario_set_fingerprint: `86d7b0226b8872734841d74a0f7f58af96939778ffde86db938443a6ddb5970f`
- screened_tap_opened_by_m: `false`
- spatial_continuation_wall_fraction: `0.25`
- total_variation_radius: `0.0`
- total_variation_radius_convention: `l1_probability_distance`
- training_artifact_opened_by_m: `false`
- use_leaf_parametric_cuts: `true`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | PARTIAL | (0, 0, 0, 0) | 3481.617209 | 2407.146540 | 30.861252 | 2.382e-11 | 0.000e+00 | 3 | 3 | 2 | 1 | 33 | 0 | 904 | 4240 | 1804.289 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| M | factorized_per_pst_one_hot | 52 | 28561 | False | 208 | 53 | wall_time_limit | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 4 | 4 | scenario_preprocessing_and_fixed_tap_oracles | sequential | 1 | 1 | 4 | 283.145 | 283.142 | 1.000 | 0 |

## Leaf Feasibility Regions

| Method | Attempts | Required | Accepted | Max absolute dual gap | Max relative dual gap | Min anchor margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 14 | 12 | 12 | 3.253e-08 | 3.253e-08 | 1.287e-04 |

## Interpretation

M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `1` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Scenario parallelism changes only the execution schedule: every active scenario oracle is solved, and cuts are aggregated in the declared scenario order.
This run installs `2` exact no-good feasibility cuts for first-stage tap vectors with a global AC infeasibility proof; no time-limited vector is excluded.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
