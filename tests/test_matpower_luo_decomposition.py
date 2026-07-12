import math
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from pst_decomp.matpower_acopf import solve_fixed_tap_acopf
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_luo import (
    MatpowerMasterCut,
    MatpowerMasterSolution,
    solve_factorized_master,
    solve_matpower_luo_decomposition,
)
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")


def build_case5_study(taps=(-2, 0, 2)) -> MatpowerPSTCase:
    return MatpowerPSTCase(
        network=load_pglib_case(CASE_PATH),
        pst_devices=(PSTDevice(5, tuple(taps), 1.0),),
    )


def build_two_pst_case5_study() -> MatpowerPSTCase:
    return MatpowerPSTCase(
        network=load_pglib_case(CASE_PATH),
        pst_devices=(
            PSTDevice(5, (-1, 0, 1), 1.0),
            PSTDevice(2, (-1, 0, 1), 1.0),
        ),
    )


def make_master_cut(
    coefficients,
    constant,
    *,
    source="test_cut",
) -> MatpowerMasterCut:
    return MatpowerMasterCut(
        coefficients=tuple(coefficients),
        constant=float(constant),
        source=source,
        selected_tap_vector=None,
        scenario_names=("test",),
        probabilities=(1.0,),
        cglp_certificate_count=0,
        max_cglp_certificate_residual=0.0,
        raw_dual_row_count=0,
        missing_dual_row_count=0,
    )


def scaled_study(study: MatpowerPSTCase, multiplier: float) -> MatpowerPSTCase:
    return replace(
        study,
        network=replace(
            study.network,
            buses=tuple(
                replace(
                    bus,
                    pd_mw=bus.pd_mw * multiplier,
                    qd_mvar=bus.qd_mvar * multiplier,
                )
                for bus in study.network.buses
            ),
        ),
    )


class MatpowerLuoDecompositionTests(unittest.TestCase):
    def test_factorized_master_uses_product_blocks_and_additive_tie_break(self):
        study = build_two_pst_case5_study()
        layout = study.selector_layout
        unique_cut = make_master_cut((0.0, 4.0, 7.0, 6.0, 3.0, 0.0), 10.0)
        support_cut = make_master_cut((1.0, 0.0, 0.0, 0.0, 0.0, 1.0), 8.0)

        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("factorized master materialized tap vectors"),
        ):
            solution = solve_factorized_master(
                study,
                (unique_cut, support_cut),
                global_floor=-100.0,
            )
            tie_solution = solve_factorized_master(
                study,
                (make_master_cut((0.0,) * layout.width, 4.0),),
                global_floor=-100.0,
            )

        self.assertEqual(layout.width, 6)
        self.assertEqual(solution.selected_tap_vector, (-1, 1))
        self.assertEqual(solution.y, layout.encode((-1, 1)))
        self.assertTrue(
            all(sum(solution.y[layout.block_slice(index)]) == 1 for index in range(2))
        )
        self.assertTrue(
            all(
                solution.eta >= cut.value(solution.y)
                for cut in (unique_cut, support_cut)
            )
        )
        self.assertEqual(tie_solution.selected_tap_vector, (0, 0))

    def test_two_pst_b3_loop_never_materializes_cartesian_taps(self):
        study = build_two_pst_case5_study()
        layout = study.selector_layout
        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("Luo active path materialized tap vectors"),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B3",
                relative_gap_tolerance=1e-3,
                max_iterations=2,
            )

        self.assertEqual(result.selector_encoding, "factorized_per_pst_one_hot")
        self.assertEqual(result.selector_binary_count, 6)
        self.assertEqual(result.cartesian_tap_vector_count, 9)
        self.assertFalse(result.active_path_materialized_tap_vectors)
        self.assertFalse(result.active_path_uses_exhaustive_truth)
        self.assertTrue(all(len(cut.coefficients) == 6 for cut in result.cuts))
        self.assertTrue(
            all(
                sum(result.final_master.y[layout.block_slice(index)]) == 1
                for index in range(len(layout.block_sizes))
            )
        )
        self.assertTrue(
            all(
                study.validate_tap_vector(tap) == tap
                for tap in result.evaluated_tap_vectors
            )
        )
        self.assertIn(
            result.termination_reason,
            {
                "gap_tolerance",
                "iteration_limit",
                "wall_time_limit",
                "repeated_master_point_no_progress",
            },
        )

    def test_two_pst_b5_routes_factorized_perspective_and_pobbt_into_master(self):
        study = build_two_pst_case5_study()
        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("factorized B5 path materialized tap vectors"),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B5",
                max_iterations=1,
                max_spatial_nodes=1,
                parametric_obbt_variable_names=("cij_5",),
            )

        self.assertEqual(result.selector_binary_count, 6)
        self.assertEqual(result.perspective_local_copy_count, 24)
        self.assertEqual(result.perspective_anchor_count, 7)
        self.assertEqual(result.perspective_master_cut_count, 7)
        self.assertGreater(result.parametric_obbt_cut_count, 0)
        self.assertTrue(result.oracles)
        self.assertTrue(
            all(oracle.parametric_obbt_cut_count > 0 for oracle in result.oracles)
        )
        self.assertTrue(all(len(cut.coefficients) == 6 for cut in result.cuts))

    def test_iteration_and_wall_limits_require_positive_finite_values(self):
        study = build_case5_study()
        for invalid in (0, -1, 1.5, True):
            with self.subTest(max_iterations=invalid):
                with self.assertRaises(ValueError):
                    solve_matpower_luo_decomposition(study, max_iterations=invalid)
        for invalid in (0.0, -1.0, math.inf, math.nan, True):
            with self.subTest(max_wall_seconds=invalid):
                with self.assertRaises(ValueError):
                    solve_matpower_luo_decomposition(study, max_wall_seconds=invalid)

    def test_repeated_master_point_without_lb_progress_stalls_before_second_oracle(self):
        study = build_case5_study(taps=(-1, 0, 1))
        fixed_master = MatpowerMasterSolution(
            status="optimal",
            selected_tap_vector=(0,),
            y=study.selector_layout.encode((0,)),
            eta=0.0,
            lower_bound=0.0,
            active_cut_count=0,
            max_cut_violation=0.0,
        )
        with patch(
            "pst_decomp.matpower_luo.solve_factorized_master",
            return_value=fixed_master,
        ) as master_solver:
            result = solve_matpower_luo_decomposition(
                study,
                method="B3",
                relative_gap_tolerance=0.0,
            )

        self.assertEqual(result.termination_reason, "repeated_master_point_no_progress")
        self.assertEqual(result.repeated_master_point_count, 1)
        self.assertEqual(result.master_iteration_count, 1)
        self.assertEqual(len(result.oracles), 1)
        self.assertEqual(result.status, "PARTIAL")
        self.assertGreaterEqual(master_solver.call_count, 2)

    def test_b3_master_plain_socp_recourse_and_tv_aggregation_form_closed_loop(self):
        study = build_case5_study()
        scenario_multipliers = (0.98, 1.02)
        result = solve_matpower_luo_decomposition(
            study,
            method="B3",
            scenario_load_multipliers=scenario_multipliers,
            nominal_probabilities=(0.5, 0.5),
            total_variation_radius=0.2,
            relative_gap_tolerance=1e-3,
            max_iterations=6,
        )
        truth = min(
            (
                max(
                    solve_fixed_tap_acopf(
                        scaled_study(study, multiplier),
                        tap,
                        time_limit_seconds=60.0,
                    ).objective
                    for multiplier in scenario_multipliers
                ),
                tap,
            )
            for tap in study.tap_vectors()
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.strict_luo_status, "PASS")
        self.assertEqual(result.best_tap_vector, truth[1])
        self.assertEqual(result.oracle_policy, "master_selected_tap_only")
        self.assertFalse(result.active_path_uses_exhaustive_truth)
        self.assertGreater(result.master_iteration_count, 0)
        self.assertGreater(result.cglp_cut_count, 0)
        self.assertGreater(result.raw_dual_row_count, 0)
        self.assertEqual(result.missing_dual_row_count, 0)
        self.assertLessEqual(result.max_cglp_certificate_residual, 1e-7)
        self.assertEqual(result.scenario_count, 2)
        self.assertAlmostEqual(sum(result.final_worst_case_probabilities), 1.0)
        self.assertTrue(all(oracle.spatial_nodes == 1 for oracle in result.oracles))

    def test_b4_integrates_kocuk_spatial_branch_and_cut_without_pobbt(self):
        result = solve_matpower_luo_decomposition(
            build_case5_study(),
            method="B4",
            relative_gap_tolerance=1e-6,
            max_iterations=5,
            max_spatial_nodes=31,
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.strict_luo_status, "PASS")
        self.assertEqual(result.integrated_kocuk_luo_status, "PASS")
        self.assertEqual(result.best_tap_vector, (-2,))
        self.assertEqual(result.parametric_obbt_cut_count, 0)
        self.assertGreater(result.spatial_node_count, 0)
        self.assertGreater(result.cycle_cut_count, 0)
        self.assertGreater(result.obbt_problem_count, 0)
        self.assertTrue(all(oracle.coverage_status == "PASS" for oracle in result.oracles))
        self.assertEqual(result.branching_certificate_status, "PASS")
        self.assertGreaterEqual(result.branching_certificate_solved_nodes, 3)
        self.assertTrue(
            any(
                oracle.spatial_status == "PASS" and oracle.spatial_nodes >= 3
                for oracle in result.oracles
            )
        )

    def test_full_method_routes_perspective_pobbt_rows_through_kocuk_and_master(self):
        result = solve_matpower_luo_decomposition(
            build_case5_study(),
            method="M",
            relative_gap_tolerance=1e-6,
            max_iterations=5,
            max_spatial_nodes=31,
            perspective_core_weight=0.9,
            parametric_obbt_variable_names=("cij_5", "sij_5"),
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.strict_luo_status, "PASS")
        self.assertEqual(result.integrated_kocuk_luo_status, "PASS")
        self.assertEqual(result.best_tap_vector, (-2,))
        self.assertGreater(result.perspective_master_cut_count, 0)
        self.assertGreater(result.parametric_obbt_cut_count, 0)
        self.assertTrue(
            all(
                oracle.parametric_obbt_cut_count > 0
                for oracle in result.oracles
            )
        )
        self.assertEqual(result.branching_certificate_status, "PASS")
        self.assertGreaterEqual(result.branching_certificate_solved_nodes, 3)
        self.assertLessEqual(result.relative_gap, 1e-6)

    def test_b5_keeps_pobbt_but_forbids_spatial_children(self):
        result = solve_matpower_luo_decomposition(
            build_case5_study(),
            method="B5",
            relative_gap_tolerance=1e-6,
            max_iterations=5,
            max_spatial_nodes=7,
            parametric_obbt_variable_names=("cij_5", "sij_5"),
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.integrated_kocuk_luo_status, "PASS")
        self.assertGreater(result.perspective_master_cut_count, 0)
        self.assertGreater(result.parametric_obbt_cut_count, 0)
        self.assertEqual(result.branching_certificate_status, "NOT_APPLICABLE")
        self.assertEqual(result.branching_oracle_count, 0)
        self.assertGreater(result.root_only_oracle_count, 0)
        self.assertTrue(all(oracle.spatial_nodes == 1 for oracle in result.oracles))
        self.assertTrue(all(oracle.spatial_branch_count == 0 for oracle in result.oracles))

    def test_m_main_loop_is_not_overridden_to_root_only_on_first_visit(self):
        result = solve_matpower_luo_decomposition(
            build_case5_study(),
            method="M",
            relative_gap_tolerance=1e-6,
            max_iterations=5,
            max_spatial_nodes=7,
            parametric_obbt_variable_names=("cij_5", "sij_5"),
            require_branching_certificate=False,
        )

        self.assertEqual(result.branching_certificate_status, "NOT_APPLICABLE")
        self.assertEqual(result.certificate_spatial_nodes, 0)
        self.assertEqual(result.certificate_cglp_cut_count, 0)
        self.assertGreaterEqual(
            result.main_loop_spatial_nodes,
            result.master_iteration_count,
        )
        self.assertEqual(
            result.root_only_oracle_count + result.branching_oracle_count,
            len(result.oracles),
        )
        self.assertGreater(result.branching_oracle_count, 0)


if __name__ == "__main__":
    unittest.main()
