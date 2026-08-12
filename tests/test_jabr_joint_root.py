import unittest
from pathlib import Path

from pst_decomp.jabr_joint_root import (
    solve_jabr_joint_root,
    validate_joint_pure_point,
)
from pst_decomp.jabr_public_case import load_jabr_case14_inputs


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


if __name__ == "__main__":
    unittest.main()
