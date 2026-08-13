# nesta_case9_wscc Jabr Table-V B&B core scaling v1

Status: **PASS_VALID_CORE_SCALING_CASE**
Shared cycle-SDP cuts: 2
Shared root time: 0.9044204160163645 s

| Method | Cores | Status | Time (s) | Nodes | Gap (%) | Speedup* | Same selector | AC physical |
|---|---:|---|---:|---:|---:|---:|---|---|
| Method M MISOCP | 1 | PASS_OPTIMAL_MISOCP | 0.156594 | 3.0 | 2.7669e-09 | 1x | True | True |
| Method M MISOCP | 4 | PASS_OPTIMAL_MISOCP | 0.150311 | 13.0 | 2.8125e-07 | 1.042x | False | True |
| Method M MISOCP | 8 | PASS_OPTIMAL_MISOCP | 0.154177 | 13.0 | 2.8125e-07 | 1.016x | False | True |
| Exact AC-MIQCP | 1 | TIME_LIMIT_WITH_SOLUTION | 60.0002 | 129075.0 | 0.00140893 | 1x | True | True |
| Exact AC-MIQCP | 4 | TIME_LIMIT_WITH_SOLUTION | 60.0004 | 226646.0 | 0.0356781 | 1x | True | True |
| Exact AC-MIQCP | 8 | TIME_LIMIT_WITH_SOLUTION | 60.001 | 445940.0 | 0.0267506 | 1x | False | True |

*Speedup is shown only for the same terminal-class comparison. Different selectors and partial terminations are retained, not repaired.
The common root/cut-generation time and independent AC audits are outside both B&B kernel timings.

JSON SHA-256: cdd772d5963105ae36f9041d6d34983d7529fc5cdadbc83bcd9c0d8af95c530c
