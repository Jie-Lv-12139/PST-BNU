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
- placement rule: `zero_tap_ac_loading_feasible_incumbent_pilot`
- placement information: `placement_baseline_policy=feasible_incumbent_pilot;zero_tap_ac_feasible_incumbent_not_global_truth;baseline_status=TIME_LIMIT_WITH_SOLUTION;baseline_relative_gap=0.023127141396193658;baseline_runtime_seconds=60.00898599624634;configured_placement_time_limit_seconds=60.0;physical_audit=PASS;max_power_balance_residual_mva=8.799367271289022e-11;max_limit_violation=0.0;physical_audit_tolerance=1e-6`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B0 | PASS | (0, 0, 0, 0) | 97213.607395 | 94965.334551 | 2.312714 | 8.799e-11 | 0.000e+00 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 60.009 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B0 | NOT_APPLICABLE | 0 | 28561 | False | 0 | 0 | NOT_APPLICABLE | 0 |

## Interpretation

Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
