# pglib_opf_case30_ieee PST Comparator Gate

Status: PARTIAL
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `cae3290639d989731d32428aacf30c0b918bc91db73bc54791f3aa62d3f76c70`
- PST branches: `(0, 17, 26, 4)`
- PST on cycle: `True`
- tap domains: `((-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6))`
- direct tap cost: `0.0`
- placement rule: `predeclared_from_audited_pilot_artifact`
- placement information: `placement_reference_artifact=results/experiments/pglib_case30_pst4_comparators_scale-pst4-tap13-pilot-300s.json;placement_reference_sha256=2fe836bf29307ad7809a42c11e33d51977f1836cfda8e97a98606b046412fc45;original_pilot_placement_rule=zero_tap_ac_loading_feasible_incumbent_pilot;original_pilot_provenance=placement_baseline_policy=feasible_incumbent_pilot;zero_tap_ac_feasible_incumbent_not_global_truth;baseline_status=TIME_LIMIT_WITH_SOLUTION;baseline_relative_gap=0.0011961490882784682;baseline_runtime_seconds=300.0068860054016;configured_placement_time_limit_seconds=300.0;physical_audit=PASS;max_power_balance_residual_mva=8.909199090190844e-13;max_limit_violation=0.0;physical_audit_tolerance=1e-6`

## Run Configuration

- ac_solver_threads_per_worker: `1`
- comparison_core_budget: `5`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- direct_pobbt_time_limit_seconds: `75.0`
- effective_main_loop_max_spatial_nodes_by_method: `{"M":31}`
- luo_initial_tap_policy: `zero_tap_then_master`
- luo_max_wall_seconds: `300.0`
- m_root_first_schedule: `b5_equivalent_root_cut_then_same_tree_continuation`
- max_spatial_nodes_requested: `31`
- maximum_concurrent_ac_solver_threads: `5`
- nominal_probabilities_json: `[0.1,0.2,0.4,0.2,0.1]`
- oracle_ac_time_limit_seconds: `300.0`
- perspective_obbt_wall_fraction: `0.25`
- perspective_prepass_max_rounds: `6`
- perspective_prepass_wall_fraction: `0.4`
- placement_reference_artifact: `results/experiments/pglib_case30_pst4_comparators_scale-pst4-tap13-pilot-300s.json`
- placement_reference_sha256: `2fe836bf29307ad7809a42c11e33d51977f1836cfda8e97a98606b046412fc45`
- scenario_count_active: `5`
- scenario_count_declared: `5`
- scenario_definition_kind: `uniform_scalar`
- scenario_load_multipliers_json: `[0.96,0.98,1.0,1.02,1.04]`
- scenario_names_json: `["load_0_0.96","load_1_0.98","load_2_1","load_3_1.02","load_4_1.04"]`
- scenario_parallel_backend: `spawn_process`
- scenario_parallel_policy: `all_active_scenarios_declared_order`
- scenario_parallel_stage_policy: `scenario_preprocessing_and_fixed_tap_oracles`
- scenario_parallel_workers: `5`
- spatial_continuation_wall_fraction: `0.25`
- total_variation_radius: `0.1`
- total_variation_radius_convention: `l1_probability_distance`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | OBBT failures | pOBBT limited | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | PARTIAL | (0, 0, 0, 0) | 8266.047715 | 4203.795025 | 49.143833 | 6.722e-13 | 0.000e+00 | 4 | 4 | 9 | 6 | 43 | 0 | 380 | 12 | 5 | 278 | 301.671 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| M | factorized_per_pst_one_hot | 52 | 28561 | False | 208 | 53 | wall_time_limit | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 5 | 1 | scenario_preprocessing_and_fixed_tap_oracles | spawn_process | 5 | 5 | 1 | 178.280 | 731.137 | 4.101 | 0 |

## Interpretation

M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `6` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Scenario parallelism changes only the execution schedule: every active scenario oracle is solved, and cuts are aggregated in the declared scenario order.
A pOBBT wall limit retains every certified cut completed before expiry and skips the remaining strengthening problems; the resulting relaxation stays valid but the row is reported as PARTIAL.
This run installs `2` exact no-good feasibility cuts for first-stage tap vectors with a global AC infeasibility proof; no time-limited vector is excluded.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
