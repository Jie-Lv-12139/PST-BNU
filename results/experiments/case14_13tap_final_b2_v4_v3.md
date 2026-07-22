# Case14 4-PST 13-Position Independent B2 V4

Status: `PARTIAL_CASE14_FINAL_B2_V4`

# pglib_opf_case14_ieee PST Comparator Gate

Status: PARTIAL
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `bd5c568621de65e4b0922317010868bc7fa94173807faa10ea8fdbbe77c28106`
- PST branches: `(0, 1, 2, 7)`
- PST on cycle: `True`
- tap domains: `((-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6))`
- direct tap cost: `0.0`
- placement rule: `predeclared_external`
- placement information: `no_discrete_optimum_used`

## Run Configuration

- case14_final_preregistration_sha256: `25f07e088c9db66eda8be0af072b884181b8c378ea25982ca84354ab7ff5ca94`
- case14_formal_go_gate_sha256: `d75975032d73f6d1f2c505e2fa503b2d68d1a45f23b075edd4ab1fd3b5512ae9`
- claim_scope: `CASE14_4PST_13TAP_FORMAL_EVIDENCE`
- comparator_input_scope: `frozen_preregistration_public_case_and_boolean_go_only`
- comparison_core_budget: `4`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- direct_ac_parallel_backend: `spawn_process`
- direct_ac_parallel_workers: `3`
- direct_ac_solver_threads_per_worker: `1`
- direct_ac_time_limit_seconds: `900.0`
- direct_maximum_concurrent_solver_threads: `4`
- direct_misocp_solver_threads: `4`
- direct_pobbt_time_limit_seconds: `3600.0`
- direct_relative_gap_tolerance: `0.02`
- direct_time_limit_seconds: `21600.0`
- exhaustive_truth_opened: `false`
- formal_ac_artifact_opened: `false`
- m_artifact_opened: `false`
- m_tap_injected: `false`
- nominal_probabilities_json: `[0.3333333333333333,0.3333333333333333,0.3333333333333333]`
- perspective_anchor_interaction_order: `1`
- scenario_count_active: `3`
- scenario_count_declared: `3`
- scenario_definition_kind: `bus_profile`
- scenario_factor_hashes_json: `["754a440a07405b35404f2a24e6750af7ddc59b7184735393cfb6299d3252e2ad","7af8dd93a9c99ee26093f9ab4eddabad7335534eef78b5d87518f13c9d16b2e9","ab2ba3545de40160437f0554c8ab729116250686cc263676e16c5ef42e723155"]`
- scenario_generator_configuration_json: `{"active_load_total_rule":"exactly_preserved_along_segment","alpha_maximum":0.85,"alpha_minimum":0.15,"child_profile":"anchor_jitter_seed2026072402_draw0074","family":"geometric_interpolation_between_two_training_pressure_endpoints","formal_profiles_include_training_grid_points":"false","held_out_seed":2026072501,"load_scale":1.17,"parent_profile":"anchor_jitter_seed2026072402_draw0072","power_factor_rule":"same_bus_multiplier_for_pd_and_qd","profile_count":3}`
- scenario_generator_name: `case14_stable_geometric_pressure_segment_v1`
- scenario_load_multipliers_json: `[1.1700000000000002,1.1699999999999997,1.17]`
- scenario_names_json: `["case14_v2_formal_seed2026072501_draw00","case14_v2_formal_seed2026072501_draw01","case14_v2_formal_seed2026072501_draw02"]`
- scenario_power_factor_convention: `same_bus_multiplier_for_pd_and_qd`
- scenario_role: `INTEGRATION`
- scenario_set_fingerprint: `bde196599b852be27197e82072459369089e5e7f1b7350f0002d0b4835f9bf65`
- total_variation_radius: `0.1`
- total_variation_radius_convention: `l1_probability_distance`
- training_artifact_opened: `false`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B2 | PARTIAL | (4, 0, 3, -5) | NA | 3026.378275 | NA | NA | NA | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 12720 | 1482.409 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B2 | factorized_per_pst_one_hot | 52 | 28561 | False | 624 | 159 | optimal | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B2 | 4 | 4 | selected_tap_ac_recovery | spawn_process | 3 | 3 | 1 | 1.039 | 0.326 | 0.314 | 0 |

## Interpretation

B2 is one factorized per-PST one-hot MISOCP and recovers the same selected tap in each active AC scenario.
B2 caps its extensive-form MISOCP threads and its selected-tap AC recovery under the recorded stagewise resource profile.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
