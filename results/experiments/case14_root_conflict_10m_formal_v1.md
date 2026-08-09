# Case14 4x13 Root-Conflict 600-Second Formal Comparison

Status: `COMPLETE_ROOT_CONFLICT_10M_COMPARISON`
Conflict tap / AC objective: `(0, -6, 6, 1)` / `3460.5894683164993`
Conflict LB / gap: `2373.5605554681433` / `31.41166910437289%`
Control tap / AC objective: `(0, -6, 6, 1)` / `3460.5894683164993`
Control LB / gap: `2373.5699132029804` / `31.411398695677416%`
Conflict-minus-control LB / gap: `-0.009357734837067255` / `0.00027040869547434454 pp`
Conflict attempts / cuts / exact excluded selectors: `2 / 2 / 12`
Independent original AC: `PASS`

The certified-subset conflict was solver-backed and its selector coverage was exact, but the matched 600-second comparison did not show a material simultaneous lower-bound and gap improvement. Treat the mechanism as valid feasibility compression, not as a performance advantage.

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

- ac_solver_threads_per_worker: `4`
- branching_certificate_wall_fraction: `0.0`
- claim_scope: `ROOT_CONFLICT_10M_FORMAL_EFFECT`
- comparison_core_budget: `4`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- fractional_reanchor_interaction_order: `1`
- fractional_reanchor_max_rounds: `1`
- leaf_artificial_penalty: `1000000.0`
- leaf_local_parametric_obbt_max_targets: `0`
- leaf_local_parametric_obbt_wall_fraction: `0.4`
- leaf_parametric_wall_fraction: `0.4`
- luo_initial_tap_policy: `zero_tap_then_master`
- luo_relative_gap_tolerance: `0.02`
- m_root_first_schedule: `b5_equivalent_root_cut_then_same_tree_continuation`
- matched_control_path: `results/experiments/case14_root_feasibility_cut_10m_no_root_control_v1.json`
- maximum_concurrent_ac_solver_threads: `4`
- nominal_probabilities_json: `[1.0]`
- obbt_solver_name: `GUROBI_NATIVE`
- obbt_solver_threads: `4`
- partition_reference_max_rounds: `6`
- partition_transfer_mode: `full`
- perspective_anchor_interaction_order: `1`
- post_run_cartesian_selector_audit_enters_master: `false`
- preregistration_sha256: `6680c7a3d2601de103387c6cbc217d9a8c684724e2d9796ebadfef661dc59825`
- scenario_count_active: `1`
- scenario_count_declared: `1`
- scenario_definition_kind: `bus_profile`
- scenario_factor_hashes_json: `["1e90579058bceea3bd6b8749a1d3aca374bd2da46ae1c14430733ae50202029c"]`
- scenario_generator_configuration_json: `{"non_load_network_data":"unchanged","power_factor_rule":"same_bus_multiplier_for_pd_and_qd","relative_log_sigma":0.0005,"seed":2026073001,"source_factor_sha256":"b3056ddadbc56ee455cb0ec15d146dbe2b0be066fee1cccd9fbdd206d6e67cc8"}`
- scenario_generator_name: `case14_zero_infeasible_restoration_formal_v1`
- scenario_load_multipliers_json: `[1.1700000000000004]`
- scenario_names_json: `["case14_restoration_seed2026073001_draw0000"]`
- scenario_parallel_backend: `sequential`
- scenario_parallel_policy: `all_active_scenarios_declared_order`
- scenario_parallel_stage_policy: `scenario_preprocessing_and_fixed_tap_oracles`
- scenario_parallel_workers: `1`
- scenario_power_factor_convention: `same_bus_multiplier_for_pd_and_qd`
- scenario_role: `INTEGRATION`
- scenario_set_fingerprint: `367abf05fff27b8f1357b5b3451925484a12f3bf957b914a8317a4d1f97d324a`
- spatial_continuation_wall_fraction: `0.25`
- total_variation_radius: `0.0`
- total_variation_radius_convention: `l1_probability_distance`
- use_leaf_parametric_cuts: `true`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | pOBBT limited | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | PARTIAL | (0, -6, 6, 1) | 3460.589468 | 2373.560555 | 31.411669 | 2.335e-11 | 0.000e+00 | 6 | 6 | 4 | 2 | 10 | 0 | 541 | 1 | 2745 | 603.593 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| M | factorized_per_pst_one_hot | 52 | 28561 | False | 208 | 53 | wall_time_limit | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 4 | 4 | scenario_preprocessing_and_fixed_tap_oracles | sequential | 1 | 1 | 4 | 278.963 | 278.961 | 1.000 | 0 |

## Interpretation

M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `2` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Scenario parallelism changes only the execution schedule: every active scenario oracle is solved, and cuts are aggregated in the declared scenario order.
A pOBBT wall limit retains every certified cut completed before expiry and skips the remaining strengthening problems; the resulting relaxation stays valid but the row is reported as PARTIAL.
This run installs `2` exact no-good feasibility cuts for first-stage tap vectors with a global AC infeasibility proof; no time-limited vector is excluded.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
