# pglib_opf_case30_ieee B1 Candidate Refinement

Status: PARTIAL
Trans readiness: PARTIAL

## Provenance

- dataset: `PGLib-OPF v23.07`
- source SHA-256: `cae3290639d989731d32428aacf30c0b918bc91db73bc54791f3aa62d3f76c70`
- source repository: `https://github.com/power-grid-lib/pglib-opf`
- source license: `CC-BY-4.0`
- PST branches: `(0, 17)`
- PST endpoints: `((1,2),(12,15))`
- PST on cycle: `True`
- full tap domains: `((-1,0,1),(-1,0,1))`
- tap steps: `(1.0,1.0) deg`
- direct tap cost: `0.0`
- placement rule: `predeclared_from_audited_pilot_artifact`
- placement reference: `results/experiments/pglib_case30_pst2_comparators_pilot.json`
- placement reference SHA-256: `4b7575278c053c04f71e3f4ccee522144af3401ee4fa3b49e835887a970af135`
- parent full-domain audit: `results/experiments/pglib_case30_pst2_comparators_referenced-b1-60s.json`
- parent SHA-256: `ca34f0dbeaad78c6b404d76a67a1c21b39c23d3be9fe128818cd9db553408b58`
- candidate rule: `parent_lower_bound_le_parent_best_upper_bound`
- parent per-tap time limit: `60.0 s`
- refinement per-tap time limit: `300.0 s`
- physical tolerance: `1e-06`

## Combined Full-Domain Certificate

- excluded by parent bounds: `((-1,-1),(-1,0),(-1,1),(0,-1),(0,0),(0,1))`
- refined candidates: `((1,-1),(1,0),(1,1))`
- best feasible tap: `(1,-1)`
- certified truth tap: `None`
- global UB: `8013.706667091434`
- global LB: `8003.141655940064`
- global gap: `0.13183675907124484%`
- declared tolerance: `0.1%`
- objective gap closed: `False`
- strict tap identity certified: `False`
- strict surviving taps: `((1,-1),(1,0),(1,1))`
- winner dominance margin: `-9.262335708112914`
- winner self gap: `10.565011151369617`
- tap separation tolerance: `1e-06`
- termination: `global_gap_open`

The parent audit already proves every excluded tap has a lower bound above the
best feasible UB. Replacing only the three surviving rows with their 300-second
results therefore preserves full-domain coverage. The combined gap remains
above the declared threshold. In addition, the lower bounds of `(1,0)` and
`(1,1)` remain below the best feasible UB, so the strict tap identity is also
open. No tap is labeled as certified truth.

## Refined Tap Results

| Tap | Solver status | Physical status | UB | LB | Gap (%) | AC residual | Limit violation | Time (s) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| (1,-1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8013.706667 | 8003.141656 | 0.131837 | 5.288e-13 | 0.000e+00 | 300.008 |
| (1,0) | TIME_LIMIT_WITH_SOLUTION | PASS | 8014.989013 | 8004.444331 | 0.131562 | 6.531e-13 | 0.000e+00 | 300.004 |
| (1,1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8019.667263 | 8010.204855 | 0.117990 | 6.655e-13 | 0.000e+00 | 300.004 |

## Interpretation

The 300-second refinement improves the full-domain gap from `0.197145%` to
`0.131837%` without rerunning the six bound-dominated taps. It does not meet the
`0.1%` objective-value gate. More importantly, an objective gap threshold alone
cannot certify a discrete tap identity: strict closure also requires every
rival-tap LB to exceed the best feasible UB by the declared separation
tolerance. This artifact satisfies neither gate. It is refinement evidence,
not closure.
