# case30_ieee_exact_miqcp long-wall B&B core group v1

Status: **PASS_VALID_HARD_BNB_GROUP**
Case: `nesta_case30_ieee`; method: `EXACT_JOINT_AC_MIQCP_BNB_KERNEL`
Total group wall: 2821.11 s

| Cores | Status | Kernel time (s) | Nodes | Native gap (%) | Certified AC gap (%) | Lower bound | AC objective | AC physical | Same selector |
|---:|---|---:|---:|---:|---:|---:|---:|---|---|
| 1 | TIME_LIMIT_WITH_SOLUTION | 900 | 467250.0 | 0.702266 | 0.702266 | 203.04279645133767 | 204.47878217164003 | True | True |
| 4 | TIME_LIMIT_WITH_SOLUTION | 900.001 | 1427923.0 | 0.749988 | 0.749989 | 202.94521412442955 | 204.47878217164003 | True | True |
| 8 | TIME_LIMIT_WITH_SOLUTION | 900.003 | 1992699.0 | 0.523767 | 0.523767 | 203.40778920474995 | 204.47878217164003 | True | True |

Kernel timing excludes the shared Method-M root (when applicable) and all independent original-AC audits.
One run per treatment is factual evidence, not a statistical timing claim. Different selectors and adverse/nonmonotone scaling are retained.

JSON SHA-256: 0aaff21d9a3474a0f757e734e052fd7a8018448312322f3195b990ca9cf735be
