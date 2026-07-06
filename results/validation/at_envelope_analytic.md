# AT Envelope Analytic Candidate Audit

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `analytic_arctangent_envelope_candidates`
- limitation: `not a solver-backed AT/EC node cut`

## Certificate

- leaf_count: `2`
- branch_box_count: `10`
- plane_count: `40`
- candidate_count: `273`
- max_candidates_per_plane: `7`
- max_upper_violation: `0.000e+00`
- max_lower_violation: `0.000e+00`

## Interpretation

For each local AT plane, this audit checks corners, edge stationary
points, and the optional interior stationary point of atan2(s,c) minus
the affine plane. PASS strengthens the AT evidence beyond sampled grids,
but this is still not a solver-backed AT/EC node cut.
