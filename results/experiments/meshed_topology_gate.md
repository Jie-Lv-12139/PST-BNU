# Meshed Kocuk-Luo Topology Gate

Status: PASS
Active Path: PASS
Relative Gap Gate: PASS
Topology Gate: PASS
Trans Readiness: PARTIAL

## Material Passport

- artifact_type: `publication_experiment_checkpoint`
- scope: `four_bus_chorded_mesh_integrated_kocuk_luo`
- limitation: `topology and correctness gate; not a publication-scale performance result`

## Configuration

- buses: `4`
- branches: `5`
- tap_values: `(-1, 0, 1)`
- tap_weight: `0.0`
- cycle_family_mode: `cycle_basis`
- cycle_basis_count: `2`
- all_simple_cycle_count: `3`

## Result

- AC_truth_best_tap: `-1`
- Benders_best_tap: `-1`
- objective: `0.0005685943`
- zero_tap_objective: `0.0005696460`
- AC_max_residual: `1.072e-14`
- lower_bound: `0.0005685686`
- upper_bound: `0.0005685943`
- absolute_gap: `2.575e-08`
- relative_gap_percent: `0.005`
- parametric_perspective_floor: `0.0005685621`
- parametric_perspective_floor_status: `PASS`
- parametric_perspective_obbt_status: `PASS_WITH_SOLVER_WARNING`
- parametric_perspective_obbt_cuts: `32`
- evaluated_taps: `(0, -1)`
- strict_luo_chain_at_absolute_tolerance: `PASS`
- integrated_kocuk_luo_chain_at_absolute_tolerance: `PASS`
- publication_exactness_status: `PASS`
- cycle_scheduler: `KOCUK_CONFIGURED_CYCLE_BASIS_FAMILY_SCHEDULER`
- cycle_coverage_scope: `configured Kocuk cycle basis; not all-simple-cycle coverage`
- elapsed_seconds: `46.516488`

## Iterations

| iter | tap | master LB | oracle LB | oracle UB | incumbent UB | gap |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0 | 0.0005685621 | 0.0005699428 | 0.0005699078 | 0.0005699078 | 1.346e-06 |
| 2 | -1 | 0.0005685621 | 0.0005685805 | 0.0005685943 | 0.0005685943 | 3.221e-08 |

## Interpretation

This checkpoint demonstrates that the same active master/CGLP/spatial-BNB
path runs on a chorded meshed topology with a configured fundamental cycle
basis, keeps the PST tap cost at zero, and matches the nonzero AC tap truth.
The solver-backed exactness gate passes with a relative gap of 0.005%.
This synthetic topology gate does not establish publication-scale performance;
Transactions readiness remains PARTIAL until standard benchmarks and baselines pass.
