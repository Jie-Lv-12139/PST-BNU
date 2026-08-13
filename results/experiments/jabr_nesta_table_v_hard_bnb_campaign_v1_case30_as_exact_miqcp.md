# case30_as_exact_miqcp long-wall B&B core group v1

Status: **PASS_VALID_HARD_BNB_GROUP**
Case: `nesta_case30_as`; method: `EXACT_JOINT_AC_MIQCP_BNB_KERNEL`
Total group wall: 2820.64 s

| Cores | Status | Kernel time (s) | Nodes | Native gap (%) | Certified AC gap (%) | Lower bound | AC objective | AC physical | Same selector |
|---:|---|---:|---:|---:|---:|---:|---:|---|---|
| 1 | TIME_LIMIT_WITH_SOLUTION | 900 | 198582.0 | 31.1578 | 31.1578 | 552.8402546622227 | 803.054345285874 | True | True |
| 4 | TIME_LIMIT_WITH_SOLUTION | 900.002 | 470260.0 | 1.24254 | 1.24254 | 793.0760945302488 | 803.054345285874 | True | True |
| 8 | TIME_LIMIT_WITH_SOLUTION | 900.002 | 675667.0 | 0.611608 | 0.611608 | 798.1428007793065 | 803.054345285874 | True | True |

Kernel timing excludes the shared Method-M root (when applicable) and all independent original-AC audits.
One run per treatment is factual evidence, not a statistical timing claim. Different selectors and adverse/nonmonotone scaling are retained.

JSON SHA-256: 53a02e2f00a763a34136496b3933c6e51329bd03036e532381a75586af4900b0
