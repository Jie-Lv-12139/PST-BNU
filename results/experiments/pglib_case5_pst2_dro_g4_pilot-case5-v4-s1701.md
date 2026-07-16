# MATPOWER TV-DRO Out-of-Sample Experiment

- status: `PARTIAL`
- case: `pglib_opf_case5_pjm`
- training fingerprint: `48ff05b8de1405ec0ea373d4a1a476dfa9a8cc265b0ba551adb66358eea90bfd`
- radius candidates: `(0.0, 0.1)`
- CVaR level: `0.95`
- held-out confidence level: `0.95`
- training algorithm: `M/zero_tap_then_master/leaf-parametric=True`
- training spatial nodes/continuation/leaf wall: `7/0.5/0.35`
- OOS requested workers/backend/threads: `4/spawn_process/1`
- OOS AC relative gap tolerance: `1e-06`
- termination: `training_policy_not_solver_certified`

## Training Policies

| policy | radius | status | tap | LB | UB | gap | workers | backend | oracle wall (s) | work/wall | wall (s) |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| deterministic | det | PASS | `(-1, 1)` | 15004.7 | 15004.7 | 0.000% | 1 | sequential | 236.869 | 1.000 | 242.586 |
| saa_rho0 | 0 | PARTIAL | `(-1, 1)` | 13643.1 | 13643.1 | 0.000% | 4 | spawn_process | 260.786 | 3.930 | 269.345 |
| dro_rho0p1 | 0.1 | PARTIAL | `(-1, 1)` | 13729.7 | 13729.7 | 0.000% | 4 | spawn_process | 276.506 | 3.932 | 285.717 |
