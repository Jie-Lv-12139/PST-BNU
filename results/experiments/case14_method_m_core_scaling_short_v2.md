# IEEE-14 Method-M Core Scaling v2

Status: **PASS_VALID_EXPLORATORY_SCALING**

| Cores | Scenario workers | pOBBT workers | AC threads | Iter. | Wall (s) | Speedup | Efficiency | Tap | Objective | LB | Gap (%) | Kocuk recovered/exhausted |
|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| 1 | 1 | 1 | 1 | 8 | 487.633 | 1.000x | 1.000 | [0,-6,5,1] | 3417.758863 | 2373.569748 | 30.552 | 0/0 |
| 4 | 1 | 4 | 4 | 8 | 291.418 | 1.673x | 0.418 | [0,-6,5,1] | 3417.758863 | 2373.584013 | 30.551 | 0/0 |
| 8 | 1 | 8 | 8 | 8 | 339.807 | 1.435x | 0.179 | [0,-6,6,1] | 3460.589468 | 2373.560554 | 31.412 | 2/0 |

All three treatments completed the same eight master iterations and
generated all 4,240 certified parametric-OBBT cuts. Every selected tap
passed an independent original-AC solve with maximum balance residual
`2.337e-11` MVA and zero limit violation.

Four cores reduced wall time by `40.24%` versus one core, a `1.673x` speedup. Eight cores remained `1.435x` faster than one core but were `16.60%` slower than four cores.

Interpretation: this single-scenario decomposition has one sequential
master-oracle chain. More cores accelerate pOBBT, native OBBT, and AC
subsolves, but do not create parallel master iterations. On this 10-core
heterogeneous M4 laptop the measured short-run sweet spot is four cores.
The eight-core run also followed a different certified numerical/search
path (two audited Kocuk recoveries and a different tap), so its timing is
end-to-end resource scaling rather than strict same-path strong scaling.
One replicate is exploratory and is not a publishable timing claim.

The v1 run remains PARTIAL: only its eight-core treatment completed; the
one- and four-core treatments terminated on an uncaught Clarabel error.
V2 does not overwrite or pool that failed evidence.
