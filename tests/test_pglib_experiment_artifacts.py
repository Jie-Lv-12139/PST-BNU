import hashlib
import json
import unittest
from pathlib import Path

from pglib_artifact_test_support import benchmark_result_from_record
from pst_decomp.pglib_publication_benchmark import render_pglib_publication_benchmark_report


RESULTS = Path("results/experiments")
DIRECT_SOLVER_TERMINATIONS = frozenset({"optimal", "optimal_inaccurate"})
LUO_TERMINATIONS = frozenset({
    "gap_tolerance",
    "iteration_limit",
    "master_infeasible",
    "oracle_incomplete",
    "repeated_master_point_no_progress",
    "wall_time_limit",
})
def _placement_scope_fields(scope):
    fields = {}
    flags = set()
    for token in scope.split(";"):
        if "=" in token:
            key, value = token.split("=", 1)
            fields[key] = value
        else:
            flags.add(token)
    return fields, flags


class PGLibExperimentArtifactTests(unittest.TestCase):
    def test_case5_robust_b0_b1_reference_artifact_closes_nonzero_truth(self):
        stem = "pglib_case5_comparators_tv2-rho20-b0-b1-truth"
        raw = json.loads((RESULTS / f"{stem}.json").read_text())
        report = (RESULTS / f"{stem}.md").read_text()
        rows = {row["method"]: row for row in raw["rows"]}
        zero_audit = raw["zero_tap_scenario_audit"]
        truth_audit = raw["truth_tap_audit"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(tuple(rows), ("B0", "B1"))
        self.assertEqual(raw["truth_tap_vector"], [-2])
        self.assertEqual(raw["direct_tap_cost"], 0.0)
        self.assertTrue(raw["pst_on_cycle"])
        self.assertEqual(rows["B0"]["scenario_oracle_calls"], 2)
        self.assertEqual(rows["B1"]["scenario_oracle_calls"], 6)
        self.assertEqual(rows["B1"]["status"], "PASS")
        self.assertEqual(rows["B1"]["tap_vector"], [-2])
        self.assertLessEqual(rows["B1"]["gap_percent"], 1e-4)
        self.assertEqual(zero_audit["budget_policy"], "SHARED_TOTAL")
        self.assertEqual(truth_audit["budget_policy"], "PER_TAP_SCENARIO")
        self.assertEqual(truth_audit["coverage_status"], "COMPLETE")
        self.assertTrue(truth_audit["objective_gap_closed"])
        self.assertTrue(truth_audit["tap_identity_certified"])
        self.assertEqual(truth_audit["certified_truth_tap_vector"], [-2])
        self.assertEqual(len(truth_audit["tap_rows"]), 3)
        self.assertTrue(
            all(
                len(tap_row["scenario_rows"]) == 2
                for tap_row in truth_audit["tap_rows"]
            )
        )
        self.assertIn("Robust B0 Zero-Tap Audit", report)
        self.assertIn("Robust B1 Tap Truth Audit", report)

    def test_case14_exactness_artifact_is_physical_and_nonzero(self):
        raw = json.loads((RESULTS / "pglib_case14_comparators.json").read_text())
        report = (RESULTS / "pglib_case14_comparators.md").read_text()
        rows = {row["method"]: row for row in raw["rows"]}

        self.assertEqual(raw["status"], "PASS")
        self.assertEqual(raw["source_sha256"], "bd5c568621de65e4b0922317010868bc7fa94173807faa10ea8fdbbe77c28106")
        self.assertEqual(raw["pst_branch_indices"], [1])
        self.assertEqual(raw["truth_tap_vector"], [-2])
        self.assertEqual(raw["direct_tap_cost"], 0.0)
        self.assertEqual(tuple(rows), ("B0", "B1", "B2", "B3", "B4", "B5", "M"))

        self.assertEqual(rows["B0"]["selector_encoding"], "NOT_APPLICABLE")
        self.assertFalse(rows["B0"]["active_path_materialized_tap_vectors"])
        self.assertEqual(rows["B1"]["selector_encoding"], "EXHAUSTIVE_CARTESIAN_AUDIT")
        self.assertEqual(rows["B1"]["cartesian_tap_vector_count"], 7)
        self.assertTrue(rows["B1"]["active_path_materialized_tap_vectors"])

        for method in ("B2", "B3", "B4", "B5", "M"):
            self.assertEqual(
                rows[method]["selector_encoding"],
                "factorized_per_pst_one_hot",
            )
            self.assertEqual(rows[method]["selector_binary_count"], 7)
            self.assertEqual(rows[method]["cartesian_tap_vector_count"], 7)
            self.assertFalse(rows[method]["active_path_materialized_tap_vectors"])
            self.assertTrue(rows[method]["termination_reason"])

        for method, row in rows.items():
            self.assertGreater(row["wall_seconds"], 0.0, method)
            self.assertGreaterEqual(row["gap_percent"], 0.0, method)
        self.assertEqual(len(rows["B2"]["tap_vector"]), raw["pst_count"])
        for tap, domain in zip(rows["B2"]["tap_vector"], raw["tap_domains"]):
            self.assertIn(tap, domain)
        self.assertIn(
            rows["B2"]["termination_reason"],
            DIRECT_SOLVER_TERMINATIONS,
        )

        for method in ("B2", "B5", "M"):
            self.assertEqual(rows[method]["perspective_local_copy_count"], 28)
            self.assertEqual(rows[method]["perspective_anchor_count"], 8)
        for method in ("B3", "B4"):
            self.assertEqual(rows[method]["perspective_local_copy_count"], 0)
            self.assertEqual(rows[method]["perspective_anchor_count"], 0)

        materializing_methods = {
            method
            for method, row in rows.items()
            if row["active_path_materialized_tap_vectors"]
        }
        self.assertEqual(materializing_methods, {"B1"})
        for method in ("B1", "B3", "B4", "B5", "M"):
            self.assertEqual(rows[method]["tap_vector"], [-2])
        for method in ("B3", "B4", "B5", "M"):
            self.assertIn(rows[method]["termination_reason"], LUO_TERMINATIONS)
        for method, row in rows.items():
            self.assertEqual(row["status"], "PASS", method)
            self.assertLessEqual(row["ac_balance_residual"], 1e-6, method)
            self.assertLessEqual(row["max_limit_violation"], 1e-6, method)
        self.assertEqual(rows["B2"]["model_solve_count"], 1)
        self.assertEqual(rows["M"]["branching_oracles"], 0)
        self.assertIn("Selector encoding", report)
        self.assertIn("Cartesian points", report)
        self.assertIn("Trans readiness: PARTIAL", report)

    def test_case14_markdown_is_exact_production_render_of_json(self):
        raw = json.loads((RESULTS / "pglib_case14_comparators.json").read_text())
        report = (RESULTS / "pglib_case14_comparators.md").read_text()
        result = benchmark_result_from_record(raw)

        status_line = next(
            line for line in report.splitlines() if line.startswith("Status: ")
        )
        self.assertEqual(status_line, f"Status: {raw['status']}")
        self.assertIn(
            f"The external B1 audit selects tap `{tuple(raw['truth_tap_vector'])}` "
            f"with objective `{raw['truth_objective']:.9f}`.",
            report,
        )
        self.assertEqual(report, render_pglib_publication_benchmark_report(result))

    def test_two_pst_artifact_closes_correctness_but_not_scaling_claim(self):
        raw = json.loads((RESULTS / "pglib_case5_pst2_comparators.json").read_text())
        report = (RESULTS / "pglib_case5_pst2_comparators.md").read_text()
        rows = {row["method"]: row for row in raw["rows"]}

        self.assertIn(raw["status"], {"PASS", "PARTIAL"})
        self.assertEqual(raw["pst_count"], 2)
        self.assertEqual(raw["pst_branch_indices"], [5, 2])
        self.assertTrue(raw["pst_on_cycle"])
        self.assertEqual(raw["truth_tap_vector"], [-1, 1])
        self.assertEqual(raw["direct_tap_cost"], 0.0)
        self.assertEqual(tuple(rows), ("B0", "B1", "B2", "B3", "B4", "B5", "M"))

        self.assertEqual(rows["B0"]["selector_encoding"], "NOT_APPLICABLE")
        self.assertFalse(rows["B0"]["active_path_materialized_tap_vectors"])
        self.assertEqual(rows["B1"]["selector_encoding"], "EXHAUSTIVE_CARTESIAN_AUDIT")
        self.assertEqual(rows["B1"]["cartesian_tap_vector_count"], 9)
        self.assertTrue(rows["B1"]["active_path_materialized_tap_vectors"])
        self.assertEqual(rows["B1"]["tap_vector"], [-1, 1])

        for method in ("B2", "B3", "B4", "B5", "M"):
            self.assertEqual(
                rows[method]["selector_encoding"],
                "factorized_per_pst_one_hot",
            )
            self.assertEqual(rows[method]["selector_binary_count"], 6)
            self.assertEqual(rows[method]["cartesian_tap_vector_count"], 9)
            self.assertFalse(rows[method]["active_path_materialized_tap_vectors"])
            self.assertTrue(rows[method]["termination_reason"])
            self.assertGreaterEqual(rows[method]["perspective_local_copy_count"], 0)
            self.assertGreaterEqual(rows[method]["perspective_anchor_count"], 0)

        self.assertEqual(rows["B2"]["model_solve_count"], 1)
        self.assertEqual(len(rows["B2"]["tap_vector"]), raw["pst_count"])
        for tap, domain in zip(rows["B2"]["tap_vector"], raw["tap_domains"]):
            self.assertIn(tap, domain)
        self.assertIn(
            rows["B2"]["termination_reason"],
            DIRECT_SOLVER_TERMINATIONS,
        )
        for method in ("B2", "B5", "M"):
            self.assertEqual(rows[method]["perspective_local_copy_count"], 24)
            self.assertEqual(rows[method]["perspective_anchor_count"], 7)
        for method in ("B3", "B4"):
            self.assertEqual(rows[method]["perspective_local_copy_count"], 0)
            self.assertEqual(rows[method]["perspective_anchor_count"], 0)
        for method in ("B3", "B4", "B5", "M"):
            self.assertIn(rows[method]["termination_reason"], LUO_TERMINATIONS)
        for method in ("B3", "B4", "B5", "M"):
            self.assertEqual(rows[method]["tap_vector"], [-1, 1])
        for method in ("B1", "B2", "B3", "B4", "B5", "M"):
            if rows[method]["status"] == "PASS":
                self.assertLessEqual(rows[method]["ac_balance_residual"], 1e-6)
                self.assertLessEqual(rows[method]["max_limit_violation"], 1e-6)

        expected_status = "PASS" if (
            all(row["status"] == "PASS" for row in rows.values())
            and all(
                rows[method]["tap_vector"] == [-1, 1]
                for method in ("B3", "B4", "B5", "M")
            )
        ) else "PARTIAL"
        self.assertEqual(raw["status"], expected_status)
        self.assertIn("Selector encoding", report)
        self.assertIn("Cartesian points", report)
        self.assertIn("Trans readiness: PARTIAL", report)

    def test_case30_complete_recourse_m_closes_factorized_kocuk_luo(self):
        stem = (
            "pglib_case30_pst2_comparators_"
            "complete-recourse-2f0d43b-b1-m-core2-1200s"
        )
        raw = json.loads((RESULTS / f"{stem}.json").read_text())
        report = (RESULTS / f"{stem}.md").read_text()
        rows = {row["method"]: row for row in raw["rows"]}
        m_row = rows["M"]
        cuts = m_row["cuts_by_family"]

        self.assertEqual(raw["status"], "PASS")
        self.assertEqual(tuple(rows), ("B1", "M"))
        self.assertEqual(raw["truth_tap_vector"], [1, -1])
        self.assertEqual(raw["direct_tap_cost"], 0.0)
        self.assertEqual(raw["pst_branch_indices"], [0, 17])
        self.assertTrue(raw["pst_on_cycle"])
        self.assertEqual(rows["B1"]["status"], "PASS")
        self.assertEqual(rows["B1"]["tap_vector"], [1, -1])

        self.assertEqual(m_row["status"], "PASS")
        self.assertEqual(m_row["tap_vector"], [1, -1])
        self.assertEqual(m_row["tap_cost"], 0.0)
        self.assertEqual(m_row["strict_luo_status"], "PASS")
        self.assertEqual(m_row["integrated_kocuk_luo_status"], "PASS")
        self.assertEqual(m_row["termination_reason"], "gap_tolerance")
        self.assertLessEqual(m_row["gap_percent"], 1e-4)
        self.assertLessEqual(m_row["ac_balance_residual"], 1e-6)
        self.assertLessEqual(m_row["max_limit_violation"], 1e-6)
        self.assertFalse(m_row["active_path_uses_exhaustive_truth"])
        self.assertFalse(m_row["active_path_materialized_tap_vectors"])
        self.assertEqual(m_row["selector_encoding"], "factorized_per_pst_one_hot")
        self.assertGreater(m_row["branching_oracles"], 0)
        self.assertEqual(m_row["missing_dual_leaves"], 0)
        self.assertGreater(cuts["leaf_parametric_master"], 0)
        self.assertEqual(cuts["leaf_feasibility_cut_required"], 10)
        self.assertEqual(cuts["leaf_feasibility_cut"], 10)
        self.assertEqual(cuts["leaf_hard_recourse_strengthening_attempt"], 2)
        self.assertEqual(cuts["leaf_hard_recourse_strengthening_cut"], 2)
        for family in (
            "leaf_parametric_solver_failure",
            "leaf_parametric_certificate_failure",
            "leaf_parametric_time_limit",
            "leaf_feasibility_cut_solver_failure",
            "leaf_feasibility_cut_certificate_failure",
            "leaf_feasibility_cut_time_limit",
            "leaf_hard_recourse_strengthening_solver_failure",
        ):
            self.assertEqual(cuts.get(family, 0), 0, family)
        self.assertIn("Status: PASS", report)
        self.assertIn("Trans readiness: PARTIAL", report)

    def test_case5_four_scenario_m_matches_independent_robust_ac_truth(self):
        decomposition = json.loads(
            (
                RESULTS
                / (
                    "pglib_case5_pst2_dro_saa_leaf_diagnostic-"
                    "complete-recourse-693db10-s1701.json"
                )
            ).read_text()
        )
        truth = json.loads(
            (
                RESULTS
                / "pglib_case5_pst2_robust_b1_saa_truth-s1701.json"
            ).read_text()
        )
        result = decomposition["result"]
        fingerprint = (
            "48ff05b8de1405ec0ea373d4a1a476dfa9a8cc265b0ba551adb66358eea90bfd"
        )

        self.assertEqual(
            decomposition["evidence_scope"],
            "DIAGNOSTIC_REPRODUCTION_NOT_PUBLICATION_EVIDENCE",
        )
        self.assertEqual(decomposition["scenario_set_fingerprint"], fingerprint)
        self.assertEqual(result["scenario_set_fingerprint"], fingerprint)
        self.assertEqual(truth["scenario_set_fingerprint"], fingerprint)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["strict_luo_status"], "PASS")
        self.assertEqual(result["integrated_kocuk_luo_status"], "PASS")
        self.assertEqual(result["termination_reason"], "gap_tolerance")
        self.assertEqual(result["best_tap_vector"], [-1, 1])
        self.assertEqual(result["tap_cost_total"], 0.0)
        self.assertEqual(result["scenario_count"], 4)
        self.assertEqual(result["selector_binary_count"], 6)
        self.assertEqual(result["selector_encoding"], "factorized_per_pst_one_hot")
        self.assertEqual(result["master_iteration_count"], 9)
        self.assertFalse(result["active_path_uses_exhaustive_truth"])
        self.assertFalse(result["active_path_materialized_tap_vectors"])
        self.assertEqual(result["branching_certificate_status"], "PASS")
        self.assertGreater(result["branching_oracle_count"], 0)
        self.assertGreater(result["spatial_node_count"], 0)
        self.assertEqual(result["missing_dual_leaf_count"], 0)
        self.assertEqual(result["missing_dual_row_count"], 0)
        self.assertGreater(result["leaf_parametric_master_cut_count"], 0)
        self.assertGreater(result["parametric_obbt_cut_count"], 0)
        for key in (
            "leaf_parametric_solver_failure_count",
            "leaf_parametric_certificate_failure_count",
            "leaf_parametric_time_limit_count",
            "leaf_feasibility_cut_solver_failure_count",
            "leaf_feasibility_cut_certificate_failure_count",
            "leaf_feasibility_cut_time_limit_count",
            "scenario_parallel_worker_failure_count",
        ):
            self.assertEqual(result[key], 0, key)

        self.assertEqual(
            result["leaf_hard_recourse_strengthening_attempted_count"],
            1,
        )
        self.assertEqual(result["leaf_hard_recourse_strengthening_cut_count"], 0)
        self.assertEqual(
            result["leaf_hard_recourse_strengthening_solver_failure_count"],
            1,
        )
        self.assertEqual(truth["status"], "PASS")
        self.assertEqual(truth["coverage_status"], "COMPLETE")
        self.assertTrue(truth["tap_identity_certified"])
        self.assertTrue(truth["objective_gap_closed"])
        self.assertEqual(truth["ac_oracle_calls"], 36)
        self.assertEqual(truth["certified_truth_tap_vector"], [-1, 1])
        self.assertEqual(
            truth["certified_truth_objective"],
            result["upper_bound"],
        )
        self.assertLessEqual(result["relative_gap"], 1e-6)
        self.assertLessEqual(truth["relative_gap"], 1e-6)
        self.assertGreater(truth["winner_dominance_margin"], 0.0)

    def test_case30_congestion_stress_screen_is_positive_but_partial(self):
        raw = json.loads(
            (
                RESULTS
                / "pglib_case30_pst2_congestion_stress_ac_screen-s1710.json"
            ).read_text()
        )

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(raw["screen_result"], "POSITIVE_CANDIDATE")
        self.assertEqual(raw["go_gate"], "PASS_FOR_SOLVER_HEAVY_PILOT")
        self.assertFalse(raw["formal_g4_authorized"])
        self.assertTrue(raw["physical_complete"])
        self.assertFalse(raw["cost_certification_complete"])
        self.assertFalse(raw["tap_identity_certified"])
        self.assertEqual(raw["pst_branch_indices"], [0, 17])
        self.assertEqual(raw["pst_step_degrees"], [1.75, 1.75])
        self.assertEqual(raw["tap_cost"], 0.0)
        self.assertTrue(raw["pst_on_cycle"])
        self.assertEqual(raw["ac_oracle_calls"], 37)
        self.assertEqual(len(raw["ac_rows"]), 36)
        self.assertEqual(len(raw["attempts"]), 2)
        self.assertEqual(
            sum(attempt["ac_oracle_calls"] for attempt in raw["attempts"]),
            37,
        )
        self.assertEqual(raw["worker_failure_count"], 0)
        self.assertTrue(
            all(row["physical_status"] == "PASS" for row in raw["ac_rows"])
        )
        self.assertEqual(
            {tuple(row["tap_vector"]) for row in raw["scenario_winners"]},
            {(1, -1), (1, 0)},
        )
        radius_rows = raw["radius_rows"]
        self.assertEqual(
            [row["radius"] for row in radius_rows],
            [0.0, 0.05, 0.1, 0.2],
        )
        self.assertEqual(radius_rows[0]["best_tap_vector"], [1, -1])
        self.assertEqual(radius_rows[-1]["best_tap_vector"], [1, 0])
        self.assertTrue(
            all(
                row["runner_up_margin"]
                >= raw["minimum_radius_winner_margin_required"]
                for row in radius_rows
            )
        )
        json.dumps(raw, allow_nan=False)

    def test_case30_congestion_stress_oos_design_screen_is_positive_but_partial(self):
        raw = json.loads(
            (
                RESULTS
                / "pglib_case30_pst2_congestion_stress_oos_design_screen-"
                "cal12x20-s2026071811.json"
            ).read_text()
        )

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(
            raw["go_gate"],
            "PASS_FOR_FORMAL_PROTOCOL_REDESIGN",
        )
        self.assertFalse(raw["formal_g4_authorized"])
        self.assertFalse(raw["global_cost_certification_complete"])
        self.assertTrue(raw["physical_complete"])
        self.assertEqual(raw["pst_branch_indices"], [0, 17])
        self.assertEqual(raw["pst_step_degrees"], [1.75, 1.75])
        self.assertEqual(raw["tap_cost"], 0.0)
        self.assertTrue(raw["pst_on_cycle"])
        self.assertEqual(raw["baseline_policy"]["tap_vector"], [1, -1])
        self.assertEqual(raw["candidate_policy"]["tap_vector"], [1, 0])
        self.assertEqual(raw["batch_count"], 12)
        self.assertEqual(raw["scenarios_per_batch"], 20)
        self.assertEqual(len(raw["ordered_factor_hashes"]), 240)
        self.assertEqual(len(set(raw["ordered_factor_hashes"])), 240)
        self.assertEqual(raw["ac_oracle_calls"], 514)
        self.assertEqual(raw["retry_ac_oracle_calls"], 30)
        self.assertEqual(raw["paired_quality_retry_ac_oracle_calls"], 4)
        self.assertEqual(
            [attempt["attempt_index"] for attempt in raw["attempts"]],
            [1, 2, 3],
        )
        self.assertEqual(
            [attempt["attempt_kind"] for attempt in raw["attempts"]],
            ["initial", "physical_retry", "paired_quality_retry"],
        )
        self.assertEqual(
            raw["paired_quality_flagged_scenario_count_before_retry"],
            2,
        )
        self.assertEqual(
            raw["paired_quality_flagged_scenario_count_after_retry"],
            0,
        )
        self.assertLessEqual(
            raw["maximum_paired_objective_difference_after_retry"],
            raw["paired_objective_consistency_threshold"],
        )
        self.assertLessEqual(
            raw["candidate_mean_cost_increase_fraction"],
            raw["maximum_mean_cost_increase_fraction"],
        )
        comparison = raw["paired_conditional_cvar_0p95_comparison"]
        self.assertLess(comparison["mean_candidate_minus_baseline"], 0.0)
        self.assertLess(comparison["confidence_interval_upper"], 0.0)
        self.assertTrue(
            all(
                row["candidate_minus_baseline_conditional_cvar_0p95"] < 0.0
                for row in raw["batch_rows"]
            )
        )
        self.assertLessEqual(
            raw["maximum_power_balance_residual_mva"],
            1e-6,
        )
        self.assertLessEqual(raw["maximum_limit_violation"], 1e-6)
        self.assertEqual(raw["worker_failure_count"], 0)
        json.dumps(raw, allow_nan=False)

    def test_case30_eight_scenario_rho0_training_preflight_closes(self):
        raw = json.loads(
            (
                RESULTS
                / "pglib_case30_pst2_congestion_stress_distribution_m_training-"
                "n8-s2026071911-rho0p0-main4700-certreserve500.json"
            ).read_text()
        )
        result = raw["result"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(raw["publication_status"], "PARTIAL_NOT_FORMAL_G4")
        self.assertEqual(raw["pilot_closure_gate"], "PASS")
        self.assertTrue(raw["distribution_training_preflight"])
        self.assertEqual(raw["distribution_training_preflight_gate"], "PASS")
        self.assertFalse(raw["formal_g4_authorized"])
        self.assertEqual(raw["total_variation_radius"], 0.0)
        self.assertEqual(raw["expected_screen_tap_vector"], [1, -1])
        self.assertTrue(raw["tap_matches_screen_incumbent"])
        self.assertEqual(raw["selected_tap_physical_status"], "PASS")
        self.assertEqual(len(raw["training_scenario_set"]["scenarios"]), 8)
        self.assertEqual(
            raw["training_scenario_set"]["generator_name"],
            "stratified_congestion_stress_jitter_v1",
        )
        self.assertEqual(
            raw["wall_budget_schedule"],
            {
                "outer_wall_seconds": 5200.0,
                "main_phase_wall_seconds": 4700.0,
                "branching_certificate_reserve_seconds": 500.0,
            },
        )
        self.assertTrue(
            all(value == 0 for value in raw["required_failure_counts"].values())
        )
        self.assertEqual(
            raw["optional_strengthening_diagnostics"][
                "cycle_sdp_solver_error_count"
            ],
            1,
        )
        self.assertEqual(
            raw["optional_strengthening_diagnostics"][
                "cycle_sdp_skipped_cycle_count"
            ],
            0,
        )
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["strict_luo_status"], "PASS")
        self.assertEqual(result["integrated_kocuk_luo_status"], "PASS")
        self.assertEqual(result["branching_certificate_status"], "PASS")
        self.assertEqual(result["branching_certificate_solved_nodes"], 3)
        self.assertEqual(result["certificate_spatial_nodes"], 24)
        self.assertEqual(result["best_tap_vector"], [1, -1])
        self.assertEqual(result["final_master"]["selected_tap_vector"], [1, -1])
        self.assertEqual(result["termination_reason"], "gap_tolerance")
        self.assertLessEqual(result["relative_gap"], 1e-4)
        self.assertEqual(result["master_iteration_count"], 9)
        self.assertEqual(result["scenario_count"], 8)
        self.assertGreater(result["main_loop_spatial_nodes"], 0)
        self.assertGreater(result["parametric_obbt_cut_count"], 0)
        self.assertGreater(result["raw_dual_row_count"], 0)
        self.assertLessEqual(result["max_cglp_certificate_residual"], 1e-7)
        self.assertEqual(result["final_master_ac_recovery_status"], "NOT_NEEDED")
        json.dumps(raw, allow_nan=False)

    def test_case30_eight_scenario_rho02_exposes_one_bad_terminal_ac_row(self):
        raw = json.loads(
            (
                RESULTS
                / "pglib_case30_pst2_congestion_stress_distribution_m_training-"
                "n8-s2026071911-rho0p2-main4700-certreserve500.json"
            ).read_text()
        )
        result = raw["result"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(raw["publication_status"], "PARTIAL_NOT_FORMAL_G4")
        self.assertEqual(raw["pilot_closure_gate"], "PARTIAL")
        self.assertTrue(raw["distribution_training_preflight"])
        self.assertEqual(raw["distribution_training_preflight_gate"], "PARTIAL")
        self.assertFalse(raw["formal_g4_authorized"])
        self.assertEqual(raw["total_variation_radius"], 0.2)
        self.assertEqual(raw["expected_screen_tap_vector"], [1, 0])
        self.assertFalse(raw["tap_matches_screen_incumbent"])
        self.assertEqual(raw["selected_tap_physical_status"], "PASS")
        self.assertTrue(
            all(value == 0 for value in raw["required_failure_counts"].values())
        )

        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["strict_luo_status"], "PASS")
        self.assertEqual(result["integrated_kocuk_luo_status"], "PASS")
        self.assertEqual(result["branching_certificate_status"], "PASS")
        self.assertEqual(result["best_tap_vector"], [1, -1])
        self.assertEqual(result["final_master"]["selected_tap_vector"], [1, 0])
        self.assertEqual(result["termination_reason"], "gap_tolerance")
        self.assertLessEqual(result["relative_gap"], 1e-4)
        self.assertEqual(result["final_master_ac_recovery_status"], "NOT_NEEDED")

        terminal = result["iterations"][-1]
        scenario_gaps = [
            upper - lower
            for lower, upper in zip(
                terminal["scenario_lower_bounds"],
                terminal["scenario_upper_bounds"],
            )
        ]
        self.assertGreater(scenario_gaps[4], 50.0)
        self.assertLess(
            max(gap for index, gap in enumerate(scenario_gaps) if index != 4),
            0.01,
        )
        json.dumps(raw, allow_nan=False)

    def test_case30_rho02_quality_recovery_switches_tap_but_not_certificate(self):
        raw = json.loads(
            (
                RESULTS
                / "pglib_case30_pst2_congestion_stress_distribution_m_training-"
                "n8-s2026071911-rho0p2-main4700-certreserve500-"
                "quality-recovery.json"
            ).read_text()
        )
        result = raw["result"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(raw["publication_status"], "PARTIAL_NOT_FORMAL_G4")
        self.assertEqual(raw["pilot_closure_gate"], "PARTIAL")
        self.assertEqual(raw["distribution_training_preflight_gate"], "PARTIAL")
        self.assertFalse(raw["formal_g4_authorized"])
        self.assertEqual(raw["expected_screen_tap_vector"], [1, 0])
        self.assertTrue(raw["tap_matches_screen_incumbent"])
        self.assertEqual(raw["selected_tap_physical_status"], "PASS")

        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["strict_luo_status"], "PASS")
        self.assertEqual(result["integrated_kocuk_luo_status"], "PARTIAL")
        self.assertEqual(result["branching_certificate_status"], "PARTIAL")
        self.assertEqual(result["best_tap_vector"], [1, 0])
        self.assertEqual(result["final_master"]["selected_tap_vector"], [1, 0])
        self.assertEqual(result["termination_reason"], "gap_tolerance")
        self.assertLessEqual(result["relative_gap"], 1e-4)
        self.assertEqual(result["final_master_ac_recovery_status"], "PASS")
        self.assertEqual(
            result["final_master_ac_recovery_reason"],
            "LOW_QUALITY_FINITE_UPPER_BOUND",
        )
        self.assertEqual(
            result["final_master_ac_recovery_requested_scenario_indices"],
            [4],
        )
        self.assertEqual(
            result["final_master_ac_recovery_improved_scenario_indices"],
            [4],
        )
        self.assertAlmostEqual(
            result["final_master_ac_recovery_scenario_upper_bounds"][4],
            7871.707523148211,
        )

        certificate = result["oracles"][-8:]
        self.assertEqual(
            sum(oracle["spatial_status"] == "PASS" for oracle in certificate),
            7,
        )
        self.assertEqual(certificate[4]["spatial_status"], "NODE_LIMIT_OR_STALLED")
        self.assertEqual(certificate[4]["spatial_nodes"], 7)
        self.assertEqual(certificate[4]["coverage_status"], "PASS")
        self.assertGreater(
            certificate[4]["upper_bound"] - certificate[4]["lower_bound"],
            50.0,
        )
        self.assertEqual(raw["required_failure_counts"]["missing_dual_leaf_count"], 1)
        self.assertTrue(
            all(
                value == 0
                for key, value in raw["required_failure_counts"].items()
                if key != "missing_dual_leaf_count"
            )
        )
        json.dumps(raw, allow_nan=False)

    def test_case30_rho02_incumbent_handoff_closes_training_preflight(self):
        raw = json.loads(
            (
                RESULTS
                / "pglib_case30_pst2_congestion_stress_distribution_m_training-"
                "n8-s2026071911-rho0p2-main4700-certreserve500-"
                "incumbent-handoff.json"
            ).read_text()
        )
        result = raw["result"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(raw["publication_status"], "PARTIAL_NOT_FORMAL_G4")
        self.assertEqual(raw["pilot_closure_gate"], "PASS")
        self.assertEqual(raw["distribution_training_preflight_gate"], "PASS")
        self.assertFalse(raw["formal_g4_authorized"])
        self.assertEqual(raw["expected_screen_tap_vector"], [1, 0])
        self.assertTrue(raw["tap_matches_screen_incumbent"])
        self.assertEqual(raw["selected_tap_physical_status"], "PASS")
        self.assertTrue(
            all(value == 0 for value in raw["required_failure_counts"].values())
        )
        self.assertEqual(
            raw["nonbinding_oracle_diagnostics"][
                "all_oracle_missing_dual_leaf_count"
            ],
            1,
        )
        self.assertEqual(
            raw["optional_strengthening_diagnostics"][
                "cycle_sdp_solver_error_count"
            ],
            0,
        )

        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["strict_luo_status"], "PASS")
        self.assertEqual(result["integrated_kocuk_luo_status"], "PASS")
        self.assertEqual(result["branching_certificate_status"], "PASS")
        self.assertEqual(result["branching_certificate_solved_nodes"], 3)
        self.assertEqual(result["best_tap_vector"], [1, 0])
        self.assertEqual(result["final_master"]["selected_tap_vector"], [1, 0])
        self.assertEqual(result["termination_reason"], "gap_tolerance")
        self.assertLessEqual(result["relative_gap"], 1e-4)
        self.assertEqual(result["scenario_count"], 8)
        self.assertEqual(result["master_iteration_count"], 9)
        self.assertGreater(result["main_loop_spatial_nodes"], 0)
        self.assertEqual(result["certificate_spatial_nodes"], 24)
        self.assertGreater(result["parametric_obbt_cut_count"], 0)
        self.assertGreater(result["raw_dual_row_count"], 0)
        self.assertEqual(result["missing_dual_row_count"], 0)
        self.assertEqual(result["cut_backing_missing_dual_leaf_count"], 0)
        self.assertLessEqual(result["max_cglp_certificate_residual"], 1e-7)

        self.assertEqual(result["final_master_ac_recovery_status"], "PASS")
        self.assertEqual(
            result["final_master_ac_recovery_reason"],
            "LOW_QUALITY_FINITE_UPPER_BOUND",
        )
        self.assertEqual(
            result["final_master_ac_recovery_requested_scenario_indices"],
            [4],
        )
        self.assertEqual(
            result["final_master_ac_recovery_improved_scenario_indices"],
            [4],
        )
        self.assertEqual(
            result["branching_certificate_ac_objective_ceiling_count"],
            1,
        )
        self.assertEqual(result["branching_certificate_ac_warm_start_count"], 1)

        certificate = result["oracles"][-8:]
        self.assertTrue(
            all(
                oracle["spatial_status"] == "PASS"
                and oracle["spatial_nodes"] == 3
                and oracle["spatial_branch_count"] >= 1
                and oracle["coverage_status"] == "PASS"
                and oracle["missing_dual_leaf_count"] == 0
                and oracle["missing_dual_row_count"] == 0
                and oracle["ac_balance_residual"] <= 1e-6
                and oracle["ac_limit_violation"] <= 1e-6
                for oracle in certificate
            )
        )
        self.assertAlmostEqual(certificate[4]["upper_bound"], 7871.707523148211)
        json.dumps(raw, allow_nan=False)

    def test_case30_congestion_stress_rho0_diagnoses_certificate_starvation(self):
        raw = json.loads(
            (
                RESULTS
                / "pglib_case30_pst2_congestion_stress_m_training-rho0p0-s1710.json"
            ).read_text()
        )
        result = raw["result"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(raw["pilot_closure_gate"], "PARTIAL")
        self.assertFalse(raw["formal_g4_authorized"])
        self.assertEqual(raw["tap_cost"], 0.0)
        self.assertTrue(raw["pst_on_cycle"])
        self.assertEqual(raw["total_variation_radius"], 0.0)
        self.assertEqual(raw["expected_screen_tap_vector"], [1, -1])
        self.assertTrue(raw["tap_matches_screen_incumbent"])
        self.assertEqual(raw["selected_tap_physical_status"], "PASS")
        self.assertTrue(
            all(value == 0 for value in raw["required_failure_counts"].values())
        )

        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["strict_luo_status"], "PASS")
        self.assertEqual(result["integrated_kocuk_luo_status"], "PARTIAL")
        self.assertEqual(result["branching_certificate_status"], "PARTIAL")
        self.assertEqual(result["branching_certificate_solved_nodes"], 1)
        self.assertEqual(result["best_tap_vector"], [1, -1])
        self.assertEqual(result["tap_cost_total"], 0.0)
        self.assertEqual(result["termination_reason"], "gap_tolerance")
        self.assertLessEqual(result["relative_gap"], 1e-6)
        self.assertEqual(result["master_iteration_count"], 9)
        self.assertEqual(result["scenario_count"], 4)
        self.assertEqual(result["main_loop_spatial_nodes"], 186)
        self.assertEqual(result["certificate_spatial_nodes"], 4)
        self.assertGreater(result["branching_oracle_count"], 0)
        self.assertGreater(result["parametric_obbt_cut_count"], 0)
        self.assertEqual(result["missing_dual_row_count"], 0)
        self.assertEqual(result["missing_dual_leaf_count"], 0)
        self.assertEqual(result["scenario_parallel_worker_failure_count"], 0)
        json.dumps(raw, allow_nan=False)

    def test_case30_congestion_stress_rho0_closes_certificate_not_main_gap(self):
        raw = json.loads(
            (
                RESULTS
                / "pglib_case30_pst2_congestion_stress_m_training-"
                "rho0p0-certreserve500-s1710.json"
            ).read_text()
        )
        result = raw["result"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(raw["pilot_closure_gate"], "PARTIAL")
        self.assertFalse(raw["formal_g4_authorized"])
        self.assertEqual(raw["expected_screen_tap_vector"], [1, -1])
        self.assertTrue(raw["tap_matches_screen_incumbent"])
        self.assertEqual(raw["selected_tap_physical_status"], "PASS")
        self.assertEqual(
            raw["wall_budget_schedule"],
            {
                "outer_wall_seconds": 2300.0,
                "main_phase_wall_seconds": 1800.0,
                "branching_certificate_reserve_seconds": 500.0,
            },
        )
        self.assertTrue(
            all(value == 0 for value in raw["required_failure_counts"].values())
        )

        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["strict_luo_status"], "PASS")
        self.assertEqual(result["integrated_kocuk_luo_status"], "PASS")
        self.assertEqual(result["branching_certificate_status"], "PASS")
        self.assertEqual(result["branching_certificate_solved_nodes"], 3)
        self.assertEqual(result["certificate_spatial_nodes"], 12)
        self.assertEqual(result["best_tap_vector"], [1, -1])
        self.assertEqual(result["tap_cost_total"], 0.0)
        self.assertEqual(result["termination_reason"], "wall_time_limit")
        self.assertGreater(result["relative_gap"], 1e-4)
        self.assertLess(result["relative_gap"], 3e-4)
        self.assertEqual(result["master_iteration_count"], 10)
        self.assertEqual(
            result["evaluated_tap_vectors"][-2:],
            [[1, 0], [1, 0]],
        )
        self.assertEqual(result["missing_dual_row_count"], 0)
        self.assertEqual(result["missing_dual_leaf_count"], 0)
        self.assertEqual(result["scenario_parallel_worker_failure_count"], 0)
        json.dumps(raw, allow_nan=False)

    def test_case30_congestion_stress_rho0_one_run_closes_pilot_gate(self):
        raw = json.loads(
            (
                RESULTS
                / "pglib_case30_pst2_congestion_stress_m_training-"
                "rho0p0-main1950-certreserve500-s1710.json"
            ).read_text()
        )
        result = raw["result"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(raw["publication_status"], "PARTIAL_NOT_FORMAL_G4")
        self.assertEqual(raw["pilot_closure_gate"], "PASS")
        self.assertFalse(raw["formal_g4_authorized"])
        self.assertEqual(raw["total_variation_radius"], 0.0)
        self.assertEqual(raw["expected_screen_tap_vector"], [1, -1])
        self.assertTrue(raw["tap_matches_screen_incumbent"])
        self.assertEqual(raw["selected_tap_physical_status"], "PASS")
        self.assertEqual(raw["tap_cost"], 0.0)
        self.assertTrue(raw["pst_on_cycle"])
        self.assertEqual(
            raw["wall_budget_schedule"],
            {
                "outer_wall_seconds": 2450.0,
                "main_phase_wall_seconds": 1950.0,
                "branching_certificate_reserve_seconds": 500.0,
            },
        )
        self.assertTrue(
            all(value == 0 for value in raw["required_failure_counts"].values())
        )

        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["strict_luo_status"], "PASS")
        self.assertEqual(result["integrated_kocuk_luo_status"], "PASS")
        self.assertEqual(result["branching_certificate_status"], "PASS")
        self.assertEqual(result["branching_certificate_solved_nodes"], 3)
        self.assertEqual(result["certificate_spatial_nodes"], 12)
        self.assertEqual(result["best_tap_vector"], [1, -1])
        self.assertEqual(result["tap_cost_total"], 0.0)
        self.assertEqual(result["termination_reason"], "gap_tolerance")
        self.assertLessEqual(result["relative_gap"], 1e-4)
        self.assertLessEqual(result["max_cglp_certificate_residual"], 1e-7)
        self.assertEqual(result["master_iteration_count"], 9)
        self.assertEqual(len({tuple(tap) for tap in result["evaluated_tap_vectors"]}), 9)
        self.assertFalse(result["active_path_uses_exhaustive_truth"])
        self.assertFalse(result["active_path_materialized_tap_vectors"])
        self.assertGreater(result["main_loop_spatial_nodes"], 0)
        self.assertGreater(result["branching_oracle_count"], 0)
        self.assertGreater(result["parametric_obbt_cut_count"], 0)
        self.assertEqual(result["missing_dual_row_count"], 0)
        self.assertEqual(result["missing_dual_leaf_count"], 0)
        self.assertEqual(result["scenario_parallel_worker_failure_count"], 0)
        json.dumps(raw, allow_nan=False)

    def test_case30_congestion_stress_rho02_localizes_cut_handoff_gap(self):
        raw = json.loads(
            (
                RESULTS
                / "pglib_case30_pst2_congestion_stress_m_training-"
                "rho0p2-main1950-certreserve500-s1710.json"
            ).read_text()
        )
        result = raw["result"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(raw["pilot_closure_gate"], "PARTIAL")
        self.assertFalse(raw["formal_g4_authorized"])
        self.assertEqual(raw["total_variation_radius"], 0.2)
        self.assertEqual(raw["expected_screen_tap_vector"], [1, 0])
        self.assertFalse(raw["tap_matches_screen_incumbent"])
        self.assertEqual(raw["selected_tap_physical_status"], "PASS")
        self.assertEqual(
            raw["wall_budget_schedule"],
            {
                "outer_wall_seconds": 2450.0,
                "main_phase_wall_seconds": 1950.0,
                "branching_certificate_reserve_seconds": 500.0,
            },
        )
        self.assertEqual(raw["required_failure_counts"]["missing_dual_leaf_count"], 1)
        self.assertTrue(
            all(
                value == 0
                for key, value in raw["required_failure_counts"].items()
                if key != "missing_dual_leaf_count"
            )
        )

        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["strict_luo_status"], "PASS")
        self.assertEqual(result["integrated_kocuk_luo_status"], "PASS")
        self.assertEqual(result["branching_certificate_status"], "PASS")
        self.assertEqual(result["branching_certificate_solved_nodes"], 3)
        self.assertEqual(result["best_tap_vector"], [1, -1])
        self.assertEqual(result["termination_reason"], "wall_time_limit")
        self.assertGreater(result["relative_gap"], 0.15)
        self.assertEqual(result["master_iteration_count"], 10)
        self.assertEqual(
            {tuple(tap) for tap in result["evaluated_tap_vectors"]},
            {
                (-1, -1), (-1, 0), (-1, 1),
                (0, -1), (0, 0), (0, 1),
                (1, -1), (1, 0), (1, 1),
            },
        )
        expected_tap_oracles = tuple(
            oracle
            for oracle in result["oracles"]
            if oracle["tap_vector"] == [1, 0]
        )
        self.assertEqual(len(expected_tap_oracles), 4)
        self.assertTrue(
            all(oracle["upper_bound"] is None for oracle in expected_tap_oracles)
        )
        self.assertEqual(result["scenario_parallel_worker_failure_count"], 0)
        json.dumps(raw, allow_nan=False)

    def test_case30_congestion_stress_rho02_activates_raw_fallback(self):
        raw = json.loads(
            (
                RESULTS
                / "pglib_case30_pst2_congestion_stress_m_training-"
                "rho0p2-main2100-certreserve500-s1710.json"
            ).read_text()
        )
        result = raw["result"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(raw["pilot_closure_gate"], "PARTIAL")
        self.assertEqual(raw["expected_screen_tap_vector"], [1, 0])
        self.assertFalse(raw["tap_matches_screen_incumbent"])
        self.assertEqual(
            raw["wall_budget_schedule"],
            {
                "outer_wall_seconds": 2600.0,
                "main_phase_wall_seconds": 2100.0,
                "branching_certificate_reserve_seconds": 500.0,
            },
        )
        self.assertEqual(
            raw["required_failure_counts"]["leaf_parametric_solver_failure_count"],
            1,
        )
        self.assertEqual(
            raw["required_failure_counts"]["leaf_parametric_time_limit_count"],
            1,
        )
        self.assertEqual(
            raw["required_failure_counts"]["missing_dual_leaf_count"],
            4,
        )

        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["strict_luo_status"], "PARTIAL")
        self.assertEqual(result["integrated_kocuk_luo_status"], "PARTIAL")
        self.assertEqual(result["branching_certificate_status"], "PASS")
        self.assertEqual(result["best_tap_vector"], [1, -1])
        self.assertEqual(result["termination_reason"], "wall_time_limit")
        self.assertGreater(result["relative_gap"], 0.003)
        self.assertLess(result["relative_gap"], 0.004)
        self.assertEqual(result["raw_cglp_fallback_master_cut_count"], 5)
        self.assertEqual(result["raw_cglp_fallback_scenario_count"], 14)
        self.assertLessEqual(result["max_cglp_certificate_residual"], 1e-7)
        self.assertTrue(
            any(
                "raw_fallback" in cut["source"]
                for cut in result["cuts"]
            )
        )
        expected_tap_oracles = tuple(
            oracle
            for oracle in result["oracles"]
            if oracle["tap_vector"] == [1, 0]
        )
        self.assertEqual(len(expected_tap_oracles), 8)
        self.assertTrue(
            all(oracle["upper_bound"] is None for oracle in expected_tap_oracles)
        )
        self.assertEqual(result["scenario_parallel_worker_failure_count"], 0)
        json.dumps(raw, allow_nan=False)

    def test_case30_congestion_stress_rho02_contended_run_closes_epsilon_not_policy(self):
        raw = json.loads(
            (
                RESULTS
                / "pglib_case30_pst2_congestion_stress_m_training-"
                "rho0p2-main2300-certreserve300-contended-s1710.json"
            ).read_text()
        )
        result = raw["result"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(raw["pilot_closure_gate"], "PARTIAL")
        self.assertEqual(raw["expected_screen_tap_vector"], [1, 0])
        self.assertFalse(raw["tap_matches_screen_incumbent"])
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["strict_luo_status"], "PASS")
        self.assertEqual(result["integrated_kocuk_luo_status"], "PASS")
        self.assertEqual(result["branching_certificate_status"], "PASS")
        self.assertEqual(result["best_tap_vector"], [1, -1])
        self.assertEqual(result["final_master"]["selected_tap_vector"], [1, 0])
        self.assertEqual(result["termination_reason"], "gap_tolerance")
        self.assertLessEqual(result["relative_gap"], 1e-4)
        self.assertGreater(result["absolute_gap"], 0.3)
        self.assertEqual(result["branching_certificate_solved_nodes"], 3)
        self.assertEqual(result["certificate_spatial_nodes"], 12)
        self.assertEqual(result["raw_cglp_fallback_master_cut_count"], 6)
        self.assertEqual(result["raw_cglp_fallback_scenario_count"], 21)
        self.assertLessEqual(result["max_cglp_certificate_residual"], 1e-7)
        self.assertTrue(
            all(value == 0 for value in raw["required_failure_counts"].values())
        )
        self.assertEqual(
            raw["optional_strengthening_diagnostics"][
                "cycle_sdp_solver_error_count"
            ],
            0,
        )
        self.assertEqual(
            raw["optional_strengthening_diagnostics"][
                "cycle_sdp_skipped_cycle_count"
            ],
            0,
        )
        expected_tap_oracles = tuple(
            oracle
            for oracle in result["oracles"]
            if oracle["tap_vector"] == [1, 0]
        )
        self.assertEqual(len(expected_tap_oracles), 4)
        self.assertTrue(
            all(oracle["upper_bound"] is None for oracle in expected_tap_oracles)
        )
        self.assertGreater(result["iterations"][-1]["scenario_oracle_batch_wall_seconds"], 12.0)
        self.assertLess(result["iterations"][-1]["scenario_oracle_batch_wall_seconds"], 13.0)
        json.dumps(raw, allow_nan=False)

    def test_case30_budgeted_pilot_is_strict_partial_evidence(self):
        raw = json.loads(
            (RESULTS / "pglib_case30_pst2_comparators_pilot.json").read_text()
        )
        rows = {row["method"]: row for row in raw["rows"]}
        scope, scope_flags = _placement_scope_fields(
            raw["placement_information_scope"]
        )

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertIsNone(raw["truth_tap_vector"])
        self.assertIsNone(raw["truth_objective"])
        self.assertEqual(tuple(rows), ("B0", "B2"))
        self.assertNotIn("B1", rows)
        self.assertEqual(
            raw["source_sha256"],
            "cae3290639d989731d32428aacf30c0b918bc91db73bc54791f3aa62d3f76c70",
        )
        self.assertEqual(raw["pst_count"], 2)
        self.assertEqual(raw["pst_branch_indices"], [0, 17])
        self.assertEqual(raw["pst_endpoints"], [[1, 2], [12, 15]])
        self.assertTrue(raw["pst_on_cycle"])
        self.assertEqual(raw["direct_tap_cost"], 0.0)

        self.assertEqual(
            raw["placement_rule"],
            "zero_tap_ac_loading_feasible_incumbent_pilot",
        )
        self.assertEqual(scope["placement_baseline_policy"], "feasible_incumbent_pilot")
        self.assertIn("zero_tap_ac_feasible_incumbent_not_global_truth", scope_flags)
        self.assertEqual(scope["baseline_status"], "TIME_LIMIT_WITH_SOLUTION")
        self.assertEqual(float(scope["configured_placement_time_limit_seconds"]), 300.0)
        self.assertAlmostEqual(
            float(scope["baseline_relative_gap"]),
            0.0012360365177220077,
            places=15,
        )
        self.assertAlmostEqual(
            float(scope["baseline_runtime_seconds"]),
            300.00731587409973,
            places=9,
        )
        self.assertEqual(scope["physical_audit"], "PASS")
        self.assertEqual(float(scope["physical_audit_tolerance"]), 1e-6)
        self.assertLessEqual(float(scope["max_power_balance_residual_mva"]), 1e-6)
        self.assertLessEqual(float(scope["max_limit_violation"]), 1e-6)

        scores = raw["placement_scores"]
        self.assertEqual(
            raw["pst_branch_indices"],
            [entry["branch_index"] for entry in scores[:2]],
        )
        self.assertTrue(
            all(
                left["loading_ratio"] >= right["loading_ratio"]
                for left, right in zip(scores, scores[1:])
            )
        )

        b0 = rows["B0"]
        self.assertEqual(b0["status"], "PASS")
        self.assertEqual(b0["tap_vector"], [0, 0])
        self.assertEqual(b0["objective"], 8208.515471225433)
        self.assertEqual(b0["upper_bound"], 8208.515471225433)
        self.assertEqual(b0["lower_bound"], 8198.369446346713)
        self.assertEqual(b0["gap_percent"], 0.12360365177220077)
        self.assertEqual(b0["model_solve_count"], 1)
        self.assertEqual(b0["scenario_oracle_calls"], 1)
        self.assertEqual(b0["unique_tap_vectors_evaluated"], 1)
        self.assertFalse(b0["active_path_uses_exhaustive_truth"])
        self.assertFalse(b0["active_path_materialized_tap_vectors"])
        self.assertLessEqual(b0["ac_balance_residual"], 1e-6)
        self.assertLessEqual(b0["max_limit_violation"], 1e-6)
        self.assertEqual(
            float(scope["baseline_relative_gap"]) * 100.0,
            b0["gap_percent"],
        )
        self.assertEqual(
            float(scope["baseline_runtime_seconds"]),
            b0["wall_seconds"],
        )
        self.assertEqual(
            float(scope["max_power_balance_residual_mva"]),
            b0["ac_balance_residual"],
        )
        self.assertEqual(
            float(scope["max_limit_violation"]),
            b0["max_limit_violation"],
        )

        b2 = rows["B2"]
        self.assertEqual(b2["status"], "PARTIAL")
        self.assertEqual(b2["model_solve_count"], 1)
        self.assertEqual(b2["selector_encoding"], "factorized_per_pst_one_hot")
        self.assertEqual(b2["selector_binary_count"], 6)
        self.assertEqual(b2["cartesian_tap_vector_count"], 9)
        self.assertFalse(b2["active_path_uses_exhaustive_truth"])
        self.assertFalse(b2["active_path_materialized_tap_vectors"])
        self.assertEqual(b2["perspective_local_copy_count"], 24)
        self.assertEqual(b2["perspective_anchor_count"], 7)
        self.assertEqual(b2["cuts_by_family"]["parametric_obbt"], 56)
        self.assertEqual(b2["lower_bound"], 6662.150917039288)
        self.assertEqual(b2["upper_bound"], 8208.515471225433)
        self.assertEqual(b2["gap_percent"], 18.838541020076697)
        self.assertLessEqual(b2["ac_balance_residual"], 1e-6)
        self.assertLessEqual(b2["max_limit_violation"], 1e-6)
        self.assertEqual(len(b2["tap_vector"]), raw["pst_count"])
        for tap, domain in zip(b2["tap_vector"], raw["tap_domains"]):
            self.assertIn(tap, domain)

    def test_case30_budgeted_pilot_markdown_is_exact_production_render(self):
        raw = json.loads(
            (RESULTS / "pglib_case30_pst2_comparators_pilot.json").read_text()
        )
        report = (
            RESULTS / "pglib_case30_pst2_comparators_pilot.md"
        ).read_text()

        self.assertEqual(
            report,
            render_pglib_publication_benchmark_report(
                benchmark_result_from_record(raw)
            ),
        )
        self.assertIn("Status: PARTIAL", report)
        self.assertNotIn("external B1 audit selects tap", report)

    def test_case30_referenced_b5_is_nonzero_anytime_partial_evidence(self):
        raw = json.loads(
            (
                RESULTS
                / "pglib_case30_pst2_comparators_referenced-b5.json"
            ).read_text()
        )
        row, = raw["rows"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertIsNone(raw["truth_tap_vector"])
        self.assertIsNone(raw["truth_objective"])
        self.assertEqual(raw["pst_branch_indices"], [0, 17])
        self.assertTrue(raw["pst_on_cycle"])
        self.assertEqual(raw["direct_tap_cost"], 0.0)
        self.assertEqual(raw["placement_rule"], "predeclared_from_audited_pilot_artifact")
        self.assertEqual(
            raw["run_configuration"]["placement_reference_artifact"],
            "results/experiments/pglib_case30_pst2_comparators_pilot.json",
        )
        self.assertEqual(raw["run_configuration"]["luo_max_wall_seconds"], 900.0)
        self.assertEqual(
            raw["run_configuration"]["oracle_ac_time_limit_seconds"],
            60.0,
        )
        self.assertEqual(
            json.loads(
                raw["run_configuration"][
                    "effective_main_loop_max_spatial_nodes_by_method"
                ]
            ),
            {"B5": 1},
        )

        self.assertEqual(row["method"], "B5")
        self.assertEqual(row["status"], "PARTIAL")
        self.assertEqual(row["tap_vector"], [1, -1])
        self.assertTrue(any(tap != 0 for tap in row["tap_vector"]))
        self.assertEqual(row["tap_cost"], 0.0)
        self.assertEqual(row["selector_encoding"], "factorized_per_pst_one_hot")
        self.assertEqual(row["selector_binary_count"], 6)
        self.assertEqual(row["cartesian_tap_vector_count"], 9)
        self.assertFalse(row["active_path_uses_exhaustive_truth"])
        self.assertFalse(row["active_path_materialized_tap_vectors"])
        self.assertEqual(row["perspective_local_copy_count"], 24)
        self.assertEqual(row["perspective_anchor_count"], 7)
        self.assertEqual(row["root_only_oracles"], 6)
        self.assertEqual(row["branching_oracles"], 0)
        self.assertEqual(row["main_loop_spatial_nodes"], 6)
        self.assertEqual(row["obbt_problems"], 984)
        self.assertEqual(row["cuts_by_family"]["obbt_solver_failure"], 12)
        self.assertEqual(row["cuts_by_family"]["parametric_obbt"], 56)
        self.assertEqual(row["termination_reason"], "wall_time_limit")
        self.assertEqual(row["strict_luo_status"], "PASS")
        self.assertEqual(row["integrated_kocuk_luo_status"], "PASS")
        self.assertEqual(row["upper_bound"], 8013.706667091434)
        self.assertEqual(row["lower_bound"], 6658.844322714258)
        self.assertEqual(row["gap_percent"], 16.906812298745162)
        self.assertLessEqual(row["ac_balance_residual"], 1e-6)
        self.assertLessEqual(row["max_limit_violation"], 1e-6)

    def test_case30_referenced_b5_markdown_is_exact_production_render(self):
        raw = json.loads(
            (
                RESULTS
                / "pglib_case30_pst2_comparators_referenced-b5.json"
            ).read_text()
        )
        report = (
            RESULTS / "pglib_case30_pst2_comparators_referenced-b5.md"
        ).read_text()

        self.assertEqual(
            report,
            render_pglib_publication_benchmark_report(
                benchmark_result_from_record(raw)
            ),
        )
        self.assertIn("OBBT failures", report)
        self.assertIn("| B5 | PARTIAL | (1, -1) |", report)

    def test_case30_referenced_b1_sweep_is_strict_partial_truth_evidence(self):
        raw = json.loads(
            (
                RESULTS
                / "pglib_case30_pst2_comparators_referenced-b1-60s.json"
            ).read_text()
        )
        audit = raw["truth_tap_audit"]
        row, = raw["rows"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertIsNone(raw["truth_tap_vector"])
        self.assertIsNone(raw["truth_objective"])
        self.assertEqual(row["method"], "B1")
        self.assertEqual(row["status"], "PARTIAL")
        self.assertEqual(row["tap_vector"], [1, -1])
        self.assertEqual(audit["best_feasible_tap_vector"], [1, -1])
        self.assertIsNone(audit["certified_truth_tap_vector"])
        self.assertEqual(audit["termination_reason"], "global_gap_open")
        self.assertEqual(audit["gap_percent"], 0.19714548214693398)
        self.assertEqual(len(audit["tap_rows"]), 9)
        self.assertTrue(
            all(item["physical_status"] == "PASS" for item in audit["tap_rows"])
        )
        self.assertTrue(
            all(
                item["solver_status"] == "TIME_LIMIT_WITH_SOLUTION"
                for item in audit["tap_rows"]
            )
        )
        candidates = tuple(
            item["tap_vector"]
            for item in audit["tap_rows"]
            if item["lower_bound"] <= audit["upper_bound"]
        )
        self.assertEqual(candidates, ([1, -1], [1, 0], [1, 1]))

    def test_case30_referenced_b1_markdown_is_exact_production_render(self):
        raw = json.loads(
            (
                RESULTS
                / "pglib_case30_pst2_comparators_referenced-b1-60s.json"
            ).read_text()
        )
        report = (
            RESULTS / "pglib_case30_pst2_comparators_referenced-b1-60s.md"
        ).read_text()

        self.assertEqual(
            report,
            render_pglib_publication_benchmark_report(
                benchmark_result_from_record(raw)
            ),
        )
        self.assertIn("certified truth tap: `None`", report)

    def test_new_truth_audit_schema_round_trips_through_artifact_loader(self):
        raw = json.loads(
            (
                RESULTS
                / "pglib_case30_pst2_comparators_referenced-b1-60s.json"
            ).read_text()
        )
        first = benchmark_result_from_record(raw)
        regenerated = first.to_record()

        second = benchmark_result_from_record(regenerated)

        self.assertEqual(second.to_record(), regenerated)

    def test_case30_b1_refinement_combines_parent_bounds_without_rerunning_six(self):
        parent_path = (
            RESULTS / "pglib_case30_pst2_comparators_referenced-b1-60s.json"
        )
        refined = json.loads(
            (RESULTS / "pglib_case30_pst2_truth_refinement_300s.json").read_text()
        )
        parent = json.loads(parent_path.read_text())
        parent_rows = {
            tuple(row["tap_vector"]): row
            for row in parent["truth_tap_audit"]["tap_rows"]
        }
        excluded = tuple(tuple(tap) for tap in refined["excluded_parent_tap_vectors"])
        candidates = tuple(tuple(tap) for tap in refined["refined_tap_vectors"])
        refinement_rows = {
            tuple(row["tap_vector"]): row for row in refined["tap_rows"]
        }
        strict_survivors = tuple(
            tap
            for tap, row in refinement_rows.items()
            if tap == tuple(refined["best_feasible_tap_vector"])
            or row["lower_bound"] <= refined["upper_bound"]
        )

        self.assertEqual(refined["status"], "PARTIAL")
        self.assertIsNone(refined["certified_truth_tap_vector"])
        self.assertEqual(refined["coverage_status"], "COMPLETE")
        self.assertFalse(refined["objective_gap_closed"])
        self.assertFalse(refined["tap_identity_certified"])
        self.assertEqual(
            refined["parent_full_domain_truth_audit_sha256"],
            hashlib.sha256(parent_path.read_bytes()).hexdigest(),
        )
        for key in (
            "case",
            "dataset_version",
            "source_sha256",
            "source_repository",
            "source_license",
            "pst_branch_indices",
            "pst_endpoints",
            "pst_on_cycle",
            "tap_domains",
            "tap_steps_deg",
            "direct_tap_cost",
            "placement_rule",
            "placement_information_scope",
        ):
            self.assertEqual(refined[key], parent[key])
        self.assertEqual(refined["parent_run_configuration"], parent["run_configuration"])
        self.assertEqual(
            refined["physical_tolerance"],
            parent["truth_tap_audit"]["physical_tolerance"],
        )
        self.assertEqual(set(excluded) | set(candidates), set(parent_rows))
        self.assertFalse(set(excluded) & set(candidates))
        self.assertTrue(
            all(
                parent_rows[tap]["lower_bound"]
                > parent["truth_tap_audit"]["upper_bound"]
                for tap in excluded
            )
        )
        self.assertEqual(
            candidates,
            tuple(
                tap
                for tap, row in parent_rows.items()
                if row["lower_bound"] <= parent["truth_tap_audit"]["upper_bound"]
            ),
        )
        self.assertEqual(
            refined["upper_bound"],
            min(row["upper_bound"] for row in refinement_rows.values()),
        )
        best_tap, best_row = min(
            refinement_rows.items(), key=lambda item: item[1]["upper_bound"]
        )
        self.assertEqual(tuple(refined["best_feasible_tap_vector"]), best_tap)
        self.assertEqual(refined["upper_bound"], best_row["upper_bound"])
        combined_lower = min(
            *(parent_rows[tap]["lower_bound"] for tap in excluded),
            *(row["lower_bound"] for row in refinement_rows.values()),
        )
        self.assertEqual(refined["lower_bound"], combined_lower)
        expected_gap = (
            refined["upper_bound"] - refined["lower_bound"]
        ) / refined["upper_bound"]
        self.assertEqual(refined["relative_gap"], expected_gap)
        self.assertGreater(
            refined["relative_gap"],
            refined["global_gap_tolerance"],
        )
        self.assertEqual(strict_survivors, candidates)
        self.assertEqual(
            tuple(tuple(tap) for tap in refined["surviving_tap_vectors"]),
            strict_survivors,
        )
        self.assertEqual(
            tuple(tuple(tap) for tap in refined["eliminated_tap_vectors"]),
            excluded,
        )
        rival_lower_bound = min(
            row["lower_bound"]
            for tap, row in refinement_rows.items()
            if tap != tuple(refined["best_feasible_tap_vector"])
        )
        self.assertEqual(
            refined["winner_dominance_margin"],
            rival_lower_bound - refined["upper_bound"],
        )

    def test_case30_b1_refinement_markdown_is_honest_partial_evidence(self):
        report = (
            RESULTS / "pglib_case30_pst2_truth_refinement_300s.md"
        ).read_text()

        self.assertIn("Status: PARTIAL", report)
        self.assertIn("certified truth tap: `None`", report)
        self.assertIn("best feasible tap: `(1,-1)`", report)
        self.assertIn("global gap: `0.13183675907124484%`", report)
        self.assertIn("strict tap identity certified: `False`", report)
        self.assertIn("strict surviving taps: `((1,-1),(1,0),(1,1))`", report)
        self.assertIn("source license: `CC-BY-4.0`", report)
        self.assertIn("refinement per-tap time limit: `300.0 s`", report)
        self.assertIn("not closure", report)

    def test_case30_corrected_300s_ablation_is_budgeted_and_truth_audited(self):
        suffix_by_method = {
            "B3": "corrected-b3-300s",
            "B4": "corrected-b4-300s",
            "B5": "corrected-b5-300s",
            "M": "corrected-m-300s",
        }
        node_budget_by_method = {"B3": 1, "B4": 7, "B5": 1, "M": 7}
        active_rows = {}
        for method, suffix in suffix_by_method.items():
            with self.subTest(method=method):
                stem = f"pglib_case30_pst2_comparators_{suffix}"
                raw = json.loads((RESULTS / f"{stem}.json").read_text())
                report = (RESULTS / f"{stem}.md").read_text()
                rows = {row["method"]: row for row in raw["rows"]}
                active = rows[method]
                active_rows[method] = active

                self.assertEqual(raw["status"], "PARTIAL")
                self.assertEqual(tuple(rows), ("B1", method))
                self.assertEqual(raw["truth_tap_vector"], [1, -1])
                self.assertEqual(raw["truth_objective"], 8013.706667091434)
                self.assertEqual(raw["pst_branch_indices"], [0, 17])
                self.assertTrue(raw["pst_on_cycle"])
                self.assertEqual(raw["direct_tap_cost"], 0.0)
                self.assertEqual(
                    raw["run_configuration"]["luo_max_wall_seconds"],
                    300.0,
                )
                self.assertEqual(
                    raw["run_configuration"]["oracle_ac_time_limit_seconds"],
                    60.0,
                )
                self.assertEqual(
                    raw["run_configuration"]["truth_reference_sha256"],
                    "4fa8893a3c958b976f051120760b63582793534269b7ee6b3278bdc73ca7d7c7",
                )
                self.assertEqual(
                    json.loads(
                        raw["run_configuration"][
                            "effective_main_loop_max_spatial_nodes_by_method"
                        ]
                    ),
                    {method: node_budget_by_method[method]},
                )
                audit = raw["truth_tap_audit"]
                self.assertEqual(audit["status"], "PASS")
                self.assertEqual(audit["coverage_status"], "COMPLETE")
                self.assertTrue(audit["objective_gap_closed"])
                self.assertTrue(audit["tap_identity_certified"])
                self.assertEqual(audit["certified_truth_tap_vector"], [1, -1])
                self.assertEqual(
                    audit["certified_truth_objective"],
                    raw["truth_objective"],
                )
                self.assertEqual(audit["upper_bound"], raw["truth_objective"])
                self.assertEqual(audit["surviving_tap_vectors"], [[1, -1]])
                self.assertEqual(active["status"], "PARTIAL")
                self.assertEqual(active["termination_reason"], "wall_time_limit")
                self.assertGreaterEqual(active["wall_seconds"], 299.0)
                self.assertLessEqual(active["wall_seconds"], 302.0)
                self.assertFalse(active["active_path_materialized_tap_vectors"])
                self.assertEqual(active["tap_cost"], 0.0)
                self.assertLessEqual(active["ac_balance_residual"], 1e-6)
                self.assertLessEqual(active["max_limit_violation"], 1e-6)
                self.assertEqual(
                    report,
                    render_pglib_publication_benchmark_report(
                        benchmark_result_from_record(raw)
                    ),
                )

        self.assertEqual(active_rows["B3"]["tap_vector"], [1, 0])
        self.assertEqual(active_rows["B4"]["tap_vector"], [0, 0])
        for method in ("B5", "M"):
            self.assertEqual(active_rows[method]["tap_vector"], [1, -1])
            self.assertEqual(active_rows[method]["strict_luo_status"], "PASS")
            self.assertEqual(
                active_rows[method]["integrated_kocuk_luo_status"],
                "PASS",
            )
            self.assertEqual(active_rows[method]["master_iterations"], 2)
            self.assertEqual(active_rows[method]["root_only_oracles"], 2)
            self.assertEqual(active_rows[method]["spatial_nodes"], 2)
        self.assertEqual(active_rows["B5"]["branching_oracles"], 0)
        self.assertEqual(active_rows["M"]["branching_oracles"], 0)
        self.assertEqual(
            active_rows["B5"]["lower_bound"],
            active_rows["M"]["lower_bound"],
        )
        self.assertEqual(
            active_rows["B5"]["upper_bound"],
            active_rows["M"]["upper_bound"],
        )
        self.assertEqual(
            active_rows["B5"]["gap_percent"],
            active_rows["M"]["gap_percent"],
        )


if __name__ == "__main__":
    unittest.main()
