# Ring Solver-Backed Spatial BNB PST Validation

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `solver_backed_spatial_bnb_ring_pst_two_stage_ac`
- limitation: `three-bus ring demo; 54-node full closure remains separate`

## Summary

- solver_backed_spatial_bnb: `True`
- solver_backend: `GUROBI`
- dual_extraction_status: `PASS`
- master_selection_status: `PASS`
- best_tap: `-1`
- objective_value: `0.0142931211`
- zero_tap_objective: `0.0146665259`
- zero_tap_feasible: `True`
- pst_on_ring: `True`

## Per-Tap Lower And Upper Bound Trace

| tap | node_status | solver | master_certified | LB | UB | gap | nodes | leaves |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| -6 | NODE_LIMIT | GUROBI | True | 0.0477590313 | 0.0509302870 | 3.171e-03 | 11 | 6 |
| -5 | NODE_LIMIT | GUROBI | True | 0.0380921727 | 0.0406764291 | 2.584e-03 | 11 | 6 |
| -4 | NODE_LIMIT | GUROBI | True | 0.0295065564 | 0.0314917509 | 1.985e-03 | 11 | 6 |
| -3 | NODE_LIMIT | GUROBI | True | 0.0217270339 | 0.0233853773 | 1.658e-03 | 11 | 6 |
| -2 | PASS | GUROBI | True | 0.0156106458 | 0.0164352354 | 8.246e-04 | 9 | 5 |
| -1 | PASS | GUROBI | True | 0.0134625092 | 0.0142931211 | 8.306e-04 | 7 | 4 |
| 0 | PASS | GUROBI | True | 0.0137447144 | 0.0146665259 | 9.218e-04 | 7 | 4 |
| 1 | NODE_LIMIT | GUROBI | True | 0.0188416135 | 0.0201404605 | 1.299e-03 | 11 | 6 |
| 2 | NODE_LIMIT | GUROBI | True | 0.0253854048 | 0.0267142371 | 1.329e-03 | 11 | 6 |
| 3 | NODE_LIMIT | GUROBI | True | 0.0320333710 | 0.0343851076 | 2.352e-03 | 11 | 6 |
| 4 | NODE_LIMIT | GUROBI | True | 0.0399766159 | 0.0431482701 | 3.172e-03 | 11 | 6 |
| 5 | NODE_LIMIT | GUROBI | True | 0.0491782445 | 0.0529968787 | 3.819e-03 | 11 | 6 |
| 6 | NODE_LIMIT | GUROBI | True | 0.0595408134 | 0.0639220585 | 4.381e-03 | 11 | 6 |

## Interpretation

The first-stage PST tap is finite and discrete. Each fixed tap calls a
second-stage AC feasible solve for the incumbent upper bound and a
solver-backed lifted SOCP spatial branch-and-bound oracle for lower
bounds over `c_ij/s_ij` boxes. Non-incumbent taps are accepted when
their fixed-tap oracle closes or their master lower bound is already
dominated by the incumbent nonzero tap.
