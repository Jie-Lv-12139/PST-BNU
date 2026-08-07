# Case57 Four-PST 13-Position Shallow-Main Final Audit

- status: `PARTIAL`
- claim status: `PARTIAL_NOT_COMPLETE`
- tap: `[0, 0, 0, 0]`
- upper bound: `37589.3382888807`
- lower bound: `36598.69586027439`
- certified gap: `2.635435%`
- distinct full/reference taps: `408/28561`
- missing dual leaves: `1`

## Gates

- method_M_only: `PASS`
- row_status_pass: `FAIL`
- finite_ordered_interval: `PASS`
- certified_gap_at_most_two_percent: `FAIL`
- strict_luo: `PASS`
- integrated_kocuk_luo: `PASS`
- spatial_branching_certificate: `PASS`
- complete_leaf_dual_coverage: `FAIL`
- reference_transfer_complete: `PASS`
- scenario_workers_complete: `PASS`
- worker_lifecycle_isolated: `PASS`
- shallow_main_and_three_node_certificate: `PASS`
- original_ac_physical: `PASS`
- factorized_non_enumeration: `PASS`
- zero_direct_tap_cost: `PASS`
- frozen_case_and_domain: `PASS`

## Claim Boundary

This certificate covers the 57-bus, four-PST by 13-position, one-degree pure-V4 scale row only. Main-loop spatial work is capped at three nodes per fixed tap and the final Kocuk certificate must itself solve at least three nodes. It does not claim nonzero case57 benefit or 2.5-degree realism for this row.
