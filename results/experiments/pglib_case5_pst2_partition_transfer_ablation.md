# PST Partition-Transfer Ablation

Status: PASS
Publication scale: PARTIAL_NOT_RUN_4X3_OR_3X5_GATE
Claim scope: MINIMAL_PARTITION_TRANSFER_ABLATION_NOT_PUBLICATION_SCALE_CLOSURE
Hybrid: NOT_RUN_THEORY_PURITY

- Case: `pglib_opf_case5_pjm`
- PST branches: `(5, 2)`
- Tap domains: `((-1, 0, 1), (-1, 0, 1))`
- B1 truth: `(-1, 1)` / `15004.650508221732`

| Mode | Status | Tap | LB | UB | Gap | Oracle calls | Full oracle | Pure ref | Combined | Baseline | Pareto | Fractional | Leaf solves | Wall s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | PASS | `(-1, 1)` | 15004.650462 | 15004.650508 | 3.105e-09 | 9 | 9 | 0 | 9 (100.0%) | 0 | 0 | 0 | 0 | 330.731 |
| pareto | PASS | `(-1, 1)` | 15004.650462 | 15004.650508 | 3.105e-09 | 2 | 2 | 6 | 7 (77.8%) | 6 | 12 | 0 | 144 | 112.113 |
| fractional | PASS | `(-1, 1)` | 15004.650462 | 15004.650508 | 3.105e-09 | 2 | 2 | 1 | 2 (22.2%) | 1 | 0 | 7 | 96 | 101.552 |
| full | PASS | `(-1, 1)` | 15004.650462 | 15004.650508 | 3.105e-09 | 2 | 2 | 1 | 2 (22.2%) | 1 | 2 | 7 | 117 | 108.035 |

## Final Master Cut-Pool Envelope

The modes terminate with different oracle and reference sets. These values audit each terminal master pool; they are not a matched-round cut-dominance claim.

| Target | Baseline | Pareto | Fractional | Full | Pareto lift | Fractional lift | Full lift | Full touched |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `(-1, -1)` | 16809.098864 | 17171.303413 | 16560.969224 | 16560.969224 | 362.204549 | -248.129640 | -248.129640 | False |
| `(-1, 0)` | 15231.649395 | 15598.272779 | 15279.678617 | 15279.678617 | 366.623383 | 48.029222 | 48.029222 | False |
| `(-1, 1)` | 15004.650462 | 15004.650462 | 15004.650462 | 15004.650462 | 0.000000 | 0.000000 | 0.000000 | True |
| `(0, -1)` | 18468.721646 | 16671.665446 | 17161.273791 | 17161.273791 | -1797.056200 | -1307.447854 | -1307.447854 | False |
| `(0, 0)` | 16991.026861 | 16968.693678 | 16972.227680 | 16970.474107 | -22.333183 | -18.799181 | -20.552754 | True |
| `(0, 1)` | 15236.862821 | 15197.177973 | 15057.646343 | 15057.646343 | -39.684847 | -179.216477 | -179.216477 | False |
| `(1, -1)` | 20234.686028 | 17060.289935 | 17049.307791 | 17005.301646 | -3174.396093 | -3185.378238 | -3229.384382 | False |
| `(1, 0)` | 18485.984230 | 15985.810841 | 17041.857855 | 16997.938112 | -2500.173388 | -1444.126374 | -1488.046118 | False |
| `(1, 1)` | 17024.770441 | 16631.109876 | 15415.898952 | 15451.827331 | -393.660565 | -1608.871489 | -1572.943110 | False |

This artifact is a minimal-ring ablation. It is not evidence that the 4 PST x 3 tap or 3 PST x 5 tap publication-scale gate has passed.
