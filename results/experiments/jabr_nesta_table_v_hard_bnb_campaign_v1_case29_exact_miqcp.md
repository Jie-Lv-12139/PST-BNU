# case29_exact_miqcp long-wall B&B core group v1

Status: **PASS_VALID_HARD_BNB_GROUP**
Case: `nesta_case29_edin`; method: `EXACT_JOINT_AC_MIQCP_BNB_KERNEL`
Total group wall: 2940.35 s

| Cores | Status | Kernel time (s) | Nodes | Native gap (%) | Certified AC gap (%) | Lower bound | AC objective | AC physical | Same selector |
|---:|---|---:|---:|---:|---:|---:|---:|---|---|
| 1 | TIME_LIMIT_WITH_SOLUTION | 900.001 | 102898.0 | 0.342953 | 0.342953 | 29795.535399926157 | 29898.071798503548 | True | True |
| 4 | TIME_LIMIT_WITH_SOLUTION | 900.005 | 311436.0 | 0.182254 | 0.182254 | 29843.942211581365 | 29898.433265814136 | True | False |
| 8 | TIME_LIMIT_WITH_SOLUTION | 900.006 | 629013.0 | 0.264901 | 0.264901 | 29818.871491560425 | 29898.071798503548 | True | True |

Kernel timing excludes the shared Method-M root (when applicable) and all independent original-AC audits.
One run per treatment is factual evidence, not a statistical timing claim. Different selectors and adverse/nonmonotone scaling are retained.

JSON SHA-256: dfe728f5e1d15bded6d51d347d05dff8137447afd69e16e7f5e5f5aa60b4302e
