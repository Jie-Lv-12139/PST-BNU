# IEEE-14 Method-M Core Scaling v1

Status: **PARTIAL**

| Cores | Status | Iterations | Wall (s) | Tap | Objective | Lower bound | Gap (%) | Independent AC |
|---:|---|---:|---:|---|---:|---:|---:|---|
| 8 | PASS_VALID_TREATMENT | 12 | 409.719 | [2,-6,5,2] | 3329.353236 | 2373.560555 | 28.708 | OPTIMAL |
| 4 | PARTIAL_CRASHED_SOLVER_ERROR | PARTIAL | PARTIAL | PARTIAL | PARTIAL | PARTIAL | PARTIAL | PARTIAL |
| 1 | PARTIAL_CRASHED_SOLVER_ERROR | PARTIAL | PARTIAL | PARTIAL | PARTIAL | PARTIAL | PARTIAL | PARTIAL |

V1 cannot support a speedup comparison. The one- and four-core processes
raised a Clarabel `SolverError` before the frozen runner emitted result
metrics. They were not silently restarted or overwritten. A fail-closed
recovery rule and a fresh 1/4/8-core experiment were preregistered separately
as v2.
