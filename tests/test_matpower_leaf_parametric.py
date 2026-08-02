import itertools
import math
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pst_decomp.matpower_leaf_parametric as leaf_parametric_module
from pst_decomp.matpower_acopf import solve_fixed_tap_acopf
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_kocuk import (
    build_matpower_root_bounds,
    solve_matpower_kocuk_node,
)
from pst_decomp.matpower_leaf_parametric import (
    MatpowerLeafParametricBundle,
    MatpowerLeafParametricCut,
    select_matpower_leaf_parametric_obbt_targets,
    solve_matpower_leaf_parametric_bundle,
    solve_matpower_leaf_parametric_cglp,
    solve_matpower_leaf_partition_reference_pool,
    solve_matpower_leaf_source_reference_pool,
    solve_matpower_leaf_local_parametric_obbt,
)
from pst_decomp.matpower_luo import solve_matpower_luo_decomposition
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.matpower_obbt import solve_matpower_obbt_bounds
from pst_decomp.matpower_optimal_cut_separation import (
    solve_matpower_optimal_partition_separation,
)
from pst_decomp.matpower_perspective import (
    MatpowerPerspectiveFeasibilityCut,
    MatpowerPerspectiveRecourseCut,
    solve_matpower_perspective_complete_recourse_cut,
)
from pst_decomp.matpower_perspective_solver import PerspectiveSolverFailure
from pst_decomp.matpower_spatial_bnb import (
    MatpowerSpatialLeaf,
    solve_matpower_fixed_tap_spatial_bnb,
)


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")
SOLVED_STATUSES = {"optimal", "optimal_inaccurate"}


class MatpowerLeafParametricTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        network = load_pglib_case(CASE_PATH)
        cls.study = MatpowerPSTCase(
            network=network,
            pst_devices=(
                PSTDevice(5, (-1, 0, 1), 1.0),
                PSTDevice(2, (-1, 0, 1), 1.0),
            ),
        )
        cls.taps = (0, 0)
        cls.layout = cls.study.selector_layout
        cls.spatial = solve_matpower_fixed_tap_spatial_bnb(
            cls.study,
            cls.taps,
            max_nodes=15,
            max_wall_seconds=20.0,
            use_kocuk_callback_policy=False,
            use_edge_minor_cuts=True,
            use_angle_envelopes=True,
            ac_time_limit_seconds=5.0,
        )
        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("leaf bundle enumerated tap vectors"),
        ):
            cls.bundle = solve_matpower_leaf_parametric_bundle(
                cls.study,
                cls.taps,
                cls.spatial.leaves,
                max_wall_seconds=20.0,
            )
        cls.cglp = solve_matpower_leaf_parametric_cglp(
            scenario="case5_leaf_parametric",
            y_current=cls.layout.encode(cls.taps),
            block_sizes=cls.layout.block_sizes,
            bundle=cls.bundle,
        )
        cls.local_bounds = build_matpower_root_bounds(cls.study)
        cls.local_fixed_obbt = solve_matpower_obbt_bounds(
            cls.study,
            cls.taps,
            cls.local_bounds,
            branch_indices=(5,),
            use_dual_improvement=False,
            max_wall_seconds=10.0,
        )
        cls.local_leaf = MatpowerSpatialLeaf(
            leaf_id=100,
            depth=0,
            bounds=cls.local_bounds,
            node=solve_matpower_kocuk_node(
                cls.study,
                cls.taps,
                cls.local_bounds,
            ),
            termination="local_parametric_obbt_test",
            fixed_tap_obbt=cls.local_fixed_obbt,
        )
        cls.local_parametric_obbt = (
            solve_matpower_leaf_local_parametric_obbt(
                cls.study,
                cls.layout.encode(cls.taps),
                cls.local_leaf,
                max_targets=2,
                max_wall_seconds=8.0,
            )
        )

    def test_bundle_covers_every_spatial_leaf_with_solver_backed_dual(self):
        self.assertEqual(self.spatial.coverage.status, "PASS")
        self.assertEqual(self.bundle.status, "PASS")
        self.assertTrue(self.bundle.complete)
        self.assertEqual(
            len(self.bundle.cuts),
            len(self.spatial.leaves),
        )
        self.assertEqual(
            self.bundle.artificial_leaf_count,
            self.spatial.certified_infeasible_leaf_count,
        )
        self.assertGreater(self.bundle.artificial_leaf_count, 0)
        self.assertTrue(all(
            record.cut.artificial_penalty == 0.0
            for record in self.bundle.cuts
            if record.fixed_node_status in SOLVED_STATUSES
        ))
        self.assertTrue(all(
            record.cut.artificial_penalty == 1e6
            for record in self.bundle.cuts
            if record.feasibility_cut is not None
        ))
        self.assertEqual(
            self.bundle.feasibility_cut_attempted_count,
            self.spatial.certified_infeasible_leaf_count,
        )
        self.assertEqual(
            self.bundle.feasibility_cut_required_count,
            self.spatial.certified_infeasible_leaf_count,
        )
        self.assertEqual(
            self.bundle.feasibility_cut_count,
            self.bundle.feasibility_cut_required_count,
        )
        self.assertGreater(
            self.bundle.min_feasibility_anchor_margin,
            leaf_parametric_module.LEAF_FEASIBILITY_ANCHOR_MARGIN_TOLERANCE,
        )
        self.assertTrue(all(
            record.cut.dual_objective_gap
            <= leaf_parametric_module.LEAF_DUAL_ABSOLUTE_GAP_TOLERANCE
            or record.cut.dual_relative_gap
            <= leaf_parametric_module.LEAF_DUAL_RELATIVE_GAP_TOLERANCE
            for record in self.bundle.cuts
        ))
        self.assertTrue(math.isfinite(self.bundle.max_dual_relative_gap))
        self.assertTrue(self.bundle.dual_audit_pass)
        self.assertLessEqual(self.bundle.max_selected_closure_gap, 0.01)

    def test_common_core_complete_recourse_lower_bounds_every_leaf_model(self):
        anchor = self.layout.encode(self.taps)
        common = solve_matpower_perspective_complete_recourse_cut(
            self.study,
            anchor,
            bounds=build_matpower_root_bounds(self.study),
            artificial_penalty=1e6,
            use_edge_minor_cuts=False,
            use_angle_envelopes=False,
            time_limit_seconds=10.0,
        )

        self.assertIn(common.solver_status, SOLVED_STATUSES)
        self.assertLessEqual(common.dual_objective_gap, 1e-4)
        for record in self.bundle.cuts:
            with self.subTest(leaf_id=record.leaf_id):
                self.assertLessEqual(
                    common.primal_objective,
                    record.cut.primal_objective + 1e-4,
                )

    def test_inherited_partition_reference_cglp_is_global_and_non_enumerative(self):
        reference_taps = (1, -1)
        reference = self.layout.encode(reference_taps)
        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("partition separator enumerated taps"),
        ):
            pool = solve_matpower_leaf_partition_reference_pool(
                self.study,
                self.bundle,
                (("current_mp", reference),),
                scenario="case5_partition_transfer",
                max_wall_seconds=20.0,
            )

        self.assertEqual(pool.status, "PASS")
        self.assertEqual(
            pool.attempted_leaf_solve_count,
            len(self.spatial.leaves),
        )
        row = pool.rows[0]
        self.assertEqual(row.status, "PASS")
        self.assertIsNotNone(row.cglp)
        self.assertIsNotNone(row.selected_cglp)
        self.assertEqual(row.selected_row_count, len(self.spatial.leaves))
        self.assertLessEqual(row.cglp.max_certificate_residual, 1e-7)
        self.assertLessEqual(row.selected_cglp.max_certificate_residual, 1e-7)
        self.assertGreater(
            row.cglp.scenario_cut.value(reference),
            solve_matpower_kocuk_node(
                self.study,
                reference_taps,
                build_matpower_root_bounds(self.study),
            ).lower_bound,
        )
        for taps in itertools.product((-1, 0, 1), repeat=2):
            ac = solve_fixed_tap_acopf(
                self.study,
                taps,
                time_limit_seconds=10.0,
            )
            with self.subTest(taps=taps):
                self.assertEqual(ac.status, "OPTIMAL")
                self.assertLessEqual(
                    row.cglp.scenario_cut.value(self.layout.encode(taps)),
                    ac.objective + 1e-3,
                )
                self.assertLessEqual(
                    row.selected_cglp.scenario_cut.value(
                        self.layout.encode(taps)
                    ),
                    ac.objective + 1e-3,
                )

    def test_fractional_partition_pool_reuses_one_socp_model_per_leaf(self):
        core = tuple(
            1.0 / size
            for size in self.layout.block_sizes
            for _index in range(size)
        )
        first_face = (0.8, 0.1, 0.1) + core[3:]
        second_face = core[:3] + (0.1, 0.8, 0.1)
        references = (
            ("core", core),
            ("first_face", first_face),
            ("second_face", second_face),
        )
        with (
            patch.object(
                MatpowerPSTCase,
                "tap_vectors",
                side_effect=AssertionError(
                    "fractional partition separator enumerated taps"
                ),
            ),
            patch.object(
                leaf_parametric_module,
                "solve_matpower_perspective_complete_recourse_cut",
                side_effect=AssertionError(
                    "fractional partition separator rebuilt the SOCP"
                ),
            ),
        ):
            pool = solve_matpower_leaf_partition_reference_pool(
                self.study,
                self.bundle,
                references,
                scenario="case5_fractional_partition_reuse",
                select_optimal_face=False,
                max_wall_seconds=20.0,
            )

        self.assertEqual(pool.status, "PASS")
        self.assertEqual(len(pool.rows), len(references))
        self.assertEqual(pool.model_build_count, len(self.spatial.leaves))
        self.assertEqual(
            pool.reoptimization_count,
            len(references) * len(self.spatial.leaves),
        )
        self.assertEqual(
            pool.attempted_leaf_solve_count,
            pool.reoptimization_count,
        )
        self.assertTrue(all(row.cglp is not None for row in pool.rows))
        self.assertTrue(all(row.selected_cglp is None for row in pool.rows))
        for taps in itertools.product((-1, 0, 1), repeat=2):
            ac = solve_fixed_tap_acopf(
                self.study,
                taps,
                time_limit_seconds=10.0,
            )
            with self.subTest(taps=taps):
                self.assertEqual(ac.status, "OPTIMAL")
                for row in pool.rows:
                    self.assertLessEqual(
                        row.cglp.scenario_cut.value(
                            self.layout.encode(taps)
                        ),
                        ac.objective + 1e-3,
                    )

    def test_fractional_partition_pool_recovers_one_reused_solver_failure(self):
        core = tuple(
            1.0 / size
            for size in self.layout.block_sizes
            for _index in range(size)
        )
        original_solve = (
            leaf_parametric_module.solve_matpower_perspective_complete_recourse_workspace
        )
        call_count = 0

        def fail_first_reoptimization(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise PerspectiveSolverFailure("injected reusable failure")
            return original_solve(*args, **kwargs)

        with patch.object(
            leaf_parametric_module,
            "solve_matpower_perspective_complete_recourse_workspace",
            side_effect=fail_first_reoptimization,
        ):
            pool = solve_matpower_leaf_partition_reference_pool(
                self.study,
                self.bundle,
                (("core", core),),
                scenario="case5_fractional_partition_recovery",
                select_optimal_face=False,
                max_wall_seconds=20.0,
            )

        self.assertEqual(pool.status, "PASS")
        self.assertEqual(pool.solver_recovery_attempt_count, 1)
        self.assertEqual(pool.solver_recovered_cut_count, 1)
        self.assertEqual(pool.solver_recovery_failure_count, 0)
        self.assertEqual(
            pool.model_build_count,
            len(self.spatial.leaves) + 1,
        )
        self.assertEqual(
            pool.reoptimization_count,
            len(self.spatial.leaves),
        )

    def test_fractional_partition_pool_refines_one_dual_gap(self):
        core = tuple(
            1.0 / size
            for size in self.layout.block_sizes
            for _index in range(size)
        )
        original_solve = (
            leaf_parametric_module.solve_matpower_perspective_complete_recourse_workspace
        )
        call_count = 0

        def return_one_bad_dual_gap(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            cut = original_solve(*args, **kwargs)
            if call_count == 1:
                return replace(cut, dual_objective_gap=1e3)
            return cut

        with patch.object(
            leaf_parametric_module,
            "solve_matpower_perspective_complete_recourse_workspace",
            side_effect=return_one_bad_dual_gap,
        ):
            pool = solve_matpower_leaf_partition_reference_pool(
                self.study,
                self.bundle,
                (("core", core),),
                scenario="case5_fractional_partition_refinement",
                select_optimal_face=False,
                max_wall_seconds=20.0,
            )

        self.assertEqual(pool.status, "PASS")
        self.assertEqual(pool.refinement_solve_count, 1)
        self.assertEqual(pool.refined_cut_count, 1)
        self.assertEqual(
            pool.reoptimization_count,
            len(self.spatial.leaves) + 1,
        )

    def test_fractional_partition_pool_rebuilds_after_reused_dual_gap(self):
        core = tuple(
            1.0 / size
            for size in self.layout.block_sizes
            for _index in range(size)
        )
        original_reused_solve = (
            leaf_parametric_module.solve_matpower_perspective_complete_recourse_workspace
        )
        original_fresh_solve = (
            leaf_parametric_module.solve_matpower_perspective_complete_recourse_cut
        )
        reused_call_count = 0

        def keep_first_leaf_dual_gap_bad(*args, **kwargs):
            nonlocal reused_call_count
            reused_call_count += 1
            cut = original_reused_solve(*args, **kwargs)
            if reused_call_count <= 1 + len(
                leaf_parametric_module.LEAF_DUAL_REFINEMENT_PROFILES
            ):
                return replace(cut, dual_objective_gap=1e3)
            return cut

        with (
            patch.object(
                leaf_parametric_module,
                "solve_matpower_perspective_complete_recourse_workspace",
                side_effect=keep_first_leaf_dual_gap_bad,
            ),
            patch.object(
                leaf_parametric_module,
                "solve_matpower_perspective_complete_recourse_cut",
                wraps=original_fresh_solve,
            ) as fresh_solve,
        ):
            pool = solve_matpower_leaf_partition_reference_pool(
                self.study,
                self.bundle,
                (("core", core),),
                scenario="case5_fractional_partition_fresh_refinement",
                select_optimal_face=False,
                max_wall_seconds=20.0,
            )

        self.assertEqual(pool.status, "PASS")
        self.assertEqual(
            pool.refinement_solve_count,
            len(leaf_parametric_module.LEAF_DUAL_REFINEMENT_PROFILES) + 1,
        )
        self.assertEqual(pool.refined_cut_count, 1)
        self.assertEqual(fresh_solve.call_count, 1)
        self.assertEqual(
            pool.model_build_count,
            len(self.spatial.leaves) + 1,
        )
        self.assertEqual(
            pool.reoptimization_count,
            len(self.spatial.leaves)
            + len(leaf_parametric_module.LEAF_DUAL_REFINEMENT_PROFILES),
        )

    def test_source_anchor_pareto_pool_uses_current_and_simplex_core(self):
        reference = self.layout.encode((1, -1))
        core = tuple(
            1.0 / size
            for size in self.layout.block_sizes
            for _index in range(size)
        )
        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("source Pareto pool enumerated taps"),
        ):
            pool = solve_matpower_leaf_source_reference_pool(
                self.study,
                self.taps,
                self.bundle,
                (
                    ("current_mp", reference),
                    ("simplex_core", core),
                ),
                y_separation=reference,
                scenario="case5_source_pareto",
                reference_selection_order="reference_weighted",
                max_wall_seconds=30.0,
            )

        self.assertEqual(pool.status, "PASS")
        self.assertEqual(
            pool.source_anchor_leaf_solve_count,
            len(self.spatial.leaves),
        )
        self.assertEqual(
            pool.selection_attempted_count,
            2 * len(self.spatial.leaves),
        )
        self.assertEqual(pool.selection_failure_count, 0)
        self.assertEqual(pool.selection_fallback_count, 0)
        self.assertEqual(
            tuple(row.reference_id for row in pool.rows),
            ("current_mp", "simplex_core"),
        )
        self.assertTrue(all(row.status == "PASS" for row in pool.rows))
        self.assertTrue(all(row.cglp is not None for row in pool.rows))
        current_row = pool.rows[0]
        self.assertGreater(
            current_row.cglp.scenario_cut.value(reference),
            self.cglp.scenario_cut.value(reference) + 1e3,
        )
        for taps in itertools.product((-1, 0, 1), repeat=2):
            ac = solve_fixed_tap_acopf(
                self.study,
                taps,
                time_limit_seconds=10.0,
            )
            with self.subTest(taps=taps):
                self.assertEqual(ac.status, "OPTIMAL")
                for row in pool.rows:
                    self.assertLessEqual(
                        row.cglp.scenario_cut.value(
                            self.layout.encode(taps)
                        ),
                        ac.objective + 1e-3,
                    )

    def test_dual_feasible_core_reference_transfers_without_reanchoring(self):
        core = tuple(
            1.0 / size
            for size in self.layout.block_sizes
            for _index in range(size)
        )
        pool = solve_matpower_leaf_source_reference_pool(
            self.study,
            self.taps,
            self.bundle,
            (("product_simplex_core", core),),
            y_separation=None,
            separation_references=(("product_simplex_core", core),),
            scenario="case5_dual_feasible_core",
            max_wall_seconds=30.0,
        )

        self.assertEqual(pool.status, "PASS")
        self.assertEqual(pool.selection_failure_count, 0)
        self.assertEqual(pool.selection_fallback_count, 0)
        self.assertEqual(len(pool.rows), 1)
        row = pool.rows[0]
        self.assertEqual(row.status, "PASS")
        self.assertIsNotNone(row.cglp)
        for taps in itertools.product((-1, 0, 1), repeat=2):
            ac = solve_fixed_tap_acopf(
                self.study,
                taps,
                time_limit_seconds=10.0,
            )
            with self.subTest(taps=taps):
                self.assertEqual(ac.status, "OPTIMAL")
                value = row.cglp.scenario_cut.value(
                    self.layout.encode(taps)
                )
                self.assertGreater(value, 1.4e4)
                self.assertLessEqual(value, ac.objective + 1e-3)

    def test_pure_challenger_optimal_separator_certifies_family_maximum(self):
        # Mirror the case30 diagnostic: the inherited partition was completed
        # at the same pure tap vector now being separated.
        challenger = self.layout.encode(self.taps)
        production_support = self.cglp.scenario_cut.value(challenger)
        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError(
                "optimal partition separator enumerated taps"
            ),
        ):
            result = solve_matpower_optimal_partition_separation(
                self.study,
                self.taps,
                self.bundle,
                challenger,
                scenario="case5_certified_optimal_partition_separator",
                current_master_envelope=production_support,
                max_wall_seconds=30.0,
            )

        self.assertEqual(result.status, "PASS", result.failure_reason)
        self.assertTrue(result.globally_valid_all_y)
        self.assertTrue(result.joint_layered_equivalence_applies)
        self.assertEqual(result.fallback_or_recovery_count, 0)
        self.assertIsNotNone(result.cglp)
        self.assertIsNotNone(result.production_cglp)
        self.assertAlmostEqual(
            result.production_support,
            production_support,
            delta=1e-8,
        )
        self.assertIsNotNone(result.certified_support_lower_bound)
        self.assertIsNotNone(result.support_upper_bound)
        self.assertGreaterEqual(
            result.support_upper_bound,
            result.certified_support_lower_bound,
        )
        self.assertAlmostEqual(
            result.certified_lift_lower_bound,
            result.certified_support_lower_bound - production_support,
            delta=1e-8,
        )
        self.assertAlmostEqual(
            result.certified_lift_upper_bound,
            result.support_upper_bound - production_support,
            delta=1e-8,
        )
        self.assertAlmostEqual(
            result.post_separation_envelope_lower_bound,
            max(
                production_support,
                result.certified_support_lower_bound,
            ),
            delta=1e-8,
        )
        self.assertTrue(result.master_envelope_non_decrease)
        self.assertGreaterEqual(
            result.post_separation_envelope_lower_bound,
            production_support,
        )
        self.assertLessEqual(result.relative_optimality_gap, 1e-5)
        self.assertLessEqual(result.max_stationarity_residual, 1e-6)
        self.assertLessEqual(result.max_cone_residual, 1e-6)
        self.assertLessEqual(
            result.max_source_weak_duality_residual,
            1e-6,
        )
        self.assertLessEqual(result.max_cglp_residual, 1e-7)
        self.assertLessEqual(
            result.extreme_point_identity_residual,
            1e-3,
        )
        self.assertGreater(len(result.active_leaf_ids), 0)
        self.assertTrue(all(
            certificate.optimized_at_challenger
            for certificate in result.leaf_certificates
            if certificate.active_at_challenger
        ))
        common = solve_matpower_perspective_complete_recourse_cut(
            self.study,
            challenger,
            bounds=build_matpower_root_bounds(self.study),
            artificial_penalty=1e6,
            use_edge_minor_cuts=False,
            use_angle_envelopes=False,
            time_limit_seconds=10.0,
        )
        self.assertLessEqual(
            common.value(challenger),
            result.certified_support_lower_bound + 1e-4,
        )

    def test_scale_aware_dual_audit_accepts_tight_relative_gap(self):
        anchor = tuple(float(value) for value in self.layout.encode(self.taps))
        cut = MatpowerPerspectiveRecourseCut(
            coefficients=tuple(0.0 for _value in anchor),
            constant=0.0,
            anchor=anchor,
            primal_objective=20060.48296044305,
            dual_objective=20060.48296044305 - 0.0060101784438302275,
            dual_objective_gap=0.0060101784438302275,
            solver_status="optimal_inaccurate",
            artificial_slack=0.0,
            artificial_penalty=1e6,
            softened_constraint_count=1,
        )
        leaf = SimpleNamespace(
            node=SimpleNamespace(
                solver_status="optimal",
                tap_vector=self.taps,
                lower_bound=1e9,
            )
        )

        reason = leaf_parametric_module._leaf_cut_certificate_failure_reason(
            self.study,
            leaf,
            cut,
            selected_value=cut.value(anchor),
            closure_gap=0.0,
        )

        self.assertGreater(cut.dual_objective_gap, 1e-4)
        self.assertGreater(cut.dual_relative_gap, 1e-8)
        self.assertLessEqual(cut.dual_relative_gap, 1e-6)
        self.assertIsNone(reason)

    def test_bundle_applies_mixed_dual_tolerance_per_leaf(self):
        anchor = tuple(float(value) for value in self.layout.encode(self.taps))

        def record(leaf_id, primal, dual, gap):
            cut = MatpowerPerspectiveRecourseCut(
                coefficients=tuple(0.0 for _value in anchor),
                constant=0.0,
                anchor=anchor,
                primal_objective=primal,
                dual_objective=dual,
                dual_objective_gap=gap,
                solver_status="optimal",
            )
            return MatpowerLeafParametricCut(
                leaf_id=leaf_id,
                termination="unit_test",
                fixed_node_status="optimal",
                cut=cut,
                selected_value=0.0,
                selected_closure_gap=0.0,
                artificial_active=False,
                wall_seconds=0.0,
            )

        bundle = MatpowerLeafParametricBundle(
            status="PASS",
            cuts=(
                record(1, 1.0, 1.0 - 5e-5, 5e-5),
                record(2, 1e9, 1e9 - 2e-4, 2e-4),
            ),
            frontier_leaf_count=2,
            attempted_leaf_count=2,
            artificial_leaf_count=0,
            max_dual_objective_gap=2e-4,
            max_selected_closure_gap=0.0,
            solver_failure_count=0,
            certificate_failure_count=0,
            time_limit_reached=False,
            wall_seconds=0.0,
        )

        self.assertGreater(bundle.max_dual_objective_gap, 1e-4)
        self.assertGreater(bundle.max_dual_relative_gap, 1e-9)
        self.assertTrue(bundle.dual_audit_pass)

    def test_failed_dual_gap_uses_bounded_numerical_refinement(self):
        anchor = tuple(float(value) for value in self.layout.encode(self.taps))

        def recourse(gap, profile):
            return MatpowerPerspectiveRecourseCut(
                coefficients=tuple(0.0 for _value in anchor),
                constant=0.0,
                anchor=anchor,
                primal_objective=20000.0,
                dual_objective=20000.0 - gap,
                dual_objective_gap=gap,
                solver_status="optimal",
                numerical_profile=profile,
            )

        with patch.object(
            leaf_parametric_module,
            "_solve_leaf_parametric_recourse_cut",
            side_effect=(
                recourse(0.1, "default"),
                recourse(1e-5, "balanced_equilibration"),
            ),
        ) as solve_cut:
            bundle = solve_matpower_leaf_parametric_bundle(
                self.study,
                self.taps,
                (self.spatial.leaves[0],),
                max_wall_seconds=5.0,
            )

        self.assertEqual(bundle.status, "PASS")
        self.assertEqual(bundle.refinement_solve_count, 1)
        self.assertEqual(bundle.refined_leaf_count, 1)
        self.assertEqual(bundle.refinement_solver_failure_count, 0)
        self.assertEqual(
            bundle.cuts[0].cut.numerical_profile,
            "balanced_equilibration",
        )
        self.assertEqual(solve_cut.call_count, 2)
        self.assertNotIn("numerical_profile", solve_cut.call_args_list[0].kwargs)
        self.assertEqual(
            solve_cut.call_args_list[1].kwargs["numerical_profile"],
            "balanced_equilibration",
        )

    def test_zero_margin_infeasible_leaf_replaces_artificial_recourse(self):
        leaf = next(
            item
            for item in self.spatial.leaves
            if item.node.solver_status not in SOLVED_STATUSES
        )
        anchor = tuple(float(value) for value in self.layout.encode(self.taps))
        artificial = MatpowerPerspectiveRecourseCut(
            coefficients=tuple(0.0 for _value in anchor),
            constant=10.0,
            anchor=anchor,
            primal_objective=10.0,
            dual_objective=10.0,
            dual_objective_gap=0.0,
            solver_status="optimal",
            artificial_slack=1e-4,
            artificial_penalty=1e6,
            softened_constraint_count=1,
        )
        zero_margin = MatpowerPerspectiveFeasibilityCut(
            coefficients=tuple(0.0 for _value in anchor),
            constant=0.0,
            anchor=anchor,
            primal_slack=0.0,
            dual_objective=0.0,
            dual_objective_gap=0.0,
            solver_status="optimal",
            softened_constraint_count=1,
        )
        hard = MatpowerPerspectiveRecourseCut(
            coefficients=tuple(0.0 for _value in anchor),
            constant=20.0,
            anchor=anchor,
            primal_objective=20.0,
            dual_objective=20.0,
            dual_objective_gap=0.0,
            solver_status="optimal",
        )

        with (
            patch.object(
                leaf_parametric_module,
                "_solve_leaf_parametric_recourse_cut",
                return_value=artificial,
            ),
            patch.object(
                leaf_parametric_module,
                "solve_matpower_perspective_feasibility_cut",
                return_value=zero_margin,
            ),
            patch.object(
                leaf_parametric_module,
                "solve_matpower_perspective_recourse_cut",
                return_value=hard,
            ) as solve_hard,
        ):
            bundle = solve_matpower_leaf_parametric_bundle(
                self.study,
                self.taps,
                (leaf,),
                max_wall_seconds=5.0,
            )

        self.assertEqual(bundle.status, "PASS")
        self.assertEqual(bundle.feasibility_cut_attempted_count, 1)
        self.assertEqual(bundle.feasibility_cut_required_count, 0)
        self.assertEqual(bundle.feasibility_cut_count, 0)
        self.assertEqual(bundle.artificial_leaf_count, 0)
        self.assertIs(bundle.cuts[0].cut, hard)
        self.assertIsNone(bundle.cuts[0].feasibility_cut)
        self.assertEqual(bundle.cuts[0].cut.artificial_penalty, 0.0)
        self.assertEqual(bundle.hard_recourse_strengthening_attempted_count, 1)
        self.assertEqual(bundle.hard_recourse_strengthening_cut_count, 1)
        self.assertEqual(
            bundle.hard_recourse_strengthening_solver_failure_count,
            0,
        )
        solve_hard.assert_called_once()

    def test_infeasible_leaf_refines_feasibility_anchor_margin(self):
        leaf = next(
            item
            for item in self.spatial.leaves
            if item.node.solver_status not in SOLVED_STATUSES
        )
        anchor = tuple(float(value) for value in self.layout.encode(self.taps))
        artificial = MatpowerPerspectiveRecourseCut(
            coefficients=tuple(0.0 for _value in anchor),
            constant=10.0,
            anchor=anchor,
            primal_objective=10.0,
            dual_objective=10.0,
            dual_objective_gap=0.0,
            solver_status="optimal",
            artificial_slack=1e-4,
            artificial_penalty=1e6,
            softened_constraint_count=1,
        )
        zero_margin = MatpowerPerspectiveFeasibilityCut(
            coefficients=tuple(0.0 for _value in anchor),
            constant=0.0,
            anchor=anchor,
            primal_slack=1e-4,
            dual_objective=0.0,
            dual_objective_gap=0.0,
            solver_status="optimal",
            softened_constraint_count=1,
        )
        refined = replace(
            zero_margin,
            constant=5e-5,
            dual_objective=5e-5,
            numerical_profile="balanced_equilibration",
        )

        with (
            patch.object(
                leaf_parametric_module,
                "_solve_leaf_parametric_recourse_cut",
                return_value=artificial,
            ),
            patch.object(
                leaf_parametric_module,
                "solve_matpower_perspective_feasibility_cut",
                side_effect=(zero_margin, refined),
            ) as solve_feasibility,
        ):
            bundle = solve_matpower_leaf_parametric_bundle(
                self.study,
                self.taps,
                (leaf,),
                max_wall_seconds=5.0,
            )

        self.assertEqual(bundle.status, "PASS")
        self.assertEqual(bundle.feasibility_cut_attempted_count, 1)
        self.assertEqual(bundle.feasibility_cut_required_count, 1)
        self.assertEqual(bundle.feasibility_cut_count, 1)
        self.assertEqual(bundle.feasibility_cut_refinement_solve_count, 1)
        self.assertEqual(
            bundle.feasibility_cut_refinement_solver_failure_count,
            0,
        )
        self.assertIs(bundle.cuts[0].feasibility_cut, refined)
        self.assertEqual(solve_feasibility.call_count, 2)
        self.assertNotIn(
            "numerical_profile",
            solve_feasibility.call_args_list[0].kwargs,
        )
        self.assertEqual(
            solve_feasibility.call_args_list[1].kwargs["numerical_profile"],
            "balanced_equilibration",
        )

    def test_infeasible_leaf_reserves_one_wall_allowance_per_required_cut(self):
        leaf = next(
            item
            for item in self.spatial.leaves
            if item.node.solver_status not in SOLVED_STATUSES
        )
        anchor = tuple(float(value) for value in self.layout.encode(self.taps))
        artificial = MatpowerPerspectiveRecourseCut(
            coefficients=tuple(0.0 for _value in anchor),
            constant=10.0,
            anchor=anchor,
            primal_objective=10.0,
            dual_objective=10.0,
            dual_objective_gap=0.0,
            solver_status="optimal",
            artificial_slack=1e-4,
            artificial_penalty=1e6,
            softened_constraint_count=1,
        )
        feasibility = MatpowerPerspectiveFeasibilityCut(
            coefficients=tuple(0.0 for _value in anchor),
            constant=1e-4,
            anchor=anchor,
            primal_slack=1e-4,
            dual_objective=1e-4,
            dual_objective_gap=0.0,
            solver_status="optimal",
            softened_constraint_count=1,
        )

        with (
            patch.object(
                leaf_parametric_module,
                "_solve_leaf_parametric_recourse_cut",
                return_value=artificial,
            ) as solve_recourse,
            patch.object(
                leaf_parametric_module,
                "solve_matpower_perspective_feasibility_cut",
                return_value=feasibility,
            ) as solve_feasibility,
        ):
            bundle = solve_matpower_leaf_parametric_bundle(
                self.study,
                self.taps,
                (leaf,),
                max_wall_seconds=60.0,
            )

        self.assertEqual(bundle.status, "PASS")
        self.assertEqual(bundle.feasibility_cut_count, 1)
        self.assertGreater(
            solve_recourse.call_args.kwargs["time_limit_seconds"],
            9.0,
        )
        self.assertGreater(
            solve_feasibility.call_args.kwargs["time_limit_seconds"],
            15.0,
        )

    def test_failed_hard_strengthening_retains_valid_artificial_row(self):
        leaf = next(
            item
            for item in self.spatial.leaves
            if item.node.solver_status not in SOLVED_STATUSES
        )
        anchor = tuple(float(value) for value in self.layout.encode(self.taps))
        artificial = MatpowerPerspectiveRecourseCut(
            coefficients=tuple(0.0 for _value in anchor),
            constant=10.0,
            anchor=anchor,
            primal_objective=10.0,
            dual_objective=10.0,
            dual_objective_gap=0.0,
            solver_status="optimal",
            artificial_slack=1e-4,
            artificial_penalty=1e6,
            softened_constraint_count=1,
        )
        zero_margin = MatpowerPerspectiveFeasibilityCut(
            coefficients=tuple(0.0 for _value in anchor),
            constant=0.0,
            anchor=anchor,
            primal_slack=0.0,
            dual_objective=0.0,
            dual_objective_gap=0.0,
            solver_status="optimal",
            softened_constraint_count=1,
        )

        with (
            patch.object(
                leaf_parametric_module,
                "_solve_leaf_parametric_recourse_cut",
                return_value=artificial,
            ),
            patch.object(
                leaf_parametric_module,
                "solve_matpower_perspective_feasibility_cut",
                return_value=zero_margin,
            ),
            patch.object(
                leaf_parametric_module,
                "solve_matpower_perspective_recourse_cut",
                side_effect=PerspectiveSolverFailure(
                    "optional hard strengthening failed"
                ),
            ),
        ):
            bundle = solve_matpower_leaf_parametric_bundle(
                self.study,
                self.taps,
                (leaf,),
                max_wall_seconds=5.0,
            )

        self.assertEqual(bundle.status, "PASS")
        self.assertTrue(bundle.complete)
        self.assertEqual(bundle.solver_failure_count, 0)
        self.assertEqual(bundle.certificate_failure_count, 0)
        self.assertEqual(bundle.artificial_leaf_count, 1)
        self.assertIs(bundle.cuts[0].cut, artificial)
        self.assertIsNone(bundle.cuts[0].feasibility_cut)
        self.assertEqual(bundle.hard_recourse_strengthening_attempted_count, 1)
        self.assertEqual(bundle.hard_recourse_strengthening_cut_count, 0)
        self.assertEqual(
            bundle.hard_recourse_strengthening_solver_failure_count,
            1,
        )

    def test_solved_leaf_hard_failure_falls_back_to_complete_recourse(self):
        leaf = next(
            item
            for item in self.spatial.leaves
            if item.node.solver_status in SOLVED_STATUSES
        )
        anchor = tuple(float(value) for value in self.layout.encode(self.taps))
        complete_recourse = MatpowerPerspectiveRecourseCut(
            coefficients=tuple(0.0 for _value in anchor),
            constant=10.0,
            anchor=anchor,
            primal_objective=10.0,
            dual_objective=10.0,
            dual_objective_gap=0.0,
            solver_status="optimal",
            artificial_slack=0.0,
            artificial_penalty=1e6,
            softened_constraint_count=1,
        )

        with (
            patch.object(
                leaf_parametric_module,
                "_solve_leaf_parametric_recourse_cut",
                side_effect=(
                    PerspectiveSolverFailure("hard recourse failed"),
                    complete_recourse,
                ),
            ) as solve_recourse,
            patch.object(
                leaf_parametric_module,
                "_audit_leaf_cut",
                return_value=(10.0, 0.0, None),
            ),
        ):
            bundle = solve_matpower_leaf_parametric_bundle(
                self.study,
                self.taps,
                (leaf,),
                max_wall_seconds=5.0,
            )

        self.assertEqual(bundle.status, "PASS")
        self.assertTrue(bundle.complete)
        self.assertEqual(bundle.solver_failure_count, 0)
        self.assertEqual(bundle.certificate_failure_count, 0)
        self.assertIs(bundle.cuts[0].cut, complete_recourse)
        self.assertEqual(bundle.hard_recourse_strengthening_attempted_count, 1)
        self.assertEqual(bundle.hard_recourse_strengthening_cut_count, 0)
        self.assertEqual(
            bundle.hard_recourse_strengthening_solver_failure_count,
            1,
        )
        self.assertFalse(
            solve_recourse.call_args_list[0].kwargs["force_complete_recourse"]
        )
        self.assertTrue(
            solve_recourse.call_args_list[1].kwargs["force_complete_recourse"]
        )

    def test_complete_recourse_failure_uses_numerical_recovery(self):
        leaf = next(
            item
            for item in self.spatial.leaves
            if item.node.solver_status not in SOLVED_STATUSES
        )
        anchor = tuple(float(value) for value in self.layout.encode(self.taps))
        recovered = MatpowerPerspectiveRecourseCut(
            coefficients=tuple(0.0 for _value in anchor),
            constant=10.0,
            anchor=anchor,
            primal_objective=10.0,
            dual_objective=10.0,
            dual_objective_gap=0.0,
            solver_status="optimal",
            numerical_profile="wide_equilibration",
        )

        with (
            patch.object(
                leaf_parametric_module,
                "_solve_leaf_parametric_recourse_cut",
                side_effect=(
                    PerspectiveSolverFailure("default complete recourse failed"),
                    recovered,
                ),
            ) as solve_recourse,
            patch.object(
                leaf_parametric_module,
                "_audit_leaf_cut",
                return_value=(10.0, 0.0, None),
            ),
        ):
            bundle = solve_matpower_leaf_parametric_bundle(
                self.study,
                self.taps,
                (leaf,),
                max_wall_seconds=5.0,
            )

        self.assertEqual(bundle.status, "PASS")
        self.assertTrue(bundle.complete)
        self.assertEqual(bundle.solver_failure_count, 0)
        self.assertEqual(bundle.solver_recovery_solve_count, 1)
        self.assertEqual(bundle.solver_recovery_failed_attempt_count, 0)
        self.assertEqual(bundle.solver_recovered_leaf_count, 1)
        self.assertEqual(solve_recourse.call_count, 2)
        self.assertTrue(
            solve_recourse.call_args_list[1].kwargs["force_complete_recourse"]
        )
        self.assertEqual(
            solve_recourse.call_args_list[1].kwargs["numerical_profile"],
            "wide_equilibration",
        )

    def test_hard_and_complete_failures_use_numerical_recovery(self):
        leaf = next(
            item
            for item in self.spatial.leaves
            if item.node.solver_status in SOLVED_STATUSES
        )
        anchor = tuple(float(value) for value in self.layout.encode(self.taps))
        recovered = MatpowerPerspectiveRecourseCut(
            coefficients=tuple(0.0 for _value in anchor),
            constant=10.0,
            anchor=anchor,
            primal_objective=10.0,
            dual_objective=10.0,
            dual_objective_gap=0.0,
            solver_status="optimal",
            numerical_profile="wide_equilibration",
        )

        with (
            patch.object(
                leaf_parametric_module,
                "_solve_leaf_parametric_recourse_cut",
                side_effect=(
                    PerspectiveSolverFailure("hard recourse failed"),
                    PerspectiveSolverFailure("complete recourse failed"),
                    recovered,
                ),
            ) as solve_recourse,
            patch.object(
                leaf_parametric_module,
                "_audit_leaf_cut",
                return_value=(10.0, 0.0, None),
            ),
        ):
            bundle = solve_matpower_leaf_parametric_bundle(
                self.study,
                self.taps,
                (leaf,),
                max_wall_seconds=5.0,
            )

        self.assertEqual(bundle.status, "PASS")
        self.assertTrue(bundle.complete)
        self.assertEqual(bundle.solver_failure_count, 0)
        self.assertEqual(bundle.hard_recourse_strengthening_attempted_count, 1)
        self.assertEqual(
            bundle.hard_recourse_strengthening_solver_failure_count,
            1,
        )
        self.assertEqual(bundle.solver_recovery_solve_count, 1)
        self.assertEqual(bundle.solver_recovery_failed_attempt_count, 0)
        self.assertEqual(bundle.solver_recovered_leaf_count, 1)
        self.assertEqual(solve_recourse.call_count, 3)
        self.assertEqual(
            solve_recourse.call_args_list[2].kwargs["numerical_profile"],
            "wide_equilibration",
        )
        self.assertTrue(
            solve_recourse.call_args_list[2].kwargs["force_complete_recourse"]
        )

    def test_leaf_cglp_closes_selected_spatial_lower_bound(self):
        cut = self.cglp.scenario_cut
        selected_value = cut.value(self.layout.encode(self.taps))

        self.assertEqual(cut.leaf_count, len(self.spatial.leaves))
        self.assertEqual(len(self.cglp.certificates), len(self.spatial.leaves))
        self.assertLessEqual(self.cglp.max_certificate_residual, 1e-7)
        self.assertAlmostEqual(
            selected_value,
            self.spatial.lower_bound,
            delta=5e-4,
        )

    def test_leaf_cglp_is_valid_for_every_pure_two_pst_vector(self):
        cut = self.cglp.scenario_cut
        for taps in itertools.product((-1, 0, 1), repeat=2):
            leaf_lower_bounds = []
            for leaf in self.spatial.leaves:
                node = solve_matpower_kocuk_node(
                    self.study,
                    taps,
                    leaf.bounds,
                    cycle_mccormick_cuts=(
                        leaf.cycle_mccormick_cuts
                        + leaf.cycle_discretized_mccormick_cuts
                    ),
                    cycle_sdp_cuts=leaf.cycle_sdp_cuts,
                )
                if node.solver_status in SOLVED_STATUSES:
                    leaf_lower_bounds.append(node.lower_bound)
                    record = next(
                        item
                        for item in self.bundle.cuts
                        if item.leaf_id == leaf.leaf_id
                    )
                    if record.feasibility_cut is not None:
                        self.assertLessEqual(
                            record.feasibility_cut.value(
                                self.layout.encode(taps)
                            ),
                            5e-6,
                        )
            with self.subTest(taps=taps):
                self.assertTrue(leaf_lower_bounds)
                self.assertLessEqual(
                    cut.value(self.layout.encode(taps)),
                    min(leaf_lower_bounds) + 5e-4,
                )

    def test_infeasible_leaf_feasibility_regions_exclude_only_the_anchor(self):
        base = leaf_parametric_module.product_simplex_region(
            self.layout.block_sizes
        )
        anchor = self.layout.encode(self.taps)
        records = tuple(
            record
            for record in self.bundle.cuts
            if record.feasibility_cut is not None
        )

        self.assertEqual(
            len(records),
            self.bundle.feasibility_cut_required_count,
        )
        for record in records:
            region = leaf_parametric_module._leaf_parametric_first_stage_region(
                base,
                record,
            )
            self.assertFalse(region.contains(anchor))
            self.assertGreater(
                record.feasibility_cut.value(anchor),
                leaf_parametric_module.LEAF_FEASIBILITY_ANCHOR_MARGIN_TOLERANCE,
            )

    def test_local_parametric_obbt_selects_material_fixed_tap_rows(self):
        targets = select_matpower_leaf_parametric_obbt_targets(
            self.local_leaf,
            max_targets=2,
        )

        self.assertEqual(len(targets), 2)
        self.assertTrue(
            all(target.variable_name == "sij_5" for target in targets)
        )
        self.assertGreaterEqual(
            targets[0].fixed_improvement,
            targets[1].fixed_improvement,
        )
        self.assertEqual(self.local_parametric_obbt.attempted_problem_count, 2)
        self.assertEqual(self.local_parametric_obbt.solver_failure_count, 0)
        self.assertEqual(self.local_parametric_obbt.rejected_cut_count, 0)
        self.assertFalse(self.local_parametric_obbt.time_limit_reached)
        self.assertEqual(len(self.local_parametric_obbt.cuts), 2)

    def test_local_parametric_obbt_is_valid_for_every_pure_two_pst_vector(self):
        for taps in itertools.product((-1, 0, 1), repeat=2):
            y = self.layout.encode(taps)
            for cut in self.local_parametric_obbt.cuts:
                variable_family, branch_text = cut.variable_name.rsplit("_", 1)
                branch_index = int(branch_text)
                node = solve_matpower_kocuk_node(
                    self.study,
                    taps,
                    self.local_bounds,
                    objective_variable=(variable_family, branch_index),
                    objective_sense="min" if cut.sense == "lower" else "max",
                )
                target_value = (
                    node.c_values[branch_index]
                    if variable_family == "cij"
                    else node.s_values[branch_index]
                )
                with self.subTest(taps=taps, cut=f"{cut.variable_name}:{cut.sense}"):
                    if cut.sense == "lower":
                        self.assertLessEqual(
                            cut.bound_value(y),
                            target_value + 5e-5,
                        )
                    else:
                        self.assertGreaterEqual(
                            cut.bound_value(y),
                            target_value - 5e-5,
                        )

    def test_leaf_bundle_injects_only_its_node_local_parametric_obbt(self):
        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("local pOBBT enumerated tap vectors"),
        ):
            bundle = solve_matpower_leaf_parametric_bundle(
                self.study,
                self.taps,
                (self.local_leaf,),
                max_wall_seconds=15.0,
                local_parametric_obbt_max_targets=2,
                local_parametric_obbt_wall_fraction=0.4,
            )

        self.assertEqual(bundle.status, "PASS")
        self.assertEqual(bundle.local_parametric_obbt_candidate_count, 2)
        self.assertEqual(bundle.local_parametric_obbt_attempted_problem_count, 2)
        self.assertEqual(bundle.local_parametric_obbt_cut_count, 2)
        self.assertEqual(bundle.local_parametric_obbt_solver_failure_count, 0)
        self.assertEqual(bundle.local_parametric_obbt_rejected_cut_count, 0)
        self.assertEqual(bundle.local_parametric_obbt_time_limit_count, 0)
        self.assertEqual(
            len(bundle.cuts[0].local_parametric_obbt.cuts),
            2,
        )

    def test_incomplete_bundle_cannot_enter_cglp(self):
        incomplete = self.bundle.__class__(
            status="TIME_LIMIT",
            cuts=self.bundle.cuts[:-1],
            frontier_leaf_count=self.bundle.frontier_leaf_count,
            attempted_leaf_count=self.bundle.attempted_leaf_count - 1,
            artificial_leaf_count=self.bundle.artificial_leaf_count,
            max_dual_objective_gap=math.inf,
            max_selected_closure_gap=math.inf,
            solver_failure_count=0,
            certificate_failure_count=0,
            time_limit_reached=True,
            wall_seconds=0.0,
        )
        with self.assertRaisesRegex(ValueError, "complete PASS"):
            solve_matpower_leaf_parametric_cglp(
                scenario="incomplete",
                y_current=self.layout.encode(self.taps),
                block_sizes=self.layout.block_sizes,
                bundle=incomplete,
            )

    def test_luo_outer_loop_installs_complete_leaf_parametric_cglp(self):
        result = solve_matpower_luo_decomposition(
            self.study,
            method="M",
            max_iterations=1,
            max_wall_seconds=60.0,
            max_spatial_nodes=15,
            require_branching_certificate=False,
            initial_tap_vector=self.taps,
            parametric_obbt_variable_names=("cij_5",),
            perspective_obbt_wall_fraction=0.15,
            spatial_continuation_wall_fraction=1.0,
            use_leaf_parametric_cuts=True,
            leaf_parametric_wall_fraction=0.4,
        )

        self.assertEqual(result.strict_luo_status, "PASS")
        self.assertEqual(result.integrated_kocuk_luo_status, "PASS")
        self.assertEqual(result.leaf_parametric_master_cut_count, 1)
        self.assertEqual(result.leaf_parametric_oracle_count, 1)
        self.assertEqual(result.leaf_parametric_solver_failure_count, 0)
        self.assertEqual(result.leaf_parametric_certificate_failure_count, 0)
        self.assertEqual(result.leaf_parametric_time_limit_count, 0)
        self.assertGreater(result.leaf_parametric_frontier_leaf_count, 0)
        self.assertTrue(any(
            cut.source == "luo_bnu_cglp_m_leaf_parametric_refinement"
            for cut in result.cuts
        ))

    def test_luo_oracle_threads_leaf_local_parametric_obbt_into_recourse(self):
        study = MatpowerPSTCase(
            network=self.study.network,
            pst_devices=(PSTDevice(5, (-2, 0, 2), 1.0),),
        )
        result = solve_matpower_luo_decomposition(
            study,
            method="M",
            max_iterations=1,
            max_wall_seconds=60.0,
            max_spatial_nodes=31,
            require_branching_certificate=False,
            initial_tap_vector=(-2,),
            parametric_obbt_variable_names=("cij_5",),
            perspective_obbt_wall_fraction=0.15,
            spatial_continuation_wall_fraction=1.0,
            use_leaf_parametric_cuts=True,
            leaf_parametric_wall_fraction=0.4,
            leaf_local_parametric_obbt_max_targets=2,
            leaf_local_parametric_obbt_wall_fraction=0.4,
        )

        self.assertEqual(result.strict_luo_status, "PASS")
        self.assertEqual(result.integrated_kocuk_luo_status, "PASS")
        self.assertEqual(result.leaf_local_parametric_obbt_candidate_count, 2)
        self.assertEqual(
            result.leaf_local_parametric_obbt_attempted_problem_count,
            2,
        )
        self.assertEqual(result.leaf_local_parametric_obbt_cut_count, 2)
        self.assertEqual(
            result.leaf_local_parametric_obbt_solver_failure_count,
            0,
        )
        self.assertEqual(result.leaf_local_parametric_obbt_rejected_cut_count, 0)
        self.assertEqual(result.leaf_local_parametric_obbt_time_limit_count, 0)
        self.assertTrue(result.oracles[0].leaf_parametric_bundle.complete)


if __name__ == "__main__":
    unittest.main()
