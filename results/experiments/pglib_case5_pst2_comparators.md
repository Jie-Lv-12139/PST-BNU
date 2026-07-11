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
| B0 | PASS | (0, 0) | 17551.890921 | 17551.890788 | 0.000001 | 7.989e-12 | 0.000e+00 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0.665 |
| B1 | PASS | (-1, 1) | 15004.650508 | 15004.650473 | 0.000000 | 2.274e-12 | 0.000e+00 | 0 | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 2.781 |
| B2 | PASS | (-1, -1) | 17551.890921 | 14999.716024 | 14.540740 | 4.358e-12 | 0.000e+00 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 80 | 0.443 |
| B3 | PASS | (-1, 1) | 15004.650508 | 14999.716046 | 0.032886 | 2.274e-12 | 0.000e+00 | 9 | 9 | 9 | 0 | 9 | 0 | 0 | 0 | 3.220 |
| B4 | PASS | (-1, 1) | 15004.650508 | 15004.650494 | 0.000000 | 2.274e-12 | 0.000e+00 | 9 | 9 | 1 | 8 | 25 | 0 | 600 | 0 | 88.626 |
| B5 | PASS | (-1, 1) | 15004.650508 | 15004.650473 | 0.000000 | 2.274e-12 | 0.000e+00 | 9 | 9 | 9 | 0 | 9 | 0 | 216 | 80 | 50.963 |
| M | PASS | (-1, 1) | 15004.650508 | 15004.650473 | 0.000000 | 2.274e-12 | 0.000e+00 | 9 | 9 | 1 | 8 | 25 | 0 | 600 | 80 | 114.885 |

## Interpretation

The external B1 audit selects tap `(-1, 1)` with objective `15004.650508222`.
B1 is the only exhaustive-truth row. B2 is one monolithic binary-selector MISOCP and recovers AC only for its selected tap.
B5 retains M's perspective and pOBBT strengthening but prohibits child spatial nodes; M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `8` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
