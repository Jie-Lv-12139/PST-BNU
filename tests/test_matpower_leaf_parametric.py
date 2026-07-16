import itertools
import math
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pst_decomp.matpower_leaf_parametric as leaf_parametric_module
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_kocuk import solve_matpower_kocuk_node
from pst_decomp.matpower_leaf_parametric import (
    MatpowerLeafParametricBundle,
    MatpowerLeafParametricCut,
    solve_matpower_leaf_parametric_bundle,
    solve_matpower_leaf_parametric_cglp,
)
from pst_decomp.matpower_luo import solve_matpower_luo_decomposition
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.matpower_perspective import MatpowerPerspectiveRecourseCut
from pst_decomp.matpower_spatial_bnb import solve_matpower_fixed_tap_spatial_bnb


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
        self.assertLessEqual(self.bundle.max_dual_objective_gap, 1e-4)
        self.assertTrue(math.isfinite(self.bundle.max_dual_relative_gap))
        self.assertTrue(self.bundle.dual_audit_pass)
        self.assertLessEqual(self.bundle.max_selected_closure_gap, 0.01)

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
            "solve_matpower_perspective_complete_recourse_cut",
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
            with self.subTest(taps=taps):
                self.assertTrue(leaf_lower_bounds)
                self.assertLessEqual(
                    cut.value(self.layout.encode(taps)),
                    min(leaf_lower_bounds) + 5e-4,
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


if __name__ == "__main__":
    unittest.main()
