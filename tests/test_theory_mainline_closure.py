import unittest
from pathlib import Path

from pst_decomp.theory_mainline_closure import (
    build_theory_mainline_closure,
    render_theory_mainline_closure_report,
)


class TheoryMainlineClosureTests(unittest.TestCase):
    def test_current_mathematical_model_document_matches_partial_closure_scope(self):
        text = Path("docs/current_mathematical_model.md").read_text(encoding="utf-8")

        self.assertIn("Status: PARTIAL / NOT COMPLETE", text)
        self.assertIn("one-hot", text)
        self.assertIn("eta", text)
        self.assertIn("PST tap", text)
        self.assertIn("benders_gap_closed", text)
        self.assertIn("theory_closure_status: NOT_FULL_KOCUK_LUO_SYMBOLIC_CLOSURE", text)
        self.assertIn("second-stage AC/SOCP recourse", text)
        self.assertIn("DistFlow", text)
        self.assertIn("Kocuk-style solver-backed spatial BNB", text)
        self.assertIn("branching_certificate_solved_nodes", text)
        self.assertIn("Kocuk edge-minor EC rows", text)
        self.assertIn("all-simple-cycle SEP(M) McCormick cuts", text)
        self.assertIn("all-simple-cycle SEP(M_C^D)", text)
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
        self.assertIn("PST_RECOURSE_MATRIX_ROWS_EXPORTED_NOT_CGLP_INTEGRATED", text)
        self.assertIn("PST_RECOURSE_MATRIX_PARAMETRIC_FAIL", text)
        self.assertIn("second_stage_branching_certificate_status", text)
        self.assertIn("second_stage_scenario_kocuk_status", text)
        self.assertIn("scenario_oracles", text)
        self.assertIn("oracle_call_policy: MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION", text)
        self.assertIn("finite_domain_selector_bundle_status: NOT_USED", text)
        self.assertIn("BNU/CGLP cut pool", text)
        self.assertIn("master-selected tap-set BNU", text)
        self.assertIn("master_visited_all_taps: True", text)
        self.assertIn("INTEGRATED_KOCUK_LUO_GATE_FAIL", text)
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
        self.assertIn("not yet a complete symbolic parametric master-cut system", text)
        self.assertIn("best tap is `-1`", text)
        self.assertIn("zero tap is feasible but worse", text)

    def test_closure_is_partial_until_pst_benders_and_kocuk_are_fully_connected(self):
        closure = build_theory_mainline_closure()

        self.assertEqual(closure.status, "PARTIAL")
        self.assertEqual(closure.best_tap, -1)
        self.assertNotEqual(closure.best_tap, 0)
        self.assertTrue(closure.has_ring_network)
        self.assertTrue(closure.pst_on_ring)
        self.assertTrue(any(item.status == "PARTIAL" for item in closure.items))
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
        self.assertEqual(benders_cut_item.status, "PARTIAL")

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

        self.assertIn("Status: PARTIAL", text)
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
        self.assertIn("not_full_luo_mehrotra_closure", text)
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
        self.assertIn("PST_RECOURSE_MATRIX_ROWS_EXPORTED_NOT_CGLP_INTEGRATED", text)
        self.assertIn("PST_RECOURSE_MATRIX_PARAMETRIC_FAIL", text)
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
        self.assertIn("not a complete symbolic parametric multiplier-row system", text)
        self.assertNotIn("not yet\n  exported through Luo-Mehrotra", text)
        self.assertIn("PST one-stage discrete decision", text)
        self.assertIn("small_ring_ac_pst_nonzero_tap", text)
        self.assertIn("best_tap: `-1`", text)


if __name__ == "__main__":
    unittest.main()
