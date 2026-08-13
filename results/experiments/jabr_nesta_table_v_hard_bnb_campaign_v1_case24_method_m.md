# case24_method_m long-wall B&B core group v1

Status: **PASS_VALID_HARD_BNB_GROUP**
Case: `nesta_case24_ieee_rts`; method: `METHOD_M_JOINT_KOCUK_MISOCP_BNB_KERNEL`
Total group wall: 709.618 s

| Cores | Status | Kernel time (s) | Nodes | Native gap (%) | Certified AC gap (%) | Lower bound | AC objective | AC physical | Same selector |
|---:|---|---:|---:|---:|---:|---:|---:|---|---|
| 1 | PARTIAL_MISOCP_WITH_INCUMBENT | 176.556 | 1794.0 | 0.00429966 | 0.00501286 | 54938.25629194399 | 54941.01040856198 | True | True |
| 4 | PASS_OPTIMAL_MISOCP | 64.8124 | 2421.0 | 5.73245e-07 | 0.000628759 | 54938.25623442756 | 54938.601665596965 | True | False |
| 8 | PARTIAL_MISOCP_WITH_INCUMBENT | 98.0117 | 5175.0 | 0.00429974 | 0.00501295 | 54938.25624485574 | 54941.01040856198 | True | False |

Kernel timing excludes the shared Method-M root (when applicable) and all independent original-AC audits.
One run per treatment is factual evidence, not a statistical timing claim. Different selectors and adverse/nonmonotone scaling are retained.

JSON SHA-256: 7f38e14e7401d93ba89950978b1032b28b4b5909a0abbb2f0867cbc338a834aa
