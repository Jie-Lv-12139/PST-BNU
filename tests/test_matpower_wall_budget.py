import math
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from pst_decomp import matpower_kocuk as kocuk_module
from pst_decomp import matpower_luo as luo_module
from pst_decomp import matpower_obbt as obbt_module
from pst_decomp import matpower_spatial_bnb as spatial_module
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_kocuk import (
    build_matpower_root_bounds,
    solve_matpower_kocuk_root_cut_loop,
)
from pst_decomp.matpower_luo import MatpowerLuoOracle
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.matpower_obbt import solve_matpower_obbt_bounds
from pst_decomp.matpower_spatial_bnb import (
    solve_matpower_fixed_tap_root_certificate,
    solve_matpower_fixed_tap_spatial_bnb,
)
CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")


def build_case5_study() -> MatpowerPSTCase:
    return MatpowerPSTCase(
        network=load_pglib_case(CASE_PATH),
        pst_devices=(PSTDevice(5, (-3, -2, -1, 0, 1, 2, 3), 1.0),),
    )


class MatpowerWallBudgetTests(unittest.TestCase):
    def test_root_certificate_is_root_only_and_classifies_strict_statuses(self):
        study = build_case5_study()
        loop = SimpleNamespace(
            cycle_mccormick_cut_count=2,
            cycle_discretized_mccormick_cut_count=3,
            cycle_sdp_cut_count=4,
            cycle_sdp_solver_error_count=0,
            cycle_sdp_skipped_cycle_count=0,
            min_cycle_sdp_eigenvalue=0.0,
            time_limit_reached=False,
        )
        for solver_status, expected in (
            ("infeasible", "CERTIFIED_INFEASIBLE"),
            ("optimal", "RELAXATION_FEASIBLE"),
            ("solver_error", "UNPROVEN"),
        ):
            with self.subTest(solver_status=solver_status):
                node = SimpleNamespace(
                    solver_status=solver_status,
                    lower_bound=123.0,
                    edge_minor_cut_count=5,
                    angle_envelope_count=6,
                )
                solve = SimpleNamespace(node=node, loop=loop, obbt=None)
                with (
                    patch.object(
                        spatial_module,
                        "_solve_node",
                        return_value=solve,
                    ) as solve_node,
                    patch.object(
                        spatial_module,
                        "solve_fixed_tap_acopf",
                    ) as solve_ac,
                ):
                    result = solve_matpower_fixed_tap_root_certificate(
                        study,
                        (-2,),
                        max_wall_seconds=7.0,
                    )

                self.assertEqual(result.status, expected)
                self.assertEqual(result.tap_vector, (-2,))
                self.assertEqual(result.solver_status, solver_status)
                self.assertEqual(result.cycle_mccormick_cut_count, 2)
                self.assertEqual(result.edge_minor_cut_count, 5)
                self.assertEqual(
                    solve_node.call_args.kwargs["max_wall_seconds"],
                    7.0,
                )
                self.assertTrue(
                    solve_node.call_args.kwargs["use_cycle_mccormick"]
                )
                solve_ac.assert_not_called()

    def test_root_certificate_reports_final_root_time_limit(self):
        study = build_case5_study()
        node = SimpleNamespace(
            solver_status="user_limit",
            lower_bound=float("-inf"),
            edge_minor_cut_count=0,
            angle_envelope_count=0,
        )
        loop = SimpleNamespace(
            cycle_mccormick_cut_count=0,
            cycle_discretized_mccormick_cut_count=0,
            cycle_sdp_cut_count=0,
            cycle_sdp_solver_error_count=0,
            cycle_sdp_skipped_cycle_count=0,
            min_cycle_sdp_eigenvalue=math.inf,
            time_limit_reached=True,
        )
        with patch.object(
            spatial_module,
            "_solve_node",
            return_value=SimpleNamespace(node=node, loop=loop, obbt=None),
        ):
            result = solve_matpower_fixed_tap_root_certificate(
                study,
                (-2,),
                max_wall_seconds=1.0,
            )

        self.assertEqual(result.status, "TIME_LIMIT")
        self.assertTrue(result.time_limit_reached)

    def test_obbt_stops_after_solver_reports_its_time_limit(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        limited = SimpleNamespace(
            solver_status="user_limit",
            c_values=(),
            s_values=(),
        )
        with (
            patch.object(obbt_module.time, "perf_counter", return_value=0.0),
            patch.object(
                obbt_module,
                "solve_matpower_kocuk_node",
                return_value=limited,
            ) as solve_node,
        ):
            result = solve_matpower_obbt_bounds(
                study,
                (-2,),
                bounds,
                use_dual_improvement=False,
                max_wall_seconds=1.0,
            )

        self.assertEqual(solve_node.call_count, 1)
        self.assertTrue(result.time_limit_reached)
        self.assertEqual(result.status, "KOCUK_OBBT_TIME_LIMIT")
        self.assertEqual(result.problem_count, 1)

    def test_kocuk_cut_loop_does_not_start_root_solve_after_expiry(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        with (
            patch.object(
                kocuk_module.time,
                "perf_counter",
                side_effect=(0.0, 1.1, 1.2),
            ),
            patch.object(kocuk_module, "solve_matpower_kocuk_node") as solve_node,
        ):
            result = solve_matpower_kocuk_root_cut_loop(
                study,
                (-2,),
                bounds,
                max_wall_seconds=1.0,
            )

        solve_node.assert_not_called()
        self.assertEqual(result.solve_count, 0)
        self.assertEqual(result.node.solver_status, "wall_time_limit")
        self.assertTrue(result.time_limit_reached)

    def test_spatial_oracle_does_not_start_ac_after_root_exhausts_budget(self):
        study = build_case5_study()
        root = build_matpower_root_bounds(study)
        root_node = SimpleNamespace(
            lower_bound=float("-inf"),
            solver_status="user_limit",
            dual_available=False,
            dual_objective_value=float("-inf"),
            dual_objective_gap=float("inf"),
            constraint_inventory_count=0,
            missing_dual_constraint_count=0,
            edge_minor_cut_count=0,
            angle_envelope_count=0,
            max_angle_residual=float("inf"),
            angle_residuals=(),
        )
        root_solve = SimpleNamespace(
            node=root_node,
            loop=SimpleNamespace(
                cycle_mccormick_cut_count=0,
                cycle_discretized_mccormick_cut_count=0,
                cycle_sdp_cut_count=0,
                min_cycle_sdp_eigenvalue=math.inf,
                time_limit_reached=True,
            ),
            obbt=None,
        )
        with (
            patch.object(
                spatial_module.time,
                "perf_counter",
                side_effect=(0.0, 0.1, 1.1, 1.2, 1.3, 1.4),
            ),
            patch.object(spatial_module, "solve_fixed_tap_acopf") as solve_ac,
            patch.object(
                spatial_module,
                "_solve_node",
                return_value=root_solve,
            ) as solve_node,
        ):
            result = solve_matpower_fixed_tap_spatial_bnb(
                study,
                (-2,),
                root_bounds=root,
                max_wall_seconds=1.0,
            )

        self.assertEqual(solve_node.call_count, 1)
        solve_ac.assert_not_called()
        self.assertEqual(result.status, "TIME_LIMIT")
        self.assertEqual(result.solved_nodes, 1)
        self.assertEqual(result.leaves[0].node.solver_status, "user_limit")
        self.assertEqual(result.coverage.status, "PASS")

    def test_spatial_deadline_takes_precedence_over_postsolve_gap(self):
        study = build_case5_study()
        root = build_matpower_root_bounds(study)
        warm_start = spatial_module.MatpowerACOPFWarmStart(
            pg_mw=(1.0,),
            qg_mvar=(0.0,),
            vm=(1.0,),
            va_deg=(0.0,),
        )
        ac = SimpleNamespace(
            objective=100.0,
            max_power_balance_residual_mva=0.0,
            max_limit_violation=0.0,
        )
        node = SimpleNamespace(
            lower_bound=100.0,
            solver_status="optimal",
            dual_available=True,
            dual_objective_value=100.0,
            dual_objective_gap=0.0,
            constraint_inventory_count=1,
            missing_dual_constraint_count=0,
            edge_minor_cut_count=0,
            angle_envelope_count=0,
            max_angle_residual=0.0,
            angle_residuals=(),
        )
        solve = SimpleNamespace(
            node=node,
            loop=SimpleNamespace(
                cycle_mccormick_cut_count=0,
                cycle_discretized_mccormick_cut_count=0,
                cycle_sdp_cut_count=0,
                min_cycle_sdp_eigenvalue=math.inf,
                time_limit_reached=False,
            ),
            obbt=None,
        )
        with (
            patch.object(
                spatial_module.time,
                "perf_counter",
                side_effect=(0.0, 0.1, 0.2, 1.1, 1.2, 1.3),
            ),
            patch.object(
                spatial_module,
                "solve_fixed_tap_acopf",
                return_value=ac,
            ) as solve_ac,
            patch.object(spatial_module, "_solve_node", return_value=solve),
        ):
            result = solve_matpower_fixed_tap_spatial_bnb(
                study,
                (-2,),
                root_bounds=root,
                max_wall_seconds=1.0,
                ac_warm_start=warm_start,
            )

        self.assertIs(solve_ac.call_args.kwargs["warm_start"], warm_start)
        self.assertEqual(result.status, "TIME_LIMIT")
        self.assertTrue(result.time_limit_reached)
        self.assertEqual(result.coverage.status, "PASS")
        self.assertEqual(result.leaves[0].termination, "time_limit")

    def test_b3_oracle_does_not_start_ac_after_conic_phase_expires(self):
        study = build_case5_study()
        context = SimpleNamespace(
            name="nominal",
            load_multiplier=1.0,
            study=study,
            floor=0.0,
            perspective=None,
            pobbt=None,
        )
        node = SimpleNamespace(
            lower_bound=90.0,
            solver_status="user_limit",
            dual_available=False,
            dual_objective_value=float("-inf"),
            dual_objective_gap=float("inf"),
            constraint_inventory_count=0,
            missing_dual_constraint_count=0,
        )
        with (
            patch.object(
                luo_module.time,
                "perf_counter",
                side_effect=(0.0, 1.1, 1.1),
            ),
            patch.object(luo_module, "build_matpower_root_bounds", return_value={}),
            patch.object(luo_module, "solve_matpower_kocuk_node", return_value=node),
            patch.object(luo_module, "solve_fixed_tap_acopf") as solve_ac,
        ):
            oracle = luo_module._solve_oracle(
                context,
                (-2,),
                "B3",
                1,
                10.0,
                max_wall_seconds=1.0,
            )

        solve_ac.assert_not_called()
        self.assertTrue(math.isinf(oracle.upper_bound))
        self.assertEqual(oracle.raw_dual_row_count, 0)

    def test_luo_stops_partial_when_timed_oracle_has_no_dual_partition(self):
        study = build_case5_study()
        incomplete = MatpowerLuoOracle(
            scenario_name="load_0_1",
            load_multiplier=1.0,
            tap_vector=(0,),
            method="B4",
            lower_bound=float("-inf"),
            upper_bound=100.0,
            spatial_status="TIME_LIMIT",
            spatial_nodes=0,
            spatial_branch_count=0,
            leaf_count=0,
            coverage_status="PASS",
            raw_dual_row_count=0,
            missing_dual_row_count=0,
            max_dual_objective_gap=float("inf"),
            obbt_problem_count=0,
            cycle_cut_count=0,
            edge_minor_cut_count=0,
            angle_envelope_count=0,
            parametric_obbt_cut_count=0,
            ac_balance_residual=0.0,
            ac_limit_violation=0.0,
            leaf_nodes=(),
        )
        with (
            patch.object(luo_module, "_solve_oracle", return_value=incomplete),
            patch.object(
                luo_module,
                "_build_scenario_cglp_cut",
                side_effect=AssertionError("incomplete partition entered CGLP"),
            ),
        ):
            result = luo_module.solve_matpower_luo_decomposition(
                study,
                method="B4",
                max_iterations=1,
                max_wall_seconds=None,
                require_branching_certificate=False,
            )

        self.assertEqual(result.status, "PARTIAL")
        self.assertEqual(result.strict_luo_status, "PARTIAL")
        self.assertEqual(result.termination_reason, "oracle_incomplete")
        self.assertEqual(result.cglp_cut_count, 0)

    def test_luo_accepts_timed_oracle_when_retained_parent_dual_covers_partition(self):
        study = build_case5_study()
        retained_node = SimpleNamespace(
            solver_status="optimal",
            dual_available=True,
            dual_objective_value=1e-5,
            dual_objective_gap=0.0,
            constraint_inventory_count=1,
            missing_dual_constraint_count=0,
        )
        spatial = SimpleNamespace(
            lower_bound=0.0,
            upper_bound=0.0,
            status="TIME_LIMIT",
            solved_nodes=1,
            coverage=SimpleNamespace(status="PASS"),
            leaves=(SimpleNamespace(node=retained_node),),
            obbt_problem_count=1,
            cycle_cut_count=1,
            edge_minor_cut_count=1,
            angle_envelope_count=1,
            parametric_obbt_cut_count=0,
            obbt_solver_failure_count=0,
            traces=(),
            ac_result=SimpleNamespace(
                status="OPTIMAL",
                max_power_balance_residual_mva=0.0,
                max_limit_violation=0.0,
            ),
        )
        context = SimpleNamespace(
            name="load_0_1",
            load_multiplier=1.0,
            study=study,
            floor=0.0,
            perspective=None,
            pobbt=None,
        )
        with (
            patch.object(luo_module, "build_matpower_root_bounds", return_value={}),
            patch.object(
                luo_module,
                "solve_matpower_fixed_tap_spatial_bnb",
                return_value=spatial,
            ),
        ):
            retained_parent = luo_module._solve_oracle(
                context,
                (0,),
                "B4",
                1,
                10.0,
            )

        self.assertEqual(retained_parent.leaf_nodes, (retained_node,))
        self.assertEqual(retained_parent.raw_dual_row_count, 1)
        with patch.object(luo_module, "_solve_oracle", return_value=retained_parent):
            result = luo_module.solve_matpower_luo_decomposition(
                study,
                method="B4",
                relative_gap_tolerance=0.0,
                max_iterations=1,
                max_wall_seconds=None,
                require_branching_certificate=False,
            )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.strict_luo_status, "PASS")
        self.assertEqual(result.integrated_kocuk_luo_status, "PASS")
        self.assertEqual(result.relative_gap, 0.0)
        self.assertGreater(result.cglp_cut_count, 0)

    def test_complete_box_cover_cannot_hide_a_frontier_leaf_without_dual(self):
        study = build_case5_study()
        dual_node = SimpleNamespace(
            solver_status="optimal",
            dual_available=True,
            dual_objective_value=90.0,
            dual_objective_gap=0.0,
            constraint_inventory_count=1,
            missing_dual_constraint_count=0,
        )
        missing_dual_node = SimpleNamespace(
            solver_status="optimal",
            dual_available=True,
            dual_objective_value=90.0,
            dual_objective_gap=0.0,
            constraint_inventory_count=0,
            missing_dual_constraint_count=0,
        )
        spatial = SimpleNamespace(
            lower_bound=80.0,
            upper_bound=100.0,
            status="TIME_LIMIT",
            solved_nodes=2,
            coverage=SimpleNamespace(status="PASS"),
            leaves=(
                SimpleNamespace(node=dual_node),
                SimpleNamespace(node=missing_dual_node),
            ),
            obbt_problem_count=1,
            cycle_cut_count=1,
            edge_minor_cut_count=1,
            angle_envelope_count=1,
            parametric_obbt_cut_count=0,
            obbt_solver_failure_count=0,
            traces=(),
            ac_result=SimpleNamespace(
                status="OPTIMAL",
                max_power_balance_residual_mva=0.0,
                max_limit_violation=0.0,
            ),
        )
        context = SimpleNamespace(
            name="load_0_1",
            load_multiplier=1.0,
            study=study,
            floor=0.0,
            perspective=None,
            pobbt=None,
        )
        with (
            patch.object(luo_module, "build_matpower_root_bounds", return_value={}),
            patch.object(
                luo_module,
                "solve_matpower_fixed_tap_spatial_bnb",
                return_value=spatial,
            ),
        ):
            oracle = luo_module._solve_oracle(
                context,
                (0,),
                "B4",
                3,
                10.0,
            )

        self.assertEqual(oracle.frontier_leaf_count, 2)
        self.assertEqual(oracle.leaf_count, 1)
        self.assertEqual(oracle.certified_infeasible_leaf_count, 0)
        self.assertEqual(oracle.missing_dual_leaf_count, 1)
        self.assertFalse(luo_module._oracle_supports_cglp(oracle))
        with (
            patch.object(luo_module, "_solve_oracle", return_value=oracle),
            patch.object(
                luo_module,
                "_build_scenario_cglp_cut",
                side_effect=AssertionError("missing frontier dual entered CGLP"),
            ),
        ):
            result = luo_module.solve_matpower_luo_decomposition(
                study,
                method="B4",
                max_iterations=1,
                max_wall_seconds=None,
                require_branching_certificate=False,
            )

        self.assertEqual(result.status, "PARTIAL")
        self.assertEqual(result.termination_reason, "oracle_incomplete")
        self.assertEqual(result.cglp_cut_count, 0)

    def test_incomplete_branching_certificate_never_enters_cglp(self):
        study = build_case5_study()
        objective = 100.0
        main_oracle = MatpowerLuoOracle(
            scenario_name="load_0_1",
            load_multiplier=1.0,
            tap_vector=(0,),
            method="B4",
            lower_bound=objective,
            upper_bound=objective,
            spatial_status="PASS",
            spatial_nodes=1,
            spatial_branch_count=0,
            leaf_count=1,
            coverage_status="PASS",
            raw_dual_row_count=1,
            missing_dual_row_count=0,
            max_dual_objective_gap=0.0,
            obbt_problem_count=1,
            cycle_cut_count=1,
            edge_minor_cut_count=1,
            angle_envelope_count=1,
            parametric_obbt_cut_count=0,
            ac_balance_residual=0.0,
            ac_limit_violation=0.0,
            leaf_nodes=(
                SimpleNamespace(
                    dual_objective_value=objective,
                    dual_objective_gap=0.0,
                ),
            ),
            frontier_leaf_count=1,
            certified_infeasible_leaf_count=0,
            missing_dual_leaf_count=0,
        )
        certificate_oracle = replace(
            main_oracle,
            spatial_status="TIME_LIMIT",
            spatial_nodes=0,
            leaf_count=0,
            raw_dual_row_count=0,
            max_dual_objective_gap=float("inf"),
            leaf_nodes=(),
            frontier_leaf_count=0,
        )
        with (
            patch.object(luo_module, "_solve_oracle", return_value=main_oracle),
            patch.object(
                luo_module,
                "_solve_branching_certificate_oracle",
                return_value=certificate_oracle,
            ),
            patch.object(
                luo_module,
                "_build_scenario_cglp_cut",
                wraps=luo_module._build_scenario_cglp_cut,
            ) as build_cglp,
        ):
            result = luo_module.solve_matpower_luo_decomposition(
                study,
                method="B4",
                relative_gap_tolerance=0.0,
                max_iterations=1,
                max_wall_seconds=None,
            )

        self.assertEqual(result.status, "PARTIAL")
        self.assertEqual(result.branching_certificate_status, "PARTIAL")
        self.assertEqual(result.certificate_cglp_cut_count, 0)
        self.assertEqual(build_cglp.call_count, 1)


if __name__ == "__main__":
    unittest.main()
