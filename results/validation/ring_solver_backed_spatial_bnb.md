# Ring Solver-Backed Spatial BNB PST Validation

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `solver_backed_spatial_bnb_ring_pst_two_stage_ac`
- limitation: `three-bus ring demo; 54-node full closure remains separate`

## Summary

- solver_backed_spatial_bnb: `True`
- solver_backend: `CLARABEL`
- kocuk_callback_policy: `KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY`
- three_cycle_callback_scheduler: `KOCUK_DETECTED_THREE_CYCLE_CALLBACK_SCHEDULER`
- detected_three_cycles: `1`
- scheduled_three_cycles: `1`
- sdp_cycle_callback_scheduler: `KOCUK_DETECTED_SUPPORTED_SDP_CYCLE_CALLBACK_SCHEDULER`
- detected_sdp_cycles: `1`
- scheduled_sdp_cycles: `1`
- kocuk_cycle_family_scheduler: `KOCUK_DETECTED_ALL_SIMPLE_CYCLE_FAMILY_SCHEDULER`
- kocuk_cycle_topology_scope: `KOCUK_SINGLE_RING_SIMPLE_CYCLE_CALLBACK_SCHEDULER`
- supported_kocuk_cycle_family_lengths: `3`
- detected_kocuk_cycle_families: `1`
- scheduled_kocuk_cycle_families: `1`
- unsupported_kocuk_cycle_families: `0`
- kocuk_edge_minor_ec_rows: `TYPE_1_EDGE_MINOR_EC_ROWS_ACTIVE`
- cycle_mccormick_sep_loop: `KOCUK_SEP_M_D_CYCLE_DISCRETIZED_CUT_LOOP`
- cycle_sdp_sep_loop: `KOCUK_SEP_S_CYCLE_SDP_CUT_LOOP`
- cycle_sdp_supported_cycle_family: `all_simple_cycles`
- cycle_sdp_supported_cycle_lengths: `3`
- cycle_ms_sep_loop: `KOCUK_SEP_M_D_S_CYCLE_DISCRETIZED_MCCORMICK_SDP_CUT_LOOP`
- obbt_bound_tightening: `KOCUK_OPTIMIZATION_AND_DUAL_BASED_BOUND_TIGHTENING`
- obbt_dual_improvement: `KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT`
- dynamic_at_envelope_cut_loop: `DYNAMIC_AT_ENVELOPE_CUT_LOOP`
- dual_extraction_status: `PASS`
- master_selection_status: `PASS`
- branching_certificate_status: `PASS`
- branching_certificate_solved_nodes: `7`
- branching_certificate_leaves: `4`
- branching_certificate_gap: `8.310e-04`
- best_tap: `-1`
- objective_value: `0.0122931211`
- zero_tap_objective: `0.0146665259`
- zero_tap_feasible: `True`
- pst_on_ring: `True`

## Per-Tap Lower And Upper Bound Trace

| tap | node_status | solver | master_certified | LB | UB | gap | nodes | leaves | detected_cycles | scheduled_cycles | detected_sdp_cycles | scheduled_sdp_cycles | detected_kocuk_cycle_families | scheduled_kocuk_cycle_families | unsupported_kocuk_cycle_families | obbt_nodes | obbt_problems | obbt_improved_bounds | max_obbt_improvement | obbt_dual_status | obbt_dual_rows | obbt_dual_improved_bounds | max_obbt_dual_improvement | max_obbt_bound_dual_abs | cut_solves | separated_cuts | cycle_sep_nodes | cycle_sep_cuts | cycle_sdp_sep_nodes | cycle_sdp_sep_cuts | cycle_ms_sep_nodes | cycle_ms_sep_cuts | max_final_cut_violation | max_final_cycle_sep_violation | max_final_cycle_sdp_sep_violation | max_final_cycle_ms_sep_violation |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| -6 | PASS | CLARABEL | True | 0.0388308994 | 0.0389302870 | 9.939e-05 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 12 | 11 | 4.273e-01 | KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT | 144 | 0 | 0.000e+00 | 1.000e+00 | 4 | 6 | 1 | 2 | 1 | 3 | 1 | 5 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| -5 | PASS | CLARABEL | True | 0.0306044768 | 0.0306764291 | 7.195e-05 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 12 | 11 | 3.997e-01 | KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT | 144 | 0 | 0.000e+00 | 1.000e+00 | 4 | 6 | 1 | 2 | 1 | 3 | 1 | 5 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| -4 | PASS | CLARABEL | True | 0.0234438473 | 0.0234917509 | 4.790e-05 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 12 | 11 | 3.712e-01 | KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT | 144 | 0 | 0.000e+00 | 1.000e+00 | 4 | 7 | 1 | 2 | 1 | 3 | 1 | 5 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| -3 | PASS | CLARABEL | True | 0.0173587176 | 0.0173853773 | 2.666e-05 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 12 | 11 | 3.396e-01 | KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT | 144 | 0 | 0.000e+00 | 1.000e+00 | 3 | 6 | 1 | 2 | 1 | 2 | 1 | 4 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| -2 | PASS | CLARABEL | True | 0.0124276128 | 0.0124352354 | 7.623e-06 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 12 | 11 | 3.148e-01 | KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT | 144 | 0 | 0.000e+00 | 1.000e+00 | 3 | 6 | 1 | 2 | 1 | 2 | 1 | 4 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| -1 | PASS | CLARABEL | True | 0.0122765398 | 0.0122931211 | 1.658e-05 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 12 | 11 | 3.439e-01 | KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT | 144 | 0 | 0.000e+00 | 1.000e+00 | 3 | 6 | 1 | 1 | 1 | 2 | 1 | 3 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| 0 | PASS | CLARABEL | True | 0.0146324564 | 0.0146665259 | 3.407e-05 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 12 | 11 | 3.775e-01 | KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT | 144 | 0 | 0.000e+00 | 1.000e+00 | 3 | 6 | 1 | 1 | 1 | 2 | 1 | 3 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| 1 | PASS | CLARABEL | True | 0.0180843312 | 0.0181404605 | 5.613e-05 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 12 | 11 | 4.099e-01 | KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT | 144 | 0 | 0.000e+00 | 1.000e+00 | 3 | 6 | 1 | 2 | 1 | 2 | 1 | 4 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| 2 | PASS | CLARABEL | True | 0.0226371561 | 0.0227142371 | 7.708e-05 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 12 | 11 | 4.414e-01 | KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT | 144 | 0 | 0.000e+00 | 1.000e+00 | 3 | 6 | 1 | 2 | 1 | 2 | 1 | 4 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| 3 | PASS | CLARABEL | True | 0.0282851614 | 0.0283851076 | 9.995e-05 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 12 | 11 | 4.723e-01 | KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT | 144 | 0 | 0.000e+00 | 1.000e+00 | 4 | 7 | 1 | 2 | 1 | 3 | 1 | 5 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| 4 | PASS | CLARABEL | True | 0.0350298569 | 0.0351482701 | 1.184e-04 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 12 | 11 | 5.025e-01 | KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT | 144 | 0 | 0.000e+00 | 1.000e+00 | 3 | 7 | 1 | 2 | 1 | 2 | 1 | 4 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| 5 | PASS | CLARABEL | True | 0.0428666885 | 0.0429968787 | 1.302e-04 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 12 | 11 | 5.312e-01 | KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT | 144 | 0 | 0.000e+00 | 1.000e+00 | 3 | 7 | 1 | 2 | 1 | 2 | 1 | 4 | 2.496e-10 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| 6 | PASS | CLARABEL | True | 0.0517867063 | 0.0519220585 | 1.354e-04 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 12 | 11 | 5.605e-01 | KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT | 144 | 0 | 0.000e+00 | 1.000e+00 | 3 | 7 | 1 | 2 | 1 | 2 | 1 | 4 | 1.593e-10 | 0.000e+00 | 0.000e+00 | 0.000e+00 |

## Interpretation

The first-stage PST tap is finite and discrete. Each fixed tap calls a
second-stage AC feasible solve for the incumbent upper bound and a
solver-backed lifted SOCP spatial branch-and-bound oracle for lower
bounds over `c_ij/s_ij` boxes. Each node includes the Kocuk Type-1
edge-minor EC rows from Proposition 3.5 for the current spatial box,
the Kocuk SEP(M) cycle-McCormick separation problem, and the
Kocuk SEP(S) cycle-SDP separation problem for all detected simple
cycle minors. The callback scheduler detects both the oriented
three-cycle embedding used by SEP(M)/SEP(M,S) and the supported SDP
cycle family used by SEP(S), then records the branch-index/sign map used to
return each separated row to the current SOCP node. When both cycle
separators are active, the node cut callback
is recorded as Kocuk SEP(M,S) because it separates the same point
from both `M_C^D` and `S_C` before re-solving.
When the discretized McCormick cycle option is enabled, the Kocuk
3.4.2 construction bisects selected c/s box dimensions and separates
the current point from `M_C^D = conv(union_d M_C(box_d))` with the
same solver-backed separation problem (36).
When enabled, optimization-based bound tightening solves the Kocuk
3.8 bound subproblems for `c_ij` and `s_ij` before the node SOCP
is solved on the tightened local box.
When enabled, the Kocuk 3.8.2 dual-based OBBT improvement reuses
the same solver-backed subproblem dual rows, separates the `c_ij/s_ij`
box-bound contribution from the remaining dual objective constant,
and reevaluates the target bound with the tightened box. Improvements
below the configured numerical threshold are reported as no improvement
rather than promoted to a mathematical closure claim.
The oracle can use a solver-backed
dynamic cut loop before branching: solve the relaxed node, separate
violated arctangent-envelope rows, cycle-McCormick SEP(M) rows,
and cycle-SDP SEP(S) rows, and re-solve until no callback cut is
violated at the node solution.
Non-incumbent taps are accepted when
their fixed-tap oracle closes or their master lower bound is already
dominated by the incumbent nonzero tap.
