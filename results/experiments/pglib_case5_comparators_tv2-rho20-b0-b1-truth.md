# pglib_opf_case5_pjm PST Comparator Gate

Status: PARTIAL
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `cadf7501a15c2d508820493cef6acc85757274197e74c40bcec4fc4ecf619e6f`
- PST branches: `(5,)`
- PST on cycle: `True`
- tap domains: `((-2, 0, 2),)`
- direct tap cost: `0.0`
- placement rule: `predeclared_external`
- placement information: `no_discrete_optimum_used`

## Run Configuration

- baseline_ac_time_limit_scope: `shared_total`
- baseline_ac_time_limit_seconds: `30.0`
- nominal_probabilities_json: `[0.5,0.5]`
- record_truth_tap_audit: `true`
- scenario_count_active: `2`
- scenario_count_declared: `2`
- scenario_load_multipliers_json: `[0.98,1.02]`
- total_variation_radius: `0.2`
- total_variation_radius_convention: `l1_probability_distance`
- truth_ac_time_limit_scope: `per_tap_scenario`
- truth_ac_time_limit_seconds: `30.0`
- truth_global_gap_tolerance: `1e-06`
- truth_tap_separation_tolerance: `1e-06`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B0 | PASS | (0,) | 17683.548166 | 17683.548039 | 0.000001 | 2.416e-12 | 0.000e+00 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0.754 |
| B1 | PASS | (-2,) | 15124.497732 | 15124.497638 | 0.000001 | 4.641e-12 | 0.000e+00 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 2.407 |

## Robust B0 Zero-Tap Audit

- status: `PASS`
- audit kind: `BASELINE`
- scenarios: `('load_0_0.98', 'load_1_1.02')`
- load multipliers: `(0.98, 1.02)`
- nominal probabilities: `(0.5, 0.5)`
- full-L1 radius: `0.2`
- best feasible tap: `(0,)`
- certified truth tap: `None`
- global LB: `17683.548039091453`
- global UB: `17683.548165564145`
- global gap (%): `7.151997512941806e-07`
- coverage: `COMPLETE`
- tap identity certified: `False`
- budget policy: `SHARED_TOTAL`
- AC oracle calls: `2`
- termination: `physical_baseline_feasible`

| Tap | Status | Physical | Robust UB | Robust LB | Gap (%) | AC residual | Limit violation | Time (s) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| (0,) | COMPLETE | PASS | 17683.548166 | 17683.548039 | 0.000001 | 2.416e-12 | 0.000e+00 | 0.738 |

## Robust B1 Tap Truth Audit

- status: `PASS`
- audit kind: `TRUTH`
- scenarios: `('load_0_0.98', 'load_1_1.02')`
- load multipliers: `(0.98, 1.02)`
- nominal probabilities: `(0.5, 0.5)`
- full-L1 radius: `0.2`
- best feasible tap: `(-2,)`
- certified truth tap: `(-2,)`
- global LB: `15124.49763751859`
- global UB: `15124.497732394666`
- global gap (%): `6.273006680135289e-07`
- coverage: `COMPLETE`
- tap identity certified: `True`
- budget policy: `PER_TAP_SCENARIO`
- AC oracle calls: `6`
- termination: `global_gap_tolerance`

| Tap | Status | Physical | Robust UB | Robust LB | Gap (%) | AC residual | Limit violation | Time (s) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| (-2,) | COMPLETE | PASS | 15124.497732 | 15124.497638 | 0.000001 | 4.641e-12 | 0.000e+00 | 0.953 |
| (0,) | COMPLETE | PASS | 17683.548166 | 17683.548039 | 0.000001 | 2.416e-12 | 0.000e+00 | 0.699 |
| (2,) | COMPLETE | PASS | 20784.059406 | 20784.059255 | 0.000001 | 1.327e-09 | 0.000e+00 | 0.742 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B0 | NOT_APPLICABLE | 0 | 3 | False | 0 | 0 | physical_baseline_feasible | 0 |
| B1 | EXHAUSTIVE_CARTESIAN_AUDIT | 0 | 3 | True | 0 | 0 | global_gap_tolerance | 0 |

## Interpretation

The external B1 audit selects tap `(-2,)` with objective `15124.497732395`.
B1 is the only row that materializes the Cartesian tap product.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
