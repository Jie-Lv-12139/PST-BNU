# 54-Node AC-PF PST Smoke

Status: PASS

## Configuration

- nodes: `54`
- branches: `61`
- source_nodes: `(51, 52, 53, 54)`
- pst_branch: `51 -> 1`
- tap_values: `(-2, -1, 0, 1, 2)`
- step_deg: `2.500000`
- load_scale: `0.050000`
- tolerance: `1.0e-08`

## Selected Tap

- status: `optimal`
- best_tap: `0`
- objective: `0.0801236279`

## Candidate Table

| tap | status | residual | v_min | v_max | loss | mean_abs_angle | objective | iter |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| -2 | converged | 3.841e-13 | 1.03860033 | 1.04000000 | 0.1409005850 | 0.0115581809 | 0.2260564035 | 5 |
| -1 | converged | 3.512e-10 | 1.03924116 | 1.04000000 | 0.0353023986 | 0.0056491547 | 0.1178676653 | 4 |
| 0 | converged | 1.045e-09 | 1.03937753 | 1.04000000 | 0.0000806544 | 0.0004192893 | 0.0801236279 | 3 |
| 1 | converged | 3.504e-10 | 1.03923986 | 1.04000000 | 0.0353023987 | 0.0063322949 | 0.1179359786 | 4 |
| 2 | converged | 6.737e-13 | 1.03861534 | 1.04000000 | 0.1409005850 | 0.0122417891 | 0.2261247646 | 5 |

## Interpretation

This is a dependency-free 54-node AC power-flow smoke test. It keeps
the PST tap discrete, solves each fixed tap as a nonlinear AC
subproblem, and ranks converged candidates by the local objective.
The result is a numerical bridge from the toy/PST decomposition checks
toward larger near-AC PST tap optimization experiments.
