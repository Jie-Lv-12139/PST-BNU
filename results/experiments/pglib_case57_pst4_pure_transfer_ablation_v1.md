# Case57 PST4 Matched Pure-Transfer Ablation

Status: PASS
Publication-scale gate: PASS_CASE57_PST4_MATCHED_PURE_TRANSFER_ABLATION
TPWRS readiness: PARTIAL_NO_BROAD_RUNTIME_SUPERIORITY_CLAIM
Hybrid: NOT_RUN_THEORY_PURITY

| Mode | Algorithm | Tap | LB | UB | Gap | Full oracle | Combined | Baseline cuts | Pareto cuts | Fractional cuts | Wall s |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | PASS / gap_tolerance | `[0, 1, 1, 1]` | 37390.913560 | 37600.524113 | 5.575e-03 | 3 | 3 | 0 | 0 | 0 | 914.071 |
| pareto | PASS / gap_tolerance | `[0, 1, 1, 1]` | 37390.913560 | 37600.524113 | 5.575e-03 | 2 | 3 | 1 | 2 | 0 | 837.109 |
| fractional | PASS / gap_tolerance | `[0, 1, 1, 1]` | 37390.913560 | 37600.524113 | 5.575e-03 | 3 | 3 | 2 | 0 | 175 | 1015.458 |
| full | PASS / gap_tolerance | `[0, 1, 1, 1]` | 37390.913560 | 37600.524113 | 5.575e-03 | 2 | 3 | 1 | 2 | 175 | 845.919 |

## Interpretation

- Pareto/full oracle reductions versus baseline: `33.333%/33.333%`.
- Pareto/full wall reductions versus baseline: `8.420%/7.456%`.
- Every mode has three combined distinct taps; this is an expensive full-oracle substitution result, not a total-touch reduction.
- Case57 credits native current/core Pareto transfer. Case14 credits order-three exact fractional reanchoring; the families are complementary across the two networks.
- Exact tap identity, uniqueness, and broad runtime superiority are not claimed.
