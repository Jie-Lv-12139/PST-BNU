# Edge SOC Cut Validity

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `edge_soc_cut_loop_validity_audit`
- limitation: `not a solver-backed SOCP proof`

## Certificate

- cut_count: `3`
- feasible_sample_count: `45`
- invalid_cut_count: `0`
- unseparated_source_count: `0`
- max_feasible_lhs: `-4.951e-08`
- min_source_violation: `2.138e-02`

## Interpretation

Every generated Edge-SOC cut is checked against sampled rank-one AC
edge points and against its own relaxed source point. PASS means no
sampled rank-one point violates the cuts and each source point is
separated. This is not a solver-backed SOCP proof or a node lower-bound
certificate.
