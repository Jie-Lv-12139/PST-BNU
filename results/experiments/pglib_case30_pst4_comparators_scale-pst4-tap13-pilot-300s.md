# pglib_opf_case30_ieee PST Comparator Gate

Status: PARTIAL
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `cae3290639d989731d32428aacf30c0b918bc91db73bc54791f3aa62d3f76c70`
- PST branches: `(0, 17, 26, 4)`
- PST on cycle: `True`
- tap domains: `((-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6), (-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6))`
- direct tap cost: `0.0`
- placement rule: `zero_tap_ac_loading_feasible_incumbent_pilot`
- placement information: `placement_baseline_policy=feasible_incumbent_pilot;zero_tap_ac_feasible_incumbent_not_global_truth;baseline_status=TIME_LIMIT_WITH_SOLUTION;baseline_relative_gap=0.0011961490882784682;baseline_runtime_seconds=300.0068860054016;configured_placement_time_limit_seconds=300.0;physical_audit=PASS;max_power_balance_residual_mva=8.909199090190844e-13;max_limit_violation=0.0;physical_audit_tolerance=1e-6`

## Run Configuration

- direct_pobbt_time_limit_seconds: `150.0`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | OBBT failures | pOBBT limited | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B0 | PASS | (0, 0, 0, 0) | 8208.515471 | 8198.696863 | 0.119615 | 8.909e-13 | 0.000e+00 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 300.007 |
| B2 | PARTIAL | (-2, -6, -4, 2) | NA | 6662.088166 | NA | NA | NA | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 247 | 184.647 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B0 | NOT_APPLICABLE | 0 | 28561 | False | 0 | 0 | NOT_APPLICABLE | 0 |
| B2 | factorized_per_pst_one_hot | 52 | 28561 | False | 208 | 53 | optimal | 0 |

## Interpretation

B2 is one factorized per-PST one-hot MISOCP and recovers AC only for its selected tap.
A pOBBT wall limit retains every certified cut completed before expiry and skips the remaining strengthening problems; the resulting relaxation stays valid but the row is reported as PARTIAL.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
