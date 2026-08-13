import math
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from cvxpy.error import SolverError

from pst_decomp.matpower_acopf import solve_fixed_tap_acopf
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_kocuk import (
    build_matpower_root_bounds,
    solve_matpower_kocuk_node,
    solve_matpower_kocuk_root_cut_loop,
)
from pst_decomp.matpower_cycle import build_matpower_cycle_topology
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.matpower_obbt import (
    MatpowerOBBTBoundResult,
    MatpowerOBBTResult,
    solve_matpower_obbt_bounds,
)
from pst_decomp.parametric_obbt import ParametricOBBTCut
from pst_decomp import matpower_obbt as matpower_obbt_module
from pst_decomp import matpower_kocuk as matpower_kocuk_module
from pst_decomp import matpower_perspective as matpower_perspective_module
from pst_decomp import matpower_spatial_bnb as matpower_spatial_bnb_module
from pst_decomp.matpower_perspective import (
    build_matpower_perspective_obbt_pool,
    build_matpower_perspective_root_floor,
    solve_matpower_perspective_obbt_cut,
)
from pst_decomp.matpower_socp import solve_fixed_tap_socp_relaxation
from pst_decomp.matpower_perspective_solver import PerspectiveSolverFailure
from pst_decomp.matpower_spatial_bnb import solve_matpower_fixed_tap_spatial_bnb
from pst_decomp.ring_cycle_topology import select_ring_cycles


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")
CASE14_PATH = Path("data/pglib/v23.07/pglib_opf_case14_ieee.m")


def build_case5_study() -> MatpowerPSTCase:
    return MatpowerPSTCase(
        network=load_pglib_case(CASE_PATH),
        pst_devices=(PSTDevice(5, (-3, -2, -1, 0, 1, 2, 3), 1.0),),
    )


def build_two_pst_case5_study() -> MatpowerPSTCase:
    return MatpowerPSTCase(
        network=load_pglib_case(CASE_PATH),
        pst_devices=(
            PSTDevice(5, (-1, 0, 1), 1.0),
            PSTDevice(2, (-1, 0, 1), 1.0),
        ),
    )


class MatpowerKocukNodeTests(unittest.TestCase):
    def test_spatial_node_reserves_most_wall_budget_for_cut_and_branch(self):
        self.assertEqual(matpower_spatial_bnb_module._obbt_budget(100.0), 25.0)
        self.assertIsNone(matpower_spatial_bnb_module._obbt_budget(None))

    def test_kocuk_node_threads_finite_solver_time_limit(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        sentinel = object()
        with (
            patch.object(
                matpower_kocuk_module.cp.Problem,
                "solve",
                return_value=None,
            ) as solve,
            patch.object(
                matpower_kocuk_module,
                "_build_result",
                return_value=sentinel,
            ),
        ):
            result = solve_matpower_kocuk_node(
                study,
                (-2,),
                bounds,
                time_limit_seconds=2.5,
            )

        self.assertIs(result, sentinel)
        self.assertEqual(solve.call_args.kwargs["time_limit"], 2.5)
        for invalid in (True, 0.0, -1.0, math.inf, math.nan):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "time limit"):
                    solve_matpower_kocuk_node(
                        study,
                        (-2,),
                        bounds,
                        time_limit_seconds=invalid,
                    )

    def test_kocuk_node_rebuilds_with_equilibration_after_solver_error(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        sentinel = object()
        with (
            patch.object(
                matpower_kocuk_module.cp.Problem,
                "solve",
                side_effect=(SolverError("default failed"), None),
            ) as solve,
            patch.object(
                matpower_kocuk_module,
                "_build_result",
                return_value=sentinel,
            ) as build_result,
        ):
            result = solve_matpower_kocuk_node(study, (-2,), bounds)

        self.assertIs(result, sentinel)
        self.assertEqual(solve.call_count, 2)
        self.assertNotIn(
            "equilibrate_max_iter",
            solve.call_args_list[0].kwargs,
        )
        self.assertEqual(
            solve.call_args_list[1].kwargs["equilibrate_max_iter"],
            20,
        )
        self.assertEqual(
            build_result.call_args.kwargs["numerical_profile"],
            "balanced_equilibration",
        )
        self.assertEqual(
            build_result.call_args.kwargs["solver_attempt_count"],
            2,
        )

    def test_kocuk_node_exhausted_recovery_returns_no_certificate(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        with patch.object(
            matpower_kocuk_module.cp.Problem,
            "solve",
            side_effect=SolverError("all profiles failed"),
        ) as solve:
            result = solve_matpower_kocuk_node(study, (-2,), bounds)

        self.assertEqual(solve.call_count, 3)
        self.assertEqual(result.solver_status, "solver_error")
        self.assertEqual(result.numerical_profile, "wide_equilibration")
        self.assertEqual(result.solver_attempt_count, 3)
        self.assertFalse(result.solver_recovered)
        self.assertFalse(result.dual_available)
        self.assertEqual(result.lower_bound, float("-inf"))

    def test_kocuk_node_exposes_active_flow_thermal_variant(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)

        active = solve_matpower_kocuk_node(
            study,
            (0,),
            bounds,
            thermal_limit_model="active_power",
        )
        self.assertIn(active.solver_status, {"optimal", "optimal_inaccurate"})
        with self.assertRaisesRegex(ValueError, "thermal limit model"):
            solve_matpower_kocuk_node(
                study,
                (0,),
                bounds,
                thermal_limit_model="unspecified",
            )

    def test_obbt_stops_between_targets_at_wall_deadline(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        node = SimpleNamespace(
            solver_status="optimal",
            c_values=tuple(0.0 for _ in study.network.branches),
            s_values=tuple(0.0 for _ in study.network.branches),
        )
        with (
            patch.object(
                matpower_obbt_module.time,
                "perf_counter",
                side_effect=(0.0, 0.25, 1.1),
            ),
            patch.object(
                matpower_obbt_module,
                "solve_matpower_kocuk_node",
                return_value=node,
            ) as solve_node,
        ):
            result = solve_matpower_obbt_bounds(
                study,
                (-2,),
                bounds,
                use_dual_improvement=False,
                max_wall_seconds=1.0,
            )

        self.assertEqual(result.status, "KOCUK_OBBT_TIME_LIMIT")
        self.assertTrue(result.time_limit_reached)
        self.assertEqual(result.problem_count, 1)
        self.assertAlmostEqual(
            solve_node.call_args.kwargs["time_limit_seconds"],
            0.75,
        )

    def test_obbt_can_restrict_targets_to_local_branch_neighborhood(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        node = SimpleNamespace(
            solver_status="optimal",
            c_values=tuple(0.0 for _ in study.network.branches),
            s_values=tuple(0.0 for _ in study.network.branches),
        )
        with patch.object(
            matpower_obbt_module,
            "solve_matpower_kocuk_node",
            return_value=node,
        ) as solve_node:
            result = solve_matpower_obbt_bounds(
                study,
                (-2,),
                bounds,
                branch_indices=(0, 2),
                use_dual_improvement=False,
            )

        self.assertEqual(result.problem_count, 8)
        self.assertEqual(
            {
                call.kwargs["objective_variable"][1]
                for call in solve_node.call_args_list
            },
            {0, 2},
        )

    def test_native_gurobi_obbt_reuses_one_model_without_cvxpy_solves(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        clarabel = solve_matpower_obbt_bounds(
            study,
            (-2,),
            bounds,
            branch_indices=(0, 2),
            use_dual_improvement=False,
        )

        with patch.object(
            matpower_obbt_module,
            "solve_matpower_kocuk_node",
            side_effect=AssertionError("native OBBT used the CVXPY fallback"),
        ):
            native = solve_matpower_obbt_bounds(
                study,
                (-2,),
                bounds,
                branch_indices=(0, 2),
                use_dual_improvement=False,
                solver_name="GUROBI_NATIVE",
            )

        self.assertEqual(native.solver_name, "GUROBI_NATIVE")
        self.assertEqual(native.model_build_count, 1)
        self.assertEqual(native.native_reoptimization_count, 8)
        self.assertEqual(native.problem_count, 8)
        self.assertEqual(native.solver_failure_count, 0)
        self.assertFalse(native.time_limit_reached)
        for branch_index in (0, 2):
            for variable_name in ("cij", "sij"):
                key = f"{variable_name}_{branch_index}"
                native_lower, native_upper = native.bounds[key]
                clarabel_lower, clarabel_upper = clarabel.bounds[key]
                self.assertAlmostEqual(
                    native_lower,
                    clarabel_lower,
                    delta=1e-5,
                )
                self.assertAlmostEqual(
                    native_upper,
                    clarabel_upper,
                    delta=1e-5,
                )
                self.assertGreaterEqual(native_lower, bounds[key][0] - 1e-12)
                self.assertLessEqual(native_upper, bounds[key][1] + 1e-12)

    def test_native_gurobi_obbt_embeds_parametric_bound_rows(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        selector_width = study.selector_layout.width
        imposed_lower = bounds["cij_0"][0] + 0.2
        cut = ParametricOBBTCut(
            sense="lower",
            variable_name="cij_0",
            variable_index=0,
            bound_coefficients=(0.0,) * selector_width,
            bound_constant=imposed_lower,
            r_coefficients=(0.0,) * selector_width,
            q_coefficients=(),
            rhs=0.0,
            dual=(),
            source_dual_status="test_fixture",
        )

        result = solve_matpower_obbt_bounds(
            study,
            (-2,),
            bounds,
            branch_indices=(0,),
            parametric_obbt_cuts=(cut,),
            use_dual_improvement=False,
            solver_name="GUROBI_NATIVE",
        )

        self.assertEqual(result.solver_name, "GUROBI_NATIVE")
        self.assertEqual(result.model_build_count, 1)
        self.assertEqual(result.native_reoptimization_count, 4)
        self.assertGreaterEqual(
            result.bounds["cij_0"][0],
            imposed_lower - 1e-5,
        )

    def test_kocuk_cut_loop_stops_before_next_round_at_wall_deadline(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        node = SimpleNamespace(
            solver_status="optimal",
            c_values=(1.0,),
            s_values=(0.0,),
            v_sq=(1.0,),
        )
        with (
            patch.object(
                matpower_kocuk_module.time,
                "perf_counter",
                side_effect=(0.0, 0.25, 1.1),
            ),
            patch.object(
                matpower_kocuk_module,
                "solve_matpower_kocuk_node",
                return_value=node,
            ) as solve_node,
        ):
            result = solve_matpower_kocuk_root_cut_loop(
                study,
                (-2,),
                bounds,
                max_cut_rounds=3,
                max_wall_seconds=1.0,
            )

        self.assertTrue(result.time_limit_reached)
        self.assertEqual(result.solve_count, 1)
        self.assertAlmostEqual(
            solve_node.call_args.kwargs["time_limit_seconds"],
            0.75,
        )

    def test_kocuk_cut_loop_keeps_last_certified_node_when_resolve_times_out(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        solved = SimpleNamespace(
            solver_status="optimal",
            c_values=tuple(1.0 for _ in study.network.branches),
            s_values=tuple(0.0 for _ in study.network.branches),
            v_sq=tuple(1.0 for _ in study.network.buses),
        )
        limited = SimpleNamespace(
            solver_status="user_limit",
            c_values=(),
            s_values=(),
            v_sq=(),
        )
        separated = SimpleNamespace(violation=1.0)
        with (
            patch.object(
                matpower_kocuk_module,
                "solve_matpower_kocuk_node",
                side_effect=(solved, limited),
            ),
            patch.object(
                matpower_kocuk_module,
                "separate_ring_cycle_mccormick_cuts",
                return_value=(separated,),
            ),
            patch.object(
                matpower_kocuk_module,
                "separate_ring_cycle_discretized_mccormick_cuts",
                return_value=(),
            ),
            patch.object(
                matpower_kocuk_module,
                "separate_ring_cycle_sdp_cuts",
                return_value=(),
            ),
        ):
            result = solve_matpower_kocuk_root_cut_loop(
                study,
                (-2,),
                bounds,
                max_cut_rounds=1,
                max_wall_seconds=1.0,
            )

        self.assertIs(result.node, solved)
        self.assertEqual(result.solve_count, 2)
        self.assertEqual(result.cycle_mccormick_cut_count, 0)
        self.assertTrue(result.time_limit_reached)

    def test_kocuk_cut_loop_records_recovered_and_exhausted_solves(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        recovered = SimpleNamespace(
            solver_status="optimal",
            c_values=tuple(1.0 for _ in study.network.branches),
            s_values=tuple(0.0 for _ in study.network.branches),
            v_sq=tuple(1.0 for _ in study.network.buses),
            solver_attempt_count=2,
            solver_recovered=True,
        )
        exhausted = SimpleNamespace(
            solver_status="solver_error",
            c_values=(),
            s_values=(),
            v_sq=(),
            solver_attempt_count=3,
            solver_recovered=False,
        )
        separated = SimpleNamespace(violation=1.0)
        with (
            patch.object(
                matpower_kocuk_module,
                "solve_matpower_kocuk_node",
                side_effect=(recovered, exhausted),
            ),
            patch.object(
                matpower_kocuk_module,
                "separate_ring_cycle_mccormick_cuts",
                return_value=(separated,),
            ),
            patch.object(
                matpower_kocuk_module,
                "separate_ring_cycle_discretized_mccormick_cuts",
                return_value=(),
            ),
            patch.object(
                matpower_kocuk_module,
                "separate_ring_cycle_sdp_cuts",
                return_value=(),
            ),
        ):
            result = solve_matpower_kocuk_root_cut_loop(
                study,
                (-2,),
                bounds,
                max_cut_rounds=1,
            )

        self.assertIs(result.node, recovered)
        self.assertEqual(result.solve_count, 2)
        self.assertEqual(result.solver_attempt_count, 5)
        self.assertEqual(result.solver_recovered_solve_count, 1)
        self.assertEqual(result.solver_exhausted_recovery_count, 1)

    def test_kocuk_child_cut_loop_starts_from_inherited_parent_cuts(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        solved = SimpleNamespace(
            solver_status="optimal",
            c_values=tuple(1.0 for _ in study.network.branches),
            s_values=tuple(0.0 for _ in study.network.branches),
            v_sq=tuple(1.0 for _ in study.network.buses),
        )
        parent_m = SimpleNamespace(violation=0.0)
        parent_md = SimpleNamespace(violation=0.0)
        parent_s = SimpleNamespace(violation=0.0, psd_min_eigenvalue=1e-8)
        with (
            patch.object(
                matpower_kocuk_module,
                "solve_matpower_kocuk_node",
                return_value=solved,
            ) as solve_node,
            patch.object(
                matpower_kocuk_module,
                "separate_ring_cycle_mccormick_cuts",
                return_value=(),
            ),
            patch.object(
                matpower_kocuk_module,
                "separate_ring_cycle_discretized_mccormick_cuts",
                return_value=(),
            ),
            patch.object(
                matpower_kocuk_module,
                "separate_ring_cycle_sdp_cuts",
                return_value=(),
            ),
        ):
            result = solve_matpower_kocuk_root_cut_loop(
                study,
                (-2,),
                bounds,
                max_cut_rounds=1,
                initial_cycle_mccormick_cuts=(parent_m,),
                initial_cycle_discretized_mccormick_cuts=(parent_md,),
                initial_cycle_sdp_cuts=(parent_s,),
            )

        self.assertEqual(
            solve_node.call_args.kwargs["cycle_mccormick_cuts"],
            (parent_m, parent_md),
        )
        self.assertEqual(
            solve_node.call_args.kwargs["cycle_sdp_cuts"],
            (parent_s,),
        )
        self.assertEqual(result.active_cycle_mccormick_cuts, (parent_m,))
        self.assertEqual(
            result.active_cycle_discretized_mccormick_cuts,
            (parent_md,),
        )
        self.assertEqual(result.active_cycle_sdp_cuts, (parent_s,))

    def test_kocuk_cut_loop_reports_optional_cycle_sdp_solver_errors(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        solved = SimpleNamespace(
            solver_status="optimal",
            c_values=tuple(1.0 for _ in study.network.branches),
            s_values=tuple(0.0 for _ in study.network.branches),
            v_sq=tuple(1.0 for _ in study.network.buses),
        )

        def report_failure(*_args, diagnostics, **_kwargs):
            diagnostics.solver_error_count += 2
            diagnostics.skipped_cycle_count += 1
            return ()

        with (
            patch.object(
                matpower_kocuk_module,
                "solve_matpower_kocuk_node",
                return_value=solved,
            ),
            patch.object(
                matpower_kocuk_module,
                "separate_ring_cycle_mccormick_cuts",
                return_value=(),
            ),
            patch.object(
                matpower_kocuk_module,
                "separate_ring_cycle_discretized_mccormick_cuts",
                return_value=(),
            ),
            patch.object(
                matpower_kocuk_module,
                "separate_ring_cycle_sdp_cuts",
                side_effect=report_failure,
            ),
        ):
            result = solve_matpower_kocuk_root_cut_loop(
                study,
                (-2,),
                bounds,
                max_cut_rounds=1,
            )

        self.assertEqual(result.cycle_sdp_solver_error_count, 2)
        self.assertEqual(result.cycle_sdp_skipped_cycle_count, 1)

    def test_spatial_oracle_solves_conic_root_before_ac_recovery(self):
        study = build_case5_study()
        root = build_matpower_root_bounds(study)
        call_order = []
        ac = SimpleNamespace(
            objective=100.0,
            max_power_balance_residual_mva=0.0,
            max_limit_violation=0.0,
        )
        node = SimpleNamespace(
            lower_bound=90.0,
            solver_status="optimal",
            dual_available=True,
            constraint_inventory_count=1,
            missing_dual_constraint_count=0,
            dual_objective_value=90.0,
            dual_objective_gap=0.0,
            pg_mw=tuple(gen.pg_mw for gen in study.network.generators),
            qg_mvar=tuple(gen.qg_mvar for gen in study.network.generators),
            v_sq=tuple(bus.vm**2 for bus in study.network.buses),
            theta_values=tuple(
                math.radians(bus.va_deg) for bus in study.network.buses
            ),
            edge_minor_cut_count=0,
            angle_envelope_count=0,
            max_angle_residual=0.0,
            angle_residuals=(),
        )
        loop = SimpleNamespace(
            cycle_mccormick_cut_count=0,
            cycle_discretized_mccormick_cut_count=0,
            cycle_sdp_cut_count=0,
            min_cycle_sdp_eigenvalue=math.inf,
        )
        solve = SimpleNamespace(node=node, loop=loop, obbt=None)

        def solve_ac_call(*_args, **_kwargs):
            call_order.append("ac")
            return ac

        def solve_node_call(*_args, **_kwargs):
            call_order.append("root")
            return solve

        with (
            patch(
                "pst_decomp.matpower_spatial_bnb.solve_fixed_tap_acopf",
                side_effect=solve_ac_call,
            ) as solve_ac,
            patch(
                "pst_decomp.matpower_spatial_bnb._solve_node",
                side_effect=solve_node_call,
            ) as solve_node,
        ):
            result = solve_matpower_fixed_tap_spatial_bnb(
                study,
                (-2,),
                root_bounds=root,
                max_nodes=1,
                use_kocuk_callback_policy=False,
                max_wall_seconds=10.0,
            )

        self.assertEqual(call_order, ["root", "ac"])
        self.assertLessEqual(solve_ac.call_args.kwargs["time_limit_seconds"], 7.5)
        self.assertIsNotNone(solve_ac.call_args.kwargs["warm_start"])
        self.assertGreater(solve_node.call_args.kwargs["max_wall_seconds"], 0.0)
        self.assertLessEqual(solve_node.call_args.kwargs["max_wall_seconds"], 10.0)

    def test_certified_infeasible_root_skips_ac_recovery(self):
        study = build_case5_study()
        root = build_matpower_root_bounds(study)
        node = SimpleNamespace(
            lower_bound=float("inf"),
            solver_status="infeasible",
            dual_available=False,
            constraint_inventory_count=0,
            missing_dual_constraint_count=0,
            dual_objective_value=float("-inf"),
            dual_objective_gap=float("inf"),
            edge_minor_cut_count=0,
            angle_envelope_count=0,
            max_angle_residual=float("inf"),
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
                matpower_spatial_bnb_module,
                "solve_fixed_tap_acopf",
            ) as solve_ac,
            patch.object(
                matpower_spatial_bnb_module,
                "_solve_node",
                return_value=solve,
            ),
        ):
            result = solve_matpower_fixed_tap_spatial_bnb(
                study,
                (-2,),
                root_bounds=root,
                max_nodes=1,
                use_kocuk_callback_policy=False,
            )

        solve_ac.assert_not_called()
        self.assertEqual(result.ac_result.status, "INFEASIBLE")
        self.assertEqual(result.certified_infeasible_leaf_count, 1)
        self.assertEqual(result.missing_dual_leaf_count, 0)
        self.assertEqual(result.coverage.status, "PASS")

    def test_spatial_child_timeout_keeps_parent_partition_certificate(self):
        study = build_case5_study()
        root = build_matpower_root_bounds(study)
        ac = SimpleNamespace(
            objective=100.0,
            max_power_balance_residual_mva=0.0,
            max_limit_violation=0.0,
        )

        def make_node(status, lower_bound, residual):
            return SimpleNamespace(
                lower_bound=lower_bound,
                solver_status=status,
                dual_available=status == "optimal",
                constraint_inventory_count=1 if status == "optimal" else 0,
                missing_dual_constraint_count=0,
                dual_objective_value=(
                    lower_bound if status == "optimal" else float("-inf")
                ),
                dual_objective_gap=0.0,
                edge_minor_cut_count=0,
                angle_envelope_count=0,
                max_angle_residual=residual,
                angle_residuals=(residual,) + tuple(
                    0.0 for _ in study.network.branches[1:]
                ),
                c_values=tuple(
                    0.5 * sum(root[f"cij_{idx}"])
                    for idx in range(len(study.network.branches))
                ),
                s_values=tuple(
                    0.5 * sum(root[f"sij_{idx}"])
                    for idx in range(len(study.network.branches))
                ),
            )

        def make_solve(node, *, timed_out=False):
            return SimpleNamespace(
                node=node,
                loop=SimpleNamespace(
                    cycle_mccormick_cut_count=0,
                    cycle_discretized_mccormick_cut_count=0,
                    cycle_sdp_cut_count=0,
                    min_cycle_sdp_eigenvalue=math.inf,
                    time_limit_reached=timed_out,
                ),
                obbt=None,
            )

        root_solve = make_solve(make_node("optimal", 90.0, 1.0))
        first_child = make_solve(make_node("optimal", 92.0, 0.0))
        timed_out_child = make_solve(
            make_node("user_limit", float("-inf"), 0.0),
            timed_out=True,
        )
        with (
            patch.object(
                matpower_spatial_bnb_module,
                "solve_fixed_tap_acopf",
                return_value=ac,
            ),
            patch.object(
                matpower_spatial_bnb_module,
                "_solve_node",
                side_effect=(root_solve, first_child, timed_out_child),
            ),
        ):
            result = solve_matpower_fixed_tap_spatial_bnb(
                study,
                (-2,),
                root_bounds=root,
                relative_gap_tolerance=1e-9,
                angle_tolerance=1e-9,
                use_kocuk_callback_policy=False,
                max_wall_seconds=10.0,
            )

        self.assertEqual(result.status, "TIME_LIMIT")
        self.assertTrue(result.time_limit_reached)
        self.assertEqual(result.solved_nodes, 1)
        self.assertEqual(len(result.leaves), 1)
        self.assertEqual(result.leaves[0].bounds, root)
        self.assertEqual(result.leaves[0].termination, "time_limit")
        self.assertEqual(result.coverage.status, "PASS")

    def test_root_first_continuation_reserves_outer_wall_without_restarting_root(self):
        study = build_case5_study()
        root = build_matpower_root_bounds(study)
        ac = SimpleNamespace(
            objective=100.0,
            max_power_balance_residual_mva=0.0,
            max_limit_violation=0.0,
        )

        def node(status, lower_bound, residual):
            return SimpleNamespace(
                lower_bound=lower_bound,
                solver_status=status,
                dual_available=status == "optimal",
                constraint_inventory_count=1 if status == "optimal" else 0,
                missing_dual_constraint_count=0,
                dual_objective_value=(
                    lower_bound if status == "optimal" else float("-inf")
                ),
                dual_objective_gap=0.0,
                edge_minor_cut_count=1,
                angle_envelope_count=1,
                parametric_obbt_cut_count=1,
                max_angle_residual=residual,
                angle_residuals=(residual,) + tuple(
                    0.0 for _ in study.network.branches[1:]
                ),
                c_values=tuple(
                    0.5 * sum(root[f"cij_{idx}"])
                    for idx in range(len(study.network.branches))
                ),
                s_values=tuple(
                    0.5 * sum(root[f"sij_{idx}"])
                    for idx in range(len(study.network.branches))
                ),
            )

        def solved(value, *, timed_out=False):
            return SimpleNamespace(
                node=value,
                loop=SimpleNamespace(
                    cycle_mccormick_cut_count=1,
                    cycle_discretized_mccormick_cut_count=0,
                    cycle_sdp_cut_count=0,
                    min_cycle_sdp_eigenvalue=math.inf,
                    time_limit_reached=timed_out,
                ),
                obbt=None,
            )

        root_solve = solved(node("optimal", 90.0, 1.0))
        expired_child = solved(
            node("user_limit", float("-inf"), 0.0),
            timed_out=True,
        )
        with (
            patch.object(
                matpower_spatial_bnb_module,
                "solve_fixed_tap_acopf",
                return_value=ac,
            ),
            patch.object(
                matpower_spatial_bnb_module,
                "_solve_node",
                side_effect=(root_solve, expired_child),
            ) as solve_node,
        ):
            result = solve_matpower_fixed_tap_spatial_bnb(
                study,
                (-2,),
                root_bounds=root,
                relative_gap_tolerance=1e-9,
                use_kocuk_callback_policy=False,
                max_wall_seconds=10.0,
                continuation_wall_fraction=0.25,
            )

        self.assertEqual(solve_node.call_count, 2)
        self.assertGreater(solve_node.call_args_list[0].kwargs["max_wall_seconds"], 9.0)
        self.assertLessEqual(
            solve_node.call_args_list[1].kwargs["max_wall_seconds"],
            2.6,
        )
        self.assertEqual(result.status, "CONTINUATION_BUDGET")
        self.assertFalse(result.time_limit_reached)
        self.assertTrue(result.continuation_budget_reached)
        self.assertEqual(result.continuation_wall_fraction, 0.25)
        self.assertIs(result.root_node, root_solve.node)
        self.assertEqual(result.solved_nodes, 1)
        self.assertEqual(result.leaves[0].termination, "continuation_budget")
        self.assertEqual(result.coverage.status, "PASS")

    def test_spatial_gap_not_angle_residual_controls_kocuk_branching(self):
        study = build_case5_study()
        root = build_matpower_root_bounds(study)
        ac = SimpleNamespace(
            objective=100.0,
            max_power_balance_residual_mva=0.0,
            max_limit_violation=0.0,
        )

        def make_solve(lower_bound):
            node = SimpleNamespace(
                lower_bound=lower_bound,
                solver_status="optimal",
                dual_available=True,
                constraint_inventory_count=1,
                missing_dual_constraint_count=0,
                dual_objective_value=lower_bound,
                dual_objective_gap=0.0,
                edge_minor_cut_count=0,
                angle_envelope_count=0,
                max_angle_residual=0.0,
                angle_residuals=tuple(0.0 for _ in study.network.branches),
                c_values=tuple(
                    0.5 * sum(root[f"cij_{idx}"])
                    for idx in range(len(study.network.branches))
                ),
                s_values=tuple(
                    0.5 * sum(root[f"sij_{idx}"])
                    for idx in range(len(study.network.branches))
                ),
            )
            return SimpleNamespace(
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

        root_solve = make_solve(90.0)
        first_child_solve = make_solve(92.0)
        second_child_solve = make_solve(93.0)
        root_solve.loop.active_cycle_mccormick_cuts = ("parent_m",)
        root_solve.loop.active_cycle_discretized_mccormick_cuts = ("parent_md",)
        root_solve.loop.active_cycle_sdp_cuts = ("parent_s",)
        with (
            patch.object(
                matpower_spatial_bnb_module,
                "solve_fixed_tap_acopf",
                return_value=ac,
            ),
            patch.object(
                matpower_spatial_bnb_module,
                "_solve_node",
                side_effect=(root_solve, first_child_solve, second_child_solve),
            ) as solve_node,
        ):
            result = solve_matpower_fixed_tap_spatial_bnb(
                study,
                (-2,),
                root_bounds=root,
                relative_gap_tolerance=1e-9,
                angle_tolerance=1e-5,
                min_solved_nodes=1,
                max_nodes=3,
                use_kocuk_callback_policy=False,
                max_wall_seconds=10.0,
            )

        self.assertEqual(result.solved_nodes, 3)
        self.assertEqual(len(result.traces), 1)
        self.assertEqual(result.leaves[0].termination, "node_limit")
        self.assertEqual(result.coverage.status, "PASS")
        self.assertIsNone(
            solve_node.call_args_list[0].kwargs["obbt_branch_indices"]
        )
        self.assertIsNone(
            solve_node.call_args_list[0].kwargs["cycle_branch_indices"]
        )
        self.assertEqual(
            solve_node.call_args_list[0].kwargs["cut_id_namespace"],
            "node_root",
        )
        branch_idx = int(result.traces[0].branch_variable.rsplit("_", 1)[1])
        for child_index, child_call in enumerate(solve_node.call_args_list[1:]):
            local_indices = child_call.kwargs["obbt_branch_indices"]
            self.assertIn(branch_idx, local_indices)
            self.assertLess(len(local_indices), len(study.network.branches))
            self.assertEqual(
                child_call.kwargs["cycle_branch_indices"],
                (branch_idx,),
            )
            self.assertEqual(
                child_call.kwargs["initial_cycle_mccormick_cuts"],
                ("parent_m",),
            )
            self.assertEqual(
                child_call.kwargs["initial_cycle_discretized_mccormick_cuts"],
                ("parent_md",),
            )
            self.assertEqual(
                child_call.kwargs["initial_cycle_sdp_cuts"],
                ("parent_s",),
            )
            self.assertEqual(
                child_call.kwargs["cut_id_namespace"],
                f"node_0_child_{child_index}",
            )

    def test_spatial_gap_does_not_bypass_minimum_branching_certificate_size(self):
        study = build_case5_study()
        root = build_matpower_root_bounds(study)
        ac = SimpleNamespace(
            objective=100.0,
            max_power_balance_residual_mva=0.0,
            max_limit_violation=0.0,
        )
        node = SimpleNamespace(
            lower_bound=99.99995,
            solver_status="optimal",
            dual_available=True,
            constraint_inventory_count=1,
            missing_dual_constraint_count=0,
            dual_objective_value=99.99995,
            dual_objective_gap=0.0,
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
                matpower_spatial_bnb_module,
                "solve_fixed_tap_acopf",
                return_value=ac,
            ),
            patch.object(
                matpower_spatial_bnb_module,
                "_solve_node",
                return_value=solve,
            ),
        ):
            result = solve_matpower_fixed_tap_spatial_bnb(
                study,
                (-2,),
                root_bounds=root,
                relative_gap_tolerance=1e-6,
                min_solved_nodes=3,
                max_nodes=1,
                use_kocuk_callback_policy=False,
            )

        self.assertEqual(result.solved_nodes, 1)
        self.assertEqual(result.status, "NODE_LIMIT_OR_STALLED")

    def test_gurobi_kocuk_node_exposes_native_global_objective_bound(self):
        study = build_case5_study()

        node = solve_matpower_kocuk_node(
            study,
            (-2,),
            build_matpower_root_bounds(study),
            solver_name="GUROBI",
        )

        self.assertEqual(node.solver_status, "optimal")
        self.assertTrue(node.native_bound_available)
        self.assertTrue(math.isfinite(node.native_lower_bound))
        self.assertEqual(node.lower_bound, node.native_lower_bound)
        self.assertEqual(node.lower_bound_source, "native_solver_bound")
        self.assertEqual(node.lower_bound_safety_margin, 0.0)
        self.assertLessEqual(node.native_lower_bound, node.primal_objective_value)

    def test_plain_node_matches_independent_socp_and_exports_complete_duals(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)

        independent = solve_fixed_tap_socp_relaxation(study, (0,))
        node = solve_matpower_kocuk_node(
            study,
            (0,),
            bounds,
            use_edge_minor_cuts=False,
            use_angle_envelopes=False,
        )

        self.assertIn(node.solver_status, {"optimal", "optimal_inaccurate"})
        self.assertAlmostEqual(node.lower_bound, independent.lower_bound, delta=1e-3)
        self.assertEqual(node.lower_bound_source, "audited_conic_dual")
        self.assertGreater(node.lower_bound_safety_margin, node.dual_objective_gap)
        self.assertLess(node.lower_bound, node.dual_objective_value)
        self.assertLess(node.lower_bound, node.primal_objective_value)
        self.assertTrue(node.dual_available)
        self.assertGreater(node.dual_constraint_count, 0)
        self.assertGreater(node.dual_soc_constraint_count, 0)
        self.assertLessEqual(node.dual_objective_gap, 1e-4)
        self.assertEqual(node.constraint_inventory_count, node.dual_constraint_count)
        self.assertEqual(node.missing_dual_constraint_count, 0)
        self.assertLessEqual(node.max_constraint_violation, 1e-5)

    def test_spatial_gap_accepts_only_tolerance_scaled_numerical_inversion(self):
        upper_bound = 7860.155326098511

        self.assertTrue(matpower_spatial_bnb_module._gap_closed(
            upper_bound,
            upper_bound + 6.1e-4,
            1e-6,
        ))
        self.assertFalse(matpower_spatial_bnb_module._gap_closed(
            upper_bound,
            upper_bound + 1e-2,
            1e-6,
        ))

    def test_certified_infeasible_node_has_empty_set_lower_bound(self):
        lower_bound, source, margin = (
            matpower_kocuk_module._certified_node_lower_bound(
                primal_objective=math.inf,
                dual_objective=-math.inf,
                dual_gap=math.inf,
                dual_available=False,
                solver_status="infeasible",
                native_lower_bound=-math.inf,
                native_bound_available=False,
            )
        )

        self.assertEqual(lower_bound, math.inf)
        self.assertEqual(source, "certified_infeasible")
        self.assertEqual(margin, 0.0)

    def test_kocuk_edge_and_angle_rows_strengthen_valid_lower_bound(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        plain = solve_matpower_kocuk_node(
            study,
            (-2,),
            bounds,
            use_edge_minor_cuts=False,
            use_angle_envelopes=False,
        )
        strengthened = solve_matpower_kocuk_node(
            study,
            (-2,),
            bounds,
            use_edge_minor_cuts=True,
            use_angle_envelopes=True,
        )
        ac = solve_fixed_tap_acopf(study, (-2,), time_limit_seconds=60.0)

        self.assertGreater(strengthened.edge_minor_cut_count, 0)
        self.assertGreater(strengthened.angle_envelope_count, 0)
        self.assertGreaterEqual(strengthened.lower_bound, plain.lower_bound - 1e-4)
        self.assertLessEqual(strengthened.lower_bound, ac.objective + 1e-4)
        self.assertLessEqual(strengthened.max_constraint_violation, 1e-5)
        self.assertEqual(len(strengthened.angle_residuals), 6)
        self.assertGreater(strengthened.max_angle_residual, 0.0)

    def test_strengthened_node_accepts_obbt_fixed_branch_component(self):
        study = MatpowerPSTCase(
            network=load_pglib_case(CASE14_PATH),
            pst_devices=(PSTDevice(1, (-1, 0, 1), 1.0),),
        )
        bounds = {
            **build_matpower_root_bounds(study),
            "sij_13": (0.0, 0.0),
        }

        node = solve_matpower_kocuk_node(
            study,
            (-1,),
            bounds,
            use_edge_minor_cuts=True,
            use_angle_envelopes=True,
        )

        self.assertIn(node.solver_status, {"optimal", "optimal_inaccurate"})
        self.assertGreater(node.edge_minor_cut_count, 0)
        self.assertGreater(node.angle_envelope_count, 0)

    def test_cycle_basis_sep_m_sep_md_and_sep_s_share_the_solver_node(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        topology = build_matpower_cycle_topology(study.network)

        loop = solve_matpower_kocuk_root_cut_loop(
            study,
            (-2,),
            bounds,
            max_cut_rounds=3,
            use_cycle_mccormick=True,
            use_cycle_discretized_mccormick=True,
            use_cycle_sdp=True,
        )

        self.assertEqual(len(select_ring_cycles(topology)), study.network.cycle_rank)
        self.assertGreater(loop.solve_count, 1)
        self.assertGreater(loop.cycle_mccormick_cut_count, 0)
        self.assertGreater(loop.cycle_discretized_mccormick_cut_count, 0)
        self.assertGreater(loop.cycle_sdp_cut_count, 0)
        self.assertGreater(loop.node.edge_minor_cut_count, 0)
        self.assertGreater(loop.node.angle_envelope_count, 0)
        self.assertLessEqual(loop.node.max_constraint_violation, 1e-5)

    def test_optimization_and_dual_obbt_tighten_the_same_spatial_box(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)

        result = solve_matpower_obbt_bounds(
            study,
            (-2,),
            bounds,
            use_dual_improvement=True,
            improvement_tolerance=1e-6,
        )

        self.assertEqual(result.problem_count, 24)
        self.assertGreater(result.improved_bound_count, 0)
        self.assertGreater(result.max_bound_improvement, 0.0)
        self.assertGreater(result.dual_bound_row_count, 0)
        for key, (old_lower, old_upper) in bounds.items():
            new_lower, new_upper = result.bounds[key]
            self.assertGreaterEqual(new_lower, old_lower - 1e-9)
            self.assertLessEqual(new_upper, old_upper + 1e-9)
            self.assertLessEqual(new_lower, new_upper + 1e-9)

    def test_obbt_keeps_original_bound_and_reports_partial_solver_failure(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        original_solve = matpower_obbt_module.solve_matpower_kocuk_node

        def fail_one_target(*args, **kwargs):
            if (
                kwargs.get("objective_variable") == ("cij", 0)
                and kwargs.get("objective_sense") == "min"
            ):
                raise SolverError("numerical failure")
            return original_solve(*args, **kwargs)

        with patch.object(
            matpower_obbt_module,
            "solve_matpower_kocuk_node",
            side_effect=fail_one_target,
        ):
            result = solve_matpower_obbt_bounds(
                study,
                (-2,),
                bounds,
                use_dual_improvement=True,
                improvement_tolerance=1e-6,
            )

        failed = next(
            row
            for row in result.problem_results
            if row.variable_name == "cij"
            and row.variable_index == 0
            and row.sense == "lower"
        )
        self.assertEqual(result.status, "KOCUK_OBBT_PARTIAL_SOLVER_FAILURE")
        self.assertEqual(result.solver_failure_count, 1)
        self.assertEqual(failed.solver_status, "solver_error")
        self.assertEqual(failed.new_bound, bounds["cij_0"][0])

    def test_solver_backed_spatial_branch_and_cut_closes_fixed_tap_gap(self):
        study = build_case5_study()

        result = solve_matpower_fixed_tap_spatial_bnb(
            study,
            (-2,),
            relative_gap_tolerance=1e-6,
            max_nodes=31,
            use_kocuk_callback_policy=True,
        )

        self.assertEqual(result.status, "PASS")
        self.assertLessEqual(result.lower_bound, result.upper_bound + 1e-5)
        self.assertLessEqual(result.relative_gap, 1e-6)
        self.assertEqual(result.coverage.status, "PASS")
        self.assertGreaterEqual(result.solved_nodes, 1)
        self.assertGreater(result.obbt_problem_count, 0)
        self.assertGreater(result.cycle_cut_count, 0)
        self.assertEqual(result.missing_dual_leaf_count, 0)
        self.assertTrue(result.leaves)
        self.assertTrue(
            all(leaf.fixed_tap_obbt is not None for leaf in result.leaves)
        )
        self.assertTrue(
            all(leaf.fixed_tap_obbt.problem_count > 0 for leaf in result.leaves)
        )
        self.assertTrue(
            all(
                leaf.node.lower_bound
                >= result.root_node.lower_bound - 1e-6
                for leaf in result.leaves
            )
        )

    def test_spatial_branch_and_bound_propagates_active_flow_semantics(self):
        study = build_case5_study()

        result = solve_matpower_fixed_tap_spatial_bnb(
            study,
            (-2,),
            relative_gap_tolerance=1e-3,
            max_nodes=1,
            use_kocuk_callback_policy=False,
            use_edge_minor_cuts=True,
            use_angle_envelopes=True,
            use_cycle_sdp=True,
            max_wall_seconds=15.0,
            ac_time_limit_seconds=5.0,
            thermal_limit_model="active_power",
        )

        self.assertEqual(result.root_node.thermal_limit_model, "active_power")

    def test_spatial_result_propagates_obbt_solver_failures(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        old_lower = bounds["cij_0"][0]
        partial_obbt = MatpowerOBBTResult(
            status="KOCUK_OBBT_PARTIAL_SOLVER_FAILURE",
            bounds=bounds,
            problem_results=(
                MatpowerOBBTBoundResult(
                    "cij",
                    0,
                    "lower",
                    "solver_error",
                    old_lower,
                    old_lower,
                    old_lower,
                    0.0,
                ),
            ),
            dual_results=(),
        )

        with patch(
            "pst_decomp.matpower_spatial_bnb.solve_matpower_obbt_bounds",
            return_value=partial_obbt,
        ):
            result = solve_matpower_fixed_tap_spatial_bnb(
                study,
                (-2,),
                max_nodes=1,
                use_kocuk_callback_policy=False,
                use_obbt_bound_tightening=True,
            )

        self.assertEqual(result.obbt_solver_failure_count, 1)

    def test_spatial_branching_uses_midpoint_and_preserves_leaf_cover(self):
        study = build_case5_study()
        root = build_matpower_root_bounds(study)

        result = solve_matpower_fixed_tap_spatial_bnb(
            study,
            (-2,),
            root_bounds=root,
            relative_gap_tolerance=1e-12,
            angle_tolerance=1e-12,
            min_solved_nodes=3,
            max_nodes=3,
            use_kocuk_callback_policy=False,
            use_edge_minor_cuts=True,
            use_angle_envelopes=True,
        )

        self.assertEqual(result.solved_nodes, 3)
        self.assertTrue(result.traces)
        first = result.traces[0]
        lower, upper = root[first.branch_variable]
        self.assertAlmostEqual(first.split_value, 0.5 * (lower + upper))
        self.assertEqual(result.coverage.status, "PASS")

    def test_perspective_floor_and_parametric_obbt_are_valid_at_every_tap(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)

        floor = build_matpower_perspective_root_floor(
            study,
            bounds=bounds,
            core_weight=0.9,
        )
        uniform = tuple(1.0 / study.tap_vector_count for _ in study.tap_vectors())
        lower_cut = solve_matpower_perspective_obbt_cut(
            study,
            uniform,
            bounds=bounds,
            variable_name="cij_5",
            sense="lower",
        )
        upper_cut = solve_matpower_perspective_obbt_cut(
            study,
            uniform,
            bounds=bounds,
            variable_name="cij_5",
            sense="upper",
        )

        self.assertEqual(floor.status, "PASS")
        self.assertEqual(floor.cut_count, study.tap_vector_count + 1)
        self.assertTrue(math.isfinite(floor.floor_value))
        for tap_index, tap_vector in enumerate(study.tap_vectors()):
            value_node = solve_matpower_kocuk_node(study, tap_vector, bounds)
            bound_node = solve_matpower_kocuk_node(
                study,
                tap_vector,
                bounds,
                objective_variable=("cij", 5),
                objective_sense="min",
            )
            y = tuple(
                1 if index == tap_index else 0
                for index in range(study.tap_vector_count)
            )
            self.assertLessEqual(
                max(cut.value(y) for cut in floor.cuts),
                value_node.lower_bound + 1e-4,
            )
            self.assertLessEqual(
                lower_cut.bound_value(y),
                bound_node.c_values[5] + 1e-5,
            )
            upper_node = solve_matpower_kocuk_node(
                study,
                tap_vector,
                bounds,
                objective_variable=("cij", 5),
                objective_sense="max",
            )
            self.assertGreaterEqual(
                upper_cut.bound_value(y),
                upper_node.c_values[5] - 1e-5,
            )

    def test_parametric_obbt_rows_are_solver_active_inside_kocuk_node(self):
        study = build_case5_study()
        bounds = build_matpower_root_bounds(study)
        uniform = tuple(1.0 / study.tap_vector_count for _ in study.tap_vectors())
        cuts = tuple(
            solve_matpower_perspective_obbt_cut(
                study,
                uniform,
                bounds=bounds,
                variable_name="cij_5",
                sense=sense,
            )
            for sense in ("lower", "upper")
        )

        base = solve_matpower_kocuk_node(study, (-2,), bounds)
        strengthened = solve_matpower_kocuk_node(
            study,
            (-2,),
            bounds,
            parametric_obbt_cuts=cuts,
        )
        tap_index = study.tap_vectors().index((-2,))
        y = tuple(1 if idx == tap_index else 0 for idx in range(study.tap_vector_count))

        self.assertGreaterEqual(strengthened.lower_bound, base.lower_bound - 1e-5)
        self.assertGreaterEqual(strengthened.c_values[5], cuts[0].bound_value(y) - 1e-6)
        self.assertLessEqual(strengthened.c_values[5], cuts[1].bound_value(y) + 1e-6)
        self.assertEqual(
            sum(
                row.category == "parametric_obbt"
                for row in strengthened.constraint_inventory
            ),
            2,
        )

    def test_factorized_parametric_obbt_pool_is_active_inside_two_pst_node(self):
        study = build_two_pst_case5_study()
        bounds = build_matpower_root_bounds(study)
        pool = build_matpower_perspective_obbt_pool(
            study,
            bounds=bounds,
            core_weight=0.9,
            variable_names=("cij_5", "sij_5"),
        )

        node = solve_matpower_kocuk_node(
            study,
            (-1, 1),
            bounds,
            parametric_obbt_cuts=pool.cuts,
        )
        parametric_rows = tuple(
            row
            for row in node.constraint_inventory
            if row.row_id.startswith("parametric_obbt_")
        )

        self.assertEqual(pool.status, "PASS")
        self.assertEqual(pool.model_build_count, 1)
        self.assertEqual(
            pool.reoptimization_count,
            pool.attempted_problem_count,
        )
        self.assertEqual(study.selector_layout.width, 6)
        self.assertTrue(pool.cuts)
        self.assertTrue(
            all(
                len(cut.bound_coefficients) == study.selector_layout.width
                and len(cut.r_coefficients) == study.selector_layout.width
                for cut in pool.cuts
            )
        )
        self.assertIn(node.solver_status, {"optimal", "optimal_inaccurate"})
        self.assertEqual(node.parametric_obbt_cut_count, len(pool.cuts))
        self.assertEqual(len(parametric_rows), len(pool.cuts))
        self.assertTrue(
            all(row.category == "parametric_obbt" for row in parametric_rows)
        )
        self.assertEqual(node.missing_dual_constraint_count, 0)

    def test_reused_pobbt_recovers_one_failed_task_with_fresh_socp(self):
        study = build_two_pst_case5_study()
        bounds = build_matpower_root_bounds(study)
        original = (
            matpower_perspective_module._solve_reusable_obbt_cut_with_gap
        )
        call_count = 0

        def fail_once(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise PerspectiveSolverFailure("test reusable solver failure")
            return original(*args, **kwargs)

        with patch.object(
            matpower_perspective_module,
            "_solve_reusable_obbt_cut_with_gap",
            side_effect=fail_once,
        ):
            pool = build_matpower_perspective_obbt_pool(
                study,
                bounds=bounds,
                core_weight=0.9,
                variable_names=("cij_5",),
            )

        self.assertEqual(pool.status, "PASS")
        self.assertEqual(pool.solver_failure_count, 0)
        self.assertEqual(pool.solver_recovery_attempt_count, 1)
        self.assertEqual(pool.solver_recovered_cut_count, 1)
        self.assertEqual(pool.solver_recovery_failure_count, 0)
        self.assertEqual(pool.model_build_count, 2)
        self.assertEqual(
            pool.reoptimization_count,
            pool.attempted_problem_count,
        )

    def test_pobbt_recovery_advances_to_equilibrated_fresh_socp(self):
        study = build_two_pst_case5_study()
        bounds = build_matpower_root_bounds(study)
        original_reused = (
            matpower_perspective_module._solve_reusable_obbt_cut_with_gap
        )
        original_fresh = matpower_perspective_module._solve_obbt_cut_with_gap
        reused_calls = 0
        recovery_profiles = []

        def fail_one_reused_task(*args, **kwargs):
            nonlocal reused_calls
            reused_calls += 1
            if reused_calls == 1:
                raise PerspectiveSolverFailure("test reusable solver failure")
            return original_reused(*args, **kwargs)

        def fail_first_fresh_profile(*args, **kwargs):
            recovery_profiles.append(kwargs["numerical_profile"])
            if len(recovery_profiles) == 1:
                raise PerspectiveSolverFailure("test fresh default failure")
            return original_fresh(*args, **kwargs)

        with (
            patch.object(
                matpower_perspective_module,
                "_solve_reusable_obbt_cut_with_gap",
                side_effect=fail_one_reused_task,
            ),
            patch.object(
                matpower_perspective_module,
                "_solve_obbt_cut_with_gap",
                side_effect=fail_first_fresh_profile,
            ),
        ):
            pool = build_matpower_perspective_obbt_pool(
                study,
                bounds=bounds,
                core_weight=0.9,
                variable_names=("cij_5",),
            )

        self.assertEqual(pool.status, "PASS")
        self.assertEqual(
            recovery_profiles,
            ["default", "balanced_equilibration"],
        )
        self.assertEqual(pool.solver_recovery_attempt_count, 2)
        self.assertEqual(pool.solver_recovered_cut_count, 1)
        self.assertEqual(pool.solver_recovery_failure_count, 0)
        self.assertEqual(pool.model_build_count, 3)

    def test_reused_perspective_obbt_cuts_are_valid_at_every_two_pst_tap(self):
        study = build_two_pst_case5_study()
        bounds = build_matpower_root_bounds(study)
        pool = build_matpower_perspective_obbt_pool(
            study,
            bounds=bounds,
            core_weight=0.9,
            variable_names=("cij_5",),
        )
        lower_cuts = tuple(cut for cut in pool.cuts if cut.sense == "lower")
        upper_cuts = tuple(cut for cut in pool.cuts if cut.sense == "upper")

        self.assertEqual(pool.status, "PASS")
        self.assertEqual(pool.model_build_count, 1)
        for tap_vector in study.tap_vectors():
            selector = study.selector_layout.encode(tap_vector)
            lower_node = solve_matpower_kocuk_node(
                study,
                tap_vector,
                bounds,
                objective_variable=("cij", 5),
                objective_sense="min",
            )
            upper_node = solve_matpower_kocuk_node(
                study,
                tap_vector,
                bounds,
                objective_variable=("cij", 5),
                objective_sense="max",
            )
            self.assertLessEqual(
                max(cut.bound_value(selector) for cut in lower_cuts),
                lower_node.c_values[5] + 1e-4,
            )
            self.assertGreaterEqual(
                min(cut.bound_value(selector) for cut in upper_cuts),
                upper_node.c_values[5] - 1e-4,
            )


if __name__ == "__main__":
    unittest.main()
