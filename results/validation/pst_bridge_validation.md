# PST Tap Bridge Validation

Status: PASS

## Problem

- tap_values: `(-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6)`
- step_deg: `2.5`
- p_target: `0.3500000000`
- transfer_scale: `1.0000000000`

## Selected Tap

- status: `optimal`
- best_tap: `-6`
- objective: `0.1077717158`
- angle_delta_rad: `0.0957717158`
- power_flow: `0.3500000000`
- residual: `0.0000000000e+00`

## Candidate Table

| tap | status | angle_delta | power_flow | residual | objective |
| ---: | --- | ---: | ---: | ---: | ---: |
| -6 | feasible | 0.0957717158 | 0.3500000000 | 0.000e+00 | 0.1077717158 |
| -5 | feasible | 0.1394049471 | 0.3500000000 | 0.000e+00 | 0.1494049471 |
| -4 | feasible | 0.1830381784 | 0.3500000000 | 0.000e+00 | 0.1910381784 |
| -3 | feasible | 0.2266714097 | 0.3500000000 | 0.000e+00 | 0.2326714097 |
| -2 | feasible | 0.2703046410 | 0.3500000000 | 0.000e+00 | 0.2743046410 |
| -1 | feasible | 0.3139378723 | 0.3500000000 | 0.000e+00 | 0.3159378723 |
| 0 | feasible | 0.3575711036 | 0.3500000000 | 0.000e+00 | 0.3575711036 |
| 1 | feasible | 0.4012043349 | 0.3500000000 | 0.000e+00 | 0.4032043349 |
| 2 | feasible | 0.4448375662 | 0.3500000000 | 0.000e+00 | 0.4488375662 |
| 3 | feasible | 0.4884707975 | 0.3500000000 | 0.000e+00 | 0.4944707975 |
| 4 | infeasible | 0.5321040288 | 0.3500000000 | 3.210e-02 | 32.6441328738 |
| 5 | infeasible | 0.5757372601 | 0.3500000000 | 7.574e-02 | 76.3229974049 |
| 6 | infeasible | 0.6193704914 | 0.3500000000 | 1.194e-01 | 120.0018619361 |

## Interpretation

This is an AC-like scalar bridge, not a full AC OPF claim. It proves
the current code can keep the discrete PST tap in the master layer
while evaluating fixed-tap power-flow recourse separately.
