# PST 13-Position Final Independent B2 V4

Status: `PARTIAL_FINAL_B2_V4`
B2 tap: `(4, -5)`
B2 interval: `[6658.032258411287, None]`
B2 gap: `None%`
Zero-tap original AC: `False`
Selected-tap original AC: `False`
Factorized nonenumeration: `True`

B2 reads the frozen preregistration and public case only. It does not
open M output, inject an M tap, or read exhaustive truth.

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

- base_physical_preregistration_sha256: `59854c84ac9ff79d666075a4d8a82ed8a7d21ed7ecb83eeb75456f84cc0baf8f`
- claim_scope: `THIRTEEN_POSITION_FINAL_PHYSICAL_EVIDENCE`
- comparator_input_scope: `frozen_preregistration_public_case_and_own_zero_ac_only`
- comparison_core_budget: `4`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- direct_ac_parallel_backend: `spawn_process`
- direct_ac_parallel_workers: `4`
- direct_ac_solver_threads_per_worker: `1`
- direct_ac_time_limit_seconds: `900.0`
- direct_maximum_concurrent_solver_threads: `4`
- direct_misocp_solver_threads: `4`
- direct_pobbt_time_limit_seconds: `3600.0`
- direct_relative_gap_tolerance: `0.01`
- direct_time_limit_seconds: `14400.0`
- exhaustive_truth_opened: `false`
- final_v4_preregistration_sha256: `63bbe1790725bb0404ba2635ec21e1c6fdecb51b484e8d3dc09ae153f4a09962`
- m_artifact_opened: `false`
- m_tap_injected: `false`
- nominal_probabilities_json: `[0.25,0.25,0.25,0.25]`
- perspective_anchor_interaction_order: `1`
- scenario_count_active: `4`
- scenario_count_declared: `4`
- scenario_definition_kind: `bus_profile`
- scenario_factor_hashes_json: `["388ea32ab91a517d4e4649519f02dcc6c9d589dabe5d9310c4773f0f161abeb6","fa62aff6e4c97e5d00e11e2695c22a7b3491d1248b40a408077d8a0735b6ca2a","2f8956c2b695a6a58ff5a1f17a9dd12a93c0acae196e76ce41f793f4a758cc8e","1edb1e7cd30adf15ba9c003c23fd93d5f99f7cceb75a0ecd91e71e149d3e317a"]`
- scenario_generator_configuration_json: `{"accepted_profile_a_index":4,"accepted_profile_b_index":1466,"interpolation_weight":0.95,"load_total_rule":"exact_active_load_preservation","maximum_multiplier":1.2,"minimum_multiplier":0.8,"raw_draw_count":5000,"seed":2026071710,"selection_scope":"pilot_dc_preselection_not_formal_test_data"}`
- scenario_generator_name: `dc_preselected_congestion_stress_v1`
- scenario_load_multipliers_json: `[1.0,1.0000000000000002,1.0000000000000002,1.0]`
- scenario_names_json: `["congestion_nominal","congestion_profile_a","congestion_profile_a_interpolated","congestion_profile_b"]`
- scenario_power_factor_convention: `same_bus_multiplier_for_pd_and_qd`
- scenario_role: `INTEGRATION`
- scenario_set_fingerprint: `58bcabefdf8628171c97f4df2a1aa78e8d0497d3eae324244c5528bd20ae0648`
- total_variation_radius: `0.1`
- total_variation_radius_convention: `l1_probability_distance`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | OBBT failures | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B2 | PARTIAL | (4, -5) | NA | 6658.032258 | NA | NA | NA | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 17711 | 1366.973 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B2 | factorized_per_pst_one_hot | 26 | 169 | False | 416 | 108 | optimal | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B2 | 4 | 4 | selected_tap_ac_recovery | spawn_process | 4 | 4 | 1 | 10.989 | 24.211 | 2.203 | 0 |

## Interpretation

B2 is one factorized per-PST one-hot MISOCP and recovers the same selected tap in each active AC scenario.
B2 caps its extensive-form MISOCP threads and its selected-tap AC recovery under the recorded stagewise resource profile.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
