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
- placement information: `placement_reference_artifact=results/experiments/pglib_case57_pst4_comparators_scale-pst4-tap13-placement60s.json;placement_reference_sha256=8e65a1ceea6d1ed8c3fc4a999d672ee6a0d08524a06eb3c63eae0cef39f7d660;original_pilot_placement_rule=zero_tap_ac_loading_feasible_incumbent_pilot;original_pilot_provenance=placement_baseline_policy=feasible_incumbent_pilot;zero_tap_ac_feasible_incumbent_not_global_truth;baseline_status=TIME_LIMIT_WITH_SOLUTION;baseline_relative_gap=0.012372830765988092;baseline_runtime_seconds=60.005738973617554;configured_placement_time_limit_seconds=60.0;physical_audit=PASS;max_power_balance_residual_mva=5.554112724537726e-11;max_limit_violation=0.0;physical_audit_tolerance=1e-6`

## Run Configuration

- effective_main_loop_max_spatial_nodes_by_method: `{"B4":31}`
- luo_max_wall_seconds: `300.0`
- max_spatial_nodes_requested: `31`
- oracle_ac_time_limit_seconds: `60.0`
- perspective_obbt_wall_fraction: `0.25`
- placement_reference_artifact: `results/experiments/pglib_case57_pst4_comparators_scale-pst4-tap13-placement60s.json`
- placement_reference_sha256: `8e65a1ceea6d1ed8c3fc4a999d672ee6a0d08524a06eb3c63eae0cef39f7d660`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | OBBT failures | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B4 | PARTIAL | (0, 0, 0, 0) | 37589.338289 | 0.000000 | 100.000000 | 5.554e-11 | 0.000e+00 | 1 | 1 | 0 | 1 | 7 | 0 | 141 | 1 | 0 | 302.401 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B4 | factorized_per_pst_one_hot | 52 | 28561 | False | 0 | 0 | wall_time_limit | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B4 | NA | 1 | not_applicable | sequential | 1 | 1 | 1 | 0.000 | 0.000 | 1.000 | 0 |

## Interpretation

Scenario parallelism changes only the execution schedule: every active scenario oracle is solved, and cuts are aggregated in the declared scenario order.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
