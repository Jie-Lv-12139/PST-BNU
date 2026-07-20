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

- direct_ac_time_limit_seconds: `60.0`
- direct_pobbt_time_limit_seconds: `75.0`
- direct_time_limit_seconds: `165.0`
- fixed_budget_eligibility: `ELIGIBLE_CONTROLLED_BUDGET`
- placement_reference_artifact: `results/experiments/pglib_case57_pst4_comparators_scale-pst4-tap13-placement60s.json`
- placement_reference_sha256: `8e65a1ceea6d1ed8c3fc4a999d672ee6a0d08524a06eb3c63eae0cef39f7d660`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | pOBBT limited | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B2 | PARTIAL | (6, 6, -3, -6) | 37722.375434 | 37529.661951 | 0.510873 | 5.543e-11 | 0.000e+00 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 66 | 222.974 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B2 | factorized_per_pst_one_hot | 52 | 28561 | False | 208 | 53 | optimal | 0 |

## Solver Resources

| Method | Core budget | Primary threads | Parallel stage | Backend | Workers requested | Workers effective | Threads/worker | Batch wall (s) | Work (s) | Work/wall | Worker failures |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B2 | NA | 1 | not_applicable | sequential | 1 | 1 | 1 | 0.000 | 0.000 | 1.000 | 0 |

## Interpretation

B2 is one factorized per-PST one-hot MISOCP and recovers AC only for its selected tap.
B2 caps its extensive-form MISOCP threads and its selected-tap AC recovery under the recorded stagewise resource profile.
A pOBBT wall limit retains every certified cut completed before expiry and skips the remaining strengthening problems; the resulting relaxation stays valid but the row is reported as PARTIAL.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
