# case24_exact_miqcp long-wall B&B core group v1

Status: **PASS_VALID_HARD_BNB_GROUP**
Case: `nesta_case24_ieee_rts`; method: `EXACT_JOINT_AC_MIQCP_BNB_KERNEL`
Total group wall: 3060.97 s

| Cores | Status | Kernel time (s) | Nodes | Native gap (%) | Certified AC gap (%) | Lower bound | AC objective | AC physical | Same selector |
|---:|---|---:|---:|---:|---:|---:|---:|---|---|
| 1 | TIME_LIMIT_WITH_SOLUTION | 900 | 238572.0 | 1.46566 | 1.22187 | 54411.52270902269 | 55084.58346495949 | True | True |
| 4 | TIME_LIMIT_WITH_SOLUTION | 900.001 | 989592.0 | 0.180831 | 0.180831 | 54841.65985037763 | 54941.01040856198 | True | False |
| 8 | TIME_LIMIT_WITH_SOLUTION | 900.003 | 1171391.0 | 0.155729 | 0.154552 | 54856.09788984376 | 54941.01040856198 | True | False |

Kernel timing excludes the shared Method-M root (when applicable) and all independent original-AC audits.
One run per treatment is factual evidence, not a statistical timing claim. Different selectors and adverse/nonmonotone scaling are retained.

JSON SHA-256: 549d2482c1260b4eaa4a20b0d5f9fa5a0ac7a8bc21516e734ae21dabf18be35b
