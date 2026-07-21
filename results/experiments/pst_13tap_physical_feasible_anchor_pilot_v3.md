# PST 13-Position Feasible-Anchor Transfer Pilot V3

Status: `PARTIAL_FEASIBLE_ANCHOR_TRANSFER_PILOT`
Authorization: `NO_GO`
Solver termination: `iteration_limit`
Initial tap: `[0, 0]`
Strict Luo: `PASS`
Integrated Kocuk-Luo: `PASS`
Pilot interval: `[6048.796213380776, 8215.306207099226]`
Pilot gap: `26.37162802095275%`
Evaluated taps: `[[0, 0], [-3, 6]]`
Reference taps: `[[0, 6]]`
Combined touches: `3/169`
Fractional/baseline/Pareto rows: `0` / `1` / `1`
Unvisited target count: `23`
Positive lift fraction: `0.0`
Median unvisited lift: `0.0`
Maximum unvisited lift: `0.0`

## Gate Checks

- baseline_family_present: `True`
- combined_access_bounded: `True`
- fractional_family_exact: `False`
- integrated_kocuk_luo_pass: `True`
- leaf_certificate_failures_zero: `True`
- leaf_solver_failures_zero: `True`
- leaf_time_limits_zero: `True`
- maximum_transfer_lift: `False`
- median_transfer_lift: `False`
- no_cartesian_materialization: `True`
- no_exhaustive_truth: `True`
- pareto_family_present: `False`
- partition_reference_failures_zero: `False`
- partition_selection_failures_zero: `True`
- partition_selection_fallbacks_zero: `False`
- pilot_gap_bounded: `False`
- pilot_lb_reaches_v1_fraction: `True`
- positive_transfer_coverage: `False`
- strict_luo_pass: `True`
- unvisited_target_count_sufficient: `True`
- worker_failures_zero: `True`
- zero_first_anchor_applied: `True`

This is a development transfer-activation gate. It changes only the
order of valid Luo recourse queries and does not establish physical
closure or authorize B2/final benefit claims by itself.
