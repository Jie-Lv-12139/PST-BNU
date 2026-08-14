# NESTA case29 Method-M root-primal recovery v1

Status: **PASS_CASE29_COMPLETE_METHOD_M_CHAIN**
Profile: `formal`; wall: 515.524 s

| Stage | Status | Objective / bound | Time (s) |
|---|---|---:|---:|
| Continuous joint root | PASS_CERTIFIED_JOINT_ROOT | 29880.0033 | 31.3466 |
| Fixed-candidate conic check | PASS_CERTIFIED_JOINT_ROOT | 29881.3165 | 1.31538 |
| Joint MISOCP B&B | PARTIAL_MISOCP_BOUND_ONLY | 29881.31506628828 | 301.283 |
| Independent original AC | TIME_LIMIT_WITH_SOLUTION | 29898.0718 | 180 |

Global lower bound: 29881.3150663 (certified_joint_misocp_best_bound).
Independent AC upper bound: 29898.0717985.
Certified original-AC gap: 0.056046197%.

The primal selector is the deterministic rank-1 rounding of Method-M's own continuous joint root. The original-AC solve occurs only after the complete root and MISOCP stages and is never passed back to either optimization model.
This is a post-diagnosis repair experiment, not a blind held-out benchmark. Its valid claim is recovery of a complete case29 lower-bound/AC-feasible chain without comparator truth.

JSON SHA-256: 2b0f92703c1b551842db272fbe46c6d59ef8ed9b270545eb20daa2ef6d92417d
