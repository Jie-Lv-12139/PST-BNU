# Jabr Table-V scope: Jabr OA vs Method-M MISOCP vs exact AC-MIQCP

## Material Passport

- Origin Skill: experiment-agent
- Origin Mode: validate
- Origin Date: 2026-08-13T06:21:48.012006+00:00
- Verification Status: ANALYZED
- Version Label: jabr_table_v_three_method_v1

Status: **PARTIAL_COMPLETE_SCOPE_WITH_EXPLICIT_OPEN_CERTIFICATES_AND_TIMING_ANOMALIES**

## Compact comparison

| Case | Jabr AC obj. | Method-M AC obj. | MIQCP AC obj. | M gap (%) | MIQCP gap (%) | MIQCP-M econ. (%) |
|---|---:|---:|---:|---:|---:|---:|
| 3_lmbd | -- | -- | -- | -- | -- | -- |
| 4_gs | 111.942136 | 111.942136 | 111.942136 | 0.000670 | 0.000178 | 0.000000 |
| 5_pjm | 17494.970631 | 17494.970631 | 17494.970631 | 0.000011 | 0.000991 | 0.000000 |
| 6_c | -- | -- | -- | -- | -- | -- |
| 6_ww | 3125.529962 | 3125.529962 | 3125.529962 | 0.000001 | 0.000964 | 0.000000 |
| 9_wscc | 5295.105262 | 5295.105262 | 5295.105262 | 0.000024 | 0.001000 | 0.000000 |
| 14_ieee | 243.993217 | 243.993217 | 244.006983 | 0.000002 | 1.883132 | 0.005642 |
| 24_ieee_rts | 54938.601666 | 54938.601666 | 55047.311398 | 0.000629 | 0.990049 | 0.197875 |
| 29_edin | 29914.829463 | 29898.071799 | 29898.071799 | 0.054022 | 0.289733 | 0.000000 |
| 30_as | 803.054345 | 803.054345 | 803.054345 | 0.000071 | 32.110750 | 0.000000 |
| 30_fsr | 574.266873 | 574.266873 | -- | 0.001002 | -- | -- |
| 30_ieee | 204.478782 | 204.478782 | 204.478782 | 0.000065 | 1.013795 | 0.000000 |
| 39_epri | 96498.730371 | 96498.730371 | 96498.730371 | 0.011673 | 0.718831 | 0.000000 |

Positive MIQCP-M economic difference means MIQCP is more expensive. The MIQCP gap uses the fresh independent AC objective as the upper bound and the MIQCP global bound as the lower bound.

## Full factual table

| Case | Method | AC objective | Certified gap (%) | GO/CC/LC | Nodes/visits | Time (s) | Status |
|---|---|---:|---:|---:|---:|---:|---|
| 3_lmbd | Jabr MISOCP-NLP OA | -- | -- | NA | -- | 0.080 | PARTIAL no global certificate |
| 3_lmbd | Method M (MISOCP) | -- | -- | NA | 0/0 | 1.688 | PASS_GLOBAL_INFEASIBLE |
| 3_lmbd | Exact joint AC-MIQCP | -- | -- | NA | 0 | 0.000 | PASS_GLOBAL_INFEASIBLE |
| 4_gs | Jabr MISOCP-NLP OA | 111.942136 | -- | 1/1/0 | 4 | 0.100 | PARTIAL no global certificate |
| 4_gs | Method M (MISOCP) | 111.942136 | 0.000670 | 1/1/0 | 1/1 | 1.081 | PASS_GLOBAL_GAP_TOLERANCE |
| 4_gs | Exact joint AC-MIQCP | 111.942136 | 0.000178 | 1/1/0 | 351 | 0.116 | PASS_GLOBAL_GAP_TOLERANCE_WITH_INDEPENDENT_AC |
| 5_pjm | Jabr MISOCP-NLP OA | 17494.970631 | -- | 0/1/0 | 3 | 0.127 | PARTIAL no global certificate |
| 5_pjm | Method M (MISOCP) | 17494.970631 | 0.000011 | 0/1/0 | 10/8 | 47.624 | PASS_GLOBAL_GAP_TOLERANCE |
| 5_pjm | Exact joint AC-MIQCP | 17494.970631 | 0.000991 | 0/1/0 | 37,137 | 8.917 | PASS_GLOBAL_GAP_TOLERANCE_WITH_INDEPENDENT_AC |
| 6_c | Jabr MISOCP-NLP OA | -- | -- | NA | -- | 0.103 | PARTIAL no global certificate |
| 6_c | Method M (MISOCP) | -- | -- | NA | 1/0 | 1.317 | PASS_GLOBAL_INFEASIBLE |
| 6_c | Exact joint AC-MIQCP | -- | -- | NA | 74 | 0.175 | PASS_GLOBAL_INFEASIBLE |
| 6_ww | Jabr MISOCP-NLP OA | 3125.529962 | -- | 0/0/0 | 15 | 0.210 | PARTIAL no global certificate |
| 6_ww | Method M (MISOCP) | 3125.529962 | 0.000001 | 0/0/0 | 15/1 | 7.391 | PASS_GLOBAL_GAP_TOLERANCE |
| 6_ww | Exact joint AC-MIQCP | 3125.529962 | 0.000964 | 0/0/0 | 677 | 0.538 | PASS_GLOBAL_GAP_TOLERANCE_WITH_INDEPENDENT_AC |
| 9_wscc | Jabr MISOCP-NLP OA | 5295.105262 | -- | 0/1/0 | 3 | 0.131 | PARTIAL no global certificate |
| 9_wscc | Method M (MISOCP) | 5295.105262 | 0.000024 | 0/1/0 | 2/1 | 65.114 | PASS_GLOBAL_GAP_TOLERANCE |
| 9_wscc | Exact joint AC-MIQCP | 5295.105262 | 0.001000 | 0/1/0 | 121,640 | 52.489 | PASS_GLOBAL_GAP_TOLERANCE_WITH_INDEPENDENT_AC |
| 14_ieee | Jabr MISOCP-NLP OA | 243.993217 | -- | 0/2/0 | 13 | 0.262 | PARTIAL no global certificate |
| 14_ieee | Method M (MISOCP) | 243.993217 | 0.000002 | 0/2/0 | 3/1 | 309.731 | PASS_GLOBAL_GAP_TOLERANCE |
| 14_ieee | Exact joint AC-MIQCP | 244.006983 | 1.883132 | 0/1/0 | 304,975 | 180.000 | PARTIAL_TIME_LIMITED_WITH_INDEPENDENT_AC |
| 24_ieee_rts | Jabr MISOCP-NLP OA | 54938.601666 | -- | 11/2/0 | 78 | 1.030 | PARTIAL no global certificate |
| 24_ieee_rts | Method M (MISOCP) | 54938.601666 | 0.000629 | 11/2/0 | 1,229/1 | 812.975 | PASS_GLOBAL_GAP_TOLERANCE |
| 24_ieee_rts | Exact joint AC-MIQCP | 55047.311398 | 0.990049 | 10/2/0 | 395,864 | 1800.001 | PARTIAL_AC_FEASIBLE_BUT_MIQCP_STATE_NOT_FIXED_CONFIGURATION_OPTIMAL |
| 29_edin | Jabr MISOCP-NLP OA | 29914.829463 | -- | 28/0/0 | 20 | 2.440 | PARTIAL no global certificate |
| 29_edin | Method M (MISOCP) | 29898.071799 | 0.054022 | 30/0/0 | 1,093/11 | 7398.209 | PARTIAL_OPEN_INTERVAL |
| 29_edin | Exact joint AC-MIQCP | 29898.071799 | 0.289733 | 30/0/0 | 183,937 | 1800.000 | PARTIAL_TIME_LIMITED_WITH_INDEPENDENT_AC |
| 30_as | Jabr MISOCP-NLP OA | 803.054345 | -- | 0/2/0 | 14 | 0.724 | PARTIAL no global certificate |
| 30_as | Method M (MISOCP) | 803.054345 | 0.000071 | 0/1/0 | 14/1 | 369.915 | PASS_GLOBAL_GAP_TOLERANCE |
| 30_as | Exact joint AC-MIQCP | 803.054345 | 32.110750 | 0/1/0 | 134,427 | 600.000 | PARTIAL_TIME_LIMITED_WITH_INDEPENDENT_AC |
| 30_fsr | Jabr MISOCP-NLP OA | 574.266873 | -- | 0/4/0 | 57 | 0.976 | PARTIAL no global certificate |
| 30_fsr | Method M (MISOCP) | 574.266873 | 0.001002 | 0/4/0 | 172/5 | 2276.628 | PARTIAL_OPEN_INTERVAL |
| 30_fsr | Exact joint AC-MIQCP | -- | -- | NA | 1 | 899.173 | PARTIAL_TIME_LIMIT_NO_INCUMBENT |
| 30_ieee | Jabr MISOCP-NLP OA | 204.478782 | -- | 0/4/0 | 40 | 0.540 | PARTIAL no global certificate |
| 30_ieee | Method M (MISOCP) | 204.478782 | 0.000065 | 0/4/0 | 125/2 | 690.994 | PASS_GLOBAL_GAP_TOLERANCE |
| 30_ieee | Exact joint AC-MIQCP | 204.478782 | 1.013795 | 0/4/0 | 30,105 | 996.879 | PARTIAL_TIME_LIMITED_WITH_INDEPENDENT_AC |
| 39_epri | Jabr MISOCP-NLP OA | 96498.730371 | -- | 0/4/1 | 16 | 0.804 | PARTIAL no global certificate |
| 39_epri | Method M (MISOCP) | 96498.730371 | 0.011673 | 0/4/1 | 2,573/28 | 9157.933 | PARTIAL_OPEN_INTERVAL |
| 39_epri | Exact joint AC-MIQCP | 96498.730371 | 0.718831 | 0/4/1 | 2,663 | 971.999 | PARTIAL_TIME_LIMITED_WITH_INDEPENDENT_AC |

GO/CC/LC = generators off / capacitors connected / inductors connected. Jabr time is its OA algorithm time; Method-M time is accumulated frozen lineage wall time; MIQCP time is solver-reported runtime. These are not a controlled speed benchmark.

## Result

- Method M supplies 10/13 global certificates; exact AC-MIQCP supplies 6/13 at the preregistered budgets.
- Across 11 feasible cases, Method M has 11 independently AC-verified incumbents and MIQCP has 10. Their AC objectives agree within 1e-8 relative on 8 cases; Method M is strictly better on 2 cases and MIQCP on 0.
- Method M has the tighter available certificate on 10 rows; MIQCP is tighter on 1 row. Both prove the same two cases globally infeasible.
- Jabr OA is much faster in its reproduced native workflow, but its OAG is a selected-configuration metric rather than a global discrete certificate; no global-speed claim is made.

## PARTIAL and anomaly boundary

- case24_ieee_rts: the MIQCP selector is independently original-AC feasible, but the raw MIQCP state objective does not match the reoptimized fixed-configuration objective; the row is PARTIAL and cross-method economics use the independent AC objective.
- case30_fsr: MIQCP reached solver status 9 without an incumbent; objective, AC residual, state errors, and MIQCP gap are PARTIAL/unavailable.
- Solver-reported MIQCP time exceeded the preregistered limit beyond tolerance on: nesta_case30_fsr, nesta_case30_ieee, nesta_case39_epri. Independent AC did so on: nesta_case30_ieee, nesta_case39_epri. Frozen outputs were neither rerun nor replaced.
- Matrix wall time is 5930.561 s; because some solver-reported runtimes exceed matrix wall time when summed, runtime provenance is internally anomalous and timing is descriptive only.

## Paper-usable conclusion

On the 13 public no-PST cases in the scope of Jabr Table V, the exact joint AC-MIQCP comparator reached the preregistered global gap tolerance or proved global infeasibility on 6 cases, whereas the Method-M MISOCP extension supplied 10 global certificates. Across the 11 AC-feasible cases, Method M produced an independently verified incumbent in all 11 and exact AC-MIQCP in 10; their verified objectives coincide on 8, Method M is about 0.00564% and 0.1979% cheaper on case14_ieee and case24_ieee_rts respectively, and MIQCP returned no incumbent on case30_fsr. Jabr's reproduced MISOCP-NLP OA is much faster on its native device model, but its OAG is not a global discrete certificate. Thus the supported Method-M advantage is certificate coverage and incumbent robustness, not speed; time-limited rows, the case24 MIQCP state mismatch, and solver-time overruns remain explicitly PARTIAL.

JSON SHA-256: 10601878749a95106dc2fc3657d58784dd6cd2ca56e829127795bd8b9edb02ea
