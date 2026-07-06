# Case54 Repeat Timing

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `repeat_timing`
- limitation: `not a rigorous performance proof`

## Summary

- repeat_count: `3`
- scenario_count: `6`
- unstable_objective_count: `0`

## Timing Table

| scenario | runs | candidates | mean_seconds | min_seconds | max_seconds | objective_spread | status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| fixed_site_tap | 3 | 3 | 0.231677 | 0.220494 | 0.250457 | 0.000e+00 | PASS |
| no_pst_baseline | 3 | 1 | 0.055162 | 0.053074 | 0.056708 | 0.000e+00 | PASS |
| scale_sites_1 | 3 | 8 | 0.672669 | 0.666117 | 0.676451 | 0.000e+00 | PASS |
| scale_sites_3 | 3 | 24 | 1.918181 | 1.910371 | 1.925204 | 0.000e+00 | PASS |
| site_ablation | 3 | 9 | 0.679393 | 0.664849 | 0.699092 | 0.000e+00 | PASS |
| siting_sizing | 3 | 24 | 1.913519 | 1.897303 | 1.928853 | 0.000e+00 | PASS |

## Interpretation

The existing case54 benchmark suite is repeated to check timing
variation and objective stability. PASS means repeated rows keep
the same candidate counts and objectives within tolerance. This is
not a rigorous performance proof or an external benchmark suite.
