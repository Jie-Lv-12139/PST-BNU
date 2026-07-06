# Edge SOC Node Bound Audit

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `finite_lp_edge_soc_node_bound`
- limitation: `not a full SOCP node lower-bound proof`

## Objective

- coefficients_cii_cjj_cij_sij: `(0.596, 0.404, -0.973, 0.125)`
- sense: `minimize`

## Summary

- box_count: `10`
- initial_cut_count: `3`
- strengthened_cut_count: `43`
- initial_vertex_count: `250`
- strengthened_vertex_count: `1104`
- initial_minimum: `-2.787417e-02`
- strengthened_minimum: `-1.055513e-08`
- bound_improvement: `2.787416e-02`
- initial_minimizer: `(0.810000, 1.210000, 1.010068, -0.130177)`
- strengthened_minimizer: `(1.084268, 1.210000, 1.147211, -0.147852)`

## Interpretation

This audit derives a diagnostic linear objective from the initial
worst LP vertex, then minimizes it over finite LP vertices induced
by box bounds and Edge-SOC cuts. PASS means the batch-strengthened
cut set raises this LP lower-bound surrogate. It does not replace
a solver-backed SOCP node lower-bound proof.
