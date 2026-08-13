# nesta_case6_c Jabr Table-V B&B core scaling v1

Status: **PASS_VALID_CORE_SCALING_CASE**
Shared cycle-SDP cuts: 4
Shared root time: 0.5622127499955241 s

| Method | Cores | Status | Time (s) | Nodes | Gap (%) | Speedup* | Same selector | AC physical |
|---|---:|---|---:|---:|---:|---:|---|---|
| Method M MISOCP | 1 | PASS_MISOCP_INFEASIBLE | 0.0541798 | 1.0 | inf | 1x | True | None |
| Method M MISOCP | 4 | PASS_MISOCP_INFEASIBLE | 0.0547494 | 1.0 | inf | 0.9896x | True | None |
| Method M MISOCP | 8 | PASS_MISOCP_INFEASIBLE | 0.0560771 | 1.0 | inf | 0.9662x | True | None |
| Exact AC-MIQCP | 1 | INFEASIBLE | 0.171493 | 74.0 | inf | 1x | True | None |
| Exact AC-MIQCP | 4 | INFEASIBLE | 0.0736299 | 1.0 | inf | 2.329x | True | None |
| Exact AC-MIQCP | 8 | INFEASIBLE | 0.107624 | 14.0 | inf | 1.593x | True | None |

*Speedup is shown only for the same terminal-class comparison. Different selectors and partial terminations are retained, not repaired.
The common root/cut-generation time and independent AC audits are outside both B&B kernel timings.

JSON SHA-256: 97a040734d718d968f69c906f25b24420e56affa8be37acc8f97a007c4c69691
