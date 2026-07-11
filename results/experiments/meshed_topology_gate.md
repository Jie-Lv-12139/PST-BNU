# Meshed Kocuk-Luo Topology Gate

Status: PARTIAL
Active Path: PASS
Relative Gap Gate: FAIL
Topology Gate: PARTIAL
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
- objective: `0.0001668326`
- zero_tap_objective: `0.0002620977`
- AC_max_residual: `5.351e-14`
- lower_bound: `0.0000000000`
- upper_bound: `0.0001668326`
- absolute_gap: `1.668e-04`
- relative_gap_percent: `100.000`
- evaluated_taps: `(0, -1)`
- strict_luo_chain_at_absolute_tolerance: `PASS`
- integrated_kocuk_luo_chain_at_absolute_tolerance: `PASS`
- publication_exactness_status: `FAIL`
- cycle_scheduler: `KOCUK_CONFIGURED_CYCLE_BASIS_FAMILY_SCHEDULER`
- cycle_coverage_scope: `configured Kocuk cycle basis; not all-simple-cycle coverage`
- elapsed_seconds: `90.428065`

## Iterations

| iter | tap | master LB | oracle LB | oracle UB | incumbent UB | gap |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0 | 0.0000000000 | 0.0002499311 | 0.0002622065 | 0.0002622065 | 2.622e-04 |
| 2 | -1 | 0.0000000000 | 0.0001591623 | 0.0001668326 | 0.0001668326 | 1.668e-04 |

## Interpretation

This checkpoint demonstrates that the same active master/CGLP/spatial-BNB
path runs on a chorded meshed topology with a configured fundamental cycle
basis, keeps the PST tap cost at zero, and matches the nonzero AC tap truth.
Because the lower bound is zero and the relative gap is 100%, it does not
prove solver closure or exactness. It remains PARTIAL for Transactions, and
the case is not a standard benchmark.
