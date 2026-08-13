# Jabr Table-V paper-facing long-wall certificate comparison v1

Status: **PASS_PAPER_FACING_CERTIFICATE_TABLE**
Evidence wall: 10.7365 h; source campaign SHA-256: `a4fb575a3fbc08074742082e6245fffc8cad76daa93fc66da0e554ee25bfec9a`

| Case | Method-M best valid LB (cores; s) | Method-M own-AC gap (%) | Exact MIQCP best LB (cores; 900 s) | Exact own-AC gap (%) | Common best AC UB | Common-UB gap M / MIQCP (%) | LB lead M-MIQCP |
|---|---:|---:|---:|---:|---:|---:|---:|
| case24_ieee_rts | 54938.2562 (4; 60.53) | 0.005013 | 54856.0979 (8; 900) | 0.15455 | 54941.0104 | 0.005013/0.15455 | 82.1583 |
| case29_edin | 29881.3152 (4; 61.27) | PARTIAL | 29843.9422 (4; 900) | 0.18225 | 29898.0718 | 0.056046/0.18105 | 37.373 |
| case30_as | 803.054072 (1; 1.826) | 0.0030905 | 798.142801 (8; 900) | 0.61161 | 803.054345 | 3.4032e-05/0.61161 | 4.91127 |
| case30_fsr | 574.240102 (4; 1.051) | 0.0046618 | 571.376003 (8; 900) | 0.5034 | 574.266873 | 0.0046618/0.5034 | 2.8641 |
| case30_ieee | 204.475983 (1; 0.6515) | 0.0013689 | 203.407789 (8; 900) | 0.52377 | 204.478782 | 0.0013689/0.52377 | 1.06819 |
| case39_epri | 96486.0713 (1; 46.12) | 0.016046 | 96282.1903 (4; 900) | 0.2244 | 96498.7304 | 0.013118/0.2244 | 203.881 |

## Interpretation

Across the six preregistered difficult NESTA cases, the strongest valid Method-M MISOCP lower bound exceeded the strongest 900-s exact AC-MIQCP lower bound in every case, even after the exact baseline was allowed 1, 4, and 8 B&B threads. The evidence supports a relaxation/certificate-strength advantage, not a universal runtime claim: exact MIQCP produced original-AC-consistent incumbents, while Method M remained PARTIAL on case29 because it did not return a numerically certified bound and high-quality original-AC incumbent in the same treatment.

The common-UB columns are explicitly post-hoc diagnostics: the best independently AC-audited upper bound among both methods is applied to both frozen lower bounds after all solves. No common upper bound or selector entered either solver.
Method M solves a globally valid MISOCP relaxation and then audits returned selectors in original AC; exact MIQCP directly solves the nonconvex original model. Therefore stronger Method-M lower bounds demonstrate certificate strength, not proof that its relaxed state is an original-AC global optimum.
case29 Method M is PARTIAL on the complete algorithmic chain: cores 1/8 returned bound-only certificates, while core 4 returned an independently AC-feasible selector but its MISOCP state failed the numerical-validity gate and its bound was withdrawn.

## Long-wall Method-M diagnostics

| Case | Group wall (s) | Best paired core | Paired LB-to-AC gap (%) | Core statuses | State/chain diagnosis |
|---|---:|---:|---:|---|---|
| case24_ieee_rts | 709.618 | 4 | 0.000628759 | 1c=PARTIAL_MISOCP_WITH_INCUMBENT, 4c=PASS_OPTIMAL_MISOCP, 8c=PARTIAL_MISOCP_WITH_INCUMBENT | Vmax=8.48875e-05 pu; Pmax=1.14706 MW; Qmax=0.228167 Mvar |
| case29_edin | 2855.64 | PARTIAL | PARTIAL | 1c=PARTIAL_MISOCP_BOUND_ONLY, 4c=PARTIAL_MISOCP_NUMERICAL_VIOLATION, 8c=PARTIAL_MISOCP_BOUND_ONLY | PARTIAL: no treatment paired a valid bound with AC; numerical row Vmax=0.0640918 pu, Pmax=759.254 MW, Qmax=352.704 Mvar |

## Multicore factual boundary

Parallel B&B materially strengthened exact MIQCP bounds on case24, case30_as, case30_fsr, and case39, but scaling was nonmonotone: case29 and case39 favored 4 cores over 8, and case30_ieee's 4-core bound was worse than its 1-core bound. Thus multicore search is a legitimate baseline enhancement and sensitivity factor, not an algorithmic guarantee; the paper should report all core budgets and compare against the best valid bound.

Source integrity: 13 short-case outputs, 8 long-group outputs, 11 frozen inputs (including NESTA case files), and 6 solver source files were hash-verified before this table was written.

JSON SHA-256: fbbca86e2a7c0a5671812f3b2fb7d3ed87d0bea858a91af17e9b436bd1579a7f
