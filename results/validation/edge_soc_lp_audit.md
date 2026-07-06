# Edge SOC LP Vertex Audit

Status: LIMIT

## Material Passport

- artifact_type: `validation_report`
- scope: `finite_lp_vertex_edge_soc_gap`
- limitation: `not a full SOCP lower-bound proof`

## Certificate

- box_count: `10`
- original_vertex_count: `160`
- lp_vertex_count: `250`
- violating_lp_vertex_count: `190`
- cut_count: `3`
- max_original_vertex_residual: `1.239e+00`
- max_lp_vertex_residual: `5.708e-02`

## Interpretation

The current Edge-SOC cut loop closes the original lifted box vertices,
then this audit enumerates finite LP-relaxation vertices induced by
the same box bounds and generated cuts. LIMIT means remaining LP
vertices still have positive Edge-SOC residual. This quantifies the
gap before a full solver-backed conic lower-bound proof.
