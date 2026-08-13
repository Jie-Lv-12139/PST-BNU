# case30_fsr_exact_miqcp long-wall B&B core group v1

Status: **PASS_VALID_HARD_BNB_GROUP**
Case: `nesta_case30_fsr`; method: `EXACT_JOINT_AC_MIQCP_BNB_KERNEL`
Total group wall: 2820.62 s

| Cores | Status | Kernel time (s) | Nodes | Native gap (%) | Certified AC gap (%) | Lower bound | AC objective | AC physical | Same selector |
|---:|---|---:|---:|---:|---:|---:|---:|---|---|
| 1 | TIME_LIMIT_WITH_SOLUTION | 900 | 176222.0 | 1.22805 | 1.22805 | 567.214617020979 | 574.2668730285393 | True | True |
| 4 | TIME_LIMIT_WITH_SOLUTION | 900.001 | 537556.0 | 0.818852 | 0.818853 | 569.5644731988298 | 574.2668730285393 | True | True |
| 8 | TIME_LIMIT_WITH_SOLUTION | 900.005 | 874915.0 | 0.503402 | 0.503402 | 571.3760025020972 | 574.2668730285393 | True | True |

Kernel timing excludes the shared Method-M root (when applicable) and all independent original-AC audits.
One run per treatment is factual evidence, not a statistical timing claim. Different selectors and adverse/nonmonotone scaling are retained.

JSON SHA-256: a1c1aad21c878c40aecd0ccccd5a6b19be22f5e1059afc3a60766e6dc6240977
