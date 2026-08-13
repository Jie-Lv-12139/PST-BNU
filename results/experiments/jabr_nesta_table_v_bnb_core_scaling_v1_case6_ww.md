# nesta_case6_ww Jabr Table-V B&B core scaling v1

Status: **PASS_VALID_CORE_SCALING_CASE**
Shared cycle-SDP cuts: 12
Shared root time: 1.1345581249915995 s

| Method | Cores | Status | Time (s) | Nodes | Gap (%) | Speedup* | Same selector | AC physical |
|---|---:|---|---:|---:|---:|---:|---|---|
| Method M MISOCP | 1 | PASS_OPTIMAL_MISOCP | 0.185278 | 6.0 | 1.45511e-14 | 1x | True | True |
| Method M MISOCP | 4 | PASS_OPTIMAL_MISOCP | 0.176244 | 36.0 | 0 | 1.051x | True | True |
| Method M MISOCP | 8 | PASS_OPTIMAL_MISOCP | 0.175454 | 36.0 | 0 | 1.056x | True | True |
| Exact AC-MIQCP | 1 | OPTIMAL | 0.516603 | 677.0 | 0.00097225 | 1x | True | True |
| Exact AC-MIQCP | 4 | OPTIMAL | 0.374307 | 826.0 | 0.000162991 | 1.38x | True | True |
| Exact AC-MIQCP | 8 | OPTIMAL | 0.343906 | 2037.0 | 0.000493489 | 1.502x | True | True |

*Speedup is shown only for the same terminal-class comparison. Different selectors and partial terminations are retained, not repaired.
The common root/cut-generation time and independent AC audits are outside both B&B kernel timings.

JSON SHA-256: c7c29a61c2f11a43fe0c0d54c28199477f579ae1cb3d0c653fa464bfca80a1a2
