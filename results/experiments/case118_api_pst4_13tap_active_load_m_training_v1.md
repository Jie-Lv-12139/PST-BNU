# Case118 API Active-Load Four-PST M Training

Status: `PARTIAL_NO_GO`
Alpha: `0.7`
Placement: `[36, 50, 76, 154]`
Selected tap: `[0, 0, 0, 0]`
Interval: `[152196.65709729094, 177196.38661017994]`
Gap: `14.108487193865137%`
Strict Luo: `PASS`
Integrated Kocuk-Luo: `PARTIAL`
Branch certificate: `PARTIAL`
Access: `19/28561`
Failed checks: `['gap_at_most_two_percent', 'far_nonzero_tap', 'integrated_kocuk_luo', 'branching_certificate', 'complete_leaf_dual_recovery', 'selected_tap_ac_physical', 'material_apparent_ac_benefit']`

This remains TRAIN evidence until an independent benefit certificate
and the sealed formal holdout are completed.

# pglib_opf_case118_ieee__api_active_homotopy_0.70 PST Comparator Gate

Status: PARTIAL
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `8a2c3bc2f086181a67d786b93397477189563d3c5615fc47c7df063f5a64a7ef`
- PST branches: `(36, 50, 76, 154)`
- PST on cycle: `True`
- tap domains: `((-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6))`
- direct tap cost: `0.0`
- placement rule: `predeclared_external`
- placement information: `no_discrete_optimum_used`

## Run Configuration

- ac_solver_threads_per_worker: `4`
- active_path_materialized_cartesian_taps: `false`
- branching_certificate_wall_fraction: `0.2`
- candidate_placement: `[36, 50, 76, 154]`
- claim_scope: `TRAIN_ONLY_FOUR_PST_THIRTEEN_POSITION_SCALE_CLOSURE_NOT_YET_FORMAL_HOLDOUT`
- comparison_core_budget: `4`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- execution_amendment_sha256: `b063fa4083a7f8899f2e60143f70c79243f36c5e1a3df833d4f6b92826dbeb8d`
- factor_only_alpha: `0.7`
- fractional_reanchor_interaction_order: `2`
- fractional_reanchor_max_rounds: `1`
- leaf_artificial_penalty: `1000000.0`
- leaf_local_parametric_obbt_max_targets: `0`
- leaf_local_parametric_obbt_wall_fraction: `0.4`
- leaf_parametric_wall_fraction: `0.4`
- luo_initial_tap_policy: `zero_tap_then_master`
- luo_relative_gap_tolerance: `0.02`
- m_root_first_schedule: `b5_equivalent_root_cut_then_same_tree_continuation`
- maximum_concurrent_ac_solver_threads: `4`
- nominal_probabilities_json: `[1.0]`
- obbt_solver_name: `GUROBI_NATIVE`
- obbt_solver_threads: `4`
- partition_reference_max_rounds: `6`
- partition_transfer_mode: `full`
- perspective_anchor_interaction_order: `1`
- physical_screen_payload_opened_before_m: `false`
- preregistration_sha256: `2f01fad356e6f513bb136256e000d0a04efa863a436bc072dcf9efc3f3c6b48b`
- root_payload_opened_before_m: `false`
- scenario_count_active: `1`
- scenario_count_declared: `1`
- scenario_definition_kind: `bus_profile`
- scenario_factor_hashes_json: `["f15906bb9b390074d0c6366ffc44ea0660948358a69c60f0c457daa5e311d3d0"]`
- scenario_generator_configuration_json: `{"alpha":"0.7","cartesian_tap_domain_materialized":"false","physical_screen_payload_opened_before_m":"false","root_payload_opened_before_m":"false","screened_tap_objective_bound_or_state_injected":"false"}`
- scenario_generator_name: `case118_api_active_load_homotopy_training_v1`
- scenario_load_multipliers_json: `[1.0]`
- scenario_names_json: `["case118_api_active_homotopy_alpha0p70_train"]`
- scenario_parallel_backend: `sequential`
- scenario_parallel_policy: `all_active_scenarios_declared_order`
- scenario_parallel_stage_policy: `scenario_preprocessing_and_fixed_tap_oracles`
- scenario_parallel_workers: `1`
- scenario_power_factor_convention: `same_bus_multiplier_for_pd_and_qd`
- scenario_role: `TRAIN`
- scenario_set_fingerprint: `bb6581f0aa118e0a81ba0291c349f6f9eb90ababba8f5933cc8d75a25369a967`
- screened_tap_objective_bound_or_state_injected: `false`
- spatial_continuation_wall_fraction: `0.25`
- total_variation_radius: `0.0`
- total_variation_radius_convention: `l1_probability_distance`
- use_leaf_parametric_cuts: `true`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | OBBT failures | pOBBT limited | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | PARTIAL | (0, 0, 0, 0) | 177196.386610 | 152196.657097 | 14.108487 | NA | NA | 19 | 19 | 18 | 2 | 30 | 0 | 1261 | 20 | 1 | 27228 | 16814.874 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| M | factorized_per_pst_one_hot | 52 | 28561 | False | 208 | 53 | wall_time_limit | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 4 | 4 | scenario_preprocessing_and_fixed_tap_oracles | sequential | 1 | 1 | 4 | 13087.838 | 13087.813 | 1.000 | 0 |

## Leaf Feasibility Regions

| Method | Attempts | Required | Accepted | Max absolute dual gap | Max relative dual gap | Min anchor margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 2 | 0 | 0 | 0.000e+00 | 0.000e+00 | NA |

## Interpretation

M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `2` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Scenario parallelism changes only the execution schedule: every active scenario oracle is solved, and cuts are aggregated in the declared scenario order.
A pOBBT wall limit retains every certified cut completed before expiry and skips the remaining strengthening problems; the resulting relaxation stays valid but the row is reported as PARTIAL.
This run installs `17` exact no-good feasibility cuts for first-stage tap vectors with a global AC infeasibility proof; no time-limited vector is excluded.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
