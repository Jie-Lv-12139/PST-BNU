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
- placement rule: `predeclared_from_audited_pilot_artifact`
- placement information: `placement_reference_artifact=results/experiments/pglib_case30_pst4_comparators_scale-pst4-tap13-pilot-300s.json;placement_reference_sha256=2fe836bf29307ad7809a42c11e33d51977f1836cfda8e97a98606b046412fc45;original_pilot_placement_rule=zero_tap_ac_loading_feasible_incumbent_pilot;original_pilot_provenance=placement_baseline_policy=feasible_incumbent_pilot;zero_tap_ac_feasible_incumbent_not_global_truth;baseline_status=TIME_LIMIT_WITH_SOLUTION;baseline_relative_gap=0.0011961490882784682;baseline_runtime_seconds=300.0068860054016;configured_placement_time_limit_seconds=300.0;physical_audit=PASS;max_power_balance_residual_mva=8.909199090190844e-13;max_limit_violation=0.0;physical_audit_tolerance=1e-6`

## Run Configuration

- baseline_ac_time_limit_scope: `shared_total`
- baseline_ac_time_limit_seconds: `60.0`
- comparison_core_budget: `5`
- comparison_resource_policy: `stagewise_concurrency_not_above_declared_core_budget`
- nominal_probabilities_json: `[0.1,0.2,0.4,0.2,0.1]`
- placement_reference_artifact: `results/experiments/pglib_case30_pst4_comparators_scale-pst4-tap13-pilot-300s.json`
- placement_reference_sha256: `2fe836bf29307ad7809a42c11e33d51977f1836cfda8e97a98606b046412fc45`
- scenario_count_active: `5`
- scenario_count_declared: `5`
- scenario_definition_kind: `uniform_scalar`
- scenario_load_multipliers_json: `[0.96,0.98,1.0,1.02,1.04]`
- scenario_names_json: `["load_0_0.96","load_1_0.98","load_2_1","load_3_1.02","load_4_1.04"]`
- total_variation_radius: `0.1`
- total_variation_radius_convention: `l1_probability_distance`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B0 | PASS | (0, 0, 0, 0) | 8266.047715 | 8213.068325 | 0.640928 | 9.290e-13 | 0.000e+00 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 60.018 |

## Robust B0 Zero-Tap Audit

- status: `PASS`
- audit kind: `BASELINE`
- scenarios: `('load_0_0.96', 'load_1_0.98', 'load_2_1', 'load_3_1.02', 'load_4_1.04')`
- load multipliers: `(0.96, 0.98, 1.0, 1.02, 1.04)`
- nominal probabilities: `(0.1, 0.2, 0.4, 0.2, 0.1)`
- full-L1 radius: `0.1`
- best feasible tap: `(0, 0, 0, 0)`
- certified truth tap: `None`
- global LB: `8213.068325108665`
- global UB: `8266.047715049295`
- global gap (%): `0.6409277053188953`
- coverage: `COMPLETE`
- tap identity certified: `False`
- budget policy: `SHARED_TOTAL`
- AC oracle calls: `5`
- termination: `physical_baseline_feasible`

| Tap | Status | Physical | Robust UB | Robust LB | Gap (%) | AC residual | Limit violation | Time (s) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| (0, 0, 0, 0) | COMPLETE | PASS | 8266.047715 | 8213.068325 | 0.640928 | 9.290e-13 | 0.000e+00 | 59.952 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B0 | NOT_APPLICABLE | 0 | 28561 | False | 0 | 0 | physical_baseline_feasible | 0 |

## Interpretation

Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
