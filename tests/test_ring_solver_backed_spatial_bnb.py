import unittest
from dataclasses import replace
from math import cos, isfinite, sin
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np
from cvxpy.error import SolverError
import pst_decomp.ring_socp_node as ring_socp_node
import pst_decomp.ring_cycle_sdp as ring_cycle_sdp_module

from pst_decomp.ring_ac_pst import RingACCase, RingBranch, solve_ring_fixed_tap
from pst_decomp.ring_cycle_mccormick import (
    separate_ring_cycle_discretized_mccormick_cuts,
    separate_ring_cycle_mccormick_cuts,
)
from pst_decomp.ring_benders_cglp import _raw_symbolic_multiplier_node_cut
from pst_decomp.ring_cycle_ms import separate_ring_cycle_ms_cuts
from pst_decomp.ring_cycle_sdp import (
    RingCycleSDPSeparationDiagnostics,
    _build_cycle_sdp_separation_workspace,
    _cycle_sdp_active_dual_matrix,
    _cycle_sdp_dual_matrix,
    separate_ring_cycle_sdp_cuts,
    supported_ring_sdp_cycle_lengths,
)
from pst_decomp.ring_cycle_topology import select_ring_cycles
from pst_decomp.ring_obbt import solve_ring_obbt_bounds
from pst_decomp.meshed_topology_gate import build_chorded_mesh_case
from pst_decomp.ring_parametric_perspective import build_ring_perspective_obbt_pool
from pst_decomp.ring_socp_node import (
    SOLVED_STATUSES,
    build_ring_root_bounds,
    ring_ac_lifted_objective,
    solve_ring_socp_node,
)
from pst_decomp.ring_spatial_bnb import (
    _branch_variable,
    _gap_closed,
    _supported_cycle_family_lengths,
    solve_ring_fixed_tap_spatial_bnb,
)
from pst_decomp.ring_two_stage_decomposition import (
    render_ring_two_stage_pst_report,
    solve_ring_two_stage_pst,
)


class RingSolverBackedSpatialBNBTests(unittest.TestCase):
    def test_clarabel_node_solves_request_certificate_grade_tolerances(self):
        problem = SimpleNamespace(
            status="optimal",
            solve=Mock(return_value=1.25),
        )

        status, value = ring_socp_node._solve_problem(problem, "CLARABEL")

        self.assertEqual(status, "optimal")
        self.assertEqual(value, 1.25)
        problem.solve.assert_called_once_with(
            solver="CLARABEL",
            tol_gap_abs=1e-10,
            tol_gap_rel=1e-10,
            tol_feas=1e-10,
            max_iter=500,
        )

    def test_unsolved_clarabel_status_falls_through_to_gurobi(self):
        problem = SimpleNamespace()
        with (
            patch.object(
                ring_socp_node.cp,
                "installed_solvers",
                return_value=("CLARABEL", "GUROBI"),
            ),
            patch.object(
                ring_socp_node,
                "_solve_problem",
                side_effect=(
                    ("user_limit", float("inf")),
                    ("optimal", 1.25),
                ),
            ) as solve_problem,
        ):
            solver, status, value = ring_socp_node._solve_with_fallback(
                problem,
                "CLARABEL",
            )

        self.assertEqual((solver, status, value), ("GUROBI", "optimal", 1.25))
        self.assertEqual(
            tuple(call.args[1] for call in solve_problem.call_args_list),
            ("CLARABEL", "GUROBI"),
        )

    def test_cycle_sdp_workspace_reuses_dpp_solver_models(self):
        case = RingACCase.sample()
        bounds = build_ring_root_bounds(case)
        node = solve_ring_socp_node(
            case,
            6,
            bounds,
            angle_constraint_ids=frozenset(),
        )
        workspace = _build_cycle_sdp_separation_workspace(case)
        problem_ids = tuple(id(model.problem) for model in workspace)

        first = separate_ring_cycle_sdp_cuts(
            case,
            node.c_values,
            node.s_values,
            node.v_sq,
            tolerance=1e-6,
            workspace=workspace,
        )
        second = separate_ring_cycle_sdp_cuts(
            case,
            node.c_values,
            node.s_values,
            node.v_sq,
            tolerance=1e-6,
            workspace=workspace,
        )

        self.assertTrue(workspace)
        self.assertTrue(all(model.problem.is_dpp() for model in workspace))
        self.assertEqual(tuple(id(model.problem) for model in workspace), problem_ids)
        self.assertEqual(len(first), len(second))
        np.testing.assert_allclose(
            tuple(cut.violation for cut in first),
            tuple(cut.violation for cut in second),
            atol=1e-7,
            rtol=1e-7,
        )

    def test_cycle_sdp_solver_error_retries_with_scs_and_reports_it(self):
        case = RingACCase.sample()
        workspace = _build_cycle_sdp_separation_workspace(case)
        diagnostics = RingCycleSDPSeparationDiagnostics()
        c_values = tuple(1.0 for _ in case.branches)
        s_values = tuple(0.0 for _ in case.branches)
        v_sq_values = tuple(1.0 for _ in range(case.bus_count))

        with (
            patch.object(
                ring_cycle_sdp_module.cp,
                "installed_solvers",
                return_value=("CLARABEL", "SCS"),
            ),
            patch.object(
                ring_cycle_sdp_module.cp.Problem,
                "solve",
                side_effect=(SolverError("clarabel failed"), None),
            ) as solve,
        ):
            cuts = separate_ring_cycle_sdp_cuts(
                case,
                c_values,
                s_values,
                v_sq_values,
                workspace=workspace,
                diagnostics=diagnostics,
            )

        self.assertEqual(cuts, ())
        self.assertEqual(diagnostics.solver_error_count, 1)
        self.assertEqual(diagnostics.skipped_cycle_count, 0)
        self.assertEqual(
            tuple(call.kwargs["solver"] for call in solve.call_args_list),
            ("CLARABEL", "SCS"),
        )

    def test_cycle_sdp_all_solver_errors_skip_only_optional_cycle(self):
        case = RingACCase.sample()
        workspace = _build_cycle_sdp_separation_workspace(case)
        diagnostics = RingCycleSDPSeparationDiagnostics()
        c_values = tuple(1.0 for _ in case.branches)
        s_values = tuple(0.0 for _ in case.branches)
        v_sq_values = tuple(1.0 for _ in range(case.bus_count))

        with (
            patch.object(
                ring_cycle_sdp_module.cp,
                "installed_solvers",
                return_value=("CLARABEL", "SCS"),
            ),
            patch.object(
                ring_cycle_sdp_module.cp.Problem,
                "solve",
                side_effect=(
                    SolverError("clarabel failed"),
                    SolverError("scs failed"),
                ),
            ),
        ):
            cuts = separate_ring_cycle_sdp_cuts(
                case,
                c_values,
                s_values,
                v_sq_values,
                workspace=workspace,
                diagnostics=diagnostics,
            )

        self.assertEqual(cuts, ())
        self.assertEqual(diagnostics.solver_error_count, 2)
        self.assertEqual(diagnostics.skipped_cycle_count, 1)

    def test_cycle_sdp_does_not_swallow_non_solver_errors(self):
        case = RingACCase.sample()
        workspace = _build_cycle_sdp_separation_workspace(case)
        values = tuple(1.0 for _ in case.branches)

        with (
            patch.object(
                ring_cycle_sdp_module.cp,
                "installed_solvers",
                return_value=("CLARABEL", "SCS"),
            ),
            patch.object(
                ring_cycle_sdp_module.cp.Problem,
                "solve",
                side_effect=ValueError("model defect"),
            ),
            self.assertRaisesRegex(ValueError, "model defect"),
        ):
            separate_ring_cycle_sdp_cuts(
                case,
                values,
                tuple(0.0 for _ in case.branches),
                tuple(1.0 for _ in range(case.bus_count)),
                workspace=workspace,
            )

    def test_cycle_sdp_active_matrix_is_exact_global_principal_block(self):
        case = build_chorded_mesh_case()
        cycle = select_ring_cycles(case)[0]
        alpha = np.linspace(-0.8, 0.9, 3 * len(cycle.cycle))
        global_matrix = np.asarray(
            _cycle_sdp_dual_matrix(cycle, case.bus_count, alpha),
            dtype=float,
        )
        active_indices = tuple(cycle.cycle) + tuple(
            bus_idx + case.bus_count for bus_idx in cycle.cycle
        )
        expected = global_matrix[np.ix_(active_indices, active_indices)]
        active = np.asarray(
            _cycle_sdp_active_dual_matrix(cycle, alpha),
            dtype=float,
        )

        self.assertEqual(
            active.shape,
            (2 * len(cycle.cycle), 2 * len(cycle.cycle)),
        )
        np.testing.assert_allclose(active, expected, atol=0.0, rtol=0.0)

    def test_kocuk_branching_bisects_selected_variable_interval(self):
        node = SimpleNamespace(
            angle_residuals=(0.2,),
            c_values=(0.9,),
            s_values=(0.1,),
        )
        bounds = {
            "cij_0": (0.5, 1.1),
            "sij_0": (-0.5, 0.5),
        }

        decision = _branch_variable(node, bounds)

        self.assertEqual(decision, ("sij_0", 0.0))

    def test_parametric_pobbt_rows_enter_node_and_raw_multiplier_surface(self):
        case = build_chorded_mesh_case()
        pool = build_ring_perspective_obbt_pool(case)
        base = solve_ring_socp_node(case, -1, build_ring_root_bounds(case))

        node = solve_ring_socp_node(
            case,
            -1,
            build_ring_root_bounds(case),
            parametric_obbt_cuts=pool.cuts,
        )

        categories = dict(node.raw_constraint_inventory_category_counts)
        pobbt_rows = tuple(
            row
            for row in node.raw_pst_parametric_rows
            if row.quantity.startswith("parametric_obbt_")
        )
        self.assertIn(node.solver_status, SOLVED_STATUSES)
        self.assertEqual(categories["parametric_obbt"], len(pool.cuts))
        self.assertEqual(len(pobbt_rows), len(pool.cuts))
        self.assertEqual(
            node.raw_pst_parametric_row_count,
            base.raw_pst_parametric_row_count + len(pool.cuts),
        )
        self.assertTrue(
            all(len(row.technology_coefficients) == len(case.tap_values) for row in pobbt_rows)
        )
        self.assertTrue(
            any(
                abs(value) > 1e-9
                for row in pobbt_rows
                for value in row.technology_coefficients
            )
        )
        self.assertLessEqual(
            max(row.active_residual for row in pobbt_rows),
            1e-7,
        )
        coefficients, _constant, reconstruction_gap = (
            _raw_symbolic_multiplier_node_cut(node, case.tap_values)
        )
        selected_idx = case.tap_values.index(node.tap)
        self.assertLessEqual(reconstruction_gap, 1e-6)
        self.assertTrue(
            any(
                abs(value) > 1e-10
                for idx, value in enumerate(coefficients)
                if idx != selected_idx
            )
        )
        oracle = solve_ring_fixed_tap_spatial_bnb(
            case,
            -1,
            max_nodes=1,
            gap_tolerance=1.0,
            parametric_obbt_cuts=pool.cuts,
        )
        self.assertTrue(
            all(
                dict(leaf.node.raw_constraint_inventory_category_counts)[
                    "parametric_obbt"
                ]
                == len(pool.cuts)
                for leaf in oracle.leaves
            )
        )

    def test_gap_gate_rejects_nonfinite_or_reversed_bounds(self):
        self.assertFalse(_gap_closed(1.0, float("inf"), 1e-3))
        self.assertFalse(_gap_closed(1.0, float("nan"), 1e-3))
        self.assertFalse(_gap_closed(1.0, 1.1, 1e-3))
        self.assertTrue(_gap_closed(1.0, 0.9995, 1e-3))

    def test_fixed_tap_socp_node_solves_below_ac_upper_bound(self):
        case = RingACCase.sample()
        bounds = build_ring_root_bounds(case)
        ac_upper = ring_ac_lifted_objective(case, solve_ring_fixed_tap(case, -1))

        node = solve_ring_socp_node(case, -1, bounds)

        self.assertIn(node.solver_status, SOLVED_STATUSES)
        self.assertLessEqual(node.objective_value, ac_upper + 1e-7)
        self.assertIn(node.solver_name, {"GUROBI", "CLARABEL"})
        self.assertEqual(node.branch_count, 3)
        self.assertGreaterEqual(node.max_angle_residual, 0.0)

    def test_meshed_socp_objective_covers_every_non_slack_bus(self):
        case = RingACCase(
            branches=(
                RingBranch(0, 1, 0.01, 0.10, True),
                RingBranch(1, 2, 0.015, 0.12),
                RingBranch(2, 3, 0.02, 0.18),
                RingBranch(3, 0, 0.012, 0.11),
                RingBranch(0, 2, 0.018, 0.16),
            ),
            pq_loads=((0.0, 0.0), (0.02, 0.005), (0.015, 0.005), (0.01, 0.0025)),
            tap_values=(-1, 0, 1),
            step_deg=0.2,
            tap_weight=0.0,
            loss_weight=1.0,
            angle_weight=0.1,
            voltage_weight=0.1,
            initial_values=(-0.01, -0.01, -0.01, 0.999, 0.999, 0.999),
        )

        node = solve_ring_socp_node(case, -1, build_ring_root_bounds(case))

        self.assertIn(node.solver_status, SOLVED_STATUSES)
        self.assertEqual(len(node.abs_theta_values), case.bus_count - 1)
        self.assertTrue(
            all(
                bound + 1e-7 >= abs(theta)
                for bound, theta in zip(node.abs_theta_values, node.theta_values[1:])
            )
        )
        self.assertGreaterEqual(
            node.voltage_deviation_value + 1e-7,
            max(0.5 * abs(value - 1.0) for value in node.v_sq[1:]),
        )
        expected = (
            node.loss_value
            + case.angle_weight * sum(node.abs_theta_values) / (case.bus_count - 1)
            + case.voltage_weight * node.voltage_deviation_value
        )
        self.assertAlmostEqual(node.objective_value, expected, places=7)

    def test_meshed_nonzero_tap_cannot_pass_with_only_infeasible_leaves(self):
        case = RingACCase(
            branches=(
                RingBranch(0, 1, 0.01, 0.10, True),
                RingBranch(1, 2, 0.015, 0.12),
                RingBranch(2, 3, 0.02, 0.18),
                RingBranch(3, 0, 0.012, 0.11),
                RingBranch(0, 2, 0.018, 0.16),
            ),
            pq_loads=((0.0, 0.0), (0.02, 0.005), (0.015, 0.005), (0.01, 0.0025)),
            tap_values=(-1, 0, 1),
            step_deg=0.2,
            tap_weight=0.0,
            loss_weight=1.0,
            angle_weight=0.1,
            voltage_weight=0.1,
            initial_values=(-0.01, -0.01, -0.01, 0.999, 0.999, 0.999),
        )

        result = solve_ring_fixed_tap_spatial_bnb(
            case,
            -1,
            max_nodes=3,
            min_solved_nodes=3,
            gap_tolerance=2.5e-4,
            use_kocuk_callback_policy=True,
        )

        self.assertTrue(isfinite(result.lower_bound))
        self.assertTrue(isfinite(result.upper_bound))
        self.assertTrue(isfinite(result.gap))
        self.assertTrue(
            any(leaf.node.solver_status in SOLVED_STATUSES for leaf in result.leaves)
        )

    def test_fixed_tap_spatial_bnb_can_run_without_node_budget_to_gap_closure(self):
        result = solve_ring_fixed_tap_spatial_bnb(
            RingACCase.sample(),
            6,
            max_nodes=None,
            gap_tolerance=1e-4,
            use_kocuk_callback_policy=True,
        )

        self.assertEqual(result.status, "PASS")
        self.assertLessEqual(result.gap, 1e-4)
        self.assertEqual(result.coverage.status, "PASS")
        self.assertGreater(result.solved_node_count, 0)
        self.assertTrue(all(leaf.reason != "node_limit" for leaf in result.leaves))

    def test_fixed_tap_socp_node_records_solver_dual_metadata(self):
        case = RingACCase.sample()
        node = solve_ring_socp_node(case, -1, build_ring_root_bounds(case))

        self.assertTrue(node.dual_available)
        self.assertGreater(node.dual_constraint_count, 0)
        self.assertEqual(node.dual_soc_constraint_count, node.branch_count)
        self.assertEqual(node.dual_objective_source, "constraint_constant_reconstruction")
        self.assertLessEqual(node.dual_objective_gap, 1e-6)
        self.assertEqual(node.raw_pst_balance_dual_row_count, 2)
        self.assertEqual(
            node.raw_pst_balance_dual_status,
            "PST_DEPENDENT_BALANCE_DUAL_ROWS_EXTRACTED_NOT_PARAMETRIC_CUT",
        )
        self.assertGreater(node.max_raw_pst_balance_dual_abs, 0.0)
        self.assertEqual(
            {row.row_id for row in node.raw_pst_balance_dual_rows},
            {"balance_p_node_1", "balance_q_node_1"},
        )
        self.assertEqual(node.raw_pst_parametric_row_count, 5)
        self.assertEqual(
            node.raw_pst_parametric_row_status,
            "PST_BALANCE_AND_LOSS_EPIGRAPH_EXPORTED_AS_FINITE_DOMAIN_ROWS",
        )
        self.assertEqual(node.raw_pst_loss_dual_row_count, 1)
        self.assertEqual(node.raw_pst_constraint_dual_row_count, 3)
        self.assertGreater(node.max_raw_pst_loss_dual_abs, 0.0)
        self.assertLessEqual(node.max_raw_pst_parametric_row_residual, 1e-7)
        self.assertEqual(
            {row.source_dual_row_id for row in node.raw_pst_parametric_rows},
            {
                "balance_p_node_1",
                "balance_q_node_1",
                "loss_epigraph_total_real_injection",
            },
        )
        self.assertTrue(
            all(row.form == "W_x_ge_r_minus_T_y" for row in node.raw_pst_parametric_rows)
        )
        loss_rows = tuple(
            row
            for row in node.raw_pst_parametric_rows
            if row.source_dual_row_id == "loss_epigraph_total_real_injection"
        )
        self.assertEqual(len(loss_rows), 1)
        self.assertEqual(loss_rows[0].quantity, "loss_epigraph")
        self.assertEqual(loss_rows[0].x_coefficients[-1], 1.0)
        selected_idx = case.tap_values.index(-1)
        self.assertTrue(
            all(
                len(row.x_coefficients_by_tap) == len(case.tap_values)
                for row in node.raw_pst_parametric_rows
            )
        )
        self.assertTrue(
            all(
                row.x_coefficients_by_tap[selected_idx] == row.x_coefficients
                for row in node.raw_pst_parametric_rows
            )
        )
        tap_domain_matrix_delta_l1 = sum(
            abs(selected - other)
            for row in node.raw_pst_parametric_rows
            for other_idx, other_coefficients in enumerate(row.x_coefficients_by_tap)
            if other_idx != selected_idx
            for selected, other in zip(row.x_coefficients, other_coefficients)
        )
        self.assertGreater(tap_domain_matrix_delta_l1, 0.0)

    def test_fixed_tap_socp_node_records_full_raw_constraint_inventory(self):
        node = solve_ring_socp_node(RingACCase.sample(), -1, build_ring_root_bounds(RingACCase.sample()))

        category_counts = dict(node.raw_constraint_inventory_category_counts)
        category_contributions = dict(node.raw_constraint_inventory_category_dual_objective_contributions)

        self.assertEqual(
            node.raw_constraint_inventory_status,
            "ALL_SOLVER_CONSTRAINTS_AUDITED_NOT_ALL_EXPORTED_AS_CUTS",
        )
        self.assertEqual(
            node.raw_constraint_inventory_dual_constraint_count,
            node.dual_constraint_count,
        )
        self.assertEqual(
            node.raw_constraint_inventory_soc_constraint_count,
            node.dual_soc_constraint_count,
        )
        self.assertEqual(category_counts["edge_soc"], node.branch_count)
        self.assertGreater(category_counts["angle_envelope"], 0)
        self.assertGreater(category_counts["box_bound"], 0)
        self.assertEqual(category_counts["loss_epigraph"], 1)
        self.assertGreaterEqual(category_counts["power_balance"], 4)
        self.assertEqual(
            node.raw_constraint_inventory_pst_dependent_count,
            node.raw_pst_constraint_dual_row_count,
        )
        self.assertEqual(
            node.raw_constraint_inventory_exported_parametric_count,
            node.raw_pst_constraint_dual_row_count,
        )
        self.assertGreater(
            node.raw_constraint_inventory_unexported_count,
            node.raw_pst_constraint_dual_row_count,
        )
        self.assertLessEqual(
            node.raw_constraint_inventory_dual_objective_gap,
            1e-6,
        )
        self.assertAlmostEqual(
            node.raw_constraint_inventory_dual_objective_sum,
            node.dual_objective_value,
            places=6,
        )
        self.assertAlmostEqual(
            sum(row.dual_objective_contribution for row in node.raw_constraint_inventory_rows),
            node.dual_objective_value,
            places=6,
        )
        self.assertIn("edge_soc", category_contributions)
        self.assertIn("loss_epigraph", category_contributions)

    def test_fixed_tap_socp_node_includes_kocuk_edge_minor_ec_rows(self):
        node = solve_ring_socp_node(RingACCase.sample(), -1, build_ring_root_bounds(RingACCase.sample()))

        category_counts = dict(node.raw_constraint_inventory_category_counts)
        affine_counts = dict(node.raw_affine_recourse_category_counts)

        self.assertEqual(category_counts["edge_minor_ec"], 4 * node.branch_count)
        self.assertEqual(affine_counts["edge_minor_ec"], 4 * node.branch_count)
        self.assertTrue(
            all(
                row.category == "edge_minor_ec"
                for row in node.raw_affine_recourse_rows
                if row.source_constraint_id.startswith("edge_minor_ec_branch_")
            )
        )

    def test_ring_cycle_mccormick_separator_adds_kocuk_sep_m_rows(self):
        case = RingACCase.sample()
        bounds = build_ring_root_bounds(case)
        node = solve_ring_socp_node(case, 6, bounds, angle_constraint_ids=frozenset())

        cuts = separate_ring_cycle_mccormick_cuts(
            case,
            bounds,
            node.c_values,
            node.s_values,
            node.v_sq,
            tolerance=1e-6,
        )
        tightened = solve_ring_socp_node(
            case,
            6,
            bounds,
            angle_constraint_ids=frozenset(),
            cycle_mccormick_cuts=cuts,
        )
        category_counts = dict(tightened.raw_constraint_inventory_category_counts)
        affine_counts = dict(tightened.raw_affine_recourse_category_counts)

        self.assertGreater(len(cuts), 0)
        self.assertTrue(
            all(cut.source == "kocuk_sep_m_cycle_mccormick" for cut in cuts)
        )
        self.assertGreater(max(cut.violation for cut in cuts), 1e-3)
        self.assertEqual(category_counts["cycle_mccormick_sep"], len(cuts))
        self.assertEqual(affine_counts["cycle_mccormick_sep"], len(cuts))
        for cut in cuts:
            self.assertGreaterEqual(
                cut.evaluate(tightened.c_values, tightened.s_values, tightened.v_sq),
                cut.beta - 1e-7,
            )

    def test_kocuk_sep_m_minor_cut_is_valid_for_nonunit_rank_one_ac_point(self):
        case = RingACCase.sample()
        bounds = build_ring_root_bounds(case)
        relaxed = solve_ring_socp_node(
            case,
            6,
            bounds,
            angle_constraint_ids=frozenset(),
        )
        cuts = separate_ring_cycle_mccormick_cuts(
            case,
            bounds,
            relaxed.c_values,
            relaxed.s_values,
            relaxed.v_sq,
            tolerance=1e-6,
        )
        ac = solve_ring_fixed_tap(case, -1)
        rank_one_c = tuple(
            ac.vm_values[branch.from_bus]
            * ac.vm_values[branch.to_bus]
            * cos(ac.theta_values[branch.from_bus] - ac.theta_values[branch.to_bus])
            for branch in case.branches
        )
        rank_one_s = tuple(
            ac.vm_values[branch.from_bus]
            * ac.vm_values[branch.to_bus]
            * sin(ac.theta_values[branch.from_bus] - ac.theta_values[branch.to_bus])
            for branch in case.branches
        )
        rank_one_v = tuple(value * value for value in ac.vm_values)

        self.assertTrue(cuts)
        self.assertTrue(
            any(
                abs(coefficient) > 1e-8
                for cut in cuts
                for coefficient in cut.voltage_alpha
            )
        )
        self.assertTrue(
            all(
                cut.evaluate(rank_one_c, rank_one_s, rank_one_v) >= cut.beta - 1e-6
                for cut in cuts
            )
        )

    def test_ring_cycle_separators_use_detected_cycle_orientation_not_fixed_branch_order(self):
        base = RingACCase.sample()
        case = replace(
            base,
            branches=(
                RingBranch(1, 0, base.branches[0].r, base.branches[0].x, True),
                RingBranch(2, 1, base.branches[1].r, base.branches[1].x, False),
                RingBranch(0, 2, base.branches[2].r, base.branches[2].x, False),
            ),
        )
        bounds = build_ring_root_bounds(case)
        node = solve_ring_socp_node(case, 6, bounds, angle_constraint_ids=frozenset())

        mccormick_cuts = separate_ring_cycle_mccormick_cuts(
            case,
            bounds,
            node.c_values,
            node.s_values,
            node.v_sq,
            tolerance=1e-6,
        )
        sdp_cuts = separate_ring_cycle_sdp_cuts(
            case,
            node.c_values,
            node.s_values,
            node.v_sq,
            tolerance=1e-6,
        )

        self.assertGreater(len(mccormick_cuts), 0)
        self.assertGreater(len(sdp_cuts), 0)
        self.assertEqual(mccormick_cuts[0].cycle, (0, 1, 2))
        self.assertEqual(mccormick_cuts[0].branch_indices, (0, 1, 2))
        self.assertEqual(mccormick_cuts[0].s_signs, (-1, -1, -1))
        self.assertEqual(sdp_cuts[0].branch_indices, (0, 1, 2))
        self.assertEqual(sdp_cuts[0].s_signs, (-1, -1, -1))

    def test_ring_cycle_discretized_mccormick_separator_adds_kocuk_sep_md_rows(self):
        case = RingACCase.sample()
        bounds = build_ring_root_bounds(case)
        node = solve_ring_socp_node(case, 6, bounds, angle_constraint_ids=frozenset())

        cuts = separate_ring_cycle_discretized_mccormick_cuts(
            case,
            bounds,
            node.c_values,
            node.s_values,
            node.v_sq,
            split_variable_indices=(0, 1, 4, 5),
            tolerance=1e-6,
        )
        tightened = solve_ring_socp_node(
            case,
            6,
            bounds,
            angle_constraint_ids=frozenset(),
            cycle_mccormick_cuts=cuts,
        )
        category_counts = dict(tightened.raw_constraint_inventory_category_counts)
        affine_counts = dict(tightened.raw_affine_recourse_category_counts)

        self.assertGreater(len(cuts), 0)
        self.assertTrue(
            all(cut.source == "kocuk_sep_m_d_cycle_discretized_mccormick" for cut in cuts)
        )
        self.assertTrue(all(cut.discretized for cut in cuts))
        self.assertTrue(all(cut.partition_count == 16 for cut in cuts))
        self.assertGreater(max(cut.violation for cut in cuts), 1e-3)
        self.assertEqual(category_counts["cycle_mccormick_sep"], len(cuts))
        self.assertEqual(affine_counts["cycle_mccormick_sep"], len(cuts))
        for cut in cuts:
            self.assertGreaterEqual(
                cut.evaluate(tightened.c_values, tightened.s_values, tightened.v_sq),
                cut.beta - 1e-7,
            )

    def test_voltage_aware_cycle_cut_requires_voltage_values_for_audit(self):
        case = RingACCase.sample()
        bounds = build_ring_root_bounds(case)
        node = solve_ring_socp_node(case, 6, bounds, angle_constraint_ids=frozenset())
        cut = separate_ring_cycle_mccormick_cuts(
            case,
            bounds,
            node.c_values,
            node.s_values,
            node.v_sq,
            tolerance=1e-6,
        )[0]

        with self.assertRaisesRegex(ValueError, "v_sq_values"):
            cut.evaluate(node.c_values, node.s_values)

    def test_ring_cycle_sdp_separator_adds_kocuk_sep_s_rows(self):
        case = RingACCase.sample()
        bounds = build_ring_root_bounds(case)
        node = solve_ring_socp_node(case, 6, bounds, angle_constraint_ids=frozenset())

        cuts = separate_ring_cycle_sdp_cuts(
            case,
            node.c_values,
            node.s_values,
            node.v_sq,
            tolerance=1e-6,
        )
        tightened = solve_ring_socp_node(
            case,
            6,
            bounds,
            angle_constraint_ids=frozenset(),
            cycle_sdp_cuts=cuts,
        )
        category_counts = dict(tightened.raw_constraint_inventory_category_counts)
        affine_counts = dict(tightened.raw_affine_recourse_category_counts)

        self.assertGreater(len(cuts), 0)
        self.assertTrue(all(cut.source == "kocuk_sep_s_cycle_sdp" for cut in cuts))
        self.assertTrue(all(cut.psd_min_eigenvalue >= 0.0 for cut in cuts))
        self.assertTrue(all(cut.psd_diagonal_shift >= 0.0 for cut in cuts))
        self.assertGreater(max(cut.violation for cut in cuts), 1e-2)
        self.assertEqual(category_counts["cycle_sdp_sep"], len(cuts))
        self.assertEqual(affine_counts["cycle_sdp_sep"], len(cuts))
        for cut in cuts:
            self.assertGreaterEqual(
                cut.evaluate(tightened.c_values, tightened.s_values, tightened.v_sq),
                cut.beta - 1e-7,
            )

    def test_ring_cycle_sdp_separator_supports_kocuk_type3_four_cycle(self):
        case = RingACCase(
            branches=(
                RingBranch(0, 1, 0.01, 0.10, True),
                RingBranch(1, 2, 0.015, 0.12, False),
                RingBranch(2, 3, 0.02, 0.18, False),
                RingBranch(3, 0, 0.012, 0.11, False),
            ),
            pq_loads=((0.0, 0.0), (0.4, 0.1), (0.3, 0.1), (0.2, 0.05)),
            tap_values=(-1, 0, 1),
            step_deg=2.5,
            tap_weight=0.0,
            loss_weight=1.0,
            angle_weight=0.1,
            voltage_weight=0.1,
            initial_values=(-0.05, -0.03, -0.02, 0.98, 0.99, 0.985),
        )

        cuts = separate_ring_cycle_sdp_cuts(
            case,
            c_values=(1.0, 1.0, 1.0, -1.0),
            s_values=(0.0, 0.0, 0.0, 0.0),
            v_sq_values=(1.0, 1.0, 1.0, 1.0),
            tolerance=1e-6,
        )

        self.assertGreater(len(cuts), 0)
        self.assertEqual(cuts[0].cycle, (0, 1, 2, 3))
        self.assertEqual(cuts[0].branch_indices, (0, 1, 2, 3))
        self.assertEqual(cuts[0].s_signs, (1, 1, 1, 1))
        self.assertEqual(len(cuts[0].alpha), 12)
        self.assertGreater(cuts[0].violation, 1e-3)

    def test_ring_cycle_mccormick_separator_supports_detected_four_cycle(self):
        case = RingACCase(
            branches=(
                RingBranch(0, 1, 0.01, 0.10, True),
                RingBranch(1, 2, 0.015, 0.12, False),
                RingBranch(2, 3, 0.02, 0.18, False),
                RingBranch(3, 0, 0.012, 0.11, False),
            ),
            pq_loads=((0.0, 0.0), (0.4, 0.1), (0.3, 0.1), (0.2, 0.05)),
            tap_values=(-1, 0, 1),
            step_deg=2.5,
            tap_weight=0.0,
            loss_weight=1.0,
            angle_weight=0.1,
            voltage_weight=0.1,
            initial_values=(-0.05, -0.03, -0.02, 0.98, 0.99, 0.985),
        )
        bounds = build_ring_root_bounds(case)

        cuts = separate_ring_cycle_mccormick_cuts(
            case,
            bounds,
            c_values=(1.0, 1.0, 1.0, -1.0),
            s_values=(0.0, 0.0, 0.0, 0.0),
            v_sq_values=(1.0, 1.0, 1.0, 1.0),
            tolerance=1e-6,
        )

        self.assertGreater(len(cuts), 0)
        self.assertEqual(cuts[0].cycle, (0, 1, 2, 3))
        self.assertEqual(cuts[0].branch_indices, (0, 1, 2, 3))
        self.assertEqual(cuts[0].s_signs, (1, 1, 1, 1))
        self.assertEqual(len(cuts[0].alpha), 8)
        self.assertGreater(cuts[0].violation, 1e-3)

    def test_cycle_family_scheduler_marks_four_cycle_mccormick_supported(self):
        case = RingACCase(
            branches=(
                RingBranch(0, 1, 0.01, 0.10, True),
                RingBranch(1, 2, 0.015, 0.12, False),
                RingBranch(2, 3, 0.02, 0.18, False),
                RingBranch(3, 0, 0.012, 0.11, False),
            ),
            pq_loads=((0.0, 0.0), (0.4, 0.1), (0.3, 0.1), (0.2, 0.05)),
            tap_values=(-1, 0, 1),
            step_deg=2.5,
            tap_weight=0.0,
            loss_weight=1.0,
            angle_weight=0.1,
            voltage_weight=0.1,
            initial_values=(-0.05, -0.03, -0.02, 0.98, 0.99, 0.985),
        )

        supported = _supported_cycle_family_lengths(
            case,
            use_cycle_mccormick_cut_loop=True,
            use_cycle_sdp_cut_loop=False,
        )

        self.assertEqual(supported, (4,))

    def test_spatial_bnb_solver_backed_callback_policy_schedules_four_cycle_family(self):
        case = RingACCase(
            branches=(
                RingBranch(0, 1, 0.01, 0.10, True),
                RingBranch(1, 2, 0.015, 0.12, False),
                RingBranch(2, 3, 0.02, 0.18, False),
                RingBranch(3, 0, 0.012, 0.11, False),
            ),
            pq_loads=((0.0, 0.0), (0.4, 0.1), (0.3, 0.1), (0.2, 0.05)),
            tap_values=(-1, 0, 1),
            step_deg=2.5,
            tap_weight=0.0,
            loss_weight=1.0,
            angle_weight=0.1,
            voltage_weight=0.1,
            initial_values=(-0.05, -0.03, -0.02, 0.98, 0.99, 0.985),
        )

        result = solve_ring_fixed_tap_spatial_bnb(
            case,
            -1,
            root_bounds=build_ring_root_bounds(case),
            max_nodes=4,
            gap_tolerance=1e-3,
            use_kocuk_callback_policy=True,
            use_cycle_mccormick_cut_loop=True,
            use_cycle_sdp_cut_loop=True,
            cut_tolerance=1e-6,
            max_cut_rounds=3,
        )

        self.assertEqual(
            result.kocuk_cycle_family_scheduler_status,
            "KOCUK_DETECTED_ALL_SIMPLE_CYCLE_FAMILY_SCHEDULER",
        )
        self.assertEqual(result.supported_kocuk_cycle_family_lengths, (4,))
        self.assertEqual(result.detected_kocuk_cycle_family_count, 1)
        self.assertEqual(result.scheduled_kocuk_cycle_family_count, 1)
        self.assertEqual(result.unsupported_kocuk_cycle_family_count, 0)
        self.assertGreater(result.cycle_mccormick_separated_cut_count, 0)
        self.assertGreater(result.cycle_sdp_separated_cut_count, 0)
        self.assertEqual(result.coverage.status, "PASS")

    def test_spatial_bnb_callback_policy_schedules_chorded_meshed_cycle_families(self):
        case = RingACCase(
            branches=(
                RingBranch(0, 1, 0.01, 0.10, True),
                RingBranch(1, 2, 0.015, 0.12, False),
                RingBranch(2, 3, 0.02, 0.18, False),
                RingBranch(3, 0, 0.012, 0.11, False),
                RingBranch(0, 2, 0.018, 0.16, False),
            ),
            pq_loads=((0.0, 0.0), (0.4, 0.1), (0.3, 0.1), (0.2, 0.05)),
            tap_values=(-1, 0, 1),
            step_deg=2.5,
            tap_weight=0.0,
            loss_weight=1.0,
            angle_weight=0.1,
            voltage_weight=0.1,
            initial_values=(-0.05, -0.03, -0.02, 0.98, 0.99, 0.985),
        )

        result = solve_ring_fixed_tap_spatial_bnb(
            case,
            -1,
            root_bounds=build_ring_root_bounds(case),
            max_nodes=4,
            gap_tolerance=1e-3,
            use_kocuk_callback_policy=True,
            use_cycle_mccormick_cut_loop=True,
            use_cycle_sdp_cut_loop=True,
            cut_tolerance=1e-6,
            max_cut_rounds=3,
        )

        self.assertEqual(
            result.kocuk_cycle_topology_scope_status,
            "KOCUK_GENERAL_MESHED_SIMPLE_CYCLE_CALLBACK_SCHEDULER",
        )
        self.assertEqual(result.supported_kocuk_cycle_family_lengths, (3, 4))
        self.assertEqual(result.detected_kocuk_cycle_family_count, 3)
        self.assertEqual(result.scheduled_kocuk_cycle_family_count, 3)
        self.assertEqual(result.unsupported_kocuk_cycle_family_count, 0)
        self.assertGreater(result.cycle_mccormick_separated_cut_count, 0)
        self.assertGreater(result.cycle_sdp_separated_cut_count, 0)
        self.assertEqual(result.coverage.status, "PASS")

    def test_ring_cycle_sdp_separator_supports_detected_five_cycle(self):
        case = RingACCase(
            branches=(
                RingBranch(0, 1, 0.01, 0.10, True),
                RingBranch(1, 2, 0.015, 0.12, False),
                RingBranch(2, 3, 0.02, 0.18, False),
                RingBranch(3, 4, 0.012, 0.11, False),
                RingBranch(4, 0, 0.018, 0.16, False),
            ),
            pq_loads=((0.0, 0.0), (0.4, 0.1), (0.3, 0.1), (0.2, 0.05), (0.1, 0.03)),
            tap_values=(-1, 0, 1),
            step_deg=2.5,
            tap_weight=0.0,
            loss_weight=1.0,
            angle_weight=0.1,
            voltage_weight=0.1,
            initial_values=(-0.05, -0.03, 0.98, 0.99),
        )

        cuts = separate_ring_cycle_sdp_cuts(
            case,
            c_values=(1.0, 1.0, 1.0, 1.0, -1.0),
            s_values=(0.0, 0.0, 0.0, 0.0, 0.0),
            v_sq_values=(1.0, 1.0, 1.0, 1.0, 1.0),
            tolerance=1e-6,
        )

        self.assertGreater(len(cuts), 0)
        self.assertEqual(cuts[0].cycle, (0, 1, 2, 3, 4))
        self.assertEqual(cuts[0].branch_indices, (0, 1, 2, 3, 4))
        self.assertEqual(cuts[0].s_signs, (1, 1, 1, 1, 1))
        self.assertEqual(len(cuts[0].alpha), 15)
        self.assertGreater(cuts[0].violation, 1e-3)

    def test_ring_cycle_sdp_scheduler_marks_detected_five_cycle_supported(self):
        case = RingACCase(
            branches=(
                RingBranch(0, 1, 0.01, 0.10, True),
                RingBranch(1, 2, 0.015, 0.12, False),
                RingBranch(2, 3, 0.02, 0.18, False),
                RingBranch(3, 4, 0.012, 0.11, False),
                RingBranch(4, 0, 0.018, 0.16, False),
            ),
            pq_loads=((0.0, 0.0), (0.4, 0.1), (0.3, 0.1), (0.2, 0.05), (0.1, 0.03)),
            tap_values=(-1, 0, 1),
            step_deg=2.5,
            tap_weight=0.0,
            loss_weight=1.0,
            angle_weight=0.1,
            voltage_weight=0.1,
            initial_values=(-0.05, -0.03, 0.98, 0.99),
        )

        self.assertEqual(supported_ring_sdp_cycle_lengths(case), (5,))

    def test_ring_cycle_ms_separator_combines_kocuk_sep_m_and_sep_s_rows(self):
        case = RingACCase.sample()
        bounds = build_ring_root_bounds(case)
        node = solve_ring_socp_node(case, 6, bounds, angle_constraint_ids=frozenset())

        separated = separate_ring_cycle_ms_cuts(
            case,
            bounds,
            node.c_values,
            node.s_values,
            node.v_sq,
            tolerance=1e-6,
        )

        self.assertEqual(separated.source, "kocuk_sep_ms_cycle_mccormick_sdp")
        self.assertGreater(len(separated.mccormick_cuts), 0)
        self.assertGreater(len(separated.sdp_cuts), 0)
        self.assertEqual(
            separated.cut_count,
            len(separated.mccormick_cuts) + len(separated.sdp_cuts),
        )
        self.assertGreater(separated.max_violation, 1e-2)

    def test_ring_obbt_solves_kocuk_bound_tightening_socps(self):
        case = RingACCase.sample()
        root_bounds = build_ring_root_bounds(
            case,
            c_bounds=(0.7, 1.2),
            s_bounds=(-0.6, 0.6),
        )

        result = solve_ring_obbt_bounds(
            case,
            -1,
            root_bounds,
            improvement_tolerance=1e-6,
        )
        tightened_node = solve_ring_socp_node(case, -1, result.bounds)

        self.assertEqual(result.status, "KOCUK_OBBT_BOUNDS_TIGHTENED")
        self.assertEqual(result.source, "kocuk_3_8_optimization_based_bound_tightening")
        self.assertEqual(result.problem_count, 4 * case.branch_count)
        self.assertGreater(result.improved_bound_count, 0)
        self.assertGreater(result.max_bound_improvement, 1e-3)
        self.assertEqual(set(result.bounds), set(root_bounds))
        for name, (lo, hi) in result.bounds.items():
            root_lo, root_hi = root_bounds[name]
            self.assertGreaterEqual(lo, root_lo - 1e-8)
            self.assertLessEqual(hi, root_hi + 1e-8)
            self.assertLessEqual(lo, hi + 1e-8)
        for idx in range(case.branch_count):
            c_lo, c_hi = result.bounds[f"cij_{idx}"]
            s_lo, s_hi = result.bounds[f"sij_{idx}"]
            self.assertGreaterEqual(tightened_node.c_values[idx], c_lo - 1e-6)
            self.assertLessEqual(tightened_node.c_values[idx], c_hi + 1e-6)
            self.assertGreaterEqual(tightened_node.s_values[idx], s_lo - 1e-6)
            self.assertLessEqual(tightened_node.s_values[idx], s_hi + 1e-6)

    def test_ring_obbt_applies_kocuk_dual_based_improvement(self):
        case = RingACCase.sample()
        root_bounds = build_ring_root_bounds(
            case,
            c_bounds=(0.7, 1.2),
            s_bounds=(-0.6, 0.6),
        )

        result = solve_ring_obbt_bounds(
            case,
            -1,
            root_bounds,
            improvement_tolerance=0.0,
            use_dual_improvement=True,
        )
        tightened_node = solve_ring_socp_node(case, -1, result.bounds)

        self.assertEqual(
            result.source,
            "kocuk_3_8_optimization_and_dual_based_bound_tightening",
        )
        self.assertEqual(
            result.dual_improvement_status,
            "KOCUK_DUAL_BASED_OBBT_IMPROVEMENT",
        )
        self.assertEqual(len(result.dual_improvements), result.problem_count)
        self.assertEqual(
            result.dual_bound_row_count,
            result.problem_count * 4 * case.branch_count,
        )
        self.assertGreater(result.dual_bound_row_count, 0)
        self.assertGreater(result.max_bound_dual_abs, 0.0)
        self.assertGreater(result.dual_improved_bound_count, 0)
        self.assertGreater(result.max_dual_bound_improvement, 0.0)
        for name, (lo, hi) in result.bounds.items():
            root_lo, root_hi = root_bounds[name]
            self.assertGreaterEqual(lo, root_lo - 1e-8)
            self.assertLessEqual(hi, root_hi + 1e-8)
            self.assertLessEqual(lo, hi + 1e-8)
        for idx in range(case.branch_count):
            c_lo, c_hi = result.bounds[f"cij_{idx}"]
            s_lo, s_hi = result.bounds[f"sij_{idx}"]
            self.assertGreaterEqual(tightened_node.c_values[idx], c_lo - 1e-6)
            self.assertLessEqual(tightened_node.c_values[idx], c_hi + 1e-6)
            self.assertGreaterEqual(tightened_node.s_values[idx], s_lo - 1e-6)
            self.assertLessEqual(tightened_node.s_values[idx], s_hi + 1e-6)

    def test_fixed_tap_socp_node_exports_non_soc_affine_raw_rows(self):
        node = solve_ring_socp_node(RingACCase.sample(), -1, build_ring_root_bounds(RingACCase.sample()))

        category_counts = dict(node.raw_affine_recourse_category_counts)
        expected_non_soc_dual_rows = sum(
            row.dual_entry_count
            for row in node.raw_constraint_inventory_rows
            if row.cone_type != "soc"
        )

        self.assertEqual(
            node.raw_affine_recourse_status,
            "NON_SOC_AFFINE_ROWS_EXPORTED_SOC_CONIC_ROWS_PENDING",
        )
        self.assertEqual(node.raw_affine_recourse_row_count, expected_non_soc_dual_rows)
        self.assertEqual(
            node.raw_affine_recourse_unexported_conic_count,
            node.dual_soc_constraint_count,
        )
        self.assertLessEqual(node.max_raw_affine_recourse_residual, 1e-7)
        self.assertGreater(node.raw_affine_recourse_row_count, node.raw_pst_parametric_row_count)
        self.assertEqual(category_counts["edge_soc"], 0)
        self.assertGreater(category_counts["angle_envelope"], 0)
        self.assertGreater(category_counts["box_bound"], 0)
        self.assertGreaterEqual(category_counts["power_balance"], 4)
        self.assertEqual(category_counts["loss_epigraph"], 1)
        self.assertTrue(
            all(row.form in {"affine_expr_le_0", "affine_expr_eq_0"} for row in node.raw_affine_recourse_rows)
        )

    def test_fixed_tap_socp_node_exports_soc_conic_raw_rows(self):
        node = solve_ring_socp_node(RingACCase.sample(), -1, build_ring_root_bounds(RingACCase.sample()))

        category_counts = dict(node.raw_conic_recourse_category_counts)

        self.assertEqual(
            node.raw_conic_recourse_status,
            "SOC_CONIC_ROWS_EXPORTED_NOT_MASTER_CUTS",
        )
        self.assertEqual(node.raw_conic_recourse_row_count, node.dual_soc_constraint_count)
        self.assertEqual(node.raw_recourse_unexported_count, 0)
        self.assertEqual(category_counts["edge_soc"], node.branch_count)
        self.assertTrue(
            all(row.form == "soc_t_ge_norm_x" for row in node.raw_conic_recourse_rows)
        )
        self.assertTrue(
            all(len(row.x_coefficients) == len(row.x_constants) for row in node.raw_conic_recourse_rows)
        )
        self.assertLessEqual(node.max_raw_conic_recourse_residual, 1e-7)

    def test_spatial_branching_splits_when_angle_residual_is_open(self):
        case = RingACCase.sample()
        result = solve_ring_fixed_tap_spatial_bnb(
            case,
            -1,
            max_nodes=8,
            gap_tolerance=1e-3,
        )

        self.assertGreater(result.solved_node_count, 1)
        self.assertEqual(result.coverage.status, "PASS")
        self.assertLessEqual(result.upper_bound - result.lower_bound, 1e-3)

    def test_spatial_bnb_runs_solver_backed_dynamic_at_cut_loop(self):
        case = RingACCase.sample()
        result = solve_ring_fixed_tap_spatial_bnb(
            case,
            -1,
            max_nodes=8,
            gap_tolerance=1e-3,
            use_cut_loop=True,
        )

        self.assertEqual(result.cut_loop_status, "DYNAMIC_AT_ENVELOPE_CUT_LOOP")
        self.assertGreater(result.cut_loop_node_count, 0)
        self.assertGreater(result.cut_loop_solve_count, result.solved_node_count)
        self.assertGreater(result.separated_cut_count, 0)
        self.assertLessEqual(result.max_final_cut_violation, 1e-7)
        self.assertEqual(result.coverage.status, "PASS")

    def test_spatial_bnb_runs_kocuk_cycle_mccormick_sep_loop(self):
        result = solve_ring_fixed_tap_spatial_bnb(
            RingACCase.sample(),
            6,
            max_nodes=4,
            gap_tolerance=1e-3,
            use_cut_loop=True,
            use_cycle_mccormick_cut_loop=True,
            cut_tolerance=1e-6,
            max_cut_rounds=4,
        )

        self.assertEqual(
            result.cycle_mccormick_cut_loop_status,
            "KOCUK_SEP_M_CYCLE_CUT_LOOP",
        )
        self.assertGreater(result.cycle_mccormick_cut_loop_node_count, 0)
        self.assertGreater(result.cycle_mccormick_separated_cut_count, 0)
        self.assertLessEqual(result.max_final_cycle_mccormick_violation, 1e-6)
        self.assertTrue(
            any(
                dict(leaf.node.raw_constraint_inventory_category_counts).get(
                    "cycle_mccormick_sep",
                    0,
                )
                > 0
                for leaf in result.leaves
            )
        )

    def test_spatial_bnb_runs_kocuk_discretized_cycle_mccormick_sep_loop(self):
        result = solve_ring_fixed_tap_spatial_bnb(
            RingACCase.sample(),
            6,
            max_nodes=4,
            gap_tolerance=1e-3,
            use_cut_loop=True,
            use_cycle_mccormick_cut_loop=True,
            use_cycle_discretized_mccormick_cut_loop=True,
            cut_tolerance=1e-6,
            max_cut_rounds=4,
        )

        self.assertEqual(
            result.cycle_mccormick_cut_loop_status,
            "KOCUK_SEP_M_D_CYCLE_DISCRETIZED_CUT_LOOP",
        )
        self.assertGreater(result.cycle_mccormick_cut_loop_node_count, 0)
        self.assertGreater(result.cycle_mccormick_separated_cut_count, 0)
        self.assertLessEqual(result.max_final_cycle_mccormick_violation, 1e-6)
        self.assertTrue(
            any(
                any(
                    row.category == "cycle_mccormick_sep"
                    and row.row_id.startswith("cycle_mccormick_d_sep")
                    for row in leaf.node.raw_constraint_inventory_rows
                )
                for leaf in result.leaves
            )
        )

    def test_spatial_bnb_runs_kocuk_cycle_sdp_sep_loop(self):
        result = solve_ring_fixed_tap_spatial_bnb(
            RingACCase.sample(),
            6,
            max_nodes=4,
            gap_tolerance=1e-3,
            use_cut_loop=True,
            use_cycle_sdp_cut_loop=True,
            cut_tolerance=1e-6,
            max_cut_rounds=4,
        )

        self.assertEqual(
            result.cycle_sdp_cut_loop_status,
            "KOCUK_SEP_S_CYCLE_SDP_CUT_LOOP",
        )
        self.assertGreater(result.cycle_sdp_cut_loop_node_count, 0)
        self.assertGreater(result.cycle_sdp_separated_cut_count, 0)
        self.assertLessEqual(result.max_final_cycle_sdp_violation, 1e-6)
        self.assertTrue(
            any(
                dict(leaf.node.raw_constraint_inventory_category_counts).get(
                    "cycle_sdp_sep",
                    0,
                )
                > 0
                for leaf in result.leaves
            )
        )

    def test_spatial_bnb_runs_kocuk_cycle_ms_combined_sep_loop(self):
        result = solve_ring_fixed_tap_spatial_bnb(
            RingACCase.sample(),
            6,
            max_nodes=4,
            gap_tolerance=1e-3,
            use_cut_loop=True,
            use_cycle_mccormick_cut_loop=True,
            use_cycle_sdp_cut_loop=True,
            cut_tolerance=1e-6,
            max_cut_rounds=4,
        )

        self.assertEqual(
            result.cycle_ms_cut_loop_status,
            "KOCUK_SEP_MS_CYCLE_MCCORMICK_SDP_CUT_LOOP",
        )
        self.assertGreater(result.cycle_ms_cut_loop_node_count, 0)
        self.assertEqual(
            result.cycle_ms_separated_cut_count,
            result.cycle_mccormick_separated_cut_count
            + result.cycle_sdp_separated_cut_count,
        )
        self.assertLessEqual(result.max_final_cycle_ms_violation, 1e-6)
        self.assertTrue(
            any(
                dict(leaf.node.raw_constraint_inventory_category_counts).get(
                    "cycle_mccormick_sep",
                    0,
                )
                > 0
                and dict(leaf.node.raw_constraint_inventory_category_counts).get(
                    "cycle_sdp_sep",
                    0,
                )
                > 0
                for leaf in result.leaves
            )
        )

    def test_spatial_bnb_runs_kocuk_obbt_before_node_solves(self):
        case = RingACCase.sample()
        root_bounds = build_ring_root_bounds(
            case,
            c_bounds=(0.7, 1.2),
            s_bounds=(-0.6, 0.6),
        )
        result = solve_ring_fixed_tap_spatial_bnb(
            case,
            -1,
            root_bounds=root_bounds,
            max_nodes=6,
            gap_tolerance=1e-3,
            use_obbt_bound_tightening=True,
            use_cut_loop=True,
            cut_tolerance=1e-6,
            max_cut_rounds=4,
        )

        self.assertEqual(
            result.obbt_status,
            "KOCUK_OPTIMIZATION_BASED_BOUND_TIGHTENING",
        )
        self.assertGreater(result.obbt_node_count, 0)
        self.assertGreaterEqual(result.obbt_problem_count, 4 * case.branch_count)
        self.assertGreater(result.obbt_improved_bound_count, 0)
        self.assertGreater(result.max_obbt_bound_improvement, 1e-3)
        self.assertEqual(result.coverage.status, "PASS")

    def test_spatial_bnb_runs_kocuk_dual_obbt_improvement(self):
        case = RingACCase.sample()
        root_bounds = build_ring_root_bounds(
            case,
            c_bounds=(0.7, 1.2),
            s_bounds=(-0.6, 0.6),
        )
        result = solve_ring_fixed_tap_spatial_bnb(
            case,
            -1,
            root_bounds=root_bounds,
            max_nodes=6,
            gap_tolerance=1e-3,
            use_obbt_bound_tightening=True,
            use_obbt_dual_improvement=True,
            use_cut_loop=True,
            cut_tolerance=1e-6,
            max_cut_rounds=4,
        )

        self.assertEqual(
            result.obbt_status,
            "KOCUK_OPTIMIZATION_AND_DUAL_BASED_BOUND_TIGHTENING",
        )
        self.assertGreater(result.obbt_dual_bound_row_count, 0)
        self.assertGreater(result.max_obbt_bound_dual_abs, 0.0)
        self.assertEqual(
            result.obbt_dual_improvement_status,
            "KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT",
        )
        self.assertEqual(result.obbt_dual_improved_bound_count, 0)
        self.assertEqual(result.max_obbt_dual_bound_improvement, 0.0)
        self.assertEqual(result.coverage.status, "PASS")

    def test_spatial_bnb_runs_all_implemented_kocuk_callback_policy(self):
        case = RingACCase.sample()
        root_bounds = build_ring_root_bounds(
            case,
            c_bounds=(0.7, 1.2),
            s_bounds=(-0.6, 0.6),
        )

        result = solve_ring_fixed_tap_spatial_bnb(
            case,
            -1,
            root_bounds=root_bounds,
            max_nodes=6,
            gap_tolerance=1e-3,
            use_kocuk_callback_policy=True,
            cut_tolerance=1e-6,
            max_cut_rounds=4,
        )

        self.assertEqual(
            result.kocuk_callback_policy_status,
            "KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY",
        )
        self.assertEqual(
            result.cycle_callback_scheduler_status,
            "KOCUK_DETECTED_THREE_CYCLE_CALLBACK_SCHEDULER",
        )
        self.assertEqual(result.detected_three_cycle_count, 1)
        self.assertEqual(result.scheduled_three_cycle_count, result.detected_three_cycle_count)
        self.assertEqual(
            result.sdp_cycle_callback_scheduler_status,
            "KOCUK_DETECTED_SUPPORTED_SDP_CYCLE_CALLBACK_SCHEDULER",
        )
        self.assertEqual(result.detected_sdp_cycle_count, 1)
        self.assertEqual(result.scheduled_sdp_cycle_count, result.detected_sdp_cycle_count)
        self.assertEqual(
            result.kocuk_cycle_family_scheduler_status,
            "KOCUK_DETECTED_ALL_SIMPLE_CYCLE_FAMILY_SCHEDULER",
        )
        self.assertEqual(result.supported_kocuk_cycle_family_lengths, (3,))
        self.assertEqual(result.detected_kocuk_cycle_family_count, 1)
        self.assertEqual(
            result.scheduled_kocuk_cycle_family_count,
            result.detected_kocuk_cycle_family_count,
        )
        self.assertEqual(result.unsupported_kocuk_cycle_family_count, 0)
        self.assertEqual(result.cut_loop_status, "DYNAMIC_AT_ENVELOPE_CUT_LOOP")
        self.assertEqual(
            result.cycle_mccormick_cut_loop_status,
            "KOCUK_SEP_M_D_CYCLE_DISCRETIZED_CUT_LOOP",
        )
        self.assertEqual(result.cycle_sdp_cut_loop_status, "KOCUK_SEP_S_CYCLE_SDP_CUT_LOOP")
        self.assertEqual(
            result.cycle_ms_cut_loop_status,
            "KOCUK_SEP_M_D_S_CYCLE_DISCRETIZED_MCCORMICK_SDP_CUT_LOOP",
        )
        self.assertEqual(
            result.obbt_status,
            "KOCUK_OPTIMIZATION_AND_DUAL_BASED_BOUND_TIGHTENING",
        )
        self.assertGreater(result.obbt_problem_count, 0)
        self.assertGreater(result.obbt_dual_bound_row_count, 0)
        self.assertGreater(result.cycle_ms_separated_cut_count, 0)
        self.assertEqual(result.coverage.status, "PASS")

    def test_kocuk_callback_policy_can_certify_multi_node_branching(self):
        result = solve_ring_fixed_tap_spatial_bnb(
            RingACCase.sample(),
            -1,
            max_nodes=8,
            min_solved_nodes=3,
            gap_tolerance=1e-3,
            use_kocuk_callback_policy=True,
        )

        self.assertEqual(result.status, "PASS")
        self.assertGreaterEqual(result.solved_node_count, 3)
        self.assertGreater(result.leaf_count, 1)
        self.assertEqual(
            result.kocuk_callback_policy_status,
            "KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY",
        )
        self.assertEqual(result.coverage.status, "PASS")
        self.assertEqual(result.unsupported_kocuk_cycle_family_count, 0)

    def test_two_stage_master_selects_nonzero_pst_on_ring(self):
        result = solve_ring_two_stage_pst(case=RingACCase.sample(), max_nodes_per_tap=12)

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.best_tap, -1)
        self.assertTrue(result.zero_tap_feasible)
        self.assertGreater(result.zero_tap_objective, result.objective_value)
        self.assertTrue(result.pst_on_ring)

    def test_report_names_solver_backed_status_and_dual_limit(self):
        result = solve_ring_two_stage_pst(
            case=RingACCase.sample(),
            max_nodes_per_tap=12,
            include_branching_certificate=True,
        )
        text = render_ring_two_stage_pst_report(result)

        self.assertIn("Status: PASS", text)
        self.assertIn("solver_backed_spatial_bnb", text)
        self.assertIn("kocuk_callback_policy", text)
        self.assertIn("kocuk_edge_minor_ec_rows", text)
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
        self.assertIn("kocuk_cycle_topology_scope", text)
        self.assertIn("detected_kocuk_cycle_families", text)
        self.assertIn("scheduled_kocuk_cycle_families", text)
        self.assertIn("unsupported_kocuk_cycle_families", text)
        self.assertIn("supported_kocuk_cycle_family_lengths", text)
        self.assertIn("obbt_bound_tightening", text)
        self.assertIn("obbt_dual_improvement", text)
        self.assertIn("dynamic_at_envelope_cut_loop", text)
        self.assertIn("separated_cuts", text)
        self.assertIn("best_tap: `-1`", text)
        self.assertIn("zero_tap_feasible: `True`", text)
        self.assertIn("dual_extraction_status", text)
        self.assertIsNotNone(result.branching_certificate_oracle)
        self.assertGreater(result.branching_certificate_oracle.solved_node_count, 1)
        self.assertIn("branching_certificate_status: `PASS`", text)
        self.assertIn("branching_certificate_solved_nodes:", text)


if __name__ == "__main__":
    unittest.main()
