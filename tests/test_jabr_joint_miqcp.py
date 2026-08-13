import unittest
from pathlib import Path

from pst_decomp.jabr_joint_miqcp import solve_jabr_joint_miqcp
from pst_decomp.jabr_public_case import (
    configuration_from_selector_tap,
    load_jabr_inputs,
    solve_jabr_configuration_original_ac,
)


ROOT = Path(__file__).resolve().parents[1]


class JabrJointMIQCPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.network, cls.controls = load_jabr_inputs(
            ROOT / "data/nesta/v0.7.0/nesta_case4_gs.m",
            ROOT / "data/jabr/2024/table_v_discrete_controls.json",
            ROOT / "data/jabr/2024/manifest.json",
            case_key="nesta_case4_gs",
        )

    def test_fixed_configuration_matches_independent_original_ac(self):
        tap = (0, 1, 1)
        result = solve_jabr_joint_miqcp(
            self.network,
            self.controls,
            time_limit_seconds=30.0,
            threads=1,
            fixed_selector_tap=tap,
        )
        _, independent = solve_jabr_configuration_original_ac(
            self.network,
            self.controls,
            configuration_from_selector_tap(
                tap,
                self.network,
                self.controls,
            ),
            time_limit_seconds=30.0,
            threads=1,
        )

        self.assertEqual(result.status, "OPTIMAL")
        self.assertEqual(result.selector_tap, tap)
        self.assertEqual(independent.status, "OPTIMAL")
        self.assertLessEqual(
            abs(result.objective - independent.objective)
            / max(abs(independent.objective), 1.0),
            1e-8,
        )
        self.assertLessEqual(result.max_power_balance_residual_mva, 1e-7)
        self.assertLessEqual(result.max_limit_violation, 1e-7)

    def test_joint_solve_is_factorized_and_finds_case4_global_configuration(self):
        result = solve_jabr_joint_miqcp(
            self.network,
            self.controls,
            time_limit_seconds=60.0,
            relative_gap_tolerance=1e-5,
            threads=1,
        )

        self.assertEqual(result.status, "OPTIMAL")
        self.assertEqual(result.selector_tap, (0, 1, 1))
        self.assertEqual(result.cartesian_configuration_count, 8)
        self.assertFalse(result.cartesian_vectors_materialized)
        self.assertLessEqual(result.relative_gap, 1e-5)
        self.assertEqual(result.maximum_selector_fractionality, 0.0)
        self.assertIn("all generators on", result.static_start_policy)


if __name__ == "__main__":
    unittest.main()
