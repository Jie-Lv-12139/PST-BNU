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
- cycle_mccormick_sep_loop: `KOCUK_SEP_M_CYCLE_CUT_LOOP`
- dynamic_at_envelope_cut_loop: `DYNAMIC_AT_ENVELOPE_CUT_LOOP`
- dual_extraction_status: `PASS`
- master_selection_status: `PASS`
- best_tap: `-1`
- objective_value: `0.0142931211`
- zero_tap_objective: `0.0146665259`
- zero_tap_feasible: `True`
- pst_on_ring: `True`

## Per-Tap Lower And Upper Bound Trace

| tap | node_status | solver | master_certified | LB | UB | gap | nodes | leaves | cut_solves | separated_cuts | cycle_sep_nodes | cycle_sep_cuts | max_final_cut_violation | max_final_cycle_sep_violation |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| -6 | PASS | CLARABEL | True | 0.0500688893 | 0.0509302870 | 8.614e-04 | 11 | 6 | 27 | 52 | 11 | 14 | 0.000e+00 | 0.000e+00 |
| -5 | PASS | CLARABEL | True | 0.0398620836 | 0.0406764291 | 8.143e-04 | 11 | 6 | 27 | 38 | 11 | 14 | 0.000e+00 | 0.000e+00 |
| -4 | PASS | CLARABEL | True | 0.0307746793 | 0.0314917509 | 7.171e-04 | 9 | 5 | 23 | 29 | 9 | 10 | 9.962e-11 | 0.000e+00 |
| -3 | PASS | CLARABEL | True | 0.0224974239 | 0.0233853773 | 8.880e-04 | 9 | 5 | 19 | 22 | 9 | 8 | 0.000e+00 | 0.000e+00 |
| -2 | PASS | CLARABEL | True | 0.0159627549 | 0.0164352354 | 4.725e-04 | 7 | 4 | 14 | 11 | 7 | 3 | 0.000e+00 | 0.000e+00 |
| -1 | PASS | CLARABEL | True | 0.0134620826 | 0.0142931211 | 8.310e-04 | 7 | 4 | 14 | 12 | 7 | 0 | 0.000e+00 | 0.000e+00 |
| 0 | PASS | CLARABEL | True | 0.0141308167 | 0.0146665259 | 5.357e-04 | 7 | 4 | 14 | 18 | 7 | 4 | 0.000e+00 | 0.000e+00 |
| 1 | PASS | CLARABEL | True | 0.0193287823 | 0.0201404605 | 8.117e-04 | 11 | 6 | 30 | 44 | 11 | 8 | 0.000e+00 | 0.000e+00 |
| 2 | NODE_LIMIT | CLARABEL | True | 0.0253827786 | 0.0267142371 | 1.331e-03 | 11 | 6 | 33 | 61 | 11 | 6 | 7.458e-10 | 0.000e+00 |
| 3 | PASS | CLARABEL | True | 0.0336848318 | 0.0343851076 | 7.003e-04 | 11 | 6 | 28 | 61 | 11 | 12 | 0.000e+00 | 0.000e+00 |
| 4 | NODE_LIMIT | CLARABEL | True | 0.0417831695 | 0.0431482701 | 1.365e-03 | 11 | 6 | 31 | 80 | 11 | 14 | 0.000e+00 | 0.000e+00 |
| 5 | NODE_LIMIT | CLARABEL | True | 0.0516431250 | 0.0529968787 | 1.354e-03 | 11 | 6 | 31 | 79 | 11 | 14 | 0.000e+00 | 0.000e+00 |
| 6 | NODE_LIMIT | CLARABEL | True | 0.0625949335 | 0.0639220585 | 1.327e-03 | 11 | 6 | 32 | 78 | 11 | 15 | 0.000e+00 | 0.000e+00 |

## Interpretation

The first-stage PST tap is finite and discrete. Each fixed tap calls a
second-stage AC feasible solve for the incumbent upper bound and a
solver-backed lifted SOCP spatial branch-and-bound oracle for lower
bounds over `c_ij/s_ij` boxes. Each node includes the Kocuk Type-1
edge-minor EC rows from Proposition 3.5 for the current spatial box,
and the Kocuk SEP(M) cycle-McCormick separation problem for the
three-bus ring cycle.
The oracle can use a solver-backed
dynamic cut loop before branching: solve the relaxed node, separate
violated arctangent-envelope rows and cycle-McCormick SEP(M) rows, and
re-solve until no callback cut is violated at the node solution.
Non-incumbent taps are accepted when
their fixed-tap oracle closes or their master lower bound is already
dominated by the incumbent nonzero tap.
