# nesta_case24_ieee_rts Jabr Table-V B&B core scaling v1

Status: **PASS_VALID_CORE_SCALING_CASE**
Shared cycle-SDP cuts: 46
Shared root time: 9.744591500028037 s

| Method | Cores | Status | Time (s) | Nodes | Gap (%) | Speedup* | Same selector | AC physical |
|---|---:|---|---:|---:|---:|---:|---|---|
| Method M MISOCP | 1 | PARTIAL_MISOCP_WITH_INCUMBENT | 60.7682 | 705.0 | 0.00429988 | 1x | True | True |
| Method M MISOCP | 4 | PARTIAL_MISOCP_WITH_INCUMBENT | 60.5335 | 2184.0 | 0.00429976 | 1.004x | True | True |
| Method M MISOCP | 8 | PARTIAL_MISOCP_WITH_INCUMBENT | 60.5302 | 2881.0 | 0.00430013 | 1.004x | False | True |
| Exact AC-MIQCP | 1 | TIME_LIMIT_WITH_SOLUTION | 60.0001 | 14182.0 | 4.96159 | 1x | True | True |
| Exact AC-MIQCP | 4 | TIME_LIMIT_WITH_SOLUTION | 60.0006 | 47365.0 | 0.687443 | 1x | False | True |
| Exact AC-MIQCP | 8 | TIME_LIMIT_WITH_SOLUTION | 60.0043 | 53081.0 | 0.542274 | 0.9999x | False | True |

*Speedup is shown only for the same terminal-class comparison. Different selectors and partial terminations are retained, not repaired.
The common root/cut-generation time and independent AC audits are outside both B&B kernel timings.

JSON SHA-256: 2a76f6f8b3faeb692b96814bd882e045aa96d038f297f8d5958db4174dc1dea3
