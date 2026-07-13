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

- effective_main_loop_max_spatial_nodes_by_method: `{"B3":1,"B4":7,"B5":1,"M":7}`
- luo_max_wall_seconds: `300.0`
- max_spatial_nodes_requested: `7`
- oracle_ac_time_limit_seconds: `60.0`
- placement_reference_artifact: `results/experiments/pglib_case30_pst2_comparators_pilot.json`
- placement_reference_sha256: `4b7575278c053c04f71e3f4ccee522144af3401ee4fa3b49e835887a970af135`
- record_truth_tap_audit: `true`
- truth_reference_artifact: `results/experiments/pglib_case30_pst2_truth_closure_scheme-a.json`
- truth_reference_claim_scope: `STRICT_B1_AC_KOCUK_TRUTH_CLOSURE`
- truth_reference_sha256: `4fa8893a3c958b976f051120760b63582793534269b7ee6b3278bdc73ca7d7c7`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | OBBT failures | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B1 | PASS | (1, -1) | 8013.706667 | 8013.465954 | 0.003004 | 5.288e-13 | 0.000e+00 | 0 | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 609.321 |
| B3 | PARTIAL | (1, 0) | 8014.989013 | 0.000000 | 100.000000 | 6.531e-13 | 0.000e+00 | 5 | 5 | 5 | 0 | 5 | 0 | 0 | 0 | 0 | 302.260 |
| B4 | PARTIAL | (0, 0) | 8208.515471 | 0.000000 | 100.000000 | 8.909e-13 | 0.000e+00 | 1 | 1 | 0 | 1 | 7 | 0 | 1148 | 28 | 0 | 1032.434 |
| B5 | PARTIAL | (1, -1) | 8013.706667 | 6345.415167 | 20.817976 | 5.288e-13 | 0.000e+00 | 2 | 2 | 2 | 0 | 2 | 0 | 328 | 5 | 56 | 478.037 |
| M | PARTIAL | (1, -1) | 8013.706667 | 6345.415167 | 20.817976 | 5.288e-13 | 0.000e+00 | 2 | 2 | 1 | 1 | 8 | 0 | 1312 | 19 | 56 | 1324.216 |

## B1 Tap Truth Audit

- status: `PASS`
- best feasible tap: `(1, -1)`
- certified truth tap: `(1, -1)`
- global LB: `8013.465954414474`
- global UB: `8013.706667091434`
- global gap (%): `0.0030037620162457652`
- global gap tolerance: `0.001`
- physical tolerance: `1e-06`
- tap separation tolerance: `1e-06`
- coverage status: `COMPLETE`
- objective gap closed: `True`
- strict tap identity certified: `True`
- surviving tap vectors: `((1, -1),)`
- eliminated tap vectors: `((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 0), (0, 1), (1, 0), (1, 1))`
- winner dominance margin: `1.2671265728295111`
- winner self gap: `0.24071267695944698`
- termination: `global_gap_tolerance`

| Tap | Solver status | Physical status | UB | LB | Gap (%) | AC residual | Limit violation | Time (s) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| (-1, -1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8403.460651 | 8390.092631 | 0.159078 | 1.097e-12 | 0.000e+00 | 60.005 |
| (-1, 0) | TIME_LIMIT_WITH_SOLUTION | PASS | 8404.828128 | 8383.487404 | 0.253910 | 6.976e-13 | 0.000e+00 | 60.006 |
| (-1, 1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8409.581726 | 8392.722446 | 0.200477 | 6.207e-13 | 0.000e+00 | 60.007 |
| (0, -1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8207.185354 | 8191.956427 | 0.185556 | 6.827e-13 | 0.000e+00 | 60.003 |
| (0, 0) | TIME_LIMIT_WITH_SOLUTION | PASS | 8208.515471 | 8189.642908 | 0.229914 | 8.909e-13 | 0.000e+00 | 60.006 |
| (0, 1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8213.233689 | 8199.098293 | 0.172105 | 9.984e-13 | 0.000e+00 | 60.008 |
| (1, -1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8013.706667 | 8013.465954 | 0.003004 | 5.288e-13 | 0.000e+00 | 69.920 |
| (1, 0) | TIME_LIMIT_WITH_SOLUTION | PASS | 8014.989013 | 8014.973794 | 0.000190 | 6.531e-13 | 0.000e+00 | 108.322 |
| (1, 1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8019.667263 | 8019.615773 | 0.000642 | 6.655e-13 | 0.000e+00 | 71.045 |


## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B1 | EXHAUSTIVE_CARTESIAN_AUDIT | 0 | 9 | True | 0 | 0 | global_gap_tolerance | 0 |
| B3 | factorized_per_pst_one_hot | 6 | 9 | False | 0 | 0 | wall_time_limit | 0 |
| B4 | factorized_per_pst_one_hot | 6 | 9 | False | 0 | 0 | wall_time_limit | 0 |
| B5 | factorized_per_pst_one_hot | 6 | 9 | False | 24 | 7 | wall_time_limit | 0 |
| M | factorized_per_pst_one_hot | 6 | 9 | False | 24 | 7 | wall_time_limit | 0 |

## Interpretation

The external B1 audit selects tap `(1, -1)` with objective `8013.706667091`.
B1 is the only row that materializes the Cartesian tap product.
B5 retains M's perspective and pOBBT strengthening but prohibits child spatial nodes; M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `1` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
