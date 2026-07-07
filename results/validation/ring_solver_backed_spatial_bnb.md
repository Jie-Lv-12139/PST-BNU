# Ring Solver-Backed Spatial BNB PST Validation

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `solver_backed_spatial_bnb_ring_pst_two_stage_ac`
- limitation: `three-bus ring demo; 54-node full closure remains separate`

## Summary

- solver_backed_spatial_bnb: `True`
- solver_backend: `CLARABEL`
- dynamic_at_envelope_cut_loop: `DYNAMIC_AT_ENVELOPE_CUT_LOOP`
- dual_extraction_status: `PASS`
- master_selection_status: `PASS`
- best_tap: `-1`
- objective_value: `0.0142931211`
- zero_tap_objective: `0.0146665259`
- zero_tap_feasible: `True`
- pst_on_ring: `True`

## Per-Tap Lower And Upper Bound Trace

| tap | node_status | solver | master_certified | LB | UB | gap | nodes | leaves | cut_solves | separated_cuts | max_final_cut_violation |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| -6 | NODE_LIMIT | CLARABEL | True | 0.0477587200 | 0.0509302870 | 3.172e-03 | 11 | 6 | 43 | 80 | 4.559e-13 |
| -5 | NODE_LIMIT | CLARABEL | True | 0.0380921809 | 0.0406764291 | 2.584e-03 | 11 | 6 | 40 | 69 | 2.392e-11 |
| -4 | NODE_LIMIT | CLARABEL | True | 0.0295064046 | 0.0314917509 | 1.985e-03 | 11 | 6 | 34 | 53 | 1.474e-10 |
| -3 | NODE_LIMIT | CLARABEL | True | 0.0217271287 | 0.0233853773 | 1.658e-03 | 11 | 6 | 31 | 42 | 6.239e-10 |
| -2 | PASS | CLARABEL | True | 0.0156106732 | 0.0164352354 | 8.246e-04 | 9 | 5 | 21 | 19 | 0.000e+00 |
| -1 | PASS | CLARABEL | True | 0.0134620819 | 0.0142931211 | 8.310e-04 | 7 | 4 | 14 | 12 | 0.000e+00 |
| 0 | PASS | CLARABEL | True | 0.0137421672 | 0.0146665259 | 9.244e-04 | 7 | 4 | 14 | 18 | 0.000e+00 |
| 1 | NODE_LIMIT | CLARABEL | True | 0.0188408827 | 0.0201404605 | 1.300e-03 | 11 | 6 | 32 | 48 | 0.000e+00 |
| 2 | NODE_LIMIT | CLARABEL | True | 0.0253827798 | 0.0267142371 | 1.331e-03 | 11 | 6 | 35 | 65 | 3.148e-10 |
| 3 | NODE_LIMIT | CLARABEL | True | 0.0320349425 | 0.0343851076 | 2.350e-03 | 11 | 6 | 41 | 83 | 4.006e-10 |
| 4 | NODE_LIMIT | CLARABEL | True | 0.0399760044 | 0.0431482701 | 3.172e-03 | 11 | 6 | 43 | 91 | 7.493e-11 |
| 5 | NODE_LIMIT | CLARABEL | True | 0.0491782084 | 0.0529968787 | 3.819e-03 | 11 | 6 | 44 | 94 | 0.000e+00 |
| 6 | NODE_LIMIT | CLARABEL | True | 0.0595405690 | 0.0639220585 | 4.381e-03 | 11 | 6 | 44 | 91 | 1.114e-09 |

## Interpretation

The first-stage PST tap is finite and discrete. Each fixed tap calls a
second-stage AC feasible solve for the incumbent upper bound and a
solver-backed lifted SOCP spatial branch-and-bound oracle for lower
bounds over `c_ij/s_ij` boxes. The oracle can use a solver-backed
dynamic AT envelope cut loop before branching: solve the relaxed node,
separate violated arctangent-envelope cuts, and re-solve until no
callback cut is violated at the node solution. Non-incumbent taps are accepted when
their fixed-tap oracle closes or their master lower bound is already
dominated by the incumbent nonzero tap.
