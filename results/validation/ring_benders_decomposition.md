# Ring PST Benders Decomposition Progress

Status: PARTIAL

## Material Passport

- artifact_type: `validation_report`
- scope: `ring_pst_master_subproblem_cut_loop`
- limitation: `not_full_luo_mehrotra_closure`

## Summary

- architecture_status: `BENDERS_LOOP`
- bnu_connection_status: `SELECTED_TAP_BNU_CUTS_DRIVE_MASTER_WITH_COMPLEMENT_FLOOR_NOT_FULL_PARAMETRIC`
- oracle_call_policy: `MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION`
- bnu_cuts_drive_master: `True`
- cglp_cuts_drive_master: `True`
- validated_fallback_cut_count: `0`
- best_tap: `-1`
- objective_value: `0.0127692433`
- lower_bound: `0.0127524873`
- gap: `1.676e-05`
- benders_gap_closed: `True`
- theory_closure_status: `NOT_FULL_KOCUK_LUO_SYMBOLIC_CLOSURE`
- final_master_selected_tap: `-1`
- final_master_eta: `0.0127524873`
- final_master_y: `(0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0)`
- final_master_cut_rows: `13`
- final_master_active_cuts: `1`
- final_master_cut_viol: `0.000e+00`
- final_master_min_cut_slack: `0.000e+00`
- first_selected_tap: `6`
- evaluated_taps: `(6, 5, 4, 3, 2, 1, 0, -1, -2, -3, -4, -6, -5)`
- pst_on_ring: `True`
- aggregation_status: `worst_case_probability_aggregation`
- scenario_load_multipliers: `(0.95, 1.05)`
- scenario_cut_values: `(0.0111649524, 0.0134328593); (0.0117187745, 0.0134422881); (0.0135073511, 0.0158024245); (0.0167452384, 0.018015229); (0.0169433486, 0.0192703103); (0.0214794098, 0.0238400748); (0.0228439776, 0.0240867746); (0.0271103061, 0.0295053958); (0.0300190706, 0.0312330171); (0.0338364853, 0.0362688426); (0.0382603152, 0.0394447095); (0.0416541373, 0.0441251118); (0.0505542932, 0.0530653001)`
- scenario_cut_oracle_lower_status: `PASS`
- scenario_cut_oracle_lower_slack_range: `[1.392e-10, 9.475e-09]`
- scenario_cut_oracle_lower_violation_max: `0.000e+00`
- dual_row_status: `SELECTED_TAP_RAW_SYMBOLIC_MULTIPLIER_NODE_ROWS_WITH_COMPLEMENT_FLOOR_NOT_FULL_KOCUK_LUO`
- second_stage_oracle_status: `PASS`
- second_stage_oracle_solved_nodes: `1`
- second_stage_scenario_oracle_count: `26`
- second_stage_scenario_oracle_widths: `2`
- second_stage_scenario_oracle_status: `PASS`
- second_stage_scenario_oracle_solved_nodes: `1`
- bnu_tap_domain_status: `SELECTED_TAP_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC, SELECTED_TAP_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC`
- bnu_tap_count: `13`
- bnu_covered_taps: `1`
- bnu_missing_taps: `12`
- raw_symbolic_projection_status: `ALL_RAW_SYMBOLIC_ROWS_PROJECTED_OR_REPLACED_NOT_FULL_PARAMETRIC`
- kocuk_callback_policy: `KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY`
- three_cycle_callback_scheduler: `KOCUK_DETECTED_THREE_CYCLE_CALLBACK_SCHEDULER`
- detected_three_cycles: `1`
- scheduled_three_cycles: `1`
- sdp_cycle_callback_scheduler: `KOCUK_DETECTED_SUPPORTED_SDP_CYCLE_CALLBACK_SCHEDULER`
- detected_sdp_cycles: `1`
- scheduled_sdp_cycles: `1`
- kocuk_cycle_family_scheduler: `KOCUK_DETECTED_SUPPORTED_CYCLE_FAMILY_SCHEDULER_PARTIAL_NETWORK`
- supported_kocuk_cycle_family_lengths: `3`
- detected_kocuk_cycle_families: `1`
- scheduled_kocuk_cycle_families: `1`
- unsupported_kocuk_cycle_families: `0`
- cycle_mccormick_sep_loop: `KOCUK_SEP_M_CYCLE_CUT_LOOP`
- cycle_sdp_sep_loop: `KOCUK_SEP_S_CYCLE_SDP_CUT_LOOP`
- cycle_sdp_supported_cycle_family: `all_simple_cycles`
- cycle_sdp_supported_cycle_lengths: `3`
- cycle_ms_sep_loop: `KOCUK_SEP_MS_CYCLE_MCCORMICK_SDP_CUT_LOOP`
- obbt_bound_tightening: `KOCUK_OPTIMIZATION_AND_DUAL_BASED_BOUND_TIGHTENING`
- obbt_dual_improvement: `KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT`
- dynamic_at_envelope_cut_loop: `DYNAMIC_AT_ENVELOPE_CUT_LOOP`

## Finite-Domain BNU Audit

- finite_domain_bnu_audit_status: `FINITE_DOMAIN_ALL_TAPS_IN_BNU_CGLP_NOT_FULL_KOCUK_LUO`
- finite_domain_bnu_audit_selected_tap: `-1`
- finite_domain_bnu_audit_tap_coverage: `13/13`
- finite_domain_bnu_audit_missing_taps: `0`
- finite_domain_bnu_audit_row_mode: `finite_domain_raw_symbolic_multiplier_node_rows`
- finite_domain_bnu_audit_leaves: `13`
- finite_domain_bnu_audit_dual_leaves: `13`
- finite_domain_bnu_audit_missing_dual_leaves: `0`
- finite_domain_bnu_audit_partition_status: `PASS`
- finite_domain_bnu_audit_partition_leaves: `13`
- finite_domain_bnu_audit_partition_gap: `0.000e+00`
- finite_domain_bnu_audit_partition_depth: `0`
- finite_domain_bnu_audit_dual_rows: `13`
- finite_domain_bnu_audit_cglp_certificates: `13`
- finite_domain_bnu_audit_cglp_cert_gap: `0.000e+00`

## Iteration Trace

| iter | tap | master_LB | master_cut_rows | master_active_cuts | master_cut_viol | master_min_cut_slack | oracle_LB | oracle_UB | incumbent | gap | cut_solves | separated_cuts | detected_cycles | scheduled_cycles | detected_sdp_cycles | scheduled_sdp_cycles | detected_kocuk_cycle_families | scheduled_kocuk_cycle_families | unsupported_kocuk_cycle_families | cycle_sep_cuts | cycle_sdp_sep_cuts | cycle_ms_sep_cuts | final_cut_viol | final_cycle_sep_viol | final_cycle_sdp_sep_viol | final_cycle_ms_sep_viol | scenarios | scenario_agg | dual_leaves | bnu_tap_status | bnu_taps | bnu_covered_taps | bnu_missing_taps | bnu_leaf_status | bnu_leaves | bnu_dual_leaves | bnu_missing_leaves | bnu_partition_status | bnu_partition_leaves | bnu_partition_gap | bnu_partition_depth | dual_row_gap | cglp_cert_gap | symbolic_rows | raw_pst_rows | raw_loss_rows | raw_param_rows | raw_loss_param_rows | raw_pst_mult_rows | raw_pst_mult_active | raw_pst_mult_l1 | raw_pst_sym_rows | raw_pst_sym_l1 | raw_pst_sym_resid | raw_affine_mult_rows | raw_affine_mult_active | raw_affine_mult_l1 | raw_affine_mult_const_l1 | raw_affine_sym_rows | raw_affine_sym_const_l1 | raw_affine_sym_resid | raw_conic_sym_rows | raw_conic_sym_l1 | raw_conic_sym_const_l1 | raw_conic_sym_resid | raw_symbolic_piece_rows | raw_symbolic_replaced_affine | raw_symbolic_source_rows | raw_symbolic_projected_rows | raw_symbolic_replaced_rows | raw_symbolic_unaccounted_rows | raw_symbolic_candidates | raw_symbolic_gap | raw_symbolic_node_cuts | raw_symbolic_node_gap | raw_symbolic_coverage | raw_symbolic_covered_rows | raw_symbolic_uncovered_rows | raw_inventory_rows | raw_unexported_rows | raw_dual_obj_gap | raw_affine_rows | raw_conic_rows | raw_recourse_unexported | raw_affine_resid | raw_conic_resid | row_mode | cut |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 6 | 0.0000000000 | 0 | 0 | 0.000e+00 | 0.000e+00 | 0.0523120050 | 0.0524467386 | 6 | 5.245e-02 | 3 | 7 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 2 | 4 | 2.372e-11 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 1 | SELECTED_TAP_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC | 13 | 1 | 12 | SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 1 | 1 | 0 | PASS | 1 | 0.000e+00 | 0 | 3.362e-09 | 0.000e+00 | 1 | 3 | 1 | 5 | 1 | 5 | 3 | 2.518e-02 | 3 | 2.518e-02 | 8.748e-10 | 60 | 60 | 1.534e+01 | 1.341e-01 | 60 | 1.341e-01 | 8.748e-10 | 3 | 1.146e+01 | 0.000e+00 | 2.776e-10 | 63 | 3 | 66 | 63 | 3 | 0 | 1 | 0.000e+00 | 1 | 6.939e-18 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 63 | 0 | 59 | 56 | 0.000e+00 | 60 | 3 | 0 | 8.748e-10 | 2.776e-10 | selected_tap_raw_symbolic_multiplier_node_rows_with_complement_floor | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 2 | 5 | 0.0000000000 | 1 | 1 | 0.000e+00 | 0.000e+00 | 0.0433838266 | 0.0435136599 | 5 | 4.351e-02 | 3 | 7 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 2 | 4 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 1 | SELECTED_TAP_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC | 13 | 1 | 12 | SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 1 | 1 | 0 | PASS | 1 | 0.000e+00 | 0 | 2.570e-09 | 3.469e-18 | 1 | 3 | 1 | 5 | 1 | 5 | 3 | 2.482e-02 | 3 | 2.482e-02 | 6.505e-10 | 60 | 60 | 1.508e+01 | 1.363e-01 | 60 | 1.363e-01 | 6.505e-10 | 3 | 1.146e+01 | 0.000e+00 | 1.992e-10 | 63 | 3 | 66 | 63 | 3 | 0 | 1 | 0.000e+00 | 1 | 0.000e+00 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 63 | 0 | 59 | 56 | 0.000e+00 | 60 | 3 | 0 | 6.505e-10 | 1.992e-10 | selected_tap_raw_symbolic_multiplier_node_rows_with_complement_floor | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 3 | 4 | 0.0000000000 | 2 | 2 | 0.000e+00 | 0.000e+00 | 0.0355391359 | 0.0356574832 | 4 | 3.566e-02 | 3 | 7 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 2 | 4 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 1 | SELECTED_TAP_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC | 13 | 1 | 12 | SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 1 | 1 | 0 | PASS | 1 | 0.000e+00 | 0 | 8.153e-10 | 0.000e+00 | 1 | 3 | 1 | 5 | 1 | 5 | 3 | 2.449e-02 | 3 | 2.449e-02 | 2.081e-10 | 60 | 60 | 1.481e+01 | 1.374e-01 | 60 | 1.374e-01 | 2.081e-10 | 3 | 1.147e+01 | 0.000e+00 | 6.952e-11 | 63 | 3 | 66 | 63 | 3 | 0 | 1 | 0.000e+00 | 1 | 0.000e+00 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 63 | 0 | 59 | 56 | 0.000e+00 | 60 | 3 | 0 | 2.081e-10 | 6.952e-11 | selected_tap_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 4 | 3 | 0.0078292250 | 3 | 1 | 0.000e+00 | 0.000e+00 | 0.0287868694 | 0.0288870765 | 3 | 2.106e-02 | 4 | 7 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 3 | 5 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 1 | SELECTED_TAP_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC | 13 | 1 | 12 | SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 1 | 1 | 0 | PASS | 1 | 0.000e+00 | 0 | 4.811e-10 | 0.000e+00 | 1 | 3 | 1 | 5 | 1 | 5 | 3 | 2.417e-02 | 3 | 2.417e-02 | 1.187e-10 | 61 | 61 | 1.454e+01 | 1.373e-01 | 61 | 1.373e-01 | 1.187e-10 | 3 | 1.145e+01 | 0.000e+00 | 5.619e-11 | 64 | 3 | 67 | 64 | 3 | 0 | 1 | 3.469e-18 | 1 | 0.000e+00 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 64 | 0 | 60 | 57 | 0.000e+00 | 61 | 3 | 0 | 1.187e-10 | 5.619e-11 | selected_tap_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 5 | 2 | 0.0078292250 | 4 | 1 | 0.000e+00 | 0.000e+00 | 0.0231318766 | 0.0232092795 | 2 | 1.538e-02 | 3 | 6 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 2 | 4 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 1 | SELECTED_TAP_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC | 13 | 1 | 12 | SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 1 | 1 | 0 | PASS | 1 | 0.000e+00 | 0 | 6.485e-10 | 0.000e+00 | 1 | 3 | 1 | 5 | 1 | 5 | 3 | 2.386e-02 | 3 | 2.386e-02 | 2.074e-10 | 59 | 59 | 1.427e+01 | 1.369e-01 | 59 | 1.369e-01 | 2.074e-10 | 3 | 1.145e+01 | 0.000e+00 | 7.523e-11 | 62 | 3 | 65 | 62 | 3 | 0 | 1 | 0.000e+00 | 1 | 3.469e-18 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 62 | 0 | 58 | 55 | 0.000e+00 | 59 | 3 | 0 | 2.074e-10 | 7.523e-11 | selected_tap_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 6 | 1 | 0.0078292250 | 5 | 1 | 0.000e+00 | 0.000e+00 | 0.0185722248 | 0.0186288890 | 1 | 1.080e-02 | 3 | 5 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 2 | 4 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 1 | SELECTED_TAP_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC | 13 | 1 | 12 | SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 1 | 1 | 0 | PASS | 1 | 0.000e+00 | 0 | 1.676e-09 | 0.000e+00 | 1 | 3 | 1 | 5 | 1 | 5 | 3 | 2.357e-02 | 3 | 2.357e-02 | 5.274e-10 | 58 | 58 | 1.401e+01 | 1.370e-01 | 58 | 1.370e-01 | 5.274e-10 | 3 | 1.144e+01 | 0.000e+00 | 1.680e-10 | 61 | 3 | 64 | 61 | 3 | 0 | 1 | 0.000e+00 | 1 | 2.082e-17 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 61 | 0 | 57 | 54 | 0.000e+00 | 58 | 3 | 0 | 5.274e-10 | 1.680e-10 | selected_tap_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 7 | 0 | 0.0078292250 | 6 | 1 | 0.000e+00 | 0.000e+00 | 0.0151139030 | 0.0151486488 | 0 | 7.319e-03 | 3 | 6 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 2 | 3 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 1 | SELECTED_TAP_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC | 13 | 1 | 12 | SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 1 | 1 | 0 | PASS | 1 | 0.000e+00 | 0 | 9.582e-10 | 0.000e+00 | 1 | 3 | 1 | 5 | 1 | 5 | 3 | 2.329e-02 | 3 | 2.329e-02 | 3.091e-10 | 58 | 58 | 1.375e+01 | 1.360e-01 | 58 | 1.360e-01 | 3.091e-10 | 3 | 1.142e+01 | 0.000e+00 | 1.072e-10 | 61 | 3 | 64 | 61 | 3 | 0 | 1 | 0.000e+00 | 1 | 1.041e-17 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 61 | 0 | 57 | 54 | 0.000e+00 | 58 | 3 | 0 | 3.091e-10 | 1.072e-10 | selected_tap_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 8 | -1 | 0.0078292250 | 7 | 1 | 0.000e+00 | 0.000e+00 | 0.0127524877 | 0.0127692433 | -1 | 4.940e-03 | 3 | 6 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 2 | 3 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 1 | SELECTED_TAP_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC | 13 | 1 | 12 | SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 1 | 1 | 0 | PASS | 1 | 0.000e+00 | 0 | 1.137e-09 | 0.000e+00 | 1 | 3 | 1 | 5 | 1 | 5 | 3 | 2.303e-02 | 3 | 2.303e-02 | 3.688e-10 | 58 | 58 | 1.378e+01 | 1.349e-01 | 58 | 1.349e-01 | 3.688e-10 | 3 | 1.132e+01 | 0.000e+00 | 1.368e-10 | 61 | 3 | 64 | 61 | 3 | 0 | 1 | 0.000e+00 | 1 | 1.388e-17 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 61 | 0 | 57 | 54 | 0.000e+00 | 58 | 3 | 0 | 3.688e-10 | 1.368e-10 | selected_tap_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 9 | -2 | 0.0078292250 | 8 | 1 | 0.000e+00 | 0.000e+00 | 0.0129252349 | 0.0129358106 | -1 | 4.940e-03 | 4 | 7 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 2 | 4 | 7.258e-11 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 1 | SELECTED_TAP_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC | 13 | 1 | 12 | SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 1 | 1 | 0 | PASS | 1 | 0.000e+00 | 0 | 1.914e-09 | 0.000e+00 | 1 | 3 | 1 | 5 | 1 | 5 | 3 | 1.112e-02 | 3 | 1.112e-02 | 5.753e-10 | 60 | 60 | 1.377e+01 | 1.114e-01 | 60 | 1.114e-01 | 5.753e-10 | 3 | 1.099e+01 | 0.000e+00 | 1.913e-10 | 63 | 3 | 66 | 63 | 3 | 0 | 1 | 0.000e+00 | 1 | 1.214e-17 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 63 | 0 | 59 | 56 | 0.000e+00 | 60 | 3 | 0 | 5.753e-10 | 1.913e-10 | selected_tap_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 10 | -3 | 0.0078292250 | 9 | 1 | 0.000e+00 | 0.000e+00 | 0.0176342380 | 0.0176606559 | -1 | 4.940e-03 | 3 | 6 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 2 | 4 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 1 | SELECTED_TAP_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC | 13 | 1 | 12 | SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 1 | 1 | 0 | PASS | 1 | 0.000e+00 | 0 | 5.924e-09 | 0.000e+00 | 1 | 3 | 1 | 5 | 1 | 5 | 3 | 1.072e-02 | 3 | 1.072e-02 | 1.972e-09 | 59 | 59 | 1.379e+01 | 1.055e-01 | 59 | 1.055e-01 | 1.972e-09 | 3 | 1.113e+01 | 0.000e+00 | 7.192e-10 | 62 | 3 | 65 | 62 | 3 | 0 | 1 | 0.000e+00 | 1 | 3.469e-18 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 62 | 0 | 58 | 55 | 0.000e+00 | 59 | 3 | 0 | 1.972e-09 | 7.192e-10 | selected_tap_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 11 | -4 | 0.0078292250 | 10 | 1 | 0.000e+00 | 0.000e+00 | 0.0237139359 | 0.0237609202 | -1 | 4.940e-03 | 4 | 7 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 3 | 5 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 1 | SELECTED_TAP_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC | 13 | 1 | 12 | SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 1 | 1 | 0 | PASS | 1 | 0.000e+00 | 0 | 3.881e-10 | 0.000e+00 | 1 | 3 | 1 | 5 | 1 | 5 | 3 | 1.064e-02 | 3 | 1.064e-02 | 1.264e-10 | 61 | 61 | 1.425e+01 | 1.021e-01 | 61 | 1.021e-01 | 1.264e-10 | 3 | 1.095e+01 | 0.000e+00 | 4.381e-11 | 64 | 3 | 67 | 64 | 3 | 0 | 1 | 0.000e+00 | 1 | 1.388e-17 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 64 | 0 | 60 | 57 | 0.000e+00 | 61 | 3 | 0 | 1.264e-10 | 4.381e-11 | selected_tap_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 12 | -6 | 0.0109535058 | 11 | 1 | 0.000e+00 | 3.469e-18 | 0.0390893944 | 0.0391877183 | -1 | 1.816e-03 | 4 | 6 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 3 | 5 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 1 | SELECTED_TAP_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC | 13 | 1 | 12 | SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 1 | 1 | 0 | PASS | 1 | 0.000e+00 | 0 | 9.475e-09 | 1.735e-18 | 1 | 3 | 1 | 5 | 1 | 5 | 3 | 1.015e-02 | 3 | 1.015e-02 | 2.283e-09 | 60 | 60 | 1.471e+01 | 9.534e-02 | 60 | 9.534e-02 | 2.283e-09 | 3 | 1.094e+01 | 0.000e+00 | 7.365e-10 | 63 | 3 | 66 | 63 | 3 | 0 | 1 | 6.939e-18 | 1 | 1.388e-17 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 63 | 0 | 59 | 56 | 0.000e+00 | 60 | 3 | 0 | 2.283e-09 | 7.365e-10 | selected_tap_raw_symbolic_multiplier_node_rows_with_complement_floor | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 13 | -5 | 0.0109535058 | 12 | 1 | 0.000e+00 | 3.469e-18 | 0.0308688351 | 0.0309396501 | -1 | 1.816e-03 | 4 | 6 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 3 | 5 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 1 | SELECTED_TAP_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC | 13 | 1 | 12 | SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 1 | 1 | 0 | PASS | 1 | 0.000e+00 | 0 | 1.105e-09 | 0.000e+00 | 1 | 3 | 1 | 5 | 1 | 5 | 3 | 1.040e-02 | 3 | 1.040e-02 | 2.504e-10 | 60 | 60 | 1.448e+01 | 9.817e-02 | 60 | 9.817e-02 | 2.504e-10 | 3 | 1.095e+01 | 0.000e+00 | 9.237e-11 | 63 | 3 | 66 | 63 | 3 | 0 | 1 | 0.000e+00 | 1 | 1.735e-17 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 63 | 0 | 59 | 56 | 0.000e+00 | 60 | 3 | 0 | 2.504e-10 | 9.237e-11 | selected_tap_raw_symbolic_multiplier_node_rows_with_complement_floor | luo_mehrotra_worst_case_aggregated_scenario_cuts |

## Interpretation

This is a real master-subproblem cut loop for the ring PST demo: the
master solves over one-hot tap variables and eta, each selected tap
calls the solver-backed Kocuk-style spatial BNB oracle with a dynamic
AT envelope cut loop (`separated_cuts`). The Kocuk callback scheduler
detects the supported oriented three-cycle embedding and the supported
SDP cycle family, then stores the
branch-index/sign map used by SEP(M), SEP(S), and SEP(M,S) rows,
then separates Kocuk SEP(M)
cycle-McCormick cuts (`cycle_sep_cuts`), and Kocuk SEP(S)
cycle-SDP cuts (`cycle_sdp_sep_cuts`) for all detected simple-cycle
minors before branching. When both
cycle separators are active, the same node solution is separated
against both `M_C^D` and `S_C` and recorded as SEP(M,S)
(`cycle_ms_sep_cuts`) before re-solving. A
Luo-Mehrotra-style scenario CGLP cut is added before the next
master solve.
When `scenarios` is greater than one, each finite-support scenario
uses its own load-scaled ring PST recourse in the second-stage
AC/SOCP oracle and CGLP row, then the scenario rows are aggregated
through Luo-Mehrotra worst-case probabilities.
`scenario_cut_oracle_lower_status` checks the main recourse-to-cut
link directly: each scenario CGLP cut value at the master-selected
tap must be no larger than that scenario's solver-backed second-stage
lower bound before worst-case probability aggregation.
The CGLP rows now use audited SOCP dual rows from solved spatial
leaves. In `selected_tap_raw_symbolic_multiplier_node_rows` mode,
the selected second-stage Kocuk leaf exports its raw symbolic
multiplier node row directly into the Luo-Mehrotra scenario-node
CGLP; this is the BNU-style leaf-union connection used by this
validation run and it does not call an auxiliary oracle for every
tap. In finite-domain parametric mode each tap instead gets its
own local one-hot leaf region before the CGLP projection.
`bnu_tap_status`, `bnu_taps`, `bnu_covered_taps`, and
`bnu_missing_taps` audit whether the CGLP node union covers only the
selected first-stage tap or the whole finite tap domain.
When present, the finite-domain BNU audit section is a non-driving
sidecar: it runs all-tap local-region CGLP coverage and certificate
checks without replacing the selected-tap cuts used by the master.
`bnu_leaf_status`, `bnu_leaves`, `bnu_dual_leaves`, and
`bnu_missing_leaves` audit the BNU leaf-union handoff into the
CGLP: selected-tap mode must account for every solved leaf in the
selected Kocuk oracle and explicitly expose any solved leaf that
lacks a solver dual row. This is still a selected-tap BNU audit,
not a full finite-domain parametric Luo-Mehrotra closure; when the
selected-tap raw-symbolic BNU path covers every solved dual-backed
leaf, its label is
`SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC`.
`bnu_partition_status`, `bnu_partition_leaves`,
`bnu_partition_gap`, and `bnu_partition_depth` carry the Kocuk
spatial leaf partition certificate into the BNU/CGLP trace, auditing
the leaf-box cover that Luo-Mehrotra uses when taking the union of
scenario-node epigraph rows. This is still partition evidence for
the current selected-tap spatial tree, not full symbolic closure.
In selected-tap BNU and finite-domain local-region modes,
`cglp_cert_gap` records the scenario-node CGLP multiplier-certificate
residual that reconstructs the reported master cut from the node rows.
`master_cut_rows`, `master_active_cuts`, `master_cut_viol`, and
`master_min_cut_slack` audit the current master MILP solution against
the previously generated `eta >= cut(y)` rows, so generated CGLP/Benders
cuts are visibly enforced rather than only reported. The final master
solve repeats the same audit in the summary fields prefixed by
`final_master_`; those fields also expose the final one-hot tap vector
and eta value whose objective value is the reported Benders lower bound.
The summary field `bnu_connection_status` records whether
pure selected-tap BNU cuts drive master rows. In selected-tap raw
symbolic mode, the CGLP now uses fixed-tap regions for the solved
selected-tap BNU leaves and a complement floor region for all
unvisited taps. This keeps the raw selected-tap row tight at the
master-selected tap while forcing the cut back to the global recourse
floor outside the visited region, so the master sees an all-tap-valid
CGLP row rather than a post-hoc integer fallback.
In the active selected-tap BNU mode,
the oracle policy is master-selected taps only rather than upfront
enumeration of the whole tap domain; the finite-domain BNU section,
when present, remains a non-driving audit sidecar.
In the older selected-tap dual-objective mode, each dual objective
row is recorded as a perspective leaf-epigraph row of the form
eta >= theta_leaf * y_t; that mode is still not a raw AC/SOCP
constraint multiplier row.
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
`raw_symbolic_source_rows`, `raw_symbolic_projected_rows`,
`raw_symbolic_replaced_rows`, and `raw_symbolic_unaccounted_rows`
audit the row-level handoff from raw PST, affine, and conic symbolic
pieces into the node cut: every source row must either be projected
into the raw symbolic node row or explicitly replaced by its
PST-parametric counterpart before the CGLP projection.
In selected-tap BNU mode, raw symbolic multiplier node cuts feed
the CGLP directly from the selected Kocuk leaf. In finite-domain
local-region mode, they feed the CGLP after fixed-tap local-region
normalization. `raw_symbolic_node_cuts` counts those rows and
`raw_symbolic_node_gap` audits the raw symbolic value at the
source leaf before normalization or direct projection.
`raw_symbolic_coverage` records whether all fixed-leaf raw AC/SOCP
solver dual constraints have been exported as raw affine or SOC
recourse rows before assembling the symbolic multiplier node row.
All solver constraints audited at each leaf are also counted in
`raw_inventory_rows`; `raw_unexported_rows` is the PST-parametric
`W x >= r - T y` export backlog inside that inventory, not the same
as fixed-leaf raw affine/SOC recourse-row coverage.
The `raw_dual_obj_gap` column audits raw multiplier dual objective reconstruction
against the solver-backed leaf dual objective before any master cut claim.
The trace also exports non-SOC affine recourse rows and SOC conic recourse rows
from the raw solver constraints; `raw_recourse_unexported` is zero only for
this fixed-leaf recourse-row export, not for symbolic master-cut closure.
The PST-dependent balance/loss rows are also exported as finite-domain
`W x >= r - T y` rows; the broader recourse-row export is fixed-leaf evidence,
not yet a complete symbolic master-cut export.
The trace records a scenario-node CGLP multiplier-certificate
residual for selected-tap BNU and local-region projections.
It is still PARTIAL because those rows are not yet symbolic parametric multiplier rows
for every PST-dependent AC/SOCP constraint, and the
complete Kocuk/Luo symbolic closure is not implemented even when the
numerical Benders gap is tracked separately from theory closure.
