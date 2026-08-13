# nesta_case30_as Jabr Table-V B&B core scaling v1

Status: **PASS_VALID_CORE_SCALING_CASE**
Shared cycle-SDP cuts: 47
Shared root time: 12.800619584013475 s

| Method | Cores | Status | Time (s) | Nodes | Gap (%) | Speedup* | Same selector | AC physical |
|---|---:|---|---:|---:|---:|---:|---|---|
| Method M MISOCP | 1 | PARTIAL_MISOCP_WITH_INCUMBENT | 1.82614 | 12.0 | 0.00309067 | 1x | True | True |
| Method M MISOCP | 4 | PARTIAL_MISOCP_WITH_INCUMBENT | 1.54349 | 48.0 | 0.00311888 | 1.183x | True | True |
| Method M MISOCP | 8 | PARTIAL_MISOCP_WITH_INCUMBENT | 1.37859 | 48.0 | 0.00311888 | 1.325x | True | True |
| Exact AC-MIQCP | 1 | TIME_LIMIT_WITH_SOLUTION | 60.0001 | 6564.0 | 41.4283 | 1x | True | True |
| Exact AC-MIQCP | 4 | TIME_LIMIT_WITH_SOLUTION | 60.0022 | 11416.0 | 1.76939 | 1x | True | True |
| Exact AC-MIQCP | 8 | TIME_LIMIT_WITH_SOLUTION | 60.0027 | 4735.0 | 1.39197 | 1x | False | True |

*Speedup is shown only for the same terminal-class comparison. Different selectors and partial terminations are retained, not repaired.
The common root/cut-generation time and independent AC audits are outside both B&B kernel timings.

JSON SHA-256: ea2d2c41d9b1df5967ceb88e9ac4d404f7588132c88d7ea669da5e3ddfdfb158
