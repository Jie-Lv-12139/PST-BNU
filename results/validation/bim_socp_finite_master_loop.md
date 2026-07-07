# BIM SOCP Finite Master Loop

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `case54_bim_socp_lower_bound_master_loop`
- limitation: `valid but weak lower-bound loop; not a full MISOCP branch-and-cut proof`

## Summary

- candidate_count: `16`
- evaluated_count: `16`
- pruned_count: `0`
- best_site: `(51, 1)`
- best_size_name: `small-angle`
- best_tap: `0`
- best_objective: `3.545355e-01`
- exhaustive_objective: `3.545355e-01`
- optimality_gap: `0.000000e+00`
- initial_lower_bound: `2.763572e-02`
- initial_master_gap: `3.268998e-01`

## Trace

| iter | site | size | tap | lower_bound | ac_objective | incumbent | cut |
| ---: | --- | --- | ---: | ---: | ---: | ---: | --- |
| 1 | (51, 1) | small-angle | 0 | 2.763572e-02 | 3.545355e-01 | 3.545355e-01 | incumbent |
| 2 | (51, 3) | small-angle | 0 | 2.763572e-02 | 3.545355e-01 | 3.545355e-01 | lower_bound |
| 3 | (51, 1) | small-angle | 1 | 2.963572e-02 | 3.561306e-01 | 3.545355e-01 | lower_bound |
| 4 | (51, 3) | small-angle | 1 | 2.963572e-02 | 3.561743e-01 | 3.545355e-01 | lower_bound |
| 5 | (51, 3) | small-angle | -1 | 2.963572e-02 | 3.561726e-01 | 3.545355e-01 | lower_bound |
| 6 | (51, 1) | small-angle | -1 | 2.963572e-02 | 3.561332e-01 | 3.545355e-01 | lower_bound |
| 7 | (51, 1) | medium-angle | 0 | 3.063572e-02 | 3.575355e-01 | 3.545355e-01 | lower_bound |
| 8 | (51, 3) | medium-angle | 0 | 3.063572e-02 | 3.575355e-01 | 3.545355e-01 | lower_bound |
| 9 | (51, 3) | medium-angle | -1 | 3.263570e-02 | 3.580882e-01 | 3.545355e-01 | lower_bound |
| 10 | (51, 3) | medium-angle | 1 | 3.263572e-02 | 3.580915e-01 | 3.545355e-01 | lower_bound |
| 11 | (51, 1) | medium-angle | -1 | 3.263572e-02 | 3.579264e-01 | 3.545355e-01 | lower_bound |
| 12 | (51, 1) | medium-angle | 1 | 3.263572e-02 | 3.579212e-01 | 3.545355e-01 | lower_bound |
| 13 | (51, 3) | medium-angle | 2 | 3.463572e-02 | 3.557958e-01 | 3.545355e-01 | lower_bound |
| 14 | (51, 3) | medium-angle | -2 | 3.463572e-02 | 3.557899e-01 | 3.545355e-01 | lower_bound |
| 15 | (51, 1) | medium-angle | 2 | 3.463572e-02 | 3.551244e-01 | 3.545355e-01 | lower_bound |
| 16 | (51, 1) | medium-angle | -2 | 3.463572e-02 | 3.551352e-01 | 3.545355e-01 | lower_bound |

## Interpretation

This audit replays a finite master loop ordered by solver-backed
BIM/SOCP lower bounds. Each selected candidate is evaluated with
the near-AC lifted objective to update an incumbent. On this
small 54-node domain the lower bounds are valid but weak, so the
loop proves finite-domain closure without pruning candidates.
