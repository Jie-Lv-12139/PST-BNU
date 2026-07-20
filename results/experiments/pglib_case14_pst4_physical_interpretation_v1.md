# Case14 Four-PST Physical Interpretation

Status: **PASS_PHYSICAL_INTERPRETATION**

| Metric | Zero tap | Selected tap | Change |
|---|---:|---:|---:|
| Objective | 2178.080428260 | 2176.139429978 | -1.940998282 |
| Branch active loss (MW) | 15.977136995 | 15.732090879 | -0.245046117 |
| Maximum branch loading | 64.8076% | 73.0514% | 8.2438% |

| PST branch | Zero shift | Selected shift | Zero from-P (MW) | Selected from-P (MW) | Change (MW) |
|---|---:|---:|---:|---:|---:|
| 1-5 (index 1) | 0.0 | -1.0 | 82.582745 | 93.225221 | 10.642476 |
| 2-3 (index 2) | 0.0 | -1.0 | 72.530571 | 76.409576 | 3.879006 |
| 1-2 (index 0) | 0.0 | 1.0 | 192.394392 | 181.506870 | -10.887522 |
| 2-4 (index 3) | 0.0 | 1.0 | 53.516059 | 42.542415 | -10.973644 |

## Interpretation

The selected phase shifts reroute loop flow from branches 1-2 and 2-4 toward branches 1-5 and 2-3. With one generator dispatching, the lower required generation equals the lower network active loss.

The maximum branch loading rises but remains below its rating; the primary benefit is loss and generation-cost reduction, not peak-loading relief.

## Checks

- both_fixed_tap_solves_optimal: **PASS**
- frozen_objectives_reproduced: **PASS**
- original_ac_physics_pass: **PASS**
- generation_loss_identity_pass: **PASS**
- nonzero_zero_cost_selected_tap: **PASS**
- all_psts_on_cycles: **PASS**
- single_dispatching_generator_in_both_points: **PASS**
- objective_and_loss_both_decrease: **PASS**
- selected_peak_loading_remains_within_rating: **PASS**

Source JSON: `results/experiments/pglib_case14_pst4_physical_interpretation_v1.json`
Source JSON SHA-256: `6e9538cfb20f4126d9af6a2adb5723dccb0673299f88f1194a391f28e922f95b`
