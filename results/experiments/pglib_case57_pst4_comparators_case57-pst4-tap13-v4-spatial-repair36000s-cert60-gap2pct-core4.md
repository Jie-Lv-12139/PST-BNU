# pglib_opf_case57_ieee PST Comparator Gate

Status: PARTIAL
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `aa3b48f7cbaade2afd69cb3790ef72be981db8494dcef9277bee460f754bdb22`
- PST branches: `(7, 6, 10, 8)`
- PST on cycle: `True`
- tap domains: `((-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6))`
- direct tap cost: `0.0`
- placement rule: `predeclared_from_audited_pilot_artifact`
- placement information: `placement_reference_artifact=/Users/jielv/Desktop/02_work & project/02_project/02_SOP/06_personal_code/23 re_PST/results/experiments/pglib_case57_pst4_comparators_scale-pst4-tap13-placement60s.json;placement_reference_sha256=8e65a1ceea6d1ed8c3fc4a999d672ee6a0d08524a06eb3c63eae0cef39f7d660;original_pilot_placement_rule=zero_tap_ac_loading_feasible_incumbent_pilot;original_pilot_provenance=placement_baseline_policy=feasible_incumbent_pilot;zero_tap_ac_feasible_incumbent_not_global_truth;baseline_status=TIME_LIMIT_WITH_SOLUTION;baseline_relative_gap=0.012372830765988092;baseline_runtime_seconds=60.005738973617554;configured_placement_time_limit_seconds=60.0;physical_audit=PASS;max_power_balance_residual_mva=5.554112724537726e-11;max_limit_violation=0.0;physical_audit_tolerance=1e-6`

## Run Configuration

- ac_solver_threads_per_worker: `4`
- branching_certificate_wall_fraction: `0.6`
- comparison_core_budget: `4`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- effective_certificate_max_spatial_nodes_by_method: `{"M":63}`
- effective_main_loop_max_spatial_nodes_by_method: `{"M":63}`
- fractional_reanchor_interaction_order: `2`
- fractional_reanchor_max_rounds: `1`
- leaf_artificial_penalty: `1000000.0`
- leaf_local_parametric_obbt_max_targets: `0`
- leaf_local_parametric_obbt_wall_fraction: `0.4`
- leaf_parametric_wall_fraction: `0.4`
- luo_initial_tap_policy: `zero_tap_then_master`
- luo_max_wall_seconds: `36000.0`
- luo_relative_gap_tolerance: `0.02`
- m_root_first_schedule: `b5_equivalent_root_cut_then_same_tree_continuation`
- max_spatial_nodes_requested: `63`
- maximum_concurrent_ac_solver_threads: `4`
- obbt_solver_name: `GUROBI_NATIVE`
- obbt_solver_threads: `4`
- oracle_ac_time_limit_seconds: `120.0`
- partition_reference_max_rounds: `6`
- partition_transfer_mode: `full`
- perspective_anchor_interaction_order: `1`
- perspective_obbt_wall_fraction: `0.25`
- placement_reference_artifact: `/Users/jielv/Desktop/02_work & project/02_project/02_SOP/06_personal_code/23 re_PST/results/experiments/pglib_case57_pst4_comparators_scale-pst4-tap13-placement60s.json`
- placement_reference_sha256: `8e65a1ceea6d1ed8c3fc4a999d672ee6a0d08524a06eb3c63eae0cef39f7d660`
- scenario_parallel_backend: `sequential`
- scenario_parallel_policy: `all_active_scenarios_declared_order`
- scenario_parallel_stage_policy: `scenario_preprocessing_and_fixed_tap_oracles`
- scenario_parallel_workers: `1`
- spatial_continuation_wall_fraction: `0.25`
- use_leaf_parametric_cuts: `true`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | OBBT failures | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | PARTIAL | (0, 0, 0, 0) | 37589.338289 | 36464.824645 | 2.991576 | 5.579e-11 | 0.000e+00 | 38 | 38 | 33 | 6 | 103 | 0 | 10891 | 337 | 848 | 14777.212 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| M | factorized_per_pst_one_hot | 52 | 28561 | False | 208 | 53 | wall_time_limit | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 4 | 4 | scenario_preprocessing_and_fixed_tap_oracles | sequential | 1 | 1 | 4 | 14144.562 | 14144.546 | 1.000 | 0 |

## Leaf Feasibility Regions

| Method | Attempts | Required | Accepted | Max absolute dual gap | Max relative dual gap | Min anchor margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 16 | 8 | 7 | 2.925e-06 | 2.925e-06 | 2.065e-04 |

## Leaf Certificate Failures

| Method | Scenario | Tap | Leaf | Reason | Fixed status | Dual status | Profile | Primal | Absolute gap | Relative gap | Artificial slack | Closure gap |
| --- | --- | ---: | ---: | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| M | load_0_1 | (-5, 6, -6, -6) | 11 | feasibility_anchor_not_excluded | infeasible | optimal_inaccurate | default | 31101.1936 | 1.205e-06 | 1.205e-06 | 6.009e-07 | -1.829e-06 |

## Interpretation

M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `6` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Scenario parallelism changes only the execution schedule: every active scenario oracle is solved, and cuts are aggregated in the declared scenario order.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
