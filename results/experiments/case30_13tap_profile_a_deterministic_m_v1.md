# Case30 13-Position Profile-A Deterministic M

Status: `PARTIAL_DETERMINISTIC_M_NO_GO`
Tap: `(4, 0)`
Interval: `[6726.843487025159, 6727.221116362943]`
Gap: `0.005613452140954502%`
Strict Luo: `PASS`
Integrated Kocuk-Luo: `PASS`
Final spatial: `PASS`
Original AC: `True`
Combined access: `39/169`

Benefit and an independent discrete-AC comparator remain firewalled
post-M stages and are not credited by this artifact.

# pglib_opf_case30_ieee PST Comparator Gate

Status: PARTIAL
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `cae3290639d989731d32428aacf30c0b918bc91db73bc54791f3aa62d3f76c70`
- PST branches: `(0, 17)`
- PST on cycle: `True`
- tap domains: `((-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6))`
- direct tap cost: `0.0`
- placement rule: `predeclared_external`
- placement information: `no_discrete_optimum_used`

## Run Configuration

- ac_solver_threads_per_worker: `4`
- branching_certificate_wall_fraction: `0.25`
- cartesian_tap_vectors_materialized: `false`
- case30_deterministic_preregistration_sha256: `0df5dec965f24e11b0430c9ee0f7732c0d50c842754029b478f09a7300fadf2f`
- case30_execution_amendment_sha256: `2d985ae319beb938a23361edf83a362aee1d53b5ca16963116d949299bdaac53`
- comparison_core_budget: `4`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- fractional_reanchor_interaction_order: `1`
- leaf_artificial_penalty: `1000000.0`
- leaf_local_parametric_obbt_max_targets: `0`
- leaf_local_parametric_obbt_wall_fraction: `0.4`
- leaf_parametric_wall_fraction: `0.4`
- luo_initial_tap_policy: `zero_tap_then_master`
- luo_relative_gap_tolerance: `0.005`
- m_reads_benefit_or_comparator_artifact: `false`
- m_reads_prior_robust_m_artifact: `false`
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
- scenario_factor_hashes_json: `["fa62aff6e4c97e5d00e11e2695c22a7b3491d1248b40a408077d8a0735b6ca2a"]`
- scenario_generator_configuration_json: `{"non_load_network_data":"unchanged","power_factor_rule":"same_bus_multiplier_for_pd_and_qd","selection_scope":"post_boundary_deterministic_isolation","source_factor_sha256":"fa62aff6e4c97e5d00e11e2695c22a7b3491d1248b40a408077d8a0735b6ca2a","source_scenario_index":1,"source_scenario_set_fingerprint":"58bcabefdf8628171c97f4df2a1aa78e8d0497d3eae324244c5528bd20ae0648"}`
- scenario_generator_name: `frozen_case30_profile_a_deterministic_isolation_v1`
- scenario_load_multipliers_json: `[1.0000000000000002]`
- scenario_names_json: `["congestion_profile_a"]`
- scenario_parallel_backend: `sequential`
- scenario_parallel_policy: `all_active_scenarios_declared_order`
- scenario_parallel_stage_policy: `scenario_preprocessing_and_fixed_tap_oracles`
- scenario_parallel_workers: `1`
- scenario_power_factor_convention: `same_bus_multiplier_for_pd_and_qd`
- scenario_role: `INTEGRATION`
- scenario_selection_scope: `post_boundary_deterministic_isolation`
- scenario_set_fingerprint: `a278b8a3e21dd6c7bc9bfbd04b3224fd87fa784986ab7edf52e27ebebc63c401`
- single_scenario_set_fingerprint: `a278b8a3e21dd6c7bc9bfbd04b3224fd87fa784986ab7edf52e27ebebc63c401`
- source_full_scenario_set_fingerprint: `58bcabefdf8628171c97f4df2a1aa78e8d0497d3eae324244c5528bd20ae0648`
- spatial_continuation_wall_fraction: `0.25`
- total_variation_radius: `0.0`
- total_variation_radius_convention: `l1_probability_distance`
- use_leaf_parametric_cuts: `true`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | OBBT failures | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | PARTIAL | (4, 0) | 6727.221116 | 6726.843487 | 0.005613 | 3.274e-11 | 0.000e+00 | 35 | 35 | 28 | 8 | 206 | 0 | 10320 | 1 | 4427 | 4899.326 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| M | factorized_per_pst_one_hot | 26 | 169 | False | 104 | 27 | gap_tolerance | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 4 | 4 | scenario_preprocessing_and_fixed_tap_oracles | sequential | 1 | 1 | 4 | 4189.780 | 4189.754 | 1.000 | 0 |

## Leaf Feasibility Regions

| Method | Attempts | Required | Accepted | Max absolute dual gap | Max relative dual gap | Min anchor margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 63 | 38 | 38 | 1.873e-06 | 1.873e-06 | 1.018e-05 |

## Interpretation

M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `8` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Scenario parallelism changes only the execution schedule: every active scenario oracle is solved, and cuts are aggregated in the declared scenario order.
This run installs `17` exact no-good feasibility cuts for first-stage tap vectors with a global AC infeasibility proof; no time-limited vector is excluded.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
