# nesta_case29_edin Jabr Table-V B&B core scaling v1

Status: **PASS_VALID_CORE_SCALING_CASE**
Shared cycle-SDP cuts: 332
Shared root time: 30.511124791984912 s

| Method | Cores | Status | Time (s) | Nodes | Gap (%) | Speedup* | Same selector | AC physical |
|---|---:|---|---:|---:|---:|---:|---|---|
| Method M MISOCP | 1 | PARTIAL_MISOCP_BOUND_ONLY | 61.333 | 31.0 | inf | 1x | True | None |
| Method M MISOCP | 4 | PARTIAL_MISOCP_BOUND_ONLY | 61.2743 | 257.0 | inf | 1.001x | True | None |
| Method M MISOCP | 8 | PARTIAL_MISOCP_BOUND_ONLY | 61.2423 | 302.0 | inf | 1.001x | True | None |
| Exact AC-MIQCP | 1 | TIME_LIMIT_WITH_SOLUTION | 60.0004 | 4591.0 | 0.996417 | 1x | True | True |
| Exact AC-MIQCP | 4 | TIME_LIMIT_WITH_SOLUTION | 60.0037 | 9222.0 | 1.35456 | 0.9999x | False | True |
| Exact AC-MIQCP | 8 | TIME_LIMIT_WITH_SOLUTION | 60.0024 | 6094.0 | 0.278079 | 1x | False | True |

*Speedup is shown only for the same terminal-class comparison. Different selectors and partial terminations are retained, not repaired.
The common root/cut-generation time and independent AC audits are outside both B&B kernel timings.

JSON SHA-256: 70059fc70498646fa1d4d004cae5ccc8d81cb60ab52dffa154108b133c5086d9
