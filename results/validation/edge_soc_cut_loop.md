# Edge SOC Cut Loop

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `finite_sample_edge_soc_cut_loop`
- limitation: `not a solver-backed SOCP proof`

## Certificate

- sample_count: `810`
- initial_violating_count: `516`
- final_uncut_violating_count: `0`
- cut_count: `3`
- iteration_count: `3`
- max_initial_residual: `1.239e+00`
- max_final_uncut_residual: `0.000e+00`

## Interpretation

A finite cloud of lifted edge points is separated iteratively. Each
new cut is generated from the currently worst sampled point that is
both SOC-violating and not yet cut. PASS means the finite sample cloud
has no remaining uncut SOC-violating point. This is not a
solver-backed SOCP proof or a full branch-and-cut implementation.
