import json
import unittest
from pathlib import Path

from pst_decomp.theory_mainline_closure import (
    build_theory_mainline_closure,
    render_theory_mainline_closure_report,
)


class TheoryMainlineClosureTests(unittest.TestCase):
    def test_current_mathematical_model_document_matches_active_closure_scope(self):
        text = Path("docs/current_mathematical_model.md").read_text(encoding="utf-8")

        top_level_statuses = [
            line for line in text.splitlines() if line.startswith("Status: ")
        ]
        publication_readiness = [
            line
            for line in text.splitlines()
            if line.startswith("Publication Readiness: ")
        ]

        self.assertEqual(
            top_level_statuses[0],
            "Status: IMPLEMENTED CORE AND CASE57 1%-EPSILON M GATES PASS; "
            "STRICT ROBUST B2 AND PUBLICATION PROGRAM PARTIAL",
        )
        self.assertEqual(publication_readiness, ["Publication Readiness: PARTIAL"])
        self.assertIn("`Status: COMPLETE`", text)
        self.assertIn("one-hot", text)
        self.assertIn("eta", text)
        self.assertIn("PST tap", text)
        self.assertIn("benders_gap_closed", text)
        self.assertIn("theory_closure_status: KOCUK_LUO_TWO_STAGE_AC_PST_CLOSURE", text)
        self.assertIn("second-stage AC/SOCP recourse", text)
        self.assertIn("DistFlow", text)
        self.assertIn("Kocuk-style solver-backed spatial BNB", text)
        self.assertIn("branching_certificate_solved_nodes", text)
        self.assertIn("Kocuk edge-minor EC rows", text)
        self.assertIn("selected-cycle SEP(M) slices", text)
        self.assertIn("selected-cycle SEP(M_C^D)", text)
        self.assertIn("fundamental-cycle-basis scheduling", text)
        self.assertIn("KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY", text)
        self.assertIn("kocuk_cycle_family_scheduler", text)
        self.assertIn("kocuk_cycle_topology_scope", text)
        self.assertIn("optimization-based OBBT", text)
        self.assertIn("dual-based OBBT", text)
        self.assertIn("dynamic AT envelope cut loop", text)
        self.assertIn("Luo-Mehrotra", text)
        self.assertIn("raw PST finite-domain multiplier contribution", text)
        self.assertIn("raw PST symbolic master-row candidates", text)
        self.assertIn("raw affine multiplier contribution", text)
        self.assertIn("raw affine symbolic constant-row candidates", text)
        self.assertIn("raw conic symbolic support-row candidates", text)
        self.assertIn("leaf-level raw symbolic multiplier candidates", text)
        self.assertIn("selected-tap BNU", text)
        self.assertIn("raw symbolic multiplier node cut", text)
        self.assertIn("scenario-node CGLP multiplier-certificate", text)
        self.assertIn("master_cut_rows", text)
        self.assertIn("master_cut_viol", text)
        self.assertIn("second_stage_oracle_status", text)
        self.assertIn("second_stage_scenario_oracle_count", text)
        self.assertIn("strict_luo_decomposition_status", text)
        self.assertIn("master_solver_backed_cut_status", text)
        self.assertIn("integrated_benders_kocuk_luo_status", text)
        self.assertIn("active_ring_kocuk_luo_solver_backed_closure_status", text)
        self.assertIn("fixed_leaf_symbolic_multiplier_closure_status", text)
        self.assertIn("raw_multiplier_row_ledger_closure_status", text)
        self.assertIn("scenario_raw_multiplier_row_ledger_status", text)
        self.assertIn("complement_floor_certificate_status", text)
        self.assertIn("complement-floor certificate", text)
        self.assertIn("pst_recourse_matrix_parametric_status", text)
        self.assertIn("pst_recourse_matrix_parametric_status: PASS", text)
        self.assertIn("integrated_benders_kocuk_luo_status: PASS", text)
        self.assertIn("second_stage_branching_certificate_status", text)
        self.assertIn("second_stage_scenario_kocuk_status", text)
        self.assertIn("scenario_oracles", text)
        self.assertIn("oracle_call_policy: MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION", text)
        self.assertIn("finite_domain_selector_bundle_status: NOT_USED", text)
        self.assertIn("BNU/CGLP cut pool", text)
        self.assertIn("master-selected tap-set BNU", text)
        self.assertIn("master_visited_all_taps: False", text)
        self.assertIn("active_ring_kocuk_luo_solver_backed_closure_status: PASS", text)
        self.assertIn("final_master_cut_rows", text)
        self.assertIn("final_master_cut_viol", text)
        self.assertIn("raw_symbolic_coverage", text)
        self.assertIn("FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC", text)
        self.assertIn("raw_recourse_unexported", text)
        self.assertIn("Luo-Mehrotra worst-case probability LP", text)
        self.assertIn("finite-support scenario cuts", text)
        self.assertIn("raw symbolic multiplier objective reconstruction audit", text)
        self.assertIn("raw symbolic multiplier objective gap", text)
        self.assertIn("raw multiplier-row ledger", text)
        self.assertIn("scenario raw multiplier-row ledger", text)
        self.assertNotIn("leaf-level raw symbolic multiplier candidates with a nonzero objective gap", text)
        self.assertIn("active Kocuk/Luo closure", text)
        self.assertIn("best tap is `-1`", text)
        self.assertIn("zero tap is feasible but worse", text)

    def test_factorized_evidence_docs_distinguish_winner_and_all_row_residuals(self):
        artifact_paths = (
            Path("results/experiments/pglib_case5_pst2_comparators.json"),
            Path("results/experiments/pglib_case14_comparators.json"),
        )
        docs = (
            Path("docs/current_mathematical_model.md"),
            Path("docs/project_log/2026-07-06-evidence-and-roadmap.md"),
            Path(
                "docs/superpowers/specs/"
                "2026-07-11-trans-power-systems-experiment-design.md"
            ),
            Path(
                "docs/superpowers/specs/"
                "2026-07-12-factorized-pst-selector-design.md"
            ),
        )
        normalized_docs = {
            path: " ".join(path.read_text(encoding="utf-8").split()) for path in docs
        }

        for artifact_path in artifact_paths:
            raw = json.loads(artifact_path.read_text(encoding="utf-8"))
            rows = {row["method"]: row for row in raw["rows"]}
            winner_max = max(
                rows[method]["ac_balance_residual"]
                for method in ("B1", "B3", "B4", "B5", "M")
            )
            all_row_max = max(row["ac_balance_residual"] for row in raw["rows"])
            all_row_max_methods = "/".join(
                row["method"]
                for row in raw["rows"]
                if row["ac_balance_residual"] == all_row_max
            )
            expected = (
                "B1/B3/B4/B5/M winning-row maximum AC balance residual is "
                f"`{winner_max:.3e}`; the maximum over all comparator rows is "
                f"`{all_row_max:.3e}` (attained by {all_row_max_methods})"
            )
            for path, text in normalized_docs.items():
                with self.subTest(artifact=artifact_path.name, document=path.name):
                    self.assertIn(expected, text)

    def test_current_model_records_factorized_standard_case_system(self):
        text = Path("docs/current_mathematical_model.md").read_text(encoding="utf-8")

        self.assertIn("y_{p,k}", text)
        self.assertIn("sum_{k in T_p} y_{p,k} = 1", text)
        self.assertIn("n_y = sum_{p in P} |T_p|", text)
        self.assertIn("z_{p,k}", text)
        self.assertIn("1 + sum_p |T_p|", text)
        self.assertIn("R y + Q x >= s", text)
        self.assertIn("product-simplex", text)
        self.assertIn("sum_p y_{p,k_p^*} <= |P| - 1", text)
        self.assertIn("factorized_per_pst_one_hot", text)
        self.assertIn("default wall budget is 1800 seconds", text)
        self.assertIn("repeated_master_point_no_progress", text)
        self.assertIn("`termination_reason` preserves", text)
        self.assertIn("final certified gap and solver status", text)
        self.assertIn("Cartesian product is materialized only by B1", text)
        self.assertIn("pglib_robust_ac_audit.py", text)
        self.assertIn("R_lower(k) = max_{pi in Pi} sum_w pi_w L_{k,w}", text)
        self.assertIn("R_upper(k) = max_{pi in Pi} sum_w pi_w U_{k,w}", text)
        self.assertIn("LB_B1 = min_k R_lower(k)", text)
        self.assertIn("R_lower(k) > R_upper(k*) + tau_sep", text)
        self.assertIn("Nondefault scenario runs now support B0-B5/M", text)
        self.assertIn("selector width `6` versus analytical Cartesian domain `9`", text)
        self.assertIn("all Luo variants visited `9/9` tap vectors", text)
        self.assertIn("negative runtime evidence", text)
        self.assertNotIn(
            "master still uses one binary per Cartesian tap vector",
            text,
        )
        self.assertNotIn(
            "non-gap exit cannot be relabeled as successful closure",
            text,
        )

    def test_case30_budgeted_pilot_is_recorded_without_exactness_claim(self):
        raw = json.loads(
            Path(
                "results/experiments/pglib_case30_pst2_comparators_pilot.json"
            ).read_text(encoding="utf-8")
        )
        rows = {row["method"]: row for row in raw["rows"]}
        docs = (
            Path("docs/current_mathematical_model.md"),
            Path("docs/project_log/2026-07-06-evidence-and-roadmap.md"),
            Path(
                "docs/superpowers/specs/"
                "2026-07-11-trans-power-systems-experiment-design.md"
            ),
            Path(
                "docs/superpowers/specs/"
                "2026-07-12-factorized-pst-selector-design.md"
            ),
            Path(
                "docs/superpowers/plans/"
                "2026-07-12-factorized-multi-pst-implementation.md"
            ),
        )

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertIsNone(raw["truth_tap_vector"])
        for path in docs:
            text = " ".join(path.read_text(encoding="utf-8").split())
            lower_text = text.lower()
            with self.subTest(document=path.name):
                self.assertIn("pglib_case30_pst2_comparators_pilot", text)
                self.assertIn("feasible incumbent", lower_text)
                self.assertIn("TIME_LIMIT_WITH_SOLUTION", text)
                self.assertIn(
                    "strict case30 exactness and b1 remain open",
                    lower_text,
                )
                self.assertIn("negative scale evidence", lower_text)
                self.assertIn(str(rows["B0"]["upper_bound"]), text)
                self.assertIn(str(rows["B2"]["lower_bound"]), text)
                self.assertIn(f"{rows['B2']['gap_percent']:.6f}%", text)

    def test_case30_referenced_b5_is_recorded_as_nonzero_anytime_only(self):
        raw = json.loads(
            Path(
                "results/experiments/"
                "pglib_case30_pst2_comparators_referenced-b5.json"
            ).read_text(encoding="utf-8")
        )
        row, = raw["rows"]
        docs = (
            Path("docs/current_mathematical_model.md"),
            Path("docs/project_log/2026-07-06-evidence-and-roadmap.md"),
            Path(
                "docs/superpowers/specs/"
                "2026-07-11-trans-power-systems-experiment-design.md"
            ),
            Path(
                "docs/superpowers/specs/"
                "2026-07-12-factorized-pst-selector-design.md"
            ),
            Path(
                "docs/superpowers/plans/"
                "2026-07-12-factorized-multi-pst-implementation.md"
            ),
        )

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(row["tap_vector"], [1, -1])
        for path in docs:
            text = " ".join(path.read_text(encoding="utf-8").split())
            with self.subTest(document=path.name):
                self.assertIn("pglib_case30_pst2_comparators_referenced-b5", text)
                self.assertIn("nonzero feasible", text.lower())
                self.assertIn(str(row["upper_bound"]), text)
                self.assertIn(str(row["lower_bound"]), text)
                self.assertIn(f"{row['gap_percent']:.6f}%", text)
                self.assertIn("not an exactness claim", text.lower())

    def test_closure_passes_when_pst_benders_and_kocuk_are_connected(self):
        closure = build_theory_mainline_closure()

        self.assertEqual(closure.status, "PASS")
        self.assertEqual(closure.best_tap, -1)
        self.assertNotEqual(closure.best_tap, 0)
        self.assertTrue(closure.has_ring_network)
        self.assertTrue(closure.pst_on_ring)
        self.assertTrue(all(item.status == "PASS" for item in closure.items))
        strict_item = next(
            item for item in closure.items
            if item.requirement
            == "Strict two-stage AC decomposition selects the nonzero PST tap"
        )
        self.assertEqual(strict_item.status, "PASS")
        benders_cut_item = next(
            item for item in closure.items
            if item.requirement
            == "PST Benders master and second-stage oracle are connected by cuts"
        )
        self.assertEqual(benders_cut_item.status, "PASS")

    def test_closure_lists_full_theory_mainline_without_omissions(self):
        closure = build_theory_mainline_closure()
        requirements = {item.requirement for item in closure.items}

        self.assertEqual(
            requirements,
            {
                "First-stage master contains only discrete y and eta",
                "Second-stage AC recourse receives fixed first-stage choices",
                "Master cuts are valid recourse lower bounds",
                "Luo-Mehrotra node dual rows pass strong-duality gates",
                "Leaf CGLP and worst-case aggregation are validated",
                "Parametric OBBT signs are validated",
                "Fixed-incumbent OBBT constants are rejected globally",
                "Kocuk lifted minor/SOCP local relaxation evidence passes",
                "Kocuk spatial BNB closes the ring PST demo with solver-backed nodes",
                "Spatial leaf boxes cover the branch domain",
                "Strict two-stage AC decomposition selects the nonzero PST tap",
                "Finite-convergence and partial-tree claims stay scoped",
                "PST one-stage discrete decision and second-stage AC inclusion",
                "Demo ring network with PST on ring and nonzero best tap",
                "PST Benders master and second-stage oracle are connected by cuts",
                "Full Kocuk branch-and-cut and Luo-Mehrotra dual CGLP are connected on PST AC/SOCP",
            },
        )

    def test_report_records_sources_patch_and_nonzero_ring_demo(self):
        text = render_theory_mainline_closure_report(build_theory_mainline_closure())

        self.assertIn("Status: PASS", text)
        self.assertIn("Luo-Mehrotra", text)
        self.assertIn("Kocuk", text)
        self.assertIn("phase_shifter_DistFlow.md", text)
        self.assertIn("solver_backed_spatial_bnb", text)
        self.assertIn("branching certificate", text)
        self.assertIn("edge-minor EC rows", text)
        self.assertIn("all-simple-cycle SEP(M) McCormick cut loop", text)
        self.assertIn("all-simple-cycle SEP(M_C^D)", text)
        self.assertIn("KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY", text)
        self.assertIn("detected oriented cycle scheduling", text)
        self.assertIn("Kocuk cycle-family scheduler", text)
        self.assertIn("meshed simple-cycle", text)
        self.assertIn("all-simple-cycle SEP(S)", text)
        self.assertIn("dual-based OBBT", text)
        self.assertNotIn("not_full_luo_mehrotra_closure", text)
        self.assertIn("worst-case probability LP", text)
        self.assertIn("strict_luo_decomposition_status", text)
        self.assertIn("master_solver_backed_cut_status", text)
        self.assertIn("integrated_benders_kocuk_luo_status", text)
        self.assertIn("active_ring_kocuk_luo_solver_backed_closure_status", text)
        self.assertIn("fixed_leaf_symbolic_multiplier_closure_status", text)
        self.assertIn("raw_multiplier_row_ledger_closure_status", text)
        self.assertIn("scenario_raw_multiplier_row_ledger_status", text)
        self.assertIn("complement_floor_certificate_status", text)
        self.assertIn("complement-floor certificate", text)
        self.assertIn("pst_recourse_matrix_parametric_status", text)
        self.assertIn("pst_recourse_matrix_parametric_status: PASS", text)
        self.assertIn("integrated_benders_kocuk_luo_status: PASS", text)
        self.assertIn("second_stage_branching_certificate_status", text)
        self.assertIn("second_stage_scenario_kocuk_status", text)
        self.assertIn("loss epigraph", text)
        self.assertIn("raw constraint inventory", text)
        self.assertIn("dual objective reconstruction", text)
        self.assertIn("non-SOC affine recourse rows", text)
        self.assertIn("SOC/conic rows", text)
        self.assertIn("raw_symbolic_coverage", text)
        self.assertIn("raw multiplier-row ledger", text)
        self.assertIn("scenario raw multiplier-row ledger", text)
        self.assertIn("fixed-leaf solver dual row", text)
        self.assertIn("dynamic AT envelope cut loop", text)
        self.assertIn("optimization-based bound tightening", text)
        self.assertIn("audited SOCP dual rows", text)
        self.assertIn("selected-tap plus master-selected", text)
        self.assertIn("tap-set BNU scenario-node CGLP cut pool", text)
        self.assertIn("MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION", text)
        self.assertIn("finite_domain_selector_bundle_status: NOT_USED", text)
        self.assertIn("scenario-node CGLP multiplier-certificate", text)
        self.assertIn("master cut-row slack", text)
        self.assertIn("master_visited_all_taps: False", text)
        self.assertNotIn("not yet\n  exported through Luo-Mehrotra", text)
        self.assertIn("PST one-stage discrete decision", text)
        self.assertIn("small_ring_ac_pst_nonzero_tap", text)
        self.assertIn("best_tap: `-1`", text)


if __name__ == "__main__":
    unittest.main()
