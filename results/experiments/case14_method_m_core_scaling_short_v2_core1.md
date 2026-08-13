# IEEE-14 Method-M v2 Core Scaling: 1 core(s)

Status: **PASS_VALID_TREATMENT**
Core budget: `1`
Effective scenario workers: `1`
Effective perspective-OBBT workers: `1`
AC threads per scenario worker: `1`
Termination: `iteration_limit`
Master iterations: `8`
Unique taps: `8`
Wall time: `487.63290425000014 s`
Iterations per second: `0.016405783798171567`
Gap: `30.551866188534266%`
Kocuk attempts/recovered/exhausted: `114` / `0` / `0`
Independent AC: `OPTIMAL`; residual `2.2861766628058462e-11` MVA

This is end-to-end resource scaling with one active scenario. The
master-oracle dependency remains sequential, while perspective OBBT and
intra-solver threads scale. Fixed-wall pOBBT can yield different certified
cut counts across treatments, so this is not a pure kernel benchmark.

JSON SHA-256: `d39d3ad5cf7e6c36a143b382c8632750436148e6e815dd4c0c6eb6d178987e47`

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

- ac_solver_threads_per_worker: `1`
- branching_certificate_wall_fraction: `0.0`
- cartesian_truth_opened_by_m: `false`
- claim_scope: `SHORT_EXPLORATORY_SYSTEMS_BENCHMARK_NOT_A_PUBLISHABLE_SPEEDUP_CLAIM`
- comparison_core_budget: `1`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- core_scaling_preregistration_sha256: `988f26834914505f6c2c93889bcc9aab60342368f56c83256b4ded7878b00013`
- core_scaling_source_manifest_sha256: `640445fda653b05f5f27bf7c67793f413ec6d6e522740148277f12ba7dd87f58`
- fractional_reanchor_interaction_order: `1`
- fractional_reanchor_max_rounds: `1`
- leaf_artificial_penalty: `1000000.0`
- leaf_local_parametric_obbt_max_targets: `0`
- leaf_local_parametric_obbt_wall_fraction: `0.4`
- leaf_parametric_wall_fraction: `0.4`
- luo_initial_tap_policy: `zero_tap_then_master`
- luo_max_iterations: `8`
- luo_relative_gap_tolerance: `0.02`
- m_root_first_schedule: `b5_equivalent_root_cut_then_same_tree_continuation`
- maximum_concurrent_ac_solver_threads: `1`
- nominal_probabilities_json: `[1.0]`
- obbt_solver_name: `GUROBI_NATIVE`
- obbt_solver_threads: `1`
- only_treatment_variable: `comparison_core_budget`
- partition_reference_max_rounds: `6`
- partition_transfer_mode: `full`
- perspective_anchor_interaction_order: `1`
- post_run_independent_ac_enters_master: `false`
- prior_m_state_opened_by_m: `false`
- scenario_count_active: `1`
- scenario_count_declared: `1`
- scenario_definition_kind: `bus_profile`
- scenario_factor_hashes_json: `["1e90579058bceea3bd6b8749a1d3aca374bd2da46ae1c14430733ae50202029c"]`
- scenario_generator_configuration_json: `{"non_load_network_data":"unchanged","power_factor_rule":"same_bus_multiplier_for_pd_and_qd","source_scenario_sha256":"43abe411714dea357059443c4633e41baf9f328e6458fd9b09a86261e88c71fd"}`
- scenario_generator_name: `case14_jabr_extended_comparison_v1`
- scenario_load_multipliers_json: `[1.1700000000000004]`
- scenario_names_json: `["case14_restoration_seed2026073001_draw0000"]`
- scenario_parallel_backend: `sequential`
- scenario_parallel_policy: `all_active_scenarios_declared_order`
- scenario_parallel_stage_policy: `scenario_preprocessing_and_fixed_tap_oracles`
- scenario_parallel_workers: `1`
- scenario_power_factor_convention: `same_bus_multiplier_for_pd_and_qd`
- scenario_role: `INTEGRATION`
- scenario_set_fingerprint: `a5e88df86c39db7680abe66542f95b5352238a248f9e1291da453669bc8c0f01`
- spatial_continuation_wall_fraction: `0.25`
- total_variation_radius: `0.0`
- total_variation_radius_convention: `l1_probability_distance`
- use_leaf_parametric_cuts: `true`
- v1_state_reused_by_v2: `false`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | PARTIAL | (0, -6, 5, 1) | 3417.758863 | 2373.569748 | 30.551866 | 2.286e-11 | 0.000e+00 | 8 | 8 | 6 | 2 | 26 | 0 | 1000 | 4240 | 487.633 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| M | factorized_per_pst_one_hot | 52 | 28561 | False | 208 | 53 | iteration_limit | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 1 | 1 | scenario_preprocessing_and_fixed_tap_oracles | sequential | 1 | 1 | 1 | 226.663 | 226.660 | 1.000 | 0 |

## Interpretation

M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `2` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Scenario parallelism changes only the execution schedule: every active scenario oracle is solved, and cuts are aggregated in the declared scenario order.
This run installs `6` exact no-good feasibility cuts for first-stage tap vectors with a global AC infeasibility proof; no time-limited vector is excluded.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
