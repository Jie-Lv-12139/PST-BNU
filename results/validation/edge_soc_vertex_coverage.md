# Edge SOC Vertex Coverage

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `finite_edge_soc_leaf_box_vertices`
- limitation: `not a solver-backed SOCP proof`

## Certificate

- box_count: `10`
- vertex_count: `160`
- initial_violating_count: `100`
- final_uncut_vertex_count: `0`
- cut_count: `3`
- max_vertex_residual: `1.239e+00`

## Interpretation

Each certified leaf-edge lifted box contributes all endpoint vertices.
The current Edge-SOC cut loop is run on this finite vertex cloud.
PASS means no SOC-violating vertex remains uncut. This is not a
solver-backed SOCP proof or a full node lower-bound certificate.
