# Case118 Four-PST 13-Tap Economic V4 Closure

Status: `PARTIAL_NOT_COMPLETE`
Selected tap: `[0, 0, 0, 0]`
Interval: `[152207.3219806659, 177196.38661017994]`
Certified gap: `14.102468513925334%`
Zero-to-PST AC improvement: `0.0%`
Strict Luo: `PASS`
Integrated Kocuk-Luo: `PARTIAL`
Final spatial certificate: `PARTIAL`
Combined access: `42/28561`
Failed gates: `['gap_at_most_two_percent', 'material_economic_improvement', 'benefit_exceeds_certified_gap', 'far_nonzero_tap', 'integrated_kocuk_luo', 'final_spatial_certificate', 'solver_backed_cut_chain']`

This is a locked designed training benchmark. The earlier screened
far tap, objective, bound, cuts, and AC state were not loaded by M.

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

- ac_solver_threads_per_worker: `8`
- active_load_alpha: `0.7`
- branching_certificate_wall_fraction: `0.15`
- comparison_core_budget: `8`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- fractional_reanchor_interaction_order: `2`
- fractional_reanchor_max_rounds: `2`
- leaf_artificial_penalty: `1000000.0`
- leaf_local_parametric_obbt_max_targets: `0`
- leaf_local_parametric_obbt_wall_fraction: `0.4`
- leaf_parametric_wall_fraction: `0.4`
- luo_initial_tap_policy: `zero_tap_then_master`
- luo_max_iterations: `50`
- luo_relative_gap_tolerance: `0.02`
- m_initial_ac_incumbent_objective: `177196.38661017994`
- m_initial_ac_incumbent_reuse_scope: `upper_bound_only_full_luo_oracle_still_solved`
- m_initial_ac_incumbent_role: `zero_tap_upper_only`
- m_initial_ac_incumbent_source: `validated_precomputed_zero_tap_ac`
- m_root_first_schedule: `b5_equivalent_root_cut_then_same_tree_continuation`
- maximum_concurrent_ac_solver_threads: `8`
- obbt_solver_name: `GUROBI_NATIVE`
- obbt_solver_threads: `8`
- partition_reference_max_rounds: `10`
- partition_transfer_mode: `full`
- perspective_anchor_interaction_order: `1`
- pobbt_target_scope: `pst_edge_cij_sij_only`
- preregistration_path: `experiments/case118_pst4_13tap_economic_v4_closure_preregistration.json`
- preregistration_sha256: `3ac6da23fcff8d0846a11522653c3629d3301c70382c18aa4386ea21e74a158e`
- pst_placement: `[36, 50, 76, 154]`
- scenario_parallel_backend: `spawn_process`
- scenario_parallel_policy: `all_active_scenarios_declared_order`
- scenario_parallel_stage_policy: `scenario_preprocessing_and_fixed_tap_oracles`
- scenario_parallel_workers: `1`
- scenario_role: `DESIGNED_TRAIN_LOCKED_BEFORE_M`
- scenario_worker_max_tasks_per_child: `1`
- screened_far_payload_loaded_by_m: `false`
- screened_tap_objective_bound_cut_or_state_injected: `false`
- spatial_continuation_wall_fraction: `0.25`
- truth_or_cartesian_tap_payload_injected: `false`
- use_leaf_parametric_cuts: `true`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | OBBT failures | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B0 | PASS | (0, 0, 0, 0) | 177196.386610 | 146934.462215 | 17.078184 | 9.721e-11 | 0.000e+00 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 900.017 |
| M | PARTIAL | (0, 0, 0, 0) | 177196.386610 | 152207.321981 | 14.102469 | 9.721e-11 | 0.000e+00 | 42 | 42 | 41 | 2 | 55 | 0 | 14956 | 146 | 848 | 38439.071 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B0 | NOT_APPLICABLE | 0 | 28561 | False | 0 | 0 | NOT_APPLICABLE | 0 |
| M | factorized_per_pst_one_hot | 52 | 28561 | False | 208 | 53 | wall_time_limit | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 8 | 8 | scenario_preprocessing_and_fixed_tap_oracles | spawn_process | 1 | 1 | 8 | 34158.723 | 34148.754 | 1.000 | 0 |

## Leaf Feasibility Regions

| Method | Attempts | Required | Accepted | Max absolute dual gap | Max relative dual gap | Min anchor margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 1 | 1 | 1 | 4.640e-12 | 4.640e-12 | 2.444e-02 |

## Interpretation

M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `2` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Scenario parallelism changes only the execution schedule: every active scenario oracle is solved, and cuts are aggregated in the declared scenario order.
This run installs `40` exact no-good feasibility cuts for first-stage tap vectors with a global AC infeasibility proof; no time-limited vector is excluded.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
