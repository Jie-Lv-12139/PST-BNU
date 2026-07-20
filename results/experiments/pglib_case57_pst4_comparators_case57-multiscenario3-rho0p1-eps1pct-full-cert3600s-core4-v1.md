# pglib_opf_case57_ieee PST Comparator Gate

Status: PARTIAL
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `aa3b48f7cbaade2afd69cb3790ef72be981db8494dcef9277bee460f754bdb22`
- PST branches: `(7, 6, 10, 8)`
- PST on cycle: `True`
- tap domains: `((-1, 0, 1), (-1, 0, 1), (-1, 0, 1), (-1, 0, 1))`
- direct tap cost: `0.0`
- placement rule: `predeclared_from_audited_pilot_artifact`
- placement information: `placement_reference_artifact=results/experiments/pglib_case57_pst4_comparators_validation-case57-pst4-tap3-unit-placement60s.json;placement_reference_sha256=cfc18f99517cd9bdcb09dc648e244d3ede429ee71ebd1a9f81d8b54948b6bfed;original_pilot_placement_rule=zero_tap_ac_loading_feasible_incumbent_pilot;original_pilot_provenance=placement_baseline_policy=feasible_incumbent_pilot;zero_tap_ac_feasible_incumbent_not_global_truth;baseline_status=TIME_LIMIT_WITH_SOLUTION;baseline_relative_gap=0.013224071220254032;baseline_runtime_seconds=60.00935220718384;configured_placement_time_limit_seconds=60.0;physical_audit=PASS;max_power_balance_residual_mva=5.554112724537726e-11;max_limit_violation=0.0;physical_audit_tolerance=1e-6`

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
- luo_initial_tap_policy: `master_selected_only`
- luo_max_wall_seconds: `3600.0`
- luo_relative_gap_tolerance: `0.01`
- m_root_first_schedule: `b5_equivalent_root_cut_then_same_tree_continuation`
- max_spatial_nodes_requested: `31`
- maximum_concurrent_ac_solver_threads: `3`
- nominal_probabilities_json: `[0.25,0.5,0.25]`
- obbt_solver_name: `GUROBI_NATIVE`
- obbt_solver_threads: `1`
- oracle_ac_time_limit_seconds: `60.0`
- partition_reference_max_rounds: `6`
- partition_transfer_mode: `full`
- perspective_anchor_interaction_order: `2`
- perspective_obbt_wall_fraction: `0.25`
- placement_reference_artifact: `results/experiments/pglib_case57_pst4_comparators_validation-case57-pst4-tap3-unit-placement60s.json`
- placement_reference_sha256: `cfc18f99517cd9bdcb09dc648e244d3ede429ee71ebd1a9f81d8b54948b6bfed`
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
- use_leaf_parametric_cuts: `true`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | OBBT failures | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | PARTIAL | () | NA | 37506.445598 | NA | NA | NA | 7 | 7 | 15 | 6 | 55 | 0 | 2671 | 73 | 3216 | 3602.693 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| M | factorized_per_pst_one_hot | 12 | 81 | False | 48 | 67 | wall_time_limit | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 4 | 1 | scenario_preprocessing_and_fixed_tap_oracles | spawn_process | 3 | 3 | 1 | 2113.085 | 5159.656 | 2.442 | 0 |

## Leaf Feasibility Regions

| Method | Attempts | Required | Accepted | Max absolute dual gap | Max relative dual gap | Min anchor margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 11 | 9 | 9 | 1.631e-06 | 1.631e-06 | 1.497e-06 |

## Interpretation

M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `6` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Scenario parallelism changes only the execution schedule: every active scenario oracle is solved, and cuts are aggregated in the declared scenario order.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
