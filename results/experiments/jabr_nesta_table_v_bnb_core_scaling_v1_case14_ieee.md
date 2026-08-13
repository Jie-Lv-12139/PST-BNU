# nesta_case14_ieee Jabr Table-V B&B core scaling v1

Status: **PASS_VALID_CORE_SCALING_CASE**
Shared cycle-SDP cuts: 22
Shared root time: 3.437023416016018 s

| Method | Cores | Status | Time (s) | Nodes | Gap (%) | Speedup* | Same selector | AC physical |
|---|---:|---|---:|---:|---:|---:|---|---|
| Method M MISOCP | 1 | PASS_OPTIMAL_MISOCP | 0.332787 | 4.0 | 2.36417e-08 | 1x | True | True |
| Method M MISOCP | 4 | PARTIAL_MISOCP_WITH_INCUMBENT | 0.366356 | 14.0 | 0.00560694 | -- | False | True |
| Method M MISOCP | 8 | PARTIAL_MISOCP_WITH_INCUMBENT | 0.360746 | 14.0 | 0.00560694 | -- | False | True |
| Exact AC-MIQCP | 1 | TIME_LIMIT_WITH_SOLUTION | 60.0001 | 98227.0 | 2.61006 | 1x | True | True |
| Exact AC-MIQCP | 4 | TIME_LIMIT_WITH_SOLUTION | 60.0006 | 331215.0 | 0.0517518 | 1x | False | True |
| Exact AC-MIQCP | 8 | TIME_LIMIT_WITH_SOLUTION | 60.002 | 379215.0 | 0.0452916 | 1x | False | True |

*Speedup is shown only for the same terminal-class comparison. Different selectors and partial terminations are retained, not repaired.
The common root/cut-generation time and independent AC audits are outside both B&B kernel timings.

JSON SHA-256: c9eee3209a3754b03c39dbb7594f73dad9c2d8ebe311f47e711e29b0e112dafc
