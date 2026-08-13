# nesta_case30_fsr Jabr Table-V B&B core scaling v1

Status: **PASS_VALID_CORE_SCALING_CASE**
Shared cycle-SDP cuts: 81
Shared root time: 13.895392834005179 s

| Method | Cores | Status | Time (s) | Nodes | Gap (%) | Speedup* | Same selector | AC physical |
|---|---:|---|---:|---:|---:|---:|---|---|
| Method M MISOCP | 1 | PARTIAL_MISOCP_WITH_INCUMBENT | 1.03144 | 17.0 | 0.00229638 | 1x | True | True |
| Method M MISOCP | 4 | PARTIAL_MISOCP_WITH_INCUMBENT | 1.05063 | 135.0 | 0.00229635 | 0.9817x | True | True |
| Method M MISOCP | 8 | PARTIAL_MISOCP_WITH_INCUMBENT | 1.11191 | 133.0 | 0.00229695 | 0.9276x | True | True |
| Exact AC-MIQCP | 1 | TIME_LIMIT_WITH_SOLUTION | 60.0002 | 3873.0 | 1.94478 | 1x | True | True |
| Exact AC-MIQCP | 4 | TIME_LIMIT_WITH_SOLUTION | 60.0011 | 8701.0 | 1.2578 | 1x | True | True |
| Exact AC-MIQCP | 8 | TIME_LIMIT_WITH_SOLUTION | 60.0018 | 4143.0 | 1.03529 | 1x | True | True |

*Speedup is shown only for the same terminal-class comparison. Different selectors and partial terminations are retained, not repaired.
The common root/cut-generation time and independent AC audits are outside both B&B kernel timings.

JSON SHA-256: 2cf58b212e5bc44ff99ac4117ed8fc1a53d36cf03c3cbe2df65eed90e31fb1e1
