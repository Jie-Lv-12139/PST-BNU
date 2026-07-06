# Descriptor Separation Step

Status: IMPROVED

## Material Passport

- artifact_type: `validation_report`
- scope: `descriptor_separation_step`
- limitation: `not a closed branch-and-cut loop`

## Metrics

- box_count: `10`
- initial_cut_count: `43`
- added_cut_count: `10`
- final_cut_count: `53`
- initial_lp_vertex_count: `1104`
- after_step_lp_vertex_count: `1230`
- initial_violating_vertex_count: `1044`
- after_step_violating_vertex_count: `1170`
- initial_max_residual: `2.598871e-02`
- after_step_max_residual: `2.187900e-02`

## Interpretation

One solver-neutral separation rehearsal adds at most one Edge-SOC descriptor
per case54 leaf-edge box. It improves the finite LP residual certificate,
but residual-violating vertices remain; a closed branch-and-cut loop is
still future work.
