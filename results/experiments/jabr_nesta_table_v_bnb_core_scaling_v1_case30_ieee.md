# nesta_case30_ieee Jabr Table-V B&B core scaling v1

Status: **PASS_VALID_CORE_SCALING_CASE**
Shared cycle-SDP cuts: 81
Shared root time: 10.157846582995262 s

| Method | Cores | Status | Time (s) | Nodes | Gap (%) | Speedup* | Same selector | AC physical |
|---|---:|---|---:|---:|---:|---:|---|---|
| Method M MISOCP | 1 | PASS_OPTIMAL_MISOCP | 0.651518 | 10.0 | 1.47405e-06 | 1x | True | True |
| Method M MISOCP | 4 | PARTIAL_MISOCP_WITH_INCUMBENT | 2.01854 | 151.0 | 0.029641 | -- | False | True |
| Method M MISOCP | 8 | PARTIAL_MISOCP_WITH_INCUMBENT | 1.63754 | 149.0 | 0.0230371 | -- | False | True |
| Exact AC-MIQCP | 1 | TIME_LIMIT_WITH_SOLUTION | 60.0002 | 19266.0 | 1.13267 | 1x | True | True |
| Exact AC-MIQCP | 4 | TIME_LIMIT_WITH_SOLUTION | 60.001 | 45124.0 | 1.28712 | 1x | True | True |
| Exact AC-MIQCP | 8 | TIME_LIMIT_WITH_SOLUTION | 60.0054 | 72852.0 | 1.00069 | 0.9999x | True | True |

*Speedup is shown only for the same terminal-class comparison. Different selectors and partial terminations are retained, not repaired.
The common root/cut-generation time and independent AC audits are outside both B&B kernel timings.

JSON SHA-256: 9adfe4f21f7f71b62d8fc7969a22857e408a7d00053f9f7bee4e7891edee9adb
