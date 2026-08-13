import unittest
from pathlib import Path

from pst_decomp.jabr_joint_root import (
    rank_jabr_joint_selector_taps,
    solve_jabr_joint_misocp,
    solve_jabr_joint_root,
    solve_jabr_joint_root_cycle_sdp_loop,
    validate_joint_pure_point,
)
from pst_decomp.jabr_public_case import (
    build_jabr_selector_study,
    load_jabr_case14_inputs,
)


ROOT = Path(__file__).resolve().parents[1]


class JabrJointRootTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.network, cls.controls = load_jabr_case14_inputs(
            ROOT / "data/nesta/v0.7.0/nesta_case14_ieee.m",
            ROOT / "data/jabr/2024/case14_discrete_controls.json",
            ROOT / "data/jabr/2024/manifest.json",
        )

    def test_joint_root_returns_certified_global_relaxation_bound(self):
        result = solve_jabr_joint_root(
            self.network,
            self.controls,
            time_limit_seconds=10.0,
        )

        self.assertEqual(result.status, "PASS_CERTIFIED_JOINT_ROOT")
        self.assertLessEqual(result.certified_lower_bound, 243.9932158397)
        self.assertEqual(len(result.selector_values), 16)
        self.assertEqual(len(result.suggested_selector_tap), 8)
        self.assertEqual(result.missing_dual_constraint_count, 0)

    def test_joint_root_matches_fixed_kocuk_at_preregistered_zero_control(self):
        validation = validate_joint_pure_point(
            self.network,
            self.controls,
            (1, 1, 1, 1, 1, 0, 0, 1),
        )

        self.assertEqual(validation.status, "PASS_PURE_POINT_MATCH")
        self.assertLessEqual(abs(validation.objective_difference), 2e-4)

    def test_integer_joint_master_respects_complete_no_good(self):
        first = solve_jabr_joint_misocp(
            self.network,
            self.controls,
            time_limit_seconds=30.0,
            threads=1,
        )
        second = solve_jabr_joint_misocp(
            self.network,
            self.controls,
            time_limit_seconds=30.0,
            threads=1,
            excluded_selector_taps=(first.selected_selector_tap,),
        )

        self.assertEqual(first.status, "PASS_OPTIMAL_MISOCP")
        self.assertEqual(second.status, "PASS_OPTIMAL_MISOCP")
        self.assertNotEqual(
            first.selected_selector_tap,
            second.selected_selector_tap,
        )
        self.assertLessEqual(
            first.certified_best_bound,
            first.objective,
        )

    def test_cycle_sdp_rows_are_psd_certified_and_keep_valid_bound(self):
        root, cuts = solve_jabr_joint_root_cycle_sdp_loop(
            self.network,
            self.controls,
            time_limit_seconds=45.0,
            max_cut_rounds=2,
            cut_tolerance=1e-7,
        )
        integer = solve_jabr_joint_misocp(
            self.network,
            self.controls,
            time_limit_seconds=45.0,
            threads=1,
            cycle_sdp_cuts=cuts,
        )

        self.assertEqual(root.status, "PASS_CERTIFIED_JOINT_ROOT")
        self.assertGreater(len(cuts), 0)
        self.assertTrue(all(cut.psd_min_eigenvalue >= 0.0 for cut in cuts))
        self.assertEqual(integer.status, "PASS_OPTIMAL_MISOCP")
        self.assertEqual(integer.cycle_sdp_cut_count, len(cuts))
        # Independent original-AC objective from the frozen case14 baseline;
        # a valid lower relaxation cannot exceed this feasible point.
        self.assertLessEqual(integer.certified_best_bound, 243.99321659326046)

    def test_best_first_selector_rounding_is_factorized_and_honors_exclusions(self):
        study = build_jabr_selector_study(self.network, self.controls)
        root = solve_jabr_joint_root(
            self.network,
            self.controls,
            time_limit_seconds=10.0,
        )
        ranked = rank_jabr_joint_selector_taps(
            study,
            root.selector_values,
            maximum_candidates=4,
        )
        reranked = rank_jabr_joint_selector_taps(
            study,
            root.selector_values,
            excluded_selector_taps=(ranked[0],),
            maximum_candidates=3,
        )

        self.assertEqual(len(ranked), 4)
        self.assertEqual(len(set(ranked)), 4)
        self.assertEqual(reranked, ranked[1:])
        self.assertTrue(all(study.validate_tap_vector(tap) == tap for tap in ranked))

    def test_bound_only_misocp_fields_are_backward_safe(self):
        integer = solve_jabr_joint_misocp(
            self.network,
            self.controls,
            time_limit_seconds=30.0,
            threads=1,
            mip_focus="feasibility",
        )

        self.assertTrue(integer.primal_numerically_valid)
        self.assertFalse(integer.native_bound_only_certified)
        self.assertEqual(integer.mip_focus, "feasibility")
        self.assertLessEqual(integer.maximum_constraint_violation, 1e-5)


if __name__ == "__main__":
    unittest.main()
