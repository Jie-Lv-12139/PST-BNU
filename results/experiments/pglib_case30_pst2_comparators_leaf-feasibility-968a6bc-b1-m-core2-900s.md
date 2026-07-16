# pglib_opf_case30_ieee PST Comparator Gate

Status: PARTIAL
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `cae3290639d989731d32428aacf30c0b918bc91db73bc54791f3aa62d3f76c70`
- PST branches: `(0, 17)`
- PST on cycle: `True`
- tap domains: `((-1, 0, 1), (-1, 0, 1))`
- direct tap cost: `0.0`
- placement rule: `predeclared_from_audited_pilot_artifact`
- placement information: `placement_reference_artifact=results/experiments/pglib_case30_pst2_comparators_pilot.json;placement_reference_sha256=4b7575278c053c04f71e3f4ccee522144af3401ee4fa3b49e835887a970af135;original_pilot_placement_rule=zero_tap_ac_loading_feasible_incumbent_pilot;original_pilot_provenance=placement_baseline_policy=feasible_incumbent_pilot;zero_tap_ac_feasible_incumbent_not_global_truth;baseline_status=TIME_LIMIT_WITH_SOLUTION;baseline_relative_gap=0.0012360365177220077;baseline_runtime_seconds=300.00731587409973;configured_placement_time_limit_seconds=300.0;physical_audit=PASS;max_power_balance_residual_mva=8.909199090190844e-13;max_limit_violation=0.0;physical_audit_tolerance=1e-6`

## Run Configuration

- ac_solver_threads_per_worker: `2`
- comparison_core_budget: `2`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- effective_main_loop_max_spatial_nodes_by_method: `{"M":7}`
- leaf_artificial_penalty: `1000000.0`
- leaf_local_parametric_obbt_max_targets: `2`
- leaf_local_parametric_obbt_wall_fraction: `0.4`
- leaf_parametric_wall_fraction: `0.25`
- luo_initial_tap_policy: `zero_tap_then_master`
- luo_max_wall_seconds: `900.0`
- m_root_first_schedule: `b5_equivalent_root_cut_then_same_tree_continuation`
- max_spatial_nodes_requested: `7`
- maximum_concurrent_ac_solver_threads: `2`
- oracle_ac_time_limit_seconds: `60.0`
- perspective_obbt_wall_fraction: `0.05`
- placement_reference_artifact: `results/experiments/pglib_case30_pst2_comparators_pilot.json`
- placement_reference_sha256: `4b7575278c053c04f71e3f4ccee522144af3401ee4fa3b49e835887a970af135`
- scenario_parallel_backend: `sequential`
- scenario_parallel_policy: `all_active_scenarios_declared_order`
- scenario_parallel_stage_policy: `scenario_preprocessing_and_fixed_tap_oracles`
- scenario_parallel_workers: `1`
- spatial_continuation_wall_fraction: `0.5`
- truth_reference_artifact: `results/experiments/pglib_case30_pst2_truth_closure_scheme-a.json`
- truth_reference_claim_scope: `STRICT_B1_AC_KOCUK_TRUTH_CLOSURE`
- truth_reference_sha256: `4fa8893a3c958b976f051120760b63582793534269b7ee6b3278bdc73ca7d7c7`
- use_leaf_parametric_cuts: `true`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | OBBT failures | pOBBT limited | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B1 | PASS | (1, -1) | 8013.706667 | 8013.465954 | 0.003004 | 5.288e-13 | 0.000e+00 | 0 | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 609.321 |
| M | PARTIAL | (1, -1) | 8013.706667 | 6660.201140 | 16.889881 | 7.584e-13 | 0.000e+00 | 8 | 8 | 3 | 5 | 36 | 0 | 914 | 16 | 1 | 55 | 900.184 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B1 | EXHAUSTIVE_CARTESIAN_AUDIT | 0 | 9 | True | 0 | 0 | global_gap_tolerance | 0 |
| M | factorized_per_pst_one_hot | 6 | 9 | False | 24 | 7 | wall_time_limit | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 2 | 2 | scenario_preprocessing_and_fixed_tap_oracles | sequential | 1 | 1 | 2 | 847.937 | 847.935 | 1.000 | 0 |

## Leaf Feasibility Regions

| Method | Attempts | Required | Accepted | Max absolute dual gap | Max relative dual gap | Min anchor margin |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M | 12 | 10 | 10 | 9.928e-07 | 9.928e-07 | 6.121e-04 |

## Interpretation

The external B1 audit selects tap `(1, -1)` with objective `8013.706667091`.
B1 is the only row that materializes the Cartesian tap product.
M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `5` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Scenario parallelism changes only the execution schedule: every active scenario oracle is solved, and cuts are aggregated in the declared scenario order.
A pOBBT wall limit retains every certified cut completed before expiry and skips the remaining strengthening problems; the resulting relaxation stays valid but the row is reported as PARTIAL.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
