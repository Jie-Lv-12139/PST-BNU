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
- diagnostic_claim_scope: `training_only_not_closure`
- fractional_reanchor_interaction_order: `2`
- fractional_reanchor_max_rounds: `1`
- leaf_artificial_penalty: `1000000.0`
- leaf_local_parametric_obbt_max_targets: `0`
- leaf_local_parametric_obbt_wall_fraction: `0.4`
- leaf_parametric_wall_fraction: `0.4`
- luo_initial_tap_policy: `zero_tap_then_master`
- luo_max_iterations: `30`
- luo_relative_gap_tolerance: `0.02`
- m_initial_ac_incumbent_objective: `97213.60739514051`
- m_initial_ac_incumbent_reuse_scope: `upper_bound_only_full_luo_oracle_still_solved`
- m_initial_ac_incumbent_source: `validated_precomputed_zero_tap_ac`
- m_root_first_schedule: `b5_equivalent_root_cut_then_same_tree_continuation`
- maximum_concurrent_ac_solver_threads: `4`
- obbt_solver_name: `GUROBI_NATIVE`
- obbt_solver_threads: `4`
- old_b2_payload_passed_to_m: `false`
- old_m_payload_passed_to_m: `false`
- partition_reference_max_rounds: `6`
- partition_transfer_mode: `full`
- perspective_anchor_interaction_order: `1`
- precomputed_zero_incumbent_artifact: `results/experiments/case118_pst4_13tap_zero_incumbent_replication_v1.json`
- precomputed_zero_incumbent_role: `audited_ac_upper_bound_only`
- precomputed_zero_incumbent_sha256: `602d2aad55f116f09915d2ac2a61af73b6c693b34452c9bf8d5ff5cd64f1c4ba`
- preregistration_path: `experiments/case118_pst4_13tap_v4_reentry_diagnostic_preregistration.json`
- preregistration_sha256: `a273777fe04d7bab7c63735a1aa808a623e8a7d2e02b2e08f3bf99debf4533f2`
- scenario_parallel_backend: `spawn_process`
- scenario_parallel_policy: `all_active_scenarios_declared_order`
- scenario_parallel_stage_policy: `scenario_preprocessing_and_fixed_tap_oracles`
- scenario_parallel_workers: `1`
- scenario_worker_max_tasks_per_child: `1`
- source_commit: `ef6fdd8330f53750b494aa1b93fc62a0bd5b537f`
- spatial_continuation_wall_fraction: `0.25`
- truth_or_cartesian_tap_passed_to_m: `false`
- use_leaf_parametric_cuts: `true`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | OBBT failures | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B0 | PASS | (0, 0, 0, 0) | 97213.607395 | 95327.137090 | 1.940541 | 8.799e-11 | 0.000e+00 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 600.007 |
| M | PARTIAL | (-6, 5, -5, -6) | 96781.894783 | 94744.694818 | 2.104939 | 1.154e-11 | 0.000e+00 | 17 | 17 | 11 | 6 | 29 | 0 | 5657 | 85 | 848 | 10801.177 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B0 | NOT_APPLICABLE | 0 | 28561 | False | 0 | 0 | NOT_APPLICABLE | 0 |
| M | factorized_per_pst_one_hot | 52 | 28561 | False | 208 | 53 | wall_time_limit | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 4 | 4 | scenario_preprocessing_and_fixed_tap_oracles | spawn_process | 1 | 1 | 4 | 8859.659 | 8856.736 | 1.000 | 0 |

## Interpretation

M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `6` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Scenario parallelism changes only the execution schedule: every active scenario oracle is solved, and cuts are aggregated in the declared scenario order.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
