# Edge SOC Cut Sanity

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `edge_soc_separating_plane_sanity`
- limitation: `not yet added to a solver loop`

## Certificate

- feasible_sample_count: `27`
- max_feasible_lhs: `-8.236e-03`
- violation_at_source: `5.667e-01`
- source_point: `(0.81, 0.81, 1.3313795220037954, 0.3502906960413364)`

## Cut

- coef_cii: `-0.5`
- coef_cjj: `-0.5`
- coef_cij: `0.967087467698`
- coef_sij: `0.254444158554`
- rhs: `0`

## Interpretation

The separator maps the Edge-SOC condition into a standard SOC and
uses the violated direction to form a supporting half-space. Sampled
rank-one AC points satisfy the cut, while the relaxed source point is
separated. This is a cut-validity sanity check, not yet added to a
solver loop or branch-and-cut lower-bound proof.
