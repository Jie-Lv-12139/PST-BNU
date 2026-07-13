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

- placement_reference_artifact: `results/experiments/pglib_case30_pst2_comparators_pilot.json`
- placement_reference_sha256: `4b7575278c053c04f71e3f4ccee522144af3401ee4fa3b49e835887a970af135`
- record_truth_tap_audit: `true`
- truth_ac_time_limit_seconds: `60.0`
- truth_global_gap_tolerance: `0.001`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B1 | PARTIAL | (1, -1) | 8013.706667 | 7997.908006 | 0.197145 | 5.288e-13 | 0.000e+00 | 0 | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 540.311 |

## B1 Tap Truth Audit

- status: `PARTIAL`
- best feasible tap: `(1, -1)`
- certified truth tap: `None`
- global LB: `7997.908006444755`
- global UB: `8013.706667091434`
- global gap (%): `0.19714548214693398`
- global gap tolerance: `0.001`
- physical tolerance: `1e-06`
- tap separation tolerance: `1e-06`
- coverage status: `COMPLETE`
- objective gap closed: `False`
- strict tap identity certified: `False`
- surviving tap vectors: `((1, -1), (1, 0), (1, 1))`
- eliminated tap vectors: `((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 0), (0, 1))`
- winner dominance margin: `-15.787432325470036`
- winner self gap: `15.7986606466784`
- termination: `global_gap_open`

| Tap | Solver status | Physical status | UB | LB | Gap (%) | AC residual | Limit violation | Time (s) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| (-1, -1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8403.460651 | 8390.092631 | 0.159078 | 1.097e-12 | 0.000e+00 | 60.005 |
| (-1, 0) | TIME_LIMIT_WITH_SOLUTION | PASS | 8404.828128 | 8383.487404 | 0.253910 | 6.976e-13 | 0.000e+00 | 60.006 |
| (-1, 1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8409.581726 | 8392.722446 | 0.200477 | 6.207e-13 | 0.000e+00 | 60.007 |
| (0, -1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8207.185354 | 8191.956427 | 0.185556 | 6.827e-13 | 0.000e+00 | 60.003 |
| (0, 0) | TIME_LIMIT_WITH_SOLUTION | PASS | 8208.515471 | 8189.642908 | 0.229914 | 8.909e-13 | 0.000e+00 | 60.006 |
| (0, 1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8213.233689 | 8199.098293 | 0.172105 | 9.984e-13 | 0.000e+00 | 60.008 |
| (1, -1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8013.706667 | 7997.908006 | 0.197145 | 5.288e-13 | 0.000e+00 | 60.004 |
| (1, 0) | TIME_LIMIT_WITH_SOLUTION | PASS | 8014.989013 | 7997.919235 | 0.212973 | 6.531e-13 | 0.000e+00 | 60.004 |
| (1, 1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8019.667263 | 8004.902157 | 0.184111 | 6.655e-13 | 0.000e+00 | 60.004 |


## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B1 | EXHAUSTIVE_CARTESIAN_AUDIT | 0 | 9 | True | 0 | 0 | global_gap_open | 0 |

## Interpretation

B1 is the only row that materializes the Cartesian tap product.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
