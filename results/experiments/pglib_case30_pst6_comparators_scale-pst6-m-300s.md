# pglib_opf_case30_ieee PST Comparator Gate

Status: PARTIAL
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `cae3290639d989731d32428aacf30c0b918bc91db73bc54791f3aa62d3f76c70`
- PST branches: `(0, 17, 26, 4, 3, 1)`
- PST on cycle: `True`
- tap domains: `((-1, 0, 1), (-1, 0, 1), (-1, 0, 1), (-1, 0, 1), (-1, 0, 1), (-1, 0, 1))`
- direct tap cost: `0.0`
- placement rule: `predeclared_from_audited_pilot_artifact`
- placement information: `placement_reference_artifact=results/experiments/pglib_case30_pst6_comparators_scale-pst6-pilot-300s.json;placement_reference_sha256=906b4777a83f09c8852e0e797368ab4b374feff761186a987ccae94c4ade20ce;original_pilot_placement_rule=zero_tap_ac_loading_feasible_incumbent_pilot;original_pilot_provenance=placement_baseline_policy=feasible_incumbent_pilot;zero_tap_ac_feasible_incumbent_not_global_truth;baseline_status=TIME_LIMIT_WITH_SOLUTION;baseline_relative_gap=0.001215012880679369;baseline_runtime_seconds=300.0139830112457;configured_placement_time_limit_seconds=300.0;physical_audit=PASS;max_power_balance_residual_mva=8.909199090190844e-13;max_limit_violation=0.0;physical_audit_tolerance=1e-6`

## Run Configuration

- effective_main_loop_max_spatial_nodes_by_method: `{"M":7}`
- luo_max_wall_seconds: `300.0`
- max_spatial_nodes_requested: `7`
- oracle_ac_time_limit_seconds: `60.0`
- placement_reference_artifact: `results/experiments/pglib_case30_pst6_comparators_scale-pst6-pilot-300s.json`
- placement_reference_sha256: `906b4777a83f09c8852e0e797368ab4b374feff761186a987ccae94c4ade20ce`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | OBBT failures | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | PARTIAL | (-1, -1, -1, -1, -1, 1) | 8433.759603 | 5139.527255 | 39.060069 | 9.157e-13 | 0.000e+00 | 1 | 1 | 1 | 0 | 1 | 0 | 9 | 1 | 455 | 301.085 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| M | factorized_per_pst_one_hot | 18 | 729 | False | 72 | 19 | wall_time_limit | 0 |

## Interpretation

M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `0` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
