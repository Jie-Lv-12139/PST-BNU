# pglib_opf_case118_ieee PST Comparator Gate

Status: PARTIAL
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `b1af0833849040c04babc3700631cff0d9afa66b79c5d3e13ae79bdf516cec78`
- PST branches: `(105, 162, 104, 154)`
- PST on cycle: `True`
- tap domains: `((-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6))`
- direct tap cost: `0.0`
- placement rule: `predeclared_from_audited_pilot_artifact`
- placement information: `placement_reference_artifact=/Users/jielv/Desktop/02_work & project/02_project/02_SOP/06_personal_code/23 re_PST/results/experiments/pglib_case118_pst4_comparators_scale-pst4-tap13-placement60s.json;placement_reference_sha256=c30836323bff384ea639e30864901c6fade5afcd4066ba67b497f7c83a6afbda;original_pilot_placement_rule=zero_tap_ac_loading_feasible_incumbent_pilot;original_pilot_provenance=placement_baseline_policy=feasible_incumbent_pilot;zero_tap_ac_feasible_incumbent_not_global_truth;baseline_status=TIME_LIMIT_WITH_SOLUTION;baseline_relative_gap=0.023127141396193658;baseline_runtime_seconds=60.00898599624634;configured_placement_time_limit_seconds=60.0;physical_audit=PASS;max_power_balance_residual_mva=8.799367271289022e-11;max_limit_violation=0.0;physical_audit_tolerance=1e-6`

## Run Configuration

- ac_solver_threads_per_worker: `4`
- branching_certificate_wall_fraction: `0.0`
- comparison_core_budget: `4`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- effective_main_loop_max_spatial_nodes_by_method: `{"M":31}`
- fractional_reanchor_interaction_order: `1`
- leaf_artificial_penalty: `1000000.0`
- leaf_local_parametric_obbt_max_targets: `0`
- leaf_local_parametric_obbt_wall_fraction: `0.4`
- leaf_parametric_wall_fraction: `0.4`
- luo_initial_tap_policy: `zero_tap_then_master`
- luo_max_wall_seconds: `1800.0`
- luo_relative_gap_tolerance: `0.01`
- m_root_first_schedule: `b5_equivalent_root_cut_then_same_tree_continuation`
- max_spatial_nodes_requested: `31`
- maximum_concurrent_ac_solver_threads: `4`
- obbt_solver_name: `GUROBI_NATIVE`
- obbt_solver_threads: `1`
- oracle_ac_time_limit_seconds: `120.0`
- partition_reference_max_rounds: `6`
- partition_transfer_mode: `full`
- perspective_anchor_interaction_order: `1`
- perspective_obbt_wall_fraction: `0.25`
- placement_reference_artifact: `/Users/jielv/Desktop/02_work & project/02_project/02_SOP/06_personal_code/23 re_PST/results/experiments/pglib_case118_pst4_comparators_scale-pst4-tap13-placement60s.json`
- placement_reference_sha256: `c30836323bff384ea639e30864901c6fade5afcd4066ba67b497f7c83a6afbda`
- scenario_parallel_backend: `sequential`
- scenario_parallel_policy: `all_active_scenarios_declared_order`
- scenario_parallel_stage_policy: `scenario_preprocessing_and_fixed_tap_oracles`
- scenario_parallel_workers: `1`
- spatial_continuation_wall_fraction: `0.25`
- use_leaf_parametric_cuts: `true`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | OBBT failures | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | PARTIAL | (-6, -6, 6, -6) | 98635.669331 | 94660.691764 | 4.029960 | 7.857e-11 | 0.000e+00 | 5 | 5 | 2 | 3 | 11 | 0 | 338 | 5 | 848 | 1802.860 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| M | factorized_per_pst_one_hot | 52 | 28561 | False | 208 | 53 | wall_time_limit | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 4 | 4 | scenario_preprocessing_and_fixed_tap_oracles | sequential | 1 | 1 | 4 | 1258.661 | 1258.660 | 1.000 | 0 |

## Interpretation

M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `3` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Scenario parallelism changes only the execution schedule: every active scenario oracle is solved, and cuts are aggregated in the declared scenario order.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
