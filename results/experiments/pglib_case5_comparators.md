# pglib_opf_case5_pjm PST Comparator Gate

Status: PASS
Trans readiness: PARTIAL

## Immutable Input

- dataset: `PGLib-OPF v23.07`
- SHA-256: `cadf7501a15c2d508820493cef6acc85757274197e74c40bcec4fc4ecf619e6f`
- PST branches: `(5,)`
- PST on cycle: `True`
- tap domains: `((-3, -2, -1, 0, 1, 2, 3),)`
- direct tap cost: `0.0`
- placement rule: `predeclared_external`
- placement information: `no_discrete_optimum_used`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Unique taps | Root-only oracles | Branching oracles | Main nodes | Certificate nodes | OBBT | pOBBT | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B0 | PASS | (0,) | 17551.890921 | 17551.890788 | 0.000001 | 7.989e-12 | 0.000e+00 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0.676 |
| B1 | PASS | (-2,) | 15004.650508 | 15004.650500 | 0.000000 | 7.739e-12 | 0.000e+00 | 0 | 7 | 0 | 0 | 0 | 0 | 0 | 0 | 3.189 |
| B2 | PASS | (-3,) | 15014.358624 | 14999.716025 | 0.097524 | 5.134e-12 | 0.000e+00 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 32 | 0.395 |
| B3 | PASS | (-2,) | 15004.650508 | 14999.716089 | 0.032886 | 7.739e-12 | 0.000e+00 | 7 | 7 | 7 | 0 | 7 | 0 | 0 | 0 | 3.574 |
| B4 | PASS | (-2,) | 15004.650508 | 15004.650493 | 0.000000 | 7.739e-12 | 0.000e+00 | 7 | 7 | 2 | 5 | 17 | 0 | 408 | 0 | 59.974 |
| B5 | PASS | (-2,) | 15004.650508 | 15004.650483 | 0.000000 | 7.739e-12 | 0.000e+00 | 7 | 7 | 7 | 0 | 7 | 0 | 168 | 32 | 31.975 |
| M | PASS | (-2,) | 15004.650508 | 15004.650483 | 0.000000 | 7.739e-12 | 0.000e+00 | 7 | 7 | 2 | 5 | 17 | 0 | 408 | 32 | 68.467 |

## Interpretation

The external B1 audit selects tap `(-2,)` with objective `15004.650508222`.
B1 is the only exhaustive-truth row. B2 is one monolithic binary-selector MISOCP and recovers AC only for its selected tap.
B5 retains M's perspective and pOBBT strengthening but prohibits child spatial nodes; M permits the solver-backed Kocuk spatial tree in the active Luo loop.
This run records `5` M branching oracles; zero means the case supplies no spatial-branching benefit evidence.
Certificate work is reported separately and is disabled in performance comparisons.
This gate does not by itself establish multi-PST scalability, DRO risk benefit, repeated-runtime superiority, or Transactions-level readiness.
