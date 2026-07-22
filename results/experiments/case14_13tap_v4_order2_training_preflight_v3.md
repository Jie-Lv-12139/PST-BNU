# Case14 Order-Two Pure-Transfer Training Preflight

Status: `PARTIAL_ORDER2_TRAINING_NO_GO`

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
- branching_certificate_wall_fraction: `0.2`
- claim_scope: `CASE14_ORDER2_TRAINING_ONLY_NOT_FORMAL_EVIDENCE`
- comparison_core_budget: `4`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- formal_scenarios_opened: `false`
- fractional_reanchor_interaction_order: `2`
- interaction_order_change: `existing_pure_pobbt_and_fractional_reanchor_only`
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
- obbt_solver_threads: `1`
- partition_reference_max_rounds: `6`
- partition_transfer_mode: `full`
- perspective_anchor_interaction_order: `2`
- registration_sha256: `8a050c1313bb18524bb80c38a8bf32417e47508960c37f4acaf30fbdbf54068e`
- scenario_count_active: `1`
- scenario_count_declared: `1`
- scenario_definition_kind: `bus_profile`
- scenario_factor_hashes_json: `["496cd93beed9d1a9535a2eb17ed66c80ca7a15eb889f91aced5d5819b9bf107e"]`
- scenario_generator_configuration_json: `{"alpha":0.5,"formal_use":"false","source_artifact":"results/experiments/case14_13tap_v2_training_stable_segment.json"}`
- scenario_generator_name: `case14_order2_training_midsegment_v1`
- scenario_load_multipliers_json: `[1.17]`
- scenario_names_json: `["case14_order2_training_direction_alpha0p5"]`
- scenario_parallel_backend: `sequential`
- scenario_parallel_policy: `all_active_scenarios_declared_order`
- scenario_parallel_stage_policy: `scenario_preprocessing_and_fixed_tap_oracles`
- scenario_parallel_workers: `1`
- scenario_power_factor_convention: `same_bus_multiplier_for_pd_and_qd`
- scenario_role: `TRAIN`
- scenario_set_fingerprint: `9bca309134835afc21a64325c06b88e07be5fdde817516f22e77454c54ffafe2`
- spatial_continuation_wall_fraction: `0.25`
- total_variation_radius: `0.0`
- total_variation_radius_convention: `l1_probability_distance`
- training_truth_injected_into_master: `false`
- use_leaf_parametric_cuts: `true`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | OBBT failures | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | PARTIAL | (0, 0, 0, 0) | 3272.639991 | 2420.826410 | 26.028331 | 2.330e-11 | 0.000e+00 | 21 | 21 | 19 | 2 | 47 | 0 | 2179 | 1 | 85360 | 14021.534 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| M | factorized_per_pst_one_hot | 52 | 28561 | False | 208 | 1067 | wall_time_limit | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 4 | 4 | scenario_preprocessing_and_fixed_tap_oracles | sequential | 1 | 1 | 4 | 11983.291 | 11983.243 | 1.000 | 0 |

## Leaf Feasibility Regions

| Method | Attempts | Required | Accepted | Max absolute dual gap | Max relative dual gap | Min anchor margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 2 | 0 | 0 | 0.000e+00 | 0.000e+00 | NA |

## Interpretation

M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `2` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Scenario parallelism changes only the execution schedule: every active scenario oracle is solved, and cuts are aggregated in the declared scenario order.
This run installs `19` exact no-good feasibility cuts for first-stage tap vectors with a global AC infeasibility proof; no time-limited vector is excluded.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
