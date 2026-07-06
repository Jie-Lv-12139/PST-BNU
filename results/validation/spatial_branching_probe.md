# Spatial Branching Probe

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `kocuk_spatial_branch_rule_kernel`
- limitation: `not a solver-backed branch-and-cut proof`

## Decision

- point_count: `5`
- branch_id: `5`
- variable: `sij_5`
- split_value: `0.0004316632`
- angle_residual: `5.000e-02`
- c_margin: `2.500e-01`
- s_margin: `3.500e-01`

## Interpretation

This probe exercises the Kocuk-style spatial branching kernel: choose
the largest arctangent residual, then split the wider interior margin
between `c_ij` and `s_ij`. It is not a solver-backed branch-and-cut
proof because no SOCP node relaxation or lower-bound dual cut is solved.
