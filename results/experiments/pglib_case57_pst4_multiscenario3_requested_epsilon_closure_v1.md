# Case57 Three-Scenario Requested-Epsilon Closure

Status: PASS_M_CLOSURE_AND_REQUESTED_EPSILON_COMPARATOR_INTERVAL__PARTIAL_STRICT_B2_AC_STATUS
Claim scope: ONE_DEGREE_TAP_THEORY_CLOSURE_ONLY

| Method | Row status | Tap | LB | AC UB | Gap (%) | Access |
|---|---|---|---:|---:|---:|---:|
| M | PASS | `[0, 1, 1, -1]` | 37460.154498 | 37682.229531 | 0.589336 | 1/81 |
| B2 | PARTIAL | `[0, -1, -1, 1]` | 37617.225760 | 37678.118898 | 0.161614 | one factorized MISOCP |

Certified intervals overlap: True
Tap vectors match: False

The one-degree three-level case is theory-closure evidence only. B2 supplies a physical requested-epsilon interval but remains strict-status PARTIAL because its AC recovery did not return OPTIMAL status for every scenario. No B1 truth, tap uniqueness, or far-tap physical claim is made.
