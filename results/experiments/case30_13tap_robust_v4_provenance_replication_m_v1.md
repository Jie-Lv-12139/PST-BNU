# Case30 Robust V4 Provenance Replication

Status: `PASS_CASE30_ROBUST_V4_CORE`
Tap: `(4, 0)`
Interval: `[6721.195620286526, 6721.195815958056]`
Gap: `2.9112606721976586e-06%`
Strict Luo: `PASS`
Integrated Kocuk-Luo: `PASS`
Branching certificate: `PASS`
Original AC physics: `True`
Combined access: `38/169`

Optional Pareto/reference construction counts remain diagnostic.
The historical M result was not opened by this replication.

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

- ac_solver_threads_per_worker: `1`
- base_physical_preregistration_sha256: `59854c84ac9ff79d666075a4d8a82ed8a7d21ed7ecb83eeb75456f84cc0baf8f`
- branching_certificate_wall_fraction: `0.25`
- cartesian_tap_vectors_materialized: `false`
- certificate_provenance_commit: `99bbbb3`
- comparison_core_budget: `4`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- exhaustive_truth_opened: `false`
- fractional_reanchor_interaction_order: `1`
- historical_b2_artifact_opened: `false`
- historical_m_artifact_opened: `false`
- leaf_artificial_penalty: `1000000.0`
- leaf_local_parametric_obbt_max_targets: `0`
- leaf_local_parametric_obbt_wall_fraction: `0.4`
- leaf_parametric_wall_fraction: `0.4`
- luo_initial_tap_policy: `zero_tap_then_master`
- luo_relative_gap_tolerance: `0.01`
- m_input_scope: `replication_preregistration_base_protocol_public_case_only`
- m_root_first_schedule: `b5_equivalent_root_cut_then_same_tree_continuation`
- maximum_concurrent_ac_solver_threads: `4`
- nominal_probabilities_json: `[0.25,0.25,0.25,0.25]`
- obbt_solver_name: `GUROBI_NATIVE`
- obbt_solver_threads: `1`
- optional_reference_failure_policy: `diagnostic_only`
- partition_reference_max_rounds: `6`
- partition_transfer_mode: `full`
- perspective_anchor_interaction_order: `1`
- replication_preregistration_sha256: `6c28ed384b35e454ff909cb90fd70a8add72522eccaa6452d4a2c1b51e655ebf`
- scenario_count_active: `4`
- scenario_count_declared: `4`
- scenario_definition_kind: `bus_profile`
- scenario_factor_hashes_json: `["388ea32ab91a517d4e4649519f02dcc6c9d589dabe5d9310c4773f0f161abeb6","fa62aff6e4c97e5d00e11e2695c22a7b3491d1248b40a408077d8a0735b6ca2a","2f8956c2b695a6a58ff5a1f17a9dd12a93c0acae196e76ce41f793f4a758cc8e","1edb1e7cd30adf15ba9c003c23fd93d5f99f7cceb75a0ecd91e71e149d3e317a"]`
- scenario_generator_configuration_json: `{"accepted_profile_a_index":4,"accepted_profile_b_index":1466,"interpolation_weight":0.95,"load_total_rule":"exact_active_load_preservation","maximum_multiplier":1.2,"minimum_multiplier":0.8,"raw_draw_count":5000,"seed":2026071710,"selection_scope":"pilot_dc_preselection_not_formal_test_data"}`
- scenario_generator_name: `dc_preselected_congestion_stress_v1`
- scenario_load_multipliers_json: `[1.0,1.0000000000000002,1.0000000000000002,1.0]`
- scenario_names_json: `["congestion_nominal","congestion_profile_a","congestion_profile_a_interpolated","congestion_profile_b"]`
- scenario_parallel_backend: `spawn_process`
- scenario_parallel_policy: `all_active_scenarios_declared_order`
- scenario_parallel_stage_policy: `scenario_preprocessing_and_fixed_tap_oracles`
- scenario_parallel_workers: `4`
- scenario_power_factor_convention: `same_bus_multiplier_for_pd_and_qd`
- scenario_role: `INTEGRATION`
- scenario_set_fingerprint: `58bcabefdf8628171c97f4df2a1aa78e8d0497d3eae324244c5528bd20ae0648`
- spatial_continuation_wall_fraction: `0.25`
- total_variation_radius: `0.1`
- total_variation_radius_convention: `l1_probability_distance`
- use_leaf_parametric_cuts: `true`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | OBBT failures | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | PARTIAL | (4, 0) | 6721.195816 | 6721.195620 | 0.000003 | 3.274e-11 | 0.000e+00 | 34 | 34 | 110 | 30 | 926 | 0 | 44392 | 2 | 17711 | 8039.875 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| M | factorized_per_pst_one_hot | 26 | 169 | False | 104 | 27 | gap_tolerance | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 4 | 1 | scenario_preprocessing_and_fixed_tap_oracles | spawn_process | 4 | 4 | 1 | 6471.533 | 22077.082 | 3.411 | 0 |

## Leaf Feasibility Regions

| Method | Attempts | Required | Accepted | Max absolute dual gap | Max relative dual gap | Min anchor margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 220 | 141 | 141 | 1.364e-05 | 1.364e-05 | 3.551e-06 |

## Interpretation

M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `30` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Scenario parallelism changes only the execution schedule: every active scenario oracle is solved, and cuts are aggregated in the declared scenario order.
This run installs `19` exact no-good feasibility cuts for first-stage tap vectors with a global AC infeasibility proof; no time-limited vector is excluded.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
