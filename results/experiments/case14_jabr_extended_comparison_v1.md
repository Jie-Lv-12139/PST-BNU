# IEEE 14-Bus Jabr OA and Extended-Budget Comparison

Deliverable classification: **COMPLETE**

Metric completeness: **PARTIAL**. Jabr OA produced no AC-feasible incumbent; the exact MIQCP complete-tap visit count is not exposed; and the methods retain nonzero or heuristic global-optimality status as documented below.

## Paper-ready main table

| Method | Raw tap | Canonical tap | Original AC | AC cost | LB | Global gap (%) | OA OAG (%) | Recovered cycle residual (deg) | Visits/nodes | Time (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strict Kocuk--Luo M (extended fresh run) | `(2, -6, 5, 1)` | `(2, -1, 0, 1)` | OPTIMAL | 3259.3 | 2377.63 | 27.0511 | NA | 0 | 871 | 10854.8 |
| Strengthened Chowdhury cyclic-envelope MISOCP adaptation | `(3, -1, 0, 1)` | NA | INFEASIBLE | NA | 3213.59 | 0.000111493 | NA | 4.16764 | NA | 23.3044 |
| Jabr 2025 MISOCP--NLP OA PST structural adaptation | NA | NA | NA_NO_OA_INCUMBENT | NA | NA | NA | NA | 22.6309 | 20 | 1509.36 |
| Exact factorized discrete AC-MIQCP (3600 s) | `(2, 4, -5, 1)` | `(2, -1, 0, 1)` | OPTIMAL | 3259.3 | 2554.25 | 21.6321 | NA | 0 | NA / 217232 nodes | 3600.06 |

Jabr's row has no returned tap because every one of its 20 master-selected vectors was independently classified `INFEASIBLE` by the fixed-tap original-AC subproblem. Its OAG and AC-state errors are therefore `NA`, not zero.

## Uniform original-AC error metrics

| Method | V max/RMSE (p.u.) | P max/RMSE (MW) | Q max/RMSE (Mvar) | AC residual (MVA) | Max limit violation |
|---|---:|---:|---:|---:|---:|
| Strict Kocuk--Luo M (extended fresh run) | 2.22045e-16/1.59788e-16 | 1.98952e-13/7.12988e-14 | 7.53175e-13/1.86131e-13 | 2.98401e-11 | 0 |
| Strengthened Chowdhury cyclic-envelope MISOCP adaptation | NA/NA | NA/NA | NA/NA | NA | NA |
| Jabr 2025 MISOCP--NLP OA PST structural adaptation | NA/NA | NA/NA | NA/NA | NA | NA |
| Exact factorized discrete AC-MIQCP (3600 s) | 4.44089e-16/1.18688e-16 | 2.13163e-12/4.81034e-13 | 5.00933e-13/1.66865e-13 | 2.95977e-11 | 0 |

## Interpretation and boundaries

- The extended M and MIQCP raw taps project to the same cycle-space effect: maximum residual `3.59712259979e-14` degrees, canonical tap `(2, -1, 0, 1)`.
- The earlier claim that M was 0.829% cheaper than the 900-second MIQCP is superseded: the 3,600-second MIQCP ties the AC objective at stored precision.
- Jabr switches generator and capacitor/inductor decisions. This PST result is a structural OA adaptation with a fixed disclosed penalty, not a verbatim source-case reproduction and not evidence against the source paper's own cases.
- Solver wall times use different formulations and budgets and are descriptive only. No speed ranking is claimed.
- No globally optimal discrete tap is claimed unless a stored interval is closed.

## Paper-ready conclusion

On the same preregistered meshed IEEE 14-bus four-PST stress instance, the strengthened Chowdhury cyclic-envelope adaptation selected an original-AC-infeasible tap, while the disclosed Jabr OA structural adaptation visited 20 distinct master tap vectors but obtained no AC-feasible subproblem and hence no OA incumbent or OAG. The fresh strict Kocuk--Luo run and the 3,600-second exact AC-MIQCP both returned independently AC-feasible cost 3259.3033072; their stored cost difference is 9.09e-13, and their raw taps are cycle-space equivalent with projection residual 3.6e-14 degrees. Thus the earlier 0.829% incumbent-economy advantage over the 900-second MIQCP is superseded. MIQCP retains the stronger reported lower bound on this run. The defensible advantage of method M in this controlled comparison is AC-consistent incumbent production and its explicit strict/integrated/branching certificate chain relative to the two relaxation/OA transfers, not speed, unique raw-tap optimality, economy over extended MIQCP, or a closed global interval.

## Provenance

- prior_comparison: `results/experiments/case14_literature_comparison_v2.json`, SHA-256 `1e2d0747493236fd1c868950669f1fccd6230771fcb01f50ce56345fb93bb974`
- jabr_oa: `results/experiments/case14_jabr_oa_extended_v1.json`, SHA-256 `3f524052cb32757f3f2fdd6bbf5a13bae4c02cde03637465a7d1f1d668c940a7`
- extended_miqcp: `results/experiments/case14_extended_miqcp_v1.json`, SHA-256 `be808c12e87656e13e58bfffafdb876c2808081b4b67dd7dbb59f0f03c4e1356`
- extended_method_m: `results/experiments/case14_extended_m_v1.json`, SHA-256 `87445613ad04e6772d293fa78f5ae0451d033d27a4fb38958fdb10783195759f`
- Final JSON SHA-256: `a4ead3601b87b09bd1064317205130725cebad41f4e8c8c4fa0f7e82a3dcbebc`
