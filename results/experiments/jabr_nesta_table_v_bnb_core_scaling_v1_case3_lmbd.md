# nesta_case3_lmbd Jabr Table-V B&B core scaling v1

Status: **PASS_VALID_CORE_SCALING_CASE**
Shared cycle-SDP cuts: 8
Shared root time: 1.096249959024135 s

| Method | Cores | Status | Time (s) | Nodes | Gap (%) | Speedup* | Same selector | AC physical |
|---|---:|---|---:|---:|---:|---:|---|---|
| Method M MISOCP | 1 | PASS_MISOCP_INFEASIBLE | 0.0448291 | 0.0 | inf | 1x | True | None |
| Method M MISOCP | 4 | PASS_MISOCP_INFEASIBLE | 0.0533502 | 0.0 | inf | 0.8403x | True | None |
| Method M MISOCP | 8 | PASS_MISOCP_INFEASIBLE | 0.0415442 | 0.0 | inf | 1.079x | True | None |
| Exact AC-MIQCP | 1 | INFEASIBLE | 0.000247955 | 0.0 | inf | 1x | True | None |
| Exact AC-MIQCP | 4 | INFEASIBLE | 0.000187874 | 0.0 | inf | 1.32x | True | None |
| Exact AC-MIQCP | 8 | INFEASIBLE | 0.000177145 | 0.0 | inf | 1.4x | True | None |

*Speedup is shown only for the same terminal-class comparison. Different selectors and partial terminations are retained, not repaired.
The common root/cut-generation time and independent AC audits are outside both B&B kernel timings.

JSON SHA-256: 6863ba4e723fc0377a3437621eae963ee246f0dc2453705e08d72179fad5f42d
