# Frozen case14 Three-Scenario Repeatability v1

Verification status: `VERIFIED`

Result: `PASS_REPRODUCIBILITY_N3`

All three runs use the same frozen configuration hash
`6b6765a0...d8f868`: native Gurobi only for ordinary OBBT reuse, with Kocuk
spatial nodes, leaf-parametric dual rows, BNU/CGLP, and Luo aggregation on
CLARABEL.

## Exact Reproduction

| metric | all three runs |
| --- | --- |
| selected tap | `(-1,-1,1,1)` |
| M objective | `2180.8137543469065` |
| M lower bound | `2180.813739151421` |
| relative gap | `6.968e-9` |
| master iterations | `19` |
| scenario oracle calls | `60` |
| full oracle taps | `19` |
| full + reference taps | `25/81` |
| spatial nodes | `57` main + `9` certificate |
| strict Luo | `PASS` |
| integrated Kocuk-Luo | `PASS` |
| final branching certificate | `PASS` |
| AC physics | `PASS` |

The algorithmic trajectory and every reported mathematical result are exactly
identical across the three artifacts. Each run independently executes M and the
final nine-node spatial certificate; only the sealed B1 truth table is reused.

## Timing

M wall times are `385.587`, `362.283`, and `344.299` seconds. The median is
`362.283 s`, mean `364.057 s`, sample standard deviation `20.701 s`, and
coefficient of variation `5.69%`. These are descriptive `n=3` timing statistics,
not an inferential performance claim.

## Boundary

Mathematical and runtime reproducibility pass. The multi-scenario access count
remains `25/81 = 30.86%`, one tap above the separate 30% scale gate. This repeat
group therefore strengthens reproducibility but does not relabel broader-case
or TPWRS readiness as complete.
