# PST 13-Position Dual-Completion Pilot V4

Status: `PARTIAL_DUAL_COMPLETION_TRANSFER_PILOT`
Authorization: `NO_GO`
Solver termination: `iteration_limit`
Strict Luo: `PASS`
Integrated Kocuk-Luo: `PASS`
Pilot interval: `[6058.215875377309, 8215.306207099226]`
Pilot gap: `26.2569681195556%`
Evaluated taps: `[[0, 0], [4, 4]]`
Reference taps: `[[6, 5]]`
Combined touches: `3/169`
Fractional scenario workers: `4`
Fractional/baseline/Pareto rows: `27` / `1` / `0`
KKT fallback recovery attempted/recovered/failed: `7` / `7` / `0`
Remaining weak fallbacks: `0`
Unvisited positive lift fraction: `0.8260869565217391`
Median/maximum unvisited lift: `3639.3539236069473` / `26550.914829091336`

## Gate Checks

- baseline_family_present: `True`
- combined_access_bounded: `True`
- fractional_family_exact: `True`
- fractional_workers_exact: `True`
- integrated_kocuk_luo_pass: `True`
- leaf_certificate_failures_zero: `True`
- leaf_solver_failures_zero: `True`
- leaf_time_limits_zero: `True`
- maximum_transfer_lift: `True`
- median_transfer_lift: `True`
- no_cartesian_materialization: `True`
- no_exhaustive_truth: `True`
- pareto_family_present: `False`
- partition_reference_failures_zero: `False`
- partition_selection_failures_zero: `False`
- partition_selection_fallbacks_zero: `True`
- pilot_gap_bounded: `False`
- pilot_lb_reaches_v1_fraction: `True`
- positive_transfer_coverage: `True`
- selection_recovery_failures_zero: `True`
- strict_luo_pass: `True`
- unvisited_target_count_sufficient: `True`
- worker_failures_zero: `True`
- zero_first_anchor_applied: `True`

This one-shot development gate changes no physical equation or master
relaxation. It parallelizes independent scenario recourse work and
recovers weak valid dual fallbacks on the native source-optimal KKT face.
