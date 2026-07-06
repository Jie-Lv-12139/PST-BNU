# Edge SOC Sampling

Status: ANALYZED

## Material Passport

- artifact_type: `validation_report`
- scope: `sampled_edge_soc_leaf_boxes`
- limitation: `not an Edge-Cut implementation`

## Certificate

- leaf_count: `2`
- branch_box_count: `10`
- sample_count: `810`
- max_violation: `1.239e+00`
- worst_point: `(0.81, 0.81, 1.3313795220037954, 0.3502906960413364)`

## Interpretation

The probe samples certified spatial leaf boxes against the Edge-SOC
condition `cij^2+sij^2 <= cii*cjj`. It is not an Edge-Cut
implementation and not a SOCP lower-bound proof; it identifies how
much a relaxed leaf box can violate the SOC before constraints are added.
