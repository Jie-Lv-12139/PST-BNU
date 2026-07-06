# Leaf Relaxation Evidence Bundle

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `leaf_relaxation_evidence_bundle`
- limitation: `not a full solver-backed network SOCP relaxation`

## Component Gates

- spatial_coverage_status: `PASS`
- analytic_at_status: `PASS`
- edge_soc_conic_sweep_status: `PASS`

## Certificate

- leaf_count: `2`
- branch_box_count: `10`
- at_plane_count: `40`
- at_candidate_count: `273`
- edge_soc_closed_box_count: `10`
- edge_soc_max_strengthened_gap: `1.056e-08`
- edge_soc_min_gap_reduction: `2.783e-02`
- coverage_volume_gap: `0.000e+00`

## Interpretation

This bundle collects three local leaf-relaxation prerequisites for the
54-node case: spatial coverage, analytic AT envelope candidate checks,
and Edge-SOC conic support closure. PASS means these scoped local gates
are simultaneously satisfied. It is not a full solver-backed network
SOCP relaxation or a complete branch-and-cut proof.
