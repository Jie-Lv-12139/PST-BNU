import unittest
from dataclasses import replace
from types import SimpleNamespace
from math import isfinite

import pst_decomp.ring_benders_decomposition as ring_benders_module
from pst_decomp.ring_ac_pst import RingACCase, solve_ring_fixed_tap
from pst_decomp.ring_benders_decomposition import (
    build_active_ring_benders_demo,
    build_one_hot_optimality_cut,
    solve_ring_benders_pst,
)
from pst_decomp.ring_benders_cglp import solve_leaf_cglp_cut
from pst_decomp.ring_benders_report import render_ring_benders_report
from pst_decomp.meshed_topology_gate import build_chorded_mesh_case
from pst_decomp.ring_socp_node import ring_ac_lifted_objective
from pst_decomp.ring_spatial_bnb import solve_ring_fixed_tap_spatial_bnb


class RingBendersDecompositionTests(unittest.TestCase):
    def test_parametric_perspective_floor_lifts_unvisited_master_taps(self):
        result = solve_ring_benders_pst(
            case=build_chorded_mesh_case(),
            max_iterations=1,
            max_nodes_per_tap=1,
            gap_tolerance=1e-3,
            use_parametric_perspective_floor=True,
            use_parametric_perspective_obbt=True,
            use_selected_tap_raw_symbolic_node_rows=True,
        )

        self.assertIn(
            result.parametric_perspective_floor_status,
            {"PASS", "PASS_WITH_SOLVER_WARNING"},
        )
        self.assertGreater(result.parametric_perspective_floor_value, 0.0)
        self.assertGreaterEqual(
            result.lower_bound + 1e-9,
            result.parametric_perspective_floor_value,
        )
        self.assertEqual(result.parametric_perspective_floor_cut_count, 4)
        self.assertIn(
            result.parametric_perspective_obbt_status,
            {"PASS", "PASS_WITH_SOLVER_WARNING"},
        )
        self.assertEqual(result.parametric_perspective_obbt_cut_count, 16)
        self.assertTrue(
            any(
                cut.raw_pst_parametric_row_count > 0
                for cut in result.cuts
            )
        )
        report = render_ring_benders_report(result)
        self.assertIn("parametric_perspective_floor_status", report)
        self.assertIn("parametric_perspective_obbt_status", report)

    def test_parametric_perspective_rows_are_scenario_specific_and_dro_aggregated(self):
        case = build_chorded_mesh_case()
        multipliers = (0.999, 1.001)
        total_variation_radius = 0.4

        scenario_cases = tuple(
            ring_benders_module._scale_ring_case_loads(case, multiplier)
            for multiplier in multipliers
        )
        scenario_floors = tuple(
            ring_benders_module.build_ring_perspective_root_floor(scenario_case)
            for scenario_case in scenario_cases
        )
        nominal = (0.5, 0.5)
        expected_floor = min(
            sum(
                probability * floor.tap_values[tap_idx]
                for probability, floor in zip(
                    ring_benders_module.solve_worst_case_distribution(
                        tuple(floor.tap_values[tap_idx] for floor in scenario_floors),
                        nominal=nominal,
                        total_variation_radius=total_variation_radius,
                    ),
                    scenario_floors,
                )
            )
            for tap_idx in range(len(case.tap_values))
        )

        result = solve_ring_benders_pst(
            case=case,
            max_iterations=1,
            max_nodes_per_tap=1,
            gap_tolerance=1e-3,
            use_parametric_perspective_floor=True,
            use_parametric_perspective_obbt=True,
            use_selected_tap_raw_symbolic_node_rows=True,
            scenario_count=2,
            scenario_load_multipliers=multipliers,
            total_variation_radius=total_variation_radius,
        )

        self.assertIn(
            result.parametric_perspective_floor_status,
            {"PASS", "PASS_WITH_SOLVER_WARNING"},
        )
        self.assertAlmostEqual(
            result.parametric_perspective_floor_value,
            expected_floor,
            places=9,
        )
        self.assertEqual(result.parametric_perspective_floor_cut_count, 8)
        self.assertIn(
            result.parametric_perspective_obbt_status,
            {"PASS", "PASS_WITH_SOLVER_WARNING"},
        )
        self.assertEqual(result.parametric_perspective_obbt_cut_count, 32)
        self.assertEqual(len(result.scenario_oracles[0]), 2)
        self.assertTrue(
            all(
                all(leaf.node.raw_pst_parametric_row_count >= 16 for leaf in oracle.leaves)
                for oracle in result.scenario_oracles[0]
            )
        )

    def test_master_tie_break_is_milp_backed_not_all_tap_candidate_scan(self):
        case = replace(RingACCase.sample(), tap_values=(-2, -1, 0, 1, 2))
        original = ring_benders_module._master_solution_for_tap

        def fail_if_candidate_scan_is_used(*_args, **_kwargs):
            raise AssertionError("master must not scan all tap candidates")

        try:
            ring_benders_module._master_solution_for_tap = fail_if_candidate_scan_is_used
            master = ring_benders_module._solve_master(case, (), global_floor=0.0)
        finally:
            ring_benders_module._master_solution_for_tap = original

        self.assertEqual(master.status, "optimal")
        self.assertEqual(master.selected_tap, 0)
        self.assertEqual(master.y, (0, 0, 1, 0, 0))
        self.assertAlmostEqual(master.lower_bound, 0.0, places=8)

    def test_symbolic_cglp_cuts_do_not_require_ac_sweep_validation(self):
        case = replace(RingACCase.sample(), tap_values=(-2, -1, 0, 1, 2))
        original = ring_benders_module._validate_cut

        def fail_if_ac_sweep_validation_is_used(*_args, **_kwargs):
            raise AssertionError("symbolic CGLP cut should not need AC tap sweep")

        try:
            ring_benders_module._validate_cut = fail_if_ac_sweep_validation_is_used
            result = solve_ring_benders_pst(
                case=case,
                max_iterations=2,
                max_nodes_per_tap=4,
                gap_tolerance=1e-3,
                use_kocuk_callback_policy=True,
                use_selected_tap_raw_symbolic_node_rows=True,
                use_accumulated_selected_tap_bnu_regions=True,
            )
        finally:
            ring_benders_module._validate_cut = original

        self.assertTrue(all(cut.validated_all_taps for cut in result.cuts))
        self.assertEqual(result.validated_fallback_cut_count, 0)
        self.assertTrue(result.bnu_cuts_drive_master)

    def test_active_selected_tap_path_uses_complement_before_ac_sweep_fallback(self):
        case = replace(RingACCase.sample(), tap_values=(-2, -1, 0, 1, 2))
        original_validate = ring_benders_module._validate_cut
        original_certificate = (
            ring_benders_module._solver_backed_symbolic_cut_certificate_valid
        )

        def fail_if_ac_sweep_validation_is_used(*_args, **_kwargs):
            raise AssertionError("active raw CGLP path must not use AC tap sweep")

        def reject_raw_selected_tap_cut_without_complement(cut, tolerance):
            if cut.row_mode == "selected_tap_raw_symbolic_multiplier_node_rows":
                return False
            return original_certificate(cut, tolerance)

        try:
            ring_benders_module._validate_cut = fail_if_ac_sweep_validation_is_used
            ring_benders_module._solver_backed_symbolic_cut_certificate_valid = (
                reject_raw_selected_tap_cut_without_complement
            )
            result = solve_ring_benders_pst(
                case=case,
                max_iterations=1,
                max_nodes_per_tap=4,
                gap_tolerance=1e-3,
                use_kocuk_callback_policy=True,
                use_selected_tap_raw_symbolic_node_rows=True,
            )
        finally:
            ring_benders_module._validate_cut = original_validate
            ring_benders_module._solver_backed_symbolic_cut_certificate_valid = (
                original_certificate
            )

        self.assertEqual(result.validated_fallback_cut_count, 0)
        self.assertEqual(
            result.cuts[0].row_mode,
            "selected_tap_raw_symbolic_multiplier_node_rows_with_complement_floor",
        )

    def test_strict_solver_backed_cut_validation_disables_ac_sweep_fallback(self):
        case = replace(RingACCase.sample(), tap_values=(-2, -1, 0, 1, 2))
        result = solve_ring_benders_pst(
            case=case,
            max_iterations=1,
            max_nodes_per_tap=4,
            gap_tolerance=1e-3,
            use_kocuk_callback_policy=True,
            use_selected_tap_raw_symbolic_node_rows=True,
        )
        invalid_certificate_cut = replace(
            result.cuts[0],
            cglp_certificate_count=0,
            scenario_cglp_certificate_counts=tuple(
                0 for _ in result.cuts[0].scenario_cglp_certificate_counts
            ),
        )
        original_validate = ring_benders_module._validate_cut

        def fail_if_ac_sweep_validation_is_used(*_args, **_kwargs):
            raise AssertionError("strict solver-backed path must not use AC tap sweep")

        try:
            ring_benders_module._validate_cut = fail_if_ac_sweep_validation_is_used
            with self.assertRaisesRegex(RuntimeError, "post-hoc fallback is disabled"):
                ring_benders_module._validated_fallback_cut(
                    case=case,
                    cut=invalid_certificate_cut,
                    selected_tap=result.cuts[0].selected_tap,
                    recourse_lower_bound=0.0,
                    global_floor=0.0,
                    tolerance=1e-3,
                    allow_post_hoc_validation_fallback=False,
                )
        finally:
            ring_benders_module._validate_cut = original_validate

    def test_symbolic_gate_rejects_failed_luo_aggregate_lower_audit(self):
        case = replace(RingACCase.sample(), tap_values=(-2, -1, 0, 1, 2))
        result = solve_ring_benders_pst(
            case=case,
            max_iterations=1,
            max_nodes_per_tap=4,
            gap_tolerance=1e-3,
            use_kocuk_callback_policy=True,
            use_selected_tap_raw_symbolic_node_rows=True,
            scenario_count=2,
            scenario_load_multipliers=(1.0, 1.01),
        )
        cut = result.cuts[0]
        self.assertTrue(
            ring_benders_module._solver_backed_symbolic_cut_certificate_valid(
                cut,
                1e-3,
            )
        )
        failed_cut = replace(
            cut,
            scenario_cut_oracle_lower_status="FAIL",
            scenario_aggregated_cut_oracle_lower_slack=-1.0,
        )
        self.assertFalse(
            ring_benders_module._solver_backed_symbolic_cut_certificate_valid(
                failed_cut,
                1e-3,
            )
        )

    def test_active_demo_uses_master_selected_bnu_not_selector_bundle(self):
        result = build_active_ring_benders_demo()

        self.assertTrue(result.benders_gap_closed)
        self.assertEqual(result.status, "COMPLETE")
        self.assertEqual(
            result.theory_closure_status,
            "KOCUK_LUO_TWO_STAGE_AC_PST_CLOSURE",
        )
        self.assertGreaterEqual(result.gap, -1e-7)
        self.assertEqual(result.best_tap, -1)
        self.assertEqual(result.reported_solution_tap, result.best_tap)
        self.assertIn(
            "reported_solution_tap: `-1`",
            render_ring_benders_report(result),
        )
        self.assertEqual(
            result.oracle_call_policy,
            "MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION",
        )
        self.assertEqual(
            result.cuts[0].scenario_load_multipliers,
            (0.999, 1.001),
        )
        self.assertNotAlmostEqual(
            result.cuts[0].scenario_cut_values[0],
            result.cuts[0].scenario_cut_values[1],
        )
        self.assertIn(
            result.bnu_connection_status,
            {
                "MASTER_SELECTED_TAP_SET_BNU_CUTS_DRIVE_MASTER_WITH_COMPLEMENT_FLOOR_NOT_FULL_PARAMETRIC",
            },
        )
        self.assertTrue(result.bnu_cuts_drive_master)
        self.assertTrue(result.cglp_cuts_drive_master)
        self.assertEqual(result.validated_fallback_cut_count, 0)
        self.assertEqual(result.strict_luo_decomposition_status, "PASS")
        self.assertEqual(result.master_solver_backed_cut_status, "PASS")
        self.assertEqual(
            result.pst_recourse_matrix_parametric_status,
            "PASS",
        )
        self.assertEqual(result.integrated_benders_kocuk_luo_status, "PASS")
        self.assertEqual(
            result.active_ring_kocuk_luo_solver_backed_closure_status,
            "PASS",
        )
        self.assertEqual(result.raw_multiplier_row_ledger_closure_status, "PASS")
        self.assertEqual(result.fixed_leaf_symbolic_multiplier_closure_status, "PASS")
        self.assertEqual(result.second_stage_branching_certificate_status, "PASS")
        self.assertGreaterEqual(result.second_stage_branching_certificate_solved_nodes, 3)
        self.assertTrue(
            all(
                ring_benders_module._solver_backed_symbolic_cut_certificate_valid(
                    cut,
                    1e-3,
                )
                for cut in result.cuts
            )
        )
        for cut in result.cuts:
            if cut.raw_pst_parametric_row_count > 0:
                self.assertEqual(
                    cut.raw_pst_recourse_matrix_parametric_row_count,
                    cut.raw_pst_parametric_row_count,
                )
                self.assertEqual(
                    cut.raw_pst_recourse_matrix_cglp_row_count,
                    cut.raw_pst_parametric_row_count,
                )
                self.assertEqual(cut.raw_pst_recourse_matrix_cglp_status, "PASS")
                self.assertGreater(cut.raw_pst_recourse_matrix_coefficient_l1, 0.0)
                self.assertLessEqual(
                    cut.max_raw_pst_recourse_matrix_selected_residual,
                    1e-9,
                )
            self.assertEqual(len(cut.scenario_raw_multiplier_row_ledger_statuses), 2)
            self.assertTrue(
                all(
                    status == "PASS"
                    for status in cut.scenario_raw_multiplier_row_ledger_statuses
                )
            )
            self.assertTrue(
                all(
                    count > 0
                    for count in cut.scenario_raw_multiplier_row_ledger_covered_counts
                )
            )
            self.assertTrue(
                all(
                    count == 0
                    for count in cut.scenario_raw_multiplier_row_ledger_uncovered_counts
                )
            )
        self.assertLess(len(set(result.evaluated_taps)), len(result.final_master_y))
        self.assertTrue(
            all(not cut.domain_bundle_target_taps for cut in result.cuts)
        )
        self.assertTrue(
            all(
                cut.row_mode.startswith("selected_tap_raw_symbolic_multiplier_node_rows")
                or cut.row_mode.startswith("selected_tap_set_full_raw_symbolic_multiplier_node_rows")
                for cut in result.cuts
            )
        )
        self.assertEqual(
            max(cut.bnu_covered_tap_count for cut in result.cuts),
            len(set(result.evaluated_taps)),
        )
        self.assertEqual(result.first_selected_tap, 0)
        self.assertEqual(result.evaluated_taps, (0, -1))
        self.assertEqual(result.final_master_selected_tap, 1)
        self.assertEqual(result.final_master_y, (0, 0, 1))
        self.assertGreater(result.zero_tap_objective, result.objective_value)
        self.assertTrue(
            any(cut.scenario_probabilities == (0.7, 0.3) for cut in result.cuts)
        )
        self.assertTrue(
            any(
                cut.row_mode
                == "selected_tap_set_full_raw_symbolic_multiplier_node_rows_with_complement_floor"
                for cut in result.cuts[1:]
            )
        )
        complement_cuts = tuple(
            cut for cut in result.cuts
            if cut.row_mode.endswith("_with_complement_floor")
        )
        self.assertTrue(complement_cuts)
        for cut in complement_cuts:
            self.assertIn("WITH_COMPLEMENT_FLOOR", cut.bnu_tap_domain_status)
            self.assertGreater(cut.bnu_missing_tap_count, 0)
            self.assertEqual(cut.cglp_certificate_count, cut.dual_row_count + 1)
            self.assertTrue(
                all(
                    count == cut.dual_row_count + 1
                    for count in cut.scenario_cglp_certificate_counts
                )
            )
            missing_complement_certificate = replace(
                cut,
                cglp_certificate_count=cut.dual_row_count,
                scenario_cglp_certificate_counts=tuple(
                    cut.dual_row_count for _ in cut.scenario_cglp_certificate_counts
                ),
            )
            self.assertFalse(
                ring_benders_module._solver_backed_symbolic_cut_certificate_valid(
                    missing_complement_certificate,
                    1e-3,
                )
            )
        self.assertFalse(
            any(
                cut.row_mode == "selected_tap_set_full_raw_symbolic_multiplier_node_rows"
                for cut in result.cuts
            )
        )
        scenario_oracles = tuple(
            oracle
            for oracle_group in result.scenario_oracles
            for oracle in oracle_group
        )
        self.assertTrue(
            all(oracle.solved_node_count >= 3 for oracle in result.oracles)
        )
        self.assertTrue(
            all(oracle.solved_node_count >= 3 for oracle in scenario_oracles)
        )
        self.assertTrue(
            all(
                ring_benders_module._validate_cut(
                    ring_benders_module._active_ring_demo_case(),
                    cut,
                    1e-7,
                )
                for cut in result.cuts
            )
        )
        self.assertEqual(result.second_stage_scenario_kocuk_status, "PASS")
        self.assertTrue(
            all(
                oracle.kocuk_callback_policy_status
                == "KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY"
                for oracle in scenario_oracles
            )
        )
        self.assertTrue(
            all(oracle.coverage.status == "PASS" for oracle in scenario_oracles)
        )
        self.assertTrue(
            all(
                oracle.unsupported_kocuk_cycle_family_count == 0
                for oracle in scenario_oracles
            )
        )
        text = render_ring_benders_report(result)
        self.assertIn("Status: COMPLETE", text)
        self.assertIn("strict_luo_decomposition_status: `PASS`", text)
        self.assertIn("master_solver_backed_cut_status: `PASS`", text)
        self.assertIn(
            "pst_recourse_matrix_parametric_status: "
            "`PASS`",
            text,
        )
        self.assertIn(
            "integrated_benders_kocuk_luo_status: "
            "`PASS`",
            text,
        )
        self.assertIn(
            "active_ring_kocuk_luo_solver_backed_closure_status: "
            "`PASS`",
            text,
        )
        self.assertIn("raw_multiplier_row_ledger_closure_status: `PASS`", text)
        self.assertIn("scenario_raw_multiplier_row_ledger_status: `PASS`", text)
        self.assertIn("complement_floor_certificate_status: `PASS`", text)
        self.assertIn("fixed_leaf_symbolic_multiplier_closure_status: `PASS`", text)
        self.assertIn("second_stage_branching_certificate_status: `PASS`", text)
        self.assertIn("second_stage_scenario_kocuk_status: `PASS`", text)
        self.assertIn(
            "second_stage_scenario_kocuk_policy: "
            "`KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY`",
            text,
        )

    def test_active_solver_backed_gate_rejects_post_hoc_fallback_rows(self):
        result = build_active_ring_benders_demo()
        fallback_cut = replace(
            result.cuts[0],
            source="validated_integer_l_shaped_fallback_from_invalid_raw_symbolic",
            row_mode=(
                "selected_tap_validated_integer_l_shaped_fallback_"
                "from_invalid_raw_symbolic"
            ),
        )
        final_master = ring_benders_module.RingMasterSolution(
            status="optimal",
            selected_tap=result.final_master_selected_tap,
            eta_value=result.final_master_eta_value,
            lower_bound=result.lower_bound,
            y=result.final_master_y,
            master_cut_row_count=len(result.cuts),
            master_active_cut_count=result.final_master_active_cut_count,
            max_master_cut_violation=0.0,
            min_master_cut_slack=result.final_master_min_cut_slack,
        )

        status = (
            ring_benders_module._active_ring_kocuk_luo_solver_backed_closure_status(
                integrated_benders_kocuk_luo_status="PASS",
                strict_luo_decomposition_status="PASS",
                master_solver_backed_cut_status="PASS",
                fixed_leaf_symbolic_multiplier_closure_status="PASS",
                second_stage_branching_certificate_status="PASS",
                second_stage_scenario_kocuk_status="PASS",
                oracle_call_policy="MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION",
                benders_gap_closed=True,
                final_master=final_master,
                incumbent_tap=result.reported_solution_tap,
                pst_on_ring=result.pst_on_ring,
                has_ring_network=result.has_ring_network,
                cuts=(fallback_cut,) + result.cuts[1:],
                oracles=result.oracles,
                scenario_oracles=result.scenario_oracles,
                second_stage_oracle_min_solved_nodes=(
                    result.second_stage_oracle_min_solved_nodes
                ),
                tolerance=1e-3,
            )
        )

        self.assertEqual(status, "POST_HOC_FALLBACK_CUT_USED")

    def test_strict_and_integrated_gates_reject_fallback_source_identity(self):
        result = solve_ring_benders_pst(
            case=replace(RingACCase.sample(), tap_values=(-2, -1, 0, 1, 2)),
            max_iterations=1,
            max_nodes_per_tap=4,
            gap_tolerance=1e-3,
            use_kocuk_callback_policy=True,
            use_selected_tap_raw_symbolic_node_rows=True,
        )
        fallback_source_cut = replace(
            result.cuts[0],
            source="validated_integer_l_shaped_fallback_from_invalid_raw_symbolic",
        )
        final_master = ring_benders_module.RingMasterSolution(
            status="optimal",
            selected_tap=-1,
            eta_value=0.0,
            lower_bound=0.0,
            y=(0, 1, 0, 0, 0),
            master_cut_row_count=1,
            master_active_cut_count=1,
            max_master_cut_violation=0.0,
            min_master_cut_slack=0.0,
        )

        strict_status = ring_benders_module._strict_luo_decomposition_status(
            benders_gap_closed=True,
            oracle_call_policy="MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION",
            bnu_cuts_drive_master=True,
            cglp_cuts_drive_master=True,
            master_solver_backed_cut_status="PASS",
            fixed_leaf_symbolic_multiplier_closure_status="PASS",
            second_stage_scenario_kocuk_status="PASS",
            validated_fallback_cut_count=0,
            final_master=final_master,
            cuts=(fallback_source_cut,),
            tolerance=1e-3,
        )
        integrated_status = (
            ring_benders_module._integrated_benders_kocuk_luo_status(
                strict_luo_decomposition_status="PASS",
                oracle_call_policy="MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION",
                bnu_cuts_drive_master=True,
                cglp_cuts_drive_master=True,
                master_solver_backed_cut_status="PASS",
                fixed_leaf_symbolic_multiplier_closure_status="PASS",
                pst_recourse_matrix_parametric_status="PASS",
                second_stage_branching_certificate_status="PASS",
                second_stage_scenario_kocuk_status="PASS",
                validated_fallback_cut_count=0,
                final_master=final_master,
                incumbent_tap=-1,
                evaluated_taps=(0,),
                tap_values=(-2, -1, 0, 1, 2),
                pst_on_ring=True,
                has_ring_network=True,
                cuts=(fallback_source_cut,),
                tolerance=1e-3,
            )
        )

        self.assertEqual(strict_status, "POST_HOC_FALLBACK_CUT_USED")
        self.assertEqual(integrated_status, "POST_HOC_FALLBACK_CUT_USED")

    def test_pst_recourse_matrix_status_distinguishes_exported_rows_before_cglp(self):
        cut = SimpleNamespace(
            raw_pst_parametric_row_count=2,
            raw_pst_recourse_matrix_parametric_row_count=2,
            raw_pst_recourse_matrix_cglp_row_count=0,
            raw_pst_recourse_matrix_coefficient_l1=1.0,
            max_raw_pst_recourse_matrix_selected_residual=0.0,
            raw_pst_recourse_matrix_cglp_status="NOT_CGLP_INTEGRATED",
            bnu_tap_domain_status=(
                "SELECTED_TAP_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC"
            ),
        )

        status = ring_benders_module._pst_recourse_matrix_parametric_status(
            case=RingACCase.sample(),
            cuts=(cut,),
            use_selected_tap_raw_symbolic_node_rows=True,
        )

        self.assertEqual(
            status,
            "PST_RECOURSE_MATRIX_ROWS_EXPORTED_NOT_CGLP_INTEGRATED",
        )

    def test_pst_recourse_matrix_status_passes_after_fixed_region_cglp_integration(self):
        cut = SimpleNamespace(
            raw_pst_parametric_row_count=2,
            raw_pst_recourse_matrix_parametric_row_count=2,
            raw_pst_recourse_matrix_cglp_row_count=2,
            raw_pst_recourse_matrix_coefficient_l1=1.0,
            max_raw_pst_recourse_matrix_selected_residual=0.0,
            raw_pst_recourse_matrix_cglp_status="PASS",
            bnu_tap_domain_status=(
                "SELECTED_TAP_BNU_WITH_COMPLEMENT_FLOOR_CGLP_NOT_FULL_PARAMETRIC"
            ),
        )

        status = ring_benders_module._pst_recourse_matrix_parametric_status(
            case=RingACCase.sample(),
            cuts=(cut,),
            use_selected_tap_raw_symbolic_node_rows=True,
        )

        self.assertEqual(status, "PASS")

    def test_pst_recourse_matrix_gate_rejects_unintegrated_master_cut(self):
        cut = SimpleNamespace(
            raw_pst_parametric_row_count=2,
            raw_pst_recourse_matrix_cglp_row_count=0,
            raw_pst_recourse_matrix_cglp_status="NOT_CGLP_INTEGRATED",
        )

        self.assertFalse(
            ring_benders_module._pst_recourse_matrix_cut_cglp_integrated(cut)
        )

    def test_one_hot_cut_is_valid_for_every_ring_tap(self):
        case = RingACCase.sample()
        cut = build_one_hot_optimality_cut(
            tap_values=case.tap_values,
            selected_tap=0,
            recourse_lower_bound=0.013,
            global_floor=0.0,
        )

        for tap in case.tap_values:
            y = tuple(1 if candidate == tap else 0 for candidate in case.tap_values)
            ac_value = ring_ac_lifted_objective(case, solve_ring_fixed_tap(case, tap))
            self.assertLessEqual(cut.value(y), ac_value + 1e-6)

    def test_benders_loop_uses_master_cuts_not_upfront_tap_enumeration(self):
        result = solve_ring_benders_pst(
            case=RingACCase.sample(),
            max_iterations=4,
            max_nodes_per_tap=12,
            gap_tolerance=1e-3,
        )

        self.assertEqual(result.architecture_status, "BENDERS_LOOP")
        self.assertIn(result.first_selected_tap, RingACCase.sample().tap_values)
        self.assertIn(result.best_tap, RingACCase.sample().tap_values)
        self.assertLess(len(result.evaluated_taps), len(RingACCase.sample().tap_values))
        self.assertTrue(
            all(
                oracle.cut_loop_status == "DYNAMIC_AT_ENVELOPE_CUT_LOOP"
                for oracle in result.oracles
            )
        )
        self.assertTrue(
            all(
                oracle.cycle_sdp_cut_loop_status == "KOCUK_SEP_S_CYCLE_SDP_CUT_LOOP"
                for oracle in result.oracles
            )
        )
        self.assertTrue(
            all(
                oracle.cycle_ms_cut_loop_status
                == "KOCUK_SEP_MS_CYCLE_MCCORMICK_SDP_CUT_LOOP"
                for oracle in result.oracles
            )
        )
        self.assertGreater(
            sum(oracle.separated_cut_count for oracle in result.oracles),
            0,
        )
        self.assertGreater(
            sum(oracle.cycle_sdp_separated_cut_count for oracle in result.oracles),
            0,
        )
        self.assertTrue(all(cut.validated_all_taps for cut in result.cuts))
        self.assertTrue(
            all(cut.source == "luo_mehrotra_leaf_cglp_single_scenario" for cut in result.cuts)
        )
        self.assertTrue(all(cut.dual_backed_leaf_count > 0 for cut in result.cuts))
        self.assertTrue(all(cut.dual_row_count == cut.dual_backed_leaf_count for cut in result.cuts))
        self.assertTrue(all(cut.max_dual_row_gap <= 1e-7 for cut in result.cuts))
        self.assertEqual(result.aggregation_status, "single_scenario_cglp_aggregation")
        self.assertEqual(
            result.dual_row_status,
            "AUDITED_SOCP_DUAL_ROWS_PLUS_RAW_PST_SYMBOLIC_CANDIDATES_NOT_FULL_PARAMETRIC",
        )
        self.assertEqual(result.status, "PARTIAL")

    def test_leaf_cglp_cut_exports_dual_objective_rows(self):
        case = RingACCase.sample()
        oracle = solve_ring_fixed_tap_spatial_bnb(
            case,
            -1,
            max_nodes=12,
            gap_tolerance=1e-3,
        )

        cut = solve_leaf_cglp_cut(
            tap_values=case.tap_values,
            selected_tap=-1,
            oracle=oracle,
            global_floor=0.0,
        )

        self.assertGreater(cut.dual_row_count, 0)
        self.assertEqual(cut.dual_row_count, cut.dual_backed_leaf_count)
        self.assertLessEqual(cut.max_dual_row_gap, 1e-7)

    def test_leaf_cglp_cut_exports_selected_tap_bnu_symbolic_node_rows(self):
        case = replace(RingACCase.sample(), tap_values=(-2, -1, 0, 1, 2))
        oracle = solve_ring_fixed_tap_spatial_bnb(
            case,
            -1,
            max_nodes=4,
            gap_tolerance=1e-3,
            use_kocuk_callback_policy=True,
        )

        cut = solve_leaf_cglp_cut(
            case=case,
            tap_values=case.tap_values,
            selected_tap=-1,
            oracle=oracle,
            global_floor=0.0,
            use_selected_tap_raw_symbolic_node_rows=True,
        )

        solved_leaf_count = sum(
            1
            for leaf in oracle.leaves
            if leaf.node.solver_status in {"optimal", "optimal_inaccurate"}
            and isfinite(leaf.node.objective_value)
        )
        dual_leaf_count = sum(
            1
            for leaf in oracle.leaves
            if leaf.node.solver_status in {"optimal", "optimal_inaccurate"}
            and isfinite(leaf.node.objective_value)
            and leaf.node.dual_available
        )
        self.assertEqual(cut.row_mode, "selected_tap_raw_symbolic_multiplier_node_rows")
        self.assertEqual(
            cut.bnu_tap_domain_status,
            "SELECTED_TAP_ONLY_BNU_CGLP_NOT_FULL_PARAMETRIC",
        )
        self.assertEqual(cut.bnu_tap_count, len(case.tap_values))
        self.assertEqual(cut.bnu_covered_tap_count, 1)
        self.assertEqual(cut.bnu_missing_tap_count, len(case.tap_values) - 1)
        self.assertEqual(cut.bnu_leaf_union_status, "SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC")
        self.assertEqual(cut.bnu_leaf_count, solved_leaf_count)
        self.assertEqual(cut.bnu_dual_backed_leaf_count, dual_leaf_count)
        self.assertEqual(cut.bnu_missing_dual_leaf_count, 0)
        self.assertEqual(cut.bnu_partition_status, "PASS")
        self.assertEqual(cut.bnu_partition_leaf_count, oracle.coverage.leaf_count)
        self.assertLessEqual(cut.bnu_partition_volume_gap, 1e-10)
        self.assertEqual(cut.bnu_partition_max_depth, oracle.coverage.max_depth)
        self.assertEqual(cut.dual_row_count, dual_leaf_count)
        self.assertLess(cut.dual_row_count, len(case.tap_values))
        self.assertEqual(cut.raw_symbolic_node_cut_count, cut.dual_row_count)
        self.assertLessEqual(cut.max_raw_symbolic_node_cut_value_gap, 1e-7)
        self.assertEqual(cut.cglp_certificate_count, cut.dual_row_count)
        self.assertLessEqual(cut.max_cglp_certificate_residual, 1e-7)
        self.assertGreater(cut.raw_symbolic_multiplier_piece_row_count, 0)
        self.assertGreater(cut.raw_pst_symbolic_master_row_count, 0)
        self.assertEqual(
            cut.raw_symbolic_multiplier_coverage_status,
            "FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC",
        )
        self.assertGreater(cut.raw_symbolic_multiplier_covered_solver_row_count, 0)
        self.assertEqual(cut.raw_symbolic_multiplier_uncovered_solver_row_count, 0)

    def test_benders_loop_can_use_finite_domain_parametric_leaf_rows(self):
        case = replace(RingACCase.sample(), tap_values=(-1, 0, 1))
        result = solve_ring_benders_pst(
            case=case,
            max_iterations=2,
            max_nodes_per_tap=4,
            gap_tolerance=1e-3,
            parametric_all_tap_rows=True,
        )

        selected_idx = case.tap_values.index(result.first_selected_tap)
        nonselected_cut_values = tuple(
            coefficient
            for cut in result.cuts
            for idx, coefficient in enumerate(cut.coefficients)
            if idx != selected_idx
        )
        self.assertEqual(
            result.dual_row_status,
            "FINITE_DOMAIN_FULL_RAW_SYMBOLIC_MULTIPLIER_NODE_CUTS_NOT_FULL_KOCUK_LUO",
        )
        self.assertTrue(
            all(
                cut.bnu_tap_domain_status
                == "FINITE_DOMAIN_ALL_TAPS_IN_BNU_CGLP_NOT_FULL_KOCUK_LUO"
                for cut in result.cuts
            )
        )
        self.assertTrue(all(cut.bnu_tap_count == len(case.tap_values) for cut in result.cuts))
        self.assertTrue(all(cut.bnu_covered_tap_count == len(case.tap_values) for cut in result.cuts))
        self.assertTrue(all(cut.bnu_missing_tap_count == 0 for cut in result.cuts))
        self.assertTrue(
            all(
                cut.row_mode
                == "finite_domain_full_raw_symbolic_multiplier_node_rows"
                for cut in result.cuts
            )
        )
        self.assertTrue(all(cut.cglp_certificate_count == cut.dual_row_count for cut in result.cuts))
        self.assertTrue(all(cut.max_cglp_certificate_residual <= 1e-7 for cut in result.cuts))
        self.assertTrue(all(cut.symbolic_row_count == cut.dual_row_count for cut in result.cuts))
        self.assertTrue(all(cut.raw_symbolic_node_cut_count == cut.dual_row_count for cut in result.cuts))
        self.assertTrue(all(cut.max_raw_symbolic_node_cut_value_gap <= 1e-7 for cut in result.cuts))
        self.assertTrue(
            all(
                cut.symbolic_row_status
                == "RAW_SYMBOLIC_MULTIPLIER_NODE_CUTS_ON_FIXED_TAP_REGIONS_NOT_FULL_KOCUK_LUO"
                for cut in result.cuts
            )
        )
        self.assertTrue(any(abs(value) > 1e-9 for value in nonselected_cut_values))

    def test_benders_loop_can_use_selected_tap_bnu_rows_without_all_tap_oracles(self):
        case = replace(RingACCase.sample(), tap_values=(-2, -1, 0, 1, 2))
        result = solve_ring_benders_pst(
            case=case,
            max_iterations=3,
            max_nodes_per_tap=4,
            gap_tolerance=1e-3,
            use_kocuk_callback_policy=True,
            use_selected_tap_raw_symbolic_node_rows=True,
        )

        self.assertEqual(
            result.dual_row_status,
            "SELECTED_TAP_RAW_SYMBOLIC_MULTIPLIER_NODE_ROWS_WITH_COMPLEMENT_FLOOR_NOT_FULL_KOCUK_LUO",
        )
        self.assertTrue(
            all(
                cut.row_mode
                == "selected_tap_raw_symbolic_multiplier_node_rows_with_complement_floor"
                for cut in result.cuts
            )
        )
        self.assertTrue(
            all(cut.dual_row_count < len(case.tap_values) for cut in result.cuts)
        )
        self.assertTrue(all(cut.raw_symbolic_node_cut_count == cut.dual_row_count for cut in result.cuts))
        self.assertTrue(all(cut.max_raw_symbolic_node_cut_value_gap <= 1e-7 for cut in result.cuts))
        self.assertTrue(all(cut.cglp_certificate_count == cut.dual_row_count + 1 for cut in result.cuts))
        self.assertTrue(all(cut.max_cglp_certificate_residual <= 1e-7 for cut in result.cuts))
        self.assertTrue(
            all(
                cut.bnu_leaf_union_status
                == "SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC"
                for cut in result.cuts
            )
        )
        self.assertTrue(all(cut.bnu_missing_dual_leaf_count == 0 for cut in result.cuts))
        self.assertTrue(all(cut.bnu_leaf_count == cut.bnu_dual_backed_leaf_count for cut in result.cuts))
        self.assertTrue(all(cut.bnu_partition_status == "PASS" for cut in result.cuts))
        self.assertTrue(all(cut.bnu_partition_leaf_count >= cut.bnu_leaf_count for cut in result.cuts))
        self.assertTrue(all(cut.bnu_partition_volume_gap <= 1e-10 for cut in result.cuts))
        self.assertTrue(all(cut.validated_all_taps for cut in result.cuts))
        self.assertTrue(
            all(
                cut.raw_symbolic_multiplier_coverage_status
                == "FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC"
                for cut in result.cuts
            )
        )
        self.assertTrue(
            all(cut.raw_symbolic_multiplier_uncovered_solver_row_count == 0 for cut in result.cuts)
        )

    def test_benders_loop_accumulates_master_selected_bnu_regions_without_all_tap_oracles(self):
        case = replace(RingACCase.sample(), tap_values=(-2, -1, 0, 1, 2))
        result = solve_ring_benders_pst(
            case=case,
            max_iterations=3,
            max_nodes_per_tap=4,
            gap_tolerance=1e-3,
            use_kocuk_callback_policy=True,
            use_selected_tap_raw_symbolic_node_rows=True,
            use_accumulated_selected_tap_bnu_regions=True,
        )

        self.assertEqual(
            result.oracle_call_policy,
            "MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION",
        )
        self.assertLess(len(result.oracles), len(case.tap_values))
        self.assertTrue(
            any(cut.bnu_covered_tap_count > 1 for cut in result.cuts[1:])
        )
        self.assertTrue(
            any(
                cut.row_mode
                == "selected_tap_set_full_raw_symbolic_multiplier_node_rows_with_complement_floor"
                for cut in result.cuts[1:]
            )
        )
        self.assertTrue(all(cut.validated_all_taps for cut in result.cuts))
        self.assertTrue(result.bnu_cuts_drive_master)
        self.assertEqual(result.validated_fallback_cut_count, 0)

    def test_scenario_benders_accumulates_master_selected_bnu_regions_per_scenario(self):
        case = replace(RingACCase.sample(), tap_values=(-2, -1, 0, 1, 2))
        result = solve_ring_benders_pst(
            case=case,
            max_iterations=3,
            max_nodes_per_tap=4,
            gap_tolerance=1e-3,
            use_kocuk_callback_policy=True,
            use_selected_tap_raw_symbolic_node_rows=True,
            use_accumulated_selected_tap_bnu_regions=True,
            scenario_count=2,
            scenario_load_multipliers=(1.0, 1.01),
            total_variation_radius=0.2,
        )

        self.assertEqual(result.aggregation_status, "worst_case_probability_aggregation")
        self.assertEqual(
            result.oracle_call_policy,
            "MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION",
        )
        self.assertLess(len(result.oracles), len(case.tap_values))
        self.assertTrue(
            any(cut.bnu_covered_tap_count > 1 for cut in result.cuts[1:])
        )
        self.assertTrue(
            any(
                cut.row_mode
                == "selected_tap_set_full_raw_symbolic_multiplier_node_rows_with_complement_floor"
                for cut in result.cuts[1:]
            )
        )
        self.assertTrue(
            any(
                cut.row_mode.startswith("selected_tap_raw_symbolic_multiplier_node_rows")
                for cut in result.cuts
            )
        )
        self.assertTrue(all(cut.validated_all_taps for cut in result.cuts))
        self.assertTrue(result.bnu_cuts_drive_master)
        self.assertEqual(result.validated_fallback_cut_count, 0)

    def test_selected_raw_symbolic_cut_uses_complement_region_not_fallback(self):
        result = solve_ring_benders_pst(
            case=RingACCase.sample(),
            max_iterations=1,
            max_nodes_per_tap=4,
            gap_tolerance=1e-3,
            use_kocuk_callback_policy=True,
            use_selected_tap_raw_symbolic_node_rows=True,
            scenario_count=2,
            total_variation_radius=0.4,
        )

        self.assertEqual(len(result.cuts), 3)
        self.assertTrue(result.cuts[0].validated_all_taps)
        self.assertTrue(
            all(
                cut.row_mode
                == "selected_tap_raw_symbolic_multiplier_node_rows_with_complement_floor"
                for cut in result.cuts
            )
        )
        self.assertTrue(result.cglp_cuts_drive_master)
        self.assertTrue(result.bnu_cuts_drive_master)
        self.assertEqual(result.validated_fallback_cut_count, 0)
        self.assertIn(
            result.bnu_connection_status,
            {
                "SELECTED_TAP_BNU_CUTS_DRIVE_MASTER_NOT_FULL_PARAMETRIC",
                "SELECTED_TAP_BNU_CUTS_DRIVE_MASTER_WITH_COMPLEMENT_FLOOR_NOT_FULL_PARAMETRIC",
            },
        )
        self.assertLessEqual(result.lower_bound, result.upper_bound + 1e-7)

        text = render_ring_benders_report(result)
        self.assertIn("cglp_cuts_drive_master: `True`", text)
        self.assertIn("validated_fallback_cut_count: `0`", text)
        self.assertIn("complement floor region", text)

    def test_benders_result_can_audit_finite_domain_bnu_without_driving_master(self):
        case = replace(RingACCase.sample(), tap_values=(-1, 0, 1))
        result = solve_ring_benders_pst(
            case=case,
            max_iterations=2,
            max_nodes_per_tap=4,
            gap_tolerance=1e-3,
            use_kocuk_callback_policy=True,
            use_selected_tap_raw_symbolic_node_rows=True,
            include_finite_domain_bnu_audit=True,
        )

        self.assertEqual(
            result.dual_row_status,
            "SELECTED_TAP_RAW_SYMBOLIC_MULTIPLIER_NODE_ROWS_WITH_COMPLEMENT_FLOOR_NOT_FULL_KOCUK_LUO",
        )
        self.assertIsNotNone(result.finite_domain_bnu_audit)
        audit = result.finite_domain_bnu_audit
        self.assertEqual(
            audit.status,
            "FINITE_DOMAIN_ALL_TAPS_IN_BNU_CGLP_NOT_FULL_KOCUK_LUO",
        )
        self.assertEqual(
            audit.row_mode,
            "finite_domain_full_raw_symbolic_multiplier_node_rows",
        )
        self.assertEqual(audit.tap_count, len(case.tap_values))
        self.assertEqual(audit.covered_tap_count, len(case.tap_values))
        self.assertEqual(audit.missing_tap_count, 0)
        self.assertGreater(audit.dual_row_count, 0)
        self.assertEqual(audit.cglp_certificate_count, audit.dual_row_count)
        self.assertLessEqual(audit.max_cglp_certificate_residual, 1e-7)
        text = render_ring_benders_report(result)
        self.assertIn("finite_domain_bnu_audit_status", text)
        self.assertIn("FINITE_DOMAIN_ALL_TAPS_IN_BNU_CGLP_NOT_FULL_KOCUK_LUO", text)
        self.assertIn("finite_domain_bnu_audit_tap_coverage", text)

    def test_benders_master_records_generated_cuts_as_solver_rows(self):
        case = replace(RingACCase.sample(), tap_values=(-2, -1, 0, 1, 2))
        result = solve_ring_benders_pst(
            case=case,
            max_iterations=4,
            max_nodes_per_tap=4,
            gap_tolerance=1e-3,
            use_kocuk_callback_policy=True,
            use_selected_tap_raw_symbolic_node_rows=True,
            scenario_count=2,
            total_variation_radius=0.4,
        )

        self.assertEqual(result.iterations[0].master_cut_row_count, 0)
        self.assertTrue(
            any(iteration.master_cut_row_count > 0 for iteration in result.iterations[1:])
        )
        self.assertTrue(
            all(
                iteration.min_master_cut_slack >= -1e-7
                for iteration in result.iterations
                if iteration.master_cut_row_count > 0
            )
        )
        self.assertTrue(
            all(iteration.max_master_cut_violation <= 1e-7 for iteration in result.iterations)
        )

    def test_benders_result_records_final_master_cut_rows(self):
        case = replace(RingACCase.sample(), tap_values=(-2, -1, 0, 1, 2))
        result = solve_ring_benders_pst(
            case=case,
            max_iterations=4,
            max_nodes_per_tap=4,
            gap_tolerance=1e-3,
            use_kocuk_callback_policy=True,
            use_selected_tap_raw_symbolic_node_rows=True,
            scenario_count=2,
            total_variation_radius=0.4,
        )

        self.assertEqual(result.final_master_cut_row_count, len(result.cuts))
        self.assertGreater(result.final_master_cut_row_count, 0)
        self.assertLessEqual(result.final_master_max_cut_violation, 1e-7)
        self.assertGreaterEqual(result.final_master_min_cut_slack, -1e-7)

    def test_benders_result_records_final_master_solution_identity(self):
        case = replace(RingACCase.sample(), tap_values=(-2, -1, 0, 1, 2))
        result = solve_ring_benders_pst(
            case=case,
            max_iterations=4,
            max_nodes_per_tap=4,
            gap_tolerance=1e-3,
            use_kocuk_callback_policy=True,
            use_selected_tap_raw_symbolic_node_rows=True,
            scenario_count=2,
            total_variation_radius=0.4,
        )

        self.assertIn(result.final_master_selected_tap, case.tap_values)
        self.assertEqual(len(result.final_master_y), len(case.tap_values))
        self.assertEqual(sum(result.final_master_y), 1)
        selected_idx = case.tap_values.index(result.final_master_selected_tap)
        self.assertEqual(result.final_master_y[selected_idx], 1)
        self.assertEqual(case.tap_weight, 0.0)
        self.assertAlmostEqual(
            result.lower_bound,
            result.final_master_eta_value,
            places=8,
        )

    def test_selected_tap_bnu_cuts_are_marked_as_driving_master_not_enumeration(self):
        case = replace(RingACCase.sample(), tap_values=(-2, -1, 0, 1, 2))
        result = solve_ring_benders_pst(
            case=case,
            max_iterations=4,
            max_nodes_per_tap=4,
            gap_tolerance=1e-3,
            use_kocuk_callback_policy=True,
            use_selected_tap_raw_symbolic_node_rows=True,
            scenario_count=2,
            total_variation_radius=0.4,
        )

        self.assertEqual(
            result.bnu_connection_status,
            "SELECTED_TAP_BNU_CUTS_DRIVE_MASTER_WITH_COMPLEMENT_FLOOR_NOT_FULL_PARAMETRIC",
        )
        self.assertEqual(
            result.oracle_call_policy,
            "MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION",
        )
        self.assertTrue(result.bnu_cuts_drive_master)
        self.assertLess(len(set(result.evaluated_taps)), len(case.tap_values))
        self.assertEqual(result.final_master_cut_row_count, len(result.cuts))
        self.assertTrue(
            all(
                cut.row_mode
                == "selected_tap_raw_symbolic_multiplier_node_rows_with_complement_floor"
                for cut in result.cuts
            )
        )

        text = render_ring_benders_report(result)
        self.assertIn(
            "bnu_connection_status: `SELECTED_TAP_BNU_CUTS_DRIVE_MASTER_WITH_COMPLEMENT_FLOOR_NOT_FULL_PARAMETRIC`",
            text,
        )
        self.assertIn(
            "oracle_call_policy: `MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION`",
            text,
        )
        self.assertIn("bnu_cuts_drive_master: `True`", text)
        self.assertIn("pure selected-tap BNU cuts drive master rows", text)

    def test_benders_loop_aggregates_luo_mehrotra_scenario_cuts(self):
        case = replace(RingACCase.sample(), tap_values=(-1, 0, 1))
        result = solve_ring_benders_pst(
            case=case,
            max_iterations=2,
            max_nodes_per_tap=4,
            gap_tolerance=1e-3,
            parametric_all_tap_rows=True,
            scenario_count=2,
            scenario_load_multipliers=(0.95, 1.05),
            total_variation_radius=0.4,
        )

        self.assertEqual(result.aggregation_status, "worst_case_probability_aggregation")
        self.assertTrue(
            all(
                cut.source == "luo_mehrotra_worst_case_aggregated_scenario_cuts"
                for cut in result.cuts
            )
        )
        self.assertTrue(all(cut.scenario_count == 2 for cut in result.cuts))
        self.assertTrue(
            all(cut.scenario_load_multipliers == (0.95, 1.05) for cut in result.cuts)
        )
        self.assertTrue(
            all(
                abs(cut.scenario_cut_values[0] - cut.scenario_cut_values[1]) > 1e-7
                for cut in result.cuts
            )
        )
        self.assertTrue(
            all(abs(sum(cut.scenario_probabilities) - 1.0) <= 1e-8 for cut in result.cuts)
        )
        self.assertTrue(
            all(cut.scenario_aggregation_source == "worst_case_probability_aggregation" for cut in result.cuts)
        )
        self.assertEqual(len(result.scenario_oracles), len(result.iterations))
        self.assertTrue(
            all(len(oracles) == 2 for oracles in result.scenario_oracles)
        )
        for cut, scenario_oracles in zip(result.cuts, result.scenario_oracles):
            self.assertEqual(len(cut.scenario_cglp_certificate_counts), 2)
            self.assertEqual(len(cut.scenario_cglp_certificate_residuals), 2)
            self.assertEqual(len(cut.scenario_raw_multiplier_row_ledger_statuses), 2)
            self.assertTrue(
                all(
                    status == "PASS"
                    for status in cut.scenario_raw_multiplier_row_ledger_statuses
                )
            )
            self.assertTrue(
                all(
                    count > 0
                    for count in cut.scenario_raw_multiplier_row_ledger_covered_counts
                )
            )
            self.assertTrue(
                all(
                    count == 0
                    for count in cut.scenario_raw_multiplier_row_ledger_uncovered_counts
                )
            )
            self.assertTrue(
                all(count > 0 for count in cut.scenario_cglp_certificate_counts)
            )
            self.assertTrue(
                all(
                    residual <= 1e-7
                    for residual in cut.scenario_cglp_certificate_residuals
                )
            )
            self.assertEqual(cut.scenario_cut_oracle_lower_status, "PASS")
            oracle_lower_rows = {
                tuple(oracle.lower_bound for oracle in oracle_group)
                for oracle_group in result.scenario_oracles
            }
            self.assertIn(cut.scenario_oracle_lower_bounds, oracle_lower_rows)
            self.assertTrue(
                all(slack >= -1e-7 for slack in cut.scenario_cut_oracle_lower_slacks)
            )
            weighted_slack = sum(
                probability * (lower_bound - cut_value)
                for probability, lower_bound, cut_value in zip(
                    cut.scenario_probabilities,
                    cut.scenario_oracle_lower_bounds,
                    cut.scenario_cut_values,
                )
            )
            self.assertAlmostEqual(
                cut.scenario_aggregated_cut_oracle_lower_slack,
                weighted_slack,
                places=8,
            )
            self.assertGreaterEqual(
                cut.scenario_aggregated_cut_oracle_lower_slack,
                -1e-7,
            )
        text = render_ring_benders_report(result)
        self.assertIn("scenario_load_multipliers: `(0.95, 1.05)`", text)
        self.assertIn("scenario_cut_values:", text)
        self.assertIn("scenario_cglp_certificate_counts:", text)
        self.assertIn("scenario_cglp_certificate_residual_max:", text)
        self.assertIn("scenario_raw_multiplier_row_ledger_status: `PASS`", text)
        self.assertIn("scenario_cut_oracle_lower_status: `PASS`", text)
        self.assertIn("scenario_aggregated_cut_oracle_lower_slack_min:", text)
        self.assertIn("scenario_cut_oracle_lower_violation_max:", text)
        self.assertIn("second_stage_scenario_oracle_count: `4`", text)
        self.assertIn("load-scaled ring PST recourse", text)
        self.assertNotIn("same physical ring PST recourse is copied", text)

    def test_finite_domain_bnu_selector_bundle_closes_without_master_enumeration(self):
        case = replace(RingACCase.sample(), tap_values=(-1, 0, 1))
        result = solve_ring_benders_pst(
            case=case,
            max_iterations=2,
            max_nodes_per_tap=None,
            gap_tolerance=1e-3,
            parametric_all_tap_rows=True,
            use_finite_domain_selector_cut_bundle=True,
            use_kocuk_callback_policy=True,
            scenario_count=2,
            scenario_load_multipliers=(0.95, 1.05),
            total_variation_radius=0.4,
        )

        self.assertTrue(result.benders_gap_closed)
        self.assertEqual(result.second_stage_scenario_kocuk_status, "PASS")
        self.assertEqual(result.best_tap, -1)
        self.assertLess(len(set(result.evaluated_taps)), len(case.tap_values))
        self.assertTrue(result.bnu_cuts_drive_master)
        self.assertTrue(all(cut.validated_all_taps for cut in result.cuts))
        self.assertTrue(
            all(
                cut.scenario_aggregation_source
                == "finite_domain_worst_case_selector_aggregation"
                for cut in result.cuts
            )
        )
        self.assertTrue(
            all(cut.domain_bundle_target_taps == case.tap_values for cut in result.cuts)
        )
        for cut in result.cuts:
            self.assertEqual(cut.domain_bundle_cut_oracle_lower_status, "PASS")
            self.assertEqual(cut.domain_bundle_cglp_certificate_status, "PASS")
            self.assertLessEqual(cut.max_domain_bundle_cglp_certificate_residual, 1e-7)
            self.assertEqual(len(cut.domain_bundle_oracle_lower_values), len(case.tap_values))
            self.assertEqual(len(cut.domain_bundle_scenario_cut_values), 2)
            self.assertEqual(len(cut.domain_bundle_scenario_oracle_lower_bounds), 2)
            self.assertEqual(
                len(cut.domain_bundle_scenario_cglp_certificate_counts),
                2,
            )
            self.assertEqual(
                len(cut.domain_bundle_scenario_cglp_certificate_residuals),
                2,
            )
            for scenario_cut_values, scenario_lower_bounds in zip(
                cut.domain_bundle_scenario_cut_values,
                cut.domain_bundle_scenario_oracle_lower_bounds,
            ):
                self.assertEqual(len(scenario_cut_values), len(case.tap_values))
                self.assertEqual(len(scenario_lower_bounds), len(case.tap_values))
                self.assertTrue(
                    all(
                        lower_bound - cut_value >= -1e-7
                        for cut_value, lower_bound in zip(
                            scenario_cut_values,
                            scenario_lower_bounds,
                        )
                    )
                )
            for counts, residuals in zip(
                cut.domain_bundle_scenario_cglp_certificate_counts,
                cut.domain_bundle_scenario_cglp_certificate_residuals,
            ):
                self.assertEqual(len(counts), len(case.tap_values))
                self.assertEqual(len(residuals), len(case.tap_values))
                self.assertTrue(all(count > 0 for count in counts))
                self.assertTrue(all(residual <= 1e-7 for residual in residuals))
        text = render_ring_benders_report(result)
        self.assertIn("finite_domain_selector_bundle_status: `PASS`", text)
        self.assertIn("finite_domain_selector_bundle_oracle_status: `PASS`", text)
        self.assertIn("finite_domain_selector_bundle_cglp_certificate_status: `PASS`", text)
        self.assertIn("master_visited_all_taps: `False`", text)

    def test_closed_numerical_gap_does_not_claim_theory_closure(self):
        result = solve_ring_benders_pst(
            case=RingACCase.sample(),
            max_iterations=13,
            max_nodes_per_tap=4,
            gap_tolerance=1e-3,
            use_selected_tap_raw_symbolic_node_rows=True,
            use_kocuk_callback_policy=True,
            scenario_count=2,
            total_variation_radius=0.4,
        )

        self.assertTrue(result.benders_gap_closed)
        self.assertLessEqual(result.gap, 1e-3)
        self.assertEqual(result.best_tap, -1)
        self.assertEqual(len(result.evaluated_taps), len(RingACCase.sample().tap_values))
        self.assertEqual(
            result.integrated_benders_kocuk_luo_status,
            "MASTER_VISITED_ALL_TAPS",
        )
        self.assertTrue(result.cglp_cuts_drive_master)
        self.assertTrue(result.bnu_cuts_drive_master)
        self.assertEqual(result.validated_fallback_cut_count, 0)
        self.assertIn(
            result.bnu_connection_status,
            {
                "SELECTED_TAP_BNU_CUTS_DRIVE_MASTER_NOT_FULL_PARAMETRIC",
                "SELECTED_TAP_BNU_CUTS_DRIVE_MASTER_WITH_COMPLEMENT_FLOOR_NOT_FULL_PARAMETRIC",
            },
        )
        self.assertIn(
            result.dual_row_status,
            {
                "SELECTED_TAP_RAW_SYMBOLIC_MULTIPLIER_NODE_ROWS_NOT_FULL_KOCUK_LUO",
                "SELECTED_TAP_RAW_SYMBOLIC_MULTIPLIER_NODE_ROWS_WITH_COMPLEMENT_FLOOR_NOT_FULL_KOCUK_LUO",
            },
        )
        self.assertTrue(
            all(
                oracle.kocuk_callback_policy_status
                == "KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY"
                for oracle in result.oracles
            )
        )
        self.assertTrue(
            all(
                oracle.kocuk_cycle_family_scheduler_status
                == "KOCUK_DETECTED_ALL_SIMPLE_CYCLE_FAMILY_SCHEDULER"
                for oracle in result.oracles
            )
        )
        self.assertTrue(
            all(oracle.unsupported_kocuk_cycle_family_count == 0 for oracle in result.oracles)
        )
        self.assertEqual(result.status, "PARTIAL")
        self.assertEqual(
            result.theory_closure_status,
            "NOT_FULL_KOCUK_LUO_SYMBOLIC_CLOSURE",
        )

    def test_leaf_cglp_cut_can_export_finite_domain_parametric_rows(self):
        case = replace(RingACCase.sample(), tap_values=(-1, 0, 1))
        oracle = solve_ring_fixed_tap_spatial_bnb(
            case,
            0,
            max_nodes=4,
            gap_tolerance=1e-3,
        )

        cut = solve_leaf_cglp_cut(
            case=case,
            tap_values=case.tap_values,
            selected_tap=0,
            oracle=oracle,
            global_floor=0.0,
            parametric_all_tap_rows=True,
        )

        selected_idx = case.tap_values.index(0)
        nonselected_coefficients = tuple(
            value for idx, value in enumerate(cut.coefficients)
            if idx != selected_idx
        )
        self.assertEqual(
            cut.row_mode,
            "finite_domain_full_raw_symbolic_multiplier_node_rows",
        )
        self.assertEqual(
            cut.raw_symbolic_node_full_coefficient_row_count,
            cut.dual_row_count,
        )
        self.assertEqual(cut.raw_symbolic_node_selector_value_row_count, 0)
        self.assertGreaterEqual(
            cut.raw_symbolic_node_nonselected_coefficient_l1,
            0.0,
        )
        self.assertGreater(cut.raw_symbolic_node_raw_constant_l1, 0.0)
        self.assertEqual(
            cut.bnu_tap_domain_status,
            "FINITE_DOMAIN_ALL_TAPS_IN_BNU_CGLP_NOT_FULL_KOCUK_LUO",
        )
        self.assertEqual(cut.bnu_tap_count, len(case.tap_values))
        self.assertEqual(cut.bnu_covered_tap_count, len(case.tap_values))
        self.assertEqual(cut.bnu_missing_tap_count, 0)
        self.assertGreater(cut.cglp_certificate_count, 0)
        self.assertEqual(cut.cglp_certificate_count, cut.dual_row_count)
        self.assertLessEqual(cut.max_cglp_certificate_residual, 1e-7)
        self.assertEqual(cut.symbolic_row_count, cut.dual_row_count)
        self.assertEqual(cut.raw_symbolic_node_cut_count, cut.dual_row_count)
        self.assertLessEqual(cut.max_raw_symbolic_node_cut_value_gap, 1e-7)
        self.assertEqual(cut.raw_pst_constraint_dual_row_count, 3 * cut.dual_row_count)
        self.assertEqual(cut.raw_pst_parametric_row_count, 5 * cut.dual_row_count)
        self.assertEqual(
            cut.raw_pst_recourse_matrix_parametric_row_count,
            cut.raw_pst_parametric_row_count,
        )
        self.assertEqual(
            cut.raw_pst_recourse_matrix_cglp_row_count,
            cut.raw_pst_parametric_row_count,
        )
        self.assertEqual(cut.raw_pst_recourse_matrix_cglp_status, "PASS")
        self.assertGreater(cut.raw_pst_recourse_matrix_coefficient_l1, 0.0)
        self.assertLessEqual(
            cut.max_raw_pst_recourse_matrix_selected_residual,
            1e-12,
        )
        self.assertEqual(cut.raw_pst_multiplier_row_count, cut.raw_pst_parametric_row_count)
        self.assertGreater(cut.raw_pst_multiplier_active_row_count, 0)
        self.assertGreater(cut.raw_pst_multiplier_coefficient_l1, 0.0)
        self.assertEqual(
            cut.raw_pst_symbolic_master_row_count,
            cut.raw_pst_multiplier_active_row_count,
        )
        self.assertGreater(cut.raw_pst_symbolic_master_coefficient_l1, 0.0)
        self.assertLessEqual(cut.max_raw_pst_symbolic_master_row_residual, 1e-7)
        self.assertEqual(cut.raw_affine_multiplier_row_count, cut.raw_affine_recourse_row_count)
        self.assertGreater(cut.raw_affine_multiplier_active_row_count, 0)
        self.assertGreater(cut.raw_affine_multiplier_coefficient_l1, 0.0)
        self.assertGreater(cut.raw_affine_multiplier_constant_l1, 0.0)
        self.assertEqual(
            cut.raw_affine_symbolic_constant_row_count,
            cut.raw_affine_multiplier_active_row_count,
        )
        self.assertGreater(cut.raw_affine_symbolic_constant_l1, 0.0)
        self.assertLessEqual(cut.max_raw_affine_symbolic_constant_residual, 1e-7)
        self.assertEqual(
            cut.raw_conic_symbolic_support_row_count,
            cut.raw_conic_recourse_row_count,
        )
        self.assertGreater(cut.raw_conic_symbolic_support_coefficient_l1, 0.0)
        self.assertLessEqual(cut.max_raw_conic_symbolic_support_residual, 1e-7)
        self.assertEqual(
            cut.raw_symbolic_multiplier_replaced_affine_row_count,
            cut.raw_pst_symbolic_master_row_count,
        )
        self.assertEqual(
            cut.raw_symbolic_multiplier_piece_row_count,
            cut.raw_pst_symbolic_master_row_count
            + cut.raw_affine_symbolic_constant_row_count
            - cut.raw_symbolic_multiplier_replaced_affine_row_count
            + cut.raw_conic_symbolic_support_row_count,
        )
        self.assertEqual(
            cut.raw_symbolic_projection_status,
            "ALL_RAW_SYMBOLIC_ROWS_PROJECTED_OR_REPLACED_NOT_FULL_PARAMETRIC",
        )
        self.assertEqual(
            cut.raw_symbolic_projection_source_row_count,
            cut.raw_pst_symbolic_master_row_count
            + cut.raw_affine_symbolic_constant_row_count
            + cut.raw_conic_symbolic_support_row_count,
        )
        self.assertEqual(
            cut.raw_symbolic_projection_projected_row_count,
            cut.raw_symbolic_multiplier_piece_row_count,
        )
        self.assertEqual(
            cut.raw_symbolic_projection_replaced_row_count,
            cut.raw_symbolic_multiplier_replaced_affine_row_count,
        )
        self.assertEqual(cut.raw_symbolic_projection_unaccounted_row_count, 0)
        self.assertEqual(
            cut.raw_symbolic_projection_source_row_count,
            cut.raw_symbolic_projection_projected_row_count
            + cut.raw_symbolic_projection_replaced_row_count,
        )
        self.assertEqual(cut.raw_symbolic_multiplier_candidate_count, cut.dual_row_count)
        self.assertLessEqual(cut.max_raw_symbolic_multiplier_objective_gap, 1e-7)
        self.assertLessEqual(cut.max_raw_pst_parametric_row_residual, 1e-7)
        self.assertGreater(cut.max_raw_pst_constraint_dual_abs, 0.0)
        self.assertEqual(cut.raw_multiplier_row_ledger_status, "PASS")
        self.assertEqual(
            cut.raw_multiplier_row_ledger_covered_count,
            cut.raw_pst_parametric_row_count
            + cut.raw_affine_recourse_row_count
            + cut.raw_conic_recourse_row_count,
        )
        self.assertEqual(cut.raw_multiplier_row_ledger_uncovered_count, 0)
        self.assertEqual(
            cut.symbolic_row_status,
            "RAW_SYMBOLIC_MULTIPLIER_NODE_CUTS_ON_FIXED_TAP_REGIONS_NOT_FULL_KOCUK_LUO",
        )
        self.assertTrue(any(abs(value) > 1e-9 for value in nonselected_coefficients))
        self.assertGreater(cut.dual_row_count, 0)
        self.assertEqual(cut.dual_row_count, cut.dual_backed_leaf_count)
        self.assertLessEqual(cut.max_dual_row_gap, 1e-7)

    def test_selected_raw_symbolic_cut_without_complement_is_not_pst_matrix_integrated(self):
        case = replace(RingACCase.sample(), tap_values=(-1, 0, 1))
        oracle = solve_ring_fixed_tap_spatial_bnb(
            case,
            -1,
            max_nodes=4,
            gap_tolerance=1e-3,
        )

        cut = solve_leaf_cglp_cut(
            case=case,
            tap_values=case.tap_values,
            selected_tap=-1,
            oracle=oracle,
            global_floor=0.0,
            parametric_all_tap_rows=False,
            use_selected_tap_raw_symbolic_node_rows=True,
            use_selected_tap_complement_floor=False,
        )

        selected_idx = case.tap_values.index(-1)
        self.assertEqual(
            cut.row_mode,
            "selected_tap_raw_symbolic_multiplier_node_rows",
        )
        self.assertEqual(cut.cglp_certificate_count, cut.dual_row_count)
        self.assertLessEqual(cut.max_cglp_certificate_residual, 1e-7)
        self.assertEqual(
            cut.raw_pst_recourse_matrix_cglp_row_count,
            0,
        )
        self.assertEqual(
            cut.raw_pst_recourse_matrix_cglp_status,
            "NOT_CGLP_INTEGRATED",
        )
        self.assertGreater(cut.raw_pst_symbolic_master_coefficient_l1, 0.0)
        self.assertEqual(
            sum(
                abs(value)
                for idx, value in enumerate(cut.coefficients)
                if idx != selected_idx
            ),
            0.0,
        )

    def test_small_active_demo_closes_before_full_domain_with_probability_rows(self):
        case = ring_benders_module._active_ring_demo_case()
        result = solve_ring_benders_pst(
            case=case,
            max_iterations=3,
            max_nodes_per_tap=None,
            second_stage_oracle_min_solved_nodes=3,
            gap_tolerance=2.5e-4,
            use_selected_tap_raw_symbolic_node_rows=True,
            use_kocuk_callback_policy=True,
            scenario_count=2,
            scenario_load_multipliers=(0.999, 1.001),
            total_variation_radius=0.4,
            use_accumulated_selected_tap_bnu_regions=True,
            include_second_stage_branching_certificate=True,
            second_stage_branching_certificate_min_nodes=3,
        )

        self.assertTrue(result.benders_gap_closed)
        self.assertEqual(result.best_tap, -1)
        self.assertLess(len(set(result.evaluated_taps)), len(case.tap_values))
        self.assertEqual(result.evaluated_taps, (0, -1))
        self.assertEqual(result.integrated_benders_kocuk_luo_status, "PASS")
        self.assertEqual(
            result.active_ring_kocuk_luo_solver_backed_closure_status,
            "PASS",
        )
        self.assertTrue(
            any(
                cut.scenario_probabilities == (0.7, 0.3)
                for cut in result.cuts
            )
        )
        self.assertTrue(
            all(
                ring_benders_module._validate_cut(case, cut, 1e-7)
                for cut in result.cuts
            )
        )

    def test_report_marks_decomposition_progress_as_partial_not_closure(self):
        result = solve_ring_benders_pst(
            case=RingACCase.sample(),
            max_iterations=13,
            max_nodes_per_tap=4,
            gap_tolerance=1e-3,
            use_kocuk_callback_policy=True,
            use_selected_tap_raw_symbolic_node_rows=True,
        )
        text = render_ring_benders_report(result)

        self.assertIn("Status: PARTIAL", text)
        self.assertIn("architecture_status: `BENDERS_LOOP`", text)
        self.assertIn("benders_gap_closed:", text)
        self.assertIn("second_stage_oracle_status: `PASS`", text)
        self.assertIn("second_stage_oracle_solved_nodes:", text)
        self.assertIn("theory_closure_status: `NOT_FULL_KOCUK_LUO_SYMBOLIC_CLOSURE`", text)
        self.assertIn("kocuk_callback_policy", text)
        self.assertIn("not_full_luo_mehrotra_closure", text)
        self.assertIn("single_scenario_cglp_aggregation", text)
        self.assertIn("audited SOCP dual rows", text)
        self.assertIn("labeled PARTIAL rather than complete", text)
        self.assertIn("dual_leaves", text)
        self.assertIn("dual_row_gap", text)
        self.assertIn("cglp_cert_gap", text)
        self.assertIn("obbt_dual_improvement", text)
        self.assertIn("symbolic_rows", text)
        self.assertIn("raw_pst_rows", text)
        self.assertIn("raw_loss_rows", text)
        self.assertIn("raw_param_rows", text)
        self.assertIn("raw_loss_param_rows", text)
        self.assertIn("raw_pst_mult_rows", text)
        self.assertIn("raw_pst_mult_l1", text)
        self.assertIn("raw_pst_sym_rows", text)
        self.assertIn("raw_pst_sym_l1", text)
        self.assertIn("raw_pst_sym_resid", text)
        self.assertIn("raw_affine_mult_rows", text)
        self.assertIn("raw_affine_mult_l1", text)
        self.assertIn("raw_affine_mult_const_l1", text)
        self.assertIn("raw_affine_sym_rows", text)
        self.assertIn("raw_affine_sym_const_l1", text)
        self.assertIn("raw_affine_sym_resid", text)
        self.assertIn("raw_inventory_rows", text)
        self.assertIn("raw_unexported_rows", text)
        self.assertIn("raw_dual_obj_gap", text)
        self.assertIn("raw_affine_rows", text)
        self.assertIn("raw_conic_rows", text)
        self.assertIn("raw_conic_sym_rows", text)
        self.assertIn("raw_conic_sym_l1", text)
        self.assertIn("raw_conic_sym_resid", text)
        self.assertIn("raw_symbolic_piece_rows", text)
        self.assertIn("raw_symbolic_replaced_affine", text)
        self.assertIn("raw_symbolic_source_rows", text)
        self.assertIn("raw_symbolic_projected_rows", text)
        self.assertIn("raw_symbolic_unaccounted_rows", text)
        self.assertIn("raw_symbolic_projection_status", text)
        self.assertIn("raw_symbolic_node_cuts", text)
        self.assertIn("bnu_leaf_status", text)
        self.assertIn("bnu_tap_status", text)
        self.assertIn("bnu_covered_taps", text)
        self.assertIn("bnu_missing_taps", text)
        self.assertIn("bnu_leaves", text)
        self.assertIn("bnu_missing_leaves", text)
        self.assertIn("bnu_partition_status", text)
        self.assertIn("bnu_partition_gap", text)
        self.assertIn("SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC", text)
        self.assertIn("spatial leaf partition", text)
        self.assertIn("master-selected tap-set BNU modes", text)
        self.assertIn("multiplier node cuts feed the CGLP", text)
        self.assertIn("scenario-node CGLP multiplier-certificate", text)
        self.assertIn("raw_symbolic_candidates", text)
        self.assertIn("raw_symbolic_gap", text)
        self.assertIn("raw_symbolic_coverage", text)
        self.assertIn("FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC", text)
        self.assertIn("PST-parametric", text)
        self.assertIn("raw_recourse_unexported", text)
        self.assertIn("raw_affine_resid", text)
        self.assertIn("raw_conic_resid", text)
        self.assertIn("master_cut_rows", text)
        self.assertIn("master_active_cuts", text)
        self.assertIn("master_cut_viol", text)
        self.assertIn("final_master_cut_rows", text)
        self.assertIn("final_master_cut_viol", text)
        self.assertIn("final_master_selected_tap", text)
        self.assertIn("final_master_eta", text)
        self.assertIn("final_master_y", text)
        self.assertIn("cycle_mccormick_sep_loop", text)
        self.assertIn("cycle_sdp_sep_loop", text)
        self.assertIn("cycle_sdp_supported_cycle_family", text)
        self.assertIn("all_simple_cycles", text)
        self.assertIn("cycle_sdp_supported_cycle_lengths", text)
        self.assertIn("`3`", text)
        self.assertIn("cycle_ms_sep_loop", text)
        self.assertIn("three_cycle_callback_scheduler", text)
        self.assertIn("detected_three_cycles", text)
        self.assertIn("scheduled_three_cycles", text)
        self.assertIn("sdp_cycle_callback_scheduler", text)
        self.assertIn("detected_sdp_cycles", text)
        self.assertIn("scheduled_sdp_cycles", text)
        self.assertIn("kocuk_cycle_family_scheduler", text)
        self.assertIn("detected_kocuk_cycle_families", text)
        self.assertIn("scheduled_kocuk_cycle_families", text)
        self.assertIn("unsupported_kocuk_cycle_families", text)
        self.assertIn("supported_kocuk_cycle_family_lengths", text)
        self.assertIn("cycle_ms_sep_cuts", text)
        self.assertIn("cycle_sdp_sep_cuts", text)
        self.assertIn("cycle_sep_cuts", text)
        self.assertIn("dynamic_at_envelope_cut_loop", text)
        self.assertIn("separated_cuts", text)
        self.assertIn("loss epigraph", text)
        self.assertIn("All solver constraints audited", text)
        self.assertIn("raw multiplier dual objective reconstruction", text)
        self.assertIn("raw symbolic multiplier objective reconstruction audit", text)
        self.assertIn("raw PST symbolic master-row candidates", text)
        self.assertIn("non-SOC affine recourse rows", text)
        self.assertIn("raw affine multiplier contribution audit", text)
        self.assertIn("raw affine symbolic constant-row candidates", text)
        self.assertIn("SOC conic recourse rows", text)
        self.assertIn("raw conic symbolic support-row candidates", text)
        self.assertIn("leaf-level raw symbolic multiplier candidates", text)
        self.assertIn("certificate surface used by the", text)
        self.assertIn("perspective leaf-epigraph", text)
        self.assertIn("best_tap: `-1`", text)
        self.assertNotIn("closure complete", text.lower())


if __name__ == "__main__":
    unittest.main()
