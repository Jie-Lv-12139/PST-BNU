# BIM SOCP Siting Sizing Lower Bound

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `case54_bim_socp_siting_sizing_lower_bound`
- limitation: `not a full siting/sizing MISOCP proof`

## Summary

- candidate_count: `16`
- pass_count: `16`
- min_candidate_gap: `3.204887e-01`
- best_ac_master_objective: `3.545355e-01`
- best_socp_master_objective: `2.763572e-02`
- max_power_balance_residual: `9.662141e-12`
- max_soc_violation: `0.000000e+00`

## Candidate Table

| site | size | tap | ac | socp | gap | ac_master | socp_master |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: |
| (51, 1) | small-angle | -1 | converged | PASS | 3.264975e-01 | 3.561332e-01 | 2.963572e-02 |
| (51, 1) | small-angle | 0 | converged | PASS | 3.268998e-01 | 3.545355e-01 | 2.763572e-02 |
| (51, 1) | small-angle | 1 | converged | PASS | 3.264949e-01 | 3.561306e-01 | 2.963572e-02 |
| (51, 1) | medium-angle | -2 | converged | PASS | 3.204995e-01 | 3.551352e-01 | 3.463572e-02 |
| (51, 1) | medium-angle | -1 | converged | PASS | 3.252907e-01 | 3.579264e-01 | 3.263572e-02 |
| (51, 1) | medium-angle | 0 | converged | PASS | 3.268998e-01 | 3.575355e-01 | 3.063572e-02 |
| (51, 1) | medium-angle | 1 | converged | PASS | 3.252855e-01 | 3.579212e-01 | 3.263572e-02 |
| (51, 1) | medium-angle | 2 | converged | PASS | 3.204887e-01 | 3.551244e-01 | 3.463572e-02 |
| (51, 3) | small-angle | -1 | converged | PASS | 3.265369e-01 | 3.561726e-01 | 2.963572e-02 |
| (51, 3) | small-angle | 0 | converged | PASS | 3.268998e-01 | 3.545355e-01 | 2.763572e-02 |
| (51, 3) | small-angle | 1 | converged | PASS | 3.265386e-01 | 3.561743e-01 | 2.963572e-02 |
| (51, 3) | medium-angle | -2 | converged | PASS | 3.211542e-01 | 3.557899e-01 | 3.463572e-02 |
| (51, 3) | medium-angle | -1 | converged | PASS | 3.254525e-01 | 3.580882e-01 | 3.263570e-02 |
| (51, 3) | medium-angle | 0 | converged | PASS | 3.268998e-01 | 3.575355e-01 | 3.063572e-02 |
| (51, 3) | medium-angle | 1 | converged | PASS | 3.254558e-01 | 3.580915e-01 | 3.263572e-02 |
| (51, 3) | medium-angle | 2 | converged | PASS | 3.211601e-01 | 3.557958e-01 | 3.463572e-02 |

## Interpretation

This audit extends the voltage-square lower-bound check from fixed
tap to a finite 54-node PST site, size, and tap domain. PASS means
every candidate's BIM/SOCP optimum is no larger than the matching
near-AC lifted voltage objective, and the same relation holds for
the best finite master objective after install and tap penalties.
It is not a full siting/sizing MISOCP proof.
