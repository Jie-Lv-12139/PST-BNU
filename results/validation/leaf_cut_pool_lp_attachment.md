# Leaf Cut Pool LP Attachment

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `leaf_cut_pool_lp_attachment`
- limitation: `not a full residual closure or solver callback test`

## Metrics

- box_count: `10`
- edge_descriptor_count: `43`
- unattached_lp_vertex_count: `160`
- attached_lp_vertex_count: `1104`
- objective_coefficients: `(0.500000, 0.500000, -0.967087, -0.254444)`
- conic_support_lower_bound: `0.000000e+00`
- unattached_minimum: `-5.666899e-01`
- attached_minimum: `-6.142365e-10`
- unattached_gap: `5.666899e-01`
- attached_gap: `6.142365e-10`
- bound_improvement: `5.666899e-01`
- max_attached_soc_residual: `2.598871e-02`
- attached_violating_vertex_count: `1044`

## Interpretation

The exported Edge-SOC descriptors are loaded as LP rows through the generic
descriptor adapter. They close this diagnostic support-bound gap to numerical
tolerance, but residual-violating LP vertices remain, so this is not a full
node-relaxation or callback proof.
