# pglib_opf_case5_pjm PST Comparator Gate

Status: PASS
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `cadf7501a15c2d508820493cef6acc85757274197e74c40bcec4fc4ecf619e6f`
- PST branches: `(5, 2)`
- PST on cycle: `True`
- tap domains: `((-1, 0, 1), (-1, 0, 1))`
- direct tap cost: `0.0`
- placement rule: `zero_tap_ac_loading`
- placement information: `zero_tap_ac_only`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B0 | PASS | (0, 0) | 17551.890921 | 17551.890788 | 0.000001 | 7.989e-12 | 0.000e+00 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0.668 |
| B1 | PASS | (-1, 1) | 15004.650508 | 15004.650473 | 0.000000 | 2.274e-12 | 0.000e+00 | 0 | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 2.843 |
| B2 | PASS | (0, 0) | 17551.890921 | 14999.716102 | 14.540740 | 7.989e-12 | 0.000e+00 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 56 | 0.342 |
| B3 | PASS | (-1, 1) | 15004.650508 | 14999.716046 | 0.032886 | 2.274e-12 | 0.000e+00 | 9 | 9 | 9 | 0 | 9 | 0 | 0 | 0 | 3.661 |
| B4 | PASS | (-1, 1) | 15004.650508 | 15004.650494 | 0.000000 | 2.274e-12 | 0.000e+00 | 9 | 9 | 1 | 8 | 249 | 0 | 5976 | 0 | 800.758 |
| B5 | PASS | (-1, 1) | 15004.650508 | 15004.650494 | 0.000000 | 2.274e-12 | 0.000e+00 | 9 | 9 | 9 | 0 | 9 | 0 | 216 | 56 | 42.088 |
| M | PASS | (-1, 1) | 15004.650508 | 15004.650494 | 0.000000 | 2.274e-12 | 0.000e+00 | 9 | 9 | 1 | 8 | 249 | 0 | 5976 | 56 | 889.815 |

## Factorization Evidence

| Method | Selector encoding | Selector binaries | Cartesian points | Product materialized | Perspective local copies | Perspective anchors | Termination | Repeated master points |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- | ---: |
| B0 | NOT_APPLICABLE | 0 | 9 | False | 0 | 0 | NOT_APPLICABLE | 0 |
| B1 | EXHAUSTIVE_CARTESIAN_AUDIT | 0 | 9 | True | 0 | 0 | NOT_APPLICABLE | 0 |
| B2 | factorized_per_pst_one_hot | 6 | 9 | False | 24 | 7 | optimal | 0 |
| B3 | factorized_per_pst_one_hot | 6 | 9 | False | 0 | 0 | gap_tolerance | 0 |
| B4 | factorized_per_pst_one_hot | 6 | 9 | False | 0 | 0 | gap_tolerance | 0 |
| B5 | factorized_per_pst_one_hot | 6 | 9 | False | 24 | 7 | gap_tolerance | 0 |
| M | factorized_per_pst_one_hot | 6 | 9 | False | 24 | 7 | gap_tolerance | 0 |

## Interpretation

The external B1 audit selects tap `(-1, 1)` with objective `15004.650508222`.
B1 is the only row that materializes the Cartesian tap product. B2 is one factorized per-PST one-hot MISOCP and recovers AC only for its selected tap.
B5 retains M's perspective and pOBBT strengthening but prohibits child spatial nodes; M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `8` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
