# PGLib case5 PST Comparator Gate

Status: PASS
Trans readiness: PARTIAL

## Immutable Input

- case: `pglib_opf_case5_pjm`
- dataset: `PGLib-OPF v23.07`
- SHA-256: `cadf7501a15c2d508820493cef6acc85757274197e74c40bcec4fc4ecf619e6f`
- PST branch: `5` (`4-5`)
- PST on cycle: `True`
- tap domain: `(-3, -2, -1, 0, 1, 2, 3)` at `1.0` degree/step
- direct tap cost: `0.0`

## Comparator Results

| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Oracles | Unique taps | Spatial nodes | Leaves | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B0 | PASS | (0,) | 17551.890921 | 17551.890788 | 0.000001 | 7.989e-12 | 0.000e+00 | 0 | 1 | 1 | 0 | 0 | 0.681 |
| B1 | PASS | (-2,) | 15004.650508 | 15004.650500 | 0.000000 | 7.739e-12 | 0.000e+00 | 0 | 7 | 7 | 0 | 0 | 3.298 |
| B3 | PASS | (-2,) | 15004.650508 | 14999.716089 | 0.032886 | 7.739e-12 | 0.000e+00 | 7 | 7 | 7 | 7 | 7 | 4.280 |
| B4 | PASS | (-2,) | 15004.650508 | 15004.650494 | 0.000000 | 7.739e-12 | 0.000e+00 | 7 | 8 | 7 | 10 | 8 | 37.086 |
| M | PASS | (-2,) | 15004.650508 | 15004.650499 | 0.000000 | 7.739e-12 | 0.000e+00 | 7 | 8 | 7 | 10 | 8 | 74.309 |

## Interpretation

The external B1 audit selects nonzero tap `(-2,)` with objective `15004.650508222`.
B3, B4, and M use a solver-backed integer master and call only its selected tap; B1 values never enter their cuts.
B4 and M return BNU/CGLP cuts reconstructed from the complete dual inventory of strengthened Kocuk SOCP leaves. M additionally routes perspective pOBBT rows through each Kocuk node.
On this small domain, M visited `7` of `7` unique taps; this run establishes integration and exactness, not a pruning or speed advantage.
The global master closed from strengthened Kocuk root bounds; an additional incumbent refinement processes a multi-node spatial tree and returns its leaf CGLP cut to the master, but this case still does not demonstrate a branching performance benefit.
This is the first standard small-case algorithm gate. It does not establish multi-PST scalability, statistical DRO benefit, or Transactions-level publication readiness.
