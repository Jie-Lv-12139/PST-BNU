# Ring Solver-Backed Spatial BNB PST Validation

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `solver_backed_spatial_bnb_ring_pst_two_stage_ac`
- limitation: `three-bus ring demo; 54-node full closure remains separate`

## Summary

- solver_backed_spatial_bnb: `True`
- solver_backend: `CLARABEL`
- kocuk_edge_minor_ec_rows: `TYPE_1_EDGE_MINOR_EC_ROWS_ACTIVE`
- cycle_mccormick_sep_loop: `KOCUK_SEP_M_D_CYCLE_DISCRETIZED_CUT_LOOP`
- cycle_sdp_sep_loop: `KOCUK_SEP_S_CYCLE_SDP_CUT_LOOP`
- cycle_ms_sep_loop: `KOCUK_SEP_M_D_S_CYCLE_DISCRETIZED_MCCORMICK_SDP_CUT_LOOP`
- obbt_bound_tightening: `DISABLED`
- obbt_dual_improvement: `DISABLED`
- dynamic_at_envelope_cut_loop: `DYNAMIC_AT_ENVELOPE_CUT_LOOP`
- dual_extraction_status: `PASS`
- master_selection_status: `PASS`
- best_tap: `-1`
- objective_value: `0.0142931211`
- zero_tap_objective: `0.0146665259`
- zero_tap_feasible: `True`
- pst_on_ring: `True`

## Per-Tap Lower And Upper Bound Trace

| tap | node_status | solver | master_certified | LB | UB | gap | nodes | leaves | obbt_nodes | obbt_problems | obbt_improved_bounds | max_obbt_improvement | obbt_dual_status | obbt_dual_rows | obbt_dual_improved_bounds | max_obbt_dual_improvement | max_obbt_bound_dual_abs | cut_solves | separated_cuts | cycle_sep_nodes | cycle_sep_cuts | cycle_sdp_sep_nodes | cycle_sdp_sep_cuts | cycle_ms_sep_nodes | cycle_ms_sep_cuts | max_final_cut_violation | max_final_cycle_sep_violation | max_final_cycle_sdp_sep_violation | max_final_cycle_ms_sep_violation |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| -6 | PASS | CLARABEL | True | 0.0500163036 | 0.0509302870 | 9.140e-04 | 7 | 4 | 0 | 0 | 0 | 0.000e+00 | DISABLED | 0 | 0 | 0.000e+00 | 0.000e+00 | 19 | 32 | 7 | 4 | 7 | 8 | 7 | 12 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| -5 | PASS | CLARABEL | True | 0.0397365242 | 0.0406764291 | 9.399e-04 | 7 | 4 | 0 | 0 | 0 | 0.000e+00 | DISABLED | 0 | 0 | 0.000e+00 | 0.000e+00 | 19 | 32 | 7 | 4 | 7 | 8 | 7 | 12 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| -4 | PASS | CLARABEL | True | 0.0305384113 | 0.0314917509 | 9.533e-04 | 7 | 4 | 0 | 0 | 0 | 0.000e+00 | DISABLED | 0 | 0 | 0.000e+00 | 0.000e+00 | 19 | 26 | 7 | 3 | 7 | 7 | 7 | 10 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| -3 | PASS | CLARABEL | True | 0.0224305554 | 0.0233853773 | 9.548e-04 | 7 | 4 | 0 | 0 | 0 | 0.000e+00 | DISABLED | 0 | 0 | 0.000e+00 | 0.000e+00 | 19 | 17 | 7 | 3 | 7 | 7 | 7 | 10 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| -2 | PASS | CLARABEL | True | 0.0156916295 | 0.0164352354 | 7.436e-04 | 1 | 1 | 0 | 0 | 0 | 0.000e+00 | DISABLED | 0 | 0 | 0.000e+00 | 0.000e+00 | 3 | 0 | 1 | 1 | 1 | 2 | 1 | 3 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| -1 | PASS | CLARABEL | True | 0.0135561639 | 0.0142931211 | 7.370e-04 | 3 | 2 | 0 | 0 | 0 | 0.000e+00 | DISABLED | 0 | 0 | 0.000e+00 | 0.000e+00 | 8 | 2 | 3 | 0 | 3 | 4 | 3 | 4 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| 0 | PASS | CLARABEL | True | 0.0137148104 | 0.0146665259 | 9.517e-04 | 7 | 4 | 0 | 0 | 0 | 0.000e+00 | DISABLED | 0 | 0 | 0.000e+00 | 0.000e+00 | 18 | 18 | 7 | 1 | 7 | 7 | 7 | 8 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| 1 | PASS | CLARABEL | True | 0.0191975121 | 0.0201404605 | 9.429e-04 | 7 | 4 | 0 | 0 | 0 | 0.000e+00 | DISABLED | 0 | 0 | 0.000e+00 | 0.000e+00 | 16 | 18 | 7 | 2 | 7 | 5 | 7 | 7 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| 2 | PASS | CLARABEL | True | 0.0257927710 | 0.0267142371 | 9.215e-04 | 7 | 4 | 0 | 0 | 0 | 0.000e+00 | DISABLED | 0 | 0 | 0.000e+00 | 0.000e+00 | 20 | 34 | 7 | 3 | 7 | 9 | 7 | 12 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| 3 | PASS | CLARABEL | True | 0.0334972827 | 0.0343851076 | 8.878e-04 | 7 | 4 | 0 | 0 | 0 | 0.000e+00 | DISABLED | 0 | 0 | 0.000e+00 | 0.000e+00 | 19 | 38 | 7 | 4 | 7 | 8 | 7 | 12 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| 4 | PASS | CLARABEL | True | 0.0423058741 | 0.0431482701 | 8.424e-04 | 7 | 4 | 0 | 0 | 0 | 0.000e+00 | DISABLED | 0 | 0 | 0.000e+00 | 0.000e+00 | 19 | 40 | 7 | 4 | 7 | 8 | 7 | 12 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| 5 | PASS | CLARABEL | True | 0.0521577565 | 0.0529968787 | 8.391e-04 | 11 | 6 | 0 | 0 | 0 | 0.000e+00 | DISABLED | 0 | 0 | 0.000e+00 | 0.000e+00 | 29 | 66 | 11 | 6 | 11 | 12 | 11 | 18 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |
| 6 | PASS | CLARABEL | True | 0.0630994669 | 0.0639220585 | 8.226e-04 | 11 | 6 | 0 | 0 | 0 | 0.000e+00 | DISABLED | 0 | 0 | 0.000e+00 | 0.000e+00 | 29 | 66 | 11 | 5 | 11 | 11 | 11 | 16 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 |

## Interpretation

The first-stage PST tap is finite and discrete. Each fixed tap calls a
second-stage AC feasible solve for the incumbent upper bound and a
solver-backed lifted SOCP spatial branch-and-bound oracle for lower
bounds over `c_ij/s_ij` boxes. Each node includes the Kocuk Type-1
edge-minor EC rows from Proposition 3.5 for the current spatial box,
the Kocuk SEP(M) cycle-McCormick separation problem, and the
Kocuk SEP(S) cycle-SDP separation problem for the three-bus ring
cycle. When both cycle separators are active, the node cut callback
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
