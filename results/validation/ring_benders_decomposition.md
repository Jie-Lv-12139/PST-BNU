# Ring PST Benders Decomposition Progress

Status: PARTIAL

## Material Passport

- artifact_type: `validation_report`
- scope: `ring_pst_master_subproblem_cut_loop`
- limitation: `not_full_luo_mehrotra_closure`

## Summary

- architecture_status: `BENDERS_LOOP`
- best_tap: `-1`
- objective_value: `0.0142931211`
- lower_bound: `0.0134620810`
- gap: `8.310e-04`
- benders_gap_closed: `True`
- theory_closure_status: `NOT_FULL_KOCUK_LUO_SYMBOLIC_CLOSURE`
- first_selected_tap: `0`
- evaluated_taps: `(0, -1, 1, -2, 2, 3)`
- pst_on_ring: `True`
- aggregation_status: `worst_case_probability_aggregation`
- dual_row_status: `FINITE_DOMAIN_RAW_SYMBOLIC_MULTIPLIER_NODE_CUTS_NOT_FULL_KOCUK_LUO`
- dynamic_at_envelope_cut_loop: `DYNAMIC_AT_ENVELOPE_CUT_LOOP`

## Iteration Trace

| iter | tap | master_LB | oracle_LB | oracle_UB | incumbent | gap | cut_solves | separated_cuts | final_cut_viol | scenarios | scenario_agg | dual_leaves | dual_row_gap | cglp_cert_gap | symbolic_rows | raw_pst_rows | raw_loss_rows | raw_param_rows | raw_loss_param_rows | raw_pst_mult_rows | raw_pst_mult_active | raw_pst_mult_l1 | raw_pst_sym_rows | raw_pst_sym_l1 | raw_pst_sym_resid | raw_affine_mult_rows | raw_affine_mult_active | raw_affine_mult_l1 | raw_affine_mult_const_l1 | raw_affine_sym_rows | raw_affine_sym_const_l1 | raw_affine_sym_resid | raw_conic_sym_rows | raw_conic_sym_l1 | raw_conic_sym_const_l1 | raw_conic_sym_resid | raw_symbolic_piece_rows | raw_symbolic_replaced_affine | raw_symbolic_candidates | raw_symbolic_gap | raw_symbolic_node_cuts | raw_symbolic_node_gap | raw_inventory_rows | raw_unexported_rows | raw_dual_obj_gap | raw_affine_rows | raw_conic_rows | raw_recourse_unexported | raw_affine_resid | raw_conic_resid | row_mode | cut |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 1 | 0 | 0.0000000000 | 0.0137421770 | 0.0146665259 | 0 | 1.467e-02 | 14 | 18 | 0.000e+00 | 2 | worst_case_probability_aggregation | 38 | 7.900e-08 | 0.000e+00 | 38 | 114 | 38 | 190 | 38 | 190 | 114 | 3.256e+00 | 114 | 3.523e+00 | 1.172e-08 | 2065 | 2062 | 8.752e+02 | 3.711e+01 | 2062 | 3.711e+01 | 2.760e-08 | 114 | 3.743e+02 | 0.000e+00 | 5.906e-09 | 2176 | 114 | 38 | 2.982e-13 | 38 | 2.982e-13 | 2027 | 1913 | 0.000e+00 | 2065 | 114 | 0 | 2.760e-08 | 5.906e-09 | finite_domain_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 2 | -1 | 0.0020000000 | 0.0134620826 | 0.0142931211 | -1 | 1.229e-02 | 14 | 12 | 0.000e+00 | 2 | worst_case_probability_aggregation | 38 | 7.900e-08 | 0.000e+00 | 38 | 114 | 38 | 190 | 38 | 190 | 114 | 3.256e+00 | 114 | 3.523e+00 | 1.172e-08 | 2065 | 2062 | 8.752e+02 | 3.711e+01 | 2062 | 3.711e+01 | 2.760e-08 | 114 | 3.743e+02 | 0.000e+00 | 5.906e-09 | 2176 | 114 | 38 | 2.982e-13 | 38 | 2.982e-13 | 2027 | 1913 | 0.000e+00 | 2065 | 114 | 0 | 2.760e-08 | 5.906e-09 | finite_domain_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 3 | 1 | 0.0020000000 | 0.0188408486 | 0.0201404605 | -1 | 1.229e-02 | 32 | 48 | 0.000e+00 | 2 | worst_case_probability_aggregation | 33 | 2.247e-08 | 0.000e+00 | 33 | 99 | 33 | 165 | 33 | 165 | 99 | 3.176e+00 | 99 | 3.433e+00 | 3.050e-09 | 1801 | 1796 | 8.005e+02 | 3.491e+01 | 1796 | 3.491e+01 | 2.760e-08 | 99 | 3.269e+02 | 0.000e+00 | 8.684e-10 | 1895 | 99 | 33 | 2.982e-13 | 33 | 2.982e-13 | 1768 | 1669 | 0.000e+00 | 1801 | 99 | 0 | 2.760e-08 | 8.684e-10 | finite_domain_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 4 | -2 | 0.0040000000 | 0.0156106878 | 0.0164352354 | -1 | 1.029e-02 | 21 | 19 | 0.000e+00 | 2 | worst_case_probability_aggregation | 38 | 7.900e-08 | 0.000e+00 | 38 | 114 | 38 | 190 | 38 | 190 | 114 | 3.256e+00 | 114 | 3.523e+00 | 1.172e-08 | 2065 | 2062 | 8.752e+02 | 3.711e+01 | 2062 | 3.711e+01 | 2.760e-08 | 114 | 3.743e+02 | 0.000e+00 | 5.906e-09 | 2176 | 114 | 38 | 2.982e-13 | 38 | 2.982e-13 | 2027 | 1913 | 0.000e+00 | 2065 | 114 | 0 | 2.760e-08 | 5.906e-09 | finite_domain_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 5 | 2 | 0.0040000000 | 0.0253827786 | 0.0267142371 | -1 | 1.029e-02 | 35 | 65 | 1.167e-09 | 2 | worst_case_probability_aggregation | 33 | 2.247e-08 | 0.000e+00 | 33 | 99 | 33 | 165 | 33 | 165 | 99 | 3.176e+00 | 99 | 3.433e+00 | 3.050e-09 | 1801 | 1796 | 8.005e+02 | 3.491e+01 | 1796 | 3.491e+01 | 2.760e-08 | 99 | 3.269e+02 | 0.000e+00 | 8.684e-10 | 1895 | 99 | 33 | 2.982e-13 | 33 | 2.982e-13 | 1768 | 1669 | 0.000e+00 | 1801 | 99 | 0 | 2.760e-08 | 8.684e-10 | finite_domain_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 6 | 3 | 0.0060000000 | 0.0320349320 | 0.0343851076 | -1 | 8.293e-03 | 41 | 83 | 3.551e-10 | 2 | worst_case_probability_aggregation | 26 | 9.978e-09 | 1.735e-18 | 26 | 78 | 26 | 130 | 26 | 130 | 78 | 2.990e+00 | 78 | 3.213e+00 | 1.564e-09 | 1421 | 1418 | 6.920e+02 | 3.013e+01 | 1418 | 3.013e+01 | 1.564e-09 | 78 | 2.577e+02 | 0.000e+00 | 6.978e-10 | 1496 | 78 | 26 | 2.982e-13 | 26 | 2.982e-13 | 1395 | 1317 | 0.000e+00 | 1421 | 78 | 0 | 1.564e-09 | 6.978e-10 | finite_domain_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |

## Interpretation

This is a real master-subproblem cut loop for the ring PST demo: the
master solves over one-hot tap variables and eta, each selected tap
calls the solver-backed Kocuk-style spatial BNB oracle with a dynamic
AT envelope cut loop (`separated_cuts`) before branching, and an
Luo-Mehrotra-style single-scenario CGLP cut is added before the next
master solve.
When `scenarios` is greater than one, the same physical ring PST
recourse is copied over finite-support scenario labels and aggregated
through Luo-Mehrotra worst-case probabilities; this exercises the
paper's aggregation row without adding another physical patch.
The CGLP rows now use audited SOCP dual objective rows from solved
spatial leaves; in finite-domain parametric mode each tap gets its
own local one-hot leaf region before the CGLP projection.
Each dual objective row is recorded as a perspective leaf-epigraph
symbolic row of the form eta >= theta_leaf * y_t; this is still not
a raw AC/SOCP constraint multiplier row.
The trace also counts raw PST-dependent balance and loss epigraph dual rows extracted
from the solved SOCP nodes as a prerequisite for raw multiplier cuts.
`raw_pst_mult_rows` and `raw_pst_mult_l1` audit the contribution of those
finite-domain `W x >= r - T y` rows after applying their solver multipliers;
this is still a contribution audit, not the final symbolic master cut.
`raw_pst_sym_rows` and `raw_pst_sym_l1` expose raw PST symbolic master-row candidates
of the form lambda * (r - T y), with
`raw_pst_sym_resid` auditing the source row activity.
`raw_affine_mult_rows`, `raw_affine_mult_l1`, and `raw_affine_mult_const_l1`
add a raw affine multiplier contribution audit for every exported non-SOC
affine recourse row; this is recourse-row multiplier evidence, not yet a
complete symbolic parametric master cut.
`raw_affine_sym_rows` and `raw_affine_sym_const_l1` expose raw affine symbolic constant-row candidates
of the form lambda * b for non-SOC rows that do not carry a first-stage
technology coefficient.
`raw_conic_sym_rows`, `raw_conic_sym_l1`, and `raw_conic_sym_const_l1`
expose raw conic symbolic support-row candidates from SOC dual vectors
applied to the exported `SOC(t, x)` row representation.
`raw_symbolic_piece_rows`, `raw_symbolic_replaced_affine`, and
`raw_symbolic_candidates` assemble the raw PST, affine, and conic
symbolic pieces into leaf-level raw symbolic multiplier candidates.
The PST parametric symbolic rows replace their fixed-y affine source
rows in this raw symbolic multiplier objective reconstruction audit;
`raw_symbolic_gap` is the audited gap to the solver dual objective.
In finite-domain local-region mode, raw symbolic multiplier node cuts feed the CGLP
after fixed-tap local-region normalization; `raw_symbolic_node_cuts` counts
those rows and `raw_symbolic_node_gap` audits the raw symbolic value at the
fixed-tap leaf before normalization.
all solver constraints audited at each leaf are also counted in
`raw_inventory_rows`; `raw_unexported_rows` is the explicit backlog
not yet converted into Luo-Mehrotra symbolic multiplier cuts.
The `raw_dual_obj_gap` column audits raw multiplier dual objective reconstruction
against the solver-backed leaf dual objective before any master cut claim.
The trace also exports non-SOC affine recourse rows and SOC conic recourse rows
from the raw solver constraints; `raw_recourse_unexported` is zero only for
this fixed-leaf recourse-row export, not for symbolic master-cut closure.
The PST-dependent balance/loss rows are also exported as finite-domain
`W x >= r - T y` rows; the broader recourse-row export is fixed-leaf evidence,
not yet a complete symbolic master-cut export.
The trace records a CGLP multiplier-certificate residual for those
local-region projections.
It is still PARTIAL because those rows are not yet symbolic parametric multiplier rows
for every PST-dependent AC/SOCP constraint, and the
complete Kocuk/Luo symbolic closure is not implemented even when the
numerical Benders gap is closed on a stronger demo trace.
