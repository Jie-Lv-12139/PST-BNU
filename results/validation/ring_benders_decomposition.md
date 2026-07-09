# Ring PST Benders Decomposition Progress

Status: PARTIAL

## Material Passport

- artifact_type: `validation_report`
- scope: `ring_pst_master_subproblem_cut_loop`
- limitation: `not_full_luo_mehrotra_closure`

## Summary

- architecture_status: `BENDERS_LOOP`
- bnu_connection_status: `MASTER_SELECTED_TAP_SET_BNU_CUTS_DRIVE_MASTER_WITH_COMPLEMENT_FLOOR_NOT_FULL_PARAMETRIC`
- oracle_call_policy: `MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION`
- bnu_cuts_drive_master: `True`
- cglp_cuts_drive_master: `True`
- master_solver_backed_cut_status: `PASS`
- fixed_leaf_symbolic_multiplier_closure_status: `PASS`
- raw_multiplier_row_ledger_closure_status: `PASS`
- raw_pst_recourse_matrix_parametric_rows: `1040/1040`
- raw_pst_recourse_matrix_coefficient_l1: `363059`
- raw_pst_recourse_matrix_cglp_rows: `1040/1040`
- raw_pst_recourse_matrix_cglp_status: `PASS`
- max_raw_pst_recourse_matrix_selected_residual: `0.000e+00`
- pst_recourse_matrix_parametric_status: `PASS`
- strict_luo_decomposition_status: `PASS`
- integrated_benders_kocuk_luo_status: `MASTER_VISITED_ALL_TAPS`
- active_ring_kocuk_luo_solver_backed_closure_status: `INTEGRATED_KOCUK_LUO_GATE_FAIL`
- second_stage_branching_certificate_status: `PASS`
- second_stage_branching_certificate_solved_nodes: `3`
- second_stage_branching_certificate_leaves: `2`
- second_stage_branching_certificate_gap: `1.312e-05`
- validated_fallback_cut_count: `0`
- best_tap: `-1`
- reported_solution_tap: `-1`
- objective_value: `0.0123113054`
- lower_bound: `0.0122981786`
- gap: `1.313e-05`
- benders_gap_closed: `True`
- theory_closure_status: `NOT_FULL_KOCUK_LUO_SYMBOLIC_CLOSURE`
- final_master_selected_tap: `-1`
- final_master_eta: `0.0122981786`
- final_master_y: `(0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0)`
- final_master_cut_rows: `26`
- final_master_active_cuts: `2`
- final_master_cut_viol: `0.000e+00`
- final_master_min_cut_slack: `0.000e+00`
- first_selected_tap: `0`
- evaluated_taps: `(0, -1, 1, -2, 2, -3, 3, -4, 4, -5, 5, -6, 6)`
- master_visited_taps: `13/13`
- master_visited_all_taps: `True`
- finite_domain_selector_bundle_status: `NOT_USED`
- finite_domain_selector_bundle_oracle_status: `NOT_USED`
- finite_domain_selector_bundle_oracle_slack_range: `[0.000e+00, 0.000e+00]`
- finite_domain_selector_bundle_oracle_violation_max: `0.000e+00`
- finite_domain_selector_bundle_cglp_certificate_status: `NOT_USED`
- finite_domain_selector_bundle_cglp_certificates: `0`
- finite_domain_selector_bundle_cglp_cert_gap: `0.000e+00`
- finite_domain_selector_bundle_targets: ``
- finite_domain_selector_bundle_values: ``
- pst_on_ring: `True`
- aggregation_status: `worst_case_probability_aggregation`
- scenario_load_multipliers: `(0.998, 1.002)`
- scenario_cut_values: `(0.012234667, 0.0123253978); (0.012385069, 0.0124644239); (0.0145992319, 0.0146911321); (0.0173412169, 0.0173920696); (0.0180681998, 0.0181613337); (0.0226349033, 0.0227293048); (0.0234361102, 0.0234857549); (0.0282951595, 0.0283909934); (0.0306144855, 0.0306628487); (0.0350389991, 0.0351363401); (0.0388617939, 0.0389090844); (0.0428858296, 0.0429846829); (0.0518099383, 0.0519103567)`
- scenario_cglp_certificate_counts: `(11, 11); (13, 13); (15, 15); (17, 17); (19, 19); (21, 21); (23, 23); (25, 25); (26, 26); (3, 3); (5, 5); (7, 7); (9, 9)`
- scenario_cglp_certificate_residual_max: `9.673e-08`
- scenario_raw_multiplier_row_ledger_status: `PASS`
- complement_floor_certificate_status: `PASS`
- scenario_cut_oracle_lower_status: `PASS`
- scenario_cut_oracle_lower_slack_range: `[-9.438e-08, 2.898e-08]`
- scenario_aggregated_cut_oracle_lower_slack_min: `-9.060e-08`
- scenario_cut_oracle_lower_violation_max: `9.438e-08`
- dual_row_status: `MASTER_SELECTED_TAP_SET_RAW_SYMBOLIC_MULTIPLIER_NODE_ROWS_WITH_COMPLEMENT_FLOOR_NOT_FULL_KOCUK_LUO`
- second_stage_oracle_min_solved_nodes: `3`
- second_stage_oracle_status: `PASS`
- second_stage_oracle_solved_nodes: `3`
- second_stage_scenario_oracle_count: `26`
- second_stage_scenario_oracle_widths: `2`
- second_stage_scenario_oracle_status: `PASS`
- second_stage_scenario_kocuk_status: `PASS`
- second_stage_scenario_kocuk_policy: `KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY`
- second_stage_scenario_oracle_solved_nodes: `3`
- bnu_tap_domain_status: `MASTER_SELECTED_TAP_SET_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC, MASTER_SELECTED_TAP_SET_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC, SELECTED_TAP_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC`
- bnu_tap_count: `13`
- bnu_covered_taps: `1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13`
- bnu_missing_taps: `0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12`
- raw_symbolic_projection_status: `ALL_RAW_SYMBOLIC_ROWS_PROJECTED_OR_REPLACED_NOT_FULL_PARAMETRIC`
- kocuk_callback_policy: `KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY`
- three_cycle_callback_scheduler: `KOCUK_DETECTED_THREE_CYCLE_CALLBACK_SCHEDULER`
- detected_three_cycles: `1`
- scheduled_three_cycles: `1`
- sdp_cycle_callback_scheduler: `KOCUK_DETECTED_SUPPORTED_SDP_CYCLE_CALLBACK_SCHEDULER`
- detected_sdp_cycles: `1`
- scheduled_sdp_cycles: `1`
- kocuk_cycle_family_scheduler: `KOCUK_DETECTED_ALL_SIMPLE_CYCLE_FAMILY_SCHEDULER`
- kocuk_cycle_topology_scope: `KOCUK_SINGLE_RING_SIMPLE_CYCLE_CALLBACK_SCHEDULER`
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

## Iteration Trace

| iter | tap | master_LB | master_cut_rows | master_active_cuts | master_cut_viol | master_min_cut_slack | oracle_LB | oracle_UB | incumbent | gap | cut_solves | separated_cuts | detected_cycles | scheduled_cycles | detected_sdp_cycles | scheduled_sdp_cycles | detected_kocuk_cycle_families | scheduled_kocuk_cycle_families | unsupported_kocuk_cycle_families | cycle_sep_cuts | cycle_sdp_sep_cuts | cycle_ms_sep_cuts | final_cut_viol | final_cycle_sep_viol | final_cycle_sdp_sep_viol | final_cycle_ms_sep_viol | scenarios | scenario_agg | dual_leaves | bnu_tap_status | bnu_taps | bnu_covered_taps | bnu_missing_taps | bnu_leaf_status | bnu_leaves | bnu_dual_leaves | bnu_missing_leaves | bnu_partition_status | bnu_partition_leaves | bnu_partition_gap | bnu_partition_depth | dual_row_gap | cglp_cert_gap | symbolic_rows | raw_pst_rows | raw_loss_rows | raw_param_rows | raw_loss_param_rows | raw_pst_mult_rows | raw_pst_mult_active | raw_pst_mult_l1 | raw_pst_sym_rows | raw_pst_sym_l1 | raw_pst_sym_resid | raw_affine_mult_rows | raw_affine_mult_active | raw_affine_mult_l1 | raw_affine_mult_const_l1 | raw_affine_sym_rows | raw_affine_sym_const_l1 | raw_affine_sym_resid | raw_conic_sym_rows | raw_conic_sym_l1 | raw_conic_sym_const_l1 | raw_conic_sym_resid | raw_symbolic_piece_rows | raw_symbolic_replaced_affine | raw_symbolic_source_rows | raw_symbolic_projected_rows | raw_symbolic_replaced_rows | raw_symbolic_unaccounted_rows | raw_symbolic_candidates | raw_symbolic_gap | raw_symbolic_node_cuts | raw_symbolic_node_gap | raw_symbolic_node_full_rows | raw_symbolic_node_selector_rows | raw_symbolic_node_nonselected_l1 | raw_symbolic_node_raw_const_l1 | raw_symbolic_coverage | raw_symbolic_covered_rows | raw_symbolic_uncovered_rows | raw_inventory_rows | raw_unexported_rows | raw_dual_obj_gap | raw_affine_rows | raw_conic_rows | raw_recourse_unexported | raw_affine_resid | raw_conic_resid | row_mode | cut |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 0.0000000000 | 0 | 0 | 0.000e+00 | 0.000e+00 | 0.0146635635 | 0.0146849488 | 0 | 1.468e-02 | 10 | 20 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 4 | 5 | 9 | 6.238e-14 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 2 | SELECTED_TAP_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC | 13 | 1 | 12 | SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 2 | 2 | 0 | PASS | 2 | 0.000e+00 | 1 | 1.541e-09 | 1.388e-17 | 2 | 6 | 2 | 10 | 2 | 10 | 6 | 2.222e-01 | 6 | 2.548e-01 | 5.153e-10 | 118 | 83 | 5.241e+01 | 4.101e+00 | 83 | 4.101e+00 | 5.153e-10 | 6 | 5.687e+00 | 0.000e+00 | 6.207e-09 | 89 | 6 | 95 | 89 | 6 | 0 | 2 | 1.056e-13 | 2 | 1.057e-13 | 2 | 0 | 0.000e+00 | 2.222e-01 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 124 | 0 | 116 | 110 | 0.000e+00 | 118 | 6 | 0 | 5.153e-10 | 6.207e-09 | selected_tap_raw_symbolic_multiplier_node_rows_with_complement_floor | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 2 | -1 | 0.0000000000 | 2 | 0 | 0.000e+00 | 2.989e-02 | 0.0122981786 | 0.0123113054 | -1 | 1.231e-02 | 9 | 18 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 4 | 5 | 9 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 4 | MASTER_SELECTED_TAP_SET_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC | 13 | 2 | 11 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 4 | 4 | 0 | PASS | 4 | 0.000e+00 | 1 | 7.210e-09 | 0.000e+00 | 4 | 12 | 4 | 20 | 4 | 20 | 12 | 4.210e-01 | 12 | 4.850e-01 | 1.450e-09 | 234 | 199 | 1.047e+02 | 7.488e+00 | 199 | 7.488e+00 | 1.450e-09 | 12 | 1.278e+01 | 0.000e+00 | 6.207e-09 | 211 | 12 | 223 | 211 | 12 | 0 | 4 | 1.056e-13 | 4 | 1.057e-13 | 4 | 0 | 0.000e+00 | 4.388e-01 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 246 | 0 | 230 | 218 | 0.000e+00 | 234 | 12 | 0 | 1.450e-09 | 6.207e-09 | selected_tap_set_full_raw_symbolic_multiplier_node_rows_with_complement_floor | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 3 | 1 | 0.0000000000 | 4 | 2 | 0.000e+00 | 0.000e+00 | 0.0181334153 | 0.0181591335 | -1 | 1.231e-02 | 9 | 19 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 4 | 4 | 8 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 6 | MASTER_SELECTED_TAP_SET_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC | 13 | 3 | 10 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 6 | 6 | 0 | PASS | 6 | 0.000e+00 | 1 | 7.917e-09 | 6.939e-18 | 6 | 18 | 6 | 30 | 6 | 30 | 18 | 4.929e-01 | 18 | 5.914e-01 | 2.289e-09 | 349 | 314 | 1.529e+02 | 1.063e+01 | 314 | 1.063e+01 | 2.289e-09 | 18 | 2.094e+01 | 0.000e+00 | 6.207e-09 | 332 | 18 | 350 | 332 | 18 | 0 | 6 | 1.056e-13 | 6 | 1.057e-13 | 6 | 0 | 0.000e+00 | 5.108e-01 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 367 | 0 | 343 | 325 | 0.000e+00 | 349 | 18 | 0 | 2.289e-09 | 6.207e-09 | selected_tap_set_full_raw_symbolic_multiplier_node_rows_with_complement_floor | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 4 | -2 | 0.0000000000 | 6 | 2 | 0.000e+00 | 0.000e+00 | 0.0124406187 | 0.0124511506 | -1 | 1.231e-02 | 11 | 19 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 5 | 5 | 10 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 8 | MASTER_SELECTED_TAP_SET_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC | 13 | 4 | 9 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 8 | 8 | 0 | PASS | 8 | 0.000e+00 | 1 | 7.917e-09 | 6.939e-18 | 8 | 24 | 8 | 40 | 8 | 40 | 24 | 5.341e-01 | 24 | 6.400e-01 | 2.289e-09 | 466 | 431 | 1.929e+02 | 1.327e+01 | 431 | 1.327e+01 | 2.289e-09 | 24 | 3.244e+01 | 0.000e+00 | 6.486e-09 | 455 | 24 | 479 | 455 | 24 | 0 | 8 | 1.056e-13 | 8 | 1.057e-13 | 8 | 0 | 0.000e+00 | 5.767e-01 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 490 | 0 | 458 | 434 | 0.000e+00 | 466 | 24 | 0 | 2.289e-09 | 6.486e-09 | selected_tap_set_full_raw_symbolic_multiplier_node_rows_with_complement_floor | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 5 | 2 | 0.0000000000 | 8 | 4 | 0.000e+00 | 0.000e+00 | 0.0227009881 | 0.0227331717 | -1 | 1.231e-02 | 9 | 19 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 4 | 4 | 8 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 10 | MASTER_SELECTED_TAP_SET_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC | 13 | 5 | 8 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 10 | 10 | 0 | PASS | 10 | 0.000e+00 | 1 | 9.087e-09 | 0.000e+00 | 10 | 30 | 10 | 50 | 10 | 50 | 30 | 7.427e-01 | 30 | 8.510e-01 | 3.717e-09 | 581 | 546 | 2.365e+02 | 1.537e+01 | 546 | 1.537e+01 | 3.717e-09 | 30 | 4.794e+01 | 0.000e+00 | 6.486e-09 | 576 | 30 | 606 | 576 | 30 | 0 | 10 | 1.056e-13 | 10 | 1.057e-13 | 10 | 0 | 0.000e+00 | 7.926e-01 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 611 | 0 | 571 | 541 | 0.000e+00 | 581 | 30 | 0 | 3.717e-09 | 6.486e-09 | selected_tap_set_full_raw_symbolic_multiplier_node_rows_with_complement_floor | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 6 | -3 | 0.0000000000 | 10 | 6 | 0.000e+00 | 0.000e+00 | 0.0173768211 | 0.0173955597 | -1 | 1.231e-02 | 8 | 19 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 4 | 4 | 8 | 2.120e-10 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 12 | MASTER_SELECTED_TAP_SET_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC | 13 | 6 | 7 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 12 | 12 | 0 | PASS | 12 | 0.000e+00 | 1 | 9.945e-09 | 6.939e-18 | 12 | 36 | 12 | 60 | 12 | 60 | 36 | 8.420e-01 | 36 | 9.570e-01 | 4.522e-09 | 696 | 661 | 2.836e+02 | 1.804e+01 | 661 | 1.804e+01 | 4.522e-09 | 36 | 5.803e+01 | 0.000e+00 | 6.486e-09 | 697 | 36 | 733 | 697 | 36 | 0 | 12 | 1.056e-13 | 12 | 1.057e-13 | 12 | 0 | 0.000e+00 | 9.265e-01 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 732 | 0 | 684 | 648 | 0.000e+00 | 696 | 36 | 0 | 4.522e-09 | 6.486e-09 | selected_tap_set_full_raw_symbolic_multiplier_node_rows_with_complement_floor | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 7 | 3 | 0.0000000000 | 12 | 8 | 0.000e+00 | 0.000e+00 | 0.0283622458 | 0.0284043155 | -1 | 1.231e-02 | 10 | 21 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 3 | 4 | 7 | 4.460e-10 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 14 | MASTER_SELECTED_TAP_SET_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC | 13 | 7 | 6 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 14 | 14 | 0 | PASS | 14 | 1.735e-18 | 1 | 9.945e-09 | 3.469e-18 | 14 | 42 | 14 | 70 | 14 | 70 | 42 | 8.840e-01 | 42 | 1.009e+00 | 4.522e-09 | 810 | 775 | 3.231e+02 | 2.107e+01 | 775 | 2.107e+01 | 4.522e-09 | 42 | 6.976e+01 | 0.000e+00 | 6.486e-09 | 817 | 42 | 859 | 817 | 42 | 0 | 14 | 1.056e-13 | 14 | 1.057e-13 | 14 | 0 | 0.000e+00 | 9.984e-01 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 852 | 0 | 796 | 754 | 0.000e+00 | 810 | 42 | 0 | 4.522e-09 | 6.486e-09 | selected_tap_set_full_raw_symbolic_multiplier_node_rows_with_complement_floor | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 8 | -4 | 0.0000000000 | 14 | 10 | 0.000e+00 | 0.000e+00 | 0.0234708617 | 0.0235016886 | -1 | 1.231e-02 | 10 | 21 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 4 | 6 | 10 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 16 | MASTER_SELECTED_TAP_SET_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC | 13 | 8 | 5 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 16 | 16 | 0 | PASS | 16 | 1.735e-18 | 1 | 9.945e-09 | 3.469e-18 | 16 | 48 | 16 | 80 | 16 | 80 | 48 | 9.583e-01 | 48 | 1.089e+00 | 4.522e-09 | 927 | 892 | 3.671e+02 | 2.376e+01 | 892 | 2.376e+01 | 4.522e-09 | 48 | 8.027e+01 | 0.000e+00 | 6.486e-09 | 940 | 48 | 988 | 940 | 48 | 0 | 16 | 1.056e-13 | 16 | 1.057e-13 | 16 | 0 | 0.000e+00 | 1.120e+00 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 975 | 0 | 911 | 863 | 0.000e+00 | 927 | 48 | 0 | 4.522e-09 | 6.486e-09 | selected_tap_set_full_raw_symbolic_multiplier_node_rows_with_complement_floor | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 9 | 4 | 0.0000000000 | 16 | 12 | 0.000e+00 | 0.000e+00 | 0.0351071395 | 0.0351677631 | -1 | 1.231e-02 | 8 | 19 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 4 | 4 | 8 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 18 | MASTER_SELECTED_TAP_SET_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC | 13 | 9 | 4 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 18 | 18 | 0 | PASS | 18 | 1.735e-18 | 1 | 9.945e-09 | 6.939e-18 | 18 | 54 | 18 | 90 | 18 | 90 | 54 | 1.037e+00 | 54 | 1.218e+00 | 4.522e-09 | 1041 | 1006 | 4.172e+02 | 2.667e+01 | 1006 | 2.667e+01 | 4.522e-09 | 54 | 8.899e+01 | 0.000e+00 | 7.401e-09 | 1060 | 54 | 1114 | 1060 | 54 | 0 | 18 | 1.056e-13 | 18 | 1.057e-13 | 18 | 0 | 0.000e+00 | 1.198e+00 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 1095 | 0 | 1023 | 969 | 0.000e+00 | 1041 | 54 | 0 | 4.522e-09 | 7.401e-09 | selected_tap_set_full_raw_symbolic_multiplier_node_rows_with_complement_floor | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 10 | -5 | 0.0000000000 | 18 | 12 | 0.000e+00 | 0.000e+00 | 0.0306483401 | 0.0306861278 | -1 | 1.231e-02 | 11 | 21 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 4 | 6 | 10 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 20 | MASTER_SELECTED_TAP_SET_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC | 13 | 10 | 3 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 20 | 20 | 0 | PASS | 20 | 1.735e-18 | 1 | 9.945e-09 | 0.000e+00 | 20 | 60 | 20 | 100 | 20 | 100 | 60 | 1.095e+00 | 60 | 1.281e+00 | 4.522e-09 | 1159 | 1124 | 4.594e+02 | 2.938e+01 | 1124 | 2.938e+01 | 4.522e-09 | 60 | 9.992e+01 | 0.000e+00 | 7.401e-09 | 1184 | 60 | 1244 | 1184 | 60 | 0 | 20 | 1.056e-13 | 20 | 1.057e-13 | 20 | 0 | 0.000e+00 | 1.317e+00 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 1219 | 0 | 1139 | 1079 | 0.000e+00 | 1159 | 60 | 0 | 4.522e-09 | 7.401e-09 | selected_tap_set_full_raw_symbolic_multiplier_node_rows_with_complement_floor | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 11 | 5 | 0.0000000000 | 20 | 14 | 0.000e+00 | 0.000e+00 | 0.0429549363 | 0.0430166691 | -1 | 1.231e-02 | 8 | 19 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 4 | 4 | 8 | 2.696e-10 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 22 | MASTER_SELECTED_TAP_SET_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC | 13 | 11 | 2 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 22 | 22 | 0 | PASS | 22 | 1.735e-18 | 1 | 9.945e-09 | 9.673e-08 | 22 | 66 | 22 | 110 | 22 | 110 | 66 | 1.157e+00 | 66 | 1.399e+00 | 4.522e-09 | 1273 | 1238 | 5.097e+02 | 3.264e+01 | 1238 | 3.264e+01 | 4.522e-09 | 66 | 1.077e+02 | 0.000e+00 | 1.204e-08 | 1304 | 66 | 1370 | 1304 | 66 | 0 | 22 | 1.056e-13 | 22 | 1.057e-13 | 22 | 0 | 0.000e+00 | 1.378e+00 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 1339 | 0 | 1251 | 1185 | 0.000e+00 | 1273 | 66 | 0 | 4.522e-09 | 1.204e-08 | selected_tap_set_full_raw_symbolic_multiplier_node_rows_with_complement_floor | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 12 | -6 | 0.0000000000 | 22 | 14 | 0.000e+00 | 0.000e+00 | 0.0388948986 | 0.0389397523 | -1 | 1.231e-02 | 9 | 18 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 4 | 5 | 9 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 24 | MASTER_SELECTED_TAP_SET_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC | 13 | 12 | 1 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 24 | 24 | 0 | PASS | 24 | 1.735e-18 | 1 | 9.945e-09 | 1.388e-17 | 24 | 72 | 24 | 120 | 24 | 120 | 72 | 1.204e+00 | 72 | 1.446e+00 | 4.522e-09 | 1387 | 1352 | 5.475e+02 | 3.530e+01 | 1352 | 3.530e+01 | 4.522e-09 | 72 | 1.206e+02 | 0.000e+00 | 1.204e-08 | 1424 | 72 | 1496 | 1424 | 72 | 0 | 24 | 1.056e-13 | 24 | 1.057e-13 | 24 | 0 | 0.000e+00 | 1.480e+00 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 1459 | 0 | 1363 | 1291 | 0.000e+00 | 1387 | 72 | 0 | 4.522e-09 | 1.204e-08 | selected_tap_set_full_raw_symbolic_multiplier_node_rows_with_complement_floor | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 13 | 6 | 0.0000000000 | 24 | 16 | 0.000e+00 | 0.000e+00 | 0.0518802347 | 0.0519421586 | -1 | 1.231e-02 | 8 | 19 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 4 | 4 | 8 | 1.607e-10 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 26 | MASTER_SELECTED_TAP_SET_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC | 13 | 13 | 0 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 26 | 26 | 0 | PASS | 26 | 1.735e-18 | 1 | 9.945e-09 | 6.939e-18 | 26 | 78 | 26 | 130 | 26 | 130 | 78 | 1.281e+00 | 78 | 1.565e+00 | 4.522e-09 | 1501 | 1466 | 5.954e+02 | 3.784e+01 | 1466 | 3.784e+01 | 4.522e-09 | 78 | 1.311e+02 | 0.000e+00 | 1.204e-08 | 1544 | 78 | 1622 | 1544 | 78 | 0 | 26 | 1.056e-13 | 26 | 1.057e-13 | 26 | 0 | 0.000e+00 | 1.557e+00 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 1579 | 0 | 1475 | 1397 | 0.000e+00 | 1501 | 78 | 0 | 4.522e-09 | 1.204e-08 | selected_tap_set_full_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |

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
uses its configured ring PST recourse in the second-stage AC/SOCP
oracle and CGLP row; load scaling is applied only when the scenario
multipliers differ from 1.0. The scenario rows are then aggregated
through Luo-Mehrotra worst-case probabilities.
This run includes load-scaled ring PST recourse scenarios.
The no-direct-tap-cost master keeps the same objective; when several
one-hot tap vertices have the same cut-only lower bound, the reported
trace resolves only that zero-cost tie by a center-first rule instead
of inheriting the MILP solver's endpoint ordering.
In finite-domain selector-bundle mode, the same BNU/CGLP row union
also generates a binary one-hot master cut
`eta >= sum_t theta_t y_t`, where each theta is the Luo worst-case
scenario CGLP lower bound at that tap vertex. This is a master cut
from BNU rows, not a tap-cost term and not a sidecar objective table.
`finite_domain_selector_bundle_oracle_status` audits the same bundle
against the solver-backed lower bound of every finite-domain tap
region before the selector row is used by the master.
`finite_domain_selector_bundle_cglp_certificate_status` audits the
multiplier certificate for every tap-vertex CGLP solve in the bundle.
The active selected-tap demo reports these selector-bundle fields as
`NOT_USED` because it does not rely on all-tap auxiliary bundle rows.
`reported_solution_tap` is the incumbent feasible PST tap returned by
the Benders loop. The `final_master_*` fields are the lower-bound
master certificate after all generated cuts are inserted; that master
tap can differ from the incumbent when the optimality gap is already
closed within tolerance.
`master_visited_all_taps` records whether the master had to visit the
whole tap domain before closing the numerical Benders gap.
`scenario_cut_oracle_lower_status` checks the main recourse-to-cut
link directly: each scenario CGLP cut value at the master-selected
tap must be no larger than that scenario's solver-backed second-stage
lower bound before worst-case probability aggregation.
The CGLP rows now use audited SOCP dual rows from solved spatial
leaves. In `selected_tap_raw_symbolic_multiplier_node_rows` mode,
the selected second-stage Kocuk leaf exports its raw symbolic
multiplier node row directly into the Luo-Mehrotra scenario-node
CGLP. In the active master-selected tap-set mode, the same
master-selected oracle also contributes an accumulated BNU row over
the tap oracles already visited by the master. This is the BNU-style
leaf-union connection used by this validation run and it does not call
an auxiliary oracle for every tap. In finite-domain parametric mode
each tap instead gets its own local one-hot leaf region before the
CGLP projection.
`bnu_tap_status`, `bnu_taps`, `bnu_covered_taps`, and
`bnu_missing_taps` audit whether the CGLP node union covers only the
selected first-stage tap, the accumulated master-selected tap set,
or the whole finite tap domain.
When present, the finite-domain BNU audit section is a non-driving
sidecar: it runs all-tap local-region CGLP coverage and certificate
checks separately from the cuts used by the master. In selector-bundle
mode, the driving master row is the finite-domain selector cut
reported in the summary, not this audit sidecar.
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
BNU/CGLP cuts drive master rows, including cases where
pure selected-tap BNU cuts drive master rows and cases where
selected-tap and accumulated master-selected tap-set BNU cuts both
drive the master. The active cut pool keeps the selected-tap raw
symbolic row tight at the current master point, adds an all-domain
tap-set raw-symbolic BNU row over previously master-selected oracles,
and adds a separate complement floor region for unvisited taps, so the
master sees all-tap-valid CGLP rows rather than a post-hoc integer fallback.
`second_stage_oracle_min_solved_nodes` records the minimum spatial BNB
node count required for the Benders-driving second-stage oracles, not
only for a sidecar branching certificate.
A selected-tap raw row that would cut off the incumbent feasible upper
bound is capped at that incumbent one-hot point before it can enter
the master.
`complement_floor_certificate_status` records whether every active
complement-floor cut carries the extra CGLP certificate row in every
finite-support scenario before it can protect unvisited tap regions.
When a selected-tap raw CGLP certificate is insufficient, the active
no-selector path generates the complement-floor CGLP row before any
tap-domain AC sweep, and strict solver-backed validation disables the
post-hoc AC-sweep fallback.
The active solver-backed closure gate also rejects any cut whose
row mode or source is a post-hoc fallback, even if other certificate
status strings have been supplied as passing.
The strict Luo and integrated Benders-Kocuk-Luo gates perform the
same fallback identity check, so zero fallback counts alone are not
accepted as proof.
The integrated and active gates also reject a closure claim when the
master has visited the whole tap domain.
`pst_recourse_matrix_parametric_status` now requires raw PST rows
to export tap-domain `W(y)` coefficient snapshots and for each active
PST-dependent master cut to pass through a fixed-region CGLP row.
The remaining integrated gate blocker is that this demo still reaches
the finite tap optimum after the master has visited the whole tap
domain, so it is still not a non-enumerative closure proof.
In finite-domain selector-bundle mode,
`master_visited_all_taps` is the explicit audit of whether the master
closed by visiting the whole finite tap domain.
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
In selected-tap and master-selected tap-set BNU modes, raw symbolic
multiplier node cuts feed the CGLP directly from the selected Kocuk
leaf and from the accumulated selected-tap fixed regions. In
finite-domain local-region mode, they feed the CGLP after fixed-tap
local-region normalization. `raw_symbolic_node_cuts` counts those rows,
`raw_symbolic_node_gap` audits the raw symbolic value at the
source leaf before normalization or direct projection, and
`raw_symbolic_node_full_rows`/`raw_symbolic_node_selector_rows`
separate full raw multiplier expressions from value-only selector
rows before the CGLP handoff.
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
