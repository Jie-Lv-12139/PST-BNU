# BIM SOCP Loss Weighted Master Loop

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `case54_bim_socp_loss_weighted_master_loop`
- limitation: `loss-weighted lifted surrogate; not a full AC or MISOCP proof`

## Summary

- loss_scale: `1.000000e-01`
- candidate_count: `48`
- evaluated_count: `24`
- pruned_count: `24`
- best_site: `(51, 1)`
- best_size_name: `small-angle`
- best_tap: `0`
- best_objective: `3.545436e-01`
- exhaustive_objective: `3.545436e-01`
- optimality_gap: `0.000000e+00`
- min_candidate_gap: `3.253023e-03`
- lower_bound_violation_count: `0`
- max_power_balance_residual: `5.364301e-12`
- max_soc_violation: `0.000000e+00`

## Trace

| iter | site | size | tap | lower_bound | ac_objective | incumbent | cut |
| ---: | --- | --- | ---: | ---: | ---: | ---: | --- |
| 1 | (51, 1) | small-angle | 0 | 3.512905e-01 | 3.545436e-01 | 3.545436e-01 | incumbent |
| 2 | (51, 3) | small-angle | 0 | 3.512905e-01 | 3.545436e-01 | 3.545436e-01 | lower_bound |
| 3 | (52, 11) | small-angle | 0 | 3.512905e-01 | 3.545436e-01 | 3.545436e-01 | lower_bound |
| 4 | (52, 14) | small-angle | 0 | 3.512905e-01 | 3.545436e-01 | 3.545436e-01 | lower_bound |
| 5 | (54, 21) | small-angle | 0 | 3.512905e-01 | 3.545436e-01 | 3.545436e-01 | lower_bound |
| 6 | (54, 30) | small-angle | 0 | 3.512905e-01 | 3.545436e-01 | 3.545436e-01 | lower_bound |
| 7 | (51, 1) | small-angle | -1 | 3.532905e-01 | 3.570219e-01 | 3.545436e-01 | lower_bound |
| 8 | (52, 11) | small-angle | 1 | 3.532905e-01 | 3.568531e-01 | 3.545436e-01 | lower_bound |
| 9 | (52, 14) | small-angle | -1 | 3.532905e-01 | 3.568975e-01 | 3.545436e-01 | lower_bound |
| 10 | (54, 21) | small-angle | 1 | 3.532905e-01 | 3.568783e-01 | 3.545436e-01 | lower_bound |
| 11 | (54, 30) | small-angle | 1 | 3.532905e-01 | 3.568970e-01 | 3.545436e-01 | lower_bound |
| 12 | (54, 30) | small-angle | -1 | 3.532905e-01 | 3.568953e-01 | 3.545436e-01 | lower_bound |
| 13 | (54, 21) | small-angle | -1 | 3.532905e-01 | 3.568802e-01 | 3.545436e-01 | lower_bound |
| 14 | (51, 1) | small-angle | 1 | 3.532905e-01 | 3.570193e-01 | 3.545436e-01 | lower_bound |
| 15 | (51, 3) | small-angle | -1 | 3.532995e-01 | 3.567127e-01 | 3.545436e-01 | lower_bound |
| 16 | (52, 11) | small-angle | -1 | 3.532999e-01 | 3.568521e-01 | 3.545436e-01 | lower_bound |
| 17 | (52, 14) | small-angle | 1 | 3.533001e-01 | 3.568977e-01 | 3.545436e-01 | lower_bound |
| 18 | (51, 3) | small-angle | 1 | 3.533002e-01 | 3.567144e-01 | 3.545436e-01 | lower_bound |
| 19 | (51, 1) | medium-angle | 0 | 3.542905e-01 | 3.575436e-01 | 3.545436e-01 | lower_bound |
| 20 | (51, 3) | medium-angle | 0 | 3.542905e-01 | 3.575436e-01 | 3.545436e-01 | lower_bound |
| 21 | (52, 11) | medium-angle | 0 | 3.542905e-01 | 3.575436e-01 | 3.545436e-01 | lower_bound |
| 22 | (52, 14) | medium-angle | 0 | 3.542905e-01 | 3.575436e-01 | 3.545436e-01 | lower_bound |
| 23 | (54, 21) | medium-angle | 0 | 3.542905e-01 | 3.575436e-01 | 3.545436e-01 | lower_bound |
| 24 | (54, 30) | medium-angle | 0 | 3.542905e-01 | 3.575436e-01 | 3.545436e-01 | lower_bound |

## Interpretation

This audit adds a scaled real-loss term to the lifted voltage-square
surrogate used by the BIM/SOCP finite master loop. The stronger
loss-weighted lifted surrogate remains bounded below by the SOCP
relaxation on the scoped 54-node candidate domain and produces
actual pruning. It is still not a full AC or MISOCP proof.
