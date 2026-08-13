# nesta_case5_pjm Jabr Table-V B&B core scaling v1

Status: **PASS_VALID_CORE_SCALING_CASE**
Shared cycle-SDP cuts: 16
Shared root time: 1.5593206660123542 s

| Method | Cores | Status | Time (s) | Nodes | Gap (%) | Speedup* | Same selector | AC physical |
|---|---:|---|---:|---:|---:|---:|---|---|
| Method M MISOCP | 1 | PASS_OPTIMAL_MISOCP | 0.058197 | 1.0 | 0 | 1x | True | True |
| Method M MISOCP | 4 | PASS_OPTIMAL_MISOCP | 0.0596183 | 1.0 | 0 | 0.9762x | True | True |
| Method M MISOCP | 8 | PASS_OPTIMAL_MISOCP | 0.0724208 | 1.0 | 0 | 0.8036x | True | True |
| Exact AC-MIQCP | 1 | OPTIMAL | 8.61549 | 36519.0 | 0.000993974 | 1x | True | True |
| Exact AC-MIQCP | 4 | OPTIMAL | 5.84973 | 92725.0 | 0.000592983 | 1.473x | True | True |
| Exact AC-MIQCP | 8 | OPTIMAL | 2.33755 | 32866.0 | 3.32147e-05 | 3.686x | True | True |

*Speedup is shown only for the same terminal-class comparison. Different selectors and partial terminations are retained, not repaired.
The common root/cut-generation time and independent AC audits are outside both B&B kernel timings.

JSON SHA-256: 023b51e8a13fdc9bc28695255ea46acccacbd7c84f749abb415a00745defed40
