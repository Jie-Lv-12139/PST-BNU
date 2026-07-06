# Spatial Tree Coverage

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `constant_box_spatial_leaf_cover`
- limitation: `not a SOCP node-relaxation proof`

## Certificate

- leaf_count: `2`
- root_volume: `0.0052521875`
- leaf_volume: `0.0052521875`
- volume_gap: `0.000e+00`
- has_overlap: `False`
- all_inside_root: `True`
- same_dimensions: `True`
- max_depth: `1`

## Interpretation

The probe certifies that the current spatial split replaces a parent
constant `c/s` box with leaf boxes whose volume covers the parent box
without positive-volume interior overlap. This is not a SOCP
node-relaxation proof; it is the geometric prerequisite for later
solver-backed leaf relaxations and disjunctive cuts.
