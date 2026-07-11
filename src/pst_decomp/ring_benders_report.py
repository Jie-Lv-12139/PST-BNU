from __future__ import annotations

from .ring_benders_decomposition import RingBendersPSTResult


def render_ring_benders_report(result: RingBendersPSTResult) -> str:
    kocuk_callback_policy_statuses = ", ".join(
        sorted({oracle.kocuk_callback_policy_status for oracle in result.oracles})
    )
    obbt_statuses = ", ".join(
        sorted({oracle.obbt_status for oracle in result.oracles})
    )
    obbt_dual_statuses = ", ".join(
        sorted({oracle.obbt_dual_improvement_status for oracle in result.oracles})
    )
    cycle_sdp_supported_family_statuses = ", ".join(
        sorted({oracle.cycle_sdp_supported_family_status for oracle in result.oracles})
    )
    cycle_sdp_supported_lengths = ",".join(
        str(length)
        for length in sorted(
            {
                length
                for oracle in result.oracles
                for length in oracle.cycle_sdp_supported_cycle_lengths
            }
        )
    )
    cycle_callback_scheduler_statuses = ", ".join(
        sorted({oracle.cycle_callback_scheduler_status for oracle in result.oracles})
    )
    detected_three_cycle_counts = ", ".join(
        str(count)
        for count in sorted({oracle.detected_three_cycle_count for oracle in result.oracles})
    )
    scheduled_three_cycle_counts = ", ".join(
        str(count)
        for count in sorted({oracle.scheduled_three_cycle_count for oracle in result.oracles})
    )
    sdp_cycle_callback_scheduler_statuses = ", ".join(
        sorted({oracle.sdp_cycle_callback_scheduler_status for oracle in result.oracles})
    )
    detected_sdp_cycle_counts = ", ".join(
        str(count)
        for count in sorted({oracle.detected_sdp_cycle_count for oracle in result.oracles})
    )
    scheduled_sdp_cycle_counts = ", ".join(
        str(count)
        for count in sorted({oracle.scheduled_sdp_cycle_count for oracle in result.oracles})
    )
    kocuk_cycle_family_scheduler_statuses = ", ".join(
        sorted({oracle.kocuk_cycle_family_scheduler_status for oracle in result.oracles})
    )
    kocuk_cycle_topology_scope_statuses = ", ".join(
        sorted({oracle.kocuk_cycle_topology_scope_status for oracle in result.oracles})
    )
    supported_kocuk_cycle_family_lengths = ", ".join(
        sorted(
            {
                ",".join(
                    str(length)
                    for length in oracle.supported_kocuk_cycle_family_lengths
                )
                for oracle in result.oracles
            }
        )
    )
    detected_kocuk_cycle_family_counts = ", ".join(
        str(count)
        for count in sorted(
            {oracle.detected_kocuk_cycle_family_count for oracle in result.oracles}
        )
    )
    scheduled_kocuk_cycle_family_counts = ", ".join(
        str(count)
        for count in sorted(
            {oracle.scheduled_kocuk_cycle_family_count for oracle in result.oracles}
        )
    )
    unsupported_kocuk_cycle_family_counts = ", ".join(
        str(count)
        for count in sorted(
            {oracle.unsupported_kocuk_cycle_family_count for oracle in result.oracles}
        )
    )
    bnu_tap_domain_statuses = ", ".join(
        sorted({cut.bnu_tap_domain_status for cut in result.cuts})
    )
    bnu_tap_counts = ", ".join(
        str(count) for count in sorted({cut.bnu_tap_count for cut in result.cuts})
    )
    bnu_covered_tap_counts = ", ".join(
        str(count)
        for count in sorted({cut.bnu_covered_tap_count for cut in result.cuts})
    )
    bnu_missing_tap_counts = ", ".join(
        str(count)
        for count in sorted({cut.bnu_missing_tap_count for cut in result.cuts})
    )
    raw_symbolic_projection_statuses = ", ".join(
        sorted({cut.raw_symbolic_projection_status for cut in result.cuts})
    )
    oracle_statuses = ", ".join(sorted({oracle.status for oracle in result.oracles}))
    oracle_solved_node_counts = ", ".join(
        str(count)
        for count in sorted({oracle.solved_node_count for oracle in result.oracles})
    )
    scenario_oracle_groups = result.scenario_oracles or tuple(
        (oracle,) for oracle in result.oracles
    )
    scenario_oracles = tuple(
        oracle
        for oracle_group in scenario_oracle_groups
        for oracle in oracle_group
    )
    scenario_oracle_statuses = ", ".join(
        sorted({oracle.status for oracle in scenario_oracles})
    )
    scenario_kocuk_callback_policy_statuses = ", ".join(
        sorted({oracle.kocuk_callback_policy_status for oracle in scenario_oracles})
    )
    scenario_oracle_solved_node_counts = ", ".join(
        str(count)
        for count in sorted({oracle.solved_node_count for oracle in scenario_oracles})
    )
    scenario_oracle_widths = ", ".join(
        str(count)
        for count in sorted({len(oracle_group) for oracle_group in scenario_oracle_groups})
    )
    scenario_load_multipliers = ", ".join(
        sorted({str(cut.scenario_load_multipliers) for cut in result.cuts})
    )
    scenario_probability_rows = ", ".join(
        sorted({str(cut.scenario_probabilities) for cut in result.cuts})
    )
    has_load_scaled_scenarios = any(
        abs(multiplier - 1.0) > 1e-12
        for cut in result.cuts
        for multiplier in cut.scenario_load_multipliers
    )
    scenario_cut_values = "; ".join(
        sorted(
            {
                str(tuple(round(value, 10) for value in cut.scenario_cut_values))
                for cut in result.cuts
            }
        )
    )
    scenario_cglp_certificate_counts = "; ".join(
        sorted({str(cut.scenario_cglp_certificate_counts) for cut in result.cuts})
    )
    scenario_cglp_certificate_residual_max = max(
        (
            residual
            for cut in result.cuts
            for residual in cut.scenario_cglp_certificate_residuals
        ),
        default=0.0,
    )
    scenario_raw_multiplier_row_ledger_statuses = ", ".join(
        sorted(
            {
                status
                for cut in result.cuts
                for status in cut.scenario_raw_multiplier_row_ledger_statuses
            }
        )
    )
    raw_pst_recourse_matrix_parametric_row_count = sum(
        cut.raw_pst_recourse_matrix_parametric_row_count
        for cut in result.cuts
    )
    raw_pst_parametric_row_count = sum(
        cut.raw_pst_parametric_row_count for cut in result.cuts
    )
    raw_pst_recourse_matrix_coefficient_l1 = sum(
        cut.raw_pst_recourse_matrix_coefficient_l1
        for cut in result.cuts
    )
    raw_pst_recourse_matrix_cglp_row_count = sum(
        cut.raw_pst_recourse_matrix_cglp_row_count
        for cut in result.cuts
    )
    raw_pst_recourse_matrix_cglp_statuses = ", ".join(
        sorted(
            {
                cut.raw_pst_recourse_matrix_cglp_status
                for cut in result.cuts
                if cut.raw_pst_parametric_row_count > 0
            }
        )
    )
    max_raw_pst_recourse_matrix_selected_residual = max(
        (
            cut.max_raw_pst_recourse_matrix_selected_residual
            for cut in result.cuts
            if cut.raw_pst_parametric_row_count > 0
        ),
        default=float("inf"),
    )
    complement_floor_cuts = tuple(
        cut for cut in result.cuts
        if cut.row_mode.endswith("_with_complement_floor")
    )
    complement_floor_certificate_status = (
        "NOT_USED"
        if not complement_floor_cuts
        else (
            "PASS"
            if all(
                cut.bnu_missing_tap_count > 0
                and "WITH_COMPLEMENT_FLOOR" in cut.bnu_tap_domain_status
                and cut.cglp_certificate_count == cut.dual_row_count + 1
                and all(
                    count == cut.dual_row_count + 1
                    for count in cut.scenario_cglp_certificate_counts
                )
                for cut in complement_floor_cuts
            )
            else "FAIL"
        )
    )
    scenario_cut_oracle_lower_statuses = ", ".join(
        sorted({cut.scenario_cut_oracle_lower_status for cut in result.cuts})
    )
    scenario_cut_oracle_lower_slacks = tuple(
        slack
        for cut in result.cuts
        for slack in cut.scenario_cut_oracle_lower_slacks
    )
    scenario_cut_oracle_lower_slack_min = min(
        scenario_cut_oracle_lower_slacks,
        default=0.0,
    )
    scenario_cut_oracle_lower_slack_max = max(
        scenario_cut_oracle_lower_slacks,
        default=0.0,
    )
    scenario_aggregated_cut_oracle_lower_slack_min = min(
        (
            cut.scenario_aggregated_cut_oracle_lower_slack
            for cut in result.cuts
        ),
        default=0.0,
    )
    scenario_cut_oracle_lower_violation_max = max(
        (-slack for slack in scenario_cut_oracle_lower_slacks),
        default=0.0,
    )
    scenario_cut_oracle_lower_violation_max = max(
        scenario_cut_oracle_lower_violation_max,
        0.0,
    )
    tap_domain_count = len(result.final_master_y)
    master_visited_tap_count = len(set(result.evaluated_taps))
    master_visited_all_taps = (
        tap_domain_count > 0 and master_visited_tap_count == tap_domain_count
    )
    selector_bundle_cuts = tuple(
        cut
        for cut in result.cuts
        if cut.row_mode == "finite_domain_bnu_selector_cut_from_cglp_bundle"
    )
    finite_domain_selector_bundle_status = (
        "PASS"
        if selector_bundle_cuts
        and all(cut.validated_all_taps for cut in selector_bundle_cuts)
        and not master_visited_all_taps
        else ("NOT_USED" if not selector_bundle_cuts else "FAIL")
    )
    selector_bundle_targets = "; ".join(
        sorted({str(cut.domain_bundle_target_taps) for cut in selector_bundle_cuts})
    )
    selector_bundle_values = "; ".join(
        sorted(
            {
                str(tuple(round(value, 10) for value in cut.domain_bundle_cut_values))
                for cut in selector_bundle_cuts
            }
        )
    )
    selector_bundle_oracle_statuses = ", ".join(
        sorted({cut.domain_bundle_cut_oracle_lower_status for cut in selector_bundle_cuts})
    )
    selector_bundle_oracle_slacks = tuple(
        slack
        for cut in selector_bundle_cuts
        for slack in cut.domain_bundle_cut_oracle_lower_slacks
    )
    selector_bundle_scenario_oracle_slacks = tuple(
        slack
        for cut in selector_bundle_cuts
        for row in cut.domain_bundle_scenario_cut_oracle_lower_slacks
        for slack in row
    )
    selector_bundle_all_oracle_slacks = (
        selector_bundle_oracle_slacks + selector_bundle_scenario_oracle_slacks
    )
    selector_bundle_oracle_slack_min = min(
        selector_bundle_all_oracle_slacks,
        default=0.0,
    )
    selector_bundle_oracle_slack_max = max(
        selector_bundle_all_oracle_slacks,
        default=0.0,
    )
    selector_bundle_oracle_violation_max = max(
        (-slack for slack in selector_bundle_all_oracle_slacks),
        default=0.0,
    )
    selector_bundle_oracle_violation_max = max(
        selector_bundle_oracle_violation_max,
        0.0,
    )
    selector_bundle_cglp_certificate_statuses = ", ".join(
        sorted({cut.domain_bundle_cglp_certificate_status for cut in selector_bundle_cuts})
    )
    selector_bundle_cglp_certificate_count = sum(
        cut.domain_bundle_cglp_certificate_count for cut in selector_bundle_cuts
    )
    selector_bundle_cglp_certificate_residual_max = max(
        (
            cut.max_domain_bundle_cglp_certificate_residual
            for cut in selector_bundle_cuts
        ),
        default=0.0,
    )
    audit = result.finite_domain_bnu_audit
    limitation = (
        "active_kocuk_luo_two_stage_closure"
        if result.status == "COMPLETE"
        else "not_full_luo_mehrotra_closure"
    )
    lines = [
        "# Ring PST Benders Decomposition Progress",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `ring_pst_master_subproblem_cut_loop`",
        f"- limitation: `{limitation}`",
        "",
        "## Summary",
        "",
        f"- architecture_status: `{result.architecture_status}`",
        f"- bnu_connection_status: `{result.bnu_connection_status}`",
        f"- oracle_call_policy: `{result.oracle_call_policy}`",
        f"- bnu_cuts_drive_master: `{result.bnu_cuts_drive_master}`",
        f"- cglp_cuts_drive_master: `{result.cglp_cuts_drive_master}`",
        f"- master_solver_backed_cut_status: `{result.master_solver_backed_cut_status}`",
        (
            "- fixed_leaf_symbolic_multiplier_closure_status: "
            f"`{result.fixed_leaf_symbolic_multiplier_closure_status}`"
        ),
        (
            "- raw_multiplier_row_ledger_closure_status: "
            f"`{result.raw_multiplier_row_ledger_closure_status}`"
        ),
        (
            "- raw_pst_recourse_matrix_parametric_rows: "
            f"`{raw_pst_recourse_matrix_parametric_row_count}/"
            f"{raw_pst_parametric_row_count}`"
        ),
        (
            "- raw_pst_recourse_matrix_coefficient_l1: "
            f"`{raw_pst_recourse_matrix_coefficient_l1:.6g}`"
        ),
        (
            "- raw_pst_recourse_matrix_cglp_rows: "
            f"`{raw_pst_recourse_matrix_cglp_row_count}/"
            f"{raw_pst_parametric_row_count}`"
        ),
        (
            "- raw_pst_recourse_matrix_cglp_status: "
            f"`{raw_pst_recourse_matrix_cglp_statuses or 'NO_PST_RECOURSE_MATRIX_ROWS'}`"
        ),
        (
            "- max_raw_pst_recourse_matrix_selected_residual: "
            f"`{max_raw_pst_recourse_matrix_selected_residual:.3e}`"
        ),
        (
            "- pst_recourse_matrix_parametric_status: "
            f"`{result.pst_recourse_matrix_parametric_status}`"
        ),
        (
            "- parametric_perspective_floor_status: "
            f"`{result.parametric_perspective_floor_status}`"
        ),
        (
            "- parametric_perspective_core_weight: "
            f"`{result.parametric_perspective_core_weight:.6f}`"
        ),
        (
            "- parametric_perspective_floor_value: "
            f"`{result.parametric_perspective_floor_value:.10f}`"
        ),
        (
            "- parametric_perspective_floor_cuts: "
            f"`{result.parametric_perspective_floor_cut_count}`"
        ),
        (
            "- parametric_perspective_floor_dual_gap: "
            f"`{result.parametric_perspective_floor_dual_gap:.3e}`"
        ),
        (
            "- parametric_perspective_floor_solver_warnings: "
            f"`{result.parametric_perspective_floor_solver_warning_count}`"
        ),
        (
            "- parametric_perspective_obbt_status: "
            f"`{result.parametric_perspective_obbt_status}`"
        ),
        (
            "- parametric_perspective_obbt_cuts: "
            f"`{result.parametric_perspective_obbt_cut_count}`"
        ),
        (
            "- parametric_perspective_obbt_dual_gap: "
            f"`{result.parametric_perspective_obbt_dual_gap:.3e}`"
        ),
        (
            "- parametric_perspective_obbt_solver_warnings: "
            f"`{result.parametric_perspective_obbt_solver_warning_count}`"
        ),
        f"- strict_luo_decomposition_status: `{result.strict_luo_decomposition_status}`",
        (
            "- integrated_benders_kocuk_luo_status: "
            f"`{result.integrated_benders_kocuk_luo_status}`"
        ),
        (
            "- active_ring_kocuk_luo_solver_backed_closure_status: "
            f"`{result.active_ring_kocuk_luo_solver_backed_closure_status}`"
        ),
        (
            "- second_stage_branching_certificate_status: "
            f"`{result.second_stage_branching_certificate_status}`"
        ),
        (
            "- second_stage_branching_certificate_solved_nodes: "
            f"`{result.second_stage_branching_certificate_solved_nodes}`"
        ),
        (
            "- second_stage_branching_certificate_leaves: "
            f"`{result.second_stage_branching_certificate_leaf_count}`"
        ),
        (
            "- second_stage_branching_certificate_gap: "
            f"`{result.second_stage_branching_certificate_gap:.3e}`"
        ),
        f"- validated_fallback_cut_count: `{result.validated_fallback_cut_count}`",
        f"- best_tap: `{result.best_tap}`",
        f"- reported_solution_tap: `{result.reported_solution_tap}`",
        f"- objective_value: `{result.objective_value:.10f}`",
        f"- lower_bound: `{result.lower_bound:.10f}`",
        f"- gap: `{result.gap:.3e}`",
        f"- benders_gap_closed: `{result.benders_gap_closed}`",
        f"- theory_closure_status: `{result.theory_closure_status}`",
        f"- final_master_selected_tap: `{result.final_master_selected_tap}`",
        f"- final_master_eta: `{result.final_master_eta_value:.10f}`",
        f"- final_master_y: `{result.final_master_y}`",
        f"- final_master_cut_rows: `{result.final_master_cut_row_count}`",
        f"- final_master_active_cuts: `{result.final_master_active_cut_count}`",
        f"- final_master_cut_viol: `{result.final_master_max_cut_violation:.3e}`",
        f"- final_master_min_cut_slack: `{result.final_master_min_cut_slack:.3e}`",
        f"- first_selected_tap: `{result.first_selected_tap}`",
        f"- evaluated_taps: `{result.evaluated_taps}`",
        f"- master_visited_taps: `{master_visited_tap_count}/{tap_domain_count}`",
        f"- master_visited_all_taps: `{master_visited_all_taps}`",
        (
            "- finite_domain_selector_bundle_status: "
            f"`{finite_domain_selector_bundle_status}`"
        ),
        (
            "- finite_domain_selector_bundle_oracle_status: "
            f"`{selector_bundle_oracle_statuses or 'NOT_USED'}`"
        ),
        (
            "- finite_domain_selector_bundle_oracle_slack_range: "
            f"`[{selector_bundle_oracle_slack_min:.3e}, "
            f"{selector_bundle_oracle_slack_max:.3e}]`"
        ),
        (
            "- finite_domain_selector_bundle_oracle_violation_max: "
            f"`{selector_bundle_oracle_violation_max:.3e}`"
        ),
        (
            "- finite_domain_selector_bundle_cglp_certificate_status: "
            f"`{selector_bundle_cglp_certificate_statuses or 'NOT_USED'}`"
        ),
        (
            "- finite_domain_selector_bundle_cglp_certificates: "
            f"`{selector_bundle_cglp_certificate_count}`"
        ),
        (
            "- finite_domain_selector_bundle_cglp_cert_gap: "
            f"`{selector_bundle_cglp_certificate_residual_max:.3e}`"
        ),
        f"- finite_domain_selector_bundle_targets: `{selector_bundle_targets}`",
        f"- finite_domain_selector_bundle_values: `{selector_bundle_values}`",
        f"- pst_on_ring: `{result.pst_on_ring}`",
        f"- aggregation_status: `{result.aggregation_status}`",
        f"- scenario_load_multipliers: `{scenario_load_multipliers}`",
        f"- scenario_probability_rows: `{scenario_probability_rows}`",
        f"- scenario_cut_values: `{scenario_cut_values}`",
        (
            "- scenario_cglp_certificate_counts: "
            f"`{scenario_cglp_certificate_counts}`"
        ),
        (
            "- scenario_cglp_certificate_residual_max: "
            f"`{scenario_cglp_certificate_residual_max:.3e}`"
        ),
        (
            "- scenario_raw_multiplier_row_ledger_status: "
            f"`{scenario_raw_multiplier_row_ledger_statuses}`"
        ),
        (
            "- complement_floor_certificate_status: "
            f"`{complement_floor_certificate_status}`"
        ),
        f"- scenario_cut_oracle_lower_status: `{scenario_cut_oracle_lower_statuses}`",
        (
            "- scenario_cut_oracle_lower_slack_range: "
            f"`[{scenario_cut_oracle_lower_slack_min:.3e}, "
            f"{scenario_cut_oracle_lower_slack_max:.3e}]`"
        ),
        (
            "- scenario_aggregated_cut_oracle_lower_slack_min: "
            f"`{scenario_aggregated_cut_oracle_lower_slack_min:.3e}`"
        ),
        (
            "- scenario_cut_oracle_lower_violation_max: "
            f"`{scenario_cut_oracle_lower_violation_max:.3e}`"
        ),
        f"- dual_row_status: `{result.dual_row_status}`",
        (
            "- second_stage_oracle_min_solved_nodes: "
            f"`{result.second_stage_oracle_min_solved_nodes}`"
        ),
        f"- second_stage_oracle_status: `{oracle_statuses}`",
        f"- second_stage_oracle_solved_nodes: `{oracle_solved_node_counts}`",
        f"- second_stage_scenario_oracle_count: `{len(scenario_oracles)}`",
        f"- second_stage_scenario_oracle_widths: `{scenario_oracle_widths}`",
        f"- second_stage_scenario_oracle_status: `{scenario_oracle_statuses}`",
        (
            "- second_stage_scenario_kocuk_status: "
            f"`{result.second_stage_scenario_kocuk_status}`"
        ),
        (
            "- second_stage_scenario_kocuk_policy: "
            f"`{scenario_kocuk_callback_policy_statuses}`"
        ),
        (
            "- second_stage_scenario_oracle_solved_nodes: "
            f"`{scenario_oracle_solved_node_counts}`"
        ),
        f"- bnu_tap_domain_status: `{bnu_tap_domain_statuses}`",
        f"- bnu_tap_count: `{bnu_tap_counts}`",
        f"- bnu_covered_taps: `{bnu_covered_tap_counts}`",
        f"- bnu_missing_taps: `{bnu_missing_tap_counts}`",
        f"- raw_symbolic_projection_status: `{raw_symbolic_projection_statuses}`",
        f"- kocuk_callback_policy: `{kocuk_callback_policy_statuses}`",
        f"- three_cycle_callback_scheduler: `{cycle_callback_scheduler_statuses}`",
        f"- detected_three_cycles: `{detected_three_cycle_counts}`",
        f"- scheduled_three_cycles: `{scheduled_three_cycle_counts}`",
        f"- sdp_cycle_callback_scheduler: `{sdp_cycle_callback_scheduler_statuses}`",
        f"- detected_sdp_cycles: `{detected_sdp_cycle_counts}`",
        f"- scheduled_sdp_cycles: `{scheduled_sdp_cycle_counts}`",
        f"- kocuk_cycle_family_scheduler: `{kocuk_cycle_family_scheduler_statuses}`",
        f"- kocuk_cycle_topology_scope: `{kocuk_cycle_topology_scope_statuses}`",
        f"- supported_kocuk_cycle_family_lengths: `{supported_kocuk_cycle_family_lengths}`",
        f"- detected_kocuk_cycle_families: `{detected_kocuk_cycle_family_counts}`",
        f"- scheduled_kocuk_cycle_families: `{scheduled_kocuk_cycle_family_counts}`",
        f"- unsupported_kocuk_cycle_families: `{unsupported_kocuk_cycle_family_counts}`",
        "- cycle_mccormick_sep_loop: `KOCUK_SEP_M_CYCLE_CUT_LOOP`",
        "- cycle_sdp_sep_loop: `KOCUK_SEP_S_CYCLE_SDP_CUT_LOOP`",
        f"- cycle_sdp_supported_cycle_family: `{cycle_sdp_supported_family_statuses}`",
        f"- cycle_sdp_supported_cycle_lengths: `{cycle_sdp_supported_lengths}`",
        "- cycle_ms_sep_loop: `KOCUK_SEP_MS_CYCLE_MCCORMICK_SDP_CUT_LOOP`",
        f"- obbt_bound_tightening: `{obbt_statuses}`",
        f"- obbt_dual_improvement: `{obbt_dual_statuses}`",
        "- dynamic_at_envelope_cut_loop: `DYNAMIC_AT_ENVELOPE_CUT_LOOP`",
        "",
    ]
    if audit is not None:
        lines.extend([
            "## Finite-Domain BNU Audit",
            "",
            f"- finite_domain_bnu_audit_status: `{audit.status}`",
            f"- finite_domain_bnu_audit_selected_tap: `{audit.selected_tap}`",
            (
                "- finite_domain_bnu_audit_tap_coverage: "
                f"`{audit.covered_tap_count}/{audit.tap_count}`"
            ),
            f"- finite_domain_bnu_audit_missing_taps: `{audit.missing_tap_count}`",
            f"- finite_domain_bnu_audit_row_mode: `{audit.row_mode}`",
            f"- finite_domain_bnu_audit_leaves: `{audit.leaf_count}`",
            f"- finite_domain_bnu_audit_dual_leaves: `{audit.dual_backed_leaf_count}`",
            (
                "- finite_domain_bnu_audit_missing_dual_leaves: "
                f"`{audit.missing_dual_leaf_count}`"
            ),
            f"- finite_domain_bnu_audit_partition_status: `{audit.partition_status}`",
            f"- finite_domain_bnu_audit_partition_leaves: `{audit.partition_leaf_count}`",
            f"- finite_domain_bnu_audit_partition_gap: `{audit.partition_volume_gap:.3e}`",
            f"- finite_domain_bnu_audit_partition_depth: `{audit.partition_max_depth}`",
            f"- finite_domain_bnu_audit_dual_rows: `{audit.dual_row_count}`",
            (
                "- finite_domain_bnu_audit_cglp_certificates: "
                f"`{audit.cglp_certificate_count}`"
            ),
            (
                "- finite_domain_bnu_audit_cglp_cert_gap: "
                f"`{audit.max_cglp_certificate_residual:.3e}`"
            ),
            "",
        ])
    lines.extend([
        "## Iteration Trace",
        "",
        "| iter | tap | master_LB | master_cut_rows | master_active_cuts | master_cut_viol | master_min_cut_slack | oracle_LB | oracle_UB | incumbent | gap | cut_solves | separated_cuts | detected_cycles | scheduled_cycles | detected_sdp_cycles | scheduled_sdp_cycles | detected_kocuk_cycle_families | scheduled_kocuk_cycle_families | unsupported_kocuk_cycle_families | cycle_sep_cuts | cycle_sdp_sep_cuts | cycle_ms_sep_cuts | final_cut_viol | final_cycle_sep_viol | final_cycle_sdp_sep_viol | final_cycle_ms_sep_viol | scenarios | scenario_agg | dual_leaves | bnu_tap_status | bnu_taps | bnu_covered_taps | bnu_missing_taps | bnu_leaf_status | bnu_leaves | bnu_dual_leaves | bnu_missing_leaves | bnu_partition_status | bnu_partition_leaves | bnu_partition_gap | bnu_partition_depth | dual_row_gap | cglp_cert_gap | symbolic_rows | raw_pst_rows | raw_loss_rows | raw_param_rows | raw_loss_param_rows | raw_pst_mult_rows | raw_pst_mult_active | raw_pst_mult_l1 | raw_pst_sym_rows | raw_pst_sym_l1 | raw_pst_sym_resid | raw_affine_mult_rows | raw_affine_mult_active | raw_affine_mult_l1 | raw_affine_mult_const_l1 | raw_affine_sym_rows | raw_affine_sym_const_l1 | raw_affine_sym_resid | raw_conic_sym_rows | raw_conic_sym_l1 | raw_conic_sym_const_l1 | raw_conic_sym_resid | raw_symbolic_piece_rows | raw_symbolic_replaced_affine | raw_symbolic_source_rows | raw_symbolic_projected_rows | raw_symbolic_replaced_rows | raw_symbolic_unaccounted_rows | raw_symbolic_candidates | raw_symbolic_gap | raw_symbolic_node_cuts | raw_symbolic_node_gap | raw_symbolic_node_full_rows | raw_symbolic_node_selector_rows | raw_symbolic_node_nonselected_l1 | raw_symbolic_node_raw_const_l1 | raw_symbolic_coverage | raw_symbolic_covered_rows | raw_symbolic_uncovered_rows | raw_inventory_rows | raw_unexported_rows | raw_dual_obj_gap | raw_affine_rows | raw_conic_rows | raw_recourse_unexported | raw_affine_resid | raw_conic_resid | row_mode | cut |",
        "| " + " | ".join("---" for _ in range(93)) + " |",
    ])
    cut_offset = 0
    for row, oracle in zip(result.iterations, result.oracles):
        cut_count = max(1, row.generated_cut_count)
        cut_group = result.cuts[cut_offset:cut_offset + cut_count]
        cut_offset += cut_count
        cut = max(
            cut_group,
            key=lambda item: (item.bnu_covered_tap_count, item.dual_backed_leaf_count),
        )
        lines.append(
            f"| {row.iteration} | {row.selected_tap} | {row.master_lower_bound:.10f} | "
            f"{row.master_cut_row_count} | {row.master_active_cut_count} | "
            f"{row.max_master_cut_violation:.3e} | "
            f"{row.min_master_cut_slack:.3e} | "
            f"{row.oracle_lower_bound:.10f} | {row.oracle_upper_bound:.10f} | "
            f"{row.incumbent_tap} | {row.global_gap:.3e} | "
            f"{oracle.cut_loop_solve_count} | {oracle.separated_cut_count} | "
            f"{oracle.detected_three_cycle_count} | "
            f"{oracle.scheduled_three_cycle_count} | "
            f"{oracle.detected_sdp_cycle_count} | "
            f"{oracle.scheduled_sdp_cycle_count} | "
            f"{oracle.detected_kocuk_cycle_family_count} | "
            f"{oracle.scheduled_kocuk_cycle_family_count} | "
            f"{oracle.unsupported_kocuk_cycle_family_count} | "
            f"{oracle.cycle_mccormick_separated_cut_count} | "
            f"{oracle.cycle_sdp_separated_cut_count} | "
            f"{oracle.cycle_ms_separated_cut_count} | "
            f"{oracle.max_final_cut_violation:.3e} | "
            f"{oracle.max_final_cycle_mccormick_violation:.3e} | "
            f"{oracle.max_final_cycle_sdp_violation:.3e} | "
            f"{oracle.max_final_cycle_ms_violation:.3e} | "
            f"{cut.scenario_count} | {cut.scenario_aggregation_source} | "
            f"{cut.dual_backed_leaf_count} | {cut.bnu_tap_domain_status} | "
            f"{cut.bnu_tap_count} | {cut.bnu_covered_tap_count} | "
            f"{cut.bnu_missing_tap_count} | {cut.bnu_leaf_union_status} | "
            f"{cut.bnu_leaf_count} | {cut.bnu_dual_backed_leaf_count} | "
            f"{cut.bnu_missing_dual_leaf_count} | {cut.bnu_partition_status} | "
            f"{cut.bnu_partition_leaf_count} | {cut.bnu_partition_volume_gap:.3e} | "
            f"{cut.bnu_partition_max_depth} | {cut.max_dual_row_gap:.3e} | "
            f"{cut.max_cglp_certificate_residual:.3e} | {cut.symbolic_row_count} | "
            f"{cut.raw_pst_constraint_dual_row_count} | {cut.raw_pst_loss_dual_row_count} | "
            f"{cut.raw_pst_parametric_row_count} | {cut.raw_pst_loss_parametric_row_count} | "
            f"{cut.raw_pst_multiplier_row_count} | "
            f"{cut.raw_pst_multiplier_active_row_count} | "
            f"{cut.raw_pst_multiplier_coefficient_l1:.3e} | "
            f"{cut.raw_pst_symbolic_master_row_count} | "
            f"{cut.raw_pst_symbolic_master_coefficient_l1:.3e} | "
            f"{cut.max_raw_pst_symbolic_master_row_residual:.3e} | "
            f"{cut.raw_affine_multiplier_row_count} | "
            f"{cut.raw_affine_multiplier_active_row_count} | "
            f"{cut.raw_affine_multiplier_coefficient_l1:.3e} | "
            f"{cut.raw_affine_multiplier_constant_l1:.3e} | "
            f"{cut.raw_affine_symbolic_constant_row_count} | "
            f"{cut.raw_affine_symbolic_constant_l1:.3e} | "
            f"{cut.max_raw_affine_symbolic_constant_residual:.3e} | "
            f"{cut.raw_conic_symbolic_support_row_count} | "
            f"{cut.raw_conic_symbolic_support_coefficient_l1:.3e} | "
            f"{cut.raw_conic_symbolic_support_constant_l1:.3e} | "
            f"{cut.max_raw_conic_symbolic_support_residual:.3e} | "
            f"{cut.raw_symbolic_multiplier_piece_row_count} | "
            f"{cut.raw_symbolic_multiplier_replaced_affine_row_count} | "
            f"{cut.raw_symbolic_projection_source_row_count} | "
            f"{cut.raw_symbolic_projection_projected_row_count} | "
            f"{cut.raw_symbolic_projection_replaced_row_count} | "
            f"{cut.raw_symbolic_projection_unaccounted_row_count} | "
            f"{cut.raw_symbolic_multiplier_candidate_count} | "
            f"{cut.max_raw_symbolic_multiplier_objective_gap:.3e} | "
            f"{cut.raw_symbolic_node_cut_count} | "
            f"{cut.max_raw_symbolic_node_cut_value_gap:.3e} | "
            f"{cut.raw_symbolic_node_full_coefficient_row_count} | "
            f"{cut.raw_symbolic_node_selector_value_row_count} | "
            f"{cut.raw_symbolic_node_nonselected_coefficient_l1:.3e} | "
            f"{cut.raw_symbolic_node_raw_constant_l1:.3e} | "
            f"{cut.raw_symbolic_multiplier_coverage_status} | "
            f"{cut.raw_symbolic_multiplier_covered_solver_row_count} | "
            f"{cut.raw_symbolic_multiplier_uncovered_solver_row_count} | "
            f"{cut.raw_constraint_inventory_row_count} | "
            f"{cut.raw_constraint_inventory_unexported_count} | "
            f"{cut.max_raw_constraint_inventory_dual_objective_gap:.3e} | "
            f"{cut.raw_affine_recourse_row_count} | "
            f"{cut.raw_conic_recourse_row_count} | "
            f"{cut.raw_recourse_unexported_count} | "
            f"{cut.max_raw_affine_recourse_residual:.3e} | "
            f"{cut.max_raw_conic_recourse_residual:.3e} | "
            f"{cut.row_mode} | {row.cut_source} |"
        )
    lines.extend([
        "",
        "## Interpretation",
        "",
        "This is a real master-subproblem cut loop for the ring PST demo: the",
        "master solves over one-hot tap variables and eta, each selected tap",
        "calls the solver-backed Kocuk-style spatial BNB oracle with a dynamic",
        "AT envelope cut loop (`separated_cuts`). The Kocuk callback scheduler",
        "detects the supported oriented three-cycle embedding and the supported",
        "SDP cycle family, then stores the",
        "branch-index/sign map used by SEP(M), SEP(S), and SEP(M,S) rows,",
        "then separates Kocuk SEP(M)",
        "cycle-McCormick cuts (`cycle_sep_cuts`), and Kocuk SEP(S)",
        "cycle-SDP cuts (`cycle_sdp_sep_cuts`) for all detected simple-cycle",
        "minors before branching. When both",
        "cycle separators are active, the same node solution is separated",
        "against both `M_C^D` and `S_C` and recorded as SEP(M,S)",
        "(`cycle_ms_sep_cuts`) before re-solving. A",
        "Luo-Mehrotra-style scenario CGLP cut is added before the next",
        "master solve.",
        "When `scenarios` is greater than one, each finite-support scenario",
        "uses its configured ring PST recourse in the second-stage AC/SOCP",
        "oracle and CGLP row; load scaling is applied only when the scenario",
        "multipliers differ from 1.0. The scenario rows are then aggregated",
        "through Luo-Mehrotra worst-case probabilities.",
        *(
            ["This run includes load-scaled ring PST recourse scenarios."]
            if has_load_scaled_scenarios else []
        ),
        "The no-direct-tap-cost master keeps the same objective; when several",
        "one-hot tap vertices have the same cut-only lower bound, the reported",
        "trace resolves only that zero-cost tie by a center-first rule instead",
        "of inheriting the MILP solver's endpoint ordering.",
        "In finite-domain selector-bundle mode, the same BNU/CGLP row union",
        "also generates a binary one-hot master cut",
        "`eta >= sum_t theta_t y_t`, where each theta is the Luo worst-case",
        "scenario CGLP lower bound at that tap vertex. This is a master cut",
        "from BNU rows, not a tap-cost term and not a sidecar objective table.",
        "`finite_domain_selector_bundle_oracle_status` audits the same bundle",
        "against the solver-backed lower bound of every finite-domain tap",
        "region before the selector row is used by the master.",
        "`finite_domain_selector_bundle_cglp_certificate_status` audits the",
        "multiplier certificate for every tap-vertex CGLP solve in the bundle.",
        "The active selected-tap demo reports these selector-bundle fields as",
        "`NOT_USED` because it does not rely on all-tap auxiliary bundle rows.",
        "`reported_solution_tap` is the incumbent feasible PST tap returned by",
        "the Benders loop. The `final_master_*` fields are the lower-bound",
        "master certificate after all generated cuts are inserted; that master",
        "tap can differ from the incumbent when the optimality gap is already",
        "closed within tolerance.",
        "`master_visited_all_taps` records whether the master had to visit the",
        "whole tap domain before closing the numerical Benders gap.",
        "`scenario_cut_oracle_lower_status` checks the main recourse-to-cut",
        "link directly: each scenario CGLP cut value at the master-selected",
        "tap must be no larger than that scenario's solver-backed second-stage",
        "lower bound before worst-case probability aggregation.",
        "The CGLP rows now use audited SOCP dual rows from solved spatial",
        "leaves. In `selected_tap_raw_symbolic_multiplier_node_rows` mode,",
        "the selected second-stage Kocuk leaf exports its raw symbolic",
        "multiplier node row directly into the Luo-Mehrotra scenario-node",
        "CGLP. In the active master-selected tap-set mode, the same",
        "master-selected oracle also contributes an accumulated BNU row over",
        "the tap oracles already visited by the master. This is the BNU-style",
        "leaf-union connection used by this validation run and it does not call",
        "an auxiliary oracle for every tap. In finite-domain parametric mode",
        "each tap instead gets its own local one-hot leaf region before the",
        "CGLP projection.",
        "`bnu_tap_status`, `bnu_taps`, `bnu_covered_taps`, and",
        "`bnu_missing_taps` audit whether the CGLP node union covers only the",
        "selected first-stage tap, the accumulated master-selected tap set,",
        "or the whole finite tap domain.",
        "When present, the finite-domain BNU audit section is a non-driving",
        "sidecar: it runs all-tap local-region CGLP coverage and certificate",
        "checks separately from the cuts used by the master. In selector-bundle",
        "mode, the driving master row is the finite-domain selector cut",
        "reported in the summary, not this audit sidecar.",
        "`bnu_leaf_status`, `bnu_leaves`, `bnu_dual_leaves`, and",
        "`bnu_missing_leaves` audit the BNU leaf-union handoff into the",
        "CGLP: selected-tap mode must account for every solved leaf in the",
        "selected Kocuk oracle and explicitly expose any solved leaf that",
        "lacks a solver dual row. This is still a selected-tap BNU audit,",
        "not a full finite-domain parametric Luo-Mehrotra closure; when the",
        "selected-tap raw-symbolic BNU path covers every solved dual-backed",
        "leaf, its label is",
        "`SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC`.",
        "`bnu_partition_status`, `bnu_partition_leaves`,",
        "`bnu_partition_gap`, and `bnu_partition_depth` carry the Kocuk",
        "spatial leaf partition certificate into the BNU/CGLP trace, auditing",
        "the leaf-box cover that Luo-Mehrotra uses when taking the union of",
        "scenario-node epigraph rows. This is still partition evidence for",
        "the current selected-tap spatial tree, not full symbolic closure.",
        "In selected-tap BNU and finite-domain local-region modes,",
        "`cglp_cert_gap` records the scenario-node CGLP multiplier-certificate",
        "residual that reconstructs the reported master cut from the node rows.",
        "`master_cut_rows`, `master_active_cuts`, `master_cut_viol`, and",
        "`master_min_cut_slack` audit the current master MILP solution against",
        "the previously generated `eta >= cut(y)` rows, so generated CGLP/Benders",
        "cuts are visibly enforced rather than only reported. The final master",
        "solve repeats the same audit in the summary fields prefixed by",
        "`final_master_`; those fields also expose the final one-hot tap vector",
        "and eta value whose objective value is the reported Benders lower bound.",
        "The summary field `bnu_connection_status` records whether",
        "BNU/CGLP cuts drive master rows, including cases where",
        "pure selected-tap BNU cuts drive master rows and cases where",
        "selected-tap and accumulated master-selected tap-set BNU cuts both",
        "drive the master. The active cut pool keeps the selected-tap raw",
        "symbolic row tight at the current master point, adds an all-domain",
        "tap-set raw-symbolic BNU row over previously master-selected oracles,",
        "and adds a separate complement floor region for unvisited taps, so the",
        "master sees all-tap-valid CGLP rows rather than a post-hoc integer fallback.",
        "`second_stage_oracle_min_solved_nodes` records the minimum spatial BNB",
        "node count required for the Benders-driving second-stage oracles, not",
        "only for a sidecar branching certificate.",
        "A selected-tap raw row that would cut off the incumbent feasible upper",
        "bound is capped at that incumbent one-hot point before it can enter",
        "the master.",
        "`complement_floor_certificate_status` records whether every active",
        "complement-floor cut carries the extra CGLP certificate row in every",
        "finite-support scenario before it can protect unvisited tap regions.",
        "When a selected-tap raw CGLP certificate is insufficient, the active",
        "no-selector path generates the complement-floor CGLP row before any",
        "tap-domain AC sweep, and strict solver-backed validation disables the",
        "post-hoc AC-sweep fallback.",
        "The active solver-backed closure gate also rejects any cut whose",
        "row mode or source is a post-hoc fallback, even if other certificate",
        "status strings have been supplied as passing.",
        "The strict Luo and integrated Benders-Kocuk-Luo gates perform the",
        "same fallback identity check, so zero fallback counts alone are not",
        "accepted as proof.",
        "The integrated and active gates also reject a closure claim when the",
        "master has visited the whole tap domain; the active complete demo",
        "keeps `master_visited_all_taps` false.",
        "`pst_recourse_matrix_parametric_status` now requires raw PST rows",
        "to export tap-domain `W(y)` coefficient snapshots and for each active",
        "PST-dependent master cut to pass through a fixed-region CGLP row.",
        "When `integrated_benders_kocuk_luo_status` is `PASS`, the reported",
        "nonzero incumbent is certified before full finite-domain master",
        "visitation and without the selector-bundle oracle.",
        "In finite-domain selector-bundle mode,",
        "`master_visited_all_taps` is the explicit audit of whether the master",
        "closed by visiting the whole finite tap domain.",
        "In the older selected-tap dual-objective mode, each dual objective",
        "row is recorded as a perspective leaf-epigraph row of the form",
        "eta >= theta_leaf * y_t; that mode is still not a raw AC/SOCP",
        "constraint multiplier row.",
        "The trace also counts raw PST-dependent balance and loss epigraph dual rows extracted",
        "from the solved SOCP nodes as a prerequisite for raw multiplier cuts.",
        "`raw_pst_mult_rows` and `raw_pst_mult_l1` audit the contribution of those",
        "finite-domain `W x >= r - T y` rows after applying their solver multipliers;",
        "this is still a contribution audit, not the final symbolic master cut.",
        "`raw_pst_sym_rows` and `raw_pst_sym_l1` expose raw PST symbolic master-row candidates",
        "of the form lambda * (r - T y), with",
        "`raw_pst_sym_resid` auditing the source row activity.",
        "`raw_affine_mult_rows`, `raw_affine_mult_l1`, and `raw_affine_mult_const_l1`",
        "add a raw affine multiplier contribution audit for every exported non-SOC",
        "affine recourse row; this is recourse-row multiplier evidence, not yet a",
        "complete symbolic parametric master cut.",
        "`raw_affine_sym_rows` and `raw_affine_sym_const_l1` expose raw affine symbolic constant-row candidates",
        "of the form lambda * b for non-SOC rows that do not carry a first-stage",
        "technology coefficient.",
        "`raw_conic_sym_rows`, `raw_conic_sym_l1`, and `raw_conic_sym_const_l1`",
        "expose raw conic symbolic support-row candidates from SOC dual vectors",
        "applied to the exported `SOC(t, x)` row representation.",
        "`raw_symbolic_piece_rows`, `raw_symbolic_replaced_affine`, and",
        "`raw_symbolic_candidates` assemble the raw PST, affine, and conic",
        "symbolic pieces into leaf-level raw symbolic multiplier candidates.",
        "The PST parametric symbolic rows replace their fixed-y affine source",
        "rows in this raw symbolic multiplier objective reconstruction audit;",
        "`raw_symbolic_gap` is the audited gap to the solver dual objective.",
        "`raw_symbolic_source_rows`, `raw_symbolic_projected_rows`,",
        "`raw_symbolic_replaced_rows`, and `raw_symbolic_unaccounted_rows`",
        "audit the row-level handoff from raw PST, affine, and conic symbolic",
        "pieces into the node cut: every source row must either be projected",
        "into the raw symbolic node row or explicitly replaced by its",
        "PST-parametric counterpart before the CGLP projection.",
        "In selected-tap and master-selected tap-set BNU modes, raw symbolic",
        "multiplier node cuts feed the CGLP directly from the selected Kocuk",
        "leaf and from the accumulated selected-tap fixed regions. In",
        "finite-domain local-region mode, they feed the CGLP after fixed-tap",
        "local-region normalization. `raw_symbolic_node_cuts` counts those rows,",
        "`raw_symbolic_node_gap` audits the raw symbolic value at the",
        "source leaf before normalization or direct projection, and",
        "`raw_symbolic_node_full_rows`/`raw_symbolic_node_selector_rows`",
        "separate full raw multiplier expressions from value-only selector",
        "rows before the CGLP handoff.",
        "`raw_symbolic_coverage` records whether all fixed-leaf raw AC/SOCP",
        "solver dual constraints have been exported as raw affine or SOC",
        "recourse rows before assembling the symbolic multiplier node row.",
        "All solver constraints audited at each leaf are also counted in",
        "`raw_inventory_rows`; `raw_unexported_rows` is the PST-parametric",
        "`W x >= r - T y` export backlog inside that inventory, not the same",
        "as fixed-leaf raw affine/SOC recourse-row coverage.",
        "The `raw_dual_obj_gap` column audits raw multiplier dual objective reconstruction",
        "against the solver-backed leaf dual objective before any master cut claim.",
        "The trace also exports non-SOC affine recourse rows and SOC conic recourse rows",
        "from the raw solver constraints; `raw_recourse_unexported` is zero only for",
        "this fixed-leaf recourse-row export, not for symbolic master-cut closure.",
        "The PST-dependent balance/loss rows are also exported as finite-domain",
        "`W x >= r - T y` rows; the broader recourse-row export is fixed-leaf evidence,",
        "not yet a complete symbolic master-cut export.",
        "The trace records a scenario-node CGLP multiplier-certificate",
        "residual for selected-tap BNU and local-region projections.",
        "Those row-ledger fields are the certificate surface used by the",
        "active Kocuk/Luo closure; configurations that fail any gate remain",
        "labeled PARTIAL rather than complete.",
    ])
    return "\n".join(lines) + "\n"
