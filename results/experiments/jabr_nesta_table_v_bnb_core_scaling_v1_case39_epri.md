# nesta_case39_epri Jabr Table-V B&B core scaling v1

Status: **PASS_VALID_CORE_SCALING_CASE**
Shared cycle-SDP cuts: 45
Shared root time: 14.796455207979307 s

| Method | Cores | Status | Time (s) | Nodes | Gap (%) | Speedup* | Same selector | AC physical |
|---|---:|---|---:|---:|---:|---:|---|---|
| Method M MISOCP | 1 | PASS_OPTIMAL_MISOCP | 46.1194 | 339.0 | 0.000683952 | 1x | True | True |
| Method M MISOCP | 4 | PASS_OPTIMAL_MISOCP | 5.70428 | 171.0 | 0 | 8.085x | False | True |
| Method M MISOCP | 8 | PASS_OPTIMAL_MISOCP | 12.8901 | 454.0 | 0.000786886 | 3.578x | False | True |
| Exact AC-MIQCP | 1 | TIME_LIMIT_WITH_SOLUTION | 60.0064 | 2440.0 | 0.761788 | 1x | True | True |
| Exact AC-MIQCP | 4 | TIME_LIMIT_WITH_SOLUTION | 60.0013 | 3206.0 | 0.488978 | 1x | True | True |
| Exact AC-MIQCP | 8 | TIME_LIMIT_WITH_SOLUTION | 60.0061 | 2108.0 | 0.716853 | 1x | False | True |

*Speedup is shown only for the same terminal-class comparison. Different selectors and partial terminations are retained, not repaired.
The common root/cut-generation time and independent AC audits are outside both B&B kernel timings.

JSON SHA-256: edbaba8c33f6fdc6295ca6160636f2fd9b17332aae909388fafd07064878735c
