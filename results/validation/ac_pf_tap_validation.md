# AC-PF Tap Optimization Validation

Status: PASS

## Case

- r: `0.020000`
- x: `0.120000`
- p_load: `0.550000`
- q_load: `0.200000`
- tap_values: `(-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6)`
- step_deg: `2.500000`

## Selected Tap

- status: `optimal`
- best_tap: `-1`
- objective: `0.0379985473`
- theta_pq_rad: `-0.0208928991`
- vm_pq: `0.9615181422`
- real_loss: `0.0074092731`
- max_residual: `3.576e-12`

## Candidate Table

| tap | status | theta | vm | loss | residual | objective | iter |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| -6 | converged | 0.1972732574 | 0.9615181422 | 0.0074092731 | 3.576e-12 | 0.2243789057 | 4 |
| -5 | converged | 0.1536400261 | 0.9615181422 | 0.0074092731 | 3.577e-12 | 0.1787456744 | 4 |
| -4 | converged | 0.1100067948 | 0.9615181422 | 0.0074092731 | 3.577e-12 | 0.1331124431 | 4 |
| -3 | converged | 0.0663735635 | 0.9615181422 | 0.0074092731 | 3.576e-12 | 0.0874792118 | 4 |
| -2 | converged | 0.0227403322 | 0.9615181422 | 0.0074092731 | 3.577e-12 | 0.0418459805 | 4 |
| -1 | converged | -0.0208928991 | 0.9615181422 | 0.0074092731 | 3.576e-12 | 0.0379985473 | 4 |
| 0 | converged | -0.0645261304 | 0.9615181422 | 0.0074092731 | 3.576e-12 | 0.0796317786 | 4 |
| 1 | converged | -0.1081593617 | 0.9615181422 | 0.0074092731 | 3.574e-12 | 0.1252650099 | 4 |
| 2 | converged | -0.1517925930 | 0.9615181422 | 0.0074092731 | 3.576e-12 | 0.1708982412 | 4 |
| 3 | converged | -0.1954258243 | 0.9615181422 | 0.0074092731 | 3.578e-12 | 0.2165314725 | 4 |
| 4 | converged | -0.2390590556 | 0.9615181422 | 0.0074092731 | 3.577e-12 | 0.2621647038 | 4 |
| 5 | converged | -0.2826922869 | 0.9615181422 | 0.0074092731 | 3.577e-12 | 0.3077979351 | 4 |
| 6 | converged | -0.3263255182 | 0.9615181422 | 0.0074092731 | 3.576e-12 | 0.3534311664 | 4 |

## Interpretation

This milestone uses actual two-bus AC power-flow equations for each
fixed PST tap. The discrete tap remains in the master enumeration,
and the fixed-tap subproblem returns voltage, angle, loss, and
equation residual diagnostics.
