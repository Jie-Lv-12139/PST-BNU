# NESTA case29 Method-M root-primal recovery v1

Status: **PASS_CASE29_COMPLETE_METHOD_M_CHAIN**
Profile: `probe`; wall: 135.036 s

| Stage | Status | Objective / bound | Time (s) |
|---|---|---:|---:|
| Continuous joint root | PASS_CERTIFIED_JOINT_ROOT | 29878.5049 | 11.6984 |
| Fixed-candidate conic check | PASS_CERTIFIED_JOINT_ROOT | 29879.8662 | 0.971485 |
| Joint MISOCP B&B | PARTIAL_MISOCP_NUMERICAL_VIOLATION | -inf | 60.9425 |
| Independent original AC | TIME_LIMIT_WITH_SOLUTION | 29898.0718 | 60.0002 |

Global lower bound: 29878.5049164 (certified_joint_root).
Independent AC upper bound: 29898.0717985.
Certified original-AC gap: 0.065445298%.

The primal selector is the deterministic rank-1 rounding of Method-M's own continuous joint root. The original-AC solve occurs only after the complete root and MISOCP stages and is never passed back to either optimization model.
This is a post-diagnosis repair experiment, not a blind held-out benchmark. Its valid claim is recovery of a complete case29 lower-bound/AC-feasible chain without comparator truth.

JSON SHA-256: a0332c73420482a14c5beaddb86c325ac8f8b7f5b33d75384e26ace9b0453849
