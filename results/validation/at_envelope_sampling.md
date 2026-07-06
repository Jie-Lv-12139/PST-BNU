# AT Envelope Sampling

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `sampled_arctangent_envelope_planes`
- limitation: `not a SOCP node-relaxation proof`

## Certificate

- leaf_count: `2`
- branch_box_count: `10`
- plane_count: `40`
- sample_count: `2250`
- max_upper_violation: `0.000e+00`
- max_lower_violation: `0.000e+00`

## Interpretation

The probe generates local upper and lower arctangent-envelope planes
for certified spatial leaf boxes and validates them on sampled grids.
This is not a SOCP node-relaxation proof and not a dual lower-bound
cut; it is numerical evidence for the local AT envelope construction.
