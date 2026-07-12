# pglib_opf_case14_ieee PST Comparator Gate

Status: PASS
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `bd5c568621de65e4b0922317010868bc7fa94173807faa10ea8fdbbe77c28106`
- PST branches: `(1,)`
- PST on cycle: `True`
- tap domains: `((-3, -2, -1, 0, 1, 2, 3),)`
- direct tap cost: `0.0`
- placement rule: `zero_tap_ac_loading`
- placement information: `zero_tap_ac_only`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B0 | PASS | (0,) | 2178.080428 | 2178.080416 | 0.000001 | 7.320e-13 | 0.000e+00 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 7.786 |
| B1 | PASS | (-2,) | 2177.013688 | 2177.013680 | 0.000000 | 5.105e-13 | 0.000e+00 | 0 | 7 | 0 | 0 | 0 | 0 | 0 | 0 | 65.427 |
| B2 | PASS | (2,) | 2180.721765 | 2175.704296 | 0.230083 | 8.119e-13 | 0.000e+00 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 32 | 8.222 |
| B3 | PASS | (-2,) | 2177.013688 | 2175.704566 | 0.060134 | 5.105e-13 | 0.000e+00 | 7 | 7 | 7 | 0 | 7 | 0 | 0 | 0 | 75.910 |
| B4 | PASS | (-2,) | 2177.013688 | 2177.013676 | 0.000001 | 5.105e-13 | 0.000e+00 | 7 | 7 | 7 | 0 | 7 | 0 | 560 | 0 | 302.099 |
| B5 | PASS | (-2,) | 2177.013688 | 2177.013677 | 0.000001 | 5.105e-13 | 0.000e+00 | 7 | 7 | 7 | 0 | 7 | 0 | 560 | 32 | 282.116 |
| M | PASS | (-2,) | 2177.013688 | 2177.013677 | 0.000001 | 5.105e-13 | 0.000e+00 | 7 | 7 | 7 | 0 | 7 | 0 | 560 | 32 | 252.369 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B0 | NOT_APPLICABLE | 0 | 7 | False | 0 | 0 | NOT_APPLICABLE | 0 |
| B1 | EXHAUSTIVE_CARTESIAN_AUDIT | 0 | 7 | True | 0 | 0 | NOT_APPLICABLE | 0 |
| B2 | factorized_per_pst_one_hot | 7 | 7 | False | 28 | 8 | optimal | 0 |
| B3 | factorized_per_pst_one_hot | 7 | 7 | False | 0 | 0 | gap_tolerance | 0 |
| B4 | factorized_per_pst_one_hot | 7 | 7 | False | 0 | 0 | gap_tolerance | 0 |
| B5 | factorized_per_pst_one_hot | 7 | 7 | False | 28 | 8 | gap_tolerance | 0 |
| M | factorized_per_pst_one_hot | 7 | 7 | False | 28 | 8 | gap_tolerance | 0 |

## Interpretation

The external B1 audit selects tap `(-2,)` with objective `2177.013687795`.
B1 is the only row that materializes the Cartesian tap product. B2 is one factorized per-PST one-hot MISOCP and recovers AC only for its selected tap.
B5 retains M's perspective and pOBBT strengthening but prohibits child spatial nodes; M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `0` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
