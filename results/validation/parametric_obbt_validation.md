# Parametric OBBT Validation

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `parametric_obbt_dual_cut_generation`
- limitation: `toy linear-conic evidence before AC SOCP integration`

## Generated Cuts

### Lower Cut

- sense: `lower`
- variable: `z`
- bound_coefficients: `(-2.0, 1.0)`
- bound_constant: `1.0000000000`
- r_coefficients: `(2.0, -1.0)`
- q_coefficients: `(1.0,)`
- rhs: `1.0000000000`
- source_dual_status: `optimal`

### Upper Cut

- sense: `upper`
- variable: `z`
- bound_coefficients: `(1.0, -1.0)`
- bound_constant: `5.0000000000`
- r_coefficients: `(1.0, -1.0)`
- q_coefficients: `(-1.0,)`
- rhs: `-5.0000000000`
- source_dual_status: `optimal`


## All-y Validity

- binary_y_vectors_checked: `4`
- feasible_points_checked: `12`
- lower_cut_valid_all_y: `True`
- upper_cut_valid_all_y: `True`

## Luo-Mehrotra Recourse Link

- recourse_dual_uses_parametric_cut: `True`
- recourse_coefficients: `(-2.0, 1.0)`
- recourse_constant: `1.0000000000`

## Interpretation

This report verifies the planned pOBBT object directly: OBBT dual
certificates generate lower and upper affine bounds, each bound is
stored as `R y + Q x >= s`, and the resulting `Q x >= s - R y` row
contributes through its dual multiplier to a recourse lower bound.
