# Parametric OBBT Validation

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `parametric_obbt_dual_cut_generation`
- conic_scope: `toy_soc_parametric_obbt_dual_validation`
- limitation: `AC SOCP integration remains the next layer`

## Generated Linear Cuts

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


## Generated SOC Cuts

### Soc Lower Cut

- sense: `lower`
- variable: `z`
- bound_coefficients: `(-2.0, 1.0)`
- bound_constant: `1.0000000000`
- r_coefficients: `(2.0, -1.0)`
- q_coefficients: `(1.0, 0.0, 0.0)`
- rhs: `1.0000000000`
- source_dual_status: `soc_dual_certificate`

### Soc Upper Cut

- sense: `upper`
- variable: `z`
- bound_coefficients: `(1.0, -1.0)`
- bound_constant: `5.0000000000`
- r_coefficients: `(1.0, -1.0)`
- q_coefficients: `(-1.0, 0.0, 0.0)`
- rhs: `-5.0000000000`
- source_dual_status: `soc_dual_certificate`


## All-y Validity

- binary_y_vectors_checked: `4`
- feasible_points_checked: `12`
- lower_cut_valid_all_y: `True`
- upper_cut_valid_all_y: `True`

## Toy Conic All-y Validity

- binary_y_vectors_checked: `4`
- conic_feasible_points_checked: `20`
- soc_points_feasible: `True`
- soc_lower_cut_valid_all_y: `True`
- soc_upper_cut_valid_all_y: `True`
- soc_primal_lower_matches_cut_all_y: `True`
- soc_primal_upper_matches_cut_all_y: `True`

## Luo-Mehrotra Recourse Link

- recourse_dual_uses_parametric_cut: `True`
- recourse_coefficients: `(-2.0, 1.0)`
- recourse_constant: `1.0000000000`

## Interpretation

This report verifies the planned pOBBT object directly: OBBT dual
certificates, including explicit SOC-dual certificates, generate lower
and upper affine bounds. Each bound is stored as `R y + Q x >= s`,
and the resulting `Q x >= s - R y` row contributes through its dual
multiplier to a recourse lower bound.
