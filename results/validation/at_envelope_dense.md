# AT Envelope Dense Sweep

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `dense_arctangent_envelope_sweep`
- limitation: `not an analytic global AT/EC proof`

## Certificate

- leaf_count: `2`
- branch_box_count: `10`
- samples_per_axis: `41`
- sample_count: `16810`
- plane_count: `40`
- max_upper_violation: `0.000e+00`
- max_lower_violation: `0.000e+00`

## Interpretation

This dense sweep reruns the local arctangent-envelope validation on
all certified 54-node leaf branch boxes with a higher grid density.
It strengthens the numerical AT evidence but is not an analytic
global AT/EC proof or a solver-backed node relaxation.
