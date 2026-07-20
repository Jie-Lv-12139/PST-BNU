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

- comparison_core_budget: `4`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- direct_ac_parallel_backend: `spawn_process`
- direct_ac_parallel_workers: `3`
- direct_ac_solver_threads_per_worker: `1`
- direct_ac_time_limit_seconds: `300.0`
- direct_maximum_concurrent_solver_threads: `4`
- direct_misocp_solver_threads: `4`
- direct_pobbt_time_limit_seconds: `1800.0`
- direct_relative_gap_tolerance: `0.01`
- direct_time_limit_seconds: `1800.0`
- nominal_probabilities_json: `[0.25,0.5,0.25]`
- perspective_anchor_interaction_order: `2`
- placement_reference_artifact: `results/experiments/pglib_case57_pst4_comparators_validation-case57-pst4-tap3-unit-placement60s.json`
- placement_reference_sha256: `cfc18f99517cd9bdcb09dc648e244d3ede429ee71ebd1a9f81d8b54948b6bfed`
- scenario_count_active: `3`
- scenario_count_declared: `3`
- scenario_definition_kind: `uniform_scalar`
- scenario_load_multipliers_json: `[0.98,1.0,1.02]`
- scenario_names_json: `["load_0_0.98","load_1_1","load_2_1.02"]`
- total_variation_radius: `0.1`
- total_variation_radius_convention: `l1_probability_distance`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B2 | PARTIAL | (0, -1, -1, 1) | 37678.118898 | 37617.225760 | 0.161614 | 5.573e-11 | 0.000e+00 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 3216 | 859.491 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B2 | factorized_per_pst_one_hot | 12 | 81 | False | 144 | 201 | optimal | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B2 | 4 | 4 | selected_tap_ac_recovery | spawn_process | 3 | 3 | 1 | 300.179 | 642.231 | 2.139 | 0 |

## Interpretation

B2 is one factorized per-PST one-hot MISOCP and recovers the same selected tap in each active AC scenario.
B2 caps its extensive-form MISOCP threads and its selected-tap AC recovery under the recorded stagewise resource profile.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
