# Leaf Cut Pool Descriptor Audit

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `leaf_cut_pool_descriptor_audit`
- limitation: `not a solver callback test`

## Metrics

- total_cut_count: `83`
- at_cut_count: `40`
- edge_soc_cut_count: `43`
- checked_at_point_count: `273`
- checked_edge_soc_point_count: `27`
- max_at_lhs_minus_rhs: `0.000000e+00`
- max_edge_soc_lhs_minus_rhs: `0.000000e+00`
- sense_violation_count: `0`

## Interpretation

The exported affine descriptors use a unified `lhs - rhs <= 0` convention.
AT cuts are checked on analytic arctangent candidate points, while Edge-SOC
cuts are checked on rank-one AC edge samples. This is a sign and descriptor
validity gate before attaching the cuts to a solver.
