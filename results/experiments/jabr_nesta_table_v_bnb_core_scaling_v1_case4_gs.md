# nesta_case4_gs Jabr Table-V B&B core scaling v1

Status: **PASS_VALID_CORE_SCALING_CASE**
Shared cycle-SDP cuts: 2
Shared root time: 0.34349583301809616 s

| Method | Cores | Status | Time (s) | Nodes | Gap (%) | Speedup* | Same selector | AC physical |
|---|---:|---|---:|---:|---:|---:|---|---|
| Method M MISOCP | 1 | PASS_OPTIMAL_MISOCP | 0.0319128 | 1.0 | 0.00021925 | 1x | True | True |
| Method M MISOCP | 4 | PASS_OPTIMAL_MISOCP | 0.0582692 | 1.0 | 0.00021925 | 0.5477x | True | True |
| Method M MISOCP | 8 | PASS_OPTIMAL_MISOCP | 0.0319192 | 1.0 | 0.00021925 | 0.9998x | True | True |
| Exact AC-MIQCP | 1 | OPTIMAL | 0.113436 | 351.0 | 0.000178034 | 1x | True | True |
| Exact AC-MIQCP | 4 | OPTIMAL | 0.0779681 | 79.0 | 0.000744081 | 1.455x | True | True |
| Exact AC-MIQCP | 8 | OPTIMAL | 0.075114 | 163.0 | 0.000191779 | 1.51x | True | True |

*Speedup is shown only for the same terminal-class comparison. Different selectors and partial terminations are retained, not repaired.
The common root/cut-generation time and independent AC audits are outside both B&B kernel timings.

JSON SHA-256: 3259d4a9f1c8cd69c50d5a14208709e2f5d7b1ad9409dda8512b70a92692ae08
