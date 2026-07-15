# pglib_opf_case5_pjm PST Comparator Gate

Status: PARTIAL
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `cadf7501a15c2d508820493cef6acc85757274197e74c40bcec4fc4ecf619e6f`
- PST branches: `(5,)`
- PST on cycle: `True`
- tap domains: `((-1, 0, 1),)`
- direct tap cost: `0.0`
- placement rule: `predeclared_external`
- placement information: `no_discrete_optimum_used`

## Run Configuration

- comparison_core_budget: `2`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- direct_ac_parallel_backend: `spawn_process`
- direct_ac_parallel_workers: `2`
- direct_ac_solver_threads_per_worker: `1`
- direct_ac_time_limit_seconds: `30.0`
- direct_maximum_concurrent_solver_threads: `2`
- direct_misocp_solver_threads: `2`
- direct_pobbt_time_limit_seconds: `10.0`
- direct_time_limit_seconds: `60.0`
- nominal_probabilities_json: `[0.5,0.5]`
- scenario_count_active: `2`
- scenario_count_declared: `2`
- scenario_definition_kind: `uniform_scalar`
- scenario_load_multipliers_json: `[0.98,1.02]`
- scenario_names_json: `["load_0_0.98","load_1_1.02"]`
- total_variation_radius: `0.2`
- total_variation_radius_convention: `l1_probability_distance`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B2 | PASS | (1,) | 19243.730654 | 15119.587628 | 21.431099 | 2.766e-09 | 0.000e+00 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 32 | 3.899 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B2 | factorized_per_pst_one_hot | 3 | 3 | False | 24 | 8 | optimal | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B2 | 2 | 2 | selected_tap_ac_recovery | spawn_process | 2 | 2 | 1 | 1.018 | 0.645 | 0.633 | 0 |

## Interpretation

B2 is one factorized per-PST one-hot MISOCP and recovers the same selected tap in each active AC scenario.
B2 caps its extensive-form MISOCP threads and its selected-tap AC recovery under the recorded stagewise resource profile.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
