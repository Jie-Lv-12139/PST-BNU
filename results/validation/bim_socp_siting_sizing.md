# BIM SOCP Siting Sizing Bridge

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `case54_bim_socp_siting_sizing_bridge`
- limitation: `not a complete siting/sizing MISOCP proof`

## Summary

- site_count: `2`
- size_count: `2`
- candidate_count: `16`
- solved_candidate_count: `16`
- best_site: `(51, 1)`
- best_size_name: `small-angle`
- best_tap: `0`
- near_ac_best_site: `(51, 1)`
- near_ac_best_size_name: `small-angle`
- near_ac_best_tap: `0`
- best_master_objective: `2.763572e-02`
- max_power_balance_residual: `9.662141e-12`
- max_soc_violation: `0.000000e+00`

## Candidate Trace

| site | size | tap | status | master_obj | balance | soc |
| --- | --- | ---: | --- | ---: | ---: | ---: |
| (51, 1) | small-angle | -1 | PASS | 2.964e-02 | 9.548e-12 | 0.000e+00 |
| (51, 1) | small-angle | 0 | PASS | 2.764e-02 | 9.492e-12 | 0.000e+00 |
| (51, 1) | small-angle | 1 | PASS | 2.964e-02 | 4.374e-13 | 0.000e+00 |
| (51, 1) | medium-angle | -2 | PASS | 3.464e-02 | 6.809e-13 | 0.000e+00 |
| (51, 1) | medium-angle | -1 | PASS | 3.264e-02 | 4.334e-13 | 0.000e+00 |
| (51, 1) | medium-angle | 0 | PASS | 3.064e-02 | 9.492e-12 | 0.000e+00 |
| (51, 1) | medium-angle | 1 | PASS | 3.264e-02 | 3.444e-13 | 0.000e+00 |
| (51, 1) | medium-angle | 2 | PASS | 3.464e-02 | 3.635e-13 | 0.000e+00 |
| (51, 3) | small-angle | -1 | PASS | 2.964e-02 | 9.605e-12 | 0.000e+00 |
| (51, 3) | small-angle | 0 | PASS | 2.764e-02 | 9.492e-12 | 0.000e+00 |
| (51, 3) | small-angle | 1 | PASS | 2.964e-02 | 9.662e-12 | 0.000e+00 |
| (51, 3) | medium-angle | -2 | PASS | 3.464e-02 | 1.079e-12 | 0.000e+00 |
| (51, 3) | medium-angle | -1 | PASS | 3.264e-02 | 1.797e-12 | 0.000e+00 |
| (51, 3) | medium-angle | 0 | PASS | 3.064e-02 | 9.492e-12 | 0.000e+00 |
| (51, 3) | medium-angle | 1 | PASS | 3.264e-02 | 3.398e-13 | 0.000e+00 |
| (51, 3) | medium-angle | 2 | PASS | 3.464e-02 | 3.766e-13 | 0.000e+00 |

## Interpretation

This audit enumerates a small 54-node PST site/size/tap master
domain and solves one BIM/SOCP subproblem per candidate. PASS
means the conic bridge selects the same candidate as the existing
near-AC finite optimizer on this domain. It is not a complete
siting/sizing MISOCP proof.
