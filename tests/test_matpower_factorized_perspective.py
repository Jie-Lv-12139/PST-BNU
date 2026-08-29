import itertools
import math
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

import pst_decomp.matpower_perspective as matpower_perspective
import pst_decomp.matpower_perspective_solver as perspective_solver
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_kocuk import (
    build_matpower_root_bounds,
    solve_matpower_kocuk_node,
)
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.matpower_perspective import (
    build_matpower_direct_disjunction_model,
    build_matpower_perspective_obbt_pool,
    build_matpower_perspective_root_floor,
    solve_matpower_continuous_perspective_floor,
    solve_matpower_perspective_complete_recourse_cut,
    solve_matpower_perspective_recourse_cut,
    solve_matpower_perspective_reference_cut,
)
from pst_decomp.matpower_perspective_solver import (
    PerspectiveSolverFailure,
    PerspectiveTimeLimit,
    PerspectiveUserLimit,
)
from pst_decomp.parametric_obbt import ParametricOBBTCut


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")
SOLVED_STATUSES = {"optimal", "optimal_inaccurate"}


def build_two_pst_case5_study() -> MatpowerPSTCase:
    network = load_pglib_case(CASE_PATH)
    return MatpowerPSTCase(
        network=network,
        pst_devices=(
            PSTDevice(5, (-1, 0, 1), 1.0),
            PSTDevice(2, (-1, 0, 1), 1.0),
        ),
    )


class MatpowerFactorizedPerspectiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = build_two_pst_case5_study()
        cls.layout = cls.study.selector_layout
        cls.bounds = build_matpower_root_bounds(cls.study)
        cls.audit_taps = tuple(itertools.product((-1, 0, 1), repeat=2))
        cls.uniform_anchor = tuple(
            1.0 / size
            for size in cls.layout.block_sizes
            for _ in range(size)
        )

        cls.fixed_cost = {}
        cls.fixed_c_bounds = {}
        cls.perspective = {}
        for taps in cls.audit_taps:
            fixed = solve_matpower_kocuk_node(cls.study, taps, cls.bounds)
            c_lower = solve_matpower_kocuk_node(
                cls.study,
                taps,
                cls.bounds,
                objective_variable=("cij", 5),
                objective_sense="min",
            )
            c_upper = solve_matpower_kocuk_node(
                cls.study,
                taps,
                cls.bounds,
                objective_variable=("cij", 5),
                objective_sense="max",
            )
            cls.fixed_cost[taps] = fixed
            cls.fixed_c_bounds[taps] = (c_lower, c_upper)
            cls.perspective[taps] = solve_matpower_perspective_recourse_cut(
                cls.study,
                cls.layout.encode(taps),
                bounds=cls.bounds,
            )

        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("active perspective path materialized taps"),
        ):
            cls.floor = build_matpower_perspective_root_floor(
                cls.study,
                bounds=cls.bounds,
                core_weight=0.9,
            )
            cls.obbt_pool = build_matpower_perspective_obbt_pool(
                cls.study,
                bounds=cls.bounds,
                core_weight=0.9,
                variable_names=("cij_5",),
            )
            cls.uniform_recourse = solve_matpower_perspective_recourse_cut(
                cls.study,
                cls.uniform_anchor,
                bounds=cls.bounds,
            )

    def test_root_floor_reports_additive_selector_and_local_copy_dimensions(self):
        self.assertEqual(self.floor.status, "PASS")
        self.assertEqual(self.floor.selector_width, 6)
        self.assertEqual(self.floor.selector_block_sizes, (3, 3))
        self.assertEqual(self.floor.anchor_count, 7)
        self.assertEqual(self.floor.local_copy_count, 24)
        self.assertEqual(self.floor.cut_count, 7)
        self.assertEqual(self.obbt_pool.status, "PASS")
        self.assertEqual(self.obbt_pool.anchor_count, 7)
        self.assertEqual(self.obbt_pool.attempted_problem_count, 14)
        self.assertEqual(self.obbt_pool.solver_failure_count, 0)
        self.assertTrue(math.isfinite(self.floor.floor_value))

    def test_root_floor_retries_failed_anchor_with_equilibrated_profile(self):
        cut = self.perspective[(0, 0)]
        profiles = []

        def solve_with_one_failure(*args, **kwargs):
            profiles.append(kwargs["numerical_profile"])
            if len(profiles) == 1:
                raise PerspectiveSolverFailure("default profile failed")
            return cut

        with (
            patch.object(
                matpower_perspective,
                "_factorized_anchors",
                return_value=(cut.anchor,),
            ),
            patch.object(
                matpower_perspective,
                "solve_matpower_perspective_recourse_cut",
                side_effect=solve_with_one_failure,
            ),
        ):
            floor = build_matpower_perspective_root_floor(
                self.study,
                bounds=self.bounds,
            )

        self.assertEqual(
            profiles,
            ["default", "balanced_equilibration"],
        )
        self.assertEqual(floor.cuts, (cut,))
        self.assertEqual(floor.status, "PASS")

    def test_obbt_pool_retains_valid_cuts_after_one_solver_failure(self):
        cut = ParametricOBBTCut(
            sense="lower",
            variable_name="cij_5",
            variable_index=0,
            bound_coefficients=(0.0,) * self.layout.width,
            bound_constant=0.0,
            r_coefficients=(0.0,) * self.layout.width,
            q_coefficients=(1.0,),
            rhs=0.0,
            dual=(),
            source_dual_status="test_valid_cut",
        )
        with (
            patch.object(
                matpower_perspective,
                "_factorized_anchors",
                return_value=(self.uniform_anchor,),
            ),
            patch.object(
                matpower_perspective,
                "_solve_reusable_obbt_cut_with_gap",
                side_effect=((cut, 1e-8), PerspectiveSolverFailure("failed")),
            ),
            patch.object(
                matpower_perspective,
                "_solve_obbt_cut_with_gap",
                side_effect=PerspectiveSolverFailure("recovery failed"),
            ),
        ):
            pool = build_matpower_perspective_obbt_pool(
                self.study,
                bounds=self.bounds,
                variable_names=("cij_5",),
            )

        self.assertEqual(pool.status, "SOLVER_WARNING")
        self.assertEqual(pool.attempted_problem_count, 2)
        self.assertEqual(pool.solver_failure_count, 1)
        self.assertEqual(pool.cuts, (cut,))
        self.assertEqual(pool.max_dual_objective_gap, 1e-8)

    def test_obbt_pool_does_not_swallow_model_or_input_errors(self):
        with (
            patch.object(
                matpower_perspective,
                "_factorized_anchors",
                return_value=(self.uniform_anchor,),
            ),
            patch.object(
                matpower_perspective,
                "_solve_reusable_obbt_cut_with_gap",
                side_effect=ValueError("invalid model"),
            ),
        ):
            with self.assertRaisesRegex(ValueError, "invalid model"):
                build_matpower_perspective_obbt_pool(
                    self.study,
                    bounds=self.bounds,
                    variable_names=("cij_5",),
                )

    def test_obbt_pool_stops_before_starting_work_after_wall_expiry(self):
        cut = self.obbt_pool.cuts[0]
        with (
            patch.object(
                matpower_perspective,
                "_factorized_anchors",
                return_value=(self.uniform_anchor,),
            ),
            patch.object(
                matpower_perspective,
                "_solve_reusable_obbt_cut_with_gap",
                return_value=(cut, 1e-8),
            ) as solve_cut,
            patch.object(
                perspective_solver.time,
                "perf_counter",
                side_effect=(0.0, 0.1, 0.1, 0.1, 1.1, 1.2, 1.2),
            ),
        ):
            pool = build_matpower_perspective_obbt_pool(
                self.study,
                bounds=self.bounds,
                variable_names=("cij_5",),
                max_wall_seconds=1.0,
            )

        self.assertEqual(solve_cut.call_count, 1)
        self.assertEqual(pool.status, "TIME_LIMIT")
        self.assertTrue(pool.time_limit_reached)
        self.assertEqual(pool.attempted_problem_count, 1)
        self.assertEqual(pool.cuts, (cut,))
        self.assertEqual(pool.solver_failure_count, 0)

    def test_obbt_pool_wall_budget_must_be_positive_and_finite(self):
        for invalid in (True, 0.0, -1.0, math.inf, math.nan, "bad"):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "wall budget"):
                    build_matpower_perspective_obbt_pool(
                        self.study,
                        bounds=self.bounds,
                        variable_names=("cij_5",),
                        max_wall_seconds=invalid,
                    )

    def test_obbt_pool_worker_count_must_be_positive_integer(self):
        for invalid in (True, 0, -1, 1.5, "bad"):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "workers"):
                    build_matpower_perspective_obbt_pool(
                        self.study,
                        bounds=self.bounds,
                        variable_names=("cij_5",),
                        parallel_workers=invalid,
                    )

    def test_parallel_obbt_preserves_task_order_and_pure_point_validity(self):
        parallel = build_matpower_perspective_obbt_pool(
            self.study,
            bounds=self.bounds,
            core_weight=0.9,
            variable_names=("cij_5",),
            parallel_workers=2,
        )

        self.assertEqual(parallel.status, "PASS")
        self.assertEqual(parallel.workers_requested, 2)
        self.assertEqual(parallel.workers_effective, 2)
        self.assertEqual(parallel.model_build_count, 2)
        self.assertEqual(parallel.attempted_problem_count, 14)
        self.assertEqual(
            tuple((cut.variable_name, cut.sense) for cut in parallel.cuts),
            tuple((cut.variable_name, cut.sense) for cut in self.obbt_pool.cuts),
        )
        for taps in self.audit_taps:
            y = self.layout.encode(taps)
            lower_node, upper_node = self.fixed_c_bounds[taps]
            for cut in parallel.cuts:
                if cut.sense == "lower":
                    self.assertLessEqual(
                        cut.bound_value(y),
                        lower_node.c_values[5] + 5e-4,
                    )
                else:
                    self.assertGreaterEqual(
                        cut.bound_value(y),
                        upper_node.c_values[5] - 5e-4,
                    )

    def test_obbt_model_build_time_is_debited_before_solver_start(self):
        with (
            patch.object(
                matpower_perspective,
                "_build_problem",
                return_value=SimpleNamespace(),
            ),
            patch.object(
                matpower_perspective.time,
                "perf_counter",
                return_value=2.0,
            ),
            patch.object(
                matpower_perspective,
                "solve_perspective_problem",
            ) as solve_problem,
        ):
            with self.assertRaises(PerspectiveTimeLimit):
                matpower_perspective._solve_obbt_cut_with_gap(
                    self.study,
                    self.uniform_anchor,
                    bounds=self.bounds,
                    variable_name="cij_5",
                    sense="lower",
                    deadline=1.0,
                )

        solve_problem.assert_not_called()

    def test_ambiguous_solver_limit_uses_wall_clock_for_classification(self):
        model = SimpleNamespace(
            problem=object(),
            constraints=(),
            objective_constant=0.0,
        )
        with (
            patch.object(matpower_perspective, "_build_problem", return_value=model),
            patch.object(
                matpower_perspective,
                "solve_perspective_problem",
                side_effect=PerspectiveUserLimit("ambiguous limit"),
            ),
            patch.object(
                matpower_perspective.time,
                "perf_counter",
                side_effect=(0.5, 1.1),
            ),
        ):
            with self.assertRaises(PerspectiveTimeLimit):
                matpower_perspective._solve_obbt_cut_with_gap(
                    self.study,
                    self.uniform_anchor,
                    bounds=self.bounds,
                    variable_name="cij_5",
                    sense="lower",
                    deadline=1.0,
                )

    def test_factorized_recourse_matches_every_fixed_kocuk_pure_point(self):
        for taps in self.audit_taps:
            with self.subTest(taps=taps):
                perspective = self.perspective[taps]
                fixed = self.fixed_cost[taps]
                self.assertIn(perspective.solver_status, SOLVED_STATUSES)
                self.assertIn(fixed.solver_status, SOLVED_STATUSES)
                self.assertAlmostEqual(
                    perspective.primal_objective,
                    fixed.lower_bound,
                    delta=5e-4,
                )

    def test_all_dual_cuts_use_factorized_width_and_are_valid_at_pure_points(self):
        for cut in self.floor.cuts:
            self.assertEqual(len(cut.coefficients), self.layout.width)
            self.assertEqual(len(cut.anchor), self.layout.width)
            for device_index in range(len(self.layout.block_sizes)):
                block = self.layout.block_slice(device_index)
                self.assertAlmostEqual(sum(cut.anchor[block]), 1.0, delta=1e-9)

        for cut in self.obbt_pool.cuts:
            self.assertEqual(len(cut.bound_coefficients), self.layout.width)
            self.assertEqual(len(cut.r_coefficients), self.layout.width)

        for taps in self.audit_taps:
            y = self.layout.encode(taps)
            pure_objective = self.fixed_cost[taps].lower_bound
            with self.subTest(taps=taps, cut_family="recourse"):
                for cut in self.floor.cuts:
                    self.assertLessEqual(cut.value(y), pure_objective + 5e-4)
                self.assertLessEqual(self.floor.floor_value, pure_objective + 5e-4)

            lower_node, upper_node = self.fixed_c_bounds[taps]
            for cut in self.obbt_pool.cuts:
                with self.subTest(taps=taps, cut_family=f"obbt_{cut.sense}"):
                    if cut.sense == "lower":
                        self.assertLessEqual(
                            cut.bound_value(y),
                            lower_node.c_values[5] + 1e-4,
                        )
                    else:
                        self.assertGreaterEqual(
                            cut.bound_value(y),
                            upper_node.c_values[5] - 1e-4,
                        )

    def test_all_recourse_cuts_are_valid_at_fractional_product_uniform_anchor(self):
        self.assertIn(self.uniform_recourse.solver_status, SOLVED_STATUSES)
        for device_index in range(len(self.layout.block_sizes)):
            block = self.layout.block_slice(device_index)
            self.assertAlmostEqual(
                sum(self.uniform_anchor[block]),
                1.0,
                delta=1e-12,
            )
        for cut in self.floor.cuts:
            certified_tolerance = max(1e-6, cut.dual_objective_gap + 1e-8)
            self.assertLessEqual(
                cut.value(self.uniform_anchor),
                self.uniform_recourse.primal_objective + certified_tolerance,
            )

    def test_recourse_cut_includes_global_parametric_obbt_dual_gradient(self):
        selected_taps = (0, 0)
        selected_y = self.layout.encode(selected_taps)
        cut = solve_matpower_perspective_recourse_cut(
            self.study,
            selected_y,
            bounds=self.bounds,
            parametric_obbt_cuts=self.obbt_pool.cuts,
        )

        self.assertAlmostEqual(
            cut.value(selected_y),
            cut.dual_objective - cut.certification_margin,
            delta=1e-6,
        )
        for taps in self.audit_taps:
            fixed = solve_matpower_kocuk_node(
                self.study,
                taps,
                self.bounds,
                parametric_obbt_cuts=self.obbt_pool.cuts,
            )
            with self.subTest(taps=taps):
                self.assertLessEqual(
                    cut.value(self.layout.encode(taps)),
                    fixed.lower_bound + 5e-4,
                )

    def test_anchor_validation_applies_to_each_product_simplex_block(self):
        invalid_anchors = (
            (1.0, 0.0, 0.0),
            (1.0, 0.0, 0.0, 0.5, 0.5, -1e-3),
            (1.0, 0.0, 0.0, math.inf, 0.0, 0.0),
            (0.5, 0.5, 0.0, 0.4, 0.25, 0.25),
        )
        for anchor in invalid_anchors:
            with self.subTest(anchor=anchor):
                with self.assertRaises(ValueError):
                    solve_matpower_perspective_recourse_cut(
                        self.study,
                        anchor,
                        bounds=self.bounds,
                    )

    def test_direct_builder_uses_boolean_product_blocks_and_local_copies(self):
        model = build_matpower_direct_disjunction_model(
            self.study,
            bounds=self.bounds,
        )

        self.assertEqual(model.selector.shape, (self.layout.width,))
        self.assertTrue(model.selector.attributes["boolean"])
        self.assertEqual(
            tuple(copy.shape for copy in model.variables.z),
            ((3, 4), (3, 4)),
        )

        selector_only = tuple(
            constraint
            for constraint in model.constraints
            if len(constraint.variables()) == 1
            and constraint.variables()[0] is model.selector
        )
        self.assertEqual(len(selector_only), 2)
        model.selector.value = np.asarray(self.layout.encode((-1, 1)), dtype=float)
        self.assertTrue(
            all(constraint.violation() <= 1e-10 for constraint in selector_only)
        )
        model.selector.value = np.asarray((1, 0, 0, 0, 0, 0), dtype=float)
        self.assertTrue(any(constraint.violation() >= 0.9 for constraint in selector_only))

    def test_continuous_perspective_floor_is_global_and_solver_backed(self):
        result = solve_matpower_continuous_perspective_floor(
            (self.study,),
            nominal_probabilities=(1.0,),
            total_variation_radius=0.0,
            bounds_by_scenario=(self.bounds,),
        )

        self.assertEqual(result.status, "PASS")
        self.assertLessEqual(result.dual_objective_gap, 1e-4)
        self.assertTrue(math.isfinite(result.floor_value))
        for device_index in range(len(self.layout.block_sizes)):
            block = self.layout.block_slice(device_index)
            self.assertAlmostEqual(
                sum(result.selector_values[block]),
                1.0,
                places=7,
            )
        for taps, fixed in self.fixed_cost.items():
            with self.subTest(taps=taps):
                self.assertLessEqual(
                    result.floor_value,
                    fixed.lower_bound + 1e-5,
                )

    def test_conditional_continuous_floor_is_valid_for_matching_pure_taps(self):
        selected_index = self.layout.block_slice(0).start
        result = solve_matpower_continuous_perspective_floor(
            (self.study,),
            nominal_probabilities=(1.0,),
            total_variation_radius=0.0,
            bounds_by_scenario=(self.bounds,),
            fixed_selector_index=selected_index,
        )

        self.assertEqual(result.status, "PASS")
        self.assertAlmostEqual(
            result.selector_values[selected_index],
            1.0,
            places=7,
        )
        for taps, fixed in self.fixed_cost.items():
            if taps[0] != -1:
                continue
            with self.subTest(taps=taps):
                self.assertLessEqual(
                    result.floor_value,
                    fixed.lower_bound + 1e-5,
                )

    def test_complete_recourse_cut_is_exact_when_artificial_slack_is_zero(self):
        anchor = self.layout.encode((0, 0))
        cut = solve_matpower_perspective_complete_recourse_cut(
            self.study,
            anchor,
            bounds=self.bounds,
        )

        self.assertLessEqual(cut.dual_objective_gap, 1e-4)
        self.assertLessEqual(cut.artificial_slack, 1e-8)
        self.assertEqual(cut.artificial_penalty, 1e6)
        self.assertGreater(cut.softened_constraint_count, 0)
        self.assertAlmostEqual(
            cut.primal_objective,
            self.fixed_cost[(0, 0)].lower_bound,
            delta=5e-4,
        )
        for taps, fixed in self.fixed_cost.items():
            with self.subTest(taps=taps):
                self.assertLessEqual(
                    cut.value(self.layout.encode(taps)),
                    fixed.lower_bound + 5e-4,
                )

    def test_complete_recourse_slack_scaling_preserves_penalty_value(self):
        leaf_bounds = dict(self.bounds)
        leaf_bounds.update({
            "sij_1": (0.0, 0.605),
            "sij_2": (-0.605, 0.0),
            "sij_5": (0.0, 0.605),
        })
        anchor = self.layout.encode((0, 0))
        penalty = 1e6

        model = matpower_perspective._build_problem(
            self.study,
            anchor,
            leaf_bounds,
            variable_name=None,
            sense="lower",
            artificial_penalty=penalty,
        )
        cut = matpower_perspective._solve_recourse_model_cut(
            model,
            10.0,
        )
        scaled_slack = float(
            np.asarray(model.artificial_slack.variables()[0].value)
        )

        self.assertGreater(cut.artificial_slack, 1e-8)
        self.assertEqual(cut.artificial_penalty, penalty)
        self.assertAlmostEqual(
            scaled_slack / math.sqrt(penalty),
            cut.artificial_slack,
            delta=1e-12,
        )
        self.assertAlmostEqual(
            math.sqrt(penalty) * scaled_slack,
            penalty * cut.artificial_slack,
            delta=1e-8,
        )
        self.assertLessEqual(cut.dual_objective_gap, 1e-4)
        self.assertTrue(math.isfinite(cut.primal_objective))

    def test_complete_recourse_cut_dualizes_leaf_infeasible_at_anchor(self):
        leaf_bounds = dict(self.bounds)
        leaf_bounds.update({
            "sij_1": (0.0, 0.605),
            "sij_2": (-0.605, 0.0),
            "sij_5": (0.0, 0.605),
        })
        anchor = self.layout.encode((0, 0))
        anchor_node = solve_matpower_kocuk_node(
            self.study,
            (0, 0),
            leaf_bounds,
        )
        cut = solve_matpower_perspective_complete_recourse_cut(
            self.study,
            anchor,
            bounds=leaf_bounds,
        )

        self.assertEqual(anchor_node.solver_status, "infeasible")
        self.assertGreater(cut.artificial_slack, 1e-8)
        self.assertLessEqual(cut.dual_objective_gap, 1e-4)
        self.assertTrue(math.isfinite(cut.value(anchor)))
        for taps in ((-1, 1), (0, 1), (1, 0), (1, 1)):
            fixed = solve_matpower_kocuk_node(
                self.study,
                taps,
                leaf_bounds,
            )
            with self.subTest(taps=taps):
                self.assertIn(fixed.solver_status, SOLVED_STATUSES)
                self.assertLessEqual(
                    cut.value(self.layout.encode(taps)),
                    fixed.lower_bound + 5e-4,
                )

    def test_complete_recourse_penalty_must_be_positive_and_finite(self):
        for invalid in (True, 0.0, -1.0, math.inf, math.nan, "bad"):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "finite and positive"):
                    solve_matpower_perspective_complete_recourse_cut(
                        self.study,
                        self.uniform_anchor,
                        bounds=self.bounds,
                        artificial_penalty=invalid,
                    )

    def test_unsupported_angle_interval_keeps_ec_and_skips_at_rows(self):
        positions = {
            bus.bus_id: index
            for index, bus in enumerate(self.study.network.buses)
        }
        variables = matpower_perspective._make_variables(self.study)
        constraints = []
        ec_plane = (1, 3, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0)
        with (
            patch.object(
                matpower_perspective,
                "supported_angle_interval",
                return_value=None,
            ),
            patch.object(
                matpower_perspective,
                "edge_minor_ec_planes",
                return_value=(ec_plane,),
            ) as edge_planes,
            patch.object(
                matpower_perspective,
                "compute_at_planes",
                side_effect=AssertionError("AT rows must be skipped"),
            ) as at_planes,
        ):
            matpower_perspective._add_edge_and_at(
                self.study,
                self.bounds,
                0,
                variables,
                constraints,
                positions,
            )

        self.assertEqual(len(constraints), 1)
        edge_planes.assert_called_once()
        at_planes.assert_not_called()

    def test_common_core_complete_recourse_omits_box_dependent_ec_and_at(self):
        anchor = self.layout.encode((0, 0))
        with (
            patch.object(
                matpower_perspective,
                "edge_minor_ec_planes",
                side_effect=AssertionError(
                    "common-core diagnostic must omit EC rows"
                ),
            ) as edge_planes,
            patch.object(
                matpower_perspective,
                "compute_at_planes",
                side_effect=AssertionError(
                    "common-core diagnostic must omit AT rows"
                ),
            ) as at_planes,
        ):
            cut = solve_matpower_perspective_complete_recourse_cut(
                self.study,
                anchor,
                bounds=self.bounds,
                artificial_penalty=1e6,
                use_edge_minor_cuts=False,
                use_angle_envelopes=False,
                time_limit_seconds=10.0,
            )

        edge_planes.assert_not_called()
        at_planes.assert_not_called()
        self.assertIn(cut.solver_status, SOLVED_STATUSES)
        self.assertLessEqual(cut.dual_objective_gap, 1e-4)
        self.assertTrue(math.isfinite(cut.value(anchor)))

    def test_common_core_reference_selector_omits_ec_and_at(self):
        anchor = self.layout.encode((0, 0))
        with (
            patch.object(
                matpower_perspective,
                "edge_minor_ec_planes",
                side_effect=AssertionError(
                    "common-core selector must omit EC rows"
                ),
            ) as edge_planes,
            patch.object(
                matpower_perspective,
                "compute_at_planes",
                side_effect=AssertionError(
                    "common-core selector must omit AT rows"
                ),
            ) as at_planes,
        ):
            bundle = solve_matpower_perspective_reference_cut(
                self.study,
                anchor,
                anchor,
                reference_id="common_core",
                bounds=self.bounds,
                objective_tolerance=1e-5,
                feasibility_tolerance=1e-7,
                reference_linf_weight=0.0,
                selection_order="reference_dual_feasible",
                artificial_penalty=1e6,
                use_edge_minor_cuts=False,
                use_angle_envelopes=False,
                time_limit_seconds=20.0,
            )

        edge_planes.assert_not_called()
        at_planes.assert_not_called()
        self.assertTrue(bundle.selection.success)
        self.assertIsNotNone(bundle.selected_cut)
        self.assertFalse(bundle.selection.secondary_objective_fallback)
        self.assertFalse(bundle.selection.fallback_recovery_attempted)


if __name__ == "__main__":
    unittest.main()
