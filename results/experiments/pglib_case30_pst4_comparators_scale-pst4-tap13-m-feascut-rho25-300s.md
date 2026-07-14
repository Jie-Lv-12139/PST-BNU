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

- effective_main_loop_max_spatial_nodes_by_method: `{"M":7}`
- luo_max_wall_seconds: `300.0`
- max_spatial_nodes_requested: `7`
- oracle_ac_time_limit_seconds: `60.0`
- perspective_obbt_wall_fraction: `0.25`
- placement_reference_artifact: `results/experiments/pglib_case30_pst4_comparators_scale-pst4-tap13-pilot-300s.json`
- placement_reference_sha256: `2fe836bf29307ad7809a42c11e33d51977f1836cfda8e97a98606b046412fc45`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | OBBT failures | pOBBT limited | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M | PARTIAL | () | NA | 4173.963655 | NA | NA | NA | 2 | 3 | 3 | 0 | 3 | 0 | 276 | 7 | 1 | 111 | 300.808 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| M | factorized_per_pst_one_hot | 52 | 28561 | False | 208 | 53 | wall_time_limit | 0 |

## Interpretation

M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `0` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
A pOBBT wall limit retains every certified cut completed before expiry and skips the remaining strengthening problems; the resulting relaxation stays valid but the row is reported as PARTIAL.
This run installs `2` exact no-good feasibility cuts for first-stage tap vectors with a global AC infeasibility proof; no time-limited vector is excluded.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
