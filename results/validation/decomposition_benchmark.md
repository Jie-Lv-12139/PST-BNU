# Finite Decomposition Benchmark

Status: PASS

## Summary

- decomposition_status: `optimal`
- candidate_count: `24`
- iterations: `24`
- best_site: `(51, 1)`
- best_size_name: `small-angle`
- best_tap: `0`
- best_objective: `0.0811236279`
- exhaustive_objective: `0.0811236279`
- optimality_gap: `0.000e+00`

## Trace

| iter | site | size | tap | subproblem | objective | incumbent | cut |
| ---: | --- | --- | ---: | --- | ---: | ---: | --- |
| 1 | (51, 1) | small-angle | 0 | converged | 0.0811236279 | 0.0811236279 | incumbent |
| 2 | (51, 3) | small-angle | 0 | converged | 0.0811236279 | 0.0811236279 | no_good |
| 3 | (52, 11) | small-angle | 0 | converged | 0.0811236279 | 0.0811236279 | no_good |
| 4 | (51, 1) | small-angle | -1 | capacity_violation | 1001.7450290798 | 0.0811236279 | no_good |
| 5 | (51, 1) | small-angle | 1 | capacity_violation | 1001.5579750742 | 0.0811236279 | no_good |
| 6 | (51, 3) | small-angle | -1 | capacity_violation | 1000.9080780606 | 0.0811236279 | no_good |
| 7 | (51, 3) | small-angle | 1 | capacity_violation | 1000.7584833163 | 0.0811236279 | no_good |
| 8 | (52, 11) | small-angle | -1 | capacity_violation | 1001.0902022779 | 0.0811236279 | no_good |
| 9 | (52, 11) | small-angle | 1 | capacity_violation | 1000.9697468849 | 0.0811236279 | no_good |
| 10 | (51, 1) | medium-angle | 0 | converged | 0.0841236279 | 0.0811236279 | no_good |
| 11 | (51, 3) | medium-angle | 0 | converged | 0.0841236279 | 0.0811236279 | no_good |
| 12 | (52, 11) | medium-angle | 0 | converged | 0.0841236279 | 0.0811236279 | no_good |
| 13 | (51, 1) | medium-angle | -1 | capacity_violation | 1003.3320152309 | 0.0811236279 | no_good |
| 14 | (51, 1) | medium-angle | 1 | capacity_violation | 1003.1448642203 | 0.0811236279 | no_good |
| 15 | (51, 3) | medium-angle | -1 | capacity_violation | 1001.6698714336 | 0.0811236279 | no_good |
| 16 | (51, 3) | medium-angle | 1 | capacity_violation | 1001.5201471087 | 0.0811236279 | no_good |
| 17 | (52, 11) | medium-angle | -1 | capacity_violation | 1002.0511701540 | 0.0811236279 | no_good |
| 18 | (52, 11) | medium-angle | 1 | capacity_violation | 1001.9306644786 | 0.0811236279 | no_good |
| 19 | (51, 1) | medium-angle | -2 | capacity_violation | 1007.5539010230 | 0.0811236279 | no_good |
| 20 | (51, 1) | medium-angle | 2 | capacity_violation | 1007.3666756564 | 0.0811236279 | no_good |
| 21 | (51, 3) | medium-angle | -2 | capacity_violation | 1004.2211932956 | 0.0811236279 | no_good |
| 22 | (51, 3) | medium-angle | 2 | capacity_violation | 1004.0713916426 | 0.0811236279 | no_good |
| 23 | (52, 11) | medium-angle | -2 | capacity_violation | 1005.0053402075 | 0.0811236279 | no_good |
| 24 | (52, 11) | medium-angle | 2 | capacity_violation | 1004.8848031994 | 0.0811236279 | no_good |

## Interpretation

This finite-domain benchmark keeps PST site, size, and tap in the
master layer while each fixed candidate calls the near-AC power-flow
subproblem. The finite no-good/incumbent trace matches exhaustive
enumeration on the same candidate domain. Treat it as a finite-domain numerical oracle,
not a Luo-Mehrotra/Kocuk cut-generation proof.
The cut-generation evidence is tracked separately in
`results/validation/luo_mehrotra_decomposition.md`.
