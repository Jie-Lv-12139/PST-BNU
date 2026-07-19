# Case14 PST4 Pure Transfer Ablation

Status: PASS
Publication-scale gate: PASS_CASE14_PST4_PURE_TRANSFER_GATE
TPWRS readiness: PARTIAL_REQUIRES_BROADER_EXPERIMENT_PROGRAM
Hybrid: NOT_RUN_THEORY_PURITY

| Mode | Evidence | Algorithm | Tap | LB | UB | Gap | Full oracle | Combined | Baseline cuts | Pareto cuts | Fractional cuts | Wall s |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | PASS | PARTIAL / iteration_limit | `[-1, -1, 1, 1]` | 2153.797242 | 2176.139430 | 1.027e-02 | 24 | 24 | 0 | 0 | 0 | 198.096 |
| pareto | PASS | PARTIAL / iteration_limit | `[-1, -1, 1, 1]` | 2160.822840 | 2176.139430 | 7.038e-03 | 24 | 30 | 6 | 12 | 0 | 224.450 |
| fractional | PASS | PASS / gap_tolerance | `[-1, -1, 1, 1]` | 2176.139427 | 2176.139430 | 1.414e-09 | 19 | 24 | 6 | 0 | 175 | 217.768 |
| full | PASS | PASS / gap_tolerance | `[-1, -1, 1, 1]` | 2176.139427 | 2176.139430 | 1.414e-09 | 19 | 24 | 6 | 12 | 175 | 230.672 |
| hybrid | NOT_RUN_THEORY_PURITY | - | - | - | - | - | - | - | - | - | - | - |

## Declared Gates

- Baseline minimum/full oracle calls: `25/19`.
- Oracle-reduction lower bound/gate/status: `24.000%/20.000%/PASS`.
- Pareto standalone unvisited lift: `3/57`; dynamic 24-oracle LB lift `7.025598`.
- Fractional unvisited lift: `57/57`; median `12.413935`.
- Pareto conditional marginal over fractional: `NO_MEASURABLE_LIFT_OVER_FRACTIONAL`.
- Recommended main family: `BASELINE_PLUS_ORDER3_EXACT_FRACTIONAL_REANCHOR`.

The native current/core family has measurable standalone strength but no additional oracle-count or envelope gain once the order-three fractional family is active. It is reported but not credited as the source of scale closure.
