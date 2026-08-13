# Jabr public NESTA MISOCP comparison matrix v6

Status: **PASS_COMPLETE_13_CASE_SCOPE_WITH_EXPLICIT_PARTIAL_CERTIFICATES**

This is the complete 13-case scope and order printed in Jabr Table V (3_lmbd through 39_epri), but it compares the requested MISOCP methods: Jabr's Table-III MISOCP--NLP OA and the no-PST Method-M portability extension. Jabr's MILP and the two nonconvex Table-V solvers are deliberately excluded.

GO/CC/LC means generators off / capacitors connected / inductors connected. `Gap` is a global Method-M interval percentage under the matched conic/discrete model; Jabr OAG is only the selected-configuration MISOCP/NLP consistency percentage and is not a global discrete certificate.

## Economic result and certificate table

| Case | Configs | Paper MISOCP Obj.; GO/CC/LC | Reproduced Jabr AC Obj.; GO/CC/LC; OAG % | Method M AC Obj.; GO/CC/LC | M LB | M Gap % | M certificate | Delta M-Jabr % | Visits |
|---|---:|---|---|---|---:|---:|---|---:|---:|
| 3_lmbd | 16 | infeas.; infeas. | infeas.; NA; NA | infeas.; NA | NA | NA | PASS_GLOBAL_INFEASIBLE | NA | 0 |
| 4_gs | 8 | 111.94; 1/1/0 | 111.9421; 1/1/0; 1.184341e-05 | 111.9421; 1/1/0 | 111.9414 | 0.0006696075 | PASS_GLOBAL_GAP_TOLERANCE | 0 | 1 |
| 5_pjm | 64 | 17494.97; 0/1/0 | 17494.97; 0/1/0; 8.991323e-07 | 17494.97; 0/1/0 | 17494.97 | 1.087827e-05 | PASS_GLOBAL_GAP_TOLERANCE | 0 | 8 |
| 6_c | 8 | infeas.; infeas. | infeas.; NA; NA | infeas.; NA | NA | NA | PASS_GLOBAL_INFEASIBLE | NA | 0 |
| 6_ww | 16 | 3125.53; 0/0/0 | 3125.53; 0/0/0; 0.03926814 | 3125.53; 0/0/0 | 3125.53 | 1.356916e-06 | PASS_GLOBAL_GAP_TOLERANCE | 0 | 1 |
| 9_wscc | 32 | 5295.83; 0/1/1 | 5295.105; 0/1/0; 2.640032 | 5295.105; 0/1/0 | 5295.104 | 2.401836e-05 | PASS_GLOBAL_GAP_TOLERANCE | 0 | 1 |
| 14_ieee | 256 | 244; 0/2/0 | 243.9932; 0/2/0; 1.783698e-06 | 243.9932; 0/2/0 | 243.9932 | 2.09391e-06 | PASS_GLOBAL_GAP_TOLERANCE | 0 | 1 |
| 24_ieee_rts | 137438953472 | 54938.6; 11/2/0 | 54938.6; 11/2/0; 0.01967942 | 54938.6; 11/2/0 | 54938.26 | 0.0006292745 | PASS_GLOBAL_GAP_TOLERANCE | 0 | 1 |
| 29_edin | 295147905179352825856 | 29898.07; 30/0/0 | 29914.83; 28/0/0; 4.338729e-07 | 29898.07; 30/0/0 | 29881.92 | 0.05402174 | PARTIAL_OPEN_INTERVAL | -0.05601792 | 11 |
| 30_as | 8192 | 803.07; 0/2/0 | 803.0543; 0/2/0; 0.3120097 | 803.0543; 0/1/0 | 803.0538 | 7.05933e-05 | PASS_GLOBAL_GAP_TOLERANCE | 2.831361e-14 | 1 |
| 30_fsr | 8192 | 574.27; 0/4/0 | 574.2669; 0/4/0; 0.6375895 | 574.2669; 0/4/0 | 574.2611 | 0.001002363 | PARTIAL_OPEN_INTERVAL | 0 | 5 |
| 30_ieee | 8192 | 204.48; 0/4/0 | 204.4788; 0/4/0; 6.810292e-05 | 204.4788; 0/4/0 | 204.4786 | 6.477121e-05 | PASS_GLOBAL_GAP_TOLERANCE | 0 | 2 |
| 39_epri | 524288 | 96524.74; 0/4/1 | 96498.73; 0/4/1; 0.1986093 | 96498.73; 0/4/1 | 96487.47 | 0.01167341 | PARTIAL_OPEN_INTERVAL | 0 | 28 |

## Independent original-AC and state-consistency audit

P/Q errors concatenate both directed branch ends. The two state columns intentionally measure different algorithmic stages: Jabr's fixed-integer nonlinear AC state and Method M's selected lifted MISOCP state, each against the same independent original-AC re-optimization.

| Case | Method | AC status | Balance MVA | Limit viol. | V max / RMSE pu | P max / RMSE MW | Q max / RMSE Mvar |
|---|---|---|---:|---:|---|---|---|
| 3_lmbd | Jabr | NA | NA | NA | NA/NA | NA/NA | NA/NA |
| 3_lmbd | Method M | NA | NA | NA | NA/NA | NA/NA | NA/NA |
| 4_gs | Jabr | OPTIMAL | 1.4621e-12 | 0 | 7.2422e-09/6.8474e-09 | 4.7163e-08/2.7451e-08 | 2.4438e-06/1.3726e-06 |
| 4_gs | Method M | OPTIMAL | 1.4621e-12 | 0 | 3.7469e-07/2.9944e-07 | 0.00047705/0.00027512 | 0.0015251/0.0006968 |
| 5_pjm | Jabr | OPTIMAL | 5.1162e-12 | 0 | 6.6681e-09/6.5231e-09 | 3.7407e-06/3.0788e-06 | 2.9644e-06/1.6024e-06 |
| 5_pjm | Method M | OPTIMAL | 5.1162e-12 | 0 | 0.037496/0.026784 | 104.48/55.595 | 288.35/139.2 |
| 6_c | Jabr | NA | NA | NA | NA/NA | NA/NA | NA/NA |
| 6_c | Method M | NA | NA | NA | NA/NA | NA/NA | NA/NA |
| 6_ww | Jabr | OPTIMAL | 1.0764e-12 | 5.1026e-13 | 6.3781e-10/2.6505e-10 | 2.4921e-07/1.6583e-07 | 5.5992e-07/2.0399e-07 |
| 6_ww | Method M | OPTIMAL | 1.0764e-12 | 5.1026e-13 | 0.00013193/6.7782e-05 | 1.1365/0.47883 | 0.46709/0.19151 |
| 9_wscc | Jabr | OPTIMAL | 5.8282e-13 | 0 | 6.6871e-09/6.3945e-09 | 3.7123e-08/1.5819e-08 | 6.8405e-07/3.7401e-07 |
| 9_wscc | Method M | OPTIMAL | 5.8282e-13 | 0 | 0.0053802/0.0025816 | 0.0073697/0.0041601 | 20.276/6.774 |
| 14_ieee | Jabr | TIME_LIMIT_WITH_SOLUTION | 3.9428e-10 | 0 | 8.7186e-09/5.2588e-09 | 9.327e-07/2.6109e-07 | 4.9728e-06/1.5157e-06 |
| 14_ieee | Method M | TIME_LIMIT_WITH_SOLUTION | 3.9428e-10 | 0 | 9.9008e-05/5.1867e-05 | 0.02946/0.015313 | 0.079302/0.028259 |
| 24_ieee_rts | Jabr | TIME_LIMIT_WITH_SOLUTION | 8.8696e-11 | 0 | 8.408e-09/6.68e-09 | 3.5817e-06/1.4483e-06 | 3.6235e-06/1.2222e-06 |
| 24_ieee_rts | Method M | TIME_LIMIT_WITH_SOLUTION | 8.8696e-11 | 0 | 0.000106/3.8304e-05 | 1.1739/0.32388 | 0.19788/0.06232 |
| 29_edin | Jabr | TIME_LIMIT_WITH_SOLUTION | 6.4882e-11 | 0 | 6.2805e-09/5.0504e-09 | 5.6393e-06/1.9888e-06 | 5.096e-05/1.4903e-05 |
| 29_edin | Method M | TIME_LIMIT_WITH_SOLUTION | 3.5023e-11 | 0 | 0.0075909/0.0018915 | 821.47/169.53 | 359.44/51.299 |
| 30_as | Jabr | TIME_LIMIT_WITH_SOLUTION | 8.0754e-12 | 0 | 1.3694e-08/8.956e-09 | 1.9381e-07/5.3612e-08 | 1.324e-06/4.7559e-07 |
| 30_as | Method M | TIME_LIMIT_WITH_SOLUTION | 7.4147e-12 | 0 | 0.010315/0.0018837 | 0.050328/0.012902 | 15.517/1.7136 |
| 30_fsr | Jabr | TIME_LIMIT_WITH_SOLUTION | 1.6298e-12 | 0 | 1.1268e-08/9.1535e-09 | 6.417e-08/2.3578e-08 | 8.5703e-07/3.4169e-07 |
| 30_fsr | Method M | TIME_LIMIT_WITH_SOLUTION | 1.6298e-12 | 0 | 0.015542/0.0039441 | 0.20249/0.067723 | 18.544/2.0938 |
| 30_ieee | Jabr | TIME_LIMIT_WITH_SOLUTION | 1.6871e-10 | 0 | 1.3419e-08/8.3038e-09 | 1.3789e-06/2.2415e-07 | 6.9011e-06/1.215e-06 |
| 30_ieee | Method M | TIME_LIMIT_WITH_SOLUTION | 1.6871e-10 | 0 | 0.002396/0.0013907 | 0.53402/0.17445 | 1.6744/0.38865 |
| 39_epri | Jabr | TIME_LIMIT_WITH_SOLUTION | 6.7369e-12 | 0 | 7.1143e-09/6.5196e-09 | 1.0597e-06/3.9961e-07 | 1.0559e-05/2.0707e-06 |
| 39_epri | Method M | TIME_LIMIT_WITH_SOLUTION | 6.7369e-12 | 0 | 0.027543/0.008938 | 4.3479/1.375 | 156.25/33.677 |

## Factual effort audit

Jabr time is the reproduced OA algorithm time. Method-M time is the sum of the immutable evidence lineage selected for that row, including diagnostic continuations; it is not a matched one-shot runtime and is not used for a speed claim.

| Case | Jabr iterations / nodes / algorithm s | M visits | M MISOCP nodes | M spatial nodes | M lineage s | Max audited M primal violation | Paper-row reproduction |
|---|---|---:|---:|---:|---:|---:|---|
| 3_lmbd | 1/NA/0.0795195 | 0 | 0 | 0 | 1.687813 | 7.4487e-07 | PASS_MATCHED_PAPER_INFEASIBLE |
| 4_gs | 2/4/0.0998437 | 1 | 1 | 0 | 1.081493 | 1.7098e-07 | PASS_MATCHED_PAPER_ROW |
| 5_pjm | 2/3/0.127037 | 8 | 10 | 0 | 47.62385 | 1.6457e-07 | PASS_MATCHED_PAPER_ROW |
| 6_c | 1/NA/0.102539 | 0 | 1 | 0 | 1.316729 | 4.0676e-11 | PASS_MATCHED_PAPER_INFEASIBLE |
| 6_ww | 3/15/0.210253 | 1 | 15 | 0 | 7.390583 | 2.5683e-08 | PASS_MATCHED_PAPER_ROW |
| 9_wscc | 2/3/0.131194 | 1 | 2 | 0 | 65.11425 | 2.6719e-07 | PARTIAL_PAPER_ROW_MISMATCH |
| 14_ieee | 2/13/0.262391 | 1 | 3 | 0 | 309.7305 | 9.0415e-06 | PARTIAL_PAPER_ROW_MISMATCH |
| 24_ieee_rts | 2/78/1.02994 | 1 | 1229 | 0 | 812.9746 | 3.3471e-07 | PASS_MATCHED_PAPER_ROW |
| 29_edin | 2/20/2.43958 | 11 | 1093 | 0 | 7398.209 | 1.2064e-07 | PARTIAL_PAPER_ROW_MISMATCH |
| 30_as | 2/14/0.724306 | 1 | 14 | 0 | 369.915 | 2.6171e-08 | PARTIAL_PAPER_ROW_MISMATCH |
| 30_fsr | 3/57/0.976187 | 5 | 172 | 382 | 2276.628 | 2.0574e-07 | PASS_MATCHED_PAPER_ROW |
| 30_ieee | 2/40/0.539953 | 2 | 125 | 0 | 690.9943 | 3.6158e-06 | PASS_MATCHED_PAPER_ROW |
| 39_epri | 2/16/0.80449 | 28 | 2573 | 0 | 9157.933 | 5.3669e-07 | PARTIAL_PAPER_ROW_MISMATCH |

## Evidence boundary

- Complete case scope: 13/13.
- Independently original-AC-verified feasible comparisons: 11/11.
- Matched global infeasibility cases: 2/2.
- Method-M global certificates at the frozen 0.001% threshold: 10/13; the other 3 rows remain PARTIAL.
- Same independently verified economic objective: 10/11 feasible rows.
- Strict Method-M economic improvements over this Jabr reproduction: 1; strictly worse: 0.
- Exact printed-paper row reproductions: 8/13; every mismatch is marked PARTIAL and the printed value remains visible.
- The paper's Section IV-B prose says 3_lmbd and 5_pjm are infeasible, but Tables III--V consistently show 3_lmbd and 6_c as infeasible and a feasible 5_pjm. The table/data interpretation is used, and the prose is recorded as an apparent internal typo.
- This no-PST experiment does not instantiate the strict Luo two-stage PST decomposition or transfer PST-specific CGLP/parametric-OBBT rows. Those claims remain PARTIAL by construction.
- No Jabr selector, published optimum, enumeration optimum, or unevaluated original-AC truth entered the Method-M master.

## Paper-usable non-overstated conclusion

On the complete 13-case public scope printed in Jabr Table V, the matched experiment obtains 11 independently original-AC-verified feasible comparisons and 2 matched global-infeasibility results. The no-PST Method-M extension supplies globally valid discrete/conic certificates within 0.001% on 10/13 cases, while the reproduced Jabr OAG remains a selected-configuration consistency metric rather than a global certificate. The two methods have the same verified objective on 10/11 feasible cases; on 29_edin, Method M returns a 30-generator-off incumbent matching the published rounded row and is about 0.056% cheaper than this independent Jabr reproduction, whose published-row mismatch remains PARTIAL. Conversely, Jabr's fixed-NLP states are consistently much closer to the independent AC states and its reproduced runtimes are far lower on its native device model. Therefore the defensible Method-M advantage is certificate strength and one better verified incumbent, not speed, relaxation-state fidelity, or superiority of the strict PST Luo decomposition on a no-PST benchmark. Every unresolved certificate and reproduction discrepancy remains explicitly PARTIAL.

JSON SHA-256: `dcb5dd5f5d3bd269cb753c07516f1cb04e215d8dcab56aa86f7ea9c130edabd2`
