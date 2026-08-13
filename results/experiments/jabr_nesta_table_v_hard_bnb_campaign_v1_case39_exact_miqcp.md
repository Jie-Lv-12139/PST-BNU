# case39_exact_miqcp long-wall B&B core group v1

Status: **PASS_VALID_HARD_BNB_GROUP**
Case: `nesta_case39_epri`; method: `EXACT_JOINT_AC_MIQCP_BNB_KERNEL`
Total group wall: 2820.08 s

| Cores | Status | Kernel time (s) | Nodes | Native gap (%) | Certified AC gap (%) | Lower bound | AC objective | AC physical | Same selector |
|---:|---|---:|---:|---:|---:|---:|---:|---|---|
| 1 | TIME_LIMIT_WITH_SOLUTION | 900 | 42978.0 | 0.410313 | 0.410313 | 96102.78390800087 | 96498.7303712158 | True | True |
| 4 | TIME_LIMIT_WITH_SOLUTION | 900.001 | 123010.0 | 0.224397 | 0.224397 | 96282.19031884421 | 96498.7303712158 | True | True |
| 8 | TIME_LIMIT_WITH_SOLUTION | 900.007 | 155253.0 | 0.225778 | 0.225778 | 96280.85770048136 | 96498.7303712158 | True | True |

Kernel timing excludes the shared Method-M root (when applicable) and all independent original-AC audits.
One run per treatment is factual evidence, not a statistical timing claim. Different selectors and adverse/nonmonotone scaling are retained.

JSON SHA-256: b029fbae07b7f15d1390f3490a08e18573d9eb354cb57a4cd354a51468a767a3
