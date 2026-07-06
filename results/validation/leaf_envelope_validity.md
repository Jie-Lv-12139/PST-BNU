# Leaf Envelope Validity

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `leaf_constant_bounds_for_at_ec_updates`
- limitation: `not an AT/EC cut implementation`

## Certificate

- coverage_status: `PASS`
- valid_leaf_count: `2`
- invalid_leaf_count: `0`
- valid_branch_box_count: `10`
- min_angle: `-0.39855138512140015`
- max_angle: `0.39895375714947934`
- issue_count: `0`

## Interpretation

The probe checks that spatial leaves use constant paired `cij` and
`sij` bounds with positive `cij` lower bounds, so arctangent-envelope
and edge-cut data can later be recomputed on leaf boxes. This is not
an AT/EC cut implementation and not a SOCP node-relaxation proof.
