# case29_method_m long-wall B&B core group v1

Status: **PASS_VALID_HARD_BNB_GROUP**
Case: `nesta_case29_edin`; method: `METHOD_M_JOINT_KOCUK_MISOCP_BNB_KERNEL`
Total group wall: 2855.64 s

| Cores | Status | Kernel time (s) | Nodes | Native gap (%) | Certified AC gap (%) | Lower bound | AC objective | AC physical | Same selector |
|---:|---|---:|---:|---:|---:|---:|---:|---|---|
| 1 | PARTIAL_MISOCP_BOUND_ONLY | 901.259 | 518.0 | -- | -- | 29881.315020880284 | None | None | True |
| 4 | PARTIAL_MISOCP_NUMERICAL_VIOLATION | 901.232 | 1927.0 | 9.61859 | -- | None | 33078.15397144603 | True | False |
| 8 | PARTIAL_MISOCP_BOUND_ONLY | 901.249 | 2602.0 | -- | -- | 29881.31521169051 | None | None | True |

Kernel timing excludes the shared Method-M root (when applicable) and all independent original-AC audits.
One run per treatment is factual evidence, not a statistical timing claim. Different selectors and adverse/nonmonotone scaling are retained.

JSON SHA-256: 7b188a3083786396a97dae19d7708d562c902d97847461a4ac7f806c8f033296
