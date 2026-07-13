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

- effective_main_loop_max_spatial_nodes_by_method: `{"B5":1}`
- luo_max_wall_seconds: `900.0`
- max_spatial_nodes_requested: `1`
- oracle_ac_time_limit_seconds: `60.0`
- placement_reference_artifact: `results/experiments/pglib_case30_pst2_comparators_pilot.json`
- placement_reference_sha256: `4b7575278c053c04f71e3f4ccee522144af3401ee4fa3b49e835887a970af135`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | OBBT failures | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B5 | PARTIAL | (1, -1) | 8013.706667 | 6658.844323 | 16.906812 | 5.288e-13 | 0.000e+00 | 6 | 6 | 6 | 0 | 6 | 0 | 984 | 12 | 56 | 1068.422 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B5 | factorized_per_pst_one_hot | 6 | 9 | False | 24 | 7 | wall_time_limit | 0 |

## Interpretation

B5 retains perspective and pOBBT strengthening but prohibits child spatial nodes.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
