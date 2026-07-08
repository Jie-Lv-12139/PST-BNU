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
- strict_luo_decomposition_status: `PASS`
- integrated_benders_kocuk_luo_status: `PASS`
- active_ring_kocuk_luo_solver_backed_closure_status: `PASS`
- second_stage_branching_certificate_status: `PASS`
- second_stage_branching_certificate_solved_nodes: `3`
- second_stage_branching_certificate_leaves: `2`
- second_stage_branching_certificate_gap: `1.312e-05`
- validated_fallback_cut_count: `0`
- best_tap: `-1`
- reported_solution_tap: `-1`
- objective_value: `0.0123113054`
- lower_bound: `0.0113271163`
- gap: `9.842e-04`
- benders_gap_closed: `True`
- theory_closure_status: `NOT_FULL_KOCUK_LUO_SYMBOLIC_CLOSURE`
- final_master_selected_tap: `4`
- final_master_eta: `0.0113271163`
- final_master_y: `(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0)`
- final_master_cut_rows: `24`
- final_master_active_cuts: `1`
- final_master_cut_viol: `0.000e+00`
- final_master_min_cut_slack: `0.000e+00`
- first_selected_tap: `0`
- evaluated_taps: `(0, -1, 1, -2, 2, -3, 3, -4)`
- master_visited_taps: `8/13`
- master_visited_all_taps: `False`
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
- scenario_cut_values: `(-0.0107873799, -0.0108736507); (-0.0128642816, -0.0129498557); (0.012231221, 0.0123219276); (0.0123879529, 0.0124673422); (0.0145865939, 0.0146783893); (0.0173333492, 0.0173841419); (0.0180378288, 0.0181308997); (0.0225899816, 0.0226844006); (0.0234190289, 0.0234687341); (0.0282372994, 0.0283330956)`
- scenario_cglp_certificate_counts: `(1, 1); (2, 2); (3, 3); (4, 4); (5, 5); (6, 6); (7, 7); (8, 8); (9, 9)`
- scenario_cglp_certificate_residual_max: `6.939e-18`
- scenario_raw_multiplier_row_ledger_status: `PASS`
- complement_floor_certificate_status: `PASS`
- scenario_cut_oracle_lower_status: `PASS`
- scenario_cut_oracle_lower_slack_range: `[3.954e-10, 4.128e-02]`
- scenario_aggregated_cut_oracle_lower_slack_min: `3.984e-10`
- scenario_cut_oracle_lower_violation_max: `0.000e+00`
- dual_row_status: `MASTER_SELECTED_TAP_SET_RAW_SYMBOLIC_MULTIPLIER_NODE_ROWS_WITH_COMPLEMENT_FLOOR_NOT_FULL_KOCUK_LUO`
- second_stage_oracle_status: `PASS`
- second_stage_oracle_solved_nodes: `1`
- second_stage_scenario_oracle_count: `16`
- second_stage_scenario_oracle_widths: `2`
- second_stage_scenario_oracle_status: `PASS`
- second_stage_scenario_kocuk_status: `PASS`
- second_stage_scenario_kocuk_policy: `KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY`
- second_stage_scenario_oracle_solved_nodes: `1`
- bnu_tap_domain_status: `MASTER_SELECTED_TAP_SET_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC, MASTER_SELECTED_TAP_SET_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC, SELECTED_TAP_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC`
- bnu_tap_count: `13`
- bnu_covered_taps: `1, 2, 3, 4, 5, 6, 7, 8`
- bnu_missing_taps: `5, 6, 7, 8, 9, 10, 11, 12`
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
| 1 | 0 | 0.0000000000 | 0 | 0 | 0.000e+00 | 0.000e+00 | 0.0146508511 | 0.0146849488 | 0 | 1.468e-02 | 3 | 6 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 2 | 3 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 1 | SELECTED_TAP_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC | 13 | 1 | 12 | SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 1 | 1 | 0 | PASS | 1 | 0.000e+00 | 0 | 4.052e-10 | 0.000e+00 | 1 | 3 | 1 | 5 | 1 | 5 | 3 | 2.537e-02 | 3 | 2.537e-02 | 1.323e-10 | 58 | 58 | 1.380e+01 | 1.395e-01 | 58 | 1.395e-01 | 1.323e-10 | 3 | 1.145e+01 | 0.000e+00 | 4.544e-11 | 61 | 3 | 64 | 61 | 3 | 0 | 1 | 0.000e+00 | 1 | 3.469e-18 | 1 | 0 | 0.000e+00 | 1.079e-02 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 61 | 0 | 57 | 54 | 0.000e+00 | 58 | 3 | 0 | 1.323e-10 | 4.544e-11 | selected_tap_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 2 | -1 | 0.0000000000 | 3 | 0 | 0.000e+00 | 1.085e-02 | 0.0122947171 | 0.0123113054 | -1 | 1.231e-02 | 3 | 6 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 2 | 3 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 2 | MASTER_SELECTED_TAP_SET_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC | 13 | 2 | 11 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 2 | 2 | 0 | PASS | 2 | 0.000e+00 | 0 | 4.567e-10 | 0.000e+00 | 2 | 6 | 2 | 10 | 2 | 10 | 6 | 5.047e-02 | 6 | 5.047e-02 | 1.486e-10 | 116 | 116 | 2.762e+01 | 2.774e-01 | 116 | 2.774e-01 | 1.486e-10 | 6 | 2.281e+01 | 0.000e+00 | 7.958e-11 | 122 | 6 | 128 | 122 | 6 | 0 | 2 | 0.000e+00 | 2 | 3.469e-18 | 2 | 0 | 0.000e+00 | 2.365e-02 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 122 | 0 | 114 | 108 | 0.000e+00 | 116 | 6 | 0 | 1.486e-10 | 7.958e-11 | selected_tap_set_full_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 3 | 1 | 0.0000000000 | 6 | 0 | 0.000e+00 | 1.085e-02 | 0.0181029814 | 0.0181591335 | -1 | 1.231e-02 | 3 | 6 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 2 | 4 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 3 | MASTER_SELECTED_TAP_SET_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC | 13 | 3 | 10 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 3 | 3 | 0 | PASS | 3 | 0.000e+00 | 0 | 2.944e-09 | 0.000e+00 | 3 | 9 | 3 | 15 | 3 | 15 | 9 | 7.614e-02 | 9 | 7.614e-02 | 9.482e-10 | 175 | 175 | 4.168e+01 | 4.179e-01 | 175 | 4.179e-01 | 9.482e-10 | 9 | 3.429e+01 | 0.000e+00 | 3.087e-10 | 184 | 9 | 193 | 184 | 9 | 0 | 3 | 0.000e+00 | 3 | 1.735e-17 | 3 | 0 | 0.000e+00 | 3.128e-02 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 184 | 0 | 172 | 163 | 0.000e+00 | 175 | 9 | 0 | 9.482e-10 | 3.087e-10 | selected_tap_set_full_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 4 | -2 | 0.0000000000 | 9 | 0 | 0.000e+00 | 7.689e-03 | 0.0124435261 | 0.0124511506 | -1 | 1.231e-02 | 3 | 6 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 2 | 4 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 4 | MASTER_SELECTED_TAP_SET_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC | 13 | 4 | 9 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 4 | 4 | 0 | PASS | 4 | 0.000e+00 | 0 | 2.944e-09 | 0.000e+00 | 4 | 12 | 4 | 20 | 4 | 20 | 12 | 9.644e-02 | 12 | 9.644e-02 | 9.482e-10 | 234 | 234 | 5.524e+01 | 5.462e-01 | 234 | 5.462e-01 | 9.482e-10 | 12 | 4.547e+01 | 0.000e+00 | 3.087e-10 | 246 | 12 | 258 | 246 | 12 | 0 | 4 | 0.000e+00 | 4 | 1.735e-17 | 4 | 0 | 0.000e+00 | 3.920e-02 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 246 | 0 | 230 | 218 | 0.000e+00 | 234 | 12 | 0 | 9.482e-10 | 3.087e-10 | selected_tap_set_full_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 5 | 2 | 0.0000000000 | 12 | 0 | 0.000e+00 | 7.689e-03 | 0.0226560761 | 0.0227331717 | -1 | 1.231e-02 | 3 | 6 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 2 | 4 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 5 | MASTER_SELECTED_TAP_SET_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC | 13 | 5 | 8 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 5 | 5 | 0 | PASS | 5 | 0.000e+00 | 0 | 2.944e-09 | 4.337e-19 | 5 | 15 | 5 | 25 | 5 | 25 | 15 | 1.224e-01 | 15 | 1.224e-01 | 9.482e-10 | 293 | 293 | 6.955e+01 | 6.866e-01 | 293 | 6.866e-01 | 9.482e-10 | 15 | 5.696e+01 | 0.000e+00 | 3.087e-10 | 308 | 15 | 323 | 308 | 15 | 0 | 5 | 0.000e+00 | 5 | 1.735e-17 | 5 | 0 | 0.000e+00 | 4.258e-02 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 308 | 0 | 288 | 273 | 0.000e+00 | 293 | 15 | 0 | 9.482e-10 | 3.087e-10 | selected_tap_set_full_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 6 | -3 | 0.0000000000 | 15 | 0 | 0.000e+00 | 3.445e-03 | 0.0173689106 | 0.0173955597 | -1 | 1.231e-02 | 3 | 6 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 2 | 4 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 6 | MASTER_SELECTED_TAP_SET_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC | 13 | 6 | 7 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 6 | 6 | 0 | PASS | 6 | 0.000e+00 | 0 | 6.432e-09 | 4.337e-19 | 6 | 18 | 6 | 30 | 6 | 30 | 18 | 1.345e-01 | 18 | 1.345e-01 | 2.151e-09 | 352 | 352 | 8.337e+01 | 7.942e-01 | 352 | 7.942e-01 | 2.151e-09 | 18 | 6.811e+01 | 0.000e+00 | 7.966e-10 | 370 | 18 | 388 | 370 | 18 | 0 | 6 | 0.000e+00 | 6 | 1.735e-17 | 6 | 0 | 0.000e+00 | 4.779e-02 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 370 | 0 | 346 | 328 | 0.000e+00 | 352 | 18 | 0 | 2.151e-09 | 7.966e-10 | selected_tap_set_full_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 7 | 3 | 0.0051536285 | 18 | 1 | 0.000e+00 | 0.000e+00 | 0.0283043572 | 0.0284043155 | -1 | 7.158e-03 | 4 | 7 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 3 | 5 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 7 | MASTER_SELECTED_TAP_SET_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC | 13 | 7 | 6 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 7 | 7 | 0 | PASS | 7 | 0.000e+00 | 0 | 6.432e-09 | 4.337e-19 | 7 | 21 | 7 | 35 | 7 | 35 | 21 | 1.608e-01 | 21 | 1.608e-01 | 2.151e-09 | 413 | 413 | 9.795e+01 | 9.352e-01 | 413 | 9.352e-01 | 2.151e-09 | 21 | 7.960e+01 | 0.000e+00 | 7.966e-10 | 434 | 21 | 455 | 434 | 21 | 0 | 7 | 3.469e-18 | 7 | 1.735e-17 | 7 | 0 | 0.000e+00 | 4.972e-02 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 434 | 0 | 406 | 385 | 0.000e+00 | 413 | 21 | 0 | 2.151e-09 | 7.966e-10 | selected_tap_set_full_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 8 | -4 | 0.0051536285 | 21 | 1 | 0.000e+00 | 0.000e+00 | 0.0234538231 | 0.0235016886 | -1 | 7.158e-03 | 4 | 7 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 3 | 5 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 8 | MASTER_SELECTED_TAP_SET_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC | 13 | 8 | 5 | MASTER_SELECTED_TAP_SET_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC | 8 | 8 | 0 | PASS | 8 | 0.000e+00 | 0 | 6.432e-09 | 1.735e-18 | 8 | 24 | 8 | 40 | 8 | 40 | 24 | 1.729e-01 | 24 | 1.729e-01 | 2.151e-09 | 474 | 474 | 1.122e+02 | 1.039e+00 | 474 | 1.039e+00 | 2.151e-09 | 24 | 9.056e+01 | 0.000e+00 | 7.966e-10 | 498 | 24 | 522 | 498 | 24 | 0 | 8 | 3.469e-18 | 8 | 1.735e-17 | 8 | 0 | 0.000e+00 | 6.110e-02 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 498 | 0 | 466 | 442 | 0.000e+00 | 474 | 24 | 0 | 2.151e-09 | 7.966e-10 | selected_tap_set_full_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |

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
